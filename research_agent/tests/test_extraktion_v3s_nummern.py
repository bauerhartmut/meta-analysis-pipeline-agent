"""Version 3 mit Skill, dritte Fassung: nummerierte Spalten, Nummern als weitere Beschriftung, Intervalle, unbelegte Zuordnung. Nur erfundene Tabellen. Ohne Netz, ohne Modell."""
import json

import pytest

from research_agent.meta.extraktion_skills.dokument import Dokument, Tabelle
from research_agent.meta.extraktion_skills.v3s import aufbau, lader

NAMEN = ["Tea drinking", "Nap length", "Typing speed", "Garden size", "Shoe weight"]
WERTE = [[], [".11"], [".21", ".22"], [".31", ".32", "-.33"], [".41", ".42", ".43", ".44"]]
TITEL = "Correlations between the study variables"


def tab(gitter, kopf=1):
    return Tabelle("T1", "Table 1", TITEL, "", gitter, kopf)


def lies(t, a, b, frage_a="tea drinking", frage_b="typing speed", weitere=(), text=""):
    d = Dokument("x", {"P1": ("Methods", text)}, {"T1": t})
    return lader.lies(d, json.dumps({"correlation": {"status": "found", "location": {"table": "T1", "label_a": a, "label_b": b, "other_labels": list(weitere)}, "reason": ""}}), frage_a, frage_b)


def nummeriert(spalten=4, vorne=lambda i, n: [f"{i}. {n}"], kopf=("",)):
    """Unteres Dreieck ohne Diagonale; die letzte Variable hat keine eigene Spalte."""
    return [[*kopf, *map(str, range(1, spalten + 1))]] + [vorne(i, n) + w + [""] * (spalten - len(w)) for i, (n, w) in enumerate(zip(NAMEN, WERTE), 1)]


def wert(e):
    return e["zustand"], e["wert"]


# 1. Name und Nummer aus der Zeile selbst
def test_leere_erste_zeile_verdeckt_die_nummern_nicht():
    assert wert(lies(tab(nummeriert()), "3. Typing speed", "1. Tea drinking")) == ("gelesen", ".21")


def test_letzte_variable_ohne_eigene_spalte():
    assert wert(lies(tab(nummeriert()), "5. Shoe weight", "2. Nap length", "shoe weight", "nap length")) == ("gelesen", ".42")


@pytest.mark.parametrize("voll", [True, False])
def test_zwischenueberschriften_stoeren_nicht(voll):
    g = nummeriert()
    for stelle, name in ((1, "Leisure"), (4, "Skills")):
        g.insert(stelle, [name] * 5 if voll else [name] + [""] * 4)
    assert wert(lies(tab(g), "3. Typing speed", "1. Tea drinking")) == ("gelesen", ".21")


def test_name_in_zweiter_spalte_hinter_leerer_erster():
    g = nummeriert(vorne=lambda i, n: ["", f"{i}. {n}"], kopf=("Variable", ""))
    g.insert(1, ["Leisure"] + [""] * 5)
    assert wert(lies(tab(g), "3. Typing speed", "1. Tea drinking")) == ("gelesen", ".21")


def test_nummern_in_anderer_reihenfolge_sind_kein_beweis():
    g = nummeriert()
    g[0][1:] = ["2", "1", "3", "4"]
    assert aufbau.zuordnung(tab(g)) == {}


# 2. Blosse Nummern als weitere Beschriftung
@pytest.mark.parametrize("weitere", [["1"], ["3", "1"], ["[1]"], ["(3)"]])
def test_nummer_der_gefundenen_zelle_stoert_nicht(weitere):
    g = nummeriert(vorne=lambda i, n: [str(i), n], kopf=("", "Variable"))
    assert wert(lies(tab(g), "Typing speed", "Tea drinking", weitere=weitere)) == ("gelesen", ".21")


@pytest.mark.parametrize("weitere", [["2"], ["1", "4"], ["Study 2"]])
def test_andere_nummer_bleibt_offen(weitere):
    g = nummeriert(vorne=lambda i, n: [str(i), n], kopf=("", "Variable"))
    assert lies(tab(g), "Typing speed", "Tea drinking", weitere=weitere)["zustand"] == "offen"


