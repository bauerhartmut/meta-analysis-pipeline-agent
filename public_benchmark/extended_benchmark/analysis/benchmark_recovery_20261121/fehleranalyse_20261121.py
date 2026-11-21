#!/usr/bin/env python3
"""Phase D: Fehleranalyse mit belegbaren Klassen.

Offline, rein lesend. Fuer drei Mengen werden FN und FP klassifiziert:

* die 20 Records des Referenzlaufs (``yun20_8000_glm_cb_20261116``),
* die 103 P5-Records,
* der 699er-Hybrid (GLM plus P5), uebernommen aus der gemessenen
  Klassifikation in ``analysis/f1_offensive_20261121/fehlerursachen_20261121.json``.

Die eigenen Klassen sind an pruefbare Merkmale gebunden, nicht an ein Urteil
des Modells:

* Steht der Goldwert im Markdown des Records (exakt, nach dem Zahlabgleich aus
  ``zahlabgleich_20261121.zahl_positionen``)? Nur gerundet?
* Gibt es den Schluessel in der Vorhersage, aber mit anderem Wert?
* Steht der falsch vorhergesagte Wert im Gold eines **anderen** Records
  derselben Publikation? (dann fremder Arm/Population/Outcome, nicht erfunden)
* Fehlt eine Vorhersagezeile ganz (Ausfall) oder ist die Zelle leer?

Wo diese Merkmale zwei der zehn Kategorien nicht trennen koennen, steht das
ausdruecklich als "nicht trennbar" im Ergebnis, statt eine Kategorie zu raten.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/fehleranalyse_20261121.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

HIER = Path(__file__).resolve().parent
BENCH = HIER.parent.parent
REPO = HIER.parents[3]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(BENCH / "analysis" / "f1_offensive_20261121"))

from metriken_20261121 import arm_von, indiziere, zahl  # noqa: E402
from zahlabgleich_20261121 import zahl_positionen  # noqa: E402

RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
LAEUFE = {
    "yun20": BENCH / "runs" / "yun20_8000_glm_cb_20261116" / "predictions.jsonl",
    "p5_103": BENCH / "runs" / "yun699_p5_24000_20261118" / "predictions.jsonl",
}
FEHLERURSACHEN = BENCH / "analysis" / "f1_offensive_20261121" / "fehlerursachen_20261121.json"

# Zuordnung der gemessenen Hybrid-Klassen auf die zehn Kategorien des Auftrags.
HYBRID_KLASSEN = {
    "fn_wert_ersetzt": "1 Wert im Text, falsch gebunden (Zeile/Spalte/Arm/Zeitpunkt nicht trennbar)",
    "fn_leer": "0 leere Modellausgabe (kein Lesen, kein Ausfall)",
    "fn_nicht_im_dokument": "10 Information im Dokument nicht vorhanden",
    "fn_nicht_ausgegeben": "1 Wert im Prompt, nicht ausgegeben",
    "fp_gebunden": "1 falscher Wert an vorhandenem Schluessel (Bindung)",
    "fp_outcome": "7 abweichendes Outcome (Wert eines anderen Records derselben Publikation)",
    "fp_einheit": "9 Einheit/Skalierung (Faktor oder Rate als Anzahl)",
    "fp_zeitpunkt": "5 falscher Zeitpunkt (Baseline- oder Aenderungswert)",
    "fp_halluzination": "8 Zahl steht nirgends im Dokument",
    "fp_dublette": "8 doppelte Zelle",
    "fp_feld": "7 falsches Feld",
}


def lade(pfad: Path) -> list[dict[str, Any]]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def schluessel(zelle: dict[str, Any]) -> tuple[str, str]:
    return (str(zelle.get("field") or ""), arm_von(zelle))


def zeile_im_text(text: str, position: int) -> int:
    return text[:position].count("\n") + 1


def klassifiziere(
    records: list[dict[str, Any]],
    predictions: dict[str, dict[str, Any]],
    texte: dict[str, str],
    gold_index: dict[tuple[str, str, float], list[str]],
) -> dict[str, Any]:
    """FN und FP mit belegbaren Merkmalen klassifizieren."""
    fn = Counter()
    fp = Counter()
    beispiele: dict[str, list[dict[str, Any]]] = defaultdict(list)
    zellen_fn = zellen_fp = 0

    for record in records:
        rid = str(record["record_id"])
        text = texte.get(rid, "")
        doc = str((record.get("document") or {}).get("id") or "")
        zeile = predictions.get(rid)
        vor = []
        for zelle in ((zeile or {}).get("predicted") or {}).get("cells") or []:
            wert = zahl(zelle.get("value"))
            if wert is not None:
                vor.append((schluessel(zelle), wert, zelle))
        verbraucht = [False] * len(vor)
        vor_keys = {k for k, _, _ in vor}

        for zelle in (record.get("gold") or {}).get("cells") or []:
            soll = zahl(zelle.get("value"))
            if soll is None:
                continue
            key = schluessel(zelle)
            treffer = None
            for i, (v_key, wert, _) in enumerate(vor):
                if verbraucht[i] or v_key != key:
                    continue
                if abs(wert - soll) <= 1e-6:
                    treffer = i
                    break
            if treffer is not None:
                verbraucht[treffer] = True
                continue

            zellen_fn += 1
            positionen = zahl_positionen(soll, text)
            gerundet = zahl_positionen(round(soll), text) if not positionen else []
            if zeile is None:
                klasse = "8 kein Versuch (Record ohne Vorhersagezeile)"
            elif not vor:
                klasse = "8 Ausfall/leere Ausgabe (Zeile ohne Zelle)"
            elif key in vor_keys:
                klasse = "1 Wert im Text, falsche Zelle gelesen" if positionen else (
                    "9 nur gerundet im Text" if gerundet else "10 Wert im Text nicht vorhanden"
                )
            elif positionen:
                klasse = "1 Wert im Text, Schluessel nicht gefunden (Zeile/Spalte)"
            elif gerundet:
                klasse = "9 nur gerundet im Text"
            else:
                klasse = "10 Wert im Text nicht vorhanden"
            fn[klasse] += 1
            if len(beispiele[klasse]) < 6:
                beispiele[klasse].append({
                    "seite": "FN", "record_id": rid, "document": doc, "field": key[0], "arm": key[1],
                    "gold": soll, "modell": None,
                    "fundstelle_zeile": zeile_im_text(text, positionen[0]) if positionen else None,
                    "status": klasse,
                })

        for i, (key, wert, zelle) in enumerate(vor):
            if verbraucht[i]:
                continue
            zellen_fp += 1
            positionen = zahl_positionen(wert, text)
            if key in {schluessel(z) for z in (record.get("gold") or {}).get("cells") or []}:
                andere = [r for r in gold_index.get((doc, str(zelle.get("field")), wert), []) if r != rid]
                if andere:
                    klasse = "4/6/7 Wert gehoert zu anderem Arm/Population/Outcome derselben Publikation"
                elif positionen:
                    klasse = "2/3 falsche Zeile oder Spalte (nicht trennbar)"
                else:
                    klasse = "8 Zahl im Dokument nicht gefunden"
            else:
                klasse = "7 Schluessel nicht im Gold (Feldzuordnung oder Goldluecke)"
            fp[klasse] += 1
            if len(beispiele[klasse]) < 6:
                beispiele[klasse].append({
                    "seite": "FP", "record_id": rid, "document": doc, "field": key[0], "arm": key[1],
                    "gold": None, "modell": wert,
                    "fundstelle_zeile": zeile_im_text(text, positionen[0]) if positionen else None,
                    "status": klasse,
                })

    return {
        "records": len(records),
        "goldzellen": sum(1 for r in records for c in (r.get("gold") or {}).get("cells") or []
                          if zahl(c.get("value")) is not None),
        "vorhersagezellen": sum(len(((predictions.get(str(r["record_id"])) or {}).get("predicted") or {}).get("cells") or [])
                                for r in records),
        "fn": dict(fn.most_common()),
        "fp": dict(fp.most_common()),
        "fn_gesamt": zellen_fn,
        "fp_gesamt": zellen_fp,
        "beispiele": dict(beispiele),
    }


def main() -> int:
    alle = {str(r["record_id"]): r for r in lade(RECORDS)}
    gold_index: dict[tuple[str, str, float], list[str]] = defaultdict(list)
    for rid, record in alle.items():
        doc = str((record.get("document") or {}).get("id") or "")
        for zelle in (record.get("gold") or {}).get("cells") or []:
            wert = zahl(zelle.get("value"))
            if wert is None:
                continue
            gold_index[(doc, str(zelle.get("field")), wert)].append(rid)

    ergebnis: dict[str, Any] = {
        "stand": "2026-11-21",
        "methode": {
            "zahlabgleich": "zahlabgleich_20261121.zahl_positionen (exakt, ohne Rundungstoleranz)",
            "gold_index": "gleiche Publikation, gleiches Feld, gleicher Wert bei anderem Record",
            "grenze": "Kategorien 2, 3, 4, 5, 6, 7 sind ohne Goldzeile nicht sicher trennbar und "
                      "stehen zusammengefasst; nicht trennbare Faelle werden nicht geraten.",
        },
        "mengen": {},
    }

    for name, pfad in LAEUFE.items():
        zeilen = lade(pfad)
        predictions = indiziere(zeilen)
        records = [alle[str(z["record_id"])] for z in zeilen]
        texte = {str(r["record_id"]): (REPO / r["document"]["path"]).read_text(encoding="utf-8", errors="replace")
                 for r in records}
        ergebnis["mengen"][name] = {
            "predictions": str(pfad.relative_to(REPO)),
            **klassifiziere(records, predictions, texte, gold_index),
        }

    if FEHLERURSACHEN.exists():
        roh = json.loads(FEHLERURSACHEN.read_text(encoding="utf-8"))
        fn_summe: Counter = Counter(str(f.get("regel") or "") for f in roh.get("faelle_fn") or [])
        fp_summe: Counter = Counter(str(f.get("regel") or "") for f in roh.get("faelle_fp") or [])
        ergebnis["mengen"]["hybrid_699"] = {
            "quelle": str(FEHLERURSACHEN.relative_to(REPO)),
            "beschreibung": "GLM auf 596 Records plus P5 auf 102; gemessene Klassifikation uebernommen",
            "fn": {HYBRID_KLASSEN.get(k, k): v for k, v in fn_summe.items()},
            "fp": {HYBRID_KLASSEN.get(k, k): v for k, v in fp_summe.items()},
            "fn_gesamt": sum(fn_summe.values()),
            "fp_gesamt": sum(fp_summe.values()),
        }

    (HIER / "error_analysis.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    zeilen_md = [
        "# Fehleranalyse (21.11.2026)",
        "",
        "Offline, rein lesend. Klassen sind an pruefbare Merkmale gebunden; wo zwei",
        "Kategorien nicht trennbar sind, steht das so im Text. Kein Gold wurde",
        "veraendert, keine Zahl geschaetzt.",
        "",
    ]
    for name, block in ergebnis["mengen"].items():
        zeilen_md += [
            f"## {name}",
            "",
            f"{block.get('beschreibung', '')}".strip(),
            "",
            f"- Records: {block['records']}" if "records" in block else "",
            f"- Goldzellen: {block['goldzellen']}" if "goldzellen" in block else "",
            f"- FN: {block['fn_gesamt']}, FP: {block['fp_gesamt']}",
            "",
            "| Klasse | FN |",
            "|---|---:|",
        ]
        zeilen_md += [f"| {k} | {v} |" for k, v in block["fn"].items()] or ["| - | - |"]
        zeilen_md += ["", "| Klasse | FP |", "|---|---:|"]
        zeilen_md += [f"| {k} | {v} |" for k, v in block["fp"].items()] or ["| - | - |"]
        zeilen_md.append("")
        for klasse, faelle in (block.get("beispiele") or {}).items():
            if not faelle:
                continue
            zeilen_md += [f"Beispiele `{klasse}`:", "",
                          "| Seite | Record | Document | Feld | Gold | Modell | Zeile |",
                          "|---|---|---|---|---:|---:|---:|"]
            for f in faelle[:3]:
                zeilen_md.append(
                    f"| {f['seite']} | `{f['record_id']}` | {f['document']} | {f['field']} | "
                    f"{'-' if f['gold'] is None else f['gold']} | "
                    f"{'-' if f['modell'] is None else f['modell']} | "
                    f"{'-' if f['fundstelle_zeile'] is None else f['fundstelle_zeile']} |"
                )
            zeilen_md.append("")

    (HIER / "error_analysis.md").write_text("\n".join(z for z in zeilen_md if z is not None) + "\n",
                                            encoding="utf-8", newline="\n")

    for name, block in ergebnis["mengen"].items():
        print(f"=== {name}: FN {block['fn_gesamt']} / FP {block['fp_gesamt']}")
        for k, v in block["fn"].items():
            print(f"    FN {v:>4}  {k}")
        for k, v in block["fp"].items():
            print(f"    FP {v:>4}  {k}")
    print(f"\ngeschrieben: {HIER / 'error_analysis.json'} und error_analysis.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
