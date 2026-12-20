"""Extraktions-Skills v1: Lader (Standard aus) und unabhaengige Codepruefung. Ohne Netz, ohne Modell."""
import ast
import copy
import hashlib
import json
from pathlib import Path

import pytest

from research_agent.meta.extraktion_skills import archiv, dokument, lader, pruefung
from research_agent.meta.extraktion_skills.pruefung import JA, NEIN, OFFEN

WURZEL = Path(__file__).resolve().parents[2]
PAAR = ("smartphone addiction", "sleep quality")

XML = """<article><front><article-meta><title-group><article-title>Phones and sleep</article-title></title-group>
<abstract><p>We studied students.</p></abstract></article-meta></front><body>
<sec><title>Methods</title>
<p>A total of 600 questionnaires were distributed. 550 students returned the form. The final sample comprised 500 students.</p>
<p>Smartphone addiction was measured with the Smartphone Addiction Scale (SAS). Higher SAS scores indicate greater addiction. The SAS ranges from 10 to 60.</p>
<p>Sleep quality was measured with the Pittsburgh Sleep Quality Index (PSQI). Higher PSQI scores indicate poorer sleep quality. The PSQI ranges from 0 to 21.</p>
<p>Pearson correlation was used for all associations. EXTRA</p>
</sec></body><floats-group>
<table-wrap><label>Table 1</label><caption><p>Pearson correlations (N = 500)</p></caption><table><thead>
<tr><th rowspan="2">Variable</th><th colspan="2">Descriptives</th><th colspan="3">Correlations</th></tr>
<tr><th>M</th><th>SD</th><th>Smartphone addiction</th><th>Sleep quality</th><th>Stress</th></tr></thead><tbody>
<tr><td>Smartphone addiction</td><td>31.2</td><td>8.7</td><td>1</td><td></td><td></td></tr>
<tr><td>Sleep quality</td><td>7.8</td><td>3.3</td><td>0.36**</td><td>1</td><td></td></tr>
<tr><td>Stress</td><td>15.1</td><td>4.0</td><td>-0.21*</td><td>0.44**</td><td>1</td></tr></tbody></table></table-wrap>
MORE</floats-group></article>"""


def skala(var, kurz, p, richtung, satz, bereich):
    return {"variable": var, "instrument": kurz, "subscale": "total", "instrument_evidence": {"paragraph": p, "quote": f"({kurz})"},
            "printed_direction": richtung, "direction_evidence": {"paragraph": p, "quote": satz}, "reversal": "none_reported",
            "reversal_evidence": None, "used_direction": richtung, "range": {**bereich, "paragraph": p}}


GUT = {
    "correlation": {"status": "found", "coefficient": "0.36", "variable_a": PAAR[0], "variable_b": PAAR[1], "wave": "",
                    "location": {"table": "T1", "row": 4, "column": 4, "row_label": "Sleep quality", "column_label": "Smartphone addiction"},
                    "type": "Pearson", "type_evidence": {"paragraph": "P5", "quote": "Pearson correlation was used"}},
    "sample_size": {"recruited": {"value": 600, "paragraph": "P2", "quote": "A total of 600 questionnaires were distributed"},
                    "completed": {"value": 550, "paragraph": "P2", "quote": "550 students returned the form"},
                    "analysed": {"value": 500, "paragraph": "P2", "quote": "The final sample comprised 500 students"},
                    "for_result": {"value": 500, "table": "T1", "quote": "Pearson correlations (N = 500)"}, "conflicts": []},
    "scales": [skala("variable_a", "SAS", "P3", "higher_is_more", "Higher SAS scores indicate greater addiction.", {"min": 10, "max": 60, "quote": "ranges from 10 to 60"}),
               skala("variable_b", "PSQI", "P4", "higher_is_worse", "Higher PSQI scores indicate poorer sleep quality.", {"min": 0, "max": 21, "quote": "ranges from 0 to 21"})]}


