"""Extraktion Version 2: Pflichtaufgaben mit Enthaltung, genauere Codepruefung, Standard aus. Ohne Netz, ohne Modell."""
import ast
import copy
import hashlib
import json
from pathlib import Path

import pytest

from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v2 import lader, pruefung
from research_agent.meta.extraktion_skills.v2.pruefung import JA, NEIN, OFFEN

WURZEL = Path(__file__).resolve().parents[2]
PAKET = WURZEL / "research_agent/meta/extraktion_skills"
PAAR = ("smartphone addiction", "sleep quality")
XML = """<article><front><article-meta><title-group><article-title>Phones and sleep</article-title></title-group>
<abstract><p>We studied students. ABSTRACT</p></abstract></article-meta></front><body><sec><title>Methods</title>
<p>A total of 600 students were invited. The final sample comprised 500 students. MEHRN</p>
<p>Smartphone addiction was measured with the Smartphone Addiction Scale (SAS). Higher SAS scores indicate greater addiction.</p>
<p>Sleep quality was measured with the Pittsburgh Sleep Quality Index (PSQI). Higher PSQI scores indicate poorer sleep quality.</p>
<p>Pearson’s correlation was used for all “continuous” associations. EXTRA</p></sec></body><floats-group>
<table-wrap><label>Table 1</label><caption><p>Correlations (N = 500)</p></caption><table><thead>
<tr><th>Variable</th><th>Smartphone addiction</th><th>Sleep quality</th><th>Stress</th></tr></thead><tbody>
<tr><td>Smartphone addiction</td><td>1</td><td></td><td></td></tr>
<tr><td>Sleep quality</td><td>−0.36**</td><td>1</td><td></td></tr>
<tr><td>Stress</td><td>0.21*</td><td>0.44**</td><td>1</td></tr></tbody></table></table-wrap></floats-group></article>"""


def skala(kurz, p, richtung, satz):
    return {"instrument": kurz, "instrument_evidence": {"paragraph": p, "quote": f"({kurz})"},
            "original_direction": {"status": "found", "value": richtung, "evidence": {"paragraph": p, "quote": satz}},
            "reversal": {"status": "not_reported", "evidence": None}, "reason": ""}


GUT = {"correlation": {"status": "found", "coefficient": "-0.36", "location": {"table": "T1", "row": 3, "column": 2, "row_label": "Sleep quality", "column_label": "Smartphone addiction"},
                       "type": "Pearson", "type_evidence": {"paragraph": "P5", "quote": "Pearson's correlation was used"}, "reason": ""},
       "measurement_time": {"status": "single", "label": None, "reason": ""},
       "sample_size": {"status": "found", "value": 500, "basis": "this_result", "evidence": {"table": "T1", "quote": "(N = 500)"}, "other_numbers": [], "reason": ""},
       "scales": {"variable_a": skala("SAS", "P3", "higher_is_more", "Higher SAS scores indicate greater addiction."),
                  "variable_b": skala("PSQI", "P4", "higher_is_worse", "Higher PSQI scores indicate poorer sleep quality.")}}


def lauf(xml=XML, welle="", **aenderung):
    a = copy.deepcopy(GUT)
    for pfad, wert in aenderung.items():
        ziel, (*weg, letzte) = a, pfad.split("__")
        for w in weg:
            ziel = ziel[w]
        ziel[letzte] = wert
    return pruefung.pruefe(dokument.lade(xml), json.dumps(a, ensure_ascii=False), *PAAR, welle)


def urteil(e, name, ebene="inhalt", teil=""):
    r = [b for n, t in e["befunde"].items() for b in t if b["pruefung"] == name and b["ebene"] == ebene and n.startswith(teil)]
    return pruefung.gesamt(r) if r else None


def test_belegte_antwort_wird_bestaetigt_aber_nie_freigegeben():
    e = lauf()
    assert e["ergebnis"] == JA and not e["fehlend"] and not e["enthaltungen"] and not e["zitatfehler"], e
    assert e["freigabe"] == "offen" and e["richtung_im_ergebnis"] == {"variable_a": "higher_is_more", "variable_b": "higher_is_worse"}


# --- fehlende Fallzahlen

