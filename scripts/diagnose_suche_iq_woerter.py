"""Zweite Messung: einzelne Woerter statt langer Phrasen.

Zeigt, ob die Phrase selbst das Problem ist und welche Abfrage die Frage
trifft. Nur Trefferzahlen, kein Modell, kein Lauf.
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

SUCHE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
OA = "OPEN_ACCESS:Y AND HAS_FT:Y"
IQ = ('(TITLE_ABS:"IQ" OR TITLE_ABS:"intelligence" OR TITLE_ABS:"cognitive ability" '
      'OR TITLE_ABS:"cognitive function" OR TITLE_ABS:"cognitive test")')
SCHULE = ('(TITLE_ABS:"academic achievement" OR TITLE_ABS:"school performance" '
          'OR TITLE_ABS:"school grades" OR TITLE_ABS:"educational attainment" '
          'OR TITLE_ABS:"school achievement" OR TITLE_ABS:"academic performance")')

ABFRAGEN = [
    ("1  Phrase \"high early childhood IQ\", ohne Filter",
     'TITLE_ABS:"high early childhood IQ"'),
    ("2  Phrase \"early childhood IQ\", ohne Filter",
     'TITLE_ABS:"early childhood IQ"'),
    ("3  Phrase \"childhood IQ\"",
     'TITLE_ABS:"childhood IQ"'),
    ("4  Woerter: childhood UND IQ",
     'TITLE_ABS:childhood AND TITLE_ABS:IQ'),
    ("5  Woerter: childhood UND IQ UND Outcome",
     'TITLE_ABS:childhood AND TITLE_ABS:IQ AND ' + SCHULE),
    ("6  Vorschlag: IQ UND Schulleistung, mit Filtern",
     IQ + " AND " + SCHULE + " AND " + OA),
    ("7  Vorschlag ohne OPEN_ACCESS/HAS_FT",
     IQ + " AND " + SCHULE),
    ("8  Vorschlag mit RCT-Filter",
     IQ + " AND " + SCHULE + ' AND PUB_TYPE:"Randomized Controlled Trial" AND ' + OA),
    ("9  Vorschlag mit Kohorten/Beobachtung",
     IQ + " AND " + SCHULE + ' AND PUB_TYPE:"Journal Article" AND ' + OA),
    ("10 nur IQ-Gruppe", IQ + " AND " + OA),
    ("11 nur Schul-Gruppe", SCHULE + " AND " + OA),
]


def zahl(query: str, versuche: int = 3, timeout: int = 90) -> int:
    ziel = SUCHE + "?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "pageSize": 1, "resultType": "lite"})
    letzter = ""
    for i in range(versuche):
        anfrage = urllib.request.Request(
            ziel, headers={"User-Agent": "meta-analysis-studio/1.0"})
        try:
            with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
                daten = json.loads(antwort.read().decode("utf-8"))
            return int(daten.get("hitCount") or 0)
        except Exception as exc:
            letzter = repr(exc)
            time.sleep(2 + 2 * i)
    raise RuntimeError(f"Europe PMC antwortet nicht ({letzter})")


def main() -> None:
    for name, query in ABFRAGEN:
        try:
            print(f"{name}: {zahl(query)}")
        except Exception as exc:
            print(f"{name}: FEHLER {exc}")
        print(f"    {query}", flush=True)
        time.sleep(1.5)


if __name__ == "__main__":
    main()