def urteil(xml=XML, paar=PAAR, **aenderung):
    """Ergebnis je Pruefung; Pfade in der Form correlation__location__row=3."""
    a = copy.deepcopy(GUT)
    for pfad, wert in aenderung.items():
        ziel, (*weg, letzte) = a, pfad.split("__")
        for w in weg:
            ziel = ziel[int(w) if w.isdigit() else w]
        ziel[letzte] = wert
    e = pruefung.pruefe(dokument.lade(xml), json.dumps(a), *paar)
    aus = {}
    for t in e["befunde"].values():
        for b in t:
            aus.setdefault(b["pruefung"], []).append(b["ergebnis"])
    return e, {k: pruefung.gesamt([{"ergebnis": x} for x in v]) for k, v in aus.items()}


def test_vollstaendig_belegte_behauptung_wird_bestaetigt_aber_nie_freigegeben():
    e, u = urteil()
    assert set(u.values()) == {JA}, u
    assert e["ergebnis"] == JA and e["freigabe"] == "offen"


# 1 verschachtelte Tabellenkoepfe

def test_verschachtelter_kopf_wird_ganz_gelesen():
    t = dokument.lade(XML).tabellen["T1"]
    assert t.kopfzeilen == 2 and t.spaltenkopf(4) == ["Correlations", "Smartphone addiction"] and t.spaltenkopf(3) == ["Descriptives", "SD"]
    assert urteil(correlation__location__column_label="Correlations Smartphone addiction")[1]["beschriftung"] == JA


def test_zweite_kopfebene_im_datenteil():
    x = XML.replace("</tr></thead><tbody>", "</tr></thead><tbody><tr><td></td><td>raw</td><td>raw</td><td>r</td><td>r</td><td>r</td></tr>")
    assert dokument.lade(x).tabellen["T1"].kopfzeilen == 3


def test_nummerierte_spalten():
    x = XML.replace("<th>Smartphone addiction</th><th>Sleep quality</th><th>Stress</th>", "<th>1</th><th>2</th><th>3</th>")
    x = x.replace("<td>Smartphone", "<td>1. Smartphone").replace("<td>Sleep", "<td>2. Sleep").replace("<td>Stress", "<td>3. Stress")
    u = urteil(x, correlation__location__column_label="1")[1]
    assert u["beschriftung"] == u["variablenpaar"] == JA
    assert urteil(x.replace("<td>3. Stress", "<td>1. Stress"), correlation__location__column_label="1")[1]["beschriftung"] == OFFEN


# 2 vertauschte Zeilen und Spalten

def test_vertauschte_zeile_und_spalte():
    assert urteil(correlation__location={"table": "T1", "row": 3, "column": 5, "row_label": "Sleep quality", "column_label": "Smartphone addiction"})[1]["wert"] == NEIN


def test_richtiger_name_falsche_zelle_und_falsches_paar():
    assert urteil(correlation__coefficient="0.44", correlation__location__row=5, correlation__location__column=5)[1]["beschriftung"] == NEIN
    ehrlich = {"table": "T1", "row": 5, "column": 5, "row_label": "Stress", "column_label": "Sleep quality"}
    u = urteil(correlation__coefficient="0.44", correlation__location=ehrlich)[1]
    assert u["wert"] == u["beschriftung"] == JA and u["variablenpaar"] == OFFEN


def test_modell_kann_die_gesuchten_variablen_nicht_umbenennen():
    ort = {"table": "T1", "row": 5, "column": 5, "row_label": "Stress", "column_label": "Sleep quality"}
    u = urteil(correlation__coefficient="0.44", correlation__location=ort, correlation__variable_a="stress")[1]
    assert u["auftrag"] == NEIN and u["variablenpaar"] == OFFEN


@pytest.mark.parametrize("wert, soll", [("0.36", JA), (".36**", JA), ("-0.36", NEIN), ("0.4", NEIN), ("0.35", NEIN), ("1.36", NEIN), (None, OFFEN)])
def test_wert_und_vorzeichen_exakt(wert, soll):
    assert urteil(correlation__coefficient=wert)[1]["wert"] == soll


def test_zwei_passende_zeilen_sind_mehrdeutig():
    assert urteil(XML.replace("<td>Stress</td>", "<td>Sleep quality (component)</td>"))[1]["variablenpaar"] == OFFEN


def test_messzeitpunkte():
    x = XML.replace("<td>Sleep quality</td>", "<td>T2 Sleep quality</td>").replace("<th>Smartphone addiction</th>", "<th>T1 Smartphone addiction</th>")
    assert urteil(x)[1]["messzeitpunkt"] == NEIN


