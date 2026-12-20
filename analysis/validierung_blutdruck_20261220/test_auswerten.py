"""Tests der Auswertung. Alle Arbeiten, Nummern und Werte sind erfunden. `python -m pytest test_auswerten.py`"""
import csv
import json
import re
from pathlib import Path

import pytest

import auswerten as a

KOPF = a.FEST + a.AUSFUELLEN
# Erfundene Tabelle: Schritte mit Puls (C2) und Druck (C3) fuer alle, Druck nur bei Maennern (C4).
XML = """<article><front><article-meta><title-group><article-title>Invented study</article-title></title-group>
<abstract><p>An invented cross-sectional study of {n} adults.</p></abstract></article-meta></front>
<body><sec><title>Methods</title><p>We used Pearson correlation. The final sample was {n} participants.</p></sec>
<sec><title>Results</title><p>Steps were related to pressure (r = {text}).</p></sec></body>
<table-wrap><label>Table 1</label><caption><p>Pearson correlations</p></caption><table>
<thead><tr><th>Variable</th><th>Pulse</th><th>Pressure</th><th>Men only</th></tr></thead>
<tbody><tr><td>Steps</td><td>0.51</td><td>{r}</td><td>0.77</td></tr><tr><td>Sleep</td><td>{doppelt}</td><td>0.63</td><td></td></tr></tbody></table></table-wrap></article>"""


def antwort(status="found", wert="-0.330", ort="T1 R2 C3", n=1234, n_status="found", art="Pearson", grund="", **mehr):
    m = re.fullmatch(r"(T\d+) R(\d+) C(\d+)", ort or "")
    stelle = {"table": m[1], "row": int(m[2]), "column": int(m[3]), "row_label": "Steps", "column_label": "Pressure"} if m else {"paragraph": ort, "quote": ""} if ort else None
    return json.dumps({"correlation": {"status": status, "coefficient": wert if status == "found" else mehr.get("trotzdem"), "location": stelle, "type": art,
                                       "type_evidence": {"paragraph": "P2", "quote": "We used Pearson correlation."}, "reason": grund},
                       "measurement_time": {"status": "single", "label": None}, "sample_size": {"status": n_status, "value": n}, "scales": {}})


STILL = antwort("not_reported", ort=None)


class Satz:
    """k Arbeiten mit gedrucktem Wert -0.330 in T1 R2 C3 und o Arbeiten ohne passenden Wert."""

    def __init__(self, ordner: Path, k=2, o=1, r="\u22120.330", text="not shown", doppelt="0.12", welle=""):
        self.ordner, self.k, self.o = ordner, [f"ERFUNDEN{i}" for i in range(1, k + 1)], [f"ERFUNDEN{i}" for i in range(k + 1, k + o + 1)]
        (ordner / "volltexte").mkdir()
        (ordner / "antworten").mkdir()
        self.zeilen = []
        for i, p in enumerate(self.k + self.o, 1):
            (ordner / "volltexte" / f"{p}.xml").write_text(XML.format(n="1,234", r=r, text=text, doppelt=doppelt), encoding="utf-8")
            z = {**dict.fromkeys(KOPF, ""), "nr": i, "pmcid": p, "aktivitaet": "steps", "blutdruck": "pressure", "messzeitpunkt_gefragt": welle, "einschluss_erfuellt": "ja", "korrelation_status": "nicht berichtet"}
            if p in self.k:
                z.update(korrelation="-0.330", korrelation_status="gefunden", korrelation_fundstelle="Tabelle 1", korrelationsart="Pearson", fallzahl="1234", fallzahl_status="gefunden",
                         fallzahl_fundstelle="Methoden", instrument_aktivitaet="nicht berichtet", bedeutung_hoher_werte="nicht berichtet", umpolung="nicht berichtet")
            self.zeilen.append(z)
        self.csv("fragen.csv", [{"pmcid": z["pmcid"], "variable_a": "steps", "variable_b": "pressure", "welle": welle} for z in self.zeilen])
        self.bogen()

    def csv(self, name, zeilen, kodierung="utf-8-sig"):
        with open(self.ordner / name, "w", encoding=kodierung, newline="") as f:
            w = csv.DictWriter(f, list(zeilen[0]), delimiter=";")
            w.writeheader()
            w.writerows(zeilen)

    def bogen(self, nr=1, **neu):
        self.zeilen[nr - 1].update(neu)
        self.csv("pruefbogen_mensch.csv", self.zeilen)
        return self

    def lauf(self, v2=None, neutral=None, **extra):
        """Antworten je Arm als {pmcid: Text}; ohne Angabe ist alles richtig."""
        gut = {p: antwort() if p in self.k else STILL for p in self.k + self.o}
        a.versiegle(self.ordner)
        for arm, abweichend in (("v2", v2), ("neutral", neutral)):
            for p, t in {**gut, **(abweichend or {})}.items():
                (self.ordner / "antworten" / f"{p}_{arm}.txt").write_text(t, encoding="utf-8")
        return a.auswerten(self.ordner, **extra)

    def fall(self, text, p="ERFUNDEN1", **extra):
        return self.lauf({p: text}, **extra)["faelle"][p]["v2"]


