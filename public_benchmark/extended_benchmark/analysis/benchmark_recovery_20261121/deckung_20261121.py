#!/usr/bin/env python3
"""Phase B: Deckung und Bewertungsumfang des 699er-Benchmarks.

Rein lesend, offline. Beantwortet die Fragen, die vor jeder F1-Zahl noetig
sind: Wie viele Gold-Records gibt es, wie viele davon wurden tatsaechlich
bearbeitet, wie viele haben vollstaendige Vorhersagen, wie viele Gold- und
Vorhersagezellen gibt es, und wie viele Zellen sind ueberhaupt vergleichbar.

Gerechnet wird je Quelle zweimal: **End-to-End** (alle Goldzellen, fehlende
Vorhersagen sind Recall-Verlust) und **Conditional** (nur Records mit
Vorhersagezellen). Die Definitionen stehen in ``metriken_20261121.py``.

Zusaetzlich wird der Hybrid gebildet, der in den Berichten vom 20./21.11.
verwendet wurde: GLM auf den 596 uebrigen Records plus P5 auf den 103
Ausfall-Records.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/deckung_20261121.py
"""

from __future__ import annotations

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
AUSWAHL = BENCH / "iterativ" / "ergebnisse" / "p5_vorbereitung_20261118.json"

QUELLEN = {
    "glm_699": RUNS / "glm_auswertung_20261117" / "predictions.jsonl",
    "p5_103": RUNS / "yun699_p5_24000_20261118" / "predictions.jsonl",
    "yun20_8000": RUNS / "yun20_8000_glm_cb_20261116" / "predictions.jsonl",
    "yun60_4000": RUNS / "yun699_test60_20261116" / "predictions.jsonl",
}


