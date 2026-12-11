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
        # Zweite Zeile derselben Studie: eigene ID, mit Begruendung ueberstimmt.
        status, antwort = _post(info["url"], "api/zeile", dict(
            koerper, trotz_befund=True, notiz="Testfall"))
        assert status == 200 and antwort["row_id"] == "manuell-PMC1-2"
        assert antwort["pool"]["mit_befund"] == 0
    finally:
        review_ui.stoppe(info.get("server"))
    zeilen = review.lade_review(tmp_path)["zeilen"]
    assert [z["row_id"] for z in zeilen] == ["manuell-PMC1", "manuell-PMC1-2"]
    assert zeilen[1]["befund_ueberstimmt"] == "Testfall"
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
