"""Harness zuerst, Mensch danach: Modellantworten werden offene Zeilen."""

import json

from research_agent.meta import review, review_harness

PICO = {"intervention": "Dexmedetomidine", "comparison": "Placebo",
        "outcome": "Postoperative delirium (POD)"}
FUELL = "\n\n" + ("Methods text without numbers. " * 160)
STUDIE = ("Table 2 Outcomes\n"
          "| Outcome | Dexmedetomidine (n=174) | Placebo (n=174) | P |\n"
          "| Postoperative delirium, n (%) | 32 (18.4) | 57 (32.8) | 0.002 |\n" + FUELL)
REVIEW = "Table 1 Characteristics of included studies.\n| Author | Year |\n" + FUELL


def _antwort(pmcid, *werte):
    felder = ("intervention_events", "intervention_group_size",
              "comparator_events", "comparator_group_size")
    return {"document_id": pmcid, "model": "gwdg/glm-5.3", "answer": {"cells": [
        {"field": f, "raw_value": w} for f, w in zip(felder, werte)]}}


def test_offene_zeile_mit_spans_und_ausschluss_von_reviews(tmp_path):
    mappe = tmp_path / "harness_x"
    mappe.mkdir()
    (mappe / "answers.jsonl").write_text("\n".join(json.dumps(a) for a in (
        _antwort("PMC1", "32 (18.4)", "174", "57 (32.8)", "174"),
        _antwort("PMC2", "289", "2686", "426", "2750"),
        _antwort("PMC3", "1", "2", "3", "4"))) + "\n", encoding="utf-8")
    texte = {"PMC1": STUDIE, "PMC2": REVIEW, "PMC3": STUDIE}
    zustand = {"pico": PICO, "zeilen": [{"pmcid": "PMC3", "row_id": "lauf-3"}],
               "abstinenz": [{"source_id": p} for p in ("PMC1", "PMC2", "PMC3")]}
    bericht = review_harness.trage_ein(zustand, tmp_path,
                                       lambda tid, p: ("t-" + p, texte[p]),
                                       lambda text, pico: [])
    assert [e["pmcid"] for e in bericht["eingetragen"]] == ["PMC1"]
    zeile = zustand["zeilen"][-1]
    assert zeile["entscheidung"] == review.OFFEN
    assert (zeile["events"], zeile["n_treatment"], zeile["events_control"],
            zeile["n_control"]) == (32, 174, 57, 174)
    assert STUDIE[zeile["quote_start"]:zeile["quote_end"]] == zeile["quote"]
    assert STUDIE[zeile["kopf_start"]:].startswith("| Outcome")
    assert zeile["arm_i"].startswith("Dexmedetomidine") and zeile["pruefung_befunde"] == []
    gruende = {u["pmcid"]: u["grund"] for u in bericht["uebersprungen"]}
    assert gruende == {"PMC2": "Keine Primärstudie"}       # PMC3 hat schon eine Zeile
