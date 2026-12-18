"""Aktionskarten: vorbereiten, uebernehmen, verwerfen. Geschrieben wird nur
nach dem Klick.

Schreibweg (einziger): `uebernehmen`
  1. Karte noch offen? Zeile unveraendert seit der Karte (Veraltet-Pruefung)?
  2. Aenderung auf einer Kopie der Zeile rechnen, ueber dieselbe
     Korrekturfunktion wie die alte Review (`_wende_korrektur`): r im Zitat,
     n im Volltext, Zitat im Volltext.
  3. Audit-Eintrag schreiben (Hash-Kette). Schlaegt das fehl, aendert sich nichts.
  4. `review.json` schreiben, Pool-Status `dirty`.

Eine geaenderte Zeile verliert ihre Freigabe (`offen`): die Aenderung geht
erneut durch die Pruefungen der Review, bevor sie in den Pool darf. `measure_x`
und `measure_y` sind nur eine Notiz an der Zeile; `outcome` und `comparison`
bleiben unberuehrt (K2-, A- und I-Pruefungen lesen dort).
"""
from __future__ import annotations

import copy
import re
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from .. import review
from ...models import gen_id, now_iso
from . import werkzeuge as W
from .audit import AuditFehler, AuditLog

Pruefer = Callable[[dict, Dict[str, str], str], str]

POOL_STATUS = "pool_status"
DIRTY, SAUBER = "dirty", "sauber"
# Felder, die eine Karte beobachtet und im Audit festhaelt.
SCHNAPPSCHUSS = ("effect", "n", "n_quelle", "r_quelle", "quote", "quote_start",
                 "quote_end", "entscheidung", "ablehnungsgrund", "notiz",
                 "korrigiert", "messung_notiz", "n_zitat")
VORSCHLAGS_ORDNER = "copilot_vorschlaege"


def _standard_pruefer(zeile: dict, form: Dict[str, str], db_pfad: str) -> str:
    from .. import review_ui          # spaet: review_ui ist gross

    return review_ui._wende_korrektur(zeile, form, db_pfad)


def _schnappschuss(zeile: dict) -> dict:
    return {k: copy.deepcopy(zeile.get(k)) for k in SCHNAPPSCHUSS if k in zeile}


def _r_text(r: float) -> str:
    text = format(float(r), ".4f").rstrip("0")
    return text + "0" if text.endswith(".") else text


def r_gedruckt(r: float, zitat: str) -> Optional[str]:
    """r in der Schreibweise des Zitats (-0.7 -> "-0.70"), sonst None.

    Das Vorzeichen ist bindend. Schlussnullen gehoeren zum gedruckten Wert.
    """
    ziffern = _r_text(abs(r)).partition(".")[2].rstrip("0")
    minus = r < 0
    vorzeichen = (r"[-\u2212\u2013]\s*" if minus
                  else r"(?<![-\u2212\u2013\d])(?<![-\u2212\u2013]\s)")
    m = re.search(vorzeichen + r"0?[.,\u00b7](" + ziffern + r"0*)(?!\d)",
                  str(zitat or ""))
    if not ziffern or not m or len(m.group(1)) > 4:
        return None
    return ("-" if minus else "") + "0." + m.group(1)


def steht_als_zahl(n: int, text: str) -> bool:
    return bool(re.search(r"(?<!\d)(?<!\d[.,])%d(?!\d)(?![.,]\d)" % n, str(text or "")))


def _zeilen_zu(zustand: dict, pmcid: str) -> List[dict]:
    return [z for z in zustand.get("zeilen") or [] if str(z.get("pmcid")) == pmcid]


def _fehler(grund: str) -> dict:
    return {"ok": False, "fehler": grund}


