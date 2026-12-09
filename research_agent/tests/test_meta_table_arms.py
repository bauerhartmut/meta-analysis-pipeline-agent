"""Tabellen-Armzahlen, Herkunft der Fallzahl und Sensitivitaets-Gate (Teil C).

Sechs Zusagen werden geprueft, jede gegen einen Text, der genauso aussieht wie
der PDF-Textlayer von S002:

1. Der Leser nimmt die **Spalten** (Kopfzeile) und die **ganzzahlige Zeile**,
   nicht das Zeilenschild `N` - das steht dort auf der p-Wert-Zeile.
2. Eine zerstueckelte oder doppelte Kopfzeile wird abgelehnt, nicht geraten.
3. `table_reported` braucht zwei Belege: Kopfzeile **und** Wertezeile.
4. `derived_equal_split` braucht N und k, rechnet ohne Rundung und bleibt ohne
   `sensitivitaet=True` aus dem Pool.
5. Eine gesetzte Herkunft wird nicht stillschweigend ueberschrieben.
6. Die Zuordnung Zeile -> Tabelle haengt an einer gedruckten Ueberschrift
   (Abschnitt oder Tabellenkopf), nie an der normalisierten `population`.

Kein Modell, kein Netz.
"""

import pytest

from research_agent.database import Database
from research_agent.meta.pooling import standardize
from research_agent.meta.reading import (equal_split_arms,
                                         equal_split_sample,
                                         inherit_arm_counts,
                                         inherit_table_arm_counts,
                                         table_arm_counts, tabellen_armpaar)
from research_agent.meta.studies import (ensure_study_schema,
                                         get_study_sample,
                                         link_publication_to_study,
                                         register_publication, register_study,
                                         set_study_sample)

# S002 Table A.2, wie der Textlayer sie druckt: das "N" steht auf der
# p-Wert-Zeile, die Armzahlen zwei Zeilen tiefer ohne Schild.
TABELLE_A2 = (
    "1.5 Covariate Balance Check\n\n"
    "Table A.2: Study 1 Balance Check: Immediate Post-Treatment\n\n"
    # Der Textlayer bricht die Kopfzeile: "placebo   P-value" steht in der
    # naechsten Zeile. Der Leser muss sie wieder zusammensetzen.
    "pre_gun_rights             AIchat_AIassistant           AIchat_teacher"
    "       human\n"
    "placebo   P-value\n"
    "pre_affirmative_action                         4.06                    4.10"
    "      4.03                4.01  0.27\n"
    "prolific_white                                38.12                  38.73"
    "     38.66               38.95  0.46\n"
    "N                                              0.50                    0.51"
    "      0.51                0.50  0.86\n"
    "                                               0.61                    0.61"
    "      0.59                0.62  0.51\n"
    "                                           1272.00                1250.00"
    "    1305.00             1323.00   -\n"
)

# Table A.8: die Kopfzeile ist im Textlayer zerstueckelt und doppelt.
TABELLE_A8 = (
    "Table A.8: Study 2 Balance Check\n\n"
    "Variable                Chat   Human     Human          Human          "
    "Placebo  Chat            Chat    P-\n"
    "pre_gun_rights          747.00       775.00    753.00    748.00   756.00"
    "       731.00   757.00   -\n"
)


def _db():
    db = Database(":memory:")
    ensure_study_schema(db)
    register_study(db, "S002", design="RCT")
    register_publication(db, "P1", doi="10.1/s002", source_id="quelle-1")
    link_publication_to_study(db, "P1", "S002", "Titel der Arbeit")
    return db


def test_tabellenleser_liest_armzahlen_trotz_verschobenem_schild():
    befunde = table_arm_counts(TABELLE_A2)
    assert len(befunde["tabellen"]) == 1
    tabelle = befunde["tabellen"][0]
    assert tabelle["werte"] == [1272, 1250, 1305, 1323]
    assert tabelle["bedingungen"] == ["AIchat_AIassistant", "AIchat_teacher",
                                      "human", "placebo"]
    assert tabelle["verschoben"] is True
    assert tabelle["studie"] == "1" and tabelle["zeitpunkt"] == "immediate"
    # Beide Belege sind echte Spans im Text, nicht daneben.
    assert TABELLE_A2[tabelle["kopf_start"]:tabelle["kopf_end"]] == \
        tabelle["kopf_quote"]
    assert TABELLE_A2[tabelle["werte_start"]:tabelle["werte_end"]] == \
        tabelle["werte_quote"]
    # Und der Beleg ist die Zahlenzeile, nie die 0.50-Zeile.
    assert "1272" in tabelle["werte_quote"]
    assert "0.50" not in tabelle["werte_quote"]


