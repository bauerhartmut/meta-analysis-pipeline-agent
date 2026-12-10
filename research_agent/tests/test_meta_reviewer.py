"""Tests des Metaanalyse-Auditors (`--mode review`), ohne Modell und ohne Netz.

Jeder Test baut ein kleines Manuskript und die zugehoerigen Volltexte und
prueft einen absichtlich eingebauten Fehler.
"""

from __future__ import annotations

import asyncio
import json

from research_agent.meta.reviewer import (
    _begriffe, behauptungen_aus_markdown, finde_volltext_ueber_autoren,
    rekonstruiere_studie, run_meta_analysis_review, zahlenblock,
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


def test_volltext_ueber_autoren_gefunden(tmp_path):
    # Ein Review zitiert "Ma, Chao-Bang, 2024" ohne PMCID. Die Zuordnung
    # entscheidet der gedruckte Autorenkopf, nicht der Dateiname.
    (tmp_path / "PMC1.txt").write_text(
        "# Low-Dose Esketamine and Delirium\nAutoren: Ma, Chao-Bang; Zhang, "
        "Cheng-Yang\n", encoding="utf-8")
    (tmp_path / "PMC2.txt").write_text(
        "# Esketamine in Gastrointestinal Surgery\nAutoren: Ma, Jiamin; "
        "Wang, Fang\n", encoding="utf-8")
    treffer = finde_volltext_ueber_autoren(tmp_path, "Ma, Chao-Bang, 2024")
    assert treffer is not None and treffer.name == "PMC1.txt"
    treffer = finde_volltext_ueber_autoren(tmp_path, "Jiamin Ma, 2023")
    assert treffer is not None and treffer.name == "PMC2.txt"


def test_mehrdeutiger_autor_wird_nicht_geraten(tmp_path):
    for name in ("PMC1.txt", "PMC2.txt"):
        (tmp_path / name).write_text("Autoren: Ma, Chao-Bang\n",
                                     encoding="utf-8")
    assert finde_volltext_ueber_autoren(tmp_path, "Ma, Chao-Bang") is None
    # Ein Label ohne brauchbaren Namensteil bleibt ohne Treffer.
    assert finde_volltext_ueber_autoren(tmp_path, "Ma, 2024") is None


def test_studie_ohne_pmcid_wird_ueber_autoren_geprueft(tmp_path):
    ordner = tmp_path / "lauf"
    (ordner / "volltexte").mkdir(parents=True)
    (ordner / "volltexte" / "PMC999.txt").write_text(
        "# Ondansetron versus placebo for postoperative nausea\n"
        "Autoren: Ma, Chao-Bang; Zhang, Cheng-Yang\n\nResults\n\n"
        "Table 2. Incidence of nausea\nOndansetron (n=25) Placebo (n=25)\n"
        "Nausea 2 14\n", encoding="utf-8")
    manuskript = (
        "**PICO**\n\n| Element | Festlegung |\n|---|---|\n"
        "| Intervention | Ondansetron |\n| Comparison | Placebo |\n\n"
        "### 3.2 Tabelle 1: Studiencharakteristika\n\n| Studie | PMCID |\n"
        "|---|---|\n| Ma, Chao-Bang, 2024 | - |\n\n"
        "### 3.3 Tabelle 2: Quantitative Synthese\n\n"
        "| Studie | E1/n1 | E2/n2 | Effekt | SE | 95 %-KI | Gewicht (%) |\n"
        "|---|---|---|---|---|---|---|\n"
        "| Ma, Chao-Bang, 2024 | 2/25 | 14/25 | -1,456 | 0,456 | "
        "[-2,350; -0,563] | 100 |\n")
    (ordner / "manuskript.md").write_text(manuskript, encoding="utf-8")
    asyncio.run(run_meta_analysis_review(
        ordner / "manuskript.md", ordner / "volltexte", ordner,
        mit_modell=False, mit_r=False))
    daten = json.loads((ordner / "berichte" / "peer_review.json")
                       .read_text(encoding="utf-8"))
    studie = daten["studien"][0]
    assert studie["status"] == "verifiziert"
    assert studie["pmcid"] == "PMC999"
    assert studie["zuordnung"] == "Autorennamen im Volltextkopf"


VOLLTEXT_REKON = """Delirium after surgery under esketamine: a randomised trial

Abstract. Patients received esketamine or placebo.

Table 2 Incidence of postoperative delirium

|  | Group E N=100 | Group P N=100 | P |
| Delirium incidence, n (%) | 11 (11.0) | 14 (14.0) | 0.528 |

Abbreviations: Group E, Esketamine group; Group P, Placebo group.
"""

REKON_BEGRIFFE = {"pico": {
    "intervention": "Esketamine", "comparison": "Placebo",
    "outcome": "postoperative delirium"}}


def _lesung(e1, n1, e2, n2):
    return [{"span_ok": True, "zeile": {"events": e1, "n_treatment": n1,
                                        "events_control": e2, "n_control": n2}}]


def test_rekonstruktion_liest_tabelle_mit_legende():
    r = rekonstruiere_studie(VOLLTEXT_REKON, "S01",
                             _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", _lesung(11, 100, 14, 100))
    assert r["ok"], r["grund"]
    z = r["zeile"]
    assert (z["e1"], z["n1"], z["e2"], z["n2"]) == (11, 100, 14, 100)
    assert z["lesungen"] == 2
    assert "Delirium incidence" in z["quote"]
    assert VOLLTEXT_REKON[z["start"]:z["start"] + len(z["quote"])] == z["quote"]


def test_rekonstruktion_ohne_legende_ist_abstinent():
    text = VOLLTEXT_REKON.replace(
        "Abbreviations: Group E, Esketamine group; Group P, Placebo group.", "")
    r = rekonstruiere_studie(text, "S01", _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", _lesung(11, 100, 14, 100))
    assert not r["ok"]
    assert "Armnamen" in r["grund"]


def test_rekonstruktion_verlangt_prozentprobe():
    # 11 von 100 ist 11,0 % - die gedruckte 9,9 % passt nicht zur Armzahl.
    text = VOLLTEXT_REKON.replace("11 (11.0)", "11 (9.9)")
    r = rekonstruiere_studie(text, "S01", _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", _lesung(11, 100, 14, 100))
    assert not r["ok"]


def test_rekonstruktion_braucht_zweite_lesung():
    r = rekonstruiere_studie(VOLLTEXT_REKON, "S01",
                             _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", [])
    assert not r["ok"]
    assert "Doppellektuere" in r["grund"]
    # Andere Zahlen: die Lesung stuetzt die Zeile nicht.
    r = rekonstruiere_studie(VOLLTEXT_REKON, "S01",
                             _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", _lesung(12, 100, 14, 100))
    assert not r["ok"]


def test_rekonstruktion_benennt_vertauschte_arme():
    # Der Extraktor liest "Placebo 11, Esketamin 14" - der gedruckte Kopf
    # nennt zuerst Esketamin. Der Kopf gewinnt, der Widerspruch steht dabei.
    r = rekonstruiere_studie(VOLLTEXT_REKON, "S01",
                             _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", _lesung(14, 100, 11, 100))
    assert r["ok"], r["grund"]
    assert r["zeile"]["lesungen"] == 1
    assert "vertauscht" in r["zeile"]["widerspruch"]


def test_rekonstruktion_bei_mehreren_zeitfenstern_abstinent():
    text = VOLLTEXT_REKON.replace(
        "| Delirium incidence, n (%) | 11 (11.0) | 14 (14.0) | 0.528 |",
        "| POD within 24 h | 11 (11.0) | 14 (14.0) | 0.528 |\n"
        "| POD within 72 h | 9 (9.0) | 12 (12.0) | 0.480 |")
    r = rekonstruiere_studie(text, "S01", _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium within three days",
                             _lesung(9, 100, 12, 100))
    # Genau ein Fenster passt (72 h) - dann wird rekonstruiert.
    assert r["ok"], r["grund"]
    assert (r["zeile"]["e1"], r["zeile"]["e2"]) == (9, 12)
    # Ohne Zeitfenster im Review bleibt die Zeile offen.
    r = rekonstruiere_studie(text, "S01", _begriffe(REKON_BEGRIFFE),
                             "postoperative delirium", _lesung(9, 100, 12, 100))
    assert not r["ok"]
    assert "Zeitfenster" in r["grund"]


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
    assert "## 3. Direkt im Review belegt und verifiziert" in text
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
    # 10 gescreent - 2 ausgeschlossen = 8, aber 7 Volltexte geprueft.
    manuskript = _manuskript().replace(
        "| Volltexte lokal geprüft | 7 |",
        "| Volltexte lokal geprüft | 6 |")
    _, daten, _ = _lauf(tmp_path, manuskript)
    treffer = _befunde(daten, "PRISMA-Arithmetik", "major")
    assert treffer, daten["befunde"]
    assert "8 statt 6" in treffer[0]["befund"]


def test_prisma_kette_ohne_doppelabzug(tmp_path):
    # Fremdes Manuskript: 171 gescreent, 153 ausgeschlossen, 18 Volltexte,
    # 12 Volltext-Ausschluesse, 6 eingeschlossen. Die Kette stimmt; ein
    # Abzug aller Ausschluesse in der Screening-Stufe waere falsch.
    from research_agent.meta.reviewer import _prisma_checks

    befunde = _prisma_checks({"prisma": {
        "identifiziert": 358, "gescreent": 171,
        "ausgeschlossen_abstract": 153, "kein_volltext": 12,
        "volltext_geprueft": 18, "eingeschlossen": 6, "gepoolt": 6}})
    assert not [b for b in befunde if b["schwere"] == "major"], befunde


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


VOLLTEXT_ESK = """Esketamine versus placebo for postoperative delirium

Abstract. Patients received esketamine or placebo.

Table 1. Incidence of delirium
Esketamine (n=25) Placebo (n=25)
Delirium 2 14
"""

MANUSKRIPT_OHNE_ROHZAHLEN = """# Audit ohne Rohzahlen im Review

**PICO**

| Element | Festlegung |
|---|---|
| Intervention | Esketamine |
| Comparison | Placebo |
| Outcome | postoperative delirium |

### 3.2 Tabelle 1: Studiencharakteristika

| Studie | PMCID |
|---|---|
| S01 | PMC100 |
| S02 | PMC200 |

### 3.3 Tabelle 2: Quantitative Synthese

| Studie | E1/n1 | E2/n2 | Effekt | SE | 95 %-KI | Gewicht (%) |
|---|---|---|---|---|---|---|
| S01 | 2/25 | 14/25 | -1,456 | 0,456 | [-2,350; -0,563] | 40 |
| S02 | - | - | - | - | - | 60 |
| **Gepoolt (REML, HKSJ)** | | | **-1,163** | 0,134 | [-1,741; -0,585] | 100 |
"""


def test_rekonstruierte_zeile_steht_im_bericht(tmp_path):
    ordner = tmp_path / "lauf"
    (ordner / "volltexte").mkdir(parents=True)
    (ordner / "volltexte" / "PMC100.txt").write_text(VOLLTEXT_ESK,
                                                       encoding="utf-8")
    (ordner / "volltexte" / "PMC200.txt").write_text(VOLLTEXT_REKON,
                                                       encoding="utf-8")
    (ordner / "manuskript.md").write_text(MANUSKRIPT_OHNE_ROHZAHLEN,
                                           encoding="utf-8")
    ergebnis = asyncio.run(run_meta_analysis_review(
        ordner / "manuskript.md", ordner / "volltexte", ordner,
        mit_modell=False, mit_r=False,
        lesungen={"review-pmc:PMC200": _lesung(11, 100, 14, 100)}))
    assert ergebnis["verifiziert"] == 1
    assert ergebnis["rekonstruiert"] == 1
    assert ergebnis["k_nachgerechnet"] == 2
    text = (ordner / "berichte" / "peer_review_bericht.md").read_text(
        encoding="utf-8")
    assert "## 4. Aus Primärvolltext rekonstruiert" in text
    assert "davon aus dem Primärvolltext rekonstruiert: **1**" in text
    assert "| S02 | PMC200 | 11/100 | 14/100 |" in text
    daten = json.loads((ordner / "berichte" / "peer_review.json")
                       .read_text(encoding="utf-8"))
    studien = {s["label"]: s for s in daten["studien"]}
    assert studien["S02"]["status"] == "rekonstruiert"
    assert studien["S02"]["rekonstruktion"]["ok"] is True


def test_bericht_und_kurzfassung_entstehen(tmp_path):
    ergebnis, daten, ordner = _lauf(tmp_path)
    assert ergebnis["studien_geprueft"] == 3
    assert ergebnis["verifiziert"] == 2
    assert ergebnis["major"] >= 1          # der falsche Komparator
    text = (ordner / "berichte" / "peer_review_bericht.md").read_text(
        encoding="utf-8")
    assert "## 1. Kritische Befunde (Major)" in text
    assert "## 2. Hinweise und Abweichungen" in text
    assert "## 3. Direkt im Review belegt und verifiziert" in text
    lauf = json.loads((ordner / "berichte" / "peer_review_lauf.json")
                      .read_text(encoding="utf-8"))
    assert lauf["modus"] == "review"
    assert lauf["k_nachgerechnet"] == 2