# --------------------------------------------------------------- Vorbereiten
def _rechne_update(zeile: dict, args: dict, db_pfad: str,
                   pruefer: Pruefer) -> Tuple[Optional[dict], str]:
    """Neue Zeile (Kopie) oder Fehlergrund. Aendert `zeile` nicht."""
    if str(zeile.get("effect_type") or "").lower() != "r":
        return None, "die Zeile ist keine Korrelation (effect_type %s)" % (
            zeile.get("effect_type"),)
    neu = copy.deepcopy(zeile)
    gedruckt = r_gedruckt(args["r"], args["source_quote"])
    if gedruckt is None:
        return None, ("r = %s steht nicht im Zitat: markiere im Volltext die Stelle "
                      "mit dem Wert" % _r_text(args["r"]))
    form = {"r": gedruckt, "n": str(args["n"]), "quote": args["source_quote"]}
    grund = pruefer(neu, form, db_pfad)
    if grund:
        return None, grund
    n_zitat = args.get("n_quote")
    if (args["n"] != zeile.get("n") and not n_zitat
            and not steht_als_zahl(args["n"], args["source_quote"])):
        return None, ("n = %d ist neu: markiere im Volltext die Stelle mit n (n_quote)"
                      % args["n"])
    if n_zitat:
        if not steht_als_zahl(args["n"], n_zitat):
            return None, "n = %d steht nicht im n-Beleg" % args["n"]
        from .. import review_ui

        grund = review_ui._pruefe_zitat(db_pfad, zeile.get("text_id"), n_zitat)[2]
        if grund:
            return None, "n-Beleg: " + grund
        neu["n_zitat"] = n_zitat
    notiz = {"x": args["measure_x"], "y": args["measure_y"]}
    wirksam = any(neu.get(k) != zeile.get(k)
                  for k in ("effect", "n", "quote", "n_zitat"))
    mit_notiz = bool(notiz["x"] or notiz["y"])
    if not wirksam and (not mit_notiz or zeile.get("messung_notiz") == notiz):
        return None, "keine Aenderung: r, n, Zitat und Messnotiz sind schon so"
    if mit_notiz:
        neu["messung_notiz"] = notiz
    neu["korrigiert"] = True
    if str(neu.get("entscheidung") or review.OFFEN) in review.FREIGABEN:
        neu["entscheidung"] = review.OFFEN     # neu pruefen, nicht still weiterlaufen
        neu.pop("entschieden_am", None)
    neu["notiz"] = args["reason"]
    return neu, ""


def _rechne_ausschluss(zeile: dict, args: dict) -> Tuple[Optional[dict], str]:
    neu = copy.deepcopy(zeile)
    neu["entscheidung"] = review.ABGELEHNT
    neu["ablehnungsgrund"] = args["exclusion_code"]
    neu["notiz"] = args["reason"]
    neu["entschieden_am"] = now_iso()
    gleich = (zeile.get("entscheidung") == review.ABGELEHNT
              and zeile.get("ablehnungsgrund") == args["exclusion_code"]
              and zeile.get("notiz") == args["reason"])
    if gleich:
        return None, "keine Aenderung: die Zeile ist schon so abgelehnt"
    return neu, ""


def _rechne_aufnahme(zeile: dict, args: dict) -> Tuple[Optional[dict], str]:
    if zeile.get("entscheidung") != review.ABGELEHNT:
        return None, "die Zeile ist nicht ausgeschlossen"
    neu = copy.deepcopy(zeile)
    neu.update(entscheidung=review.OFFEN, ablehnungsgrund="", notiz=args["reason"])
    neu.pop("entschieden_am", None)
    return neu, ""


def _diff(vorher: dict, nachher: dict) -> List[dict]:
    aus = []
    for feld in SCHNAPPSCHUSS:
        if feld in ("quote_start", "quote_end", "korrigiert", "r_quelle",
                    "n_quelle"):
            continue
        if vorher.get(feld) != nachher.get(feld):
            aus.append({"feld": feld, "alt": vorher.get(feld),
                        "neu": nachher.get(feld)})
    return aus


def bereite_vor(zustand: dict, name: str, args: Any, *, db_pfad: str = "",
                pruefer: Optional[Pruefer] = None) -> dict:
    """Prueft den Aufruf und baut die Aktionskarte. Schreibt nichts.

    Rueckgabe: `{"ok": True, "aktion": {...}}` oder `{"ok": False, "fehler": ...}`.
    """
    if name not in W.SCHREIBEND:
        return _fehler("%r ist kein schreibendes Werkzeug" % (name,))
    sauber, grund = W.pruefe_aufruf(name, args)
    if grund:
        return _fehler(grund)
    pmcid = sauber["pmcid"]
    zeilen = _zeilen_zu(zustand, pmcid)
    if not zeilen:
        return _fehler("zu %s gibt es keine Zeile in der Review" % pmcid)
    pruefer = pruefer or _standard_pruefer

    if name == W.UPDATE:
        if sauber.get("row_id"):
            zeilen = [z for z in zeilen if str(z.get("row_id")) == sauber["row_id"]]
        if len(zeilen) != 1:
            return _fehler("%s hat %d passende Zeilen: eine Aenderung braucht genau eine (row_id)"
                           % (pmcid, len(zeilen)))
        neu, grund = _rechne_update(zeilen[0], sauber, db_pfad, pruefer)
        paare = [(zeilen[0], neu)] if neu else []
    else:
        paare, grund = [], ""
        for z in zeilen:
            neu, g = (_rechne_ausschluss if name == W.AUSSCHLUSS else _rechne_aufnahme)(z, sauber)
            if neu:
                paare.append((z, neu))
            else:
                grund = g
        if paare:
            grund = ""
    if grund or not paare:
        return _fehler(grund or "keine Aenderung")

    diff = []
    for alt, neu in paare:
        for d in _diff(alt, neu):
            diff.append(dict(d, row_id=str(alt.get("row_id"))))
    return {"ok": True, "aktion": {
        "id": gen_id(), "tool": name, "args": sauber, "pmcid": pmcid,
        "row_ids": [str(a.get("row_id")) for a, _ in paare],
        "basis": {str(a.get("row_id")): _schnappschuss(a) for a, _ in paare},
        "diff": diff, "source_quote": sauber.get("source_quote", ""),
        "reason": sauber["reason"], "status": "offen", "erstellt": now_iso()}}