@pytest.mark.parametrize("wert", [None, {}, {"status": ""}, {"status": "keine Ahnung"}, {"value": 500}])
def test_ausgelassene_fallzahl_faellt_auf(wert):
    e = lauf(sample_size=wert)
    assert "sample_size" in e["fehlend"] and e["teile"]["sample_size"] == OFFEN and e["ergebnis"] != JA


def test_nicht_berichtet_ist_eine_gueltige_antwort_aber_keine_bestaetigung():
    ohne, still = XML.replace(" (N = 500)", ""), {"status": "not_reported", "value": None}
    nur_text = lauf(ohne, sample_size=still)
    assert nur_text["teile"]["sample_size"] == NEIN                                            # "The final sample comprised 500"
    eingeladen = lauf(ohne.replace("The final sample comprised 500 students.", ""), sample_size=still)
    assert urteil(eingeladen, "fallzahl") == OFFEN                                            # nur "600 students were invited"
    e = lauf(ohne.replace("A total of 600 students were invited. The final sample comprised 500 students.", ""), sample_size=still)
    assert not e["befunde"]["sample_size"]
    assert e["fehlend"] == [] and e["enthaltungen"] == ["sample_size"] and e["teile"]["sample_size"] == OFFEN
    assert lauf(sample_size={"status": "not_reported", "value": None})["teile"]["sample_size"] == NEIN      # steht an der Tabelle


def test_gefunden_ohne_wert_oder_beleg():
    assert lauf(sample_size__value=None)["teile"]["sample_size"] == OFFEN
    assert lauf(sample_size__evidence=None)["teile"]["sample_size"] == OFFEN


# --- mehrere unterschiedliche Fallzahlen

def test_fallzahl_des_ergebnisses_geht_vor():
    x, text = XML.replace("(N = 500)", "(N = 480)"), {"paragraph": "P2", "quote": "The final sample comprised 500 students"}
    assert urteil(lauf(x, sample_size__evidence=text), "n_fuer_ergebnis") == NEIN
    assert urteil(lauf(XML.replace("(N = 500)", "(N = 500, men N = 200)")), "n_fuer_ergebnis") == OFFEN


def test_gesamtstichprobe_wird_nicht_zur_fallzahl_des_ergebnisses():
    e = lauf(XML.replace(" (N = 500)", ""), sample_size__basis="whole_sample", sample_size__evidence={"paragraph": "P2", "quote": "The final sample comprised 500 students"})
    assert urteil(e, "n_fuer_ergebnis") == OFFEN and e["ergebnis"] == OFFEN


def test_fallzahl_steht_nicht_im_eigenen_zitat():
    assert urteil(lauf(sample_size__value=507), "fallzahl") == NEIN


# --- umgekehrte und nicht dokumentierte Skalen

UMPOLUNG = "The PSQI scores were reversed so that high values mean good sleep."


def test_umpolung_und_urspruengliche_richtung_getrennt():
    x = XML.replace("EXTRA", UMPOLUNG)
    e = lauf(x, scales__variable_b__reversal={"status": "found", "evidence": {"paragraph": "P5", "quote": UMPOLUNG}})
    assert urteil(e, "richtung") == urteil(e, "umpolung", teil="scales.variable_b") == JA
    assert urteil(e, "umpolung", teil="scales.variable_a") == OFFEN                # gilt nur der PSQI-Skala, fuer die andere unklar
    assert e["richtung_im_ergebnis"]["variable_b"] == "higher_is_better"
    uebersehen = lauf(x)
    assert urteil(uebersehen, "umpolung", teil="scales.variable_b") == NEIN and uebersehen["richtung_im_ergebnis"]["variable_b"] is None


def test_umpolung_ohne_grundlage():
    e = lauf(scales__variable_b__reversal={"status": "found", "evidence": {"paragraph": "P4", "quote": "Higher PSQI scores indicate poorer sleep quality."}})
    assert urteil(e, "umpolung", teil="scales.variable_b") == NEIN and e["richtung_im_ergebnis"]["variable_b"] is None
    assert urteil(lauf(XML.replace("EXTRA", "Items 2 and 3 were reverse scored.")), "umpolung") == OFFEN


