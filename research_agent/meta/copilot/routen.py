"""HTTP-Routen des Copilot-Modus im bestehenden Review-Server.

`review_ui` ruft `behandle` fuer `/copilot` und `/api/copilot/...` auf. Hier
gibt es keinen Modellaufruf: Aktionskarten entstehen per Hand (Test-Endpunkt)
oder spaeter aus `dialog.py`; geschrieben wird nur ueber `aktionen.uebernehmen`.

Schreibende Aufrufe verlangen `Content-Type: application/json`: ein Formular
einer fremden Seite kann das nicht senden.
"""
from __future__ import annotations

import re
from urllib.parse import unquote

from .. import review
from . import aktionen as A
from . import copilot_ui, dialog, kontext, neupoolen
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


def _status(lauf) -> dict:
    zustand = review.lade_review(lauf.verzeichnis)
    gesperrt, grund = A.export_gesperrt(zustand)
    ok, audit_grund, anzahl, letzter = _zust(lauf)["audit"].pruefe()
    return {"pool_status": zustand.get(A.POOL_STATUS) or A.SAUBER,
            "dirty": A.ist_dirty(zustand), "dirty_grund": zustand.get("pool_dirty_grund", ""),
            "export_gesperrt": gesperrt, "export_hinweis": grund,
            "audit": {"ok": ok, "grund": audit_grund, "eintraege": anzahl,
                      "letzter_hash": letzter},
            "offene_karten": len(_zust(lauf)["speicher"].offene()),
            "neupoolen": dict(_zust(lauf)["neu"], laeuft=neupoolen.laeuft())}


def _starte_neupoolen(lauf) -> tuple:
    z = _zust(lauf)["neu"]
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


def _n_beleg_fehlt(zustand: dict, tool, args) -> str:
    """Karten von Hand: ein geaendertes n braucht eine markierte Stelle."""
    if tool != "update_study_row" or not isinstance(args, dict):
        return ""
    n = args.get("n")
    if isinstance(n, bool) or not isinstance(n, int) or args.get("n_quote"):
        return ""                        # die Schemapruefung meldet den Rest
    zeilen = [z for z in zustand.get("zeilen") or []
              if str(z.get("pmcid")) == str(args.get("pmcid"))]
    if (len(zeilen) == 1 and zeilen[0].get("n") != n
            and not A.steht_als_zahl(n, str(args.get("source_quote") or ""))):
        return "n = %d ist neu: markiere im Volltext die Stelle mit n" % n
    return ""


def behandle(h, lauf, methode: str, pfad: str) -> bool:
    """True, wenn die Route hier behandelt wurde."""
    if methode == "GET":
        if pfad == "/copilot":
            h._sende(copilot_ui.seite(lauf.lauf))
            return True
        if pfad == "/api/copilot/status":
            h._json(_status(lauf))
            return True
        if pfad == "/api/copilot/liste":
            h._json({"studien": kontext.liste(h._zustand(), lauf.db_pfad,
                                              lauf.verzeichnis)})
            return True
        if pfad == "/api/copilot/aktionen":
            h._json({"aktionen": _zust(lauf)["speicher"].offene()})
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
        grund = _n_beleg_fehlt(zustand, body.get("tool"), body.get("args"))
        if grund:
            h._json({"ok": False, "fehler": grund}, 400)
            return True
        erg = A.bereite_vor(zustand, body.get("tool"), body.get("args"),
                            db_pfad=lauf.db_pfad)
        if not erg["ok"]:
            h._json(erg, 400)
            return True
        erg["aktion"]["quelle"] = "hand"
        h._json({"ok": True, "aktion": z["speicher"].lege_ab(erg["aktion"])})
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
        try:
            erg = dialog.frage_stellen(
                h._zustand(), pmcid, body.get("text"), db_pfad=lauf.db_pfad,
                verzeichnis=lauf.verzeichnis,
                verlauf=z["verlauf"].setdefault(pmcid, []), speicher=z["speicher"],
                llm_fn=z["llm_fn"], markierung=body.get("zitat"))
        finally:
            z["frage_sperre"].release()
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
