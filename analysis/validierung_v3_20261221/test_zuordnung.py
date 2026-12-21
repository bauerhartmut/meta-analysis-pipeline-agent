"""Zuordnung, Zeilenfilter und Vorrang an erfundenen Angaben. Ohne Netz und ohne die echten Dateien."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import datensaetze as ds
import holen
import waehle

LIT = """<a><ref><surname>Mül­ler</surname><year>2012</year><article-title>Tea and speed</article-title><pub-id pub-id-type="pmid">1</pub-id></ref>
<ref><mixed-citation>Smith J., Doe K. (2015). Running. <ext-link xmlns:x="u" x:href="title=Running far&amp;author=J. Smith&amp;publication_year=2015&amp;"/></mixed-citation></ref>
<ref><surname>Lee</surname><year>2010a</year></ref><ref><surname>Lee</surname><year>2010b</year></ref></a>"""


def test_literatur():
    l = holen.literatur(LIT.replace("­", ""))
    assert l["muller|2012"][0]["pmid"] == "1" and l["smith|2015"][0]["titel"] == "Running far" and len(l["lee|2010"]) == 2


def test_jede_metaanalyse_hat_genau_eine_entscheidung():
    assert not {s["meta"] for s in ds.SAETZE.values()} & set(ds.ABGELEHNT) and all(ds.ABGELEHNT.values())


def test_a_wird_von_seinem_muster_erkannt_und_ist_kein_teilmass():
    import re
    for n, s in ds.SAETZE.items():
        assert re.search(s["muster"], s["a"]), n
        assert not re.search(s["teil"], s["a"]), n


def test_zitat_titel():
    assert ds.zitat_titel("Berger, J., & Menon, G. (2014). When it rains. Journal, 1, 2.") == "When it rains"


def test_filter_medien():
    z = {"title": "Tea time", "ri": "0.31", "ni": "50", "contact": "", "description": "correlation between social media use and depression."}
    s = ds.SAETZE["medien"]
    assert len(ds.zeilen("medien", s, [z])) == 1
    for anders in ({"contact": "coefficient provided upon request"}, {"description": "time on instagram"}, {"ri": "1.2"}, {"ri": "NA"}):
        assert not ds.zeilen("medien", s, [{**z, **anders}])


def test_vorrang():
    f = [{"gruppe": g, "effect_id": g} for g in ("F", "K2", "O", "K1")]
    assert waehle.beste(f)["gruppe"] == "K1" and waehle.beste(f[:3])["gruppe"] == "K2" and waehle.beste([f[0], f[2]])["gruppe"] == "O"


def test_k2_ohne_bestandene_gegenprobe_verdraengt_nichts():
    f = lambda p, g: {"pmcid": p, "datensatz": "x", "gruppe": g, "effect_id": p + g}
    je = {f"PMC{i}": [f(f"PMC{i}", "K2")] for i in range(20)} | {f"PMC{i}": [f(f"PMC{i}", "K1")] for i in range(100, 103)} | {"PMC7": [f("PMC7", "K2"), f("PMC7", "F")]}
    _, satz, u = waehle.stelle_zusammen(je, {"k1": [0, 100], "k2": [10, 100]})
    assert not u["k2_gilt"] and u["anzahl"] == {"K1": 3, "F": 1} and len(satz) == 4
    assert waehle.stelle_zusammen(je, {"k1": [0, 100], "k2": [0, 100]})[2]["anzahl"].get("K2", 0) > 0


def test_verlagslinks_und_zeichen_vor_dem_namen():
    l = holen.literatur("""<a><ref><surname>*Alten\u2010Stein</surname><year>2018</year></ref>
<ref><mixed-citation>Doe K. (2019). Tea.<ext-link ext-link-type="doi" xmlns:x="u" x:href="10.1/a"/><ext-link ext-link-type="pmid" xmlns:x="u" x:href="77"/><ext-link ext-link-type="google-scholar" xmlns:x="u" x:href="title=Tea&amp;publication_year=2019"/></mixed-citation></ref></a>""")
    assert l["altenstein|2018"] and holen.vergleich("alten-stein|2018") == "altenstein|2018"
    assert l["doe|2019"] == [{"pmid": "77", "doi": "10.1/a", "titel": "Tea"}]


def test_metaanalysen_mit_weniger_als_drei_arbeiten_fallen_weg():
    z = lambda d, p, frei="Y": {"datensatz": d, "pmcid": p, "frei_lizenziert": frei}
    drei = [z("empathie_gesamt", "PMC1"), z("empathie_mitgefuehl", "PMC2"), z("empathie_perspektive", "PMC3")]
    zwei = [z("schlaf", "PMC4"), z("schlaf", "PMC4"), z("schlaf", "PMC5"), z("schlaf", "PMC6", "N")]
    assert holen.zugelassen(drei + zwei) == {"PMC6525137"}


def test_benanntes_blatt_und_neue_spalte(monkeypatch, tmp_path):
    o = tmp_path / "kandidaten" / "abc1"
    o.mkdir(parents=True)
    (o / "datei.csv").write_text("x")
    monkeypatch.setattr(ds, "HIER", tmp_path)
    monkeypatch.setattr(ds.suche, "tabellen", lambda p: iter([("Lies mich", {0: "a"}, [{0: "1"}]), ("Daten", {0: "a"}, [{0: "2"}])]))
    assert ds.lies({"sha": "abc"}) == [{"a": "1"}]
    assert ds.lies({"sha": "abc", "blatt": "Daten", "neu": lambda z: {"b": z["a"] * 2}}) == [{"a": "2", "b": "22"}]


def test_filter_der_neuen_datensaetze():
    s = ds.SAETZE["mobbing"]
    z = {"paper_id": "Tee2020", "outcome": "Bullying perpetration", "trait": "Narcissism", "notes": "", "dt_total_source": "na", "r": "0.31", "n": "50"}
    z |= s["neu"](z)
    assert list(ds.zeilen("mobbing", s, [z])) == ["tee|2020"]
    assert not ds.zeilen("mobbing", s, [{**z, "notes": "Beta reported"}]) and not ds.zeilen("mobbing", s, [{**z, "dt_total_source": "Computed"}])
    s = ds.SAETZE["gesichter"]
    z = {"Study_ID": "Tee et al., 2020", "Emotion_Type": "Total", "Correlation Type": "Pearson", "information": "Table 2", "notes": "", "Neurocognitive test": "SDMT", "r": "0.31", "n": "50"}
    assert len(ds.zeilen("gesichter", s, [z])) == 1
    for anders in ({"information": "CONTACT AUTEURS"}, {"information": "Recalcul\u00e9 \u00e0 partir"}, {"Emotion_Type": "Fear"}, {"Study_ID": "Tee, in preparation"}):
        assert not ds.zeilen("gesichter", s, [{**z, **anders}])