def test_nummern_in_eckigen_klammern():
    g = nummeriert(vorne=lambda i, n: [f"[{i}]", n], kopf=("", "Variables"))
    g[0][2:] = ["[1]", "[2]", "[3]", "[4]"]
    assert wert(lies(tab(g), "Typing speed", "Tea drinking", weitere=["[3]", "[1]"])) == ("gelesen", ".21")


# 3. Doppelte Spaltennummer
def doppelt(nebeneinander=True):
    """Nummer 4 steht ueber zwei Spalten, die Zellen sind verbunden."""
    g = nummeriert(5)
    for z in g:
        z.insert(5 if nebeneinander else 1, z[4])
    return g


def test_verbundene_spalte_sperrt_nur_sich_selbst():
    assert wert(lies(tab(doppelt()), "3. Typing speed", "1. Tea drinking")) == ("gelesen", ".21")
    assert [aufbau._nummer_der_zeile(tab(doppelt()), z) for z in aufbau.zuordnung(tab(doppelt())).values()] == [1, 2, 3, 5]


def test_getrennte_doppelte_nummern_sind_zwei_bloecke():
    assert aufbau.zuordnung(tab(doppelt(False))) == {}


# 4. Treppe mit einer Spalte weniger als Zeilen
def treppe(mittelwerte=True):
    g = nummeriert(vorne=lambda i, n: [n] + ["3.1"] * mittelwerte, kopf=("", "Mean") if mittelwerte else ("",))
    return g


def test_treppe_ohne_letzte_spalte():
    assert wert(lies(tab(treppe()), "Typing speed", "Tea drinking")) == ("gelesen", ".21")


def test_treppe_mit_ganz_leerer_erster_zeile_ist_mehrdeutig():
    assert aufbau.zuordnung(tab(treppe(False))) == {}            # koennte eine Ueberschrift sein und die Diagonale Alpha


def test_treppe_mit_luecke_ist_kein_beweis():
    g = treppe()
    g[4][3] = ""
    assert aufbau.zuordnung(tab(g)) == {}


# 5. Diagonale mit Sternen
def test_diagonale_mit_sternen():
    namen, werte = NAMEN[:4], [["1 ***", ".11 **", ".21 *", ".31"], [".11 **", "1 ***", ".22", ".32"], [".21 *", ".22", "1 ***", "-.33"], [".31", ".32", "-.33", "1 ***"]]
    g = [["", "Tea", "Nap", "Typing", "Garden"]] + [[n + " (mm)"] + w for n, w in zip(namen, werte)]
    assert wert(lies(tab(g), "Typing speed (mm)", "Tea drinking (mm)")) == ("gelesen", ".21")


def test_eins_mit_sternen_neben_der_diagonale_stoert_nicht():
    g = [["", "Tea", "Nap", "Typing", "Garden"]] + [[n] + w + [""] * (4 - len(w)) for n, w in zip(NAMEN, (["1"], [".11", "1"], [".21", "1.00**", "1"], [".31", ".32", "-.33", "1"]))]
    assert wert(lies(tab(g), "Typing speed", "Tea drinking")) == ("gelesen", ".21")


@pytest.mark.parametrize("eigene", ["1", ".85"])
def test_treppe_erste_zeile_ohne_eigene_spalte_verrutscht_nicht(eigene):
    """Die erste Zeile hat Mittelwert, aber keine Spalte; auf der Diagonale stehen 1 oder Alpha. Sieht aus wie die Treppe ohne letzte Spalte."""
    g = [["", "Mean", "1", "2", "3", "4"], ["Income", "3.1", "", "", "", ""]] + [[n, "3.1"] + w + [eigene] + [""] * (3 - len(w)) for n, w in zip(NAMEN[:4], WERTE)]
    e = lies(tab(g), "Typing speed", "Tea drinking")
    assert wert(e) == (("gelesen", ".21") if eigene == "1" else ("offen", None))


