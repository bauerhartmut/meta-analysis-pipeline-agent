"""Tests fuer den generischen 2x2-Leser in `meta/reading.py`.

Geprueft wird nur, was der Leser behauptet: eine Zeile mit gedruckten
`Ereignisse/N`-Paaren, ein verifizierter Zeichenbereich und keine Zahl ohne
Beleg. Die Themenwoerter kommen aus dem Test, nie aus dem Modul.
"""

from __future__ import annotations

from research_agent.meta.reading import (
    abgeleitete_2x2_zeile, gedruckte_2x2, outcome_muster, zwei_mal_zwei_beleg,
)

# Zeile mit beiden Armen in einer Zeile (haeufige Tabellenform).
TEXT = """Randomised trial of the intervention.

Results

Table 2 Adverse events (transfusion)
Intervention 12/300 versus control 30/300

The transfusion rate was 9/300 in the intervention arm and 21/300 in the
control arm.
"""

# Wertzeile mit beiden Ereigniszahlen, Armzahlen in der Kopfzeile.
TEXT_KOPF = """Table 3 Transfusion
Group            N=120   N=130
Events           7       18
"""

BEGRIFFE = ["transfusion"]


def _paare(text: str) -> list:
    return [tuple(p) for t in gedruckte_2x2(text, BEGRIFFE)
            for p in (t.get("paare") or [])]


def test_outcome_muster_ohne_begriffe_ist_leer():
    assert outcome_muster([]) is None
    assert outcome_muster(["", " "]) is None


def test_outcome_muster_findet_langes_wort():
    muster = outcome_muster(["transfusion rate"])
    assert muster is not None
    assert muster.search("the transfusion rate was low")


def test_gedruckte_2x2_liest_beide_paare_einer_zeile():
    treffer = gedruckte_2x2(TEXT, BEGRIFFE)
    assert treffer, "keine Zeile mit zwei Paaren gefunden"
    paare = _paare(TEXT)
    assert (12, 300) in paare
    assert (30, 300) in paare
    for t in treffer:
        assert t["verifiziert"] is True
        assert TEXT[t["start"]:t["end"]] == t["quote"]


def test_gedruckte_2x2_verwirft_ereignis_groesser_als_arm():
    text = "Table 1\nTransfusion 400/300 30/300 21/300\n"
    paare = _paare(text)
    assert (400, 300) not in paare
    assert (30, 300) in paare


def test_gedruckte_2x2_ohne_paare_und_ohne_tabelle_ist_leer():
    text = "The transfusion rate was lower, but no counts were printed.\n"
    assert gedruckte_2x2(text, BEGRIFFE) == []


def test_nur_paare_ignoriert_reine_zahlenzeilen():
    text = "Transfusion\n1 2 3 4 5 6\n"
    assert gedruckte_2x2(text, BEGRIFFE, nur_paare=True) == []
    assert gedruckte_2x2(text, BEGRIFFE, nur_paare=False)


def test_beleg_form_zeile_mit_beiden_armen():
    belege = zwei_mal_zwei_beleg(TEXT, 12, 30, 300, 300, BEGRIFFE)
    assert belege
    erster = belege[0]
    assert erster["form"] == "zeile_mit_beiden_armen"
    assert TEXT[erster["start"]:
                erster["start"] + len(erster["quote"])] == erster["quote"]
    assert "12/300" in erster["quote"] and "30/300" in erster["quote"]


def test_beleg_form_wertzeile_plus_kopfzeile():
    belege = zwei_mal_zwei_beleg(TEXT_KOPF, 7, 18, 120, 130, BEGRIFFE)
    assert belege, "Wertzeile plus Kopfzeile nicht gefunden"
    treffer = belege[0]
    assert treffer["form"] == "wertzeile_plus_kopfzeile"
    assert treffer["kopf"], "Kopfzeile fehlt"
    assert TEXT_KOPF[treffer["start"]:
                     treffer["start"] + len(treffer["quote"])] == treffer["quote"]
    assert TEXT_KOPF[treffer["kopf_start"]:
                     treffer["kopf_start"] + len(treffer["kopf"])] == treffer["kopf"]


def test_beleg_ohne_gedruckte_zahlen_ist_leer():
    assert zwei_mal_zwei_beleg(TEXT, 5, 6, 300, 300, BEGRIFFE) == []
    assert zwei_mal_zwei_beleg("", 12, 30, 300, 300, BEGRIFFE) == []


def test_abgeleitete_zeile_braucht_verifizierten_span():
    zeile = {"id": "row-1", "source_id": "pmc:PMC1", "study_id": "STUDY-1",
             "outcome": "transfusion", "comparison": "intervention vs control",
             "events": 12, "events_control": 30,
             "n_treatment": 300, "n_control": 300,
             "direction": "higher = more transfusions",
             "quote": "Intervention 12/300 versus control 30/300",
             "quote_start": -1}
    # Ohne Volltext gibt es keinen Beleg: keine Zeile.
    assert abgeleitete_2x2_zeile(zeile, "", "") is None
    # Mit Volltext und gedruckter Zeile entsteht die Zeile mit Span.
    neu = abgeleitete_2x2_zeile(zeile, TEXT, "text-1", BEGRIFFE)
    assert neu is not None
    assert neu.extraction_kind == "deterministic_2x2"
    assert neu.events == 12 and neu.events_control == 30
    assert neu.quote_start >= 0
    assert TEXT[neu.quote_start:neu.quote_start + len(neu.quote)] == neu.quote
    assert neu.effect > 0 and neu.se > 0


def test_abgeleitete_zeile_verwirft_zitat_mitten_im_wort():
    start = TEXT.index("ransfusion rate was")
    zeile = {"id": "row-2", "source_id": "pmc:PMC1",
             "outcome": "transfusion", "events": 9, "events_control": 21,
             "n_treatment": 300, "n_control": 300,
             "direction": "higher = more transfusions",
             "quote": TEXT[start:start + 25], "quote_start": start}
    neu = abgeleitete_2x2_zeile(zeile, TEXT, "", BEGRIFFE)
    # Der Beleg wird auf einen Wortanfang zurueckgezogen (oder es gibt keine
    # Zeile) - nie ein Span, der mitten im Wort beginnt.
    if neu is not None:
        assert neu.quote_start == 0 or not TEXT[neu.quote_start - 1].isalnum()
        assert TEXT[neu.quote_start:neu.quote_start + len(neu.quote)] == neu.quote