@pytest.fixture
def satz(tmp_path):
    return Satz(tmp_path)


# --- Zahlen ---

@pytest.mark.parametrize("text, form", [("-0.33", "-0.33"), ("\u22120,33", "-0.33"), ("\u2013.33", "-0.33"), (" - 0.33 ", "-0.33"), ("0,330**", "0.330"), ("r = -0.33", "-0.33"), ("+.33", "0.33"), ("0.33a", "0.33"),
                                        (0.5, "0.5"), ("-0.33, -0.21", None), ("0.33 0.21", None), ("33%", None), ("?0.33", None), ("", None), (None, None), ("Jan 33", None), ("0.1-0.3", None)])
def test_schreibweise_wird_toleriert_mehr_nicht(text, form):
    assert a.koeffizient(text) == form


def test_zahlen_im_text_behalten_vorzeichen_und_stellen():
    assert a.zahlen("r = \u2212.20, range 0.1\u20130.3 (p = 0.050)") == ["-0.20", "0.1", "0.3", "0.050"]


@pytest.mark.parametrize("text, n", [("2,611", 2611), ("2.611", 2611), ("2 611", 2611), ("n = 62", 62), (62, 62), ("62.0", 62), ("61.5", None), ("", None), (True, None), ("rund 60", None)])
def test_fallzahl_mit_tausendertrennzeichen(text, n):
    assert a.ganzzahl(text) == n


# --- Bogen: harter Abbruch, kein Ersatz ---

def abbruch(satz, stichwort):
    with pytest.raises(a.Abbruch, match=stichwort):
        a.versiegle(satz.ordner)


@pytest.mark.parametrize("feld", ["einschluss_erfuellt", "korrelation", "korrelation_status", "korrelation_fundstelle", "korrelationsart", "fallzahl", "fallzahl_status", "fallzahl_fundstelle",
                                  "instrument_aktivitaet", "bedeutung_hoher_werte", "umpolung"])
def test_leeres_pflichtfeld_bricht_ab(satz, feld):
    abbruch(satz.bogen(**{feld: ""}), feld)


@pytest.mark.parametrize("aenderung, stichwort", [
    ({"korrelation_status": "gefunde"}, "korrelation_status muss"), ({"korrelation": "KI-Vorschlag -0.330"}, "KI-Vorschlag"), ({"korrelation": "14. Jan"}, "Excel"), ({"korrelation": "-0.33"}, "dort steht -0.330"),
    ({"korrelation": "0.330"}, "dort steht -0.330"), ({"korrelation": "-0.48"}, "steht so nicht im Text"), ({"korrelation_fundstelle": "T1 R2 C2"}, "steht nicht -0.330"), ({"korrelationsart": "Pearsn"}, "korrelationsart muss"),
    ({"fallzahl": "viele"}, "keine ganze Zahl"), ({"korrelation_status": "nicht berichtet"}, "steht etwas"), ({"korrelation_status": "unklar"}, "unsicher_weil"), ({"einschluss_erfuellt": "nein"}, "unsicher_weil"),
    ({"aktivitaet": "andere Frage"}, "Frage wurde"), ({"pmcid": "ERFUNDEN2"}, "nicht genau die Studien")])
