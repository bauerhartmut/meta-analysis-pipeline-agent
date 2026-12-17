"""Neu-Pooling eines fertigen Laufs nach Copilot-Aenderungen (ohne Modell).

Rechnet Pooling, R-metafor-Gegenrechnung, Validierung und Bericht aus
`review.json`, `begriffe.json`, `lauf.json` und der Lauf-DB neu. Es gibt keinen
Modellaufruf (`llm=None`); `orchestrator.py` bleibt unveraendert, es wird nur
`finalisiere` aufgerufen.

Vorher wird `berichte/vorversion_<Zeitstempel>/` angelegt. Die Freigaben
kommen aus `review.json` (dort steht die Zeile nach einer Copilot-Aenderung
auf `offen`), nicht aus der DB-Tabelle der Entscheidungen.
`lauf.json` wird aus dem Speicherabbild des Laufs rekonstruiert; weicht das
Ergebnis vom Original ab, bleibt das Original erhalten (Plan B).
"""
from __future__ import annotations

import asyncio
import json
import shutil
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional

from .. import review
from . import sperre

_SCHLOSS = threading.Lock()
_NICHT_SICHERN = {review.REVIEW_DATEI, "copilot_audit_log.jsonl"}


def laeuft() -> bool:
    return _SCHLOSS.locked()


def _lies(pfad: Path) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def _eingaben(berichte: Path) -> dict:
    """Die Eingaben von `finalisiere`, soweit sie auf der Platte stehen."""
    lauf = _lies(berichte / "lauf.json")
    ergebnis = _lies(berichte / "lauf_ergebnis.json")
    begriffe = _lies(berichte / "begriffe.json")
    suche = lauf.get("suche") or {}
    kandidaten = lauf.get("kandidaten") or []
    gk = {str(g.get("pmcid")): g for g in lauf.get("gatekeeper") or []}
    geprueft: List[dict] = []
    for k in kandidaten:
        e = dict(k)
        e.update({x: v for x, v in (gk.get(str(k.get("pmcid"))) or {}).items()
                  if x != "pmcid"})
        geprueft.append(e)
    return {
        "topic": lauf["topic"], "forschungsfrage": lauf["forschungsfrage"],
        "pico": lauf.get("pico") or {}, "query": lauf.get("query") or "",
        "suchstring": {"quelle": lauf.get("query_quelle")},
        "suchergebnis": {
            "q1": suche.get("q1"), "q2": suche.get("q2"),
            "ueberschneidung": suche.get("ueberschneidung"),
            "nach_deduplizierung": suche.get("nach_deduplizierung"),
            "datenbank": lauf.get("datenbank", ""),
            "abgerufen": lauf.get("abgerufen", ""),
            "treffer_gesamt": lauf.get("treffer_gesamt")},
        "geprueft": geprueft,
        # Nur Zaehler fuer lauf_ergebnis.json (Stufen des Flusses).
        "gewaehlt": [None] * int(ergebnis.get("eingeschlossen") or 0),
        "geeignet": [None] * int(ergebnis.get("geeignet") or 0),
        "kandidaten": [None] * int(lauf.get("exportiert") or 0),
        "begriffe": begriffe,
        "quellen": {("pmc:%s" % e["pmcid"]): " ".join(
            [e.get("title") or "", e.get("abstract") or ""])
            for e in geprueft if e.get("pmcid")},
        "stats": {"total_calls": lauf.get("modellaufrufe_gesamt", 0),
                  "total_tokens": lauf.get("tokens_gesamt", 0)},
        "retries": lauf.get("retries") or [],
        "protokoll": lauf.get("protokoll") or "",
    }


def _entscheidungen(zustand: dict) -> Dict[str, dict]:
    """Freigaben aus review.json: eine offene Zeile ist keine Zustimmung."""
    return {str(z.get("row_id")): {"entscheidung": z.get("entscheidung") or review.OFFEN}
            for z in zustand.get("zeilen") or []}


def _sichere(berichte: Path) -> Path:
    ziel = berichte / ("vorversion_%s" % time.strftime("%Y%m%d_%H%M%S"))
    ziel.mkdir()
    for p in berichte.iterdir():
        if p.is_file() and p.name not in _NICHT_SICHERN:
            shutil.copy2(p, ziel / p.name)
    return ziel


