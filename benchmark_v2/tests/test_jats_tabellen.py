"""Tests fuer den JATS-Tabellen-Renderer (scripts/jats_tabellen.py)."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import jats_tabellen as J  # noqa: E402

BEISPIEL = b"""<article><body>
<table-wrap id="T1">
 <label>Table 2</label>
 <caption>Change from baseline</caption>
 <table>
  <thead>
   <tr><th rowspan="2">Treatment</th><th colspan="2">Week 12</th><th colspan="2">Week 24</th></tr>
   <tr><th>n</th><th>Mean (SD)</th><th>n</th><th>Mean (SD)</th></tr>
  </thead>
  <tbody>
   <tr><th rowspan="2">Drug A</th><td>120</td><td>-4.2 (1.1)</td><td>118</td><td>-4.4 (1.2)</td></tr>
   <tr><td colspan="2">not assessed</td><td>119</td><td>-4.5 (1.3)</td></tr>
   <tr><th>Placebo</th><td>121</td><td>-1.1 (1.0)</td><td>120</td><td>-1.3 (1.1)</td></tr>
  </tbody>
 </table>
 <table-wrap-foot><fn>Data are mean (SD).</fn></table-wrap-foot>
</table-wrap>
</body></article>"""

OHNE_THEAD = b"""<article><body>
<table-wrap id="T2"><label>Table 3</label><caption>Events</caption>
 <table>
  <tr><th>Arm</th><th>Events</th><th>N</th></tr>
  <tr><td>Drug</td><td>2</td><td>749</td></tr>
 </table>
</table-wrap>
</body></article>"""

OHNE_KOPF = b"""<article><body>
<table-wrap id="T3"><table>
 <tr><td>749</td><td>2</td></tr>
 <tr><td>759</td><td>6</td></tr>
</table></table-wrap>
</body></article>"""


def test_mehrzeiliger_kopf_wird_zu_spaltenpfaden():
    tabelle = J.tabellen_aus_xml(BEISPIEL)[0]
    assert tabelle["id"] == "T1"
    assert tabelle["label"] == "Table 2"
    assert tabelle["caption"] == "Change from baseline"
    assert tabelle["kopf_zeilen"] == 2
    assert tabelle["spalten"] == 5
    assert tabelle["spaltenpfade"] == [
        "Treatment",
        "Week 12 > n",
        "Week 12 > Mean (SD)",
        "Week 24 > n",
        "Week 24 > Mean (SD)",
    ]


def test_rowspan_und_colspan_fuellen_das_raster():
    tabelle = J.tabellen_aus_xml(BEISPIEL)[0]
    raster = tabelle["raster"]
    # Kopfzelle mit rowspan=2 gilt in beiden Kopfzeilen.
    assert raster[0][0] == raster[1][0] == "Treatment"
    # Koerperzeile 3: colspan=2 belegt beide Spalten mit demselben Text.
    assert raster[3][1] == raster[3][2] == "not assessed"
    assert raster[3][3] == "119"
    # Zeilenpfad aus der fuehrenden th-Zelle, auch bei rowspan.
    assert [z["label"] for z in tabelle["zeilen"]] == ["Drug A", "Drug A", "Placebo"]
    assert tabelle["zeilen"][0]["label_spalten"] == 1
    assert tabelle["zeilen"][0]["werte"][2] == "-4.2 (1.1)"


def test_fussnote_und_markdown():
    tabelle = J.tabellen_aus_xml(BEISPIEL)[0]
    assert any("Data are mean (SD)" in f for f in tabelle["fussnoten"])
    markdown = tabelle["markdown"]
    zeilen = markdown.splitlines()
    assert len(zeilen) == 2 + len(tabelle["zeilen"])
    assert "Week 12 > Mean (SD)" in zeilen[0]
    assert "Drug A" in zeilen[2]


def test_ohne_thead_gilt_die_th_zeile_als_kopf():
    tabelle = J.tabellen_aus_xml(OHNE_THEAD)[0]
    assert tabelle["kopf_zeilen"] == 1
    assert tabelle["spaltenpfade"] == ["Arm", "Events", "N"]
    # Zeilenlabel aus der ersten td: Text plus Zahl in derselben Zeile.
    assert [z["label"] for z in tabelle["zeilen"]] == ["Drug"]
    assert tabelle["zeilen"][0]["label_quelle"] == "spalte1"


def test_zahlenkolonne_ohne_text_ist_kein_label():
    """Ohne Buchstaben in der ersten Zelle bleibt das Label leer."""
    tabelle = J.tabellen_aus_xml(OHNE_KOPF)[0]
    assert [z["label"] for z in tabelle["zeilen"]] == ["", ""]
    assert [z["label_quelle"] for z in tabelle["zeilen"]] == ["", ""]


def test_als_text_nennt_label_caption_und_fussnote():
    bloecke = J.als_text(J.tabellen_aus_xml(BEISPIEL)[0]).splitlines()
    assert "Table 2" in bloecke[0] and "Change from baseline" in bloecke[0]
    assert any(z.startswith("Fussnoten:") and "Data are mean (SD)" in z for z in bloecke)
    assert any("Week 12 > Mean (SD)" in z for z in bloecke)


def test_ohne_kopfzeile_bleibt_alles_koerper():
    tabelle = J.tabellen_aus_xml(OHNE_KOPF)[0]
    assert tabelle["kopf_zeilen"] == 0
    assert tabelle["spalten"] == 2
    assert len(tabelle["zeilen"]) == 2
    assert tabelle["zellzahlen"] == 4