def test_vorzeichen_aendert_nichts_an_der_skala():
    plus = lauf(XML.replace("−0.36", "0.36"), correlation__coefficient="0.36")
    assert plus["ergebnis"] == JA and all(plus["befunde"][t] == lauf()["befunde"][t] for t in ("scales.variable_a", "scales.variable_b"))


def test_gedrehte_richtung():
    assert urteil(lauf(scales__variable_b__original_direction__value="higher_is_better"), "richtung") == NEIN


def test_nicht_dokumentierte_richtung():
    nur_grenze = XML.replace("Higher PSQI scores indicate poorer sleep quality.", "A PSQI score above 5 indicates poor sleep quality.")
    still = {"status": "not_reported", "value": None, "evidence": None}
    e = lauf(nur_grenze, scales__variable_b__original_direction=still)
    assert e["fehlend"] == [] and e["teile"]["scales.variable_b"] == OFFEN and e["richtung_im_ergebnis"]["variable_b"] is None
    geraten = lauf(nur_grenze, scales__variable_b__original_direction__evidence={"paragraph": "P4", "quote": "A PSQI score above 5 indicates poor sleep quality."})
    assert urteil(geraten, "richtung", teil="scales.variable_b") == OFFEN
    assert urteil(lauf(scales__variable_b__original_direction=still), "richtung", teil="scales.variable_b") == NEIN      # steht doch im Text


# --- mehrere Messzeitpunkte

WELLEN = XML.replace("<td>Sleep quality</td>", "<td>T1 Sleep quality</td>").replace("<th>Smartphone addiction</th>", "<th>T1 Smartphone addiction</th>")


def wellen(xml=WELLEN, welle="", **k):
    return lauf(xml, welle, correlation__location__row_label="T1 Sleep quality", correlation__location__column_label="T1 Smartphone addiction", **k)


def test_messzeitpunkte():
    t1, t2 = {"status": "found", "label": "T1"}, {"status": "found", "label": "T2"}
    assert urteil(wellen(measurement_time=t1), "messzeitpunkt") == JA
    assert urteil(wellen(measurement_time=t2), "messzeitpunkt") == NEIN
    assert urteil(wellen(measurement_time=t1, welle="T2"), "messzeitpunkt") == NEIN
    assert urteil(wellen(), "messzeitpunkt") == OFFEN                                          # "single", obwohl T1 gedruckt ist
    assert urteil(wellen(WELLEN.replace("<th>T1 ", "<th>T2 "), measurement_time=t1), "messzeitpunkt") == NEIN


def test_ohne_vorgabe_gilt_die_erste_messung():
    spaeter = WELLEN.replace("T1 ", "T2 ")
    ort = {"table": "T1", "row": 3, "column": 2, "row_label": "T2 Sleep quality", "column_label": "T2 Smartphone addiction"}
    t2 = {"correlation__location": ort, "measurement_time": {"status": "found", "label": "T2"}}
    assert urteil(lauf(spaeter, **t2), "messzeitpunkt") == OFFEN
    assert urteil(lauf(spaeter, "T2", **t2), "messzeitpunkt") == JA
    assert "use the first wave" in lader.anweisung()


def test_mehrere_werte_in_einem_feld_werden_nicht_gewaehlt():
    assert urteil(lauf(correlation__coefficient="-0.36, -0.12"), "wert") == OFFEN


def test_laengsschnitt_in_der_zusammenfassung():
    assert urteil(lauf(XML.replace("ABSTRACT", "This was a three-wave study.")), "messzeitpunkt") == OFFEN
    assert urteil(lauf(XML.replace("ABSTRACT", "Future longitudinal studies are needed.")), "messzeitpunkt") == JA


def test_unklar_ist_vollstaendig_aber_offen():
    e = lauf(correlation={"status": "unclear", "coefficient": None, "reason": "T1 -0.14, T2 -0.13"}, measurement_time={"status": "unclear"})
    assert e["fehlend"] == [] and e["teile"]["correlation"] == OFFEN and e["ergebnis"] == OFFEN


# --- Anfuehrungszeichen und Formatierung

@pytest.mark.parametrize("zitat", ["Pearson's correlation was used", "Pearson’s  correlation was used", "...Pearson's correlation was used...",
                                   "Pearson`s correlation was used for all \"continuous\" associations."])
