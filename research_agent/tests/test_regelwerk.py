"""Regelwerk im Schattenbetrieb: Status, Population, Zuordnung, Fallzahl."""
from pathlib import Path

from research_agent.meta import regelwerk as rw

MATRIX = [("1. Smartphone addiction (SAS-SV)", "1", "", ""), ("2. Anxiety", "0.43**", "1", ""),
          ("3. Sleep quality (PSQI)", "{r}**", "0.57**", "1")]


def xml(titel="Smartphone addiction and sleep quality in university students", r="0.40", kopf="", ref="",
        probe="A total of 527 university students participated.", art="Pearson", satz="", zeilen=None, fuss=""):
    reihen = "".join("<tr>" + "".join(f"<td>{c.format(r=r)}</td>" for c in z) + "</tr>" for z in (zeilen or MATRIX))
    return f"""<article article-type="research-article"><front><article-meta><title-group><article-title>{titel}</article-title>
</title-group><contrib-group><contrib contrib-type="author"><name><surname>Muster</surname><given-names>A</given-names></name></contrib></contrib-group>
{kopf}<abstract><p>{probe}</p></abstract></article-meta></front><body><sec><title>Methods</title><p>{probe} Higher PSQI scores indicate poorer
sleep quality. The Smartphone Addiction Scale was used. {art} correlation was computed.</p></sec><sec><title>Results</title><p>{satz}</p>
<table-wrap><label>Table 2</label><caption><p>{art} correlation matrix</p></caption><table><tr><th>Variable</th><th>1</th><th>2</th><th>3</th></tr>{reihen}</table>
<table-wrap-foot><p>{fuss}</p></table-wrap-foot></table-wrap></sec></body><back><ref-list><ref>{ref}</ref></ref-list></back></article>"""


def regel(e, name):
    return next(b for b in e["befunde"] if b["regel"] == name)


RUECKZUG = '<related-article related-article-type="retraction-forward" id="x">PMC1</related-article>'


def test_matrix_ueber_spaltennummer():
    e = rw.beurteile(xml())
    assert (e["urteil"], e["r"], e["n"], e["art"]) == (rw.PEARSON, ["0.40"], 527, "Pearson")
    assert e["menschliche_freigabe"] == "nötig"


def test_spearman_getrennt_und_ungenannt_unsicher():
    assert rw.beurteile(xml(art="Spearman"))["urteil"] == rw.SPEARMAN
    e = rw.beurteile(xml(art="Simple"))
    assert e["urteil"] == rw.UNSICHER and e["art"] == "unklar"


def test_rueckzug_nur_am_eigenen_artikel():
    assert rw.beurteile(xml(kopf=RUECKZUG))["status"] == "zurueckgezogen"
    assert rw.beurteile(xml(titel="RETRACTED: Smartphone addiction in university students"))["urteil"] == rw.AUSSCHLUSS
    assert rw.beurteile(xml(ref=RUECKZUG))["status"] == "ohne Vermerk"   # nur zitiert


def test_status_aus_pubmed():
    def mit(**k):
        return rw.beurteile(xml(), {"arten": [], "verweise": [], "abgerufen": "2026-12-20", **k})
    assert mit(arten=["Retracted Publication"])["urteil"] == rw.AUSSCHLUSS
    assert mit(verweise=[{"typ": "ExpressionOfConcernIn", "ziel": "X"}])["urteil"] == rw.UNSICHER
    assert mit(verweise=[{"typ": "ErratumIn", "ziel": "X"}])["status"] == "korrektur"
    assert mit(verweise=[{"typ": "CommentIn", "ziel": "X"}])["urteil"] == rw.PEARSON


def test_population():
    def pop(titel, probe):
        return rw.beurteile(xml(titel=titel, probe=probe))["population"]
    assert pop("Phones in secondary school students", "A total of 400 secondary school students participated.") == "schueler"
    assert pop("Phones in adolescents", "A total of 612 adolescents participated.") == "jugendliche"
    assert pop("Phones and sleep", "A total of 193 patients with schizophrenia were recruited.") == "andere"
    assert pop("Phones and sleep", "A total of 300 students and the general public were recruited at universities.") == "gemischt"
    assert pop("Phones: a systematic review", "We included 30 studies with students.") == "andere"


def test_fallzahl_nie_die_angesprochenen():
    e = rw.beurteile(xml(probe="We approached 719 university students and 527 valid questionnaires were returned."))
    assert e["n"] == 527
    e = rw.beurteile(xml(probe="A total of 527 university students participated. The final sample comprised 120 males and 407 females."))
    assert e["n"] == 527
    e = rw.beurteile(xml(probe="A total of 300 university students participated. A total of 527 students completed the survey."))
    assert e["urteil"] == rw.UNSICHER and e["n"] is None


