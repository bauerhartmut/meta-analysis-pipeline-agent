"""Version 3 mit Skill: Spalten ueber den Aufbau der Matrix benennen, Zuordnungspruefung. Nur erfundene Tabellen. Ohne Netz, ohne Modell."""
import json

import pytest

from research_agent.meta.extraktion_skills.dokument import Dokument, Tabelle
from research_agent.meta.extraktion_skills.v3s import aufbau, lader, zuordnung

NAMEN = ["Tea drinking", "Nap length", "Typing speed", "Garden size"]
TITEL = "Correlations between the study variables"


def tab(gitter, kopf=1, titel=TITEL, fuss=""):
    return Tabelle("T1", "Table 1", titel, fuss, gitter, kopf)


def lies(t, a, b, frage_a="tea drinking", frage_b="typing speed", text=""):
    d = Dokument("x", {"P1": ("Methods", text)}, {"T1": t})
    return lader.lies(d, json.dumps({"correlation": {"status": "found", "location": {"table": "T1", "label_a": a, "label_b": b, "other_labels": []}, "reason": ""}}), frage_a, frage_b)


def unten(kopf, diagonale="1", namen=NAMEN):
    werte = [[], [".11"], [".21", ".22*"], [".31", ".32", "-.33**"]]
    return [[""] + kopf] + [[n] + w + [diagonale] + [""] * (3 - len(w)) for n, w in zip(namen, werte)]


@pytest.mark.parametrize("kopf", [["Tea", "Nap", "Typing", "Garden"], ["", "", "", ""], ["TD", "NL", "TS", "GS"]])
def test_diagonale_benennt_spalten(kopf):
    e = lies(tab(unten(kopf)), "Typing speed", "Tea drinking")
    assert (e["zustand"], e["wert"]) == ("gelesen", ".21") and "Aufbau" in e["grund"]


def test_spaltenname_allein_fuehrt_zur_zeile():
    e = lies(tab(unten(["TD", "NL", "TS", "GS"])), "TD", "TS")
    assert (e["zustand"], e["wert"]) == ("gelesen", ".21")


def test_was_version_3_liest_bleibt_unveraendert():
    e = lies(tab(unten(NAMEN)), "Typing speed", "Tea drinking")
    assert e["wert"] == ".21" and "Aufbau" not in e["grund"]


def test_statistikspalten_gehoeren_nicht_zur_matrix():
    g = unten(["TD", "NL", "TS", "GS"])
    g = [[z[0], m, s] + z[1:] for z, m, s in zip(g, ("M", "3.1", "0.52", "0.61", "0.44"), ("SD", ".51", ".62", ".73", ".84"))]
    assert lies(tab(g), "Typing speed", "Tea drinking")["wert"] == ".21"


def test_spalte_mit_statistiknamen_bricht_die_diagonale():
    assert aufbau.zuordnung(tab(unten(["TD", "b", "TS", "GS"]))) == {}     # b ist ein Regressionskoeffizient


def test_lueckenhafte_diagonale_ist_kein_beweis():
    g = unten(["TD", "NL", "TS", "GS"])
    g[2][2] = ""
    assert aufbau.zuordnung(tab(g)) == {} and lies(tab(g), "Typing speed", "Tea drinking")["zustand"] == "offen"


def test_widerspruch_zwischen_spaltenname_und_diagonale():
    assert aufbau.zuordnung(tab(unten(["Nap length", "Tea drinking", "TS", "GS"]))) == {}


def test_fremde_zahlen_im_block_sind_kein_koeffizient():
    g = unten(["TD", "NL", "TS", "GS"])
    g[4][1] = "12.4 (3.1)"
    assert aufbau.zuordnung(tab(g)) == {}


def test_zwei_verschiedene_haelften_bleiben_offen():
    g = unten(["TD", "NL", "TS", "GS"])
    g[1][2:], g[2][3:], g[3][4:] = [".41", ".42", ".43"], [".44", ".45"], [".46"]
    e = lies(tab(g), "Typing speed", "Tea drinking")
    assert e["zustand"] == "offen" and e["wert"] is None