def test_harmlose_schreibunterschiede(zitat):
    e = lauf(correlation__type_evidence={"paragraph": "P5", "quote": zitat})
    assert urteil(e, "korrelationsart", "zitat") == urteil(e, "korrelationsart") == JA


@pytest.mark.parametrize("quelle, zitat, soll", [
    ("r = − 0.36, p < .001", "r = -0.36, p<.001", True), ("r = −0.36", "0.36", False), ("r = 0.365", "0.36", False), ("n = 1500", "n = 150", False),
    ("not significant (r = 0.36)", "significant (r = 0.36)", True), ("scores were reversed", "scores were not reversed", False),
    ("A was used. Then B was used.", "A was used ... B was used", False), ("sleep", "sle", False)])
def test_zahlen_vorzeichen_und_woerter_bleiben_streng(quelle, zitat, soll):
    assert pruefung.enthaelt(quelle, zitat) is soll


def test_zitat_vorhanden_heisst_nicht_inhalt_richtig():
    e = lauf(correlation__type_evidence={"paragraph": "P2", "quote": "The final sample comprised 500 students"})
    assert urteil(e, "korrelationsart", "zitat") == JA and urteil(e, "korrelationsart") == OFFEN and e["teile"]["correlation"] == OFFEN


def test_erfundenes_zitat_bestaetigt_nichts():
    e = lauf(correlation__type_evidence={"paragraph": "P5", "quote": "Pearson correlations were computed"})
    assert e["zitatfehler"] == ["korrelationsart"] and e["teile"]["correlation"] == OFFEN


# --- falsche Tabellenzellen

@pytest.mark.parametrize("ort, soll", [({"row": 4}, NEIN), ({"column": 3}, NEIN), ({"row": 2, "column": 3}, NEIN), ({"row": 1}, NEIN), ({"row": 99}, NEIN), ({"table": "T9"}, NEIN), ({"row": None}, OFFEN)])
def test_falsche_zellen(ort, soll):
    assert urteil(lauf(correlation__location={**GUT["correlation"]["location"], **ort}), "wert") == soll


def test_spiegelzelle_wird_gemeldet_und_nicht_korrigiert():
    e = lauf(correlation__location={"table": "T1", "row": 2, "column": 3, "row_label": "Smartphone addiction", "column_label": "Sleep quality"})
    b = next(b for b in e["befunde"]["correlation"] if b["pruefung"] == "wert")
    assert b["ergebnis"] == NEIN and "gespiegelten" in b["grund"]


def test_name_und_paar_bleiben_streng():
    nachbar = {"table": "T1", "row": 4, "column": 2, "row_label": "Sleep quality", "column_label": "Smartphone addiction"}
    assert urteil(lauf(correlation__coefficient="0.21", correlation__location=nachbar), "beschriftung") == NEIN
    ehrlich = lauf(correlation__coefficient="0.21", correlation__location={**nachbar, "row_label": "Stress"})
    assert urteil(ehrlich, "beschriftung") == JA and urteil(ehrlich, "variablenpaar") == OFFEN and ehrlich["ergebnis"] != JA


def test_fussnotenziffer_nur_wenn_alle_zeilen_sie_tragen():
    alle = XML.replace("<td>Smartphone addiction<", "<td>Smartphone addiction 3<").replace("<td>Sleep quality<", "<td>Sleep quality 3<").replace("<td>Stress<", "<td>Stress 3<")
    assert urteil(lauf(alle), "beschriftung") == JA
    assert urteil(lauf(XML.replace("<td>Sleep quality<", "<td>Sleep quality 3<")), "beschriftung") == NEIN


def test_leere_erste_spalte():
    x = XML.replace("<th>Variable</th>", '<th colspan="2">Variable</th>')
    for n, name in enumerate(("Smartphone addiction", "Sleep quality", "Stress"), 1):
        x = x.replace(f"<td>{name}</td>", f"<td></td><td>{n}.{name}</td>")
    ort = {"table": "T1", "row": 3, "column": 3, "row_label": "2.Sleep quality", "column_label": "Smartphone addiction"}
    e = lauf(x, correlation__location=ort)
    assert urteil(e, "wert") == urteil(e, "beschriftung") == urteil(e, "variablenpaar") == JA


