"""Tests fuer die vier Zusatzfunktionen der Review-Workbench.

Deckt die reinen Bausteine (Markdown-Leseansicht, Datei-Ingest) und die neuen
Endpunkte (`/api/upload`, `/api/vorschau`) ab. Alles ohne Netz und ohne Modell.
"""

from __future__ import annotations

import importlib.util
import json
import pathlib

import pytest

from research_agent.database import Database
from research_agent.meta import review, review_markdown, review_upload, review_ui

# Ein Volltext mit einer 2x2-Zeile, die zur PICO passt: Armnamen kommen aus
# der Legende, die Prozentprobe bindet die Ereigniszahl an die Armzahl.
TEXT = """Delirium after esketamine versus placebo
Table 2 Delirium within three days
| | Group E N=60 | Group P N=60 |
| Delirium | 6 (10.0) | 12 (20.0) |
Legend: Group E, esketamine group; Group P, placebo group.
"""
ZITAT = "| Delirium | 6 (10.0) | 12 (20.0) |"

JATS = """<?xml version="1.0" encoding="UTF-8"?>
<article><front><article-title>Esketamin und Delirium</article-title></front>
<body><sec><p>Esketamine reduced delirium in older adults.</p>
<table-wrap><label>Table 1</label><caption>Delirium</caption><table>
<tr><th>Group</th><th>Delirium</th><th>n</th></tr>
<tr><td>Group E</td><td>6</td><td>60</td></tr>
<tr><td>Group P</td><td>12</td><td>60</td></tr>
</table></table-wrap></sec></body></article>
"""


def _vorschau_anlegen(tmp_path):
    (tmp_path / "berichte").mkdir(parents=True)
    db = Database(str(tmp_path / "lauf.db"))
    db.save_source_text("q1", TEXT, kind="text", origin_url="", sections=[])
    db.save_source_text("q2", "Zweite Studie\n" + TEXT, kind="text",
                        origin_url="", sections=[])
    start = TEXT.index(ZITAT)
    zustand = {
        "lauf": "Upload-Test", "modus": "hybrid",
        "status": review.STATUS_WARTET,
        "pico": {"population": "Older adults", "intervention": "esketamine",
                 "comparison": "placebo", "outcome": "delirium within three days"},
        "zeilen": [
            {"row_id": "r1", "text_id": "q1", "pmcid": "PMC1",
             "titel": "Studie 1", "outcome": "delirium",
             "events": 6, "n_treatment": 60, "events_control": 12,
             "n_control": 60, "quote": ZITAT,
             "quote_start": start, "quote_end": start + len(ZITAT),
             "verifikation": "ok", "vergleich_gate": "ok",
             "entscheidung": review.FREIGEGEBEN},
            {"row_id": "r2", "text_id": "q2", "pmcid": "PMC2",
             "titel": "Studie 2", "outcome": "delirium",
             "events": 9, "n_treatment": 63, "events_control": 14,
             "n_control": 64, "quote": ZITAT,
             "quote_start": start, "quote_end": start + len(ZITAT),
             "verifikation": "ok", "vergleich_gate": "ok",
             "entscheidung": review.FREIGEGEBEN},
        ],
        "abstinenz": [],
    }
    review.schreibe_review(tmp_path, zustand)
    info = review_ui.starte(tmp_path, None, lauf="Upload-Test",
                            db_pfad=str(tmp_path / "lauf.db"), port=0,
                            blockierend=False, log=lambda *_: None)
    return tmp_path, info


def _multipart(felder):
    grenze = "----MetaTestBoundary"
    teile = []
    for feldname, dateiname, daten in felder:
        teile.append(
            ('--%s\r\nContent-Disposition: form-data; name="%s"; '
             'filename="%s"\r\nContent-Type: application/octet-stream\r\n\r\n'
             % (grenze, feldname, dateiname)).encode("utf-8"))
        teile.append(daten)
        teile.append(b"\r\n")
    teile.append(("--%s--\r\n" % grenze).encode("utf-8"))
    return b"".join(teile), "multipart/form-data; boundary=%s" % grenze


def _post_upload(url, felder):
    import urllib.error
    import urllib.request

    rumpf, art = _multipart(felder)
    anfrage = urllib.request.Request(url + "api/upload", data=rumpf,
                                     method="POST",
                                     headers={"Content-Type": art})
    try:
        with urllib.request.urlopen(anfrage, timeout=20) as antwort:
            return antwort.status, json.loads(antwort.read().decode("utf-8"))
    except urllib.error.HTTPError as fehler:
        return fehler.code, json.loads(fehler.read().decode("utf-8"))


def _get(url):
    import urllib.request

    with urllib.request.urlopen(url, timeout=20) as antwort:
        return antwort.read().decode("utf-8")


