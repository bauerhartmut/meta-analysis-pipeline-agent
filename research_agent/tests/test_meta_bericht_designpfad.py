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


# --- PRISMA-Fluss: Exportgrenze, Relevanzregel, Obergrenze, Rechenprobe ----

def _prisma_lauf():
    gate = ([{"pmcid": "PMC1", "vorpruefung": "pruefen", "anzahl_treffer": 2,
              "eingeschlossen": True},
             {"pmcid": "PMC2", "vorpruefung": "pruefen", "anzahl_treffer": 1,
              "eingeschlossen": True},
             {"pmcid": "PMC3", "vorpruefung": "pruefen", "anzahl_treffer": 1,
              "eingeschlossen": True},
             # geeignet, aber ueber der Obergrenze
             {"pmcid": "PMC4", "vorpruefung": "pruefen", "anzahl_treffer": 1,
              "eingeschlossen": False, "befund": "Korrelationen gedruckt"},
             # Treffer, aber Relevanzregel
             {"pmcid": "PMC5", "vorpruefung": "pruefen", "anzahl_treffer": 1,
              "eingeschlossen": False,
              "befund": "Uebersichtsarbeit (Titel) - nicht ausgewaehlt"},
             {"pmcid": "PMC6", "vorpruefung": "pruefen", "anzahl_treffer": 0},
             {"pmcid": "PMC7", "vorpruefung": "kein_volltext"},
             {"pmcid": "", "vorpruefung": "kein_volltext"},
             {"pmcid": "PMC9", "vorpruefung": "ausgeschlossen"}])
    lauf = _lauf()
    lauf.update({"gatekeeper": gate, "treffer_gesamt": 30, "exportiert": 9,
                 "suche": {"q1": {"treffer_gesamt": 20, "exportiert": 6},
                           "q2": {"treffer_gesamt": 10, "exportiert": 5},
                           "ueberschneidung": 2, "nach_deduplizierung": 9}})
    return lauf


def _prisma_analyse():
    a = _analyse("beobachtung")
    a["verworfen_ziel"] = [{"id": "z1", "source_id": "pmc:PMC3",
                            "grund": "beta"}]
    a["refused_gate"] = []
    # Unabhaengige Zaehlung: alle 3 eingeschlossenen Quellen tragen Zeilen.
    a["prisma"] = {"effects_with_source": 3}
    return a


def test_prisma_fluss_geht_auf():
    text = M.manuskript_text(_prisma_analyse(), _prisma_lauf(), {}, "", "",
                             _PICO)
    for zeile in ("| Identifizierte Datensätze (beide Abfragen) | 30 |",
                  "| Nicht exportiert (Exportgrenze je Abfrage) | 19 |",
                  "| Exportiert aus beiden Abfragen | 11 |",
                  "| Nach Deduplizierung | 9 |",
                  "| Kein freier Volltext (kein PMCID oder Volltext leer) | 2 |",
                  "| Volltexte lokal geprüft | 6 |",
                  "| Ausgeschlossen im Volltext: keine gedruckte Korrelation | 1 |",
                  "| Mit gedruckter Korrelation | 5 |",
                  "| Nach Volltextprüfung geeignet | 4 |",
                  "| Nicht gelesen: Obergrenze der Studienzahl (Relevanzrang) | 1 |",
                  "| Eingeschlossen und gelesen | 3 |",
                  "| Alle Zeilen am Zieltor verworfen | 1 |",
                  "| Mit poolbarer Korrelation | 2 |"):
        assert zeile in text, zeile
    assert "| Beide Abfragen zusammen |" not in text
    assert "| Ohne Effektzeile in der Lauf-DB | 0 |" in text
    # Volltext -> geeignet gilt aus dem Gatekeeper per Definition und zaehlt
    # nicht; die uebrigen 5 sind unabhaengig.
    assert ("Rechenprobe des Flusses: alle 5 unabhängig prüfbaren "
            "Übergänge gehen auf") in text


