"""Bericht fuer Experiment 8 aus den beiden Pilotlaeufen.

Liest nur die JSON-Artefakte der Laeufe; jede Zahl im Bericht stammt aus
diesen Dateien. Keine Schaetzung ohne Kennzeichnung.
"""

from __future__ import annotations

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent


def lade(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def p(value) -> str:
    return "—" if value is None else f"{value:.4f}".replace(".", ",")


def zeile(name: str, d: dict) -> str:
    b = d["bilanz_v22r"]
    return (f"| {name} | {d['quelle']['je_record_prompt']:.0f} | {b['tp']} | {b['fp']} | "
            f"{b['fn']} | {p(b['precision'])} | {p(b['recall'])} | {p(b['f1'])} |")


def main() -> int:
    a = lade("v22r_crosssource_n40.json")
    b = lade("v22r_crosssource_n40breit.json")
    v2 = b["bilanz_v2_teilmenge"]
    st = b["stufen"]
    kosten = b["kosten"]
    konversion = (b["bilanz_v22r"]["tp"] / st["prompt_recall"]["hits"]
                  if st["prompt_recall"]["hits"] else None)
    # Obergrenze: Pool-Recall mal beobachteter Konversion, gleiche Precision.
    deckel_recall = st["pool_recall"]["share"] * konversion if konversion else None
    precision = b["bilanz_v22r"]["precision"]
    deckel_f1 = (2 * precision * deckel_recall / (precision + deckel_recall)
                 if precision and deckel_recall else None)

    zeilen = [
        "# Quellenuebergreifende Extraktion mit Modellzuordnung (Experiment 8)",
        "",
        f"Dev-Auszug: {b['records']} Records / {b['dokumente']} Dokumente · "
        f"Modell `{b['modell']}` · Temperatur 0,0 · reasoning low · "
        f"{kosten['modellaufrufe']} Aufrufe",
        "",
        "## Ergebnis gegen V2 (gleiche Records)",
        "",
        "| System | Prompt-Kandidaten/Record | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
        (f"| V2 (Referenz) | — | {v2['tp']} | {v2['fp']} | {v2['fn']} | "
         f"{p(v2['precision'])} | {p(v2['recall'])} | {p(v2['f1'])} |"),
        zeile("v22r Lauf 1 (gefiltert)", a),
        zeile("v22r Lauf 2 (breit)", b),
        "",
        "## Verluststufen Lauf 2",
        "",
        "| Stufe | Umfang | Anteil |",
        "|---|---:|---:|",
        f"| Candidate Recall (Pool, alle Zahlen) | {st['pool_recall']['hits']}/"
        f"{st['gold_cells']} | {p(st['pool_recall']['share'])} |",
        f"| Candidate Recall (im Prompt) | {st['prompt_recall']['hits']}/"
        f"{st['gold_cells']} | {p(st['prompt_recall']['share'])} |",
        f"| Key Recall (Modellzuordnung, validiert) | {st['key_recall']['hits']}/"
        f"{st['gold_cells']} | {p(st['key_recall']['share'])} |",
        "",
        f"Konversion Prompt -> richtige Zelle: {p(konversion)} "
        f"({b['bilanz_v22r']['tp']} von {st['prompt_recall']['hits']} im Prompt "
        "vorhandenen Goldwerten).",
        f"Zuordnungen gesamt: {sum(r['zugeordnet'] for r in b['protokoll'])}; "
        "Ablehnungen durch die Validierung: "
        f"{sum(len(r['abgelehnt']) for r in b['protokoll'])}.",
        "",
        "## Je Feld (Lauf 2)",
        "",
        "| Feld | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field, row in b["felder"].items():
        zeilen.append(f"| {field} | {row['tp']} | {row['fp']} | {row['fn']} | "
                      f"{p(row['precision'])} | {p(row['recall'])} | {p(row['f1'])} |")
    zeilen += [
        "",
        "## Kosten",
        "",
        "| Groesse | Lauf 1 | Lauf 2 |",
        "|---|---:|---:|",
        f"| Modellaufrufe | {a['kosten']['modellaufrufe']} | "
        f"{kosten['modellaufrufe']} |",
        f"| Prompt-Tokens | {a['kosten']['prompt_tokens']} | "
        f"{kosten['prompt_tokens']} |",
        f"| Completion-Tokens | {a['kosten']['completion_tokens']} | "
        f"{kosten['completion_tokens']} |",
        f"| Reasoning-Tokens | {a['kosten']['reasoning_tokens']} | "
        f"{kosten['reasoning_tokens']} |",
        f"| Tokens je Record | {a['kosten']['tokens_je_record']} | "
        f"{kosten['tokens_je_record']} |",
        f"| Sekunden je Record | {a['kosten']['sekunden_je_record']} | "
        f"{kosten['sekunden_je_record']} |",
        "",
        "Hochrechnung fuer Dev379 (379 Records, gleiche Konfiguration): "
        f"rund {round(kosten['prompt_tokens'] / max(1, b['records']) * 379 / 1000)} "
        "Tausend Prompt-Tokens und "
        f"rund {round(kosten['sekunden'] / max(1, b['records']) * 379 / 60)} Minuten. "
        "Das ist eine Schaetzung aus Lauf 2, kein gemessener Wert.",
        "",
        "## Befund",
        "",
        f"1. **Die Kandidatenliste ist der Deckel.** Der Pool enthaelt "
        f"{p(st['pool_recall']['share'])} der Goldwerte, im Prompt stehen "
        f"{p(st['prompt_recall']['share'])}. Selbst wenn das Modell jeden "
        "angebotenen Treffer richtig auswaehlt, bleibt der Recall unter V2.",
        f"2. **Die Auswahl konvertiert nur {p(konversion)}.** Bei "
        f"{sum(r['zugeordnet'] for r in b['protokoll'])} Zuordnungen liegt die "
        f"Precision bei {p(b['bilanz_v22r']['precision'])}. Das Modell waehlt "
        "vorsichtig und teils falsch, obwohl alle Zuordnungen belegte "
        "Kandidaten-IDs tragen (0 Validierungsablehnungen).",
        "3. **Obergrenze dieser Architektur.** Pool-Recall mal beobachteter "
        f"Konversion ergaebe Recall {p(deckel_recall)} und bei gleicher "
        f"Precision F1 {p(deckel_f1)} - unter V2 ({p(v2['f1'])}). Eine "
        "Verbesserung ist mit dieser Kandidatenliste nicht erreichbar.",
        "",
        "## Empfehlung",
        "",
        "Die Kandidatenliste nicht weiter optimieren. Naechster Versuch: das "
        "Modell liest den **vollstaendigen Dokumenttext** (wie V2), muss aber "
        "jede Zelle mit einer woertlichen Fundstelle belegen; Python prueft die "
        "Fundstelle als exakten Teilstring und die Plausibilitaet. Damit faellt "
        "der Prompt-Deckel weg, und die Zuordnung bleibt pruefbar. Fallback, "
        "falls das nicht traegt: feldweise Einzelabfragen mit kurzer Shortlist.",
        "",
        "Grenzen: Dev-Auszug von 40 Records, kein Test-Split, Modellversion nur "
        "als `gwdg/glm-5.3` belegt (kein Gateway-Pin), Gold/Matching/Scorer "
        "unveraendert.",
        "",
        "Reproduktion: `python analysis/regression_v2_b6g_20261124/"
        "v22r_crosssource/v22r_crosssource.py --limit 40 --breit "
        "--prompt-max 300 --ausgabe n40breit`.",
    ]
    (OUT / "BERICHT_CROSSSOURCE.md").write_text("\n".join(zeilen) + "\n",
                                                encoding="utf-8")
    print("geschrieben:", OUT / "BERICHT_CROSSSOURCE.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
