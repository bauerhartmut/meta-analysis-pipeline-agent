"""Copilot-Schreibschicht: Werkzeug-Schemas, Aktionskarten, Audit-Kette.

Kein Modell, kein Netz. Die Korrekturfunktion der Review wird einmal echt
(mit Volltext aus einem Stub) und sonst ueber einen Pruefer-Stub getestet.
"""
from __future__ import annotations

import copy
import json

import pytest

from research_agent.meta import review
from research_agent.meta.copilot import aktionen as A
from research_agent.meta.copilot import werkzeuge as W
from research_agent.meta.copilot.audit import AuditFehler, AuditLog

TEXT = "Table 2: perceived stress and mindfulness, r = -0.54 (n = 1269); r = -0.70."
ZITAT = "perceived stress and mindfulness, r = -0.54 (n = 1269)"


def _zeile(row_id="z1", pmcid="PMC1111", **mehr):
    z = {"row_id": row_id, "pmcid": pmcid, "source_id": "pmc:" + pmcid,
         "text_id": "t1", "effect_type": "r", "effect": -0.7, "n": 1200,
         "outcome": "Perceived stress", "comparison": "Mindfulness vs stress",
         "quote": "r = -0.70", "quote_start": 0, "quote_end": 9,
         "entscheidung": review.FREIGEGEBEN, "n_quelle": ""}
    z.update(mehr)
    return z


@pytest.fixture
def lauf(tmp_path):
    zustand = {"lauf": "L1", "status": "awaiting_human_review",
               "zeilen": [_zeile(), _zeile("z2", "PMC2222", effect=-0.3, n=500)]}
    review.schreibe_review(tmp_path, zustand)
    return tmp_path


def _args(**mehr):
    a = {"pmcid": "PMC1111", "r": -0.54, "n": 1269, "measure_x": "MAAS",
         "measure_y": "PSS", "source_quote": ZITAT, "reason": "Gesamtwert gedruckt"}
    a.update(mehr)
    return a


def _echter_pruefer(monkeypatch):
    from research_agent import database
    from research_agent.meta import review_ui
    monkeypatch.setattr(database.Database, "__init__", lambda self, p: None)
    monkeypatch.setattr(database.Database, "read_source_text", lambda self, tid: TEXT)
    monkeypatch.setattr(review_ui, "_pruefe_zitat",
                        lambda db, tid, q: (TEXT.find(q), TEXT.find(q) + len(q), "")
                        if q in TEXT else (None, None, "Zitat steht nicht im Volltext"))


# --- werkzeuge --------------------------------------------------------------

@pytest.mark.parametrize("aenderung, teil", [
    ({"r": 1.5}, "zwischen -1 und 1"),
    ({"r": -1.0001}, "zwischen -1 und 1"),
    ({"r": True}, "Zahl"),
    ({"r": "0.5"}, "Zahl"),
    ({"r": float("nan")}, "endlich"),
    ({"r": 0.12345}, "Nachkommastellen"),
    ({"n": 1}, "mindestens 2"),
    ({"n": 12.0}, "ganze Zahl"),
    ({"n": True}, "ganze Zahl"),
    ({"source_quote": ""}, "nicht leer"),
    ({"source_quote": "   "}, "nicht leer"),
    ({"reason": ""}, "nicht leer"),
    ({"pmcid": "12345"}, "PMC-Nummer"),
    ({"pmcid": "PMC1; DROP"}, "PMC-Nummer"),
    ({"measure_x": "a\x00b"}, "Steuerzeichen"),
    ({"source_quote": "x" * 2001}, "laenger"),
])
def test_update_ablehnungen(aenderung, teil):
    sauber, grund = W.pruefe_aufruf(W.UPDATE, _args(**aenderung))
    assert sauber is None and teil in grund


