"""Bibliografie eines Laufs aus Europe PMC nachladen (0 Modellaufrufe).

Der Demo-Ordner `data/meta_nachbau/ui_demo_20261210` traegt keine Autoren,
Titel, Jahre, Journale oder Kennungen: `review.json` nennt als Titel nur den
PMCID, `berichte/lauf.json` fehlt, `meta_publications` ist leer. Dieses Skript
holt die Angaben einmalig aus der Europe-PMC-REST-API - ein Abruf je PMCID,
nur lesend im Netz - und schreibt sie an zwei Stellen:

1. `lauf.db` -> `meta_publications` (Autoren stehen dort nicht; sie stehen in
   `lauf.json`, wie ein echter Lauf sie schreibt).
2. `berichte/lauf.json` -> Kandidatenliste mit `authors`, `title`, `journal`,
   `year`, `doi`, `pmid`, dazu Trefferzahl und Suchstrings aus `review.json`.

Jede Zeile nennt die Quelle; was Europe PMC nicht kennt, bleibt leer und wird
als "nicht gefunden" gemeldet - nichts wird aus dem Gedaechtnis ergaenzt.

Aufruf:

    PYTHONPATH=. .venv/bin/python scripts/importiere_demo_bibliografie.py \
        data/meta_nachbau/ui_demo_20261210
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Dict, List

from research_agent.database import Database
from research_agent.meta import literature, review
from research_agent.meta.studies import ensure_study_schema, register_publication

LAUF_DATEI = "lauf.json"


def pmcids(zustand: dict) -> List[str]:
    """Alle PMCIDs der Studien im Zwischenstand, ohne Dubletten."""
    ids: List[str] = []
    for eintrag in (zustand.get("zeilen") or []) + (zustand.get("abstinenz") or []):
        if not isinstance(eintrag, dict):
            continue
        kennung = str(eintrag.get("pmcid") or eintrag.get("source_id") or "")
        kennung = kennung.split(":")[-1]
        if kennung.upper().startswith("PMC") and kennung not in ids:
            ids.append(kennung)
    return ids


def hole_mehrere(ids: List[str]) -> Dict[str, Dict]:
    """Metadaten vieler PMCIDs in moeglichst wenigen Abrufen.

    Europe PMC beantwortet eine ODER-Abfrage mit allen Kennungen in einem
    Aufruf; das ist schneller und schont das Rate-Limit. Zurueck kommt ein
    Index nach PMCID (Grossbuchstaben).
    """
    query = " OR ".join("PMCID:%s" % kennung for kennung in ids)
    antwort = literature.suche(query, page_size=max(25, len(ids) + 5))
    aus: Dict[str, Dict] = {}
    for kandidat in antwort.get("kandidaten") or []:
        pmcid = str(kandidat.get("pmcid") or "").upper()
        if pmcid:
            aus[pmcid] = kandidat
    return aus


def hole(pmcid: str) -> Dict:
    """Metadaten eines einzelnen PMCID; {} wenn nicht gefunden."""
    return hole_mehrere([pmcid]).get(pmcid.upper(), {})


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verzeichnis", help="Lauf-Verzeichnis mit berichte/review.json")
    parser.add_argument("--pause", type=float, default=0.4,
                        help="Sekunden zwischen zwei Abrufen (Standard 0,4)")
    args = parser.parse_args(argv)

    basis = Path(args.verzeichnis)
    zustand = review.lade_review(basis)
    ids = pmcids(zustand)
    if not ids:
        print("Keine PMCIDs in %s/berichte/review.json" % basis)
        return 2

    db = Database(str(basis / "lauf.db"))
    ensure_study_schema(db)

    print("%d PMCIDs aus review.json" % len(ids))
    gefunden = hole_mehrere(ids)
    print("Europe PMC: %d Treffer in einem Abruf" % len(gefunden))
    kandidaten: List[Dict] = []
    fehlt: List[str] = []
    for nummer, pmcid in enumerate(ids, 1):
        kandidat = gefunden.get(pmcid.upper())
        if not kandidat:
            kandidat = hole(pmcid)          # Einzelabruf nur fuer den Rest
        if not kandidat:
            fehlt.append(pmcid)
            print("%3d/%d %-12s nicht gefunden" % (nummer, len(ids), pmcid))
            continue
        eintrag = {
            "pmcid": pmcid,
            "pmid": str(kandidat.get("pmid") or ""),
            "doi": str(kandidat.get("doi") or ""),
            "title": " ".join(str(kandidat.get("title") or "").split()),
            "year": int(kandidat.get("year") or 0),
            "journal": " ".join(str(kandidat.get("journal") or "").split()),
            "authors": str(kandidat.get("authors") or ""),
        }
        kandidaten.append(eintrag)
        register_publication(
            db, publication_id="pmc:" + pmcid, doi=eintrag["doi"],
            pmid=eintrag["pmid"], title=eintrag["title"],
            year=eintrag["year"], journal=eintrag["journal"],
            source_id=pmcid)
        print("%3d/%d %-12s %s (%s) %s" % (
            nummer, len(ids), pmcid, eintrag["year"],
            eintrag["journal"][:40] or "kein Journal", eintrag["doi"]))
        if args.pause:
            time.sleep(args.pause)

    suche = zustand.get("suche") or {}
    lauf = {
        "topic": zustand.get("topic") or zustand.get("lauf") or basis.name,
        "forschungsfrage": zustand.get("forschungsfrage") or "",
        "modus": zustand.get("modus") or "hybrid",
        "datenbank": "Europe PMC REST (search, resultType=core)",
        "abgerufen": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "treffer_gesamt": suche.get("q1_treffer"),
        "exportiert": len(ids),
        "suche": suche,
        "kandidaten": kandidaten,
        "quelle": "scripts/importiere_demo_bibliografie.py (Europe PMC REST)",
    }
    ziel = basis / "berichte" / LAUF_DATEI
    ziel.write_text(json.dumps(lauf, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8")
    print("\n%d von %d Studien belegt, %d ohne Treffer" %
          (len(kandidaten), len(ids), len(fehlt)))
    if fehlt:
        print("ohne Treffer: " + ", ".join(fehlt))
    print("geschrieben: %s und meta_publications in %s" %
          (ziel, basis / "lauf.db"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
