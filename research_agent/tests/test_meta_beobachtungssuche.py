"""Suche fuer beobachtende Fragen: Zeitwoerter raus, Such-Familien rein.

Messung 14.12.2026 (analysis/iq_schule_extraktion_20261214): ein nacktes
`intelligence` zog `emotional`/`artificial intelligence` herein (1110 Treffer).
"""
from research_agent.meta import projects
from research_agent.meta.literature import fallback_query, ohne_zeitwoerter

PICO = {"intervention": ["early childhood IQ", "cognitive ability"],
        "comparison": ["IQ"],
        "outcome": ["academic achievement", "school performance"]}


def test_rct_abfrage_bleibt_byte_gleich():
    assert (fallback_query(PICO, mit_design=True)
            == fallback_query(PICO, mit_design=True, design=""))
    assert (fallback_query(PICO, mit_design=True)
            == fallback_query(PICO, mit_design=True, design="rct",
                              synonyme=True))


def test_zeitwoerter_fallen_aus_der_exposition():
    assert ohne_zeitwoerter("early childhood IQ") == "IQ"
    q = fallback_query({k: v[:1] for k, v in PICO.items()},
                       mit_design=False, design="beobachtung")
    assert q.startswith('TITLE_ABS:"IQ" AND')
    assert "childhood" not in q


def test_suchfamilien_ohne_nacktes_intelligence():
    q = fallback_query(PICO, mit_design=False, design="beobachtung",
                       synonyme=True)
    assert 'TITLE_ABS:"intelligence quotient"' in q
    assert 'TITLE_ABS:"school achievement"' in q
    assert 'TITLE_ABS:"intelligence")' not in q
    assert 'TITLE_ABS:"intelligence" ' not in q
    # Tor-Messbegriffe gehoeren nicht in die Suche.
    assert 'TITLE_ABS:"math"' not in q
    assert 'TITLE_ABS:"percentile"' not in q


def test_fremde_frage_oeffnet_keine_familie():
    q = fallback_query({"intervention": ["smoking"], "outcome": ["mortality"]},
                       mit_design=False, design="beobachtung", synonyme=True)
    assert q == ('TITLE_ABS:"smoking" AND TITLE_ABS:"mortality" '
                 "AND OPEN_ACCESS:Y AND HAS_FT:Y")


def test_query_builder_version_erzwingt_neue_abfrage():
    assert projects.QUERY_BUILDER_VERSION >= 3