def test_update_fehlende_und_fremde_felder():
    a = _args()
    del a["source_quote"]
    assert "fehlende Felder: source_quote" in W.pruefe_aufruf(W.UPDATE, a)[1]
    assert "unbekannte Felder: sql" in W.pruefe_aufruf(W.UPDATE, _args(sql="x"))[1]
    assert "Objekt" in W.pruefe_aufruf(W.UPDATE, "text")[1]
    assert "unbekanntes Werkzeug" in W.pruefe_aufruf("run_sql", {})[1]


def test_update_gueltig_bereinigt():
    sauber, grund = W.pruefe_aufruf(W.UPDATE, _args(pmcid=" pmc1111 ", r=0))
    assert grund == "" and sauber["pmcid"] == "PMC1111" and sauber["r"] == 0.0


def test_ausschluss_code_nur_aus_liste():
    ok, g = W.pruefe_aufruf(W.AUSSCHLUSS, {"pmcid": "PMC1111",
                                           "exclusion_code": "falsche_population",
                                           "reason": "Schueler"})
    assert g == "" and ok["exclusion_code"] == "falsche_population"
    assert "exclusion_code" in W.pruefe_aufruf(
        W.AUSSCHLUSS, {"pmcid": "PMC1111", "exclusion_code": "egal", "reason": "x"})[1]
    assert "nicht leer" in W.pruefe_aufruf(
        W.AUSSCHLUSS, {"pmcid": "PMC1111", "exclusion_code": "sonstiges",
                       "reason": "x", "source_quote": ""})[1]


def test_schema_fuer_modell_nennt_alle_werkzeuge():
    assert [s["name"] for s in W.schema_fuer_modell()] == [
        W.UPDATE, W.AUSSCHLUSS, W.AUFNAHME, W.FREIGEBEN, W.POOLEN, W.LISTE, W.OEFFNEN,
        W.FRAGE, W.VORSCHLAG]


# --- audit ------------------------------------------------------------------

def _eintrag(**mehr):
    e = {"origin": "copilot", "action": "update_study_row", "pmcid": "PMC1111",
         "before": {}, "after": {}, "source_quote": "q", "reason": "r",
         "approved_by": "human_click"}
    e.update(mehr)
    return e


def test_audit_kette_und_erkennt_manipulation(tmp_path):
    log = AuditLog(tmp_path)
    a = log.anhaengen(_eintrag())
    b = log.anhaengen(_eintrag(reason="zwei"))
    assert (a["seq"], b["seq"]) == (1, 2) and b["prev_hash"] == a["hash"]
    assert log.pruefe()[:2] == (True, "")
    zeilen = log.pfad.read_text(encoding="utf-8").splitlines()
    # veraendern
    log.pfad.write_text("\n".join([zeilen[0].replace('"r"', '"x"'), zeilen[1]]) + "\n",
                        encoding="utf-8")
    assert not log.pruefe()[0]
    with pytest.raises(AuditFehler):
        log.anhaengen(_eintrag())
    # Eintrag in der Mitte entfernen
    log.pfad.write_text("\n".join([zeilen[1]]) + "\n", encoding="utf-8")
    assert not log.pruefe()[0]


def test_audit_pflichtfelder(tmp_path):
    log = AuditLog(tmp_path)
    for schlecht in (_eintrag(origin="mensch"), _eintrag(approved_by="auto"),
                     _eintrag(reason=" "), _eintrag(source_quote=""),):
        with pytest.raises(AuditFehler):
            log.anhaengen(schlecht)
    kaputt = _eintrag()
    del kaputt["before"]
    with pytest.raises(AuditFehler):
        log.anhaengen(kaputt)
    assert not log.pfad.exists()


# --- aktionen: vorbereiten --------------------------------------------------

