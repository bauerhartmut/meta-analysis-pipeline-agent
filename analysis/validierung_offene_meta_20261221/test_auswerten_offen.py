"""Tests der Auswertung. Alle Arbeiten, Nummern und Werte sind erfunden."""
import json
import re

import pytest

import auswerten_offen as a
from auswerten_offen import ANDERE_STELLE, Abbruch, basis

XML = """<article><front><article-meta><title-group><article-title>Invented study</article-title></title-group></article-meta></front>
<body><sec><title>Results</title><p>Steps were related to mood (r = {r}).</p><p>Also {r} here.</p><p>We used Pearson correlation in this cross-sectional study.</p></sec></body>
<table-wrap><label>Table 1</label><caption><p>Pearson correlations</p></caption><table>
<thead><tr><th>Variable</th><th>Pulse</th><th>Mood</th></tr></thead>
<tbody><tr><td>Steps</td><td>0.51</td><td>{r}</td></tr><tr><td>Sleep</td><td>0.12</td><td>0.63</td></tr></tbody></table></table-wrap></article>"""


def antwort(wert="-0.330", ort="T1 R2 C3", status="found", n=90):
    m = re.fullmatch(r"(T\d+) R(\d+) C(\d+)", ort or "")
    stelle = {"table": m[1], "row": int(m[2]), "column": int(m[3]), "row_label": "Steps", "column_label": "Mood"} if m else {"paragraph": ort} if ort else None
    return json.dumps({"correlation": {"status": status, "coefficient": wert if status == "found" else None, "location": stelle, "type": "Pearson",
                                       "type_evidence": {"paragraph": "P3", "quote": "We used Pearson correlation"}, "reason": ""}, "measurement_time": {"status": "single", "label": None}, "sample_size": {"status": "found", "value": n}})


STILL = antwort(status="not_reported", ort=None)


def satz(k=5, o=2):
    return [{"datensatz": "einsamkeit" if i == 1 else "flow", "pmcid": f"ERFUNDEN{i}", "gruppe": "K" if i <= k else "O", "effect_id": f"e{i}", "variable_a": "steps", "variable_b": "mood",
             "stellen": "T1 R2 C3 | P1" if i <= k else ""} for i in range(1, k + o + 1)]


def lauf(tmp_path, v2=None, neutral=None, k=5, o=2, datei="0.33", gedruckt="\u22120.330"):
    s = satz(k, o)
    (tmp_path / "antworten").mkdir()
    for arm, anders in (("v2", v2), ("neutral", neutral)):
        for z in s:
            t = (anders or {}).get(z["pmcid"], antwort() if z["gruppe"] == "K" else STILL)
            (tmp_path / "antworten" / f"{z['pmcid']}_{arm}.txt").write_text(t, encoding="utf-8")
    return a.auswerten(tmp_path, s, {z["effect_id"]: (datei, "90") for z in s}, {z["pmcid"]: XML.format(r=gedruckt) for z in s})


def fall(tmp_path, text, p="ERFUNDEN1", **x):
    return lauf(tmp_path, {p: text}, **x)["faelle"][p]["v2"]


# --- Referenz ---

@pytest.mark.parametrize("datei, umgekehrt", [("0.33", True), ("-0.33", False), ("-0.330", False)])
def test_betrag_aus_datei_vorzeichen_aus_original(datei, umgekehrt):
    d = basis.dokument.lade(XML.format(r="\u22120.330"))
    ref = a.referenz(satz(1, 0), {"e1": (datei, "1,234")}, {"ERFUNDEN1": d})["ERFUNDEN1"]
    assert (ref["r"], ref["umgekehrt"], ref["n"], ref["stellen"]) == ("-0.330", umgekehrt, 1234, [("T1", 2, 3), "P1"])


@pytest.mark.parametrize("datei, stellen, text", [("0.34", "T1 R2 C3", "Betrag"), ("0.3", "T1 R2 C3", "Betrag"), ("0.3300", "T1 R2 C3", "Betrag"), ("x", "T1 R2 C3", "eindeutig"), ("0.33", "T1 R2 C3 | T1 R3 C2", "eindeutig"),
                                                  ("0.33", "T9 R1 C1", "eindeutig"), ("0.33", "", "eindeutig"), ("0.33", "T1 R2 C3 | P9", "Absatz")])
def test_widerspruch_bricht_ab(datei, stellen, text):
    s = [{**satz(1, 0)[0], "stellen": stellen}]
    with pytest.raises(Abbruch, match=text):
        a.referenz(s, {"e1": (datei, "")}, {"ERFUNDEN1": basis.dokument.lade(XML.format(r="-0.330"))})