def test_teilwerte_und_gesamtwert():
    zeilen = [("Smartphone addiction", "1", "", ""), ("Pittsburgh Sleep Quality Index", "0.25", "1", ""), ("Sleep quality", "0.15", "0.7", "1")]
    assert rw.beurteile(xml(zeilen=zeilen))["r"] == ["0.25"]


def test_negativ_und_widerspruch_bleiben_offen():
    assert rw.beurteile(xml(r="-0.40"))["urteil"] == rw.UNSICHER
    e = rw.beurteile(xml(satz="Smartphone addiction was positively correlated with sleep quality (r = 0.12)."))
    assert e["urteil"] == rw.UNSICHER and "Text 0.12" in " ".join(e["gruende"])


def test_satz_ordnet_aufzaehlung_richtig_zu():
    ohne = [("Age", "1", "", ""), ("Sex", "0.1", "1", "")]
    satz = ("Physical activity was negatively correlated with smartphone addiction (r = -0.28), sleep quality (r = -0.27), whereas "
            "smartphone addiction was positively correlated with sleep quality (r = 0.23) and anxiety (r = 0.25).")
    assert rw.beurteile(xml(zeilen=ohne, satz=satz))["r"] == ["0.23"]
    parallel = "Physical activity correlated with stress, smartphone addiction and sleep quality (r = -0.21; r = -0.22; r = -0.25)."
    e = rw.beurteile(xml(zeilen=ohne, satz=parallel))      # angedeutet, aber kein Wert zugeordnet
    assert e["urteil"] == rw.UNSICHER and not e["r"]


def test_sas_als_angstskala():
    zeilen = [("SAS", "1", "", ""), ("Sleep quality (PSQI)", "0.57", "1", "")]
    e = rw.beurteile(xml(zeilen=zeilen, satz="We used the Self-Rating Anxiety Scale (SAS)."))
    assert e["urteil"] == rw.UNSICHER and not e["r"]


def test_skalengrenzen():
    tab = [("Sleep quality", "25.40 ± 7.03", "", "")]
    assert "über dem PSQI" in regel(rw.beurteile(xml(zeilen=tab)), "skalengrenzen")["grund"]


def test_ueberschneidung_nur_mit_beleg():
    a = {"autoren": ["li a", "wu b"], "orte": ["x university"], "zeiten": ["May 2022"], "n": 500}
    b = {"autoren": ["li a"], "orte": ["x university"], "zeiten": ["May 2022"], "n": 900}
    c = {"autoren": ["li a"], "orte": ["y university"], "zeiten": [], "n": 900}
    assert [(p["a"], p["b"]) for p in rw.ueberschneidungen({"A": a, "B": b})] == [("A", "B")]
    assert rw.ueberschneidungen({"A": a, "C": c}) == []


OHNE = [("Alter", "20", "", "")]


def test_nichts_still_uebersehen():
    respectively = "PSQI scores correlated with SAS-SV and ASRS scores (respectively, r = 0.286, p &lt; 0.001; r = 0.361, p &lt; 0.001)."
    e = rw.beurteile(xml(satz=respectively, zeilen=OHNE))
    assert e["urteil"] == rw.UNSICHER and not e["r"] and "0.286" in regel(e, "korrelation")["stelle"]
    wellen = [("1 SAS P1", "1", "", ""), ("2 BPSP1", "0.506", "1", ""), ("3 PSQIP1", "0.231", "0.473", "1")]
    assert rw.beurteile(xml(zeilen=wellen))["urteil"] == rw.UNSICHER
    assert rw.beurteile(xml(satz="Smartphone use was common.", zeilen=OHNE))["urteil"] == rw.KEINER


def test_geschaetzter_wert_ist_nicht_klar():
    e = rw.beurteile(xml(fuss="Estimated r with 95% confidence interval"))
    assert e["urteil"] == rw.UNSICHER and "geschätzt" in regel(e, "korrelation")["grund"]


def test_schattenbetrieb_nirgends_eingebunden():
    wurzel = Path(rw.__file__).parents[1]
    nutzer = [p.name for p in wurzel.rglob("*.py") if "regelwerk" in p.read_text(encoding="utf-8", errors="replace")
              and p.name not in ("regelwerk.py", "test_regelwerk.py")]
    assert nutzer == []
