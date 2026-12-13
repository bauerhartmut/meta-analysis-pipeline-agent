"""Test der Treffer-Vorschau im Studio (ohne Netz)."""

from __future__ import annotations

import pytest

from research_agent.meta import projects, studio_ui

DE_PICO = {
    "population": "Erwachsene nach einer Operation",
    "intervention": "Dexmedetomidin",
    "comparison": "Placebo",
    "outcome": "postoperatives Delir",
}


@pytest.fixture()
def basis(tmp_path):
    ordner = tmp_path / "projekte"
    ordner.mkdir()
    return ordner


def test_suchvorschau_zaehlt_beide_queries(basis, monkeypatch):
    projekt = projects.neues_projekt("Delir", basis=basis,
                                     these="Senkt Dexmedetomidin das Delir?")
    projekt = projects.konfiguriere(projekt["pfad"], pico=DE_PICO, basis=basis)
    gesehen = []

    def zaehle(query):
        gesehen.append(query)
        return 7

    monkeypatch.setattr(projects, "trefferzahl_leicht", zaehle)
    aus = studio_ui._suchvorschau(projekt["pfad"])
    assert aus["treffer_eng"] == 7
    assert aus["treffer_weit"] == 7
    assert 1 <= len(gesehen) <= 2
    assert aus["fehler"] == ""