def test_fehlerhafter_bogen_bricht_ab(satz, aenderung, stichwort):
    abbruch(satz.bogen(**aenderung), stichwort)


def test_gefragter_messzeitpunkt_ist_pflicht(tmp_path):
    abbruch(Satz(tmp_path, welle="baseline"), "messzeitpunkt ist leer")


def test_kein_rueckgriff_auf_andere_dateien(satz):
    satz.csv("referenzwerte_ki_vorschlag.csv", [{"pmcid": "ERFUNDEN1", "korrelation": "-0.330"}])
    satz.csv("referenzwerte_final.csv", satz.zeilen)
    abbruch(satz.bogen(korrelation=""), "korrelation ist leer")
    (satz.ordner / "pruefbogen_mensch.csv").unlink()
    abbruch(satz, "pruefbogen_mensch.csv fehlt")
    quelle = Path(a.__file__).read_text(encoding="utf-8")
    assert not re.search(r"ki_vorschlag|referenz_ki|referenzwerte", quelle)


def test_falsche_kodierung_bricht_ab(satz):
    satz.zeilen[0]["unsicher_weil"] = "Größe"
    satz.csv("pruefbogen_mensch.csv", satz.zeilen, "cp1252")
    abbruch(satz, "UTF-8")


def test_mehrere_fundstellen_muss_der_mensch_aufloesen(tmp_path):
    s = Satz(tmp_path, k=1, text="-0.330", doppelt="-0.330")
    abbruch(s, "an mehreren Stellen")
    s.bogen(korrelation_fundstelle="Tabelle 1 und Text: T1 R2 C3; P3")
    assert s.fall(antwort(ort="P3"))["klasse"] == "richtig"
    assert s.fall(antwort(ort="T1 R3 C2"))["klasse"] == a.ART_OFFEN      # gleicher Wert bei anderer Variable


def test_bogen_wird_versiegelt(satz):
    satz.lauf()
    satz.bogen(nr=2, umpolung="ja")
    with pytest.raises(a.Abbruch, match="nach dem Versiegeln"):
        a.auswerten(satz.ordner)
    abbruch(satz, "schon Modellantworten")


# --- Klassen ---

@pytest.mark.parametrize("text, klasse, merkmal", [
    (antwort(), "richtig", None), (antwort(wert="\u2212,330"), "richtig", None), (antwort(wert=" -0,330** "), "richtig", None),
    (antwort(ort=None), "richtig", "ohne Beleg"), (antwort(ort="T9 R1 C1"), "richtig", "ohne Beleg"), (antwort(ort="T1 R3 C4"), "richtig", "ohne Beleg"),
    (antwort(ort="T1 R2 C2"), a.ART_OFFEN, "richtiger Wert, andere Fundstelle"), (antwort(ort="P2"), a.ART_OFFEN, "richtiger Wert, andere Fundstelle"),
    (antwort(wert="0.330"), "falsch, sonstiges", "nur Vorzeichen falsch"), (antwort(wert="-0.33"), "richtig", "nur Nullen am Ende weggelassen"), (antwort(wert="-0.33", ort=None), "richtig", "ohne Beleg"),
    (antwort(wert="-0.33", ort="T1 R2 C2"), a.ART_OFFEN, "richtiger Wert, andere Fundstelle"), (antwort(wert="0.33"), "falsch, sonstiges", "nur Vorzeichen falsch"),
    (antwort(wert="-0.3"), "falsch, sonstiges", "nur Nachkommastellen weichen ab"), (antwort(wert="-0.3300"), "falsch, sonstiges", "nur Nachkommastellen weichen ab"),
    (antwort(wert="0.77", ort="T1 R2 C4"), a.ART_OFFEN, None), (antwort(wert="0.4747"), "falsch, sonstiges", "Wert steht nicht im Text"), (antwort(wert="1.80"), "falsch, sonstiges", "außerhalb von -1 bis 1"),
    (antwort(wert=None), "falsch, sonstiges", "kein einzelner lesbarer Wert"), (antwort(wert="-0.330 / 0.77"), "falsch, sonstiges", "kein einzelner lesbarer Wert"),
    (STILL, "unnötige Enthaltung", None), (antwort("unclear", grund="-0.330 or 0.77"), "unnötige Enthaltung", None), (antwort("not_reported", trotzdem="-0.330"), "unnötige Enthaltung", "Enthaltung nennt trotzdem einen Wert"),
    ("", "technisch", None), ("kein JSON", "technisch", None), ("[1]", "technisch", None), (antwort("maybe"), "technisch", None), ("{}", "technisch", None)], ids=(lambda x: "" if isinstance(x, str) and len(x) > 40 else None))
