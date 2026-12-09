"""Mehrfenster-Lesung, Stichproben-Belege und Vererbungs-Gate (Teil B).

Die Tests belegen drei Dinge: Fenster schneiden nach Abschnittsgrenzen und
ihre Spans passen genau auf den Text, Fallzahlen werden nur mit verifiziertem
Zitat gelesen, und vererbt wird nur bei eindeutiger Zuordnung - sonst bleibt
die Zeile NULL.

Kein Modell, kein Netz.
"""

from research_agent.database import Database
from research_agent.meta.reading import (ergebnisfenster, fenster,
                                         inherit_arm_counts, msd_paare,
                                         msd_tabellen, read_sample_mentions,
                                         study_sample, vererbungs_gate)
from research_agent.meta.studies import (ensure_study_schema,
                                         get_study_sample,
                                         link_publication_to_study,
                                         register_publication, register_study,
                                         set_study_sample)
from research_agent.meta.pooling import standardize

TEXT = (
    "Front matter. This paper studies persuasion.\n\n"
    "Methods\n"
    "We recruited 5, 198 participants from Prolific and assigned them to four "
    "conditions. The survey ran online.\n\n"
    "Results\n"
    "The pooled continuous outcome rose by 0.26 (0.95) points, and the "
    "binary index by 0.001 (0.010).\n"
)


def _abschnitte(text=TEXT):
    """Abschnittskarte von Hand: genau die Grenzen, die der Test braucht."""
    return [
        {"title": "Front matter", "key": "front_matter", "start": 0,
         "end": text.index("Methods"), "is_references": False},
        {"title": "Methods", "key": "methods",
         "start": text.index("Methods"), "end": text.index("Results"),
         "is_references": False},
        {"title": "Results", "key": "results",
         "start": text.index("Results"), "end": len(text),
         "is_references": False},
    ]


def test_fenster_trennen_methoden_und_ergebnis():
    teile = fenster(TEXT, _abschnitte())
    arten = {f.key: f for f in teile}
    assert set(arten) == {"context", "results"}
    assert "5, 198" in arten["context"].text
    assert "0.26" in arten["results"].text
    # Der Span ist der Text, nicht eine Kopie daneben.
    for f in teile:
        assert TEXT[f.start:f.end] == f.text
        assert f.abgeschnitten is False


def test_zu_langer_abschnitt_wird_als_abgeschnitten_ausgewiesen():
    lang = TEXT.replace("The survey ran online.",
                        "The survey ran online. " + "Fuelltext. " * 60)
    abschnitte = _abschnitte(lang)
    teile = fenster(lang, abschnitte, budget=400)
    kontext = [f for f in teile if f.key == "context"][0]
    assert kontext.abgeschnitten is True
    assert kontext.roh_laenge > len(kontext.text)
    assert "Budget" in kontext.grund
    assert lang[kontext.start:kontext.end] == kontext.text
    # Nicht mitten im Satz: das Fenster endet an einer Absatz- oder Satzgrenze.
    assert kontext.text.rstrip().endswith(".")


def test_ohne_abschnittskarte_bleibt_ein_fenster():
    teile = fenster(TEXT, [], budget=100)
    assert len(teile) == 1 and teile[0].key == "full_text"
    assert teile[0].text == TEXT[:100]
    assert "keine Abschnittskarte" in teile[0].grund


def test_fallzahlen_werden_mit_verifiziertem_zitat_gelesen():
    text = ("We recruited 5, 198 participants from Prolific. Our final sample "
            "was 1203. N = 3, 412 participants answered later. We sought a "
            "sample size of 1200 participants.")
    treffer = read_sample_mentions(text)
    werte = sorted(t.n_total for t in treffer if t.art == "total")
    assert werte == [1200, 1203, 3412, 5198]
    stark = {t.n_total: t.stark for t in treffer if t.art == "total"}
    # An ein Teilnehmerwort gebunden: 5198, 3412, 1200, 1203.
    assert stark[5198] and stark[3412] and stark[1200] and stark[1203]
    for t in treffer:
        assert text[t.start:t.end] == t.quote
        assert t.quote


def test_blosse_n_angabe_ist_keine_stichprobe():
    text = ("Methods\nIn the model N = 8122 observations entered the "
            "regression.\n\nResults\nThe effect was 0.26.\n")
    probe = study_sample(text, _abschnitte(text))
    assert probe["n_total"] is None
    assert "schwache N-Angabe" in probe["grund"]
    assert probe["zitate"][0]["n_total"] == 8122  # gelesen, nicht uebernommen


