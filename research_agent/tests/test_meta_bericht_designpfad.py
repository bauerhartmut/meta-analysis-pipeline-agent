"""Der Bericht folgt dem Designpfad: ein Korrelationslauf traegt keine
RCT-/2x2-Saetze, ein RCT-Lauf behaelt sie (bericht_fix_20261217)."""

import re

from research_agent.meta import manuscript as M

_VERBOTEN = re.compile(r"2x2|randomisiert|Ereignis|Armzahl|E1/|ln\(OR\)|"
                       r"Hedges|Intervention:|\| Intervention \|", re.I)


def _lauf():
    return {"topic": "Schlaf und Stress", "forschungsfrage": "Wie stark?",
            "modus": "hybrid",
            "gatekeeper": [{"pmcid": "PMC1", "vorpruefung": "pruefen",
                            "anzahl_treffer": 2, "eingeschlossen": True},
                           {"pmcid": "PMC2", "vorpruefung": "pruefen",
                            "anzahl_treffer": 1, "eingeschlossen": True},
                           {"pmcid": "PMC3", "vorpruefung": "pruefen",
                            "anzahl_treffer": 1, "eingeschlossen": True}],
            "kandidaten": [], "pico": {}}


def _zeile(sid, r, n, est, se):
    return {"source_id": sid, "row_id": sid + "x", "effect": r,
            "effect_type": "r", "n": n, "est": est, "se": se,
            "scale": "fisher_z", "outcome": "perceived stress",
            "quote": "r = %s" % r, "quote_start": 0, "freigabe": "mensch"}


def _analyse(design):
    return {"design": design,
            "usable": [_zeile("pmc:PMC1", 0.3, 100, 0.3095, 0.1015),
                       _zeile("pmc:PMC2", 0.4, 200, 0.4236, 0.0712)],
            "pool_reml": {"k": 2, "pooled": 0.38, "hksj_low": 0.2,
                          "hksj_high": 0.5, "i2": 10.0, "tau2_reml": 0.001},
            "pool_r": {"r": 0.36, "hksj_low": 0.2, "hksj_high": 0.46},
            "validierung": {"status": "needs_review", "blockers": [],
                            "warnings": []}}


_PICO = {"population": "students", "intervention": "sleep quality",
         "outcome": "perceived stress"}


def test_korrelationsbericht_ohne_rct_saetze():
    text = M.manuskript_text(_analyse("beobachtung"), _lauf(), {}, "", "",
                             _PICO)
    assert not _VERBOTEN.findall(text), _VERBOTEN.findall(text)
    assert "| Exposition | sleep quality |" in text
    assert "Beobachtungsstudien" in text
    assert "| Studie | n | r | Fisher-z |" in text
    assert "keine gedruckte Korrelation" in text
    # Studie ohne poolbare Zeile: Begruendung ohne 2x2-Tafel.
    assert "tragen keine poolbare Korrelation" in text


def test_korrelations_audit_rechnet_atanh_nach():
    audit = M.audit_text(_analyse("beobachtung"), _lauf(), {})
    assert not _VERBOTEN.findall(audit)
    assert "| n | r | Fisher-z | SE | atanh(r) |" in audit
    assert "0,3095" in audit  # atanh(0,3)


def test_rct_bericht_behaelt_2x2_saetze():
    text = M.manuskript_text(_analyse("rct"), _lauf(), {}, "", "", _PICO)
    assert "randomisierte kontrollierte Studien" in text
    assert "2x2-Tafeln werden mit `meta/convert.py`" in text
    assert "| Intervention | sleep quality |" in text
