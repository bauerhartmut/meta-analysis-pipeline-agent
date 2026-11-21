#!/usr/bin/env python3
"""Phase A: den alten Benchmark rekonstruieren und die Abweichung belegen.

Rein lesend, offline. Kein Modellaufruf, kein Gold angefasst. Das Skript
liest die gespeicherten Vorhersagen der beiden Referenzlaeufe und rechnet sie
mit vier Bewertungsfassungen nach:

1. ``yun_alt`` - die historische Logik aus ``yun_full/auswerte_yun699.py``,
   die 0,8369 (20 Records) und 0,7042 (60 Records) erzeugt hat.
2. ``feld_arm`` / ``end_to_end`` - Zellbilanz mit Feld und Arm, alle Goldzellen.
3. ``feld_arm`` / ``conditional`` - dieselbe Bilanz, nur bearbeitete Records.
4. ``feld`` / ``conditional`` - Schluessel nur Feld, erste Zelle je Feld,
   aber mit FP-Zaehlung ueber alle Vorhersagezellen (zum Vergleich mit 1).

Zusaetzlich wird der Goldbestand der beiden Laeufe gehasht, damit "identische
Goldzellen" pruefbar ist und nicht behauptet werden muss.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/rekonstruiere_benchmark_20261121.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
REPO = HIER.parents[3]
sys.path.insert(0, str(HIER))

from metriken_20261121 import bewerte, bewerte_yun_alt, indiziere, kennzahlen_text  # noqa: E402

RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
RUNS = BENCH / "runs"

LAEUFE = {
    "yun20_8000_glm_cb_20261116": {
        "beschreibung": "20 Records, GLM-5.3, 8.000 Tokens, Prompt v2_timepoint_cb",
        "erwartet_f1": 0.8369,
        "erwartet_precision": 0.9365,
        "erwartet_recall": 0.7564,
    },
    "yun699_test60_20261116": {
        "beschreibung": "60 Records, GLM-5.3, 4.000 Tokens, Prompt v2_timepoint",
        "erwartet_f1": 0.7042,
        "erwartet_precision": 0.8324,
        "erwartet_recall": 0.6102,
    },
}


def lade(pfad: Path) -> list[dict[str, Any]]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def gold_hash(records: list[dict[str, Any]]) -> str:
    """SHA-256 ueber die Goldzellen in stabiler Sortierung."""
    teile = []
    for record in sorted(records, key=lambda r: str(r["record_id"])):
        for zelle in sorted(
            ((record.get("gold") or {}).get("cells")) or [],
            key=lambda c: (str(c.get("field")), str(c.get("arm")), str(c.get("value"))),
        ):
            teile.append(f"{record['record_id']}|{zelle.get('field')}|{zelle.get('arm')}|{zelle.get('value')}")
    return hashlib.sha256("\n".join(teile).encode("utf-8")).hexdigest()


def kopf_zeilen(zeile: dict[str, Any]) -> str:
    return (
        f"Zeile: Modell {zeile.get('model_id')} | Prompt {zeile.get('prompt_version')} | "
        f"max_tokens {(zeile.get('gateway_params') or {}).get('max_tokens')} | "
        f"temperature {(zeile.get('gateway_params') or {}).get('temperature')}"
    )


def main() -> int:
    alle = {str(r["record_id"]): r for r in lade(RECORDS)}
    ergebnis: dict[str, Any] = {
        "stand": "2026-11-21",
        "zweck": "Rekonstruktion der Altzahlen und Nachweis der Bewertungsdifferenz",
        "quellen": {"records": str(RECORDS.relative_to(REPO)), "laeufe": {}},
        "lauf": {},
    }

    for lauf, meta in LAEUFE.items():
        pfad = RUNS / lauf / "predictions.jsonl"
        zeilen = lade(pfad)
        ids = sorted({str(z["record_id"]) for z in zeilen})
        records = [alle[rid] for rid in ids]
        predictions = indiziere(zeilen)
        block: dict[str, Any] = {
            "beschreibung": meta["beschreibung"],
            "predictions": str(pfad.relative_to(REPO)),
            "zeilen": len(zeilen),
            "records": len(ids),
            "kopf": kopf_zeilen(zeilen[0]) if zeilen else "",
            "gold_hash": gold_hash(records),
            "goldzellen": sum(len((r.get("gold") or {}).get("cells") or []) for r in records),
            "bewertungen": {},
        }
        block["bewertungen"]["yun_alt"] = bewerte_yun_alt(records, predictions)
        for modus in ("feld_arm", "feld"):
            for umfang in ("end_to_end", "conditional"):
                block["bewertungen"][f"{modus}_{umfang}"] = bewerte(
                    records, predictions, modus=modus, umfang=umfang
                )

        alt = block["bewertungen"]["yun_alt"]
        block["reproduktion"] = {
            "f1_soll": meta["erwartet_f1"],
            "f1_ist": alt["f1"],
            "f1_abstand": round(alt["f1"] - meta["erwartet_f1"], 6),
            "precision_soll": meta["erwartet_precision"],
            "precision_ist": alt["precision"],
            "precision_abstand": round(alt["precision"] - meta["erwartet_precision"], 6),
            "recall_soll": meta["erwartet_recall"],
            "recall_ist": alt["recall"],
            "recall_abstand": round(alt["recall"] - meta["erwartet_recall"], 6),
            "exakt": abs(alt["f1"] - meta["erwartet_f1"]) < 1e-4
            and abs(alt["precision"] - meta["erwartet_precision"]) < 1e-4
            and abs(alt["recall"] - meta["erwartet_recall"]) < 1e-4,
        }

        # Gegenzug: gespeicherte Auswertung des Laufs, falls vorhanden.
        gespeichert = RUNS / lauf / "auswertung_yun.json"
        if gespeichert.exists():
            block["gespeicherte_auswertung"] = json.loads(gespeichert.read_text(encoding="utf-8"))
        ergebnis["lauf"][lauf] = block

    (HIER / "benchmark_reconstruction.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    for lauf, block in ergebnis["lauf"].items():
        print(f"\n=== {lauf}: {block['beschreibung']}")
        print(f"    {block['kopf']}")
        print(
            f"    {block['records']} Records, {block['goldzellen']} Goldzellen, "
            f"Gold-Hash {block['gold_hash'][:16]}"
        )
        for name, k in block["bewertungen"].items():
            if name == "yun_alt":
                print(
                    f"    yun_alt  Records {k['records']:>3} TP {k['richtig']:>4} FP(false) {k['falsch']:>3} "
                    f"FN(fehlend) {k['fehlend']:>3} ohne Gold {k['ohne_gold']:>3} "
                    f"P {k['precision']:.4f} R {k['recall']:.4f} F1 {k['f1']:.4f}"
                )
            else:
                print("    " + kennzahlen_text(k))
        r = block["reproduktion"]
        print(
            f"    Reproduktion: exakt={r['exakt']} | F1 ist {r['f1_ist']} Soll {r['f1_soll']} "
            f"(Abstand {r['f1_abstand']:+.6f})"
        )

    print(f"\ngeschrieben: {HIER / 'benchmark_reconstruction.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
