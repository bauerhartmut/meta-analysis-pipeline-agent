"""HTTP-Routen des Copilot-Modus im bestehenden Review-Server.

`review_ui` ruft `behandle` fuer `/copilot` und `/api/copilot/...` auf. Hier
gibt es keinen Modellaufruf: Aktionskarten entstehen per Hand (Test-Endpunkt)
oder spaeter aus `dialog.py`; geschrieben wird nur ueber `aktionen.uebernehmen`.

Schreibende Aufrufe verlangen `Content-Type: application/json`: ein Formular
einer fremden Seite kann das nicht senden.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from urllib.parse import unquote

from .. import review
from . import aktionen as A
from . import angaben, copilot_ui, dialog, kontext, neupoolen
import threading
from .audit import AuditLog

_AKTION = re.compile(r"/api/copilot/aktion/([0-9a-f]{6,64})/(uebernehmen|verwerfen)")
_STUDIE = re.compile(r"PMC\d{4,9}")


def _zust(lauf) -> dict:
    z = getattr(lauf, "_copilot", None)
    if z is None:
        z = {"speicher": A.AktionsSpeicher(), "audit": AuditLog(lauf.verzeichnis),
             "neu": {"laeuft": False, "ergebnis": None}, "verlauf": {},
             "frage_sperre": threading.Lock(), "llm_fn": None}
        lauf._copilot = z
    return z


def _nie_gerechnet(lauf) -> bool:
    """Wartender Lauf ohne erstes Ergebnis: den rechnet nur die Freigabe-Route."""
    return (getattr(lauf, "bei_freigabe", None) is not None
            and not (Path(lauf.verzeichnis) / "berichte" / "lauf.json").is_file())


def _bericht(lauf, gesperrt: bool):
    """Kennzahlen des fertigen Berichts; None, solange es keinen gueltigen gibt."""
    berichte = Path(lauf.verzeichnis) / "berichte"
    if gesperrt or not (berichte / "metaanalyse_volltext.md").is_file():
        return None
    try:
        e = json.loads((berichte / "lauf_ergebnis.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        e = {}
    return {"k": e.get("gepoolt"), "r": e.get("r"), "g": e.get("g")}


def _status(lauf) -> dict:
    zustand = review.lade_review(lauf.verzeichnis)
    gesperrt, grund = A.export_gesperrt(zustand)
    ok, audit_grund, anzahl, letzter = _zust(lauf)["audit"].pruefe()
    return {"pool_status": zustand.get(A.POOL_STATUS) or A.SAUBER,
            "dirty": A.ist_dirty(zustand), "dirty_grund": zustand.get("pool_dirty_grund", ""),
            "export_gesperrt": gesperrt, "export_hinweis": grund,
            "nie_gerechnet": _nie_gerechnet(lauf), "bericht": _bericht(lauf, gesperrt),
            "audit": {"ok": ok, "grund": audit_grund, "eintraege": anzahl,
                      "letzter_hash": letzter},
            "offene_karten": len(_zust(lauf)["speicher"].offene()),
            "neupoolen": dict(_zust(lauf)["neu"], laeuft=neupoolen.laeuft())}


def _starte_neupoolen(lauf) -> tuple:
    z = _zust(lauf)["neu"]
    if _nie_gerechnet(lauf):
        return {"ok": False, "fehler": "Dieser Lauf wurde noch nie gerechnet. Das startet der "
                "Mensch mit dem Knopf 'Metaanalyse berechnen' oben auf der Seite."}, 409
    if neupoolen.laeuft() or z["laeuft"]:
        return {"ok": False, "fehler": "Neu-Pooling laeuft bereits"}, 409
    z.update(laeuft=True, ergebnis=None)

    def arbeit():
        try:
            z["ergebnis"] = neupoolen.neu_poolen(lauf.verzeichnis, lauf.db_pfad)
        except Exception as exc:       # noqa: BLE001 - Status statt Absturz
            z["ergebnis"] = {"ok": False, "fehler": repr(exc)}
        finally:
            z["laeuft"] = False

    threading.Thread(target=arbeit, daemon=True).start()
    return {"ok": True, "gestartet": True}, 202


def _db_protokoll(lauf):
    def schreibe(row_id: str, entscheidung: str, notiz: str) -> None:
        from .. import review_ui

        db = review_ui._db(lauf.db_pfad)
        if db is not None:
            review.speichere_entscheidung(db, lauf.lauf, row_id, entscheidung, notiz)
    return schreibe


def _strom_antwort(h):
    """Beginnt eine Antwort aus JSON-Zeilen und gibt die Sendefunktion zurueck."""
    h.send_response(200)
    h.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
    h.send_header("Cache-Control", "no-store")
    h.send_header("Connection", "close")
    h.end_headers()
    h.close_connection = True
    weg = []

    def melde(ereignis: dict) -> None:
        if weg:
            return
        try:
            h.wfile.write((json.dumps(ereignis, ensure_ascii=False, default=str) + "\n")
                          .encode("utf-8"))
            h.wfile.flush()
        except OSError:                # Seite geschlossen: zu Ende rechnen, nur still
            weg.append(True)
    return melde


def behandle(h, lauf, methode: str, pfad: str) -> bool:
    """True, wenn die Route hier behandelt wurde."""
    if methode == "GET":
        if pfad == "/copilot":
            h._sende(copilot_ui.seite(lauf.lauf))
            return True
        if pfad == "/api/copilot/status":
            h._json(_status(lauf))
            return True
        if pfad == "/api/copilot/bericht":
            from .. import review_markdown

            gesperrt, grund = A.export_gesperrt(h._zustand())
            if _bericht(lauf, gesperrt) is None:
                h._json({"fehler": grund or "noch kein Bericht"}, 409 if gesperrt else 404)
                return True
            h._sende(review_markdown.text_zu_html((
                Path(lauf.verzeichnis) / "berichte" / "metaanalyse_volltext.md").read_text(
                    encoding="utf-8")).replace("<title>Vorschau", "<title>Bericht", 1))
            return True
        if pfad == "/api/copilot/liste":
            h._json({"studien": kontext.liste(h._zustand(), lauf.db_pfad,
                                              lauf.verzeichnis)})
            return True
        if pfad == "/api/copilot/aktionen":
            h._json({"aktionen": angaben.fuer_karten(
                h._zustand(), _zust(lauf)["speicher"].offene(), lauf.db_pfad)})
            return True
        if pfad == "/api/copilot/metriken":
            h._json(dialog.metriken(lauf.verzeichnis))
            return True
        if pfad.startswith("/api/copilot/verlauf/"):
            pmcid = unquote(pfad[len("/api/copilot/verlauf/"):]).upper()
            if not _STUDIE.fullmatch(pmcid):
                h._json({"fehler": "keine PMC-Nummer"}, 400)
                return True
            h._json({"verlauf": _zust(lauf)["verlauf"].get(pmcid, [])})
            return True
        if pfad.startswith("/api/copilot/volltext/"):
            pmcid = unquote(pfad[len("/api/copilot/volltext/"):]).upper()
            if not _STUDIE.fullmatch(pmcid):
                h._json({"fehler": "keine PMC-Nummer"}, 400)
                return True
            daten = kontext.lade_volltext(h._zustand(), pmcid, lauf.db_pfad)
            h._json(daten, 404 if "fehler" in daten else 200)
            return True
        if pfad.startswith("/api/copilot/studie/"):
            pmcid = unquote(pfad[len("/api/copilot/studie/"):]).upper()
            if not _STUDIE.fullmatch(pmcid):
                h._json({"fehler": "keine PMC-Nummer"}, 400)
                return True
            daten = kontext.lade_kontext(h._zustand(), pmcid, lauf.db_pfad,
                                         lauf.verzeichnis)
            if "fehler" not in daten:
                daten.update(angaben.baue(daten, angaben.volltext(
                    h._zustand(), pmcid, lauf.db_pfad)))
            h._json(daten, 404 if "fehler" in daten else 200)
            return True
        return False

    if methode != "POST" or not (pfad.startswith("/api/copilot/")):
        return False
    if "application/json" not in (h.headers.get("Content-Type") or "").lower():
        h._json({"fehler": "Content-Type application/json erforderlich"}, 415)
        return True
    z = _zust(lauf)
    if pfad == "/api/copilot/aktion":
        body = h._rumpf()
        zustand = h._zustand()
        erg = A.bereite_vor(zustand, body.get("tool"), body.get("args"),
                            db_pfad=lauf.db_pfad)
        if not erg["ok"]:
            h._json(erg, 400)
            return True
        erg["aktion"]["quelle"] = "hand"
        h._json({"ok": True, "aktion": z["speicher"].lege_ab(erg["aktion"])})
        return True
    if pfad == "/api/copilot/freigeben":
        body = h._rumpf()
        erg = A.freigeben(lauf.verzeichnis, str(body.get("row_id") or ""),
                          body.get("erwartet") or {}, z["audit"], db_pfad=lauf.db_pfad,
                          notiz=body.get("notiz") or "",
                          trotz_befund=body.get("trotz_befund") is True,
                          db_protokoll=_db_protokoll(lauf))
        h._json(erg, 200 if erg.get("ok") else 409)
        return True
    if pfad == "/api/copilot/stelle":
        body = h._rumpf()
        pmcid = str(body.get("pmcid") or "").upper()
        if not _STUDIE.fullmatch(pmcid):
            h._json({"fehler": "keine PMC-Nummer"}, 400)
            return True
        h._json(angaben.stelle(angaben.volltext(h._zustand(), pmcid, lauf.db_pfad),
                               str(body.get("zitat") or "")[:2000]))
        return True
    if pfad == "/api/copilot/frage":
        body = h._rumpf()
        pmcid = str(body.get("pmcid") or "").upper()
        if not _STUDIE.fullmatch(pmcid):
            h._json({"ok": False, "fehler": "keine PMC-Nummer"}, 400)
            return True
        if not z["frage_sperre"].acquire(blocking=False):
            h._json({"ok": False, "fehler": "es laeuft schon eine Modellanfrage"}, 409)
            return True
        melde = _strom_antwort(h) if body.get("strom") is True else None
        try:
            erg = dialog.frage_stellen(
                h._zustand(), pmcid, body.get("text"), db_pfad=lauf.db_pfad,
                verzeichnis=lauf.verzeichnis,
                verlauf=z["verlauf"].setdefault(pmcid, []), speicher=z["speicher"],
                llm_fn=z["llm_fn"], markierung=body.get("zitat"),
                bild=body.get("bild"), melde=melde,
                modell=body.get("modell"),
                poolen=lambda: _starte_neupoolen(lauf), db_protokoll=_db_protokoll(lauf))
        except Exception as exc:       # noqa: BLE001 - im Strom gibt es keinen Status mehr
            if melde is None:
                raise
            erg = {"ok": False, "fehler": "Fehler: %r" % (exc,)}
        finally:
            z["frage_sperre"].release()
        if melde is not None:
            melde(dict(erg, typ="ende"))
            return True
        h._json(erg, 200 if erg.get("ok") else 502)
        return True
    if pfad == "/api/copilot/neupoolen":
        antwort, code = _starte_neupoolen(lauf)
        h._json(antwort, code)
        return True
    if pfad == "/api/copilot/vorschlag":
        erg = A.schreibe_vorschlag(lauf.verzeichnis, h._rumpf())
        h._json(erg, 200 if erg["ok"] else 400)
        return True
    m = _AKTION.fullmatch(pfad)
    if m:
        karte = z["speicher"].hole(m.group(1))
        if karte is None:
            h._json({"ok": False, "fehler": "unbekannte Karte (nach einem Neustart "
                                           "des Servers sind Karten weg)"}, 404)
            return True
        if m.group(2) == "verwerfen":
            erg = A.verwerfen(karte)
        else:
            erg = A.uebernehmen(lauf.verzeichnis, karte, z["audit"],
                                db_pfad=lauf.db_pfad,
                                db_protokoll=_db_protokoll(lauf))
        erg = dict(erg, karte_status=karte["status"])
        dialog.protokolliere(lauf.verzeichnis, {
            "ereignis": "karte", "aktion_id": karte["id"], "pmcid": karte["pmcid"],
            "quelle": karte.get("quelle", "hand"), "tool": karte["tool"],
            "status": karte["status"], "fehler": (erg.get("fehler") or "")[:200]})
        h._json(erg, 200 if erg.get("ok") else 409)
        return True
    return False


__all__ = ["behandle"]
