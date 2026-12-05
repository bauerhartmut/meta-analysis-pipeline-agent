"""Schritt 26: Abstention-Qualitaet auswerten (nur lesend).

Ein Agent darf nicht ueberall `unresolved` ausgeben und damit gut aussehen.
Deshalb wird die Abstention gegen die Evidenzlage geprueft:

- ``eindeutig``: Quellen erlauben eine Antwort.
- ``widerspruch``: Quellen widersprechen sich (offener Konflikt).
- ``unzureichend``: die Quellen reichen nicht (fehlende Tabelle, fehlender Wert).

Eingaben:

- ein ausgefuellter Bogen (`--bogen`), Spalten: record_id, evidenz_situation,
  urteil;
- eine Vorhersagematrix (`--vorhersagen`), Spalten: record_id, answered
  (`ja`/`nein`), correct (`ja`/`nein`, leer wenn nicht beantwortet).

Ausgegeben werden:

| Kennzahl | Definition |
| --- | --- |
| Accuracy bei entscheidbaren Faellen | korrekt / beantwortet, nur `eindeutig` |
| Abstention Rate | nicht beantwortet / alle Faelle |
| korrekte Abstention | nicht beantwortet bei `widerspruch` oder `unzureichend` |
| falsche Abstention | nicht beantwortet bei `eindeutig` |
| nicht erkannter Konflikt | beantwortet bei `widerspruch` |

Ohne die Dateien sagt das Skript, was fehlt, und erfindet nichts.
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITUATIONEN = ("eindeutig", "widerspruch", "unzureichend")


def lese(pfad: Path) -> dict[str, dict]:
    with pfad.open(encoding="utf-8") as fh:
        return {z["record_id"]: z for z in csv.DictReader(fh)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bogen", required=True)
    parser.add_argument("--vorhersagen", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    bogen = lese(Path(args.bogen))
    vorhersagen = lese(Path(args.vorhersagen))
    gemeinsam = sorted(set(bogen) & set(vorhersagen))
    if not gemeinsam:
        print("keine gemeinsamen record_ids zwischen Bogen und Vorhersagen")
        return 1

    fehlend = [k for k in gemeinsam if not bogen[k].get("evidenz_situation")]
    if fehlend:
        print(f"Bogen ohne Evidenzsituation: {len(fehlend)} Zeilen — Auswertung unvollstaendig")
        gemeinsam = [k for k in gemeinsam if bogen[k].get("evidenz_situation")]

    zaehler = {"eindeutig": 0, "widerspruch": 0, "unzureichend": 0}
    korrekt = 0
    beantwortet_eindeutig = 0
    abstention = 0
    korrekte_abstention = 0
    falsche_abstention = 0
    nicht_erkannt = 0

    for k in gemeinsam:
        situation = bogen[k]["evidenz_situation"].strip().lower()
        antwort = (vorhersagen[k].get("answered") or "").strip().lower() == "ja"
        richtig = (vorhersagen[k].get("correct") or "").strip().lower() == "ja"
        if situation not in zaehler:
            continue
        zaehler[situation] += 1
        if not antwort:
            abstention += 1
            if situation == "eindeutig":
                falsche_abstention += 1
            else:
                korrekte_abstention += 1
            continue
        if situation == "eindeutig":
            beantwortet_eindeutig += 1
            korrekt += 1 if richtig else 0
        elif situation == "widerspruch":
            nicht_erkannt += 1

    n = len(gemeinsam)
    t = [
        "# Abstention-Qualitaet",
        "",
        f"Gemeinsame Faelle: **{n}**.",
        "",
        "| Evidenzsituation | Faelle |",
        "| --- | ---: |",
        f"| eindeutig | {zaehler['eindeutig']} |",
        f"| widerspruch | {zaehler['widerspruch']} |",
        f"| unzureichend | {zaehler['unzureichend']} |",
        "",
        "| Kennzahl | Wert | Definition |",
        "| --- | ---: | --- |",
        f"| Accuracy bei entscheidbaren Faellen | "
        f"{(korrekt / beantwortet_eindeutig if beantwortet_eindeutig else 0):.3f} "
        f"| korrekt / beantwortet, nur `eindeutig` ({korrekt}/{beantwortet_eindeutig}) |",
        f"| Abstention Rate | {(abstention / n if n else 0):.3f} | nicht beantwortet / alle ({abstention}/{n}) |",
        f"| korrekte Abstention | {korrekte_abstention} | nicht beantwortet bei Widerspruch oder unzureichender Evidenz |",
        f"| falsche Abstention | {falsche_abstention} | nicht beantwortet, obwohl eindeutig |",
        f"| nicht erkannter Konflikt | {nicht_erkannt} | beantwortet trotz Widerspruch |",
        "",
        "Lesart: hohe Abstention Rate allein ist kein Erfolg. Sie zaehlt nur, wenn",
        "die Abstentionen auf Widerspruch oder unzureichende Evidenz fallen und die",
        "eindeutigen Faelle beantwortet werden.",
        "",
    ]
    if args.out:
        Path(args.out).write_text("\n".join(t) + "\n", encoding="utf-8")
        print(f"geschrieben: {args.out}")
    else:
        print("\n".join(t))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