def test_bereite_vor_update_baut_diff_und_schreibt_nichts(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    vorher = (lauf / "berichte" / "review.json").read_text(encoding="utf-8")
    zustand = review.lade_review(lauf)
    erg = A.bereite_vor(zustand, W.UPDATE, _args(), db_pfad="x.db")
    assert erg["ok"], erg
    felder = {d["feld"]: (d["alt"], d["neu"]) for d in erg["aktion"]["diff"]}
    assert felder["effect"] == (-0.7, -0.54) and felder["n"] == (1200, 1269)
    assert felder["entscheidung"] == (review.FREIGEGEBEN, review.OFFEN)
    assert felder["messung_notiz"][1] == {"x": "MAAS", "y": "PSS"}
    assert (lauf / "berichte" / "review.json").read_text(encoding="utf-8") == vorher
    assert not AuditLog(lauf).pfad.exists()


def test_bereite_vor_lehnt_ab(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    z = review.lade_review(lauf)
    assert "keine Zeile" in A.bereite_vor(z, W.UPDATE, _args(pmcid="PMC9999"), db_pfad="x.db")["fehler"]
    # r nicht im Zitat -> Korrekturfunktion lehnt ab
    assert "nicht im Zitat" in A.bereite_vor(
        z, W.UPDATE, _args(r=-0.11, source_quote=ZITAT), db_pfad="x.db")["fehler"]
    # Zitat nicht im Volltext
    assert "Volltext" in A.bereite_vor(
        z, W.UPDATE, _args(source_quote="r = -0.54 erfunden"), db_pfad="x.db")["fehler"]
    # n nicht im Volltext
    assert "Volltext" in A.bereite_vor(z, W.UPDATE, _args(n=777), db_pfad="x.db")["fehler"]
    # keine Aenderung
    zz = copy.deepcopy(z)
    zz["zeilen"][0].update(effect=-0.54, n=1269, quote=ZITAT,
                           messung_notiz={"x": "MAAS", "y": "PSS"})
    assert "keine Aenderung" in A.bereite_vor(zz, W.UPDATE, _args(), db_pfad="x.db")["fehler"]
    # nur schreibende Werkzeuge
    assert not A.bereite_vor(z, W.VORSCHLAG, {})["ok"]


def test_ohne_db_pfad_wird_abgelehnt(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    erg = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args())
    assert not erg["ok"] and "Volltext" in erg["fehler"]    # kein Beleg ohne Text


def test_bereite_vor_nur_fuer_korrelationen(lauf):
    z = review.lade_review(lauf)
    z["zeilen"][0]["effect_type"] = "OR"
    assert "keine Korrelation" in A.bereite_vor(z, W.UPDATE, _args())["fehler"]


# --- aktionen: uebernehmen --------------------------------------------------

def test_uebernehmen_audit_vor_aenderung_und_dirty(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    audit = AuditLog(lauf)
    karte = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                          db_pfad="x.db")["aktion"]
    erg = A.uebernehmen(lauf, karte, audit, db_pfad="x.db")
    assert erg["ok"] and erg["pool_status"] == "dirty" and karte["status"] == "uebernommen"
    z = review.lade_review(lauf)
    zeile = z["zeilen"][0]
    assert zeile["effect"] == -0.54 and zeile["n"] == 1269
    assert zeile["r_quelle"] == "hand" and zeile["n_quelle"] == "hand"
    assert zeile["entscheidung"] == review.OFFEN and zeile["korrigiert"] is True
    assert zeile["outcome"] == "Perceived stress"            # Variablentext unberuehrt
    assert zeile["comparison"] == "Mindfulness vs stress"
    assert zeile["messung_notiz"] == {"x": "MAAS", "y": "PSS"}
    assert A.ist_dirty(z) and A.export_gesperrt(z)[0]
    eintraege = audit.eintraege()
    assert len(eintraege) == 1 and audit.pruefe()[0]
    e = eintraege[0]
    assert (e["origin"], e["approved_by"]) == ("copilot", "human_click")
    assert e["before"]["z1"]["effect"] == -0.7 and e["after"]["z1"]["effect"] == -0.54
    assert e["source_quote"] == ZITAT and e["reason"] == "Gesamtwert gedruckt"
    # zweiter Klick auf dieselbe Karte schreibt nichts mehr
    assert not A.uebernehmen(lauf, karte, audit)["ok"]
    assert len(audit.eintraege()) == 1
    # die andere Zeile blieb unberuehrt
    assert z["zeilen"][1]["effect"] == -0.3 and z["zeilen"][1]["entscheidung"] == review.FREIGEGEBEN


def test_audit_fehler_heisst_keine_aenderung(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    karte = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                          db_pfad="x.db")["aktion"]
    vorher = (lauf / "berichte" / "review.json").read_text(encoding="utf-8")

    class _Kaputt(AuditLog):
        def anhaengen(self, eintrag):
            raise AuditFehler("Platte voll")

    erg = A.uebernehmen(lauf, karte, _Kaputt(lauf), db_pfad="x.db")
    assert not erg["ok"] and "nichts geaendert" in erg["fehler"]
    assert (lauf / "berichte" / "review.json").read_text(encoding="utf-8") == vorher
    assert karte["status"] == "offen"            # erneut versuchbar


def test_veraltete_karte_wird_nicht_angewendet(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    karte = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                          db_pfad="x.db")["aktion"]
    z = review.lade_review(lauf)
    z["zeilen"][0]["effect"] = -0.65                  # zwischendurch von Hand geaendert
    review.schreibe_review(lauf, z)
    erg = A.uebernehmen(lauf, karte, AuditLog(lauf), db_pfad="x.db")
    assert not erg["ok"] and "geaendert" in erg["fehler"] and karte["status"] == "veraltet"
    assert not AuditLog(lauf).pfad.exists()


def test_review_schreibfehler_wird_im_audit_vermerkt(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    karte = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                          db_pfad="x.db")["aktion"]
    audit = AuditLog(lauf)

    def _kaputt(*a, **k):
        raise OSError("gesperrt")

    monkeypatch.setattr(review, "schreibe_review", _kaputt)
    erg = A.uebernehmen(lauf, karte, audit, db_pfad="x.db")
    assert not erg["ok"] and karte["status"] == "fehlgeschlagen"
    aktionen = [e["action"] for e in audit.eintraege()]
    assert aktionen == ["update_study_row", "abgebrochen:update_study_row"]
    assert audit.pruefe()[0]


def test_ausschluss_lehnt_alle_zeilen_ab(lauf):
    z = review.lade_review(lauf)
    z["zeilen"].append(_zeile("z3", "PMC1111", effect=-0.2))   # zweite Zeile derselben Studie
    review.schreibe_review(lauf, z)
    gemerkt = []
    karte = A.bereite_vor(review.lade_review(lauf), W.AUSSCHLUSS,
                          {"pmcid": "PMC1111", "exclusion_code": "falsche_population",
                           "reason": "Schueler, keine Studierenden"})["aktion"]
    assert karte["row_ids"] == ["z1", "z3"]
    erg = A.uebernehmen(lauf, karte, AuditLog(lauf),
                        db_protokoll=lambda r, e, n: gemerkt.append((r, e)))
    assert erg["ok"]
    neu = review.lade_review(lauf)
    assert [(x["row_id"], x["entscheidung"]) for x in neu["zeilen"]] == [
        ("z1", review.ABGELEHNT), ("z2", review.FREIGEGEBEN), ("z3", review.ABGELEHNT)]
    assert neu["zeilen"][0]["ablehnungsgrund"] == "falsche_population"
    assert gemerkt == [("z1", review.ABGELEHNT), ("z3", review.ABGELEHNT)]
    assert A.ist_dirty(neu)
    # gleiche Karte nochmal -> keine Aenderung mehr
    assert "keine Aenderung" in A.bereite_vor(
        neu, W.AUSSCHLUSS, karte["args"])["fehler"]


def test_verwerfen_schreibt_nichts(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    karte = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                          db_pfad="x.db")["aktion"]
    assert A.verwerfen(karte)["ok"] and karte["status"] == "verworfen"
    assert not A.uebernehmen(lauf, karte, AuditLog(lauf))["ok"]
    assert not A.verwerfen(karte)["ok"]
    assert not AuditLog(lauf).pfad.exists()
    assert not A.ist_dirty(review.lade_review(lauf))


def test_speicher_listet_nur_offene(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    sp = A.AktionsSpeicher()
    karte = sp.lege_ab(A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                                     db_pfad="x.db")["aktion"])
    assert sp.hole(karte["id"]) is karte and len(sp.offene()) == 1
    A.verwerfen(karte)
    assert sp.offene() == [] and sp.hole("nope") is None


# --- Pool-Status ------------------------------------------------------------

def test_dirty_nur_nach_allen_drei_pruefungen_sauber():
    z = {}
    A.setze_dirty(z, "test")
    assert A.export_gesperrt(z)[0]
    for fehlt in ({"pooling": False, "metafor": True, "prisma_probe": True},
                  {"pooling": True, "metafor": False, "prisma_probe": True},
                  {"pooling": True, "metafor": True, "prisma_probe": False}):
        with pytest.raises(ValueError):
            A.setze_sauber(z, **fehlt)
        assert A.ist_dirty(z)
    A.setze_sauber(z, pooling=True, metafor=True, prisma_probe=True)
    assert not A.ist_dirty(z) and A.export_gesperrt(z) == (False, "")


# --- Vorschlag --------------------------------------------------------------

def test_vorschlag_nur_notizdatei(tmp_path):
    erg = A.schreibe_vorschlag(tmp_path, {"title": "../../Boese: Datei!",
                                          "description": "Regel G1 braucht total score",
                                          "file_hint": "orchestrator.py",
                                          "example_pmcid": "PMC7589140"})
    assert erg["ok"]
    pfad = tmp_path / erg["datei"]
    assert pfad.parent == tmp_path / "berichte" / "copilot_vorschlaege"
    assert ".." not in pfad.name and "Regel G1" in pfad.read_text(encoding="utf-8")
    assert [p.name for p in tmp_path.rglob("*") if p.is_file()] == [pfad.name]
    # gleiche Sekunde, gleicher Titel: nie ueberschreiben
    from datetime import datetime, timezone
    t = datetime(2026, 12, 17, 12, 0, 0, tzinfo=timezone.utc)
    a = A.schreibe_vorschlag(tmp_path, {"title": "x", "description": "y"}, jetzt=t)
    b = A.schreibe_vorschlag(tmp_path, {"title": "x", "description": "z"}, jetzt=t)
    assert a["ok"] and not b["ok"] and "existiert" in b["fehler"]
    assert not A.schreibe_vorschlag(tmp_path, {"title": "", "description": "y"})["ok"]


def test_update_schreibt_offen_ins_db_protokoll(lauf, monkeypatch):
    _echter_pruefer(monkeypatch)
    gemerkt = []
    karte = A.bereite_vor(review.lade_review(lauf), W.UPDATE, _args(),
                          db_pfad="x.db")["aktion"]
    erg = A.uebernehmen(lauf, karte, AuditLog(lauf), db_pfad="x.db",
                        db_protokoll=lambda r, e, n: gemerkt.append((r, e)))
    assert erg["ok"] and gemerkt == [("z1", review.OFFEN)]


def test_speichere_entscheidung_offen_ist_protokollierbar(tmp_path):
    from research_agent.database import Database
    db = Database(str(tmp_path / "d.db"))
    review.speichere_entscheidung(db, "L", "r1", review.FREIGEGEBEN)
    review.speichere_entscheidung(db, "L", "r1", review.OFFEN, "x")
    assert review.lade_entscheidungen(db, "L")["r1"]["entscheidung"] == review.OFFEN
    with pytest.raises(ValueError):
        review.speichere_entscheidung(db, "L", "r1", "quatsch")
