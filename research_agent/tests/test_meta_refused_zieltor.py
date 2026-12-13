"""Verworfene Zielzeilen erscheinen in der Review mit lesbarem Grund.

Anlass Lauf 20261213_203943: 98 gelesene Effektzeilen, davon 61 Korrelationen
ohne Fallzahl. Alle verworfen, aber die Review-Oberflaeche zeigte nur eine
leere Liste. Jetzt wandern sie mit Grund in `refused` (`herkunft = zieltor`).
"""

from __future__ import annotations

from research_agent.meta import orchestrator as O


def test_korrelation_ohne_fallzahl_hat_einen_lesbaren_grund():
    grund = O._abstinenz_grund("keine Ereigniszahlen fuer beide Arme", "r",
                               "Follow-up WIAT Math")
    assert grund == "Korrelation ohne Fallzahl - nicht poolbar " \
                    "(Follow-up WIAT Math)"


def test_anderer_grund_bleibt_erhalten_und_nennt_das_outcome():
    grund = O._abstinenz_grund("Studie nennt keine Kontrollbedingung "
                               "(Titel/Abstract)", "beta", "Total IQ, age 8")
    assert grund.startswith("Studie nennt keine Kontrollbedingung")
    assert grund.endswith("(Total IQ, age 8)")


def test_ohne_outcome_bleibt_nur_der_grund():
    assert O._abstinenz_grund("keine Fallzahl je Arm", "mean_diff", "") == \
        "keine Fallzahl je Arm"


def test_verworfene_zeile_wird_eine_review_zeile_mit_grund():
    verworfen = [{"id": "r7", "source_id": "pmc:PMC2839522",
                  "outcome": "Follow-up WIAT Math",
                  "grund": "keine Ereigniszahlen fuer beide Arme"}]
    rows = [{"id": "r7", "source_id": "pmc:PMC2839522", "effect": 0.2,
             "effect_type": "r", "quote": "| WIAT Math | .20 | 120 |",
             "quote_start": 10, "quote_end": 32, "disputed": 0}]
    raus = O._verworfene_als_review(verworfen, rows)
    assert len(raus) == 1
    eintrag = raus[0]
    assert eintrag["herkunft"] == "zieltor"
    assert eintrag["reason"].startswith("Korrelation ohne Fallzahl")
    assert eintrag["effect_type"] == "r"
    assert eintrag["effect"] == 0.2
    assert eintrag["row_id"] == "r7"
    assert eintrag["quote"].startswith("| WIAT Math")