# --------------------------------------------------------------- Speicher
class AktionsSpeicher:
    """Offene Karten, nur im Speicher: ein Neustart verwirft sie."""

    def __init__(self) -> None:
        self._karten: Dict[str, dict] = {}
        self._sperre = threading.Lock()

    def lege_ab(self, aktion: dict) -> dict:
        with self._sperre:
            self._karten[aktion["id"]] = aktion
        return aktion

    def hole(self, aktion_id: str) -> Optional[dict]:
        with self._sperre:
            return self._karten.get(str(aktion_id))

    def zu(self, pmcid: str) -> List[dict]:
        """Alle Karten einer Studie, auch erledigte."""
        with self._sperre:
            return [a for a in self._karten.values() if a["pmcid"] == pmcid]

    def offene(self) -> List[dict]:
        with self._sperre:
            return [a for a in self._karten.values() if a["status"] == "offen"]


def verwerfen(aktion: dict) -> dict:
    """Karte verwerfen: nichts wird geschrieben, auch kein Audit-Eintrag."""
    if aktion.get("status") != "offen":
        return _fehler("die Karte ist nicht mehr offen (%s)" % aktion.get("status"))
    aktion["status"] = "verworfen"
    return {"ok": True}


# --------------------------------------------------------------- Uebernehmen
def uebernehmen(verzeichnis, aktion: dict, audit: AuditLog, *, db_pfad: str = "",
                pruefer: Optional[Pruefer] = None,
                db_protokoll: Optional[Callable[[str, str, str], None]] = None,
                auftrag: str = "") -> dict:
    """Der Klick oder (mit `auftrag`) der ausdrueckliche Auftrag. Gibt `{"ok": True, ...}` oder `{"ok": False, "fehler": ...}`."""
    if aktion.get("status") != "offen":
        return _fehler("die Karte ist nicht mehr offen (%s)" % aktion.get("status"))
    pruefer = pruefer or _standard_pruefer
    zustand = review.lade_review(verzeichnis)
    zeilen = {str(z.get("row_id")): z for z in zustand.get("zeilen") or []}
    name, args = aktion["tool"], aktion["args"]
    if name not in W.SCHREIBEND:
        return _fehler("unbekanntes Werkzeug %r" % (name,))

    neue: Dict[str, dict] = {}
    for row_id in aktion["row_ids"]:
        live = zeilen.get(row_id)
        if live is None or _schnappschuss(live) != aktion["basis"].get(row_id):
            aktion["status"] = "veraltet"
            return _fehler("die Zeile %s hat sich seit der Karte geaendert" % row_id)
        if name == W.UPDATE:
            neu, grund = _rechne_update(live, args, db_pfad, pruefer)
        else:
            neu, grund = (_rechne_ausschluss if name == W.AUSSCHLUSS
                          else _rechne_aufnahme)(live, args)
        if grund:
            return _fehler(grund)
        neue[row_id] = neu

    eintrag = {
        "origin": "copilot", "action": name, "pmcid": aktion["pmcid"],
        "aktion_id": aktion["id"], "row_ids": list(neue),
        "lauf": str(zustand.get("lauf") or ""),
        "before": {r: _schnappschuss(zeilen[r]) for r in neue},
        "after": {r: _schnappschuss(n) for r, n in neue.items()},
        "source_quote": aktion.get("source_quote", ""), "reason": aktion["reason"],
        "approved_by": "human_instruction" if auftrag else "human_click", "auftrag": auftrag}
    try:
        geschrieben = audit.anhaengen(eintrag)      # zuerst das Protokoll
    except AuditFehler as exc:
        return _fehler("Audit nicht geschrieben, nichts geaendert: %s" % exc)

    try:
        for row_id, neu in neue.items():
            zeilen[row_id].update(neu)
        setze_dirty(zustand, "copilot: %s %s" % (name, aktion["pmcid"]))
        review.schreibe_review(verzeichnis, zustand)
    except Exception as exc:                        # noqa: BLE001 - Rueckmeldung
        try:
            audit.anhaengen({
                "origin": "copilot", "action": "abgebrochen:" + name,
                "pmcid": aktion["pmcid"], "aktion_id": aktion["id"],
                "before": {}, "after": {}, "source_quote": "",
                "reason": "review.json nicht geschrieben (Eintrag %s): %r"
                          % (geschrieben["seq"], exc),
                "approved_by": "human_click"})
        except AuditFehler:
            pass
        aktion["status"] = "fehlgeschlagen"
        return _fehler("review.json nicht geschrieben: %r" % (exc,))

    aktion["status"] = "uebernommen"
    if db_protokoll is not None:
        # DB ist Protokoll, kein Gate: Ausschluss -> abgelehnt, Update -> offen
        # (die Zeile braucht eine neue Freigabe), damit DB und review.json
        # nicht auseinanderlaufen.
        ent, notiz = ((review.ABGELEHNT, args["reason"]) if name == W.AUSSCHLUSS
                      else (review.OFFEN, "copilot: neue Freigabe noetig"))
        for row_id in neue:
            try:
                db_protokoll(row_id, ent, notiz)
            except Exception:                        # noqa: BLE001
                pass
    return {"ok": True, "audit_seq": geschrieben["seq"],
            "audit_hash": geschrieben["hash"], "pool_status": DIRTY}


