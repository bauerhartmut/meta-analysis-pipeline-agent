"""Tests des Metaanalyse-Auditors (`--mode review`), ohne Modell und ohne Netz.

Jeder Test baut ein kleines Manuskript und die zugehoerigen Volltexte und
prueft einen absichtlich eingebauten Fehler.
"""

from __future__ import annotations

import asyncio
import json

from research_agent.meta.reviewer import (
    behauptungen_aus_markdown, run_meta_analysis_review, zahlenblock,
)

MANUSKRIPT = """# Test-Metaanalyse

**PICO**

| Element | Festlegung |
|---|---|
| Population | Erwachsene nach Operation |
| Intervention | Ondansetron |
| Comparison | Placebo |
| Outcome | postoperative Uebelkeit |

### 3.1 PRISMA-Selektionsfluss

| Stufe | Anzahl |
|---|---|
| Identifizierte Datensätze | 10 |
| Exportiert und auf Titel/Abstract gescreent | 10 |
| Ausgeschlossen auf Titel/Abstract | 2 |
| Kein freier Volltext (kein PMCID) | 1 |
| Volltexte lokal geprüft | 7 |
| Eingeschlossen | 5 |
| Gepoolt | {gepoolt} |

### 3.2 Tabelle 1: Studiencharakteristika

| Studie | PMCID | Jahr |
|---|---|---|
| S01 | PMC100 | 2020 |
| S02 | PMC200 | 2021 |
| S03 | PMC300 | 2022 |

### 3.3 Tabelle 2: Quantitative Synthese (Forest-Plot-Daten)

| Studie | E1/n1 | E2/n2 | Effekt | SE | 95 %-KI | Gewicht (%) |
|---|---|---|---|---|---|---|
| S01 | {s01} | 14/25 | {effekt_s01} | 0,456 | [-2,350; -0,563] | {g1} |
| S02 | 5/30 | 9/30 | -0,415 | 0,400 | [-1,199; 0,369] | {g2} |
| S03 | 4/30 | 8/30 | -0,469 | 0,420 | [-1,292; 0,354] | {g3} |
| **Gepoolt (REML, HKSJ)** | | | **{pool_g}** | 0,134 | [-1,741; -0,585] | {gw} |

### 3.4 Heterogenität

I² = 0,0 %, τ² = 0,0000.
"""

VOLLTEXT_OK = """Ondansetron versus placebo for postoperative nausea: a randomised trial

Abstract. Adults undergoing surgery received ondansetron or placebo.

Results

Table 2. Incidence of nausea
Ondansetron (n=25) Placebo (n=25)
Nausea 2 14
"""

VOLLTEXT_ZWEITE_STUDIE = """Ondansetron versus placebo for nausea after surgery

Abstract. Adults undergoing surgery received ondansetron or placebo.

Results

Table 4. Incidence of nausea
Ondansetron (n=30) Placebo (n=30)
Nausea 5 9
"""

VOLLTEXT_ANDERER_VERGLEICH = """Ondansetron plus dexamethasone versus ondansetron alone for nausea

Abstract. Adults undergoing surgery received ondansetron with or without
dexamethasone.

Results

Table 3. Incidence of nausea
Ondansetron plus dexamethasone (n=30) Ondansetron (n=30)
Nausea 4 8
"""


def _manuskript(**werte) -> str:
    vorgabe = {"gepoolt": 2, "s01": "2/25", "effekt_s01": "-1,456",
               "g1": 40.0, "g2": 35.0, "g3": 25.0, "pool_g": "-1,163",
               "gw": 100}
    vorgabe.update(werte)
    return MANUSKRIPT.format(**vorgabe)


def _lauf(tmp_path, manuskript: str = None):
    ordner = tmp_path / "lauf"
    (ordner / "volltexte").mkdir(parents=True)
    for name, inhalt in (("PMC100.txt", VOLLTEXT_OK),
                         ("PMC200.txt", VOLLTEXT_ZWEITE_STUDIE),
                         ("PMC300.txt", VOLLTEXT_ANDERER_VERGLEICH)):
        (ordner / "volltexte" / name).write_text(inhalt, encoding="utf-8")
    pfad = ordner / "manuskript.md"
    pfad.write_text(manuskript or _manuskript(), encoding="utf-8")
    ergebnis = asyncio.run(run_meta_analysis_review(
        pfad, ordner / "volltexte", ordner, mit_modell=False, mit_r=False))
    daten = json.loads((ordner / "berichte" / "peer_review.json")
                       .read_text(encoding="utf-8"))
    return ergebnis, daten, ordner


def _befunde(daten, pruefung: str, schwere: str):
    return [b for b in daten["befunde"]
            if b["pruefung"].startswith(pruefung) and b["schwere"] == schwere]


# ------------------------------------------------------------ Markdown-Leser
def test_markdown_leser_liest_zahlen_und_prisma():
    daten = behauptungen_aus_markdown(_manuskript())
    assert daten["pico"]["intervention"] == "Ondansetron"
    assert daten["pico"]["comparison"] == "Placebo"
    assert daten["prisma"]["identifiziert"] == 10
    assert daten["prisma"]["volltext_geprueft"] == 7
    assert len(daten["studien"]) == 3
    erste = daten["studien"][0]
    assert (erste["e1"], erste["n1"], erste["e2"], erste["n2"]) == (2, 25, 14, 25)
    assert erste["pmcid"] == "PMC100"
    assert erste["gewicht"] == 40.0
    assert abs(daten["pool"]["g"] + 1.163) < 1e-9
    assert abs(daten["pool"]["ci_low"] + 1.741) < 1e-9


