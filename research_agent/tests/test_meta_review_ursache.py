"""Einordnung von Abstinenzen nach Ursache (synthetische Volltexte).

Die Faelle bilden die Gruppen der UI-Demo vom 2026-12-11 nach: Review,
Protokoll, ungelesene Tabellenzeile (zwei und drei Arme), andere
Intervention, Zahlen nur im Fliesstext.
"""

from research_agent.meta import review_ursache as u

PICO = {"population": "Older adults undergoing surgery",
        "intervention": "Dexmedetomidine", "comparison": "Placebo",
        "outcome": "Postoperative delirium (POD) after surgery"}
FUELL = "\n\n" + ("Methods text without numbers. " * 160)


def test_kern_ohne_allgemeinwoerter():
    muster = u.kern_muster(PICO)
    assert muster.search("Delirium, n (%)") and muster.search("POD [n (%)]")
    assert not muster.search("Postoperative nausea after surgery")


def test_review_und_protokoll():
    review = "Table 1 Characteristics of included studies.\n| Author | Year |\n" + FUELL
    assert u.ordne_ein(review, PICO)["art"] == u.KEINE_PRIMAER
    spirit = ("Table 1 Standard protocol items: recommendations for Interventional "
              "Trials (SPIRIT)\n| Timepoint | Enrolment |\n" + FUELL)
    ergebnis = u.ordne_ein(spirit, PICO)
    assert ergebnis["art"] == u.KEINE_PRIMAER and "protokoll" in ergebnis["text"].lower()
    assert u.ordne_ein("kurz", PICO)["art"] == u.KEINE_PRIMAER


def test_kandidat_wird_vorgeschlagen():
    kandidat = {"label": "Postoperative delirium within 5 day, n (%)", "e1": 32,
                "n1": 174, "e2": 57, "n2": 174, "quote": "| ... |", "start": 10}
    andere = {"label": "Hypotension", "e1": 5, "n1": 174, "e2": 2, "n2": 174}
    text = ("Table 3\n| Measurement | Dexmedetomidine (n=174) | Placebo (n=174) |\n"
            + FUELL)
    ergebnis = u.ordne_ein(text, PICO, [andere, kandidat])
    assert ergebnis["art"] == u.ZAHLEN and ergebnis["kandidat"] is kandidat


def test_drei_arme_ohne_kandidat_mit_grund_und_sprungziel():
    text = ("Table 1\n| Characteristics | Dexmedetomidine (n = 36) | Propofol (n = 36) "
            "| Placebo (n = 36) |\n| Delirium, n (%) | 3 (8.3%) | 8 (22.2%) | 2 (5.6%) |\n"
            + FUELL)
    ergebnis = u.ordne_ein(text, PICO, [])
    assert ergebnis["art"] == u.ZAHLEN and "drei oder mehr" in ergebnis["text"]
    assert text[ergebnis["zeile"]["start"]:].startswith("| Delirium")


def test_andere_intervention_und_abkuerzung():
    fremd = ("Table 1\n| Characteristic | Suvorexant(n = 49) | Placebo(n = 51) |\n" + FUELL)
    assert u.ordne_ein(fremd, PICO, [])["art"] == u.ANDERE_FRAGE
    dex = ("Table 1\n| Characteristic | DEX Group (n = 35) | Control Group (n = 35) |\n"
           "Table 3\n| Outcome | DEX Group | Control Group |\n"
           "| Postoperative delirium, n (%) | 5 (14.3) | 13 (37.1) |\n" + FUELL)
    assert u.ordne_ein(dex, PICO, [])["art"] == u.ZAHLEN


def test_nur_fliesstext_braucht_gruppenbezug():
    text = ("CAM-ICU has a sensitivity of 72.5% for delirium.\n"
            "Delirium was present in 14 participants (10.8%) in Group A and 25 "
            "participants (19.2%) in Group B." + FUELL)
    ergebnis = u.ordne_ein(text, PICO, [])
    assert ergebnis["art"] == u.FLIESSTEXT and "Group A" in ergebnis["text"]
    assert ergebnis["zeile"]["start"] == text.index("Delirium was present")