# --------------------------------------------------------------- Freigeben
def _standard_pruefung(zeile: dict, pico: dict, form: dict, db_pfad: str):
    """Dieselbe Plausibilitaetspruefung und Sperre wie auf der alten Seite."""
    from .. import review_ui

    pruefung = review_ui._pruefe(db_pfad, zeile.get("text_id"), zeile.get("quote_start"),
                                 review_ui._zeilen_werte(zeile), pico,
                                 str(zeile.get("quote") or ""))
    sperre = review_ui._sperre(pruefung, form)
    if not sperre:
        review_ui._vermerke_pruefung(zeile, pruefung, form)
    return sperre


def freigeben(verzeichnis, row_id: str, erwartet: dict, audit: AuditLog, *,
              db_pfad: str = "", notiz: str = "", trotz_befund: bool = False,
              db_protokoll: Optional[Callable[[str, str, str], None]] = None,
              pruefung: Optional[Callable] = None, auftrag: str = "") -> dict:
    """Der Klick auf "Freigeben". Kein Modellwerkzeug: nur ein Mensch ruft das.

    `erwartet` sind r und n, wie die Seite sie gezeigt hat (Veraltet-Pruefung).
    """
    zustand = review.lade_review(verzeichnis)
    zeile = next((z for z in zustand.get("zeilen") or []
                  if str(z.get("row_id")) == str(row_id)), None)
    if zeile is None:
        return _fehler("unbekannte Zeile: %s" % row_id)
    if str(zeile.get("entscheidung") or review.OFFEN) != review.OFFEN:
        return _fehler("die Zeile ist nicht offen (%s)" % zeile.get("entscheidung"))
    if ((erwartet or {}).get("effect") != zeile.get("effect")
            or (erwartet or {}).get("n") != zeile.get("n")):
        return _fehler("die Zeile hat sich geaendert: Seite neu laden")
    neu = copy.deepcopy(zeile)
    form = {"notiz": str(notiz or "").strip(), "trotz_befund": bool(trotz_befund)}
    sperre = (pruefung or _standard_pruefung)(neu, zustand.get("pico") or {}, form, db_pfad)
    if sperre:
        return dict(sperre, ok=False)
    ent = review.BEARBEITET if neu.get("korrigiert") else review.FREIGEGEBEN
    neu["entscheidung"] = ent
    neu["notiz"] = form["notiz"] or str(zeile.get("notiz") or "")
    neu["entschieden_am"] = now_iso()
    neu.pop("ablehnungsgrund", None)

    pmcid = str(zeile.get("pmcid"))
    try:
        geschrieben = audit.anhaengen({
            "origin": "copilot", "action": "freigeben", "pmcid": pmcid,
            "row_ids": [str(row_id)], "lauf": str(zustand.get("lauf") or ""),
            "before": {str(row_id): _schnappschuss(zeile)},
            "after": {str(row_id): _schnappschuss(neu)},
            "source_quote": str(neu.get("quote") or ""),
            "befund_ueberstimmt": neu.get("befund_ueberstimmt", ""),
            "reason": form["notiz"] or ("Freigabe auf Auftrag" if auftrag else "Freigabe per Klick"),
            "approved_by": "human_instruction" if auftrag else "human_click", "auftrag": auftrag})
    except AuditFehler as exc:
        return _fehler("Audit nicht geschrieben, nichts geaendert: %s" % exc)
    zeile.clear()
    zeile.update(neu)
    setze_dirty(zustand, "copilot: freigeben %s" % pmcid)
    try:
        review.schreibe_review(verzeichnis, zustand)
    except Exception as exc:                        # noqa: BLE001 - Rueckmeldung
        return _fehler("review.json nicht geschrieben: %r" % (exc,))
    if db_protokoll is not None:
        try:
            db_protokoll(str(row_id), ent, neu["notiz"])
        except Exception:                            # noqa: BLE001
            pass
    return {"ok": True, "entscheidung": ent, "audit_seq": geschrieben["seq"]}


