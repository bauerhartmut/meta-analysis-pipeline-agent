"""Schritt 68: Bereinigte Menge des Yun-699-Benchmarks, vor dem Lauf eingefroren.

Der 699er-Datensatz ist **nicht** das 95er-Set der bisherigen Pipeline: beide
haben null gemeinsame PMCIDs. Er ist ein eigener Benchmark (120 Markdown-
Abstracts, 2.773 Goldzellen). Angewendet wird dasselbe Protokoll: ein Aufruf je
Record, Ziel-Felder aus dem Gold, Belegpflicht, exakter Zellvergleich.

Ausschlussregel (vor dem ersten Modellaufruf festgelegt, deterministisch aus
Dokument und Gold, ohne Modell):

1. `ohne_gold`  — der Record hat keine Goldzelle; es gibt nichts zu bewerten.
2. `ohne_text`  — die Dokumentdatei fehlt oder ist leer.
3. `ohne_beleg` — **keine** Goldzelle des Records steht in exakter numerischer
   Form im Dokument. Dann ist der Record mit dieser Quelle nicht loesbar; die
   Evidenzsuche ist die vorregistrierte Methode aus
   `analysis/yun_phase2_evidenz_20261204/extrahiere_evidenz.py`.

Records mit mindestens einer belegten Goldzelle bleiben drin, auch wenn einzelne
Zellen nicht belegt sind: diese Zellen sind spaeter FN und werden im Bericht
als nicht belegbar ausgewiesen. Das ist die gleiche Trennung wie im 88er-Set
(Record-Ausschluss nur bei nachgewiesenem Papier-Mismatch, keine Zellausschluesse).

Das Ergebnis ist byte-deterministisch: keine Zeitstempel, feste Reihenfolge.
`--pruefen` vergleicht einen zweiten Lauf mit der vorhandenen Datei.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "analysis" / "yun_phase2_evidenz_20261204"))

from extrahiere_evidenz import selbsttest as ev_selbsttest  # noqa: E402
from extrahiere_evidenz import treffer  # noqa: E402

QUELLE = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
QUELL_MANIFEST = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "manifest.json"
AUS = ROOT / "audits" / "goldluecken_20261205"
OUT = AUS / "yun699_clean_set.json"

#: Eingefroren im yun_full-Manifest (`ausgabe.sha256`).
QUELLE_SHA = "c22ed3fb42dbaaff7051a89cdb327c4b250a134db0a62a19d3877d5ba311c0b1"


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def lade_records() -> list[dict]:
    return [json.loads(z) for z in QUELLE.read_text(encoding="utf-8").splitlines() if z.strip()]


def text_von(record: dict, cache: dict[str, str]) -> str:
    pfad = str((record.get("document") or {}).get("path") or "")
    if pfad not in cache:
        datei = REPO / pfad
        cache[pfad] = datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""
    return cache[pfad]


def ausschlussgrund(cells: list[dict], text: str) -> str:
    """Vorregistrierte Ausschlussregel, gemeinsam fuer 68 und 71."""
    if not cells:
        return "ohne_gold"
    if not text.strip():
        return "ohne_text"
    if not any(text and treffer(text, f"{float(c['value']):g}") for c in cells):
        return "ohne_beleg"
    return ""


def baue() -> dict:
    if sha256(QUELLE) != QUELLE_SHA:
        raise SystemExit("ABBRUCH: Quellhash weicht vom eingefrorenen Stand ab")
    manifest = json.loads(QUELL_MANIFEST.read_text(encoding="utf-8"))
    if sha256(QUELLE) != manifest["ausgabe"]["sha256"]:
        raise SystemExit("ABBRUCH: Quellhash weicht vom yun_full-Manifest ab")
    records = lade_records()
    if len(records) != manifest["records"]["gesamt"]:
        raise SystemExit(f"ABBRUCH: {len(records)} statt {manifest['records']['gesamt']} Records")

    cache: dict[str, str] = {}
    behalten: list[dict] = []
    ausgeschlossen: list[dict] = []
    for rec in records:
        rid = rec["record_id"]
        cells = (rec.get("gold") or {}).get("cells") or []
        text = text_von(rec, cache)
        belegt = sum(1 for c in cells
                     if text and treffer(text, f"{float(c['value']):g}"))
        grund = ausschlussgrund(cells, text)
        if grund:
            ausgeschlossen.append({
                "record_id": rid,
                "pmcid": (rec.get("document") or {}).get("id"),
                "grund": grund,
                "gold_zellen": len(cells),
                "gold_belegt": belegt,
            })
            continue
        felder = [c["field"] for c in cells]
        behalten.append({
            "record_id": rid,
            "pmcid": (rec.get("document") or {}).get("id"),
            "route": "markdown",
            "ziel_felder": felder,
            "gold_zellen": len(cells),
            "gold_belegt": belegt,
            "text_chars": len(text),
        })

    zaehler = {
        "quelle_records": len(records),
        "verbleibend": len(behalten),
        "ausgeschlossen": len(ausgeschlossen),
        "je_grund": {g: sum(1 for a in ausgeschlossen if a["grund"] == g)
                     for g in ("ohne_gold", "ohne_text", "ohne_beleg")},
        "goldzellen_quelle": sum(len((r.get("gold") or {}).get("cells") or []) for r in records),
        "goldzellen_verbleibend": sum(z["gold_zellen"] for z in behalten),
        "goldzellen_belegt_verbleibend": sum(z["gold_belegt"] for z in behalten),
        "aufrufe": len(behalten),
    }
    return {
        "stand": "2026-12-07",
        "zweck": "Yun-699 mit dem Protokoll des 88er-Laufs: ein Aufruf je Record, "
                 "Ziel-Felder aus dem Gold, Belegpflicht, exakter Zellvergleich.",
        "abgrenzung": "Null gemeinsame PMCIDs mit dem 95er-Set; eigener Korpus, eigene "
                      "Goldzellen, keine gemeinsamen Kennzahlen.",
        "regel": {
            "ohne_gold": "keine Goldzelle, nicht bewertbar",
            "ohne_text": "Dokumentdatei fehlt oder ist leer",
            "ohne_beleg": "keine Goldzelle in exakter numerischer Form im Dokument; "
                          "mit dieser Quelle nicht loesbar",
            "evidenz": "analysis/yun_phase2_evidenz_20261204/extrahiere_evidenz.py, "
                       "exakte Schreibweise ohne Rundung, Zahlengrenze",
        },
        "quelle": {"pfad": str(QUELLE.relative_to(REPO)).replace("\\", "/"),
                   "sha256": QUELLE_SHA},
        "zaehler": zaehler,
        "records": behalten,
        "ausgeschlossen": ausgeschlossen,
        "aufrufe": len(behalten),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--pruefen", action="store_true",
                        help="nur neu bauen und mit der vorhandenen Datei vergleichen")
    args = parser.parse_args()

    ev_selbsttest()
    bericht = baue()
    text = json.dumps(bericht, ensure_ascii=False, indent=1) + "\n"
    if args.pruefen:
        alt = OUT.read_text(encoding="utf-8") if OUT.is_file() else ""
        print(f"Records {bericht['zaehler']['verbleibend']} | "
              f"ausgeschlossen {bericht['zaehler']['ausgeschlossen']} "
              f"({bericht['zaehler']['je_grund']}) | "
              f"Goldzellen {bericht['zaehler']['goldzellen_verbleibend']} "
              f"(belegt {bericht['zaehler']['goldzellen_belegt_verbleibend']}) | "
              f"Aufrufe {bericht['aufrufe']}")
        print("PRUEFUNG:", "byte-identisch" if alt == text else "ABWEICHUNG")
        return 0 if alt == text else 2

    AUS.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8", newline="\n")
    z = bericht["zaehler"]
    print(f"geschrieben: {OUT.relative_to(REPO)}")
    print(f"Records {z['verbleibend']}/{z['quelle_records']} | ausgeschlossen "
          f"{z['ausgeschlossen']} {z['je_grund']} | Goldzellen "
          f"{z['goldzellen_verbleibend']} (belegt {z['goldzellen_belegt_verbleibend']}) | "
          f"Aufrufe {bericht['aufrufe']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