# --- widerspruechliche Angaben

def test_widersprueche_werden_gemeldet():
    x = XML.replace("MEHRN", "Later, 553 questionnaires were analysed.")
    zwei = [{"value": 553, "role": "contradicting", "evidence": {"paragraph": "P2", "quote": "553 questionnaires were analysed"}}]
    assert urteil(lauf(x, sample_size__other_numbers=zwei), "n_widerspruch") == NEIN
    assert urteil(lauf(sample_size__other_numbers=zwei), "n_widerspruch") == OFFEN
    assert urteil(lauf(XML.replace("MEHRN", "The final sample size was 553.")), "n_widerspruch") == OFFEN
    assert urteil(lauf(correlation__status="not_reported"), "antwort") == NEIN
    assert urteil(lauf(correlation__type="Spearman"), "korrelationsart") == NEIN


@pytest.mark.parametrize("antwort", ["", "[]", "{", "{}", '{"correlation": 3, "scales": [], "sample_size": "x"}', '{"correlation": {"status": "found", "coefficient": ["0.1"], "location": {"table": ["T1"]}}}',
                                     '{"sample_size": {"status": "found", "value": 500, "other_numbers": 7, "evidence": "P2"}, "scales": {"variable_a": 1}}'])
def test_kaputte_antworten(antwort):
    e = pruefung.pruefe(dokument.lade(XML), antwort, *PAAR)
    assert e["ergebnis"] != JA and e["fehlend"] and e["freigabe"] == "offen"


# --- Lader, Archiv, Version 1

def test_standard_aus():
    d, bisher = dokument.lade(XML), [{"role": "user", "content": "alt"}]
    assert lader.Einstellung().aktiv is False and lader.nachrichten(bisher, d, *PAAR) is bisher
    an = lader.Einstellung(aktiv=True)
    neu = lader.nachrichten(bisher, d, *PAAR, "T1", an)
    assert neu[0]["content"] == lader.anweisung() and "measurement time: T1" in neu[1]["content"] and bisher == [{"role": "user", "content": "alt"}]
    with pytest.raises(ValueError):
        lader.nachrichten(bisher, d, "", "sleep", einstellung=an)


def test_anweisung_nennt_alle_pflichtaufgaben_und_die_enthaltung():
    t = lader.anweisung()
    for wort in ("correlation", "measurement_time", "sample_size", "original_direction", "reversal", "not_reported", "unclear", "not_applicable"):
        assert f'"{wort}"' in t or f"{wort}:" in t, wort


def test_version_1_unveraendert():
    soll = json.loads((WURZEL / "analysis/extraktion_v2_20261220/v1_eingefroren.json").read_text(encoding="utf-8"))
    assert len(soll) == 8
    for name, h in soll.items():
        assert hashlib.sha256((PAKET / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == h, name


def test_nirgends_angeschlossen_und_ohne_netz():
    for p in (WURZEL / "research_agent").rglob("*.py"):
        if PAKET / "v2" not in p.parents and "tests" not in p.parts:
            assert "extraktion_skills.v2" not in p.read_text(encoding="utf-8", errors="replace"), p
    erlaubt = {"__future__", "dataclasses", "hashlib", "json", "pathlib", "re", "typing"}
    for p in (PAKET / "v2").glob("*.py"):
        for k in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module] if isinstance(k, ast.ImportFrom) else []
            assert all(n in erlaubt or n.startswith("research_agent.meta.extraktion_skills") for n in namen), (p.name, namen)


def test_archiv(tmp_path):
    antwort = json.dumps(GUT, ensure_ascii=False)
    e = pruefung.ablegen(tmp_path / "a", XML.encode("utf-8"), [{"role": "user", "content": "x"}], antwort, *PAAR)
    assert (tmp_path / "a/original.xml").read_bytes() == XML.encode("utf-8") and (tmp_path / "a/modellantwort.txt").read_bytes() == antwort.encode("utf-8")
    assert json.loads((tmp_path / "a/codepruefung.json").read_text(encoding="utf-8")) == e
    with pytest.raises(FileExistsError):
        pruefung.ablegen(tmp_path / "a", XML.encode("utf-8"), [], antwort, *PAAR)