# --------------------------------------------------------------- Pool-Status
def setze_dirty(zustand: dict, grund: str) -> None:
    zustand[POOL_STATUS] = DIRTY
    zustand["pool_dirty_seit"] = zustand.get("pool_dirty_seit") or now_iso()
    zustand["pool_dirty_grund"] = grund


def ist_dirty(zustand: dict) -> bool:
    return zustand.get(POOL_STATUS) == DIRTY


def export_gesperrt(zustand: dict) -> Tuple[bool, str]:
    if ist_dirty(zustand):
        return True, ("Die Review wurde nach dem letzten Pooling geaendert (%s): "
                      "erst Pooling, R-metafor-Gegenrechnung und PRISMA-Rechenprobe "
                      "neu laufen lassen." % zustand.get("pool_dirty_grund", ""))
    return False, ""


def setze_sauber(zustand: dict, *, pooling: bool, metafor: bool,
                 prisma_probe: bool) -> None:
    """Nur nach allen drei Pruefungen. Eine fehlende bleibt `dirty`."""
    fehlend = [n for n, ok in (("Pooling", pooling), ("R-metafor-Gegenrechnung", metafor),
                               ("PRISMA-Rechenprobe", prisma_probe)) if not ok]
    if fehlend:
        raise ValueError("nicht sauber, es fehlt: " + ", ".join(fehlend))
    zustand[POOL_STATUS] = SAUBER
    for k in ("pool_dirty_seit", "pool_dirty_grund"):
        zustand.pop(k, None)


# --------------------------------------------------------------- Vorschlag
def schreibe_vorschlag(verzeichnis, args: Any, jetzt: Optional[datetime] = None) -> dict:
    """`propose_code_patch`: eine neue Notizdatei, sonst nichts.

    Der Dateiname entsteht nur aus Zeitstempel und einem bereinigten Titel,
    nie aus Eingaben als Pfad. Eine vorhandene Datei wird nie ueberschrieben.
    """
    sauber, grund = W.pruefe_aufruf(W.VORSCHLAG, args)
    if grund:
        return _fehler(grund)
    zeit = (jetzt or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^a-z0-9]+", "-", sauber["title"].lower()).strip("-")[:60] or "vorschlag"
    ordner = Path(verzeichnis) / "berichte" / VORSCHLAGS_ORDNER
    ordner.mkdir(parents=True, exist_ok=True)
    pfad = ordner / ("%s_%s.md" % (zeit, slug))
    zeilen = ["# " + sauber["title"], "",
              "Vorschlag des Copilots, noch nicht umgesetzt.", "",
              "- Datei (Vermutung): %s" % sauber.get("file_hint", "-"),
              "- Beispielstudie: %s" % sauber.get("example_pmcid", "-"),
              "- Erstellt: %s" % zeit, "", sauber["description"], ""]
    try:
        with pfad.open("x", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(zeilen))
    except FileExistsError:
        return _fehler("Vorschlagsdatei existiert schon: %s" % pfad.name)
    return {"ok": True, "datei": "berichte/%s/%s" % (VORSCHLAGS_ORDNER, pfad.name)}


__all__ = ["bereite_vor", "uebernehmen", "verwerfen", "freigeben", "AktionsSpeicher",
           "setze_dirty", "ist_dirty", "export_gesperrt", "setze_sauber",
           "schreibe_vorschlag", "POOL_STATUS", "DIRTY", "SAUBER"]
