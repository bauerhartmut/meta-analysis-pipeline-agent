"""Read-only: wie viele Zeilen passieren das Outcome-Tor - alt und neu?

Kopie des Laufs in den Temp-Ordner, dort nur lesen. Kein Netz, kein Modell.

    python scripts/pruefe_outcome_tor.py data/IQundSchule/.../laeufe/20261213_203943

Tor 1 ist der Outcome-Vergleich (Wortlaut der Frage). Neu dazu kommen die
Messbegriffe der Outcome-Familie (`literature.outcome_synonyme`).
Die weiteren Tore (Intervention, Kontrollbedingung, Ereigniszahlen) zaehlen
mit, damit die Zahl im Bericht nicht mehr verspricht, als das Tor leistet.
"""

from __future__ import annotations

import asyncio
import collections
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.database import Database   # noqa: E402
from research_agent.meta import literature as L            # noqa: E402
from research_agent.meta import orchestrator as O         # noqa: E402
from research_agent.meta.reading import outcome_muster     # noqa: E402


def _kopie(quelle: Path) -> Path:
    ziel = Path(tempfile.mkdtemp(prefix="outcome_tor_")) / quelle.name
    shutil.copytree(quelle, ziel)
    return ziel


def _quellen(db) -> dict:
    aus = {}
    for zeile in db.get_study_effects() or []:
        kennung = zeile.get("source_id") or ""
        if kennung and kennung not in aus:
            text = db.get_source_text_for_source(kennung) or {}
            aus[kennung] = (db.read_source_text(text.get("id") or "") or "")[:6000]
    return aus


def _pico(lauf: Path) -> dict:
    datei = lauf / L.UEBERSETZUNG_CACHE
    if datei.is_file():
        return dict(json.loads(datei.read_text(encoding="utf-8")).get("pico") or {})
    return {}


def _tor1(rows, begriffe) -> int:
    """Nur der Outcome-Vergleich, ohne die weiteren Tore."""
    muster = outcome_muster(begriffe.get("outcome") or [])
    muster_en = L.muster_englisch(begriffe.get("outcome_englisch") or [])
    muster_mess = L.muster_englisch(begriffe.get("outcome_synonyme") or [])
    treffer = 0
    for zeile in rows:
        if str(zeile.get("extraction_kind") or "") == "deterministic_2x2":
            continue
        texte = (str(zeile.get("outcome") or ""), str(zeile.get("quote") or ""))
        ok = False
        for text in texte:
            if muster is not None and muster.search(text):
                ok = True
            if muster_en is not None and muster_en.search(text):
                ok = True
            if muster_mess is not None and muster_mess.search(text):
                ok = True
        if ok:
            treffer += 1
    return treffer


def main(pfad: str) -> int:
    quelle = Path(pfad)
    kopie = _kopie(quelle)
    db = Database(str(kopie / "lauf.db"))
    quellen = _quellen(db)
    pico = _pico(kopie)
    print("Lauf:", quelle.name)
    print("PICO (aus %s): %s" % (L.UEBERSETZUNG_CACHE, pico))
    alt = L.pico_begriffe(pico)
    alt["outcome_englisch"] = list(alt.get("outcome") or [])
    neu = asyncio.run(L.zweisprachige_begriffe(pico, None))
    rows = [z for z in db.get_study_effects() or []
            if str(z.get("extraction_kind") or "") != "deterministic_2x2"]
    print("Zeilen (ohne abgeleitete 2x2):", len(rows))
    print("Outcome-Woerter alt:", alt.get("outcome"))
    print("Outcome-Woerter neu:", neu.get("outcome_englisch"))
    print("Messbegriffe der Familie (%d):" % len(neu.get("outcome_synonyme") or []),
          neu.get("outcome_synonyme"))
    print("Tor 1 alt (Wortlaut):", _tor1(rows, alt))
    print("Tor 1 neu (Wortlaut + Familie):", _tor1(rows, neu))
    for name, begriffe in (("alt", alt), ("neu", neu)):
        zeilen, verworfen = O._zielzeilen(db, begriffe, quellen)
        gruende = collections.Counter(v.get("grund") for v in verworfen)
        print("[%s] Kandidaten: %d | Gruende: %s" % (name, len(zeilen),
                                                   gruende.most_common()))
    shutil.rmtree(kopie.parent, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else
                  "data/IQundSchule/iq-live-zweisprachig/laeufe/20261213_203943"))
