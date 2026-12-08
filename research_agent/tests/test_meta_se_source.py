"""Herkunft der Praezision (`se_source`) und 2x2-Roundtrip (Teil A).

Anlass: `se` allein sagt nicht, ob die Zahl gedruckt war oder aus gerundeten
Intervallgrenzen gerechnet wurde. Bei S007/R001 liegen beide Wege 2,4e-5
auseinander (berichte/verifikation.json), weshalb ohne `se_source` eine
Formelabweichung von einer ungenaueren Eingabe nicht zu trennen ist.

Kein Modell, kein Netz: die Tests lesen und rechnen nur.
"""

from research_agent.database import Database
from research_agent.meta.convert import g_from_2x2
from research_agent.meta.extraction import EffectExtractor, derive_se
from research_agent.meta.pooling import standardize

# S007/R001, wie gedruckt: Mittelwertsdifferenz 0.26 mit SE 0.95 und CI
# [-1.6, 2.12] bei 300 je Arm. Publiziertes g: 0.02231818233968071
# (data/meta_nachbau/arxiv_2512.01431/.../berichte/verifikation.json).
S007_R001 = {
    "effect_type": "mean_diff",
    "effect": 0.26,
    "ci_low": -1.6,
    "ci_high": 2.12,
    "ci_level": 0.95,
    "n_treatment": 300,
    "n_control": 300,
    "quote_start": 0,
}
S007_GEDRUCKT = 0.02231818233968071


def test_herkunft_unterscheidet_gedruckt_von_abgeleitet():
    """Dieselbe Zeile, zwei Praezisionsquellen - der Abstand ist die Herkunft."""
    aus_ci = derive_se(S007_R001["ci_low"], S007_R001["ci_high"], 0.95)
    assert aus_ci is not None and abs(aus_ci - 0.9489970298798565) < 1e-12

    gedruckt = standardize(dict(S007_R001, se=0.95, se_source="reported"))
    abgeleitet = standardize(dict(S007_R001, se=aus_ci,
                                  se_source="derived_from_ci"))

    assert gedruckt[2] == "hedges_g" and gedruckt[3] == ""
    assert abs(gedruckt[0] - S007_GEDRUCKT) < 1e-6
    # Die abgeleitete Streuung ist die schlechtere Eingabe, nicht die
    # schlechtere Formel: derselbe Weg, andere Zahl hinter dem Komma.
    assert abs(abgeleitet[0] - S007_GEDRUCKT) > 1e-5
    assert gedruckt[0] != abgeleitet[0]


def test_ohne_herkunft_gilt_das_alte_verhalten():
    """Bestehende Zeilen (se_source '') rechnen unveraendert."""
    aus_ci = derive_se(S007_R001["ci_low"], S007_R001["ci_high"], 0.95)
    alt = standardize(dict(S007_R001, se=aus_ci))
    herkunft = standardize(dict(S007_R001, se=aus_ci, se_source="derived_from_ci"))
    assert alt[0] == herkunft[0] and alt[1] == herkunft[1]


def test_gedruckter_se_geht_der_ci_rundung_vor():
    """Beim Verhaeltnismass waehlt `g_from_or` sonst das Intervall."""
    zeile = {
        "effect_type": "or", "effect": 1.812,
        "ci_low": 1.26, "ci_high": 2.607, "ci_level": 0.95,
        "se": 0.16, "se_source": "reported",
        "n_treatment": 150, "n_control": 150, "quote_start": 0,
    }
    gedruckt = standardize(dict(zeile))
    aus_ci = standardize(dict(zeile, se_source="derived_from_ci"))
    assert gedruckt[2] == "hedges_g"
    # Gleicher Punktwert (der kommt aus ln(OR)), andere Streuung.
    assert abs(gedruckt[0] - aus_ci[0]) < 1e-12
    assert abs(gedruckt[1]) < abs(aus_ci[1])


def test_events_control_ueberlebt_den_db_roundtrip():
    """Ohne die zweite Zelle war der 2x2-Pfad nur im Speicher vollstaendig."""
    db = Database(":memory:")
    db.save_study_effect({
        "id": "tafel1", "source_id": "s-tafel", "outcome": "conversion",
        "effect_type": "or", "effect": 1.5,
        "events": 12, "events_control": 30,
        "n_treatment": 300, "n_control": 300,
        "quote": "12/300 vs. 30/300", "quote_start": 0, "quote_end": 18,
    })
    gespeichert = db.get_study_effects(source_id="s-tafel")[0]
    assert gespeichert["events_control"] == 30
    assert gespeichert["se_source"] == ""

    erwartet = g_from_2x2(12, 300, 30, 300)
    g, se, skala, grund = standardize(gespeichert)
    assert skala == "hedges_g" and grund == ""
    assert abs(g - erwartet.g) < 1e-12
    assert abs(se - erwartet.se) < 1e-12


def test_ohne_zweiten_arm_keine_2x2_konvertierung():
    """Eine halbe Tafel ist keine Tafel: die Zeile bleibt ohne g."""
    db = Database(":memory:")
    db.save_study_effect({
        "id": "tafel2", "source_id": "s-halb", "outcome": "conversion",
        "effect_type": "or", "effect": 1.5, "events": 12,
        "n_treatment": 300, "n_control": 300,
        "quote": "12/300", "quote_start": 0, "quote_end": 6,
    })
    g, se, skala, grund = standardize(db.get_study_effects(source_id="s-halb")[0])
    assert g is None and skala == ""
    assert grund  # ein Grund, kein stilles Nichts


def _normalize(item):
    """`_normalize` ohne Modell und ohne DB: es liest nur das Objekt."""
    return object.__new__(EffectExtractor)._normalize(item)


def test_normalize_kennzeichnet_die_herkunft():
    gedruckt = _normalize({"effect": 0.26, "se": 0.95,
                           "quote": "0.26 (0.95)"})
    assert gedruckt["se_source"] == "reported"
    assert gedruckt["se"] == 0.95

    abgeleitet = _normalize({"effect": 1.812, "ci_low": 1.26,
                             "ci_high": 2.607, "quote": "OR 1.81 [1.26, 2.61]"})
    assert abgeleitet["se_source"] == "derived_from_ci"
    assert abs(abgeleitet["se"] - 0.34362876323875446) < 1e-12

    ohne = _normalize({"effect": 0.26, "quote": "0.26"})
    assert ohne["se"] is None and ohne["se_source"] == ""
