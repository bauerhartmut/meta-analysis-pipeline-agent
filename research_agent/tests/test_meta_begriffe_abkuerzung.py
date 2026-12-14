"""Kurze Abkuerzungen (`IQ`) bleiben in den PICO-Begriffen.

Lauf 20261214_151250 (IQ und Schulleistung): aus `early childhood IQ` wurden
nur `early` und `childhood`; die Comparison `IQ` wurde leer. Das
Interventionstor pruefte damit nicht mehr, ob eine Studie IQ behandelt.
"""
from research_agent.meta import literature
from research_agent.meta.reading import outcome_muster


def test_iq_bleibt_in_intervention_und_comparison():
    b = literature.pico_begriffe({"intervention": "early childhood IQ",
                                  "comparison": "IQ",
                                  "outcome": "academic achievement"})
    assert b["intervention"] == ["early", "childhood", "IQ"]
    assert b["comparison"] == ["IQ"]


def test_kurze_kleinwoerter_bleiben_draussen():
    b = literature.pico_begriffe({"intervention": "low dose of tea"})
    assert "of" not in b["intervention"]
    assert "tea" not in b["intervention"]
    assert "dose" in b["intervention"]


def test_outcome_muster_trifft_iq_als_wort():
    m = outcome_muster(["IQ"])
    assert m is not None
    assert m.search("full-scale IQ was measured")
    assert m.search("IQ percentile")
    assert not m.search("liquid intake")


def test_outcome_muster_ignoriert_zweibuchstaben_kleinwort():
    assert outcome_muster(["of"]) is None
