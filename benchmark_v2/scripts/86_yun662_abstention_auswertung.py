"""Schritt 86: Auswertung von Option B (42 Abstention-Records, Original 28k).

Der Lauf `85` beantwortet 42 Records, die im Variantenlauf **keine Zellen**
geliefert haben. Diese Auswertung beantwortet zwei Fragen:

1. Wie viele der 42 Records liefern jetzt Zellen, wie viele bleiben leer?
2. Was aendert sich in der kombinierten 662er-Bilanz, wenn fuer diese 42 die
   neuen Antworten gelten und fuer die uebrigen 620 die Antworten des
   Variantenlaufs?

Bewertet wird **nicht hier**, sondern in `79_yun662_auswertung.py` mit
`--lauf` auf der kombinierten Antwortdatei: derselbe Scorer, dieselbe
Textbasis, dieselbe Goldmenge (2.759 / 2.555). Dieses Skript schreibt nur die
kombinierte Antwortdatei, startet `79` und stellt den Vorher/Nachher-Vergleich
je Record zusammen. Kein Modellaufruf.

Aufruf: `.venv/bin/python benchmark_v2/scripts/86_yun662_abstention_auswertung.py`
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))

from extended_benchmark import run_extended_extraction as R  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
TROCKENLAUF = AUS / "yun662_original_test.json"
ALT = AUS / "yun662_variante_auswertung.json"
NEU = AUS / "yun662_kombiniert_auswertung.json"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_abstention_28k"
KOMBI = LAUF / "kombiniert"
ERWARTET = 42


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def zellen(content: str) -> tuple[int, str]:
    geprueft, fehler = R.parse_cells(str(content or ""))
    return len(geprueft), (fehler or "")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    trocken = json.loads(TROCKENLAUF.read_text(encoding="utf-8"))
    ids = [z["record_id"] for z in trocken["records"]
           if any(l["klasse"] == "keine_zellen" for l in z["lage"])]
    if len(ids) != ERWARTET:
        print(f"ABBRUCH: {len(ids)} Abstention-Records, erwartet {ERWARTET}", flush=True)
        return 2
    gold_je = {z["record_id"]: z["gold_zellen"] for z in trocken["records"]}

    neu_datei = LAUF / "antworten.jsonl"
    if not neu_datei.exists():
        print("ABBRUCH: keine Antworten aus 85", flush=True)
        return 2
    neu = {z["record_id"]: z for z in lade(neu_datei)}
    fehlend = [rid for rid in ids if rid not in neu]
    if fehlend:
        print(f"ABBRUCH: {len(fehlend)} Records ohne Antwort: {fehlend[:5]}", flush=True)
        return 2

    alt = {z["record_id"]: z for z in lade(ROOT / "experiments" / "v8"
                                           / "run_yun662_volltext_variante" / "antworten.jsonl")}
    if len(alt) != 662:
        print(f"ABBRUCH: {len(alt)} Antworten im Variantenlauf, erwartet 662", flush=True)
        return 2

    kombi = {rid: alt[rid] for rid in alt}
    for rid in ids:
        kombi[rid] = neu[rid]
    KOMBI.mkdir(parents=True, exist_ok=True)
    with (KOMBI / "antworten.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for rid in alt:
            fh.write(json.dumps(kombi[rid], ensure_ascii=False) + "\n")

    befehl = [sys.executable, str(SCRIPTS / "79_yun662_auswertung.py"),
              "--lauf", str(KOMBI), "--ausgabe", "yun662_kombiniert_auswertung"]
    ergebnis = subprocess.run(befehl, capture_output=True, text=True, encoding="utf-8")
    print(ergebnis.stdout.strip(), flush=True)
    if ergebnis.returncode != 0:
        print(ergebnis.stderr[-2000:], flush=True)
        print(f"ABBRUCH: 79 endete mit {ergebnis.returncode}", flush=True)
        return 2

    vorher = json.loads(ALT.read_text(encoding="utf-8"))
    nachher = json.loads(NEU.read_text(encoding="utf-8"))
    s_vor = vorher["stufe1_gesamt"]
    s_nach = nachher["stufe1_gesamt"]

    fn_vor = Counter(f["record_id"] for f in s_vor["fehler"]["fn"])
    fp_vor = Counter(f["record_id"] for f in s_vor["fehler"]["fp"])
    fn_nach = Counter(f["record_id"] for f in s_nach["fehler"]["fn"])
    fp_nach = Counter(f["record_id"] for f in s_nach["fehler"]["fp"])

    zeilen = []
    for rid in ids:
        z_alt, f_alt = zellen(str(alt[rid].get("content") or ""))
        z_neu, f_neu = zellen(str(neu[rid].get("content") or ""))
        gold = gold_je.get(rid, 0)
        zeilen.append({
            "record_id": rid,
            "gold_zellen": gold,
            "zellen_vorher": z_alt, "zellen_nachher": z_neu,
            "fehler_vorher": f_alt, "fehler_nachher": f_neu,
            "tp_vorher": gold - fn_vor.get(rid, 0), "fn_vorher": fn_vor.get(rid, 0),
            "fp_vorher": fp_vor.get(rid, 0),
            "tp_nachher": gold - fn_nach.get(rid, 0), "fn_nachher": fn_nach.get(rid, 0),
            "fp_nachher": fp_nach.get(rid, 0),
            "finish_reason": neu[rid].get("finish_reason"),
            "completion_tokens": neu[rid].get("completion_tokens"),
            "dauer_s": neu[rid].get("elapsed_s"),
        })
    for z in zeilen:
        z["tp_delta"] = z["tp_nachher"] - z["tp_vorher"]

    jetzt_leer = [z["record_id"] for z in zeilen if z["zellen_nachher"] == 0]
    jetzt_zellen = [z["record_id"] for z in zeilen if z["zellen_nachher"] > 0]
    gold_42 = sum(z["gold_zellen"] for z in zeilen)
    tp_vor_42 = sum(z["tp_vorher"] for z in zeilen)
    tp_nach_42 = sum(z["tp_nachher"] for z in zeilen)
    fp_vor_42 = sum(z["fp_vorher"] for z in zeilen)
    fp_nach_42 = sum(z["fp_nachher"] for z in zeilen)
    fn_vor_42 = sum(z["fn_vorher"] for z in zeilen)
    fn_nach_42 = sum(z["fn_nachher"] for z in zeilen)

    bericht = {
        "stand": "2026-12-07", "modellaufrufe_neu": len(ids), "netz": True,
        "lauf": LAUF.name, "budget": json.loads((LAUF / "run_config.json")
                                                .read_text(encoding="utf-8"))["eingabe_budget"],
        "records_gesamt": len(ids), "goldzellen": gold_42,
        "records_mit_zellen": len(jetzt_zellen), "records_ohne_zellen": len(jetzt_leer),
        "zellen_vorher": sum(z["zellen_vorher"] for z in zeilen),
        "zellen_nachher": sum(z["zellen_nachher"] for z in zeilen),
        "gold_im_input_28k": trocken["keine_zellen"]["orig28_im_input"],
        "teilmenge_vorher": {"tp": tp_vor_42, "fp": fp_vor_42, "fn": fn_vor_42},
        "teilmenge_nachher": {"tp": tp_nach_42, "fp": fp_nach_42, "fn": fn_nach_42},
        "gesamt_vorher": {k: s_vor["gesamt"][k] for k in ("tp", "fp", "fn",
                                                          "precision", "recall", "f1")},
        "gesamt_nachher": {k: s_nach["gesamt"][k] for k in ("tp", "fp", "fn",
                                                            "precision", "recall", "f1")},
        "records": zeilen,
    }
    (args.out_dir / "yun662_abstention_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    g_vor, g_nach = bericht["gesamt_vorher"], bericht["gesamt_nachher"]
    md = [
        "# Option B: 42 Abstention-Records mit dem Original-Harness bei 28k",
        "",
        f"Lauf `{LAUF.name}`: {len(ids)} Aufrufe, Modell `glm`, `reasoning_effort=low`,",
        f"`--workers 1`, Budget {bericht['budget']} Zeichen, Original-Harness",
        "(`jats_eingabe.baue_eingabe`, keine Kompression). Auswahl aus dem Trockenlauf",
        "`84` (Records mit mindestens einem FN der Klasse `keine_zellen`).",
        "",
        "## Die 42 Records",
        "",
        "| Groesse | Wert |",
        "| --- | ---: |",
        f"| Records | {len(zeilen)} |",
        f"| Goldzellen | {bericht['goldzellen']} |",
        f"| davon im 28k-Input belegt (Trockenlauf 84) | {bericht['gold_im_input_28k']} |",
        f"| Antworten **mit** Zellen | **{bericht['records_mit_zellen']}** |",
        f"| Antworten weiterhin ohne Zellen | {bericht['records_ohne_zellen']} |",
        f"| Zellen vorher / nachher | {bericht['zellen_vorher']} / {bericht['zellen_nachher']} |",
        "",
        "| Bilanz der 42 | TP | FP | FN |",
        "| --- | ---: | ---: | ---: |",
        f"| Variantenlauf (vorher) | {tp_vor_42} | {fp_vor_42} | {fn_vor_42} |",
        f"| Original 28k (nachher) | {tp_nach_42} | {fp_nach_42} | {fn_nach_42} |",
        "",
        "## Kombinierte 662er-Bilanz (Stufe 1, alle Goldzellen)",
        "",
        "| Lauf | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| Variante 14k (Lauf 1) | {g_vor['tp']} | {g_vor['fp']} | {g_vor['fn']} | "
        f"{g_vor['precision']:.4f} | {g_vor['recall']:.4f} | {g_vor['f1']:.4f} |",
        f"| **662 gesamt, 42 ersetzt** | {g_nach['tp']} | {g_nach['fp']} | {g_nach['fn']} | "
        f"{g_nach['precision']:.4f} | {g_nach['recall']:.4f} | {g_nach['f1']:.4f} |",
        "",
        f"Differenz: TP {g_nach['tp'] - g_vor['tp']:+d}, FP {g_nach['fp'] - g_vor['fp']:+d}, "
        f"FN {g_nach['fn'] - g_vor['fn']:+d}, F1 {g_nach['f1'] - g_vor['f1']:+.4f}.",
        "",
        "## Je Record",
        "",
        "| Record | Gold | Zellen vorher | Zellen nachher | TP vorher | TP nachher | FN nachher | FP nachher |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for z in sorted(zeilen, key=lambda z: (-z["tp_delta"], z["record_id"])):
        md.append(f"| `{z['record_id']}` | {z['gold_zellen']} | {z['zellen_vorher']} | "
                  f"{z['zellen_nachher']} | {z['tp_vorher']} | {z['tp_nachher']} | "
                  f"{z['fn_nachher']} | {z['fp_nachher']} |")
    md += [
        "",
        "## Grenzen",
        "",
        "- Die kombinierte Bilanz mischt zwei Harnesses (620 Variante 14k, 42 Original",
        "  28k). Sie ist eine **Simulation** der 662er-Zahl, kein Lauf eines einheitlichen",
        "  Harness auf allen 662 Records.",
        "- Die 42 Records sind kein Zufallssample: sie sind genau die Records, deren",
        "  Antwort im Variantenlauf leer war.",
        "- Ein TP heisst: Wert im Feld und innerhalb der Toleranz getroffen. Die Antwort",
        "  kann zusaetzlich falsche Zellen liefern (FP), das zeigt die FP-Spalte.",
        "",
    ]
    (args.out_dir / "yun662_abstention_auswertung.md").write_text(
        "\n".join(md) + "\n", encoding="utf-8", newline="\n")

    print(f"42 Records: {bericht['records_mit_zellen']} mit Zellen, "
          f"{bericht['records_ohne_zellen']} weiter leer | "
          f"Zellen {bericht['zellen_vorher']} -> {bericht['zellen_nachher']}", flush=True)
    print(f"42-Bilanz: TP {tp_vor_42} -> {tp_nach_42} | FP {fp_vor_42} -> {fp_nach_42} | "
          f"FN {fn_vor_42} -> {fn_nach_42}", flush=True)
    print(f"662 gesamt: TP {g_vor['tp']} -> {g_nach['tp']} | FP {g_vor['fp']} -> "
          f"{g_nach['fp']} | FN {g_vor['fn']} -> {g_nach['fn']} | "
          f"F1 {g_vor['f1']:.4f} -> {g_nach['f1']:.4f}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