def _pdf_bauer():
    pfad = pathlib.Path("scripts/make_text_pdf.py").resolve()
    spec = importlib.util.spec_from_file_location("make_text_pdf", pfad)
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul.build_text_pdf


# ------------------------------------------------------------ Leseansicht
def test_markdown_leseansicht_baut_tabelle_und_anker():
    text = ("## Table 2\n\nDelirium war selten.\n\n"
            "| | Group E N=60 | Group P N=60 |\n|---|---|---|\n"
            "| Delirium | 6 (10.0) | 12 (20.0) |\n")
    zitat_start = text.index("| Delirium |")
    html = review_markdown.zu_html(
        text, [{"start": zitat_start, "ende": zitat_start + len(ZITAT),
                "klasse": "quote"}])
    assert "<table" in html and "<th>Group E N=60</th>" in html
    assert 'data-start="0"' in html
    assert 'class="hl-quote"' in html and "<mark class=\"ziel\"" in html
    assert "<h2>Table 2</h2>" in html
    assert "&lt;script&gt;" not in html   # kein Roh-HTML aus dem Text


def test_markdown_leseansicht_escaped_html_im_text():
    html = review_markdown.zu_html("<script>alert(1)</script> **fett**")
    assert "&lt;script&gt;" in html and "<strong>fett</strong>" in html