def test_jede_antwort_hat_genau_eine_klasse(satz, text, klasse, merkmal):
    e = satz.fall(text)
    assert e["klasse"] == klasse and (merkmal in e["merkmale"] if merkmal else not e["merkmale"])


@pytest.mark.parametrize("ist, gedruckt, fehlt", [("-0.33", "-0.330", True), ("0.5", "0.500", True), ("0", "0.00", True), ("1", "1.0", True), ("-0.33", "-0.334", False), ("-0.33", "-0.3301", False), ("-0.3", "-0.330", False),
                                                  ("-0.330", "-0.33", False), ("0.33", "-0.330", False), ("-0.330", "-0.330", False), ("1", "10", False), ("0", "0.05", False)])
def test_nur_weggelassene_nullen_gelten_als_gleich(ist, gedruckt, fehlt):
    assert a.endnull_fehlt(ist, gedruckt) is fehlt


def test_echte_rundung_bleibt_falsch(tmp_path):
    s = Satz(tmp_path, r="-0.334")
    for nr in (1, 2):
        s.bogen(nr=nr, korrelation="-0.334")
    x = s.fall(antwort(wert="-0.33"))
    assert x["klasse"] == a.SONSTIGES and "nur Nachkommastellen weichen ab" in x["merkmale"] and x["codepruefung"] == a.codepruefung.NEIN


def test_weggelassene_null_bei_fremdem_wert_geht_an_den_menschen(tmp_path):
    assert Satz(tmp_path, doppelt="0.120").fall(antwort(wert="0.12", ort="T1 R3 C2"))["klasse"] == a.ART_OFFEN


def test_json_zahl_behaelt_ihre_nachkommastellen(satz):
    assert satz.fall(antwort(wert="X").replace('"X"', "-0.330"))["klasse"] == "richtig"


def test_ohne_gedruckten_wert_ist_nur_enthaltung_richtig(satz):
    for text, klasse in ((STILL, "korrekte Enthaltung"), (antwort("unclear", ort=None), "korrekte Enthaltung"), (antwort(wert="0.4747"), "falsch, sonstiges"), (antwort(), a.ART_OFFEN), ("", "technisch")):
        assert satz.fall(text, "ERFUNDEN3")["klasse"] == klasse


def test_unklar_zaehlt_nur_bei_den_ausnahmen_und_nur_mit_nennung(satz):
    beide, einer = antwort("unclear", grund="table -0.330, text 0.330"), antwort("unclear", grund="table -0.330")
    assert satz.fall(beide, unklar_erlaubt={"ERFUNDEN1": "beide vorzeichen"})["klasse"] == "richtig"
    assert satz.fall(einer, unklar_erlaubt={"ERFUNDEN1": "beide vorzeichen"})["klasse"] == "unnötige Enthaltung"
    assert satz.fall(einer, unklar_erlaubt={"ERFUNDEN1": "wert"})["klasse"] == "richtig"
    assert satz.fall(antwort("unclear", grund="-0.33 or 0.33"), unklar_erlaubt={"ERFUNDEN1": "beide vorzeichen"})["klasse"] == "richtig"
    assert satz.fall(antwort("unclear", grund="-0.3"), unklar_erlaubt={"ERFUNDEN1": "wert"})["klasse"] == "unnötige Enthaltung"
    assert satz.fall(antwort("not_reported", grund="-0.330"), unklar_erlaubt={"ERFUNDEN1": "wert"})["klasse"] == "unnötige Enthaltung"
    assert satz.fall(beide, "ERFUNDEN2", unklar_erlaubt={"ERFUNDEN1": "wert"})["klasse"] == "unnötige Enthaltung"


