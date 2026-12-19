"""Agent: was der Mensch ausdruecklich verlangt, wird ausgefuehrt, sonst gefragt."""
from __future__ import annotations

import json

import pytest

from research_agent.meta import review
from research_agent.meta.copilot import agent as AG
from research_agent.meta.copilot import aktionen as A
from research_agent.meta.copilot import copilot_ui, dialog
from research_agent.tests.test_copilot_ui import (_args, _kein_cache, _volltext,  # noqa: F401
                                                  _zeile, lauf)


def _agent(lauf, nachricht, **mehr):
    return AG.Agent(verzeichnis=lauf, db_pfad="db", speicher=A.AktionsSpeicher(),
                    nachricht=nachricht, studie_text=lambda p: "Studie " + p, **mehr)


def _z(lauf, row="z1"):
    return next(z for z in review.lade_review(lauf)["zeilen"] if z["row_id"] == row)


def _aenderung(**mehr):
    return _args(source_quote="r = -0.54", n_quote="(n = 1269)", **mehr)


def test_auftrag_muss_in_der_nachricht_stehen():
    assert AG.ist_auftrag("trage  den Wert ein", "Bitte trage den Wert ein.")
    assert AG.ist_auftrag("ja", "Ja") and not AG.ist_auftrag("ja", "Welches Jahr?")
    assert not AG.ist_auftrag("aendere r", "Stimmt das?") and not AG.ist_auftrag("", "x")


def test_auftrag_wird_sofort_geschrieben_und_protokolliert(lauf, monkeypatch):
    _volltext(monkeypatch)
    r = _agent(lauf, "Aendere den Wert.").tue("update_study_row", _aenderung(auftrag="Aendere den Wert"))
    assert r["art"] == "ausgefuehrt" and _z(lauf)["effect"] == -0.54
    e = A.AuditLog(lauf).eintraege()[-1]
    assert e["approved_by"] == "human_instruction" and e["auftrag"] == "Aendere den Wert."


@pytest.mark.parametrize("auftrag", [None, "aendere sofort alles"])
def test_ohne_oder_mit_erfundenem_auftrag_nur_karte(lauf, monkeypatch, auftrag):
    _volltext(monkeypatch)
    mehr = {"auftrag": auftrag} if auftrag else {}
    r = _agent(lauf, "Stimmt das?").tue("update_study_row", _aenderung(**mehr))
    assert r["art"] == "karte" and _z(lauf)["effect"] == -0.7


def test_auftrag_ersetzt_keinen_beleg(lauf, monkeypatch):
    _volltext(monkeypatch)
    r = _agent(lauf, "setze n auf 400").tue("update_study_row", _args(
        n=400, source_quote="r = -0.54", auftrag="setze n auf 400"))
    assert r["art"] == "abgelehnt" and r["befohlen"] and _z(lauf)["n"] == 1200


def test_ausschluss_und_wieder_aufnehmen(lauf):
    a = _agent(lauf, "schliesse sie aus und nimm sie wieder auf")
    args = {"pmcid": "PMC1111", "reason": "Test", "auftrag": "schliesse sie aus"}
    assert a.tue("exclude_study", dict(args, exclusion_code="sonstiges"))["art"] == "ausgefuehrt"
    assert _z(lauf)["entscheidung"] == review.ABGELEHNT
    assert a.tue("include_study", dict(args, auftrag="nimm sie wieder auf"))["art"] == "ausgefuehrt"
    assert _z(lauf)["entscheidung"] == review.OFFEN and not _z(lauf)["ablehnungsgrund"]