# ------------------------------------------------------------------ Upload
def test_upload_markdown_wird_zeile(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        status, ergebnis = _post_upload(
            info["url"], [("dateien", "studie.md", TEXT.encode("utf-8"))])
        assert status == 200, ergebnis
        assert ergebnis["ok"] and ergebnis["neu"][0]["art"] == "zeile"
        neu = ergebnis["neu"][0]
        assert (neu["e1"], neu["n1"], neu["e2"], neu["n2"]) == (6, 60, 12, 60)
        # Die neue Studie steht sofort in der Liste und im Volltext-Cache.
        zustand = json.loads(_get(info["url"] + "api/zustand"))
        assert any(e["pmcid"] == "studie.md" for e in zustand["eintraege"])
        daten = json.loads(_get(info["url"] + "api/studie/" + neu["row_id"]))
        assert daten["text"].startswith("Delirium after esketamine")
        start, ende = daten["spans"]["quote"]
        assert daten["text"][start:ende] == daten["zeile"]["quote"]
        assert daten["lese_html"].startswith("<div")
    finally:
        review_ui.stoppe(info.get("server"))
    gespeichert = review.lade_review(basis)
    assert len(gespeichert["zeilen"]) == 3


def test_upload_pdf_wird_gelesen(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    baue_pdf = _pdf_bauer()
    pdf = baue_pdf(TEXT.split("\n"))
    try:
        status, ergebnis = _post_upload(
            info["url"], [("dateien", "studie.pdf", pdf)])
        assert status == 200, ergebnis
        assert ergebnis["ok"], ergebnis
        assert ergebnis["neu"][0]["art"] in ("zeile", "abstinenz")
    finally:
        review_ui.stoppe(info.get("server"))


def test_upload_xml_wird_registriert(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        status, ergebnis = _post_upload(
            info["url"], [("dateien", "studie.xml", JATS.encode("utf-8"))])
        assert status == 200, ergebnis
        eintrag = ergebnis["neu"][0]
        assert eintrag["art"] in ("zeile", "abstinenz")
        if eintrag["art"] == "abstinenz":
            assert eintrag["grund"]
    finally:
        review_ui.stoppe(info.get("server"))


def test_upload_lehnt_falschen_typ_ab(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        status, ergebnis = _post_upload(
            info["url"], [("dateien", "schaedlich.exe", b"MZ\x90\x00")])
        assert status == 400
        assert not ergebnis["ok"] and ergebnis["fehler"]
        assert "nicht unterstuetzt" in ergebnis["fehler"][0]
    finally:
        review_ui.stoppe(info.get("server"))


def test_upload_ohne_multipart_ist_fehler(tmp_path):
    import urllib.error
    import urllib.request

    basis, info = _vorschau_anlegen(tmp_path)
    try:
        anfrage = urllib.request.Request(
            info["url"] + "api/upload", data=b"{}", method="POST",
            headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as fehler:
            urllib.request.urlopen(anfrage, timeout=10)
        assert fehler.value.code == 400
    finally:
        review_ui.stoppe(info.get("server"))


# ----------------------------------------------------------------- Vorschau
def test_vorschau_liefert_markdown_html_und_export(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        daten = json.loads(_get(info["url"] + "api/vorschau"))
        assert daten["k"] == 2
        assert "# " in daten["markdown"]
        assert "Forest-Plot" in daten["html"]
        assert "<table" in daten["html"]
        markdown = _get(info["url"] + "api/vorschau.md")
        assert markdown.startswith("# ")
        html = _get(info["url"] + "api/vorschau.html")
        assert "<!doctype html>" in html.lower()
    finally:
        review_ui.stoppe(info.get("server"))


def test_preview_alias_liefert_dieselbe_vorschau(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        neu = json.loads(_get(info["url"] + "api/preview"))
        alt = json.loads(_get(info["url"] + "api/vorschau"))
        assert neu["k"] == alt["k"] == 2
        assert "api/preview.md"
        assert _get(info["url"] + "api/preview.md").startswith("# ")
        assert "<table" in _get(info["url"] + "api/preview.html")
    finally:
        review_ui.stoppe(info.get("server"))


def test_vorschau_ohne_freigabe_bleibt_leer(tmp_path):
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        zustand = review.lade_review(basis)
        for zeile in zustand["zeilen"]:
            zeile["entscheidung"] = review.OFFEN
        review.schreibe_review(basis, zustand)
        daten = json.loads(_get(info["url"] + "api/vorschau"))
        assert daten["k"] == 0
        assert "kein gepoolter" in daten["markdown"].lower() or daten["k"] == 0
    finally:
        review_ui.stoppe(info.get("server"))


# ------------------------------------------- Sprung auf n1/n2 im Tabellenkopf

def _kopf_zustand(tmp_path):
    """Zustand mit Kopfzeile wie im Pruefstand: `Group E N=60`."""
    db = Database(str(tmp_path / "lauf.db"))
    db.save_source_text("q1", TEXT, kind="text", origin_url="", sections=[])
    zeile = TEXT.splitlines()[2]
    start = TEXT.index(ZITAT)
    zustand = {
        "lauf": "Kopf-Test", "modus": "hybrid", "status": review.STATUS_WARTET,
        "pico": {"population": "Older adults", "intervention": "esketamine",
                 "comparison": "placebo", "outcome": "delirium within three days"},
        "zeilen": [{
            "row_id": "r1", "text_id": "q1", "pmcid": "PMC1",
            "titel": "Studie 1", "outcome": "delirium",
            "events": 6, "n_treatment": 60, "events_control": 12,
            "n_control": 60, "quote": ZITAT,
            "quote_start": start, "quote_end": start + len(ZITAT),
            "arm_i": "Group E", "arm_k": "Group P",
            "kopf": zeile, "kopf_start": TEXT.index(zeile),
            "verifikation": "ok", "vergleich_gate": "ok",
            "entscheidung": review.FREIGEGEBEN}],
        "abstinenz": [],
    }
    return zustand, db


def test_n1_span_zeigt_die_fallzahl_im_kopf(tmp_path):
    zustand, db = _kopf_zustand(tmp_path)
    daten = review_ui._studie(zustand, str(tmp_path / "lauf.db"), "r1")
    a, b = daten["spans"]["n1"]
    assert a >= 0, "ohne Span kein Sprung auf n1"
    assert TEXT[a:b] == "60"
    # Der Span liegt im Tabellenkopf, nicht in der Wertzeile.
    assert TEXT[:a].count("\n") == 2
    assert a < daten["spans"]["quote"][0]


def test_n1_ohne_kopfzeile_bleibt_ohne_span(tmp_path):
    zustand, db = _kopf_zustand(tmp_path)
    del zustand["zeilen"][0]["kopf"]
    daten = review_ui._studie(zustand, str(tmp_path / "lauf.db"), "r1")
    assert daten["spans"]["n1"] == [-1, -1]


def test_fallzahlmarke_landet_in_der_kopfzeile(tmp_path):
    zustand, db = _kopf_zustand(tmp_path)
    daten = review_ui._studie(zustand, str(tmp_path / "lauf.db"), "r1")
    html = daten["lese_html"]
    assert 'id="ziel-n1"' in html
    # Die Wertzeile bleibt die Zitatzeile: die Fallzahl faerbt sie nicht ein.
    assert html.count('class="hl-quote"') == 1
    assert 'data-rolle="kopf"' in html
    assert 'class="kandidat"' not in html


# --------------------------------------------- Prozent-Rueckrechnung (Vorschlag)

def test_prozent_rueckrechnung_aus_gedruckten_werten():
    v = review_ui.prozent_rueckrechnung(
        "| Incidence of delirium | 1 (2.27%) | 5 (11.63%) | 0.194 |")
    assert v is not None
    assert (v["e1"], v["n1"], v["e2"], v["n2"]) == (1, 44, 5, 43)
    assert "n = round(E / p%)" in v["herleitung"]
    assert "Armnamen" in v["herleitung"]


def test_prozent_rueckrechnung_ohne_rueckprobe_abstinent():
    # 2/3 sind 66,67 % - gedruckt stehen 66,6 %: Abstand 0,07 > 0,05.
    assert review_ui.prozent_rueckrechnung(
        "| Delir | 2 (66.6%) | 1 (33.4%) | 0.9 |") is None
    # Ohne zwei Prozentzellen gibt es keinen Vorschlag.
    assert review_ui.prozent_rueckrechnung("| Delir | 11 | 14 | 0.5 |") is None


def test_kandidaten_zeigen_vorschlag_ohne_armkopf(tmp_path):
    text = ("# Studie\n\n| Outcome | Gruppe A | Gruppe B | P |\n"
            "| Incidence of delirium | 1 (2.27%) | 5 (11.63%) | 0.194 |\n")
    pico = {"intervention": "dexmedetomidine", "comparison": "placebo",
            "outcome": "delirium"}
    kandidaten = review_ui._kandidaten(text, pico, None)
    raus = [k for k in kandidaten if k.get("vorschlag")]
    assert len(raus) == 1
    assert raus[0]["n1"] == 44 and raus[0]["n2"] == 43
    assert raus[0]["rolle"] == "Vorschlag (Prüfung nötig)"
    assert raus[0]["start"] == text.index("| Incidence")


def test_ereignisse_prosa_liest_zahlen_aus_dem_text():
    from research_agent.meta.literature import pico_begriffe
    from research_agent.meta.reading import ereignisse_prosa
    begriffe = pico_begriffe({"intervention": "Dexmedetomidine",
                              "comparison": "Placebo",
                              "outcome": "Postoperative delirium (POD)"})
    text = ("The dexmedetomidine group had a lower incidence of POD than the "
            "placebo group (10.3% [12/116] vs 20.7% [24/116]).\n")
    treffer = ereignisse_prosa(text, begriffe)
    assert len(treffer) == 1
    v = treffer[0]
    assert (v["e1"], v["n1"], v["e2"], v["n2"]) == (12, 116, 24, 116)
    assert v["vorschlag"] is True
    assert text[v["start"]:v["ende"]] == v["quote"]
    # Ohne Armnamen bleibt die Zeile ungelesen.
    assert ereignisse_prosa("POD 12/116 vs 24/116.\n", begriffe) == []


def test_abstinenz_mit_vorschlag_hat_eigenen_filter():
    zustand = {"zeilen": [], "abstinenz": [
        {"source_id": "PMC9", "grund": "keine Armzahl",
         "vorschlag": {"e1": 1, "n1": 44, "e2": 5, "n2": 43,
                        "quote": "| x |", "start": 0, "ende": 5}},
        {"source_id": "PMC8", "grund": "kein Text"}]}
    eintraege = {e["pmcid"]: e for e in review_ui._eintraege(zustand)}
    assert eintraege["PMC9"]["filter"] == "vorschlag"
    assert eintraege["PMC9"]["status"] == "vorschlag"
    assert eintraege["PMC8"]["filter"] == "abstinenz"


# ----------------------------------------------------------- Bausteine pur
def test_multipart_zerlegung_und_endungen():
    rumpf, art = _multipart([("dateien", "a.md", b"# Titel\nText")])
    felder = review_upload.zerlege_multipart(rumpf, art)
    assert len(felder) == 1 and felder[0]["dateiname"] == "a.md"
    assert felder[0]["daten"] == b"# Titel\nText"
    text, kind, fehler = review_upload.text_aus_datei("a.md", b"# Titel\nText")
    assert (kind, fehler) == ("markdown", "") and text.startswith("# Titel")
    _, _, fehler = review_upload.text_aus_datei("a.docx", b"x")
    assert "nicht unterstuetzt" in fehler


# ------------------------------ Entscheidung: Zeitstempel und Begruendung
def _entscheidungs_lauf(tmp_path):
    """Lauf mit drei sauberen Zeilen und einer Zeile mit Pruefbefund."""
    (tmp_path / "berichte").mkdir(parents=True)
    db = Database(str(tmp_path / "lauf.db"))
    db.save_source_text("q1", TEXT, kind="text", origin_url="", sections=[])
    start = TEXT.index(ZITAT)

    def zeile(row_id, n1=60):
        return {"row_id": row_id, "text_id": "q1", "pmcid": row_id,
                "titel": row_id, "outcome": "delirium",
                "events": 6, "n_treatment": n1, "events_control": 12,
                "n_control": 60, "quote": ZITAT,
                "quote_start": start, "quote_end": start + len(ZITAT),
                "verifikation": "ok", "vergleich_gate": "ok",
                "entscheidung": review.OFFEN}

    zustand = {
        "lauf": "Entscheidungs-Test", "modus": "hybrid",
        "status": review.STATUS_WARTET,
        "pico": {"population": "Older adults", "intervention": "esketamine",
                 "comparison": "placebo", "outcome": "delirium innerhalb drei Tage"},
        "zeilen": [zeile("sauber"), zeile("bearbeitet"), zeile("abgelehnt"),
                   zeile("befund", n1=62)],
        "abstinenz": [],
    }
    review.schreibe_review(tmp_path, zustand)
    info = review_ui.starte(tmp_path, None, lauf="Entscheidungs-Test",
                            db_pfad=str(tmp_path / "lauf.db"), port=0,
                            blockierend=False, log=lambda *_: None)
    return tmp_path, info


def _post_json(url, daten):
    import urllib.error
    import urllib.request

    anfrage = urllib.request.Request(
        url + "api/entscheidung", data=json.dumps(daten).encode("utf-8"),
        method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=20) as antwort:
            return antwort.status, json.loads(antwort.read().decode("utf-8"))
    except urllib.error.HTTPError as fehler:
        return fehler.code, json.loads(fehler.read().decode("utf-8"))


def _zeitstempel(wert):
    from datetime import datetime, timezone

    assert wert, "entschieden_am fehlt"
    zeit = datetime.fromisoformat(str(wert))
    assert zeit.tzinfo is not None
    assert zeit.utcoffset().total_seconds() == 0, "kein UTC-Offset"
    assert abs((datetime.now(timezone.utc) - zeit).total_seconds()) < 300


def test_jede_entscheidung_schreibt_utc_zeitstempel(tmp_path):
    basis, info = _entscheidungs_lauf(tmp_path)
    faelle = (("sauber", review.FREIGEGEBEN),
              ("bearbeitet", review.BEARBEITET),
              ("abgelehnt", review.ABGELEHNT))
    try:
        for row_id, entscheidung in faelle:
            koerper = {"row_id": row_id, "entscheidung": entscheidung}
            if entscheidung == review.BEARBEITET:
                koerper.update({"events": 6, "n_treatment": 60,
                                "events_control": 12, "n_control": 60,
                                "quote": ZITAT})
            if entscheidung == review.ABGELEHNT:
                koerper["grund"] = "falscher Vergleich"
            status, ergebnis = _post_json(info["url"], koerper)
            assert status == 200, ergebnis
    finally:
        review_ui.stoppe(info.get("server"))
    nach = {z["row_id"]: z for z in review.lade_review(basis)["zeilen"]}
    for row_id, entscheidung in faelle:
        assert nach[row_id]["entscheidung"] == entscheidung
        _zeitstempel(nach[row_id]["entschieden_am"])


def test_ueberstimmen_mit_einem_zeichen_bleibt_gesperrt(tmp_path):
    basis, info = _entscheidungs_lauf(tmp_path)
    try:
        status, ergebnis = _post_json(info["url"], {
            "row_id": "befund", "entscheidung": review.FREIGEGEBEN,
            "trotz_befund": True, "notiz": "n"})
        assert status == 409 and ergebnis["sperre"] is True, ergebnis
        assert ergebnis["min_zeichen"] == 15
        assert "mindestens 15" in ergebnis["fehler"]
    finally:
        review_ui.stoppe(info.get("server"))
    zeile = next(z for z in review.lade_review(basis)["zeilen"]
                 if z["row_id"] == "befund")
    assert zeile["entscheidung"] == review.OFFEN
    assert "befund_ueberstimmt" not in zeile
    assert zeile.get("entschieden_am") is None


def test_ueberstimmen_mit_begruendung_gibt_frei(tmp_path):
    basis, info = _entscheidungs_lauf(tmp_path)
    begruendung = "Kopfzahl 62 ist ein Tippfehler im Fliesstext"
    try:
        status, ergebnis = _post_json(info["url"], {
            "row_id": "befund", "entscheidung": review.FREIGEGEBEN,
            "trotz_befund": True, "notiz": begruendung})
        assert status == 200, ergebnis
        assert ergebnis["pool"]["k"] == 1
    finally:
        review_ui.stoppe(info.get("server"))
    zeile = next(z for z in review.lade_review(basis)["zeilen"]
                 if z["row_id"] == "befund")
    assert zeile["entscheidung"] == review.FREIGEGEBEN
    assert zeile["befund_ueberstimmt"] == begruendung
    _zeitstempel(zeile["entschieden_am"])


def test_sperre_verlangt_15_zeichen_begruendung():
    pruefung = {"befunde": [{"stufe": "fehler", "code": "n_abweichung",
                             "text": "Fallzahl passt nicht zum Kopf"}]}
    kurz = review_ui._sperre(pruefung, {"trotz_befund": True,
                                        "notiz": "x" * 14})
    assert kurz and kurz["sperre"] is True and kurz["min_zeichen"] == 15
    assert review_ui._sperre(pruefung, {"trotz_befund": True,
                                        "notiz": "x" * 15}) is None
    assert review_ui._sperre(None, {}) is None


# ------------------------------------ Stellen der einzelnen Vorschlagszahlen

VORSCHLAG_TEXT = ("Delirium nach Esketamin\n\n"
                  "| Gruppe A (n = 92) | Gruppe B (n = 92) |\n"
                  "| Delirium | 19 (20.7%) | 46 (50.0%) |\n")
VORSCHLAG_QUOTE = "| Delirium | 19 (20.7%) | 46 (50.0%) |"


def _vorschlag_daten():
    start = VORSCHLAG_TEXT.index(VORSCHLAG_QUOTE)
    return {"e1": 19, "n1": 92, "e2": 46, "n2": 92,
            "quote": VORSCHLAG_QUOTE, "start": start,
            "ende": start + len(VORSCHLAG_QUOTE)}


def test_vorschlag_zahlen_haben_eigene_stellen():
    stellen = review_ui._vorschlag_stellen(VORSCHLAG_TEXT, _vorschlag_daten())
    a, b = stellen["e1"]
    assert VORSCHLAG_TEXT[a:b] == "19"
    a, b = stellen["e2"]
    assert VORSCHLAG_TEXT[a:b] == "46"
    # 92 ist gerechnet: im Beleg steht keine 92, also keine erfundene Stelle.
    assert stellen["n1"] == [-1, -1] and stellen["n2"] == [-1, -1]
    # Ein veralteter Start ist kein Grund fuer einen falschen Sprung.
    alt = dict(_vorschlag_daten(), start=-1, ende=-1)
    assert review_ui._vorschlag_stellen(VORSCHLAG_TEXT, alt)["e1"] == stellen["e1"]


def test_wertmarke_markiert_einzelne_zahl_im_absatz():
    text = "Die Gruppen hatten 19 (20.7%) und 46 (50.0%) Ereignisse.\n"
    a, c = text.index("19"), text.index("46")
    html = review_markdown.zu_html(text, [
        {"start": a, "ende": a + 2, "klasse": "wert", "id": "ziel-w-e1"},
        {"start": c, "ende": c + 2, "klasse": "wert", "id": "ziel-w-e2"}])
    assert html.count('class="ziel wert"') == 2
    assert 'id="ziel-w-e1"' in html and 'id="ziel-w-e2"' in html


# -------------------------------------- Vorschau: Literatur, Gewichte, PRISMA

def _manuskript_analyse():
    return {
        "usable": [
            {"label": "pmc:PMC1", "source_id": "pmc:PMC1", "est": -0.45,
             "se": 0.20, "events": 12, "n_treatment": 116,
             "events_control": 24, "n_control": 116,
             "outcome": "Delirium", "quote": "12 (10.3) / 24 (20.7)",
             "quote_start": 10, "freigabe": "Mensch"},
            {"label": "pmc:PMC2", "source_id": "pmc:PMC2", "est": -0.30,
             "se": 0.25, "events": 5, "n_treatment": 35,
             "events_control": 13, "n_control": 35,
             "outcome": "Delirium", "quote": "5 (14.3) / 13 (37.1)",
             "quote_start": 40, "freigabe": "Mensch"},
        ],
        "pool_reml": {"k": 2, "pooled": -0.38, "se": 0.13,
                      "ci_low": -0.63, "ci_high": -0.13,
                      "hksj_low": -0.9, "hksj_high": 0.1, "se_hksj": 0.2,
                      "tau2_reml": 0.0, "tau": 0.0, "i2": 0.0,
                      "q": 0.2, "df": 1, "p_q": 0.6},
        "gewichte": {"pmc:PMC1": 60.9, "pmc:PMC2": 39.1},
        "validierung": {"status": "ok", "blockers": [], "warnings": []},
    }


def _manuskript_lauf():
    return {
        "topic": "Testthema", "forschungsfrage": "Senkt X das Delirium?",
        "modus": "hybrid", "treffer_gesamt": 12, "exportiert": 9,
        "kandidaten": [
            {"pmcid": "PMC1", "pmid": "111", "doi": "10.1000/a",
             "title": "Erste Studie", "year": 2021, "journal": "Journal A",
             "authors": "Alam M, Shakeri A, Khorsand A, Nasseri K."},
            {"pmcid": "PMC2", "pmid": "222", "doi": "10.1000/b",
             "title": "Zweite Studie", "year": 2019, "journal": "Journal B",
             "authors": "Beispiel B."},
        ],
        "gatekeeper": [
            {"pmcid": "PMC1", "vorpruefung": "pruefen",
             "anzahl_treffer": 1, "eingeschlossen": True},
            {"pmcid": "PMC2", "vorpruefung": "pruefen",
             "anzahl_treffer": 1, "eingeschlossen": True},
            {"pmcid": "PMC3", "vorpruefung": "pruefen",
             "anzahl_treffer": 0, "eingeschlossen": False},
        ],
        "freigaben": {"mensch": 2, "automatisch": 0},
        "verzeichnis": "data/meta_nachbau/test",
    }


def test_manuskript_literatur_jahr_und_gewichte_ohne_platzhalter():
    from research_agent.meta import manuscript

    text = manuscript.manuskript_text(
        _manuskript_analyse(), _manuskript_lauf(), {}, "Testthema",
        "Senkt X das Delirium?",
        {"intervention": "X", "comparison": "Placebo", "outcome": "Delirium"})
    assert ("S01. Alam M, Shakeri A, Khorsand A, et al. (2021). Erste Studie. "
            "*Journal A*. DOI: 10.1000/a; PMCID: PMC1; PMID: 111.") in text
    assert "S02. Beispiel B (2019). Zweite Studie. *Journal B*." in text
    assert "*-*" not in text and "DOI: nicht angegeben" not in text
    # Das Jahr steht auch in Tabelle 1.
    tabelle = text[text.index("### 3.2"):text.index("### 3.3")]
    assert "| 2021 |" in tabelle and "| 2019 |" in tabelle
    # Gewichte mit einer Nachkommastelle, Summe 100,0.
    synthese = text[text.index("### 3.3"):text.index("### 3.4")]
    assert "| 60,9 |" in synthese and "| 39,1 |" in synthese
    assert "| 100,0 |" in synthese
    # Der Tippfehler aus Abschnitt 8 ist weg.
    assert "Screensung" not in text and "Screening" in text


def test_manuskript_ohne_metadaten_benennt_die_luecke():
    from research_agent.meta import manuscript

    lauf = _manuskript_lauf()
    lauf["kandidaten"] = []
    text = manuscript.manuskript_text(
        _manuskript_analyse(), lauf, {}, "Testthema", "Senkt X das Delirium?", {})
    zeile = next(z for z in text.splitlines() if z.startswith("S01. "))
    assert "PMC1" in zeile and "im Lauf nicht gespeichert" in zeile
    assert "*-" not in zeile and " - " not in zeile
    tabelle = text[text.index("### 3.2"):text.index("### 3.3")]
    assert "nicht erfasst" in tabelle


def test_vorschau_gewichte_summe_100_komma_eins():
    zeilen = [{"source_id": "pmc:A", "se": 0.2},
              {"source_id": "pmc:B", "se": 0.3},
              {"source_id": "pmc:C", "se": 0.7}]
    gewichte = review_ui._gewichte_prozent(zeilen, 0.0)
    assert round(sum(gewichte.values()), 1) == 100.0
    assert all(abs(w * 10 - round(w * 10)) < 1e-9 for w in gewichte.values())
    assert review_ui._gewichte_prozent(zeilen, None) == {}


def test_vorschau_prisma_zaehler_aus_review_json():
    zustand = {
        "lauf": "Vorschau-Test", "modus": "hybrid",
        "forschungsfrage": "Senkt X das Delirium?",
        "pico": {"intervention": "X", "comparison": "Placebo",
                 "outcome": "Delirium"},
        "suche": {"q1": "X AND delirium", "q1_treffer": 12},
        "zeilen": [
            {"pmcid": "PMC1", "events": 12, "n_treatment": 116,
             "events_control": 24, "n_control": 116, "outcome": "Delirium",
             "quote": "12 (10.3) / 24 (20.7)", "titel": "Erste Studie",
             "entscheidung": review.FREIGEGEBEN},
            {"pmcid": "PMC2", "events": 5, "n_treatment": 35,
             "events_control": 13, "n_control": 35, "outcome": "Delirium",
             "quote": "5 (14.3) / 13 (37.1)", "titel": "Zweite Studie",
             "entscheidung": review.FREIGEGEBEN},
        ],
        "abstinenz": [{"source_id": "PMC3", "pmcid": "PMC3",
                       "titel": "PMC3", "grund": "keine Tabellenzeile"}],
    }
    text = review_ui._vorschau(zustand, None)["markdown"]
    assert "| Identifizierte Datensätze (beide Abfragen) | 12 |" in text
    assert "| Identifizierte Datensätze | 12 |" not in text
    assert "| Exportiert und auf Titel/Abstract gescreent | 3 |" in text
    assert "| Volltexte lokal geprüft | 3 |" in text
    assert ("| Ausgeschlossen im Volltext: keine gedruckten 2x2-Zahlen | 1 |"
            in text)
    assert "| Nach Volltextprüfung geeignet | 2 |" in text
    assert "| Eingeschlossen und gelesen | 2 |" in text
    assert "Rechenprobe des Flusses" in text
    assert "| Gepoolt | 2 |" in text
    literatur = text[text.index("## 6."):text.index("## 7.")]
    assert "Erste Studie" in literatur and "PMC1" in literatur
    assert "*-*" not in literatur
    synthese = text[text.index("### 3.3"):text.index("### 3.4")]
    assert "| 100,0 |" in synthese


def test_vorschlag_setzt_zahlenmarken_in_der_leseansicht(tmp_path):
    db_pfad = str(tmp_path / "lauf.db")
    db = Database(db_pfad)
    db.save_source_text("v1", VORSCHLAG_TEXT, kind="text", origin_url="",
                        sections=[])
    zustand = {
        "lauf": "Vorschlag-Test", "modus": "hybrid",
        "status": review.STATUS_WARTET,
        "pico": {"intervention": "eskettamin", "comparison": "placebo",
                 "outcome": "delirium"},
        "zeilen": [],
        "abstinenz": [{"source_id": "PMC9", "pmcid": "PMC9",
                       "titel": "PMC9", "text_id": "v1",
                       "grund": "keine Tabellenzeile",
                       "vorschlag": _vorschlag_daten()}],
    }
    daten = review_ui._studie(zustand, db_pfad, "abs:PMC9")
    v = daten["vorschlag"]
    assert VORSCHLAG_TEXT[slice(*v["stellen"]["e1"])] == "19"
    assert v["stellen"]["n1"] == [-1, -1]
    html = daten["lese_html"]
    assert 'id="ziel-w-e1"' in html and 'id="ziel-w-e2"' in html
    assert 'class="ziel wert"' in html


# ------------------------------------------------------- Standard-Abschluss
def test_standard_abschluss_ohne_callback_schreibt_bericht(tmp_path):
    """Ohne Callback ist "Finalisieren" der Abschluss, kein Hinweis.

    Der Standard-Abschluss pooled die freigegebenen Zeilen, schreibt
    `analyse.json` und den Volltext und liefert die Kennzahlen fuer die
    Abschlussseite. R bleibt hier aus: der Test haengt nicht an R.
    """
    basis, info = _vorschau_anlegen(tmp_path)
    try:
        ergebnis = review_ui._standard_abschluss(basis, str(basis / "lauf.db"),
                                                 mit_r=False)
        berichte = basis / "berichte"
        assert (berichte / "analyse.json").exists()
        assert (berichte / "metaanalyse_volltext.md").exists()
        assert ergebnis["k"] == 2
        assert ergebnis["g"] is not None
        assert ergebnis["ci_low"] is not None and ergebnis["ci_high"] is not None
        assert ergebnis["r_abweichung"] is None
        assert "nicht angefordert" in ergebnis["r_hinweis"]
        analyse = json.loads((berichte / "analyse.json").read_text(encoding="utf-8"))
        assert len(analyse["usable"]) == 2

        # Die Abschlussseite zeigt die Zahlen und die drei Downloads.
        seite = review_ui._ergebnis_seite(ergebnis)
        assert "Zurück zur Übersicht" in seite
        for name in review_ui.ABSCHLUSS_DATEIEN:
            assert "/abschluss/%s" % name in seite
        assert review_ui._zahl(ergebnis["g"], 3) in seite
        assert "R `metafor` Gegenrechnung: nicht gerechnet" in seite

        # Und der Server liefert die Dateien aus (kein rohes JSON mehr).
        markdown = _get(info["url"] + "abschluss/metaanalyse_volltext.md")
        assert "# " in markdown
        html_text = _get(info["url"] + "abschluss/metaanalyse_volltext.html")
        assert "<html" in html_text.lower()
    finally:
        review_ui.stoppe(info.get("server"))


def test_abschlussseite_bringt_die_dateien_mit_wenn_der_server_endet(tmp_path):
    import base64
    import re as _re

    b = tmp_path / "berichte"
    b.mkdir()
    (b / "metaanalyse_volltext.md").write_text("# Bericht \u00e4", encoding="utf-8")
    (b / "analyse.json").write_text("{}", encoding="utf-8")
    (b / "lauf_ergebnis.json").write_text(json.dumps(
        {"gepoolt": 13, "r": 0.361, "g": None, "max_abweichung_r": 1.3e-06}), encoding="utf-8")
    seite = review_ui._ergebnis_seite({"gepoolt": 13, "g": None}, tmp_path)
    assert "/abschluss/" not in seite and "Server l\u00e4uft weiter" not in seite
    assert "nicht gerechnet" not in seite and "0,361" in seite.replace(".", ",")
    dateien = dict(_re.findall(r'download="([^"]+)" href="data:[^,]+,([^"]+)"', seite))
    assert set(dateien) == set(review_ui.ABSCHLUSS_DATEIEN)
    assert base64.b64decode(dateien["metaanalyse_volltext.md"]).decode("utf-8") == "# Bericht \u00e4"
    assert "download=" not in review_ui._ergebnis_seite({"gepoolt": 1, "pool_dirty": ["x"]}, tmp_path)
