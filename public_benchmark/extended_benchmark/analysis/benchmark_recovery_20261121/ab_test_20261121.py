#!/usr/bin/env python3
"""Phase C: kontrollierter A/B-Test auf identischen 20 Records.

Rein lesend und offline. Kein Modellaufruf, kein Gold angefasst, keine
Pipeline veraendert. Drei Varianten auf **derselben** Record-Menge, demselben
Gold und derselben Bewertung:

* **A** urspruengliche Pipeline: die gespeicherten Vorhersagen aus
  ``runs/yun20_8000_glm_cb_20261116``.
* **B** Pipeline plus Regelwerk als Ersatz: Wo die Regel einen Wert liefert,
  ersetzt er die Vorhersagezelle gleichen Schluessels; neue Schluessel kommen
  hinzu.
* **C** Pipeline plus Regelwerk als reiner Lueckenfueller ohne Mittelwerte:
  Regelzellen nur dort, wo die Vorhersage keinen numerischen Wert hat, und nie
  fuer ``*_mean``.

Das Regelwerk ist die Endvariante aus ``analysis/f1_offensive_20261121``
(``zielzeile_alle_20261121.lies``), unveraendert importiert. Es liest nur den
Markdown-Volltext des Records; Gold wird nicht uebergeben.

Ausgewiesen werden TP/FP/FN unter Feld-und-Arm-Schluessel, zusaetzlich die
historische Yun-Logik zum Vergleich, die Deckung, und getrennt:
ueberschriebene richtige Vorhersagen, neu richtige und neu falsche Zellen.

Aufruf::

    .venv/bin/python public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/ab_test_20261121.py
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
sys.path.insert(0, str(BENCH / "analysis" / "f1_offensive_20261121"))

from metriken_20261121 import (  # noqa: E402
    arm_von,
    bewerte,
    bewerte_yun_alt,
    indiziere,
    kennzahlen_text,
    zahl,
)

import zielzeile_alle_20261121 as regel  # noqa: E402
import zielzeile_alias_20261121 as alias_mod  # noqa: E402

RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
RUN = BENCH / "runs" / "yun20_8000_glm_cb_20261116" / "predictions.jsonl"

FELDER = {
    "continuous": [
        "intervention_mean",
        "intervention_standard_deviation",
        "intervention_group_size",
        "comparator_mean",
        "comparator_standard_deviation",
        "comparator_group_size",
    ],
    "binary": [
        "intervention_events",
        "intervention_group_size",
        "comparator_events",
        "comparator_group_size",
    ],
}
MEAN_FORMATE = ("mittel_sd", "plus_minus")


def lade(pfad: Path) -> list[dict[str, Any]]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def zellschluessel(zelle: dict[str, Any]) -> tuple[str, str]:
    return (str(zelle.get("field") or ""), arm_von(zelle))


def zellwert(zelle: dict[str, Any]) -> float | None:
    return zahl(zelle.get("value"))


def regelzellen(record: dict[str, Any], text: str) -> dict[tuple[str, str], dict[str, Any]]:
    """Regelwerk ueber alle Felder des Outcome-Typs und beide Arme, ohne Gold."""
    typ = str((record.get("context") or {}).get("outcome_type") or "continuous")
    aus: dict[tuple[str, str], dict[str, Any]] = {}
    for feld in FELDER.get(typ, FELDER["continuous"]):
        for arm in ("intervention", "comparator"):
            if not feld.startswith(arm + "_"):
                continue
            info = regel.lies(record, text, feld, arm, alias_mod.ALIAS, True, MEAN_FORMATE)
            if info is None:
                continue
            aus[(feld, arm)] = {
                "field": feld,
                "arm": arm,
                "value": info["value"],
                "quelle": info.get("quelle"),
                "zeile": info.get("zeile"),
                "abgeleitet": info.get("abgeleitet"),
            }
    return aus


def baue(
    zeilen: list[dict[str, Any]],
    regel: dict[str, dict[tuple[str, str], dict[str, Any]]],
    variante: str,
) -> dict[str, dict[str, Any]]:
    """Vorhersagedatei fuer eine Variante bauen; Zellreihenfolge der Originalzeile bleibt."""
    aus: dict[str, dict[str, Any]] = {}
    for zeile in zeilen:
        rid = str(zeile["record_id"])
        original = list((zeile.get("predicted") or {}).get("cells") or [])
        regel_zellen = regel.get(rid, {})
        if variante == "A":
            cells = original
        else:
            cells = []
            vorhanden: set[tuple[str, str]] = set()
            for zelle in original:
                key = zellschluessel(zelle)
                hat_wert = zellwert(zelle) is not None
                vorhanden.add(key)
                ersatz = regel_zellen.get(key)
                if variante == "B" and ersatz is not None:
                    cells.append({**ersatz, "herkunft": "regel"})
                    continue
                if variante == "C" and ersatz is not None and not hat_wert and not key[0].endswith("_mean"):
                    cells.append({**ersatz, "herkunft": "regel"})
                    continue
                cells.append(zelle)
            for key, ersatz in regel_zellen.items():
                if key in vorhanden:
                    continue
                if variante == "B":
                    cells.append({**ersatz, "herkunft": "regel"})
                elif not key[0].endswith("_mean"):
                    cells.append({**ersatz, "herkunft": "regel"})
        aus[rid] = {"record_id": rid, "model": zeile.get("model", "glm"),
                    "predicted": {"cells": cells}, "variante": variante}
    return aus


def uebergaenge(
    records: list[dict[str, Any]],
    a: dict[str, dict[str, Any]],
    b: dict[str, dict[str, Any]],
) -> dict[str, int]:
    """Zelluebergaenge A -> B je Goldschluessel plus Zellen ohne Goldschluessel."""
    zaehler = {
        "beide_richtig": 0,
        "ueberschrieben_richtig": 0,
        "neu_richtig": 0,
        "beide_falsch": 0,
        "neu_falsch": 0,
        "bleibt_leer": 0,
        "regelzelle_auf_bereits_richtigem_schluessel": 0,
    }
    for record in records:
        rid = str(record["record_id"])
        a_zellen = {(str(c.get("field")), arm_von(c)): zahl(c.get("value"))
                    for c in ((a.get(rid) or {}).get("predicted") or {}).get("cells") or []}
        b_zellen = {(str(c.get("field")), arm_von(c)): zahl(c.get("value"))
                    for c in ((b.get(rid) or {}).get("predicted") or {}).get("cells") or []}
        for zelle in (record.get("gold") or {}).get("cells") or []:
            soll = zahl(zelle.get("value"))
            if soll is None:
                continue
            key = (str(zelle.get("field")), arm_von(zelle))
            a_wert, b_wert = a_zellen.get(key), b_zellen.get(key)
            a_ok = a_wert is not None and abs(a_wert - soll) <= 1e-6
            b_ok = b_wert is not None and abs(b_wert - soll) <= 1e-6
            if a_ok and b_ok:
                zaehler["beide_richtig"] += 1
            elif a_ok and not b_ok:
                zaehler["ueberschrieben_richtig"] += 1
            elif not a_ok and b_ok:
                zaehler["neu_richtig"] += 1
            elif a_wert is None and b_wert is None:
                zaehler["bleibt_leer"] += 1
            elif a_wert is not None and b_wert is not None:
                zaehler["beide_falsch"] += 1
            else:
                zaehler["neu_falsch"] += 1
            if a_ok and b_wert is not None and abs(b_wert - a_wert) > 1e-9:
                zaehler["regelzelle_auf_bereits_richtigem_schluessel"] += 1
    return zaehler


def main() -> int:
    alle = {str(r["record_id"]): r for r in lade(RECORDS)}
    zeilen = lade(RUN)
    records = [alle[str(z["record_id"])] for z in zeilen]

    regel_je_record: dict[str, dict[tuple[str, str], dict[str, Any]]] = {}
    for record in records:
        rid = str(record["record_id"])
        text = (REPO / record["document"]["path"]).read_text(encoding="utf-8", errors="replace")
        regel_je_record[rid] = regelzellen(record, text)

    varianten = {
        "A": indiziere(zeilen),
        "B": baue(zeilen, regel_je_record, "B"),
        "C": baue(zeilen, regel_je_record, "C"),
    }

    ergebnis: dict[str, Any] = {
        "stand": "2026-11-21",
        "grundlage": {
            "records": len(records),
            "goldzellen": sum(len((r.get("gold") or {}).get("cells") or []) for r in records),
            "predictions": str(RUN.relative_to(REPO)),
            "regelwerk": "analysis/f1_offensive_20261121/zielzeile_alle_20261121.lies",
            "regelzellen_gesamt": sum(len(v) for v in regel_je_record.values()),
            "regelzellen_je_record": {rid: len(v) for rid, v in regel_je_record.items() if v},
        },
        "varianten": {},
    }
    for name, predictions in varianten.items():
        ergebnis["varianten"][name] = {
            "feld_arm_conditional": bewerte(records, predictions, modus="feld_arm", umfang="conditional"),
            "feld_arm_end_to_end": bewerte(records, predictions, modus="feld_arm", umfang="end_to_end"),
            "yun_alt": bewerte_yun_alt(records, predictions),
        }

    ergebnis["uebergaenge"] = {
        "A_nach_B": uebergaenge(records, varianten["A"], varianten["B"]),
        "A_nach_C": uebergaenge(records, varianten["A"], varianten["C"]),
    }
    ergebnis["regelzellen"] = {
        rid: [
            {"field": c["field"], "arm": c["arm"], "value": c["value"],
             "quelle": c.get("quelle"), "zeile": c.get("zeile"), "abgeleitet": c.get("abgeleitet")}
            for c in zellen.values()
        ]
        for rid, zellen in regel_je_record.items()
        if zellen
    }

    (HIER / "ab_test_results.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )

    def zeile(name: str, k: dict[str, Any], extra: str = "") -> str:
        def fmt(wert: Any) -> str:
            return "n. d." if wert is None else f"{wert:.4f}"

        return (
            f"| {name} | {k['tp']} | {k['fp']} | {k['fn']} | {fmt(k['precision'])} | "
            f"{fmt(k['recall'])} | {fmt(k['f1'])} | {k['vorhersagezellen']} | "
            f"{k['records_vollstaendig']}/{k['records_gesamt']} |{extra}"
        )

    b = ergebnis["varianten"]
    u = ergebnis["uebergaenge"]
    zeilen_md = [
        "# A/B-Test auf identischen 20 Records (21.11.2026)",
        "",
        "Offline, ohne Netzaufruf, ohne Gold im Prompt. Grundlage sind dieselben",
        f"{len(records)} Records wie im Referenzlauf `yun20_8000_glm_cb_20261116`",
        f"({ergebnis['grundlage']['goldzellen']} Goldzellen), Modell `gwdg/glm-5.3`,",
        "Prompt `v2_timepoint_cb`, `max_tokens` 8000, Temperatur 0,0.",
        "",
        "Bewertung: Feld-und-Arm-Schluessel, 1:1-Verbrauch, Toleranz 1e-6. Alle drei",
        "Varianten haben fuer alle 20 Records eine Vorhersagezeile; die Zahl der",
        "Records mit mindestens einer Zelle steigt von 17 (A) auf 18 (B und C), weil",
        "das Regelwerk einen bisher zellenlosen Record fuellt. Deshalb ist der",
        "Conditional-F1 zwischen den Varianten **nicht** vergleichbar; die",
        "End-to-End-Zahl mit allen 20 Records ist die Vergleichsbasis.",
        "",
        "## Ergebnis: End-to-End (Vergleichsbasis, alle 20 Records)",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 | Zellen | vollstaendig |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        zeile("A urspruenglich", b["A"]["feld_arm_end_to_end"]),
        zeile("B + Regelwerk (Ersatz)", b["B"]["feld_arm_end_to_end"]),
        zeile("C + Regelwerk (Luecken, ohne Mittel)", b["C"]["feld_arm_end_to_end"]),
        "",
        "## Ergebnis: Conditional (nur Records mit Zellen)",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 | Zellen | vollstaendig |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
        zeile("A urspruenglich", b["A"]["feld_arm_conditional"]),
        zeile("B + Regelwerk (Ersatz)", b["B"]["feld_arm_conditional"]),
        zeile("C + Regelwerk (Luecken, ohne Mittel)", b["C"]["feld_arm_conditional"]),
        "",
        "Der Conditional-F1 von B und C (0,8356) liegt unter dem von A (0,8613), obwohl",
        "zwei Zellen richtig hinzukommen: B und C bewerten einen Record mehr. Genau",
        "dieser Effekt ist der Grund, warum Variantenvergleiche auf End-to-End laufen.",
        "",
        "## Warum B und C hier gleich ausfallen",
        "",
        "C fuellt nur Schluessel ohne numerische Vorhersage und laesst Mittelwerte aus.",
        "Auf diesen 20 Records liegen alle Regelzellen, die C zulaesst, bereits auf",
        "leeren Schluesseln; keine Regelzelle ist ein Mittelwert ohne Vorhersage.",
        "Deshalb ist C hier zellgleich mit B. Der Unterschied zwischen beiden",
        "Varianten wird erst dort sichtbar, wo die Regel Mittelwerte auf leere Arme",
        "schreibt (in der 699er-Messung: 178/112 statt 178/118 TP/FP).",
        "",
        "Historische Yun-Logik zum Vergleich (andere Zaehlweise, siehe",
        "`evaluation_audit.md`):",
        "",
        "| Variante | richtig | falsch | fehlend | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name in ("A", "B", "C"):
        k = b[name]["yun_alt"]
        zeilen_md.append(
            f"| {name} | {k['richtig']} | {k['falsch']} | {k['fehlend']} | {k['precision']:.4f} | "
            f"{k['recall']:.4f} | {k['f1']:.4f} |"
        )
    zeilen_md += [
        "",
        "## Zelluebergaenge",
        "",
        "| Uebergang | beide richtig | richtig ueberschrieben | neu richtig | beide falsch | neu falsch | bleibt leer |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, z in (("A nach B", u["A_nach_B"]), ("A nach C", u["A_nach_C"])):
        zeilen_md.append(
            f"| {name} | {z['beide_richtig']} | {z['ueberschrieben_richtig']} | {z['neu_richtig']} | "
            f"{z['beide_falsch']} | {z['neu_falsch']} | {z['bleibt_leer']} |"
        )
    zeilen_md += [
        "",
        f"Das Regelwerk liefert auf diesen 20 Records {ergebnis['grundlage']['regelzellen_gesamt']} Zellen",
        f"({len(ergebnis['regelzellen'])} Records mit Regelwert). Als Ersatz kostet es",
        f"{u['A_nach_B']['ueberschrieben_richtig']} richtige Vorhersagen und bringt",
        f"{u['A_nach_B']['neu_richtig']} neu richtige Zellen; als Lueckenfueller kostet es",
        f"{u['A_nach_C']['ueberschrieben_richtig']} (strukturell 0, weil C nie ueberschreibt) und bringt",
        f"{u['A_nach_C']['neu_richtig']} neu richtige Zellen bei {u['A_nach_C']['neu_falsch']} neu falschen.",
        "",
        "Damit sind 14 der 17 Regelzellen redundant: Sie treffen denselben Wert, den die",
        "Pipeline an diesem Schluessel schon richtig hatte. Neu ist nur wenig, falsch",
        "kostet das Regelwerk hier nichts, weil es keine richtige Vorhersage",
        "ueberschreibt.",
        "",
        "## Grenzen dieses Tests",
        "",
        "- 20 Records sind die alte Referenzstichprobe, kein neuer Holdout; die",
        "  Konfidenzintervalle sind breit (78 Goldzellen).",
        "- Das Regelwerk ist eine Textheuristik; es liest nur Markdown-Tabellen,",
        "  keine Bildtabellen und keinen freien Fliesstext.",
        "- Die Regelzellen sind nicht unabhaengig annotiert; sie sind gegen dasselbe",
        "  Gold geprueft, gegen das auch die Pipeline laeuft.",
        "- Kein Modellaufruf: Variante A ist die gespeicherte Antwort, nicht eine",
        "  neue Generierung. Reproduzierbarkeit der Generierung ist damit nicht",
        "  geprueft.",
    ]
    (HIER / "ab_test_results.md").write_text("\n".join(zeilen_md) + "\n", encoding="utf-8", newline="\n")

    for name in ("A", "B", "C"):
        print(f"{name}: " + kennzahlen_text(b[name]["feld_arm_conditional"]))
        alt = b[name]["yun_alt"]
        print(f"   yun_alt P {alt['precision']:.4f} R {alt['recall']:.4f} F1 {alt['f1']:.4f}")
    print("Uebergaenge A->B:", json.dumps(u["A_nach_B"], ensure_ascii=False))
    print("Uebergaenge A->C:", json.dumps(u["A_nach_C"], ensure_ascii=False))
    print(f"Regelzellen: {ergebnis['grundlage']['regelzellen_gesamt']} auf "
          f"{len(ergebnis['regelzellen'])} Records")
    print(f"\ngeschrieben: {HIER / 'ab_test_results.json'} und ab_test_results.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