async def _rechne(verzeichnis: Path, berichte: Path, db_pfad: str, ein: dict,
                  zustand: dict, mit_r: bool, log) -> dict:
    from ... import database
    from .. import orchestrator as O

    db = database.Database(str(db_pfad))
    review.init(db)
    korrekturen = O._korrekturen(zustand)
    vorpruefung = await O.pruefe_zeilen(
        db, ein["topic"], ein["begriffe"], ein["quellen"], llm=None,
        pico=ein["pico"], korrekturen=korrekturen, log=log)
    return await O.finalisiere(
        db, verzeichnis, berichte, None, mit_r, topic=ein["topic"],
        forschungsfrage=ein["forschungsfrage"], pico=ein["pico"],
        query=ein["query"], suchstring=ein["suchstring"],
        suchergebnis=ein["suchergebnis"], geprueft=ein["geprueft"],
        gewaehlt=ein["gewaehlt"], geeignet=ein["geeignet"],
        kandidaten=ein["kandidaten"], begriffe=ein["begriffe"],
        quellen=ein["quellen"], stats=ein["stats"], retries=ein["retries"],
        protokoll=ein["protokoll"], quarantaene=[], vorpruefung=vorpruefung,
        modus="hybrid", entscheidungen=_entscheidungen(zustand), log=log)


def neu_poolen(verzeichnis, db_pfad: str, *, mit_r: bool = True,
               log=lambda *_: None) -> dict:
    """{"ok", "sauber", "gruende", "vorversion", "lauf_json_erhalten", ...}."""
    if not _SCHLOSS.acquire(blocking=False):
        return {"ok": False, "fehler": "Neu-Pooling laeuft bereits"}
    try:
        verzeichnis = Path(verzeichnis)
        berichte = verzeichnis / "berichte"
        try:
            ein = _eingaben(berichte)
        except (OSError, KeyError, ValueError) as exc:
            return {"ok": False, "fehler": "Eingaben fehlen: %r" % (exc,)}
        zustand = review.lade_review(verzeichnis)
        alt_lauf = (berichte / "lauf.json").read_text(encoding="utf-8")
        vorversion = _sichere(berichte)
        try:
            zus = asyncio.run(_rechne(verzeichnis, berichte, db_pfad, ein,
                                      zustand, mit_r, log))
        except Exception as exc:    # noqa: BLE001 - Rechenfehler melden
            return {"ok": False, "fehler": "Neu-Pooling fehlgeschlagen: %r" % (exc,),
                    "vorversion": str(vorversion)}
        erhalten = False
        neu_lauf = _lies(berichte / "lauf.json")
        alt = json.loads(alt_lauf)
        # `freigaben` darf sich aendern (Zaehler der Freigaben), der Pfad
        # bleibt der des Originals. Jede andere Abweichung: Plan B.
        neu_lauf["verzeichnis"] = alt.get("verzeichnis", neu_lauf.get("verzeichnis"))
        abweichung = sorted(k for k in set(alt) | set(neu_lauf)
                            if k != "freigaben" and alt.get(k) != neu_lauf.get(k))
        if abweichung:
            (berichte / "lauf.json").write_text(alt_lauf, encoding="utf-8")
            erhalten = True
            try:
                from .. import manuscript
                manuscript.schreibe_manuskript(
                    verzeichnis, ein["topic"], ein["forschungsfrage"],
                    dict(ein["pico"]), query=ein["query"],
                    protokoll=ein["protokoll"])
            except Exception as exc:    # noqa: BLE001
                return {"ok": False, "fehler": "Manuskript: %r" % (exc,),
                        "vorversion": str(vorversion)}
        else:
            (berichte / "lauf.json").write_text(
                json.dumps(neu_lauf, ensure_ascii=False, indent=2),
                encoding="utf-8")
        sauber, gruende = sperre.nach_abschluss(verzeichnis)
        # Offene Zeilen (z. B. nach einer Copilot-Aenderung) sind nicht im Pool.
        offen = sorted({str(z.get("pmcid")) for z in zustand.get("zeilen") or []
                        if (z.get("entscheidung") or review.OFFEN) not in review.FREIGABEN
                        and z.get("entscheidung") != review.ABGELEHNT})
        return {"ok": True, "offene_studien": offen, "sauber": sauber, "gruende": gruende,
                "vorversion": str(vorversion), "lauf_json_erhalten": erhalten, "lauf_json_abweichung": abweichung,
                "k": zus.get("gepoolt"), "r": zus.get("r"), "i2": zus.get("i2"),
                "max_abweichung_r": zus.get("max_abweichung_r")}
    finally:
        _SCHLOSS.release()


__all__ = ["neu_poolen", "laeuft"]