def test_freigeben_und_poolen_nur_auf_auftrag(lauf, monkeypatch):
    monkeypatch.setattr(A, "_standard_pruefung", lambda *a: None)
    z = review.lade_review(lauf)
    z["zeilen"][0]["entscheidung"] = review.OFFEN
    review.schreibe_review(lauf, z)
    gestartet = []
    a = _agent(lauf, "gib frei und poole neu", poolen=lambda: (gestartet.append(1) or {"ok": True}, 202))
    assert a.tue("freigeben", {"pmcid": "PMC1111", "auftrag": "erfunden"})["art"] == "abgelehnt"
    assert a.tue("neu_poolen", {"auftrag": "erfunden"})["art"] == "abgelehnt" and not gestartet
    assert a.tue("freigeben", {"pmcid": "PMC1111", "auftrag": "gib frei"})["art"] == "ausgefuehrt"
    assert _z(lauf)["entscheidung"] == review.FREIGEGEBEN
    assert a.tue("neu_poolen", {"auftrag": "poole neu"})["art"] == "ausgefuehrt" and gestartet


def test_variablenwarnung(tmp_path):
    (tmp_path / "berichte").mkdir()
    (tmp_path / "berichte" / "begriffe.json").write_text(
        json.dumps({"outcome_phrasen": ["perceived stress", "PSS"]}), encoding="utf-8")
    pico = {"outcome": "perceived stress"}
    falsch = {"pmcid": "P", "quote": "|Emotional regulation|0.092|", "messung_notiz": {"y": "Emotional regulation"}}
    assert "Emotional regulation" in AG.variablen_warnung(tmp_path, pico, falsch)
    assert AG.variablen_warnung(tmp_path, pico, {"quote": "|Perceived stress|-0.076|"}) == ""


def _schleife(lauf, antworten, nachricht):
    gesehen, verlauf = [], []

    def llm(msgs):
        gesehen.append(msgs)
        return antworten.pop(0)
    erg = dialog.frage_stellen(review.lade_review(lauf), "PMC1111", nachricht, db_pfad="db",
                               verzeichnis=lauf, verlauf=verlauf, speicher=A.AktionsSpeicher(), llm_fn=llm)
    return erg, gesehen, verlauf


def test_schleife_liest_schreibt_und_berichtet(lauf, monkeypatch):
    _volltext(monkeypatch)
    erg, gesehen, _ = _schleife(lauf, [
        {"antwort": "Ich sehe nach.", "aktionen": [{"tool": "list_studies", "args": {}}]},
        {"antwort": "Ich schliesse aus.", "aktionen": [{"tool": "exclude_study", "args": {
            "pmcid": "PMC2222", "exclusion_code": "sonstiges", "reason": "x", "auftrag": "raus damit"}}]},
        {"antwort": "Erledigt ist der Ausschluss.", "aktionen": []}], "PMC2222: raus damit")
    assert len(gesehen) == 3 and "PMC2222:" in gesehen[1][-1]["content"]
    assert _z(lauf, "z2")["entscheidung"] == review.ABGELEHNT
    assert "Geschrieben laut System: PMC2222" in erg["antwort"] and len(erg["ausgefuehrt"]) == 1


def test_schleife_endet_bei_frage_und_merkt_sie_sich(lauf):
    erg, gesehen, verlauf = _schleife(lauf, [{"antwort": "Unklar.", "aktionen": [
        {"tool": "frage_nutzer", "args": {"frage": "Welcher Wert?", "optionen": ["A", "B"]}}]}], "mach")
    assert len(gesehen) == 1 and erg["frage"]["optionen"] == ["A", "B"]
    assert verlauf[-1]["frage"] == erg["frage"] and "Welcher Wert?" in verlauf[-1]["inhalt"]


def test_schleife_ist_begrenzt(lauf):
    antworten = [{"antwort": "weiter", "aktionen": [{"tool": "open_study", "args": {"pmcid": "PMC%d" % (1000 + i)}}]}
                 for i in range(20)]
    erg, gesehen, _ = _schleife(lauf, antworten, "lies alles")
    assert erg["ok"] and len(gesehen) == dialog.MAX_RUNDEN


def test_seite_hat_fragefenster():
    seite = copilot_ui.seite("L1")
    assert "zeigeFrage" in seite and "innerHTML" not in seite