def test_korrelationsart():
    assert urteil(correlation__type="Spearman")[1]["korrelationsart"] == NEIN
    assert urteil(correlation__type="not_reported")[1]["korrelationsart"] == OFFEN
    beide = XML.replace("Pearson correlations (N", "Correlations (N").replace("EXTRA", "Spearman correlation was used for skewed data.")
    assert urteil(beide)[1]["korrelationsart"] == OFFEN


# 3 mehrere Stichprobengroessen

def test_fallzahlrollen_getrennt():
    assert urteil(sample_size__analysed={"value": 550, "paragraph": "P2", "quote": "550 students returned the form"})[1]["n_analysed"] == OFFEN
    assert urteil(sample_size__completed__value=650)[1]["n_completed"] == NEIN
    assert urteil(sample_size__recruited={"value": 500, "paragraph": "P2", "quote": "The final sample comprised 500 students"})[1]["n_reihenfolge"] == NEIN


def test_n_des_ergebnisses_kommt_von_der_tabelle():
    u = urteil(XML.replace("(N = 500)", "(N = 480)"), sample_size__for_result={"value": 500, "paragraph": "P2", "quote": "The final sample comprised 500 students"})[1]
    assert u["n_fuer_ergebnis"] == u["n_widerspruch"] == NEIN
    assert urteil(XML.replace("(N = 500)", "(N = 500; men n = 200)"))[1]["n_fuer_ergebnis"] == OFFEN


def test_ausgewertete_stichprobe_ersetzt_kein_fehlendes_n():
    e, u = urteil(XML.replace(" (N = 500)", ""), sample_size__for_result=None)
    assert u["n_fuer_ergebnis"] == OFFEN and e["ergebnis"] == OFFEN


# 4 widerspruechliche Mittelwerte

def test_unmoegliche_kennwerte():
    assert urteil(XML.replace("<td>7.8</td>", "<td>27.8</td>"))[1]["kennwerte:variable_b"] == NEIN
    assert urteil(XML.replace("<td>3.3</td>", "<td>13.3</td>"))[1]["kennwerte:variable_b"] == NEIN
    assert pruefung.kennwerte(2.5, 0.5, 10, 60)[0] == OFFEN


def _gruppentabelle(nr, werte):
    zellen = "".join(f"<td>{w}</td>" for w in werte)
    return (f"<table-wrap><label>Table {nr}</label><table><thead><tr><th>Variable</th><th>Total (n = 500)</th><th>Men (n = 200)</th><th>Women (n = 300)</th></tr></thead>"
            f"<tbody><tr><td>Sleep quality, mean ± SD</td>{zellen}</tr></tbody></table></table-wrap>")


def test_mittelwerte_innerhalb_und_zwischen_tabellen():
    gut = ["7.8 ± 3.3", "7.5 ± 3.2", "8.0 ± 3.4"]
    assert "mittelwerte" not in urteil(XML.replace("MORE", _gruppentabelle(2, gut) + _gruppentabelle(3, gut)))[1]
    assert urteil(XML.replace("MORE", _gruppentabelle(2, ["9.8 ± 3.3"] + gut[1:])))[1]["mittelwerte"] == NEIN
    assert urteil(XML.replace("MORE", _gruppentabelle(2, gut) + _gruppentabelle(3, ["7.8 ± 3.3", "7.1 ± 3.2", "8.3 ± 3.4"])))[1]["mittelwerte"] == NEIN


def test_andere_stichprobe_ist_kein_widerspruch():
    a, b = _gruppentabelle(2, ["7.8 ± 3.3", "7.5 ± 3.2", "8.0 ± 3.4"]), _gruppentabelle(3, ["7.2 ± 3.3", "7.1 ± 3.2", "7.3 ± 3.4"])
    b = b.replace("500", "480").replace("200", "190").replace("300", "290")
    assert urteil(XML.replace("MORE", a + b))[1]["mittelwerte"] == OFFEN
    ohne_summe = _gruppentabelle(2, ["9.8 ± 3.3", "7.5 ± 3.2", "8.0 ± 3.4"]).replace("300", "250")
    assert urteil(XML.replace("MORE", ohne_summe))[1]["mittelwerte"] == OFFEN


# 5 umgekehrt gepolte Skalen