def test_tabellenleser_lehnt_zerstueckelte_kopfzeile_ab():
    befunde = table_arm_counts(TABELLE_A8)
    assert befunde["tabellen"] == []
    assert befunde["abgelehnt"]
    assert "abgeschnitten" in befunde["abgelehnt"][0]["grund"]
    # Die Zahl 747 wird gelesen, aber nicht als Armzahl akzeptiert.
    assert befunde["abgelehnt"][0]["werte"] == []


def test_tabellenleser_speichert_nie_die_p_wert_zeile():
    nur_p = ("Table A.9: Study 2 Missing Data\n\n"
             "outcome_a             AIchat_AIassistant   AIchat_teacher"
             "      human    placebo\n"
             "outcome_a             0.8%                 2.3%                "
             "0.5%      0.2%\n"
             "N                     0.50                 0.51                "
             "0.51      0.50\n")
    befunde = table_arm_counts(nur_p)
    assert befunde["tabellen"] == []
    assert befunde["abgelehnt"][0]["werte"] == []


def test_armpaar_nennt_nur_eindeutige_zwei_arme():
    tabelle = table_arm_counts(TABELLE_A2)["tabellen"][0]
    arm1, arm2, n1, n2, grund = tabellen_armpaar(
        tabelle, "AI chatbot vs Placebo (immediately post-treatment)")
    assert (arm1, arm2, n1, n2, grund) == (
        "AIchat_AIassistant", "placebo", 1272, 1323, "")

    # Drei Arme in einer Zeile: keine Zuordnung.
    _, _, _, _, grund = tabellen_armpaar(tabelle, "AI/Human persuasion vs Placebo")
    assert "nennt 2 Arme" in grund

    # Der Lehrer-Arm wird von keiner Zeile verglichen; "AI identifying as
    # human" ist nicht derselbe Arm und darf nicht als solcher gelten.
    _, _, _, _, grund = tabellen_armpaar(
        tabelle, "AI identifying as human vs AI identifying as AI")
    assert grund


def test_table_reported_braucht_kopfzeile_und_wertezeile():
    db = _db()
    tabelle = table_arm_counts(TABELLE_A2)["tabellen"][0]
    assert set_study_sample(
        db, "S002", n_total=5150, n_treatment=1272, n_control=1323,
        quote=tabelle["werte_quote"], quote_start=tabelle["werte_start"],
        quote_end=tabelle["werte_end"], n_source="table_reported",
        header_quote=tabelle["kopf_quote"],
        header_start=tabelle["kopf_start"], header_end=tabelle["kopf_end"])
    gespeichert = get_study_sample(db, "S002")
    assert gespeichert["n_source"] == "table_reported"
    assert gespeichert["n_header_quote"].startswith("pre_gun_rights")
    assert gespeichert["n_treatment"] == 1272
    assert gespeichert["n_control"] == 1323

    # Ohne Kopfzeile waere die Spaltenzuordnung eine Annahme.
    with pytest.raises(ValueError):
        set_study_sample(db, "S002", n_treatment=1272, n_control=1323,
                         quote=tabelle["werte_quote"],
                         quote_start=tabelle["werte_start"],
                         quote_end=tabelle["werte_end"],
                         n_source="table_reported")


def test_derived_equal_split_braucht_n_und_k():
    db = _db()
    with pytest.raises(ValueError):
        set_study_sample(db, "S002", n_total=5198, n_source="derived_equal_split",
                         k_gruppen=None)
    with pytest.raises(ValueError):
        set_study_sample(db, "S002", n_total=None, n_source="derived_equal_split",
                         k_gruppen=4)
    with pytest.raises(ValueError):
        set_study_sample(db, "S002", n_total=5198, n_treatment=1300,
                         n_control=1300, n_source="derived_equal_split",
                         k_gruppen=4, quote="1300 vs. 1300",
                         quote_start=0, quote_end=13)

    # Eine gedruckte Armzeile in den Effektzeilen widerspricht der Ableitung.
    db.save_study_effect({"id": "z1", "source_id": "quelle-1",
                          "outcome": "index", "effect_type": "mean_diff",
                          "effect": 0.3, "se": 0.1, "n_treatment": 1272,
                          "n_control": 1323, "quote": "x", "quote_start": 0,
                          "quote_end": 1})
    with pytest.raises(ValueError):
        set_study_sample(db, "S002", n_total=5198, n_source="derived_equal_split",
                         k_gruppen=4)