def test_unbekannte_kennung_und_dublette_brechen_ab():
    d = {"ERFUNDEN1": basis.dokument.lade(XML.format(r="-0.330"))}
    with pytest.raises(Abbruch, match="Kennung"):
        a.referenz(satz(1, 0), {}, d)
    with pytest.raises(Abbruch, match="doppelt"):
        a.referenz(satz(1, 0) * 2, {"e1": ("0.33", "")}, d)


# --- Einzelne Antworten ---

@pytest.mark.parametrize("text, klasse, betrag, vorzeichen, merkmal", [
    (antwort(), "richtig", True, True, None), (antwort("-.33"), "richtig", True, True, "nur Nullen am Ende weggelassen"), (antwort(ort=None), "richtig", True, True, "ohne Beleg"),
    (antwort(ort="P1"), "richtig", True, True, None), (antwort(ort="P2"), "falsch", True, True, ANDERE_STELLE), (antwort("0.330"), "falsch", True, False, "nur Vorzeichen falsch"),
    (antwort("0.33"), "falsch", True, False, "Vorzeichen wie in der Datendatei, nicht wie gedruckt"), (antwort("0.51", "T1 R2 C2"), "falsch", False, None, "Wert steht im Text, gehört aber nicht zur Frage"),
    (antwort("-0.77"), "falsch", False, None, "Wert steht nicht im Text"), (antwort("-0.3"), "falsch", False, None, "nur Nachkommastellen weichen ab"), (antwort("viel"), "falsch", False, None, "kein einzelner lesbarer Wert"),
    (STILL, "unnötige Enthaltung", False, None, None), ("", "technisch", False, None, None), ("kein JSON", "technisch", False, None, None), ("[1]", "technisch", False, None, None)])
def test_klasse_betrag_und_vorzeichen(tmp_path, text, klasse, betrag, vorzeichen, merkmal):
    e = fall(tmp_path, text)
    assert (e["klasse"], e["betrag_richtig"], e["vorzeichen_richtig"]) == (klasse, betrag, vorzeichen)
    assert merkmal in e["merkmale"] if merkmal else e["merkmale"] == []


def test_vorzeichen_der_datei_nur_genannt_wenn_es_abweicht(tmp_path):
    assert fall(tmp_path, antwort("0.330"), datei="-0.33")["merkmale"] == ["nur Vorzeichen falsch", "Wert steht nicht im Text"]


@pytest.mark.parametrize("text, klasse", [(STILL, "korrekte Enthaltung"), (antwort("0.51", "T1 R2 C2"), "falsch"), ("", "technisch")])
def test_ohne_gedruckten_wert(tmp_path, text, klasse):
    e = fall(tmp_path, text, "ERFUNDEN6")
    assert e["klasse"] == klasse and "betrag_richtig" not in e


@pytest.mark.parametrize("n, soll", [(90, True), ("90", True), (91, False), (None, None)])
def test_fallzahl_nur_beschreibend(tmp_path, n, soll):
    e = fall(tmp_path, antwort(n=n))
    assert e["fallzahl_wie_datei"] is soll and e["klasse"] == "richtig"


@pytest.mark.parametrize("x", [{"correlation": []}, {"correlation": {"status": "found"}, "sample_size": 7}, {"correlation": {"status": "vielleicht"}}])
def test_kaputte_antwort_stuerzt_nicht_ab(tmp_path, x):
    assert fall(tmp_path, json.dumps(x))["klasse"] in ("technisch", "falsch")


# --- Kennzahlen und Urteil ---

def test_vorzeichen_getrennt_ausgewiesen(tmp_path):
    z = lauf(tmp_path, {"ERFUNDEN1": antwort("0.330"), "ERFUNDEN2": STILL})["hauptergebnis"]["kennzahlen"]["v2"]
    assert [z[m]["anzahl"] for m in ("richtig bei gedrucktem Wert", "Betrag richtig", "Vorzeichen richtig bei richtigem Betrag", "falsch und sicher", "unnötig enthalten", "richtige Fälle")] == [3, 4, 3, 1, 1, 5]
    assert z["Vorzeichen richtig bei richtigem Betrag"]["von"] == z["davon Studien mit umgekehrtem Vorzeichen in der Datei"]["von"] == 4