# 6. Intervalle
def intervall(zelle):
    return tab([["Measure", "Tea drinking", "Nap length"], ["Typing speed", zelle, ".30** [.21, .38]"], ["Garden size", ".12 [.02, .22]", ".08"]])


@pytest.mark.parametrize("zelle,soll", [(".21** [.10, .31]", ".21"), ("–.21 [–.31, –.10]", "-.21"), (".21 (.10, .31)", ".21"), (".21[.10,.31]", ".21")])
def test_koeffizient_mit_intervall(zelle, soll):
    assert wert(lies(intervall(zelle), "Typing speed", "Tea drinking")) == ("gelesen", soll)


@pytest.mark.parametrize("zelle", [".21 [.30, .46]", ".21 [.31, .10]", ".21 (.03)", ".21 [.10, 3.1]", "2.1 [1.0, 3.1]"])
def test_unpassendes_intervall_bleibt_offen(zelle):
    assert lies(intervall(zelle), "Typing speed", "Tea drinking")["zustand"] == "offen"


# 7. Nachkommastellen
def stellen(zelle=".213"):
    drei = [["1"], [".112", "1"], [zelle, ".221", "1"], [".312", ".321", "-.334", "1"]]
    return [["Variable", "Mean", "SD", "Skewness", "Kurtosis", "1", "2", "3", "4"]] + [[f"{i}. {n}", "3.68", "0.85", "-0.45", "-0.41"] + w + [""] * (4 - len(w)) for i, (n, w) in enumerate(zip(NAMEN, drei), 1)]


def test_mittelwerte_zaehlen_nicht_bei_den_nachkommastellen():
    assert wert(lies(tab(stellen()), "3. Typing speed", "1. Tea drinking")) == ("gelesen", ".213")


def test_angeklebte_fussnotenziffer_bleibt_offen():
    assert lies(tab(stellen(".2134")), "3. Typing speed", "1. Tea drinking")["zustand"] == "offen"


# 8. Fehlalarme der Zuordnungspruefung
def test_bindestrich_im_namen():
    namen = ["1. Re-Appraisal", "2. Positive Affect", "3. Typing speed", "4. Garden size", "5. Shoe weight"]
    g = [z if not i else [namen[i - 1]] + z[1:] for i, z in enumerate(nummeriert())]
    assert wert(lies(tab(g), "3. Typing speed", "1. Re-Appraisal", "positive reappraisal coping")) == ("gelesen", ".21")


def test_langform_nach_der_endung_des_kuerzels():
    g = [["", "QXAI-S", "QXAI-T"], ["Typing speed", ".21", ".22"], ["Garden size", ".31", ".32"]]
    text = "It has a Sudden worry subscale (QXAI-S, items 1-20), and a Trait worry subscale (QXAI-T, items 21-40)."
    assert wert(lies(tab(g), "QXAI-T", "Typing speed", "trait worry", text=text)) == ("gelesen", ".22")
    assert lies(tab(g), "QXAI-S", "Typing speed", "trait worry", text=text)["zustand"] == "offen"


# 9. Unbelegte Zuordnung
def fremd(frage, text):
    g = [["", "QXZ", "Nap length"], ["Typing speed", ".21", ".22"], ["Garden size", ".31", ".32"]]
    return lies(tab(g), "QXZ", "Typing speed", frage, "typing speed", text=text)


def test_variable_kommt_nirgends_vor():
    e = fremd("religiosity", "We measured many things.")
    assert wert(e) == ("offen", None) and e["grund"].startswith(lader.FEHLT) and e["form_v2"]["correlation"]["coefficient"] is None


def test_unerklaertes_kuerzel_bleibt_lesbar_wenn_die_arbeit_die_variable_nennt():
    e = fremd("religiosity", "Religiosity was rated by the participants.")
    assert wert(e) == ("gelesen", ".21") and e["zuordnung"] == "unbelegt"


def test_keine_rueckfrage_wenn_die_variable_fehlt():
    e = fremd("religiosity", "We measured many things.")
    assert lader.rueckfrage(Dokument("x"), e, "{}") is None