def test_zwei_gesamtzahlen_ergeben_keine_stichprobe():
    text = ("Methods\nIn two survey experiments a total of 10,417 participants "
            "were surveyed across three domains. We recruited 5, 198 "
            "participants from Prolific.\n"
            "Results\nThe effect was 0.26.\n")
    probe = study_sample(text, _abschnitte(text))
    assert probe["n_total"] is None
    assert "mehrere Gesamtzahlen" in probe["grund"]
    assert "5198" in probe["grund"] and "10417" in probe["grund"]


def test_eine_gesamtzahl_wird_uebernommen():
    probe = study_sample(TEXT, _abschnitte())
    assert probe["n_total"] == 5198
    assert probe["n_treatment"] is None and probe["n_control"] is None


def test_zahl_pro_bedingung_ist_keine_armzahl():
    text = ("Methods\nWe recruited a convenience sample. We pre-registered "
            "seeking 1200 participants (300 participants per condition). "
            "Our final sample was 1203.\n\nResults\nThe effect was 0.26.\n")
    probe = study_sample(text, _abschnitte(text))
    assert probe["n_per_condition"] == 300
    assert probe["n_treatment"] is None and probe["n_control"] is None


def test_ausdrueckliche_aufteilung_wird_uebernommen():
    text = ("Methods\nParticipants were split 1300 vs. 1300 participants "
            "across the two arms.\n\nResults\nThe effect was 0.26.\n")
    probe = study_sample(text, _abschnitte(text))
    assert probe["n_treatment"] == 1300 and probe["n_control"] == 1300


def test_gate_verlangt_beleg_und_eindeutigkeit():
    studie = {"n_treatment": 300, "n_control": 300, "n_quote": "300 vs. 300"}
    zeilen = [{"id": "a", "n_treatment": None, "n_control": None}]
    assert vererbungs_gate(studie, zeilen)["erlaubt"] is True

    ohne_beleg = dict(studie, n_quote="")
    assert vererbungs_gate(ohne_beleg, zeilen)["erlaubt"] is False

    nur_gesamt = dict(studie, n_treatment=None, n_control=None)
    assert vererbungs_gate(nur_gesamt, zeilen)["erlaubt"] is False

    zwei_studien = vererbungs_gate(studie, zeilen, studien_pro_quelle=2)
    assert zwei_studien["erlaubt"] is False
    assert zwei_studien["gruende"]

    widerspruch = [{"id": "b", "n_treatment": 2600, "n_control": 1300}]
    grund = vererbungs_gate(studie, widerspruch)
    assert grund["erlaubt"] is False
    assert "schon n_treatment" in " ".join(grund["gruende"])


# Eine gedruckte M/SD-Tabelle wie S006 Tabelle 7: Kopfzeile und Zeilen stehen
# im Textlayer in **einer** Zeile, die zweite Haelfte hat einen Vorspann.
MSD_TEXT = (
    "Table 7. Message ratings by source and creator Actual CDC Labeled CDC "
    "Doctors AI None M SD M SD M SD M SD Msg. Eff. 3.59 0.87 3.45 0.86 3.45 "
    "0.93 3.42 1.01 Arg. Str. 3.82 0.94 3.70 0.86 3.63 0.95 3.60 1.05\n"
    "\n2.40 Actual\n GPT-\n\n3 Labeled\n"
    " CDC Doctors AI None M SD M SD M SD M SD Msg. Eff. 3.50 1.04 3.47 "
    "0.96 3.28 0.95 3.61 0.93\n"
)


def test_msd_spaltenleser_liest_spalte_ueber_ihren_namen():
    treffer = msd_paare(MSD_TEXT, "None", "Msg. Eff.")
    assert treffer["grund"] == ""
    assert treffer["bloecke"] == 2 and len(treffer["paare"]) == 2
    assert [p["m"] for p in treffer["paare"]] == [3.42, 3.61]
    assert [p["sd"] for p in treffer["paare"]] == [1.01, 0.93]
    for paar in treffer["paare"]:
        assert MSD_TEXT[paar["start"]:paar["end"]] == paar["quote"]
        assert paar["quote"].startswith("Msg. Eff.")
    # Die Haelfte steht im gedruckten Titel bzw. Vorspann, nicht in der Position.
    assert "Actual CDC" in treffer["paare"][0]["blocktitel"]
    assert "GPT" in treffer["paare"][1]["vorspann"]