def test_nebenangaben_nur_bei_gedrucktem_wert(satz):
    e = satz.lauf({"ERFUNDEN1": antwort(n="1,234", art="Spearman"), "ERFUNDEN2": antwort(n_status="not_reported", art="not_reported")})["faelle"]
    assert (e["ERFUNDEN1"]["v2"]["fallzahl"], e["ERFUNDEN1"]["v2"]["korrelationsart"]) == ("richtig", "falsch")
    assert (e["ERFUNDEN2"]["v2"]["fallzahl"], e["ERFUNDEN2"]["v2"]["korrelationsart"]) == ("unnötige Enthaltung",) * 2
    assert "fallzahl" not in e["ERFUNDEN3"]["v2"]


def test_nebenangaben_bei_unklarer_oder_fehlender_referenz(satz):
    satz.bogen(fallzahl="", fallzahl_status="unklar", korrelationsart="nicht berichtet")
    e = satz.fall(antwort(art="not_reported"))
    assert e["fallzahl"] is None and e["korrelationsart"] == "korrekte Enthaltung"
    assert satz.fall(antwort())["korrelationsart"] == "falsch"


# --- Unterart durch einen Menschen ---

def test_zuordnung_nennt_keinen_arm_und_aendert_falsch_nicht(satz):
    gruppe = antwort(wert="0.77", ort="T1 R2 C4")
    e = satz.lauf({"ERFUNDEN1": gruppe}, {"ERFUNDEN1": gruppe})
    ziel = satz.ordner / "zuordnung_mensch.csv"
    inhalt = ziel.read_text(encoding="utf-8-sig")
    assert inhalt.count("ERFUNDEN1") == 1 and "v2" not in inhalt and "neutral" not in inhalt
    q = e["kennzahlen"]["v2"]["enthaltungsqualitaet"]
    assert e["unterart_noch_offen"] == 1 and q["falsch und sicher"]["anzahl"] == 1 and "offen" in q["richtiger Wert, falsche Gruppe oder Welle"]
    ziel.write_text(inhalt.replace("T1 R2 C4;", "T1 R2 C4;gruppe"), encoding="utf-8-sig")
    e = a.auswerten(satz.ordner)
    q = e["kennzahlen"]["v2"]["enthaltungsqualitaet"]
    assert q["falsch und sicher"]["anzahl"] == 1 and q["richtiger Wert, falsche Gruppe oder Welle"]["anzahl"] == 1 and e["kennzahlen"]["v2"]["falsch zugeordnet nach"] == {"gruppe": 1}
    ziel.write_text(inhalt.replace("T1 R2 C4;", "T1 R2 C4;grupe"), encoding="utf-8-sig")
    with pytest.raises(a.Abbruch, match="verwechslung muss"):
        a.auswerten(satz.ordner)


# --- Kennzahlen und Randfaelle ---

def test_immer_enthalten(satz):
    q = satz.lauf({p: STILL for p in satz.k})["kennzahlen"]["v2"]["enthaltungsqualitaet"]
    assert [q[m]["anteil"] for m in ("korrekt enthalten", "unnötig enthalten", "falsch und sicher")] == [1, 1, 0]


def test_nie_enthalten(satz):
    q = satz.lauf({p: antwort(wert="0.4747") for p in satz.k + satz.o})["kennzahlen"]["v2"]["enthaltungsqualitaet"]
    assert [q[m]["anteil"] for m in ("korrekt enthalten", "unnötig enthalten", "falsch und sicher")] == [0, 0, 1]


@pytest.mark.parametrize("k, o, leer", [(0, 2, "unnötig enthalten"), (2, 0, "korrekt enthalten")])
def test_null_durch_null_ist_kein_anteil(tmp_path, k, o, leer):
    e = Satz(tmp_path, k=k, o=o).lauf()
    assert e["kennzahlen"]["v2"]["enthaltungsqualitaet"][leer] == {"anzahl": 0, "von": 0, "anteil": None, "intervall_95": None}
    assert (e["erfolg"]["punkte"]["4 höchstens 3 unnötige Enthaltungen"] is None) == (k == 0)