def test_prisma_rechenprobe_prueft_zieltor_abgaenge_unabhaengig():
    a = _prisma_analyse()
    a["prisma"] = {"effects_with_source": 2}  # eine Quelle ohne Zeile
    text = M.manuskript_text(a, _prisma_lauf(), {}, "", "", _PICO)
    assert "eingeschlossen → poolbar: 3 − 1 − 1 − 0 − 0 = 1, berichtet 2" in text


def test_prisma_db_zaehlung_ueber_einschluss_wird_nicht_negativ():
    # Die Lauf-DB zaehlt mehr Quellen mit Zeilen als eingeschlossen sind:
    # dann ist die Zahl keine Teilmenge, es gilt die Differenz.
    a = _prisma_analyse()
    a["prisma"] = {"effects_with_source": 9}
    text = M.manuskript_text(a, _prisma_lauf(), {}, "", "", _PICO)
    assert "| Übrige ohne Zeile am Zieltor (als Differenz) | 0 |" in text
    assert not re.search(r"\| -\d+ \|", text)


def test_prisma_armpruefung_ist_eigene_stufe():
    a = _prisma_analyse()
    a["design"] = "rct"
    a["verworfen_ziel"] = []
    a["armpruefung"] = {"ausgefuehrt": True,
                        "entfernt": [{"source_id": "pmc:PMC3"}]}
    text = M.manuskript_text(a, _prisma_lauf(), {}, "", "", _PICO)
    assert "| Alle Zeilen in der Armprüfung entfernt | 1 |" in text
    assert "| Nicht gelesen: Obergrenze der Studienzahl (Rangfolge) | 1 |" in text
    assert "alle 5 unabhängig prüfbaren Übergänge gehen auf" in text


def test_prisma_ohne_unabhaengige_zaehlung_ist_differenz():
    a = _prisma_analyse()
    del a["prisma"]
    text = M.manuskript_text(a, _prisma_lauf(), {}, "", "", _PICO)
    assert "| Übrige ohne Zeile am Zieltor (als Differenz) | 0 |" in text
    assert "alle 4 unabhängig prüfbaren Übergänge gehen auf" in text


def test_prisma_rechenprobe_benennt_luecke():
    lauf = _prisma_lauf()
    lauf["suche"]["nach_deduplizierung"] = 10  # 11 - 2 = 9, nicht 10
    text = M.manuskript_text(_prisma_analyse(), lauf, {}, "", "", _PICO)
    assert "Export → Deduplizierung: 11 − 2 = 9, berichtet 10" in text


def test_gatekeeper_ohne_vorpruefung_gibt_keine_nullen():
    lauf = _prisma_lauf()
    lauf["gatekeeper"] = [{"pmcid": "PMC1"}, {"pmcid": "PMC2"}]
    text = M.manuskript_text(_prisma_analyse(), lauf, {}, "", "", _PICO)
    assert "| Volltexte lokal geprüft | nicht erfasst |" in text


def test_praediktionsintervall_auf_r_skala_und_i2_beschriftet():
    a = _analyse("beobachtung")
    a["pool_reml"].update({"pi_low": 0.24282938713109753,
                           "pi_high": 0.5397365205525768, "i2": 73.554})
    abgleich = {"max_abweichung": 1e-7,
                "r": {"I2_metafor": 79.380, "version": "5.2.1"}}
    text = M.manuskript_text(a, _lauf(), abgleich, "", "", _PICO)
    assert ("95 %-Prädiktionsintervall, zurück nach r (tanh): 0,238 bis "
            "0,493 (z-Skala: 0,243 bis 0,540)") in text
    assert "Prädiktionsintervall r 0,238 bis 0,493" in text
    assert ("I² = 73,6 % (Q-basiert, (Q − df)/Q), 79,4 % nach R `metafor` "
            "(τ²-basiert, REML)") in text
    assert "Prediction Interval" not in text
