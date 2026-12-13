"""Plausibilitaetspruefung der Review-Workbench (Fehlerbilder der UI-Demo).

Die Tabellen sind synthetisch, bilden aber die drei Fehler nach, die am
2026-12-11 im Korpus `ui_demo_20261210` gefunden wurden: vertauschte Arme bei
verschobener Zelle, aus Prozenten gerundete Fallzahlen statt gedrucktem n,
aktiver Komparator statt Placebo - dazu Nicht-Ereignis- und Uebersichtszeilen.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from research_agent.database import Database
from research_agent.meta import review
from research_agent.meta.review_pruefung import hat_fehler, pruefe_zeile, tabellen_kopf

PICO = {"intervention": "Dexmedetomidine", "comparison": "Placebo",
        "outcome": "Postoperative delirium"}


def _codes(p):
    return {b["code"] for b in p["befunde"]}


def _start(text, zeile):
    return text.index(zeile)


def test_verschobene_zelle_prozentprobe_findet_vertauschte_arme():
    text = ("Table 2\nDelirium\n"
            "|  | Placebo Group n=412 | Dexmedetomidine Group n=422 | P value |\n"
            "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |\n")
    zeile = "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |"
    p = pruefe_zeile(text, _start(text, zeile),
                     {"e1": 32, "n1": 410, "e2": 17, "n2": 425}, PICO, zeile)
    assert p["zuordnung"].startswith("Prozentprobe")
    assert {"arme_vertauscht", "n_abweichung"} <= _codes(p)
    assert p["korrektur"] == {"e1": 17, "n1": 422, "e2": 32, "n2": 412,
                              "arm_i": "Dexmedetomidine Group",
                              "arm_k": "Placebo Group"}
    # Mit den Kopfwerten ist die Zeile sauber.
    sauber = pruefe_zeile(text, _start(text, zeile),
                          {"e1": 17, "n1": 422, "e2": 32, "n2": 412}, PICO, zeile)
    assert not hat_fehler(sauber)


def test_aktiver_komparator_ist_fehler_ohne_korrektur():
    text = ("Table 2\n"
            "|  | Midazolam group (n = 73) | Dexmedetomidine group (n = 72) | P |\n"
            "| Incidence of POD [n (%)] | 20 (27%) | 10 (13%) | 0.045 |\n")
    zeile = "| Incidence of POD [n (%)] | 20 (27%) | 10 (13%) | 0.045 |"
    p = pruefe_zeile(text, _start(text, zeile),
                     {"e1": 20, "n1": 74, "e2": 10, "n2": 77}, PICO, zeile)
    assert {"komparator", "n_abweichung"} <= _codes(p)
    assert p["zuordnung"].startswith("Spaltenposition")
    assert p["korrektur"] is None


def test_legende_in_klammern_loest_gruppencodes_auf():
    text = ("Patients received dexmedetomidine (Group D) or placebo (Group C).\n\n"
            "Table 3\n"
            "| Delirium Severity | Group D(n = 92) | Group C(n = 91) |\n"
            "| No Delirium (0) | 83 (90.2%) | 72 (79.1%) |\n"
            "| Delirium | 9 (9.8%) | 19 (20.9%) |\n")
    nein = "| No Delirium (0) | 83 (90.2%) | 72 (79.1%) |"
    p = pruefe_zeile(text, _start(text, nein),
                     {"e1": 83, "n1": 92, "e2": 72, "n2": 91}, PICO, nein)
    assert "nicht_ereignis" in _codes(p)
    assert [a["rolle"] for a in p["arme"]] == ["i", "k"]
    assert p["korrektur"] is None
    ja = "| Delirium | 9 (9.8%) | 19 (20.9%) |"
    p = pruefe_zeile(text, _start(text, ja),
                     {"e1": 9, "n1": 92, "e2": 19, "n2": 91}, PICO, ja)
    assert not hat_fehler(p), p["befunde"]


def test_datenzeile_mit_n_ist_kein_kopf():
    text = ("| Variables | Dexmedetomidine Group (n = 92) | Control Group (n = 92) | P |\n"
            "| Per-protocol | 20 (22.0) (n = 91) | 34 (38.2) (n = 89) | 0.018 |\n"
            "| Incidence of delirium | 19 (20.7%) | 46 (50.0%) | <0.001 |\n")
    zeile = "| Incidence of delirium | 19 (20.7%) | 46 (50.0%) | <0.001 |"
    kopf = tabellen_kopf(text, _start(text, zeile))
    assert [a["n"] for a in kopf["arme"]] == [92, 92]


def test_uebersichtszeile_ist_fehler():
    text = ("Table 3 Outcomes of RCTs\n"
            "| Author (Year) | OFA Group | OBA Group | P |\n"
            "| Ye et al., 2024 | 7 (11.7%) | 9 (14.8%) | 0.616 |\n")
    zeile = "| Ye et al., 2024 | 7 (11.7%) | 9 (14.8%) | 0.616 |"
    p = pruefe_zeile(text, _start(text, zeile),
                     {"e1": 7, "n1": 60, "e2": 9, "n2": 61}, PICO, zeile)
    assert "uebersicht" in _codes(p)


def test_prosa_ohne_komparator_ist_nur_warnung():
    text = "Delirium occurred in 7 of 47 patients versus 17 of 49 patients."
    p = pruefe_zeile(text, 0, {"e1": 7, "n1": 47, "e2": 17, "n2": 49}, PICO, text)
    assert _codes(p) == {"komparator_prosa"} and not hat_fehler(p)


# ------------------------------------------------------------- API-Sperre
def _post(url, pfad, daten):
    anfrage = urllib.request.Request(
        url + pfad, data=json.dumps(daten).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=30) as antwort:
            return antwort.status, json.loads(antwort.read().decode("utf-8"))
    except urllib.error.HTTPError as fehler:
        return fehler.code, json.loads(fehler.read().decode("utf-8"))


def test_api_sperrt_fehlerhafte_freigabe_und_erlaubt_begruendung(tmp_path):
    from research_agent.meta import review_ui

    (tmp_path / "berichte").mkdir(parents=True)
    text = ("Table 2\n"
            "|  | Placebo Group n=412 | Dexmedetomidine Group n=422 | P value |\n"
            "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |\n")
    zeile = "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |"
    db = Database(str(tmp_path / "lauf.db"))
    db.save_source_text("t1", text, kind="xml", origin_url="", sections=[])
    review.schreibe_review(tmp_path, {
        "lauf": "Pruefung", "modus": "hybrid", "status": review.STATUS_WARTET,
        "pico": PICO, "zeilen": [],
        "abstinenz": [{"source_id": "PMC1", "pmcid": "PMC1", "text_id": "t1",
                       "grund": "keine Zeile"}]})
    info = review_ui.starte(tmp_path, None, lauf="Pruefung",
                            db_pfad=str(tmp_path / "lauf.db"), port=0,
                            blockierend=False, log=lambda *_: None)
    koerper = {"source_id": "PMC1", "text_id": "t1", "pmcid": "PMC1",
               "events": 32, "n_treatment": 410, "events_control": 17,
               "n_control": 425, "quote": zeile}
    try:
        status, antwort = _post(info["url"], "api/zeile", koerper)
        assert status == 409 and antwort["sperre"]
        assert antwort["korrektur"]["e1"] == 17
        # Ohne Begruendung bleibt die Sperre, auch mit trotz_befund.
        status, _ = _post(info["url"], "api/zeile", dict(koerper, trotz_befund=True))
        assert status == 409
        # Live-Pruefung liefert dieselben Befunde.
        status, p = _post(info["url"], "api/pruefung", {
            "text_id": "t1", "quote": zeile, "e1": 17, "n1": 422,
            "e2": 32, "n2": 412})
        assert status == 200 and not hat_fehler(p)
        # Korrigierte Werte gehen durch.
        status, antwort = _post(info["url"], "api/zeile", dict(
            koerper, events=17, n_treatment=422, events_control=32, n_control=412))
        assert status == 200 and antwort["row_id"] == "manuell-PMC1"
        # Eine zu kurze Begruendung ueberstimmt die Sperre nicht.
        status, _ = _post(info["url"], "api/zeile", dict(
            koerper, trotz_befund=True, notiz="Testfall"))
        assert status == 409
        # Zweite Zeile derselben Studie: eigene ID, mit Begruendung ueberstimmt.
        status, antwort = _post(info["url"], "api/zeile", dict(
            koerper, trotz_befund=True,
            notiz="Testfall: Rundungsfehler im Tabellenkopf"))
        assert status == 200 and antwort["row_id"] == "manuell-PMC1-2"
        assert antwort["pool"]["mit_befund"] == 0
    finally:
        review_ui.stoppe(info.get("server"))
    zeilen = review.lade_review(tmp_path)["zeilen"]
    assert [z["row_id"] for z in zeilen] == ["manuell-PMC1", "manuell-PMC1-2"]
    assert zeilen[1]["befund_ueberstimmt"] == (
        "Testfall: Rundungsfehler im Tabellenkopf")
    assert any(b["code"] == "arme_vertauscht" for b in zeilen[1]["pruefung_befunde"])


def test_leseansicht_behaelt_leere_kopfzelle_und_markiert_schiefe_zeile():
    from research_agent.meta import review_markdown

    text = ("|  | Propofol Group n=412 | Dexmedetomidine Group n=422 | P value |\n"
            "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |\n"
            "| Headache | 14 | 7 | 0.04 |\n")
    html_text = review_markdown.zu_html(text)
    kopf = html_text.split("<thead>")[1].split("</thead>")[0]
    assert kopf.count("<th>") == 4 and "<th></th>" in kopf
    zeilen = html_text.split("<tbody>")[1].split("</tr>")
    assert "data-schief" in zeilen[0] and "data-schief" not in zeilen[1]


def test_herkunft_erkennt_rueckrechnung_und_empfiehlt_klartext():
    text = ("Table 2\n"
            "|  | Propofol Group n=412 | Dexmedetomidine Group n=422 | P value |\n"
            "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |\n")
    zeile = "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |"
    p = pruefe_zeile(text, _start(text, zeile),
                     {"e1": 32, "n1": 410, "e2": 17, "n2": 425}, PICO, zeile)
    assert p["felder"]["e1"]["status"] == "gedruckt"
    assert p["felder"]["n1"]["status"] == "gerechnet"
    assert p["felder"]["n1"]["soll"] == 412
    assert "32 / 7,8 %" in p["felder"]["n1"]["text"]
    assert p["felder"]["n2"]["soll"] == 422 and "4,0 %" in p["felder"]["n2"]["text"]
    assert p["was_tun"]["aktion"] == "ablehnen"
    assert p["was_tun"]["grund"] == "falscher_vergleich"
    assert p["was_tun"]["verbessern"]


def test_was_tun_kopfwerte_bei_vertauschten_armen():
    text = ("Table 2\n"
            "|  | Placebo Group n=412 | Dexmedetomidine Group n=422 | P value |\n"
            "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |\n")
    zeile = "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |"
    p = pruefe_zeile(text, _start(text, zeile),
                     {"e1": 32, "n1": 410, "e2": 17, "n2": 425}, PICO, zeile)
    assert p["was_tun"]["aktion"] == "kopfwerte"
    ok = pruefe_zeile(text, _start(text, zeile),
                      {"e1": 17, "n1": 422, "e2": 32, "n2": 412}, PICO, zeile)
    assert ok["was_tun"]["stufe"] == "ok"


def test_lernsignale_ordnen_altbestand_dem_vorschlag_zu_und_speichern_grund(tmp_path):
    from research_agent.meta import review_ui

    (tmp_path / "berichte").mkdir(parents=True)
    text = ("Table 2\n"
            "|  | Propofol Group n=412 | Dexmedetomidine Group n=422 | P value |\n"
            "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |\n")
    zeile = "| Delirium |  | 32(7.8%) | 17(4.0%) | 0.021 |"
    db = Database(str(tmp_path / "lauf.db"))
    db.save_source_text("t1", text, kind="xml", origin_url="", sections=[])
    start = text.index(zeile)
    review.schreibe_review(tmp_path, {
        "lauf": "L", "modus": "hybrid", "status": review.STATUS_WARTET,
        "pico": PICO,
        "zeilen": [{"row_id": "manuell-PMC1", "source_id": "PMC1", "pmcid": "PMC1",
                    "text_id": "t1", "events": 32, "n_treatment": 410,
                    "events_control": 17, "n_control": 425, "quote": zeile,
                    "quote_start": start, "quote_end": start + len(zeile),
                    "herkunft": "manuell (Abstinenz-Studie)",
                    "entscheidung": review.BEARBEITET}],
        "abstinenz": [{"source_id": "PMC1", "pmcid": "PMC1", "text_id": "t1",
                       "vorschlag": {"e1": 32, "n1": 410, "e2": 17, "n2": 425,
                                     "quote": zeile, "start": start}}]})
    signale = review_ui.lernsignale(review.lade_review(tmp_path),
                                    str(tmp_path / "lauf.db"))
    assert signale["quellen"][0]["quelle"] == "Vorschlag (Rückrechnung aus Prozent)"
    assert signale["quellen"][0]["mit_fehler"] == 1
    assert {a["code"] for a in signale["fehlerarten"]} == {"komparator", "n_abweichung"}
    info = review_ui.starte(tmp_path, None, lauf="L", db_pfad=str(tmp_path / "lauf.db"),
                            port=0, blockierend=False, log=lambda *_: None)
    try:
        status, _ = _post(info["url"], "api/entscheidung", {
            "row_id": "manuell-PMC1", "entscheidung": review.ABGELEHNT,
            "grund": "falscher_vergleich"})
        assert status == 200
    finally:
        review_ui.stoppe(info.get("server"))
    gespeichert = review.lade_review(tmp_path)["zeilen"][0]
    assert gespeichert["ablehnungsgrund"] == "falscher_vergleich"