def test_equal_split_rundet_nicht():
    assert equal_split_arms(5198, 4) == (1299.5, 1299.5)
    assert equal_split_arms(5198, 1) is None
    assert equal_split_arms(0, 4) is None


def test_einmal_gesetzte_herkunft_wird_nicht_ueberschrieben():
    db = _db()
    tabelle = table_arm_counts(TABELLE_A2)["tabellen"][0]
    set_study_sample(db, "S002", n_total=5150, n_treatment=1272,
                     n_control=1323, quote=tabelle["werte_quote"],
                     quote_start=tabelle["werte_start"],
                     quote_end=tabelle["werte_end"],
                     n_source="table_reported",
                     header_quote=tabelle["kopf_quote"],
                     header_start=tabelle["kopf_start"],
                     header_end=tabelle["kopf_end"])
    with pytest.raises(ValueError):
        set_study_sample(db, "S002", n_total=5198, n_source="reported",
                         quote="5198 participants", quote_start=0,
                         quote_end=len("5198 participants"))
    # Ein Update ohne neue Herkunft laesst sie stehen.
    set_study_sample(db, "S002", n_total=5150)
    assert get_study_sample(db, "S002")["n_source"] == "table_reported"


def test_abgeleitete_arme_nur_in_der_sensitivitaet():
    zeile = {"source_id": "q", "outcome": "index", "effect_type": "mean_diff",
             "effect": 0.5, "se": 0.1, "n_treatment": 1300, "n_control": 1300,
             "n_source": "derived_equal_split", "quote": "x", "quote_start": 0,
             "quote_end": 1}
    est, se, skala, grund = standardize(zeile)
    assert est is None and se is None
    assert "abgeleitete Armzahl" in grund and "Sensitivitaet" in grund

    est, se, skala, grund = standardize(zeile, sensitivitaet=True)
    assert grund == "" and skala == "hedges_g" and est is not None
    assert se > 0


def test_gedruckte_herkunft_wird_regulaer_gepoolt():
    zeile = {"source_id": "q", "outcome": "index", "effect_type": "mean_diff",
             "effect": 0.5, "se": 0.1, "n_treatment": 1272, "n_control": 1323,
             "n_source": "table_reported", "quote": "x", "quote_start": 0,
             "quote_end": 1}
    est, se, skala, grund = standardize(zeile)
    assert grund == "" and skala == "hedges_g" and est is not None


ZITAT = ("Relative to the placebo, the chatbot shows an effect of 0.363 scale "
         "points (SE = 0.027) immediately and 0.206 scale points (SE = 0.032) "
         "after five weeks.")


def _text_mit_beleg(ueberschrift=" Study 1"):
    """Volltext mit gedruckter Ueberschrift, Zitat und der Tabelle A.2."""
    return ("Abstract\n\n" + ueberschrift + "\n We compare the chatbot with "
            "the placebo.\n\n " + ZITAT + "\n\n" + TABELLE_A2)


def _zeile_mit_beleg(db, text, zeilen_id="z1", population="Survey participants",
                     time_point="immediately post-treatment"):
    start = text.index(ZITAT)
    db.save_study_effect({
        "id": zeilen_id, "source_id": "quelle-1", "outcome": "policy support",
        "effect_type": "mean_diff", "effect": 0.363, "se": 0.027,
        "comparison": "AI chatbot vs Placebo", "population": population,
        "time_point": time_point, "quote": ZITAT,
        "quote_start": start, "quote_end": start + len(ZITAT),
    })


def test_zeile_erbt_arms_aus_der_tabelle():
    db = _db()
    text = _text_mit_beleg()
    # Die `population`-Spalte nennt die Studie nicht: die gedruckte
    # Ueberschrift "Study 1" muss allein tragen.
    _zeile_mit_beleg(db, text)
    vorher = standardize(db.get_study_effects(source_id="quelle-1")[0])
    assert vorher[2] != "hedges_g"

    lauf = inherit_table_arm_counts(db, "S002", text=text, dry_run=False)
    assert len(lauf["vererbt"]) == 1
    assert lauf["vererbt"][0]["n_treatment"] == 1272
    assert lauf["vererbt"][0]["n_control"] == 1323
    assert lauf["vererbt"][0]["beleg"]["ueberschrift"] == "Study 1"
    assert "Table A.2" in lauf["vererbt"][0]["beleg"]["tabelle"]
    zeile = db.get_study_effects(source_id="quelle-1")[0]
    assert zeile["n_treatment"] == 1272 and zeile["n_control"] == 1323
    assert zeile["n_source"] == "table_reported"
    nacher = standardize(zeile)
    assert nacher[2] == "hedges_g" and nacher[0] is not None