def test_andere_fundstelle_wird_doppelt_gerechnet(tmp_path):
    e = lauf(tmp_path, {"ERFUNDEN1": antwort(ort="P2")})
    haupt, neben = e["hauptergebnis"], e["nebenrechnung: andere Fundstelle zählt als richtig"]
    assert [x["kennzahlen"]["v2"]["richtige Fälle"]["anzahl"] for x in (haupt, neben)] == [6, 7]
    assert [x["kennzahlen"]["v2"]["falsch und sicher"]["anzahl"] for x in (haupt, neben)] == [1, 0]
    assert haupt["vergleich"] == {"nur v2 richtig": 0, "nur neutral richtig": 1, "mcnemar_p": 1.0}


def urteil(e):
    return e["hauptergebnis"]["erfolg"]


def test_gleichstand_wird_nur_vermerkt(tmp_path):
    e = urteil(lauf(tmp_path))
    assert e["gleichstand bei Punkt 1"] is True and e["urteil"] == "nicht bestanden"


def test_bestanden(tmp_path):
    e = urteil(lauf(tmp_path, neutral={"ERFUNDEN6": antwort("0.51", "T1 R2 C2")}))
    assert e["urteil"] == "bestanden" and not e["gleichstand bei Punkt 1"] and "4 höchstens 1 unnötige Enthaltungen" in e["punkte"]


@pytest.mark.parametrize("v2, neutral, punkt", [
    ({}, {}, 0), ({"ERFUNDEN1": antwort("0.51", "T1 R2 C2")}, {"ERFUNDEN2": STILL, "ERFUNDEN3": STILL}, 1), ({"ERFUNDEN1": STILL, "ERFUNDEN2": STILL}, dict.fromkeys(["ERFUNDEN1", "ERFUNDEN2", "ERFUNDEN3"], STILL), 3)])
def test_jeder_punkt_kann_scheitern(tmp_path, v2, neutral, punkt):
    e = urteil(lauf(tmp_path, v2, neutral))
    assert [i for i, w in enumerate(e["punkte"].values()) if w is False] == [punkt] and e["urteil"] == "nicht bestanden"


@pytest.mark.parametrize("ja, erwartet", [(True, False), (False, True)])
def test_punkt_3_bestaetigter_falscher_wert(tmp_path, monkeypatch, ja, erwartet):
    monkeypatch.setattr(basis, "korrelationsurteil", lambda *_: basis.codepruefung.JA if ja else "offen")
    e = urteil(lauf(tmp_path, {"ERFUNDEN1": antwort("0.330")}, dict.fromkeys(["ERFUNDEN1", "ERFUNDEN2"], antwort("0.330"))))
    assert list(e["punkte"].values()) == [True, True, erwartet, True]


@pytest.mark.parametrize("k, o, mass, urteil_", [(0, 2, "unnötig enthalten", "nicht bestanden"), (5, 0, "korrekt enthalten", "nicht bestanden")])
def test_null_von_null_hat_keinen_anteil(tmp_path, k, o, mass, urteil_):
    e = lauf(tmp_path, k=k, o=o)
    assert e["hauptergebnis"]["kennzahlen"]["v2"][mass] == {"anzahl": 0, "von": 0, "anteil": None, "intervall_95": None}
    assert urteil(e)["urteil"] == urteil_


def test_ganz_ohne_faelle_nicht_beurteilbar(tmp_path):
    e = a.rechne({}, {})
    assert e["erfolg"]["urteil"] == "nicht beurteilbar" and e["kennzahlen"]["v2"]["richtige Fälle"]["anteil"] is None


def test_teilgruppen_und_strittige(tmp_path, monkeypatch):
    monkeypatch.setattr(a, "STRITTIG", {"ERFUNDEN2"})
    t = lauf(tmp_path)["teilgruppen (nur beschreibend)"]
    assert [x["studien"] for x in t.values()] == [{"K": 1, "O": 0}, {"K": 4, "O": 2}, {"K": 4, "O": 2}]


def test_unvollstaendiger_lauf_bricht_ab(tmp_path):
    lauf(tmp_path)
    (tmp_path / "antworten" / "ERFUNDEN1_v2.txt").unlink()
    s = satz()
    with pytest.raises(Abbruch, match="1 fehlen"):
        a.auswerten(tmp_path, s, {z["effect_id"]: ("0.33", "") for z in s}, {z["pmcid"]: XML.format(r="-0.330") for z in s})


def test_echte_codepruefung_bestaetigt_und_ergebnisdatei_steht(tmp_path):
    e = fall(tmp_path, antwort())
    assert e["codepruefung"] == basis.codepruefung.JA and json.loads((tmp_path / "ergebnis.json").read_text(encoding="utf-8"))["faelle"]["ERFUNDEN1"]["v2"] == e