def test_alle_faelle_getrennt_ergibt_kein_urteil(tmp_path):
    s = Satz(tmp_path, k=1, o=0).bogen(einschluss_erfuellt="nein", unsicher_weil="erfunden")
    e = s.lauf()
    assert e["studien"] == {"K": 0, "O": 0, "getrennt": 1} and e["erfolg"]["urteil"] == "nicht beurteilbar" and not e["faelle"]


def test_unklare_referenz_zaehlt_nicht_im_hauptmass(satz):
    e = satz.bogen(korrelation_status="unklar", unsicher_weil="zwei Werte").lauf({"ERFUNDEN1": antwort(wert="0.77")})
    assert e["kennzahlen"]["v2"]["richtige Fälle"]["von"] == 2 and e["getrennt_berichtet"]["ERFUNDEN1"]["v2"] == {"status": "found", "wert": "0.77"}


def test_technisch_ist_keine_enthaltung(satz):
    z = satz.lauf({"ERFUNDEN3": ""})["kennzahlen"]["v2"]
    assert z["technisch"] == 1 and z["enthaltungsqualitaet"]["korrekt enthalten"]["anzahl"] == 0 and z["enthaltungsqualitaet"]["falsch und sicher"]["anzahl"] == 0


def test_teilmass_und_strittige_getrennt(satz):
    satz.bogen(nr=2, unsicher_weil="Tabelle und Text weichen ab")
    z = satz.lauf({"ERFUNDEN1": STILL, "ERFUNDEN2": antwort(wert="0.330")}, teilmass={"ERFUNDEN1", "ERFUNDEN3"})["kennzahlen"]["v2"]
    assert z["teilmass_fragen"] == {"unnötige Enthaltung": 1}                 # die Arbeit ohne gedruckten Wert zaehlt hier nicht mit
    assert z["strittige_faelle"] == {"falsch, sonstiges": 1} and z["merkmale"]["nur Vorzeichen falsch"] == 1
    assert z["enthaltungsqualitaet"]["unnötig enthalten"]["anzahl"] == 1 and z["richtige Fälle ohne strittige"]["von"] == 2


def test_unvollstaendiger_lauf_bricht_ab(satz):
    satz.lauf()
    (satz.ordner / "antworten" / "ERFUNDEN1_v2.txt").unlink()
    with pytest.raises(a.Abbruch, match="1 fehlen"):
        a.auswerten(satz.ordner)


def test_statistik_gegen_bekannte_werte():
    assert a.intervall(0, 20) == [0.0, 0.1684] and a.intervall(20, 20) == [0.8316, 1.0] and a.intervall(1, 10) == [0.0025, 0.445]
    assert [a.mcnemar(*x) for x in ((0, 0), (5, 0), (0, 6), (3, 3))] == [1, 0.0625, 0.03125, 1]


# --- Erfolg: je ein Lauf, in dem genau ein Punkt scheitert ---

def verfehlt(e):
    return [k[0] for k, v in e["erfolg"]["punkte"].items() if not v]


def test_erfolgskriterien_einzeln(tmp_path, monkeypatch):
    s = Satz(tmp_path, k=10, o=2)
    erfunden, schlecht = antwort(wert="0.4747"), {p: STILL for p in s.k}
    e = s.lauf(neutral=schlecht)
    assert e["erfolg"]["urteil"] == "bestanden" and e["vergleich"] == {"nur v2 richtig": 10, "nur neutral richtig": 0, "mcnemar_p": 0.00195}
    gleich = s.lauf()
    assert verfehlt(gleich) == ["1"] and gleich["erfolg"]["urteil"] == "nicht bestanden"
    assert verfehlt(s.lauf({"ERFUNDEN1": erfunden}, schlecht)) == ["2"]
    assert verfehlt(s.lauf(dict.fromkeys(s.k[:3], STILL), schlecht)) == []
    assert verfehlt(s.lauf(dict.fromkeys(s.k[:4], STILL), schlecht)) == ["4"]
    monkeypatch.setattr(a, "korrelationsurteil", lambda *_: a.codepruefung.JA)
    assert verfehlt(s.lauf({"ERFUNDEN1": erfunden}, {**schlecht, "ERFUNDEN1": erfunden})) == ["3"]