@pytest.mark.parametrize("satz, soll", [
    ("Higher scores indicate poorer sleep quality.", "higher_is_worse"), ("Lower scores indicate better sleep.", "higher_is_worse"),
    ("Higher scores reflect better sleep quality.", "higher_is_better"), ("Higher scores indicate greater addiction.", "higher_is_more"),
    ("A score above 5 indicates poor sleep quality.", None), ("Scores were summed.", None),
    ("Higher scores indicate better sleep, and higher scores indicate poorer sleep.", None)])
def test_richtung_aus_dem_wortlaut(satz, soll):
    assert pruefung.richtung(satz) == soll


def test_gedrehte_richtung_und_unbelegte_umpolung():
    assert urteil(scales__1__printed_direction="higher_is_better")[1]["richtung:variable_b"] == NEIN
    u = urteil(scales__1__reversal="by_authors", scales__1__used_direction="higher_is_better")[1]
    assert u["umpolung:variable_b"] == NEIN
    andere = XML.replace("EXTRA", "The stress scores were reversed.")
    assert urteil(andere, scales__1__reversal="by_authors")[1]["umpolung:variable_b"] == OFFEN


def test_umpolung_im_text():
    satz = "The PSQI scores were reversed so that high values mean good sleep."
    x = XML.replace("EXTRA", satz)
    assert urteil(x)[1]["umpolung:variable_b"] == NEIN
    beleg = {"scales__1__reversal": "by_authors", "scales__1__reversal_evidence": {"paragraph": "P5", "quote": satz}}
    u = urteil(x, scales__1__used_direction="higher_is_better", **beleg)[1]
    assert u["umpolung:variable_b"] == u["verwendete_richtung:variable_b"] == JA
    assert urteil(x, **beleg)[1]["verwendete_richtung:variable_b"] == NEIN


def test_umpolung_einzelner_fragen_ist_keine_umpolung_der_skala():
    assert urteil(XML.replace("EXTRA", "Items 2 and 3 were reverse scored."))[1]["umpolung:variable_b"] == OFFEN


def test_vorzeichen_hat_keinen_einfluss_auf_die_polung():
    x = XML.replace("0.36**", "-0.36**")
    a, b = urteil()[0]["befunde"]["scales"], urteil(x, correlation__coefficient="-0.36")[0]["befunde"]["scales"]
    assert a == b


# 6 fehlende Angaben

@pytest.mark.parametrize("antwort", ["", "keine Ahnung", "[]", "{", "{}", '{"correlation": null, "sample_size": [], "scales": "x"}',
                                     '{"correlation": {"status": "not_reported"}}', '{"correlation": {"status": "found", "coefficient": "0.36", "location": 5}}'])
def test_fehlende_angaben_werden_nie_bestaetigt(antwort):
    e = pruefung.pruefe(dokument.lade(XML), antwort, *PAAR)
    assert e["ergebnis"] != JA and e["freigabe"] == "offen"


@pytest.mark.parametrize("teil", ["correlation", "sample_size", "scales"])
def test_jeder_fehlende_teil_verhindert_die_bestaetigung(teil):
    assert urteil(**{teil: None})[0]["ergebnis"] != JA


def test_gesamturteil():
    b = lambda *e: pruefung.gesamt([{"ergebnis": x} for x in e])
    assert (b(), b(JA, OFFEN), b(JA, OFFEN, NEIN), b(JA, JA)) == (OFFEN, OFFEN, NEIN, JA)


# 7 unklare Fundstellen

def test_unklare_fundstellen():
    assert urteil(correlation__location=None)[1]["wert"] == OFFEN
    assert urteil(correlation__location__row=None)[1]["wert"] == OFFEN
    assert urteil(correlation__location__table="T9")[1]["wert"] == NEIN
    assert urteil(correlation__location__row=99)[1]["wert"] == NEIN
    assert urteil(sample_size__analysed__paragraph="P3")[1]["n_analysed"] == NEIN
    assert urteil(sample_size__analysed__quote="The final sample was 500")[1]["n_analysed"] == NEIN