def test_zahlenblock_verlangt_alle_zahlen():
    text = "Kopf\nArm A (n=25) Arm B (n=25)\nUebelkeit 2 14\n"
    block = zahlenblock(text, [2, 25, 14, 25])
    assert block is not None
    assert text[block["start"]:block["ende"]] == block["quote"]
    # Eine fehlende Armzahl ist kein Block.
    assert zahlenblock(text, [2, 25, 14, 30]) is None


# ------------------------------------------------------------------ Auditfälle
def test_saubere_studie_wird_verifiziert(tmp_path):
    ergebnis, daten, ordner = _lauf(tmp_path)
    studien = {s["label"]: s for s in daten["studien"]}
    assert studien["S01"]["status"] == "verifiziert"
    assert studien["S01"]["span_ok"] is True
    assert studien["S01"]["vergleich_ok"] is True
    assert not _befunde(daten, "Rohzahlen im Volltext", "major")
    text = (ordner / "berichte" / "peer_review_bericht.md").read_text(
        encoding="utf-8")
    assert "## 3. Verifizierte Befunde" in text
    assert "| S01 |" in text


def test_zahlendreher_ist_ein_kritischer_befund(tmp_path):
    # Manuskript druckt 3/25, der Volltext 2/25.
    _, daten, _ = _lauf(tmp_path, _manuskript(s01="3/25"))
    treffer = _befunde(daten, "Rohzahlen im Volltext", "major")
    assert treffer, daten["befunde"]
    assert "3/25" in treffer[0]["befund"]
    studien = {s["label"]: s for s in daten["studien"]}
    assert studien["S01"]["status"] != "verifiziert"


def test_falscher_komparator_ist_ein_kritischer_befund(tmp_path):
    _, daten, _ = _lauf(tmp_path)
    treffer = _befunde(daten, "Vergleichs-Gate", "major")
    assert treffer, daten["befunde"]
    assert "Kontrollbedingung" in treffer[0]["befund"]
    studien = {s["label"]: s for s in daten["studien"]}
    assert studien["S03"]["vergleich_ok"] is False
    assert studien["S03"]["status"] == "Vergleich verletzt"


def test_falsche_prisma_summe_ist_ein_kritischer_befund(tmp_path):
    manuskript = _manuskript().replace(
        "| Volltexte lokal geprüft | 7 |",
        "| Volltexte lokal geprüft | 8 |")
    _, daten, _ = _lauf(tmp_path, manuskript)
    treffer = _befunde(daten, "PRISMA-Arithmetik", "major")
    assert treffer, daten["befunde"]
    assert "7 statt 8" in treffer[0]["befund"]


def test_gewichtssumme_muss_hundert_ergeben(tmp_path):
    _, daten, _ = _lauf(tmp_path, _manuskript(g1=55.0, g2=30.0, g3=10.0,
                                              gw=95))
    treffer = _befunde(daten, "Gewichtssumme", "major")
    assert treffer, daten["befunde"]


def test_vorzeichenfehler_ist_ein_kritischer_befund(tmp_path):
    # Rohzahlen 2/25 gegen 14/25 ergeben ein negatives g.
    _, daten, _ = _lauf(tmp_path, _manuskript(effekt_s01="1,456"))
    treffer = _befunde(daten, "Vorzeichen", "major")
    assert treffer, daten["befunde"]


def test_abweichender_pool_ist_ein_kritischer_befund(tmp_path):
    _, daten, _ = _lauf(tmp_path, _manuskript(pool_g="-0,900"))
    treffer = _befunde(daten, "Pool g gegen Nachrechnung", "major")
    assert treffer, daten["befunde"]
    assert "behauptet" in treffer[0]["zahlen"]


def test_rundung_ist_nur_ein_hinweis(tmp_path):
    # Zwei Nachkommastellen statt vier: kleine Abweichung, kein Major.
    _, daten, _ = _lauf(tmp_path, _manuskript(effekt_s01="-1,46"))
    assert not _befunde(daten, "Einzeleffekt", "major")
    assert _befunde(daten, "Einzeleffekt", "minor")


def test_bericht_und_kurzfassung_entstehen(tmp_path):
    ergebnis, daten, ordner = _lauf(tmp_path)
    assert ergebnis["studien_geprueft"] == 3
    assert ergebnis["verifiziert"] == 2
    assert ergebnis["major"] >= 1          # der falsche Komparator
    text = (ordner / "berichte" / "peer_review_bericht.md").read_text(
        encoding="utf-8")
    assert "## 1. Kritische Befunde (Major)" in text
    assert "## 2. Hinweise und Abweichungen" in text
    assert "## 3. Verifizierte Befunde" in text
    lauf = json.loads((ordner / "berichte" / "peer_review_lauf.json")
                      .read_text(encoding="utf-8"))
    assert lauf["modus"] == "review"
    assert lauf["k_nachgerechnet"] == 2