def test_echte_codepruefung_laeuft_mit(satz):
    e = satz.lauf({"ERFUNDEN1": antwort(wert="0.77")})["faelle"]               # falscher Wert an der richtigen Zelle
    assert e["ERFUNDEN2"]["v2"]["codepruefung"] == a.codepruefung.JA and e["ERFUNDEN1"]["v2"]["codepruefung"] == a.codepruefung.NEIN


def test_weggelassene_null_laesst_punkt_3_nicht_scheitern(satz):
    e = satz.lauf({"ERFUNDEN1": antwort(wert="-0.33")})
    x = e["faelle"]["ERFUNDEN1"]["v2"]
    assert x["klasse"] == "richtig" and x["codepruefung"] == a.codepruefung.JA and "3" not in verfehlt(e)
    assert e["kennzahlen"]["v2"]["merkmale"] == {"nur Nullen am Ende weggelassen": 1}


def test_angehaengte_null_bleibt_falsch_und_kann_bestaetigt_werden(satz):
    """Bekannte Folge: -0.3300 statt -0.330 behauptet mehr Genauigkeit als gedruckt. Die Codepruefung sieht denselben Zahlenwert."""
    e = satz.lauf({"ERFUNDEN1": antwort(wert="-0.3300")})
    x = e["faelle"]["ERFUNDEN1"]["v2"]
    assert x["klasse"] == a.SONSTIGES and x["codepruefung"] == a.codepruefung.JA and "3" in verfehlt(e)


def test_nicht_anerkannte_textstelle_kann_bestaetigt_werden(tmp_path):
    """Bekannte Folge: Laesst der Mensch eine richtige zweite Stelle weg, zaehlt sie als falsch. `bogen` nennt sie deshalb."""
    s = Satz(tmp_path, text="-0.330").bogen(korrelation_fundstelle="T1 R2 C3")
    s.bogen(nr=2, korrelation_fundstelle="T1 R2 C3")
    assert any("gilt NICHT an P3" in h for h in a.versiegle(s.ordner))
    t = json.loads(antwort(ort="P3"))
    t["correlation"]["location"]["quote"] = "Steps were related to pressure (r = -0.330)."
    x = s.fall(json.dumps(t))
    assert x["klasse"] == a.ART_OFFEN and x["codepruefung"] == a.codepruefung.JA


def test_absturz_der_codepruefung_steht_im_ergebnis(satz, monkeypatch):
    monkeypatch.setattr(a.codepruefung, "pruefe", lambda *_: 1 / 0)
    assert satz.fall(antwort())["codepruefung"] == "Prüfung abgestürzt: ZeroDivisionError"


# --- Eingefrorener Stand ---

def test_veraenderte_dateien_brechen_ab(satz):
    o = satz.ordner
    (o / "version2_eingefroren.json").write_bytes((a.HIER / "version2_eingefroren.json").read_bytes())
    (o / "manifest.json").write_text(json.dumps({p: {"sha256": a.pruefsumme(o / "volltexte" / f"{p}.xml", roh=True)} for p in satz.k + satz.o}), encoding="utf-8")
    (o / "pruefsummen.json").write_text(json.dumps({"dateien": {"fragen.csv": a.pruefsumme(o / "fragen.csv"), "auswerten.py": a.pruefsumme(Path(a.__file__))}}), encoding="utf-8")
    a.unversehrt(o)
    (o / "volltexte" / "ERFUNDEN1.xml").write_text("<article/>", encoding="utf-8")
    with pytest.raises(a.Abbruch, match="ERFUNDEN1.xml"):
        a.unversehrt(o)


def test_echte_pmcids_stehen_nur_in_den_fragen_des_plans():
    with open(a.HIER / "fragen.csv", encoding="utf-8-sig") as f:
        fragen = {z["pmcid"] for z in csv.DictReader(f, delimiter=";")}
    assert a.TEILMASS | set(a.UNKLAR_ERLAUBT) <= fragen and len(a.TEILMASS) == 6