def test_population_spalte_bindet_keine_tabelle():
    """Ohne gedruckte Ueberschrift hilft "(Study 1)" in `population` nicht."""
    db = _db()
    text = _text_mit_beleg(ueberschrift="")
    _zeile_mit_beleg(db, text, population="Survey participants (Study 1)")
    lauf = inherit_table_arm_counts(db, "S002", text=text, dry_run=False)
    assert lauf["vererbt"] == []
    gruende = " ".join(e["grund"] for e in lauf["abgestanden"])
    assert "Studie" in gruende and "Ueberschrift" in gruende


def test_zeile_ohne_gedruckten_zeitpunkt_erbt_nicht():
    db = _db()
    text = _text_mit_beleg()
    _zeile_mit_beleg(db, text, time_point="")
    lauf = inherit_table_arm_counts(db, "S002", text=text, dry_run=False)
    assert lauf["vererbt"] == []
    assert "Zeitpunkt" in " ".join(e["grund"] for e in lauf["abgestanden"])


def test_zitat_ohne_span_erbt_nicht():
    db = _db()
    text = _text_mit_beleg()
    _zeile_mit_beleg(db, text)
    with db._conn() as conn:
        conn.execute("UPDATE study_effects SET quote_start = 0")
    lauf = inherit_table_arm_counts(db, "S002", text=text, dry_run=False)
    assert lauf["vererbt"] == []
    assert "quote_start" in " ".join(e["grund"] for e in lauf["abgestanden"])


def test_widerspruch_zwischen_ueberschrift_und_tabellenkopf():
    """Ueberschrift "Study 2" direkt ueber "Table A.2: Study 1 ..." = keine Tabelle."""
    text = (" Study 2\n\n"
            + TABELLE_A2.replace("1.5 Covariate Balance Check\n\n", ""))
    befunde = table_arm_counts(text)
    assert befunde["tabellen"] == []
    assert "verschiedene Studien" in befunde["abgelehnt"][0]["grund"]


def test_tabelle_ohne_gedruckte_studie_wird_nicht_zugeordnet():
    db = _db()
    text = ("Abstract\n\n Study 1\n We compare the chatbot with the "
            "placebo.\n\n " + ZITAT + "\n\n"
            "1.9 Balance Check\n\n"
            "Table A.19: Balance Check: Immediate Post-Treatment\n\n"
            "pre_gun_rights             AIchat_AIassistant           "
            "AIchat_teacher       human    placebo   P-value\n"
            "                                           1272.00       "
            "1250.00             1305.00             1323.00   -\n")
    befunde = table_arm_counts(text)
    assert befunde["tabellen"][0]["studie"] == ""
    _zeile_mit_beleg(db, text)
    lauf = inherit_table_arm_counts(db, "S002", text=text, dry_run=False)
    assert lauf["vererbt"] == []
    assert "0 Tabellen passen" in " ".join(e["grund"]
                                            for e in lauf["abgestanden"])


# ---------------------------------------------------------------------------
# S003 (09.12.2026): Armzahl aus gedrucktem N und gedruckter Bedingungszahl
# ---------------------------------------------------------------------------

# S003 druckt kein N je Arm, aber ein Gesamt-N und die Zahl der Bedingungen.
# Der Satz ist gekuerzt, die beiden Belegstellen sind woertlich.
S003_TEXT = (
    "Participants were randomly assigned to 1 of 12 conditions in a "
    "2 \u00d7 2 \u00d7 3 design: human or GPT-4 debate opponent.\n\n"
    "Experimental design\n\n"
    "Participants ( N = 900) recruited for our experiment were redirected "
    "to a custom-made platform.\n"
)

S003_ZITAT = ("We estimate that the odds of greater agreement with opponents "
              "is +81.2% (95% confidence interval (CI) [+26.0%, +160.7%].")


def _db_s003():
    db = Database(":memory:")
    ensure_study_schema(db)
    register_study(db, "S003", design="RCT")
    register_publication(db, "P3", doi="10.1038/s41562-025-02194-6",
                         source_id="quelle-3")
    link_publication_to_study(db, "P3", "S003", "S003.xml")
    return db


def _zeile_s003(db, zeilen_id="or1", quote_start=0):
    db.save_study_effect({
        "id": zeilen_id, "source_id": "quelle-3",
        "outcome": "Post-debate agreement odds", "effect_type": "or",
        "effect": 1.812, "ci_low": 1.26, "ci_high": 2.607,
        "ci_level": 0.95, "comparison": "Human-AI (personalized) vs "
        "Human-Human", "quote": S003_ZITAT, "quote_start": quote_start,
        "quote_end": quote_start + len(S003_ZITAT),
    })