def lade(pfad: Path) -> list[dict[str, Any]]:
    if not pfad.exists():
        return []
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def deckungsbild(records: list[dict[str, Any]], predictions: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Zaehlt neben der Bilanz, wie weit die Vorhersagen die Goldschluessel abdecken."""
    mit_zeile = mit_zellen = vollstaendig = teilweise = ohne_gold = 0
    goldzellen = vorhersagezellen = adressiert = 0
    for record in records:
        rid = str(record["record_id"])
        gold = [c for c in ((record.get("gold") or {}).get("cells") or []) if c.get("value") is not None]
        goldzellen += len(gold)
        zeile = predictions.get(rid)
        zellen = (zeile or {}).get("predicted", {}).get("cells") or []
        zellen = [c for c in zellen if c.get("value") is not None]
        vorhersagezellen += len(zellen)
        if zeile is not None:
            mit_zeile += 1
        if zellen:
            mit_zellen += 1
        if not gold:
            ohne_gold += 1
        if not gold or not zellen:
            continue

        def key(c: dict[str, Any]) -> tuple[str, str]:
            arm = str(c.get("arm") or "").strip().lower()
            feld = str(c.get("field") or "")
            if not arm:
                arm = "intervention" if feld.startswith("intervention") else (
                    "comparator" if feld.startswith("comparator") else ""
                )
            return (feld, arm)

        vor_keys = {key(c) for c in zellen}
        treffer = sum(1 for c in gold if key(c) in vor_keys)
        adressiert += treffer
        if treffer == len(gold):
            vollstaendig += 1
        elif treffer:
            teilweise += 1
    return {
        "records": len(records),
        "records_mit_zeile": mit_zeile,
        "records_mit_zellen": mit_zellen,
        "records_vollstaendig": vollstaendig,
        "records_teilweise": teilweise,
        "records_ohne_gold": ohne_gold,
        "goldzellen": goldzellen,
        "vorhersagezellen": vorhersagezellen,
        "vergleichbare_zellen": adressiert,
        "goldabdeckung": round(adressiert / goldzellen, 6) if goldzellen else None,
    }


def main() -> int:
    alle = {str(r["record_id"]): r for r in lade(RECORDS)}
    auswahl_ids: list[str] = []
    if AUSWAHL.exists():
        auswahl_ids = [str(i) for i in (json.loads(AUSWAHL.read_text(encoding="utf-8")).get("ids") or [])]

    quellen: dict[str, dict[str, Any]] = {}
    indizes: dict[str, dict[str, dict[str, Any]]] = {}
    for name, pfad in QUELLEN.items():
        zeilen = lade(pfad)
        if not zeilen:
            continue
        indizes[name] = indiziere(zeilen)
        ids = sorted(indizes[name])
        records = [alle[rid] for rid in ids if rid in alle]
        quellen[name] = {
            "pfad": str(pfad.relative_to(REPO)),
            "zeilen": len(zeilen),
            "record_ids": len(ids),
            "deckung": deckungsbild(records, indizes[name]),
            "yun_alt": bewerte_yun_alt(records, indizes[name]),
            "feld_arm_end_to_end": bewerte(records, indizes[name], modus="feld_arm", umfang="end_to_end"),
            "feld_arm_conditional": bewerte(records, indizes[name], modus="feld_arm", umfang="conditional"),
        }

    # Projektion auf alle 699 Records: wie wirkt dieselbe Predictionsdatei, wenn
    # die uebrigen Records als "nicht bearbeitet" mitzaehlen?
    alle_records = [alle[rid] for rid in sorted(alle)]
    projektion: dict[str, Any] = {}
    for name, index in indizes.items():
        projektion[name] = {
            "feld_arm_end_to_end": bewerte(alle_records, index, modus="feld_arm", umfang="end_to_end"),
            "feld_arm_conditional": bewerte(alle_records, index, modus="feld_arm", umfang="conditional"),
        }

    # Hybrid wie in den Berichten: GLM ueberall, P5 auf der Auswahl.
    hybrid: dict[str, dict[str, Any]] = {}
    if auswahl_ids and "glm_699" in indizes and "p5_103" in indizes:
        hybrid = dict(indizes["glm_699"])
        for rid in auswahl_ids:
            if rid in indizes["p5_103"]:
                hybrid[rid] = indizes["p5_103"][rid]
    hybrid_block = {}
    if hybrid:
        hybrid_block = {
            "beschreibung": "GLM auf allen Records, P5 ersetzt die 103 Ausfall-Records",
            "records_mit_p5": len(auswahl_ids),
            "feld_arm_end_to_end": bewerte(alle_records, hybrid, modus="feld_arm", umfang="end_to_end"),
            "feld_arm_conditional": bewerte(alle_records, hybrid, modus="feld_arm", umfang="conditional"),
        }

    ergebnis = {
        "stand": "2026-11-21",
        "definitionen": {
            "TP": "Goldzelle mit noch freier Vorhersagezelle gleichen Schluessels und |ist-soll| <= 1e-6",
            "FN": "Goldzelle ohne solche Vorhersagezelle",
            "FP": "Vorhersagezelle mit Zahl, die nicht als TP verbraucht wurde",
            "end_to_end": "alle Goldzellen; Records ohne Vorhersage tragen ihre Goldzellen als FN bei",
            "conditional": "nur Records mit mindestens einer numerischen Vorhersagezelle",
        },
        "grundgesamtheit": {
            "records": len(alle_records),
            "goldzellen": sum(len((r.get("gold") or {}).get("cells") or []) for r in alle_records),
            "records_ohne_goldzellen": sum(1 for r in alle_records if not (r.get("gold") or {}).get("cells")),
        },
        "quellen": quellen,
        "projektion_699": projektion,
        "hybrid": hybrid_block,
    }
    (HIER / "coverage_analysis.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    g = ergebnis["grundgesamtheit"]
    print(f"Grundgesamtheit: {g['records']} Records, {g['goldzellen']} Goldzellen, "
          f"{g['records_ohne_goldzellen']} ohne Goldzelle\n")
    for name, block in quellen.items():
        d = block["deckung"]
        print(f"=== {name}: {d['records']} Records | Zeile {d['records_mit_zeile']} | "
              f"Zellen {d['records_mit_zellen']} | vollstaendig {d['records_vollstaendig']} | "
              f"Gold {d['goldzellen']} | vorhergesagt {d['vorhersagezellen']} | "
              f"vergleichbar {d['vergleichbare_zellen']}")
        print("    " + kennzahlen_text(block["feld_arm_end_to_end"]))
        print("    " + kennzahlen_text(block["feld_arm_conditional"]))
        p = projektion[name]
        print("    Projektion auf 699: " + kennzahlen_text(p["feld_arm_end_to_end"]))
        print("                        " + kennzahlen_text(p["feld_arm_conditional"]))
    if hybrid_block:
        print("\n=== Hybrid (GLM + P5 auf den Ausfall-Records)")
        print("    " + kennzahlen_text(hybrid_block["feld_arm_end_to_end"]))
        print("    " + kennzahlen_text(hybrid_block["feld_arm_conditional"]))
    print(f"\ngeschrieben: {HIER / 'coverage_analysis.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