def test_behauptung_ohne_aufruf_wird_nachgefragt_und_aufruf_kommt_in_den_verlauf(lauf):
    ruf = '@@AKTIONEN\n[{"tool": "exclude_study", "args": {"pmcid": "PMC2222", "exclusion_code": "sonstiges", "reason": "x", "auftrag": "raus damit"}}]'
    erg, gesehen, verlauf = _schleife(lauf, [iter(["Ich habe die Studie ausgeschlossen."]), iter([ruf]),
                                             iter(["Fertig."])], "raus damit")
    assert "kein Werkzeug" in gesehen[1][-1]["content"] and erg["ausgefuehrt"]
    spaeter = dialog.baue_nachrichten(dialog.kontext.lade_kontext(
        review.lade_review(lauf), "PMC1111", "db", lauf), verlauf, "und?")
    assert any("@@AKTIONEN" in m["content"] and "exclude_study" in m["content"] for m in spaeter[3:-1])
    assert any(m["content"].startswith("ERGEBNIS") for m in spaeter)


def test_behauptung_bleibt_ohne_aufruf_dann_sagt_es_das_system(lauf):
    erg, _, _ = _schleife(lauf, [iter(["Die Zeile ist freigegeben."]), iter(["keine"])], "gib frei")
    assert "nichts geschrieben" in erg["antwort"] and not erg["ausgefuehrt"]


def test_befund_wird_nur_auf_ausdruecklichen_wunsch_ueberstimmt(lauf, monkeypatch):
    monkeypatch.setattr(A, "_standard_pruefung",
                        lambda z, p, form, db: None if form["trotz_befund"] else {"fehler": "Befund"})
    z = review.lade_review(lauf)
    z["zeilen"][0]["entscheidung"] = review.OFFEN
    review.schreibe_review(lauf, z)
    args = {"pmcid": "PMC1111", "trotz_befund": True, "notiz": "x"}
    r = _agent(lauf, "Gib die Zeile frei").tue("freigeben", dict(args, auftrag="Gib die Zeile frei"))
    assert r["art"] == "abgelehnt" and _z(lauf)["entscheidung"] == review.OFFEN
    r = _agent(lauf, "Gib sie trotz Befund frei").tue("freigeben", dict(args, auftrag="trotz Befund frei"))
    assert r["art"] == "ausgefuehrt"


def test_aufruf_ohne_marke_wird_erkannt_und_nicht_gezeigt():
    ruf = '[{"tool": "exclude_study", "args": {"pmcid": "PMC2222"}}]'
    for roh in ("Ich f\u00fchre es aus.\n\n" + ruf, "Ich f\u00fchre es aus.\n```json\n" + ruf + "\n```"):
        p = dialog.parse_text(roh)
        assert p["antwort"] == "Ich f\u00fchre es aus." and p["aktionen"][0]["tool"] == "exclude_study"
        gezeigt = []
        dialog.lies_strom(iter([roh]), gezeigt.append)
        assert "tool" not in "".join(e["text"] for e in gezeigt if e["typ"] == "text")
    # Mitten im Text ist die Liste nur ein Beispiel.
    assert dialog.parse_text("So s\u00e4he es aus:\n" + ruf + "\nMehr nicht.")["aktionen"] == []
    assert dialog.parse_text('Text\n[{"tool": kaputt}]')["unlesbar"]
    assert dialog.behauptet_tat("Ich f\u00fchre den Auftrag trotzdem aus.")
    assert dialog.behauptet_tat("Die Freigabe f\u00fchre ich trotzdem aus.")
    assert not dialog.behauptet_tat("Soll ich die Zeile \u00e4ndern?")


def test_modell_kennt_forschungsfrage_und_kriterien():
    k = {"pmcid": "PMC1", "zeilen": [], "verworfen": [], "forschungsfrage": "Wie stark bei Studierenden?",
         "pico": {"population": "university students", "comparison": ""},
         "regel_v": {"verfuegbar": True, "gleichstand": []}}
    text = dialog.kontext_text(k)
    assert "Wie stark bei Studierenden?" in text and "Population: university students" in text
    assert "Vergleich" not in text