def _studie_s003(db):
    befund = equal_split_sample(S003_TEXT)
    set_study_sample(
        db, "S003", n_total=befund["n_total"], quote=befund["n_quote"],
        quote_start=befund["n_start"], quote_end=befund["n_end"],
        n_source="derived_equal_split", k_gruppen=befund["k"],
        k_quote=befund["k_quote"], k_start=befund["k_start"],
        k_end=befund["k_end"])
    return befund


def test_s003_ableitung_liest_n_und_k_mit_beleg():
    befund = equal_split_sample(S003_TEXT)
    assert befund["n_total"] == 900 and befund["k"] == 12
    assert befund["n_per_condition"] == 75
    assert befund["grund"] == ""
    assert befund["design"] == ["2x2x3"]
    # Beide Belege decken genau ihr Zitat.
    assert S003_TEXT[befund["n_start"]:befund["n_end"]] == befund["n_quote"]
    assert S003_TEXT[befund["k_start"]:befund["k_end"]] == befund["k_quote"]
    assert "900" in befund["n_quote"] and "conditions" in befund["k_quote"]


def test_s003_ableitung_stand_ab_ohne_bedingungszahl():
    ohne = S003_TEXT.replace(
        "randomly assigned to 1 of 12 conditions in a",
        "randomly assigned to one condition in a")
    befund = equal_split_sample(ohne)
    assert befund["k"] is None and befund["n_per_condition"] is None
    assert "Bedingungszahl" in befund["grund"]


def test_s003_ableitung_stand_ab_bei_designwiderspruch():
    """12 Bedingungen sind mit einem 2 x 2 x 2 Design nicht belegt."""
    widerspruch = S003_TEXT.replace("2 \u00d7 2 \u00d7 3", "2 \u00d7 2 \u00d7 2")
    befund = equal_split_sample(widerspruch)
    assert befund["k"] == 12
    assert befund["n_per_condition"] is None
    assert "widerspricht" in befund["grund"]


def test_s003_ableitung_braucht_das_k_zitat():
    db = _db_s003()
    with pytest.raises(ValueError):
        set_study_sample(db, "S003", n_total=900, k_gruppen=12,
                         quote="900 participants", quote_start=0,
                         quote_end=len("900 participants"),
                         n_source="derived_equal_split")


def test_s003_vererbung_nur_in_der_sensitivitaet():
    db = _db_s003()
    _zeile_s003(db)
    _studie_s003(db)

    # Hauptlauf: das Gate verweigert die Ableitung, nichts wird geschrieben.
    haupt = inherit_arm_counts(db, "S003", dry_run=False)
    assert haupt["gate"]["erlaubt"] is False
    assert haupt["geschrieben"] == 0
    zeile = db.get_study_effects(source_id="quelle-3")[0]
    assert not zeile.get("n_treatment") and not zeile.get("n_control")
    # Ohne Arme bleibt die Zeile auf ihrer Rohskala (log OR), nicht auf g.
    assert standardize(zeile)[2] != "hedges_g"

    # Sensitivitaet: 900/12 = 75 je Arm, und die Zeile traegt die Herkunft.
    sens = inherit_arm_counts(db, "S003", dry_run=False, sensitivitaet=True)
    assert sens["gate"]["erlaubt"] is True
    assert sens["geschrieben"] == 1
    zeile = db.get_study_effects(source_id="quelle-3")[0]
    assert zeile["n_treatment"] == 75 and zeile["n_control"] == 75
    assert zeile["n_source"] == "derived_equal_split"

    # Und der Hauptlauf verweigert die vererbte Zeile weiterhin.
    est, se, skala, grund = standardize(zeile)
    assert est is None and "Sensitivitaet" in grund
    est, se, skala, grund = standardize(zeile, sensitivitaet=True)
    assert grund == "" and skala == "hedges_g"
    assert abs(est - 0.3260635117) < 1e-8


def test_s003_vererbung_auf_nur_ids_begrenzt():
    db = _db_s003()
    _zeile_s003(db, "or1")
    _zeile_s003(db, "andere")
    _studie_s003(db)
    sens = inherit_arm_counts(db, "S003", dry_run=False, sensitivitaet=True,
                              nur_ids=["or1"])
    assert sens["geschrieben"] == 1
    zeilen = {z["id"]: z for z in db.get_study_effects(source_id="quelle-3")}
    assert zeilen["or1"]["n_treatment"] == 75
    assert not zeilen["andere"].get("n_treatment")
