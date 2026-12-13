"""Warum findet die Suche der IQ-Frage 0 Treffer? Zahlen je Baustein.

Kein Modell, kein Lauf: jede Zeile ist eine Europe-PMC-Abfrage, nur die
Trefferzahl wird gelesen. Aufruf:

    python scripts/diagnose_suche_iq.py
"""

from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request

SUCHE = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

OA = "OPEN_ACCESS:Y AND HAS_FT:Y"
RCT = 'PUB_TYPE:"Randomized Controlled Trial"'

ABFRAGEN = [
    ("A  Abfrage des Laufs (alle Gruppen, UND)", 
     'TITLE_ABS:"school-age children" AND TITLE_ABS:"high early childhood IQ" '
     'AND TITLE_ABS:"low early childhood IQ" AND TITLE_ABS:"academic achievement" '
     "AND " + OA),
    ("B  wie A, aber ohne Comparisongruppe",
     'TITLE_ABS:"school-age children" AND TITLE_ABS:"high early childhood IQ" '
     'AND TITLE_ABS:"academic achievement" AND ' + OA),
    ("C  nur Intervention + Outcome",
     'TITLE_ABS:"high early childhood IQ" AND TITLE_ABS:"academic achievement" '
     "AND " + OA),
    ("D  Intervention ODER Comparison + Outcome",
     '(TITLE_ABS:"high early childhood IQ" OR TITLE_ABS:"low early childhood IQ") '
     'AND TITLE_ABS:"academic achievement" AND ' + OA),
    ("E  nur die Interventionsphrase",
     'TITLE_ABS:"high early childhood IQ" AND ' + OA),
    ("F  nur das Kernthema", 'TITLE_ABS:"early childhood IQ" AND ' + OA),
    ("G  nur der Outcome", 'TITLE_ABS:"academic achievement" AND ' + OA),
    ("H  G mit RCT-Filter", 'TITLE_ABS:"academic achievement" AND ' + RCT
     + " AND " + OA),
    ("I  wie C, ohne OPEN_ACCESS/HAS_FT",
     'TITLE_ABS:"high early childhood IQ" AND TITLE_ABS:"academic achievement"'),
    ("J  breit: kognitive Faehigkeit + Schulleistung",
     '(TITLE_ABS:"cognitive ability" OR TITLE_ABS:"intelligence" '
     'OR TITLE_ABS:"IQ") AND (TITLE_ABS:"academic achievement" '
     'OR TITLE_ABS:"school performance" OR TITLE_ABS:"school grades" '
     'OR TITLE_ABS:"educational attainment") AND ' + OA),
    ("K  wie J, mit RCT-Filter", 
     '(TITLE_ABS:"cognitive ability" OR TITLE_ABS:"intelligence" '
     'OR TITLE_ABS:"IQ") AND (TITLE_ABS:"academic achievement" '
     'OR TITLE_ABS:"school performance" OR TITLE_ABS:"school grades" '
     'OR TITLE_ABS:"educational attainment") AND ' + RCT + " AND " + OA),
    ("L  wie A, mit RCT-Filter",
     'TITLE_ABS:"school-age children" AND TITLE_ABS:"high early childhood IQ" '
     'AND TITLE_ABS:"low early childhood IQ" AND TITLE_ABS:"academic achievement" '
     "AND " + RCT + " AND " + OA),
    ("M  nur Population", 'TITLE_ABS:"school-age children" AND ' + OA),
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
        except Exception as exc:                 # Timeout, 5xx, JSON
            letzter = repr(exc)
            time.sleep(2 + 2 * i)
    raise RuntimeError(f"Europe PMC antwortet nicht ({letzter})")


def main() -> None:
    for name, query in ABFRAGEN:
        try:
            n = zahl(query)
            print(f"{name}: {n}")
        except Exception as exc:
            print(f"{name}: FEHLER {exc}")
        print(f"    {query}", flush=True)
        time.sleep(1.5)


if __name__ == "__main__":
    main()
