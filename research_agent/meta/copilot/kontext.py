"""Kontext je Studie fuer den Copilot: Zeilen, Regel-V-Signale, Verworfenes,
Volltext-Ausschnitt. Nur lesend.

Die Regel-V-Signale (`gleichstand`, `latent`) stehen nicht in `review.json`.
Sie entstehen im Zieltor (`_zielzeilen`) und werden hier fuer den ganzen Lauf
einmal gerechnet und gemerkt (Schluessel: Datenbank und Begriffe nach Datum).
Fehlt `begriffe.json`, ist die Antwort ausdruecklich "nicht verfuegbar", nie
eine leere Liste, die wie "kein Gleichstand" aussaehe.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Dict, List, Optional

from .. import review

_CACHE: Dict[tuple, dict] = {}
ZEILEN_FELDER = ("row_id", "effect", "effect_type", "n", "n_quelle", "r_quelle",
                 "outcome", "comparison", "quote", "entscheidung", "notiz",
                 "ablehnungsgrund", "korrigiert", "messung_notiz", "verifikation",
                 "pruefung_befunde", "n_zitat", "quote_start")


def _mtime(pfad: Path) -> float:
    try:
        return pfad.stat().st_mtime
    except OSError:
        return -1.0


def _quellen(db_pfad: str) -> Dict[str, str]:
    """Titel plus Anfang des Volltexts je Studie (wie bei der Abnahme)."""
    from ...database import Database

    db = Database(str(db_pfad))
    con = sqlite3.connect("file:%s?mode=ro" % Path(db_pfad).as_posix(), uri=True)
    aus: Dict[str, str] = {}
    try:
        for sid, titel in con.execute("select id, title from sources"):
            rest = ""
            for (tid,) in con.execute(
                    "select id from source_texts where source_id=?", (sid,)):
                try:
                    rest = (db.read_source_text(tid) or "")[:5000]
                except Exception:               # noqa: BLE001 - fehlender Text
                    rest = ""
                if rest:
                    break
            aus[sid] = " ".join([titel or "", rest])
    finally:
        con.close()
    return aus


def regel_v(db_pfad: str, verzeichnis) -> dict:
    """{"verfuegbar", "hinweis", "je_quelle": {source_id: {...}}, "verworfen": {...}}."""
    begriffe_pfad = Path(verzeichnis) / "berichte" / "begriffe.json"
    if not db_pfad or not Path(db_pfad).exists():
        return {"verfuegbar": False, "hinweis": "keine Lauf-Datenbank",
                "je_quelle": {}, "verworfen": {}}
    if not begriffe_pfad.exists():
        return {"verfuegbar": False, "je_quelle": {}, "verworfen": {},
                "hinweis": "berichte/begriffe.json fehlt: Regel V nicht berechnet"}
    schluessel = (str(db_pfad), _mtime(Path(db_pfad)), _mtime(begriffe_pfad))
    if schluessel in _CACHE:
        return _CACHE[schluessel]
    try:
        from .. import orchestrator as O
        from ...database import Database

        begriffe = json.loads(begriffe_pfad.read_text(encoding="utf-8"))
        ziel, verworfen = O._zielzeilen(Database(str(db_pfad)), begriffe,
                                        _quellen(str(db_pfad)))
        je: Dict[str, dict] = {}
        for z in ziel:
            je[str(z.get("source_id"))] = {
                "zielzeile_id": str(z.get("id")), "effect": z.get("effect"),
                "gleichstand": z.get("gleichstand") or []}
        verw: Dict[str, List[dict]] = {}
        for v in verworfen:
            verw.setdefault(str(v.get("source_id")), []).append({
                "id": v.get("id"), "outcome": str(v.get("outcome") or "")[:120],
                "grund": str(v.get("grund") or "")})
        erg = {"verfuegbar": True, "hinweis": "", "je_quelle": je, "verworfen": verw,
               "schalter": {"vermerk": bool(O.GLEICHSTAND_VERMERK_AKTIV)}}
    except Exception as exc:                    # noqa: BLE001 - Anzeige, kein Gate
        erg = {"verfuegbar": False, "je_quelle": {}, "verworfen": {},
               "hinweis": "Regel V nicht berechnet: %r" % (exc,)}
    _CACHE.clear()                              # nur der aktuelle Stand zaehlt
    _CACHE[schluessel] = erg
    return erg


def _schlank(zeile: dict) -> dict:
    return {k: zeile.get(k) for k in ZEILEN_FELDER if k in zeile}


def liste(zustand: dict, db_pfad: str, verzeichnis) -> List[dict]:
    """Eine Zeile je Studie der Review, mit Kennzeichen fuer die Liste."""
    rv = regel_v(db_pfad, verzeichnis)
    gruppen: Dict[str, List[dict]] = {}
    for z in zustand.get("zeilen") or []:
        gruppen.setdefault(str(z.get("pmcid")), []).append(z)
    aus = []
    for pmcid, zeilen in gruppen.items():
        erste = zeilen[0]
        sig = rv["je_quelle"].get(str(erste.get("source_id")), {})
        aus.append({
            "pmcid": pmcid, "titel": str(erste.get("titel") or "")[:160],
            "jahr": erste.get("jahr"), "zeilen": len(zeilen),
            "effect": erste.get("effect"), "n": erste.get("n"),
            "entscheidung": str(erste.get("entscheidung") or review.OFFEN),
            "korrigiert": any(bool(z.get("korrigiert")) for z in zeilen),
            "gleichstand": len(sig.get("gleichstand") or []),
            "latent": any(a.get("latent") for a in sig.get("gleichstand") or [])})
    return aus


def _belege(db_pfad: str, ids: List[str]) -> Dict[str, dict]:
    """Zitat und n der Gleichstands-Alternativen (lesend, aus study_effects)."""
    aus: Dict[str, dict] = {}
    if not ids or not db_pfad or not Path(db_pfad).exists():
        return aus
    con = sqlite3.connect("file:%s?mode=ro" % Path(db_pfad).as_posix(), uri=True)
    try:
        for i in ids:
            try:
                z = con.execute("select quote, n from study_effects where id=?",
                                (str(i),)).fetchone()
            except sqlite3.Error:
                z = None
            if z:
                aus[str(i)] = {"quote": str(z[0] or "")[:400], "n": z[1]}
    finally:
        con.close()
    return aus


def lade_volltext(zustand: dict, pmcid: str, db_pfad: str) -> dict:
    """Der ganze Volltext, geteilt an der Belegstelle: {vor, beleg, nach}."""
    zeilen = [z for z in zustand.get("zeilen") or [] if str(z.get("pmcid")) == pmcid]
    if not zeilen:
        return {"fehler": "zu %s gibt es keine Zeile in der Review" % pmcid}
    erste = zeilen[0]
    try:
        from .. import review_ui

        _tid, text = review_ui._volltext(
            db_pfad, review_ui._kandidaten_ids(
                {"pmcid": pmcid, "text_id": erste.get("text_id")}, erste))
    except Exception as exc:                    # noqa: BLE001
        return {"fehler": "Volltext nicht lesbar: %r" % (exc,)}
    if not text:
        return {"fehler": "kein Volltext"}
    zitat = str(erste.get("quote") or "")
    start, ende = erste.get("quote_start"), erste.get("quote_end")
    if not (isinstance(start, int) and isinstance(ende, int)
            and 0 <= start < ende and text[start:ende] == zitat):
        start = text.find(zitat) if zitat else -1
        ende = start + len(zitat)
    if start < 0:
        return {"vor": text, "beleg": "", "nach": ""}
    return {"vor": text[:start], "beleg": text[start:ende], "nach": text[ende:]}


def lade_kontext(zustand: dict, pmcid: str, db_pfad: str, verzeichnis,
                 rand: int = 700) -> dict:
    """Alles, was das Modell und die Oberflaeche zu einer Studie sehen."""
    zeilen = [z for z in zustand.get("zeilen") or [] if str(z.get("pmcid")) == pmcid]
    if not zeilen:
        return {"fehler": "zu %s gibt es keine Zeile in der Review" % pmcid}
    erste = zeilen[0]
    quelle = str(erste.get("source_id") or "")
    rv = regel_v(db_pfad, verzeichnis)
    sig = rv["je_quelle"].get(quelle)
    regel = {"verfuegbar": rv["verfuegbar"], "hinweis": rv["hinweis"],
             "zielzeile_id": (sig or {}).get("zielzeile_id"),
             "gleichstand": [dict(g) for g in (sig or {}).get("gleichstand") or []],
             "in_review": [str(z.get("row_id")) for z in zeilen]}
    belege = _belege(db_pfad, [g.get("id") for g in regel["gleichstand"]])
    for g in regel["gleichstand"]:
        g.update(belege.get(str(g.get("id")), {}))
    regel["zielzeile_ist_review_zeile"] = (
        sig is not None and sig["zielzeile_id"] in regel["in_review"])
    verworfen = rv["verworfen"].get(quelle, [])
    text, ausschnitt = "", {"ausschnitt": "", "hinweis": "kein Volltext"}
    try:
        from .. import review_ui

        _tid, text = review_ui._volltext(
            db_pfad, review_ui._kandidaten_ids(
                {"pmcid": pmcid, "text_id": erste.get("text_id")}, erste))
        if text:
            ausschnitt = review.kontext_ausschnitt(
                text, erste.get("quote_start"), erste.get("quote_end"), rand)
            ausschnitt["html"] = review_ui.ausschnitt_html(
                ausschnitt.get("ausschnitt", ""), str(erste.get("quote") or ""))
    except Exception as exc:                    # noqa: BLE001
        ausschnitt = {"ausschnitt": "", "hinweis": "Volltext nicht lesbar: %r" % (exc,)}
    return {"pmcid": pmcid, "titel": erste.get("titel"), "jahr": erste.get("jahr"),
            "forschungsfrage": zustand.get("forschungsfrage") or "",
            "pico": dict(zustand.get("pico") or {}),
            "zeilen": [_schlank(z) for z in zeilen], "regel_v": regel,
            "verworfen": verworfen[:30], "verworfen_gesamt": len(verworfen),
            "volltext_ausschnitt": ausschnitt, "volltext_zeichen": len(text)}


__all__ = ["regel_v", "liste", "lade_kontext", "lade_volltext"]