def treppe(anfang=1):
    werte = {(0, 1): ".11", (0, 2): ".21", (0, 3): ".31", (1, 2): ".22", (1, 3): ".32", (2, 3): "-.33"}
    return [["Variables"] + [str(i + anfang) for i in range(4)]] + [[n] + [werte.get((i, j), "") for j in range(4)] for i, n in enumerate(NAMEN)]


def test_treppe_ohne_diagonale():
    assert lies(tab(treppe()), "Tea drinking", "Typing speed")["wert"] == ".21"


def test_treppe_verlangt_nummern_ab_eins_und_lueckenlose_form():
    assert aufbau.zuordnung(tab(treppe(2))) == {}
    g = treppe()
    g[1][3] = ""
    assert aufbau.zuordnung(tab(g)) == {}


def test_gefuellte_diagonale_ohne_nummern_ist_mehrdeutig():
    g = treppe()
    for i in range(4):
        g[i + 1][i + 1] = ".80"                                     # Alpha oder verrutschte Zeile: nicht zu unterscheiden
    assert aufbau.zuordnung(tab(g)) == {}


def test_sternspalten_zaehlen_nicht_als_spalte():
    g = [["", "", "1", "1", "2", "2", "3", "3", "4"]] + [[str(i + 1), n] + z for i, (n, z) in enumerate(zip(NAMEN, (
        [".71"] + [""] * 6, [".11", "*", ".72"] + [""] * 4, [".21", "", ".22", "**", ".73", "", ""], [".31", "", ".32", "", "-.33", "*", ".74"])))]
    assert lies(tab(g), "Typing speed", "Tea drinking")["wert"] == ".21"


def test_leere_erste_zeile_ist_keine_zwischenueberschrift():
    g = [["Variables", "1", "2", "3", "4"]] + [[n] + w + [""] * (4 - len(w)) for n, w in zip(NAMEN, ([], [".11"], [".21", ".22"], [".31", ".32", "-.33"]))]
    assert lies(tab(g), "Typing speed", "Tea drinking")["wert"] == ".21"


def test_pruefung_zeile_und_spalte_derselben_variable():
    kopf = [["", "TEST Tea drinking", "TEST Nap length", "TEST Typing speed", "TEST Garden size"]] + unten(["TD", "NL", "TS", "GS"])[1:]
    e = lies(tab(kopf), "Typing speed", "Tea drinking", "tea drinking test", "typing speed test")
    assert (e["zustand"], e["wert"]) == ("gelesen", ".21")


def test_pruefung_stoppt_gesamtwert_wenn_teilwert_gefragt():
    namen = ["Tea attachment", "Tea attachment (morning)", "Typing speed", "Garden size"]
    e = lies(tab(unten(namen, namen=namen)), "Tea attachment", "Typing speed", "morning tea attachment")
    assert e["zustand"] == "offen" and lader.VERDACHT in e["grund"]


def test_pruefung_stoppt_fremdes_wort_auch_bei_wenig_uebereinstimmung():
    e = lies(tab(unten(NAMEN)), "Garden size", "Typing speed", "tea habits as part of a wider daily routine")
    assert e["zustand"] == "offen" and lader.VERDACHT in e["grund"]


def test_unerklaerte_abkuerzung_wird_nicht_wegen_eines_wortes_verworfen():
    namen = ["QXZ", "Nap length", "Typing speed", "Garden size"]
    e = lies(tab(unten(namen, namen=namen)), "QXZ", "Typing speed", "garden visits during warm evenings")
    assert (e["zustand"], e["zuordnung"]) == ("gelesen", "unbelegt")


def test_abkuerzung_in_der_frage_ersetzt_nicht_die_ganze_frage():
    d = Dokument("x", {"P1": ("Methods", "Garden irrigation (GI) was used. GI leadership (GIL) was rated.")}, {})
    assert zuordnung.naehe("GI leadership of the owner", "GIL", d) > zuordnung.naehe("GI leadership of the owner", "Frequency of GI use", d)


def test_langform_ist_keine_aufzaehlung():
    d = Dokument("x", {"P1": ("Methods", "We measured naps (NAP), typing (TYP and GAR scores).")}, {})
    assert not any(x.startswith("TYP and") for x in zuordnung._langformen(d, "TYP"))