def test_msd_spaltenleser_steht_ab_bei_verschobenem_kopf():
    # Vier Spaltenpaare, aber links steht ein Vorspann ohne Bezug zu einem
    # Label: die Zuordnung waere um eine Stelle verschoben.
    text = ("Table 9. Kurz CDC Doctors None M SD M SD M SD M SD "
            "Msg. Eff. 3.1 0.5 3.2 0.6 3.3 0.7 3.4 0.8\n")
    bloecke = msd_tabellen(text)
    assert len(bloecke) == 1
    assert "kein Bezug" in bloecke[0]["grund"]
    assert bloecke[0]["spalten"] == []
    treffer = msd_paare(text, "None")
    assert treffer["paare"] == [] and treffer["bloecke"] == 0
    assert "kein Tabellenblock" in treffer["grund"]


def test_msd_spaltenleser_steht_ab_bei_unplausiblem_label():
    # Ein Satzwort (klein geschrieben) ist kein Spaltenlabel.
    text = ("Table 9. Kopf falsch CDC Doctors None M SD M SD M SD M SD "
            "Msg. Eff. 3.1 0.5 3.2 0.6 3.3 0.7 3.4 0.8\n")
    block = msd_tabellen(text)[0]
    assert "nicht plausibel" in block["grund"]
    assert msd_paare(text, "None")["paare"] == []


def test_msd_spaltenleser_steht_ab_bei_doppeltem_namen():
    text = ("Table 9. Doppelt CDC CDC AI None M SD M SD M SD M SD "
            "Msg. Eff. 3.1 0.5 3.2 0.6 3.3 0.7 3.4 0.8\n")
    bloecke = msd_tabellen(text)
    assert "doppelt" in bloecke[0]["grund"]
    assert msd_paare(text, "None")["paare"] == []


def test_msd_spaltenleser_lehnt_unvollstaendige_zeile_ab():
    text = ("CDC Doctors AI None M SD M SD M SD M SD "
            "Msg. Eff. 3.59 0.87 3.45 0.86 3.45 0.93 3.42\n")
    block = msd_tabellen(text)[0]
    assert block["grund"] == ""          # der Kopf ist in Ordnung
    assert block["zeilen"] and block["zeilen"][0]["ok"] is False
    assert "7 Zahlen" in block["zeilen"][0]["grund"]
    assert msd_paare(text, "None", "Msg. Eff.")["paare"] == []


# S004-Form: Kopfzeile mit Bedingungsnamen, Zeilen als `Label  M (SD)  M (SD)`. 
S004_TEXT = (
    "Table 2 Results of the models\n"
    "AI-generated   Human-generated\n"
    "Attitudes        4.21 (0.51)      4.17 (0.62)\n"
    "Counterarguing   1.69 (0.85)      1.84 (0.99)\n"
)


def test_msd_bedingungskopf_liest_label_und_paare():
    bloecke = msd_tabellen(S004_TEXT)
    assert len(bloecke) == 1
    block = bloecke[0]
    assert block.get("modus") == "bedingungskopf"
    assert block["spalten"] == ["AI-generated", "Human-generated"]
    assert [z["ok"] for z in block["zeilen"]] == [True, True]
    assert block["zeilen"][0]["paare"] == {"AI-generated": (4.21, 0.51),
                                          "Human-generated": (4.17, 0.62)}
    for zeile in block["zeilen"]:
        assert S004_TEXT[zeile["start"]:zeile["end"]] == zeile["quote"]
    treffer = msd_paare(S004_TEXT, "AI-generated", "Attitudes")
    assert treffer["grund"] == "" and len(treffer["paare"]) == 1
    assert (treffer["paare"][0]["m"], treffer["paare"][0]["sd"]) == (4.21, 0.51)


def test_msd_bedingungskopf_steht_ab_bei_ungleicher_spaltenzahl():
    # Drei Paare in der Zeile, zwei Bedingungen im Kopf: verschobener Kopf.
    text = ("Table 2 Results of the models\n"
            "AI-generated   Human-generated\n"
            "Attitudes     4.21 (0.51)   4.17 (0.62)   3.98 (1.07)\n")
    block = msd_tabellen(text)[0]
    assert block["zeilen"] and block["zeilen"][0]["ok"] is False
    assert "3 M/SD-Paare fuer 2 Bedingungen" in block["zeilen"][0]["grund"]
    assert msd_paare(text, "AI-generated", "Attitudes")["paare"] == []


def test_msd_bedingungskopf_steht_ab_bei_weiteren_zahlen():
    # F-Wert und p-Wert neben den Paaren: die Zeile ist keine Armzeile.
    text = ("AI-generated   Human-generated\n"
            "Attitudes     4.21 (0.51)   4.17 (0.62)   0.34   0.007\n")
    block = msd_tabellen(text)[0]
    assert block["zeilen"][0]["ok"] is False
    assert "weitere Zahlen" in block["zeilen"][0]["grund"]
    assert msd_paare(text, "AI-generated")["paare"] == []