def test_wert_im_fliesstext():
    satz = "Smartphone addiction correlated with sleep quality (r = 0.36, p = 0.01)."
    u = urteil(XML.replace("EXTRA", satz), correlation__location={"paragraph": "P5", "quote": satz})[1]
    assert u["wert"] == u["variablenpaar"] == JA
    zwei = "Smartphone addiction correlated with sleep quality and stress (r = 0.36 and r = 0.21, respectively)."
    assert urteil(XML.replace("EXTRA", zwei), correlation__location={"paragraph": "P5", "quote": zwei})[1]["variablenpaar"] == OFFEN


# Lader

def test_lader_ist_standardmaessig_aus():
    d, bisher = dokument.lade(XML), [{"role": "user", "content": "alt"}]
    vorher = json.dumps(bisher)
    assert lader.Einstellung().aktiv is False and lader.waehle("correlation", d) == []
    assert lader.nachrichten(bisher, "correlation", d, *PAAR) is bisher and json.dumps(bisher) == vorher


def test_bisherige_prompts_byteidentisch():
    extraction = pytest.importorskip("research_agent.meta.extraction")
    soll = json.loads((WURZEL / "analysis/extraktion_skills_20261220/prompt_vorher.json").read_text(encoding="utf-8"))
    ziel, d = {"outcomes": [{"label": "Sleep quality", "aliases": ["PSQI"], "direction": "higher = worse"}]}, dokument.lade(XML)
    ist = {}
    for f in ("first", "second", "third"):
        for o in ("effect_first", "precision_first"):
            for n, t in (("ohne", None), ("mit", ziel)):
                m = extraction.EffectExtractor(None, None)._messages("Sample text. r = 0.36.", "smartphone addiction and sleep", None, o, t, f)
                m = lader.nachrichten(m, "correlation", d, *PAAR)
                ist[f"{f}/{o}/{n}"] = hashlib.sha256(json.dumps(m, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    assert ist == soll


def test_eingeschaltet_nur_passende_skills():
    d, an = dokument.lade(XML), lader.Einstellung(aktiv=True)
    assert {s.name for s in lader.waehle("correlation", d, an)} == {"correlation_table", "sample_size", "scale_direction"}
    assert "correlation_table" not in {s.name for s in lader.waehle("group_comparison", d, an)}
    nur = lader.nachrichten([], "correlation", d, *PAAR, lader.Einstellung(True, ("sample_size",)))
    assert '"sample_size"' in nur[0]["content"] and '"scales"' not in nur[0]["content"]
    with pytest.raises(ValueError):
        lader.waehle("correlation", d, lader.Einstellung(True, ("gibt_es_nicht",)))


def test_nichts_im_programm_benutzt_die_skills_und_kein_netz():
    paket = WURZEL / "research_agent/meta/extraktion_skills"
    for p in (WURZEL / "research_agent").rglob("*.py"):
        if paket not in p.parents and "tests" not in p.parts:
            assert "extraktion_skills" not in p.read_text(encoding="utf-8", errors="replace"), p
    erlaubt = {"__future__", "dataclasses", "decimal", "functools", "hashlib", "json", "math", "pathlib", "re", "typing",
               "research_agent.meta.extraktion_skills.dokument", "research_agent.meta.extraktion_skills.pruefung", "xml.etree.ElementTree"}
    for p in paket.glob("*.py"):
        for k in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module] if isinstance(k, ast.ImportFrom) else []
            assert set(namen) <= erlaubt, (p.name, namen)


# Archiv

def test_archiv_trennt_antwort_und_pruefung(tmp_path):
    antwort = "Hier ist es:\r\n" + json.dumps(GUT) + "\n"
    e = archiv.ablegen(tmp_path / "a", XML.encode(), [{"role": "user", "content": "x"}], antwort, *PAAR, lader.alle())
    assert e["ergebnis"] == JA and (tmp_path / "a/original.xml").read_bytes() == XML.encode()
    assert (tmp_path / "a/modellantwort.txt").read_bytes() == antwort.encode()
    assert "freigabe" not in antwort and json.loads((tmp_path / "a/codepruefung.json").read_text(encoding="utf-8")) == e
    assert archiv.unveraendert(tmp_path / "a")
    with pytest.raises(FileExistsError):
        archiv.ablegen(tmp_path / "a", XML.encode(), [], antwort, *PAAR)
    (tmp_path / "a/modellantwort.txt").write_text("anders", encoding="utf-8")
    assert not archiv.unveraendert(tmp_path / "a")