def test_ergebnisfenster_ohne_karte_nutzt_die_tabellenanker():
    seite1 = ("Seite 2\nTabelle 1 zeigt die Stichprobe.\n"
              "1.10 (0.20)   1.20 (0.30)\n")
    seite2 = ("Seite 3\nTable 2 Results of the models\n"
              "Policy Support     4.21 (0.51)   4.17 (0.62)\n"
              "Counterarguing     1.69 (0.85)   1.84 (0.99)\n"
              "Perceived Susceptibility 3.46 (0.78)  3.85 (0.87)\n")
    text = seite1 + seite2
    abschnitte = [
        {"title": "Seite 2", "key": "seite", "start": 0,
         "end": len(seite1), "is_references": False},
        {"title": "Seite 3", "key": "seite", "start": len(seite1),
         "end": len(text), "is_references": False},
    ]
    f = ergebnisfenster(text, abschnitte)
    assert f["fallback"] == "tabellen_anker"
    assert f["start"] == len(seite1) and f["end"] == len(text)
    assert "4.21 (0.51)" in f["text"] and "3.85 (0.87)" in f["text"]
    assert text[f["start"]:f["end"]] == f["text"]
    assert f["gruende"] == []


def test_ergebnisfenster_ohne_karte_und_ohne_anker_bleibt_leer():
    text = "Nur Fliesstext ohne Tabelle und ohne Ergebnisse.\n"
    f = ergebnisfenster(text, [{"title": "Seite 1", "key": "seite",
                                "start": 0, "end": len(text),
                                "is_references": False}])
    assert f["zeichen"] == 0 and f["start"] == -1
    assert "kein Tabellenanker" in "; ".join(f["gruende"])


def _studiendb():
    db = Database(":memory:")
    ensure_study_schema(db)
    register_study(db, "S-TEST", design="RCT")
    register_publication(db, "P1", doi="10.1/test", source_id="quelle-1")
    link_publication_to_study(db, "P1", "S-TEST", "Titel und DOI der Arbeit")
    return db


def test_stichprobe_roundtrip_und_ohne_beleg_keine_armzahlen():
    db = _studiendb()
    text = ("Participants were split 300 vs. 300 participants across arms.")
    probe = study_sample(text, [{"title": "Methods", "key": "methods",
                                 "start": 0, "end": len(text),
                                 "is_references": False}])
    assert set_study_sample(
        db, "S-TEST", n_total=600, n_treatment=probe["n_treatment"],
        n_control=probe["n_control"], n_per_condition=None,
        quote=probe["zitate"][0]["quote"], quote_start=probe["zitate"][0]["start"],
        quote_end=probe["zitate"][0]["end"])
    gespeichert = get_study_sample(db, "S-TEST")
    assert gespeichert["n_treatment"] == 300
    assert gespeichert["n_control"] == 300
    assert gespeichert["source_id"] == "quelle-1"
    assert gespeichert["quellen"] == 1

    import pytest
    with pytest.raises(ValueError):
        set_study_sample(db, "S-TEST", n_treatment=300, n_control=300)


def test_vererbung_macht_die_zeile_konvertierbar():
    """Ohne Vererbung bleibt die Zeile roh; mit ihr wird sie Hedges' g."""
    db = _studiendb()
    db.save_study_effect({
        "id": "z1", "source_id": "quelle-1", "outcome": "index",
        "effect_type": "mean_diff", "effect": 0.26, "se": 0.95,
        "quote": "rose by 0.26 (0.95)", "quote_start": 0, "quote_end": 18,
    })
    vorher = standardize(db.get_study_effects(source_id="quelle-1")[0])
    assert vorher[2] != "hedges_g"  # keine Armzahl, keine Konvertierung

    set_study_sample(db, "S-TEST", n_total=600, n_treatment=300,
                     n_control=300, quote="300 vs. 300 participants",
                     quote_start=0, quote_end=23)
    trocken = inherit_arm_counts(db, "S-TEST", dry_run=True)
    assert trocken["gate"]["erlaubt"] is True and trocken["geschrieben"] == 0

    echt = inherit_arm_counts(db, "S-TEST", dry_run=False)
    assert echt["geschrieben"] == 1
    nacher = standardize(db.get_study_effects(source_id="quelle-1")[0])
    assert nacher[2] == "hedges_g"
    assert abs(nacher[0] - 0.02231818233968071) < 1e-6
