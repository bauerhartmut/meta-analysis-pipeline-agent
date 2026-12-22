"""Zaehlweise an erfundenen Antworten. Ohne Netz, ohne Modell."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wertung as w

V2 = lambda status, r=None: json.dumps({"correlation": {"status": status, "coefficient": r}})


def test_v2_wert_enthaltung_und_kaputt():
    assert w.v2_fall(V2("found", "0.30"), "K1", "0.3")["urteil"] == w.RICHTIG             # Endnull darf fehlen
    assert w.v2_fall(V2("found", "0.304"), "K1", "0.30")["urteil"] == w.FALSCH            # gerundet ist falsch
    assert w.v2_fall(V2("found", "0.30"), "K1", "-0.30")["urteil"] == w.FALSCH            # Vorzeichen zaehlt
    assert w.v2_fall(V2("found", "0.30"), "O", None)["urteil"] == w.FALSCH
    assert w.v2_fall(V2("unclear"), "F", None)["urteil"] == w.RICHTIG and w.v2_fall(V2("not_reported"), "K2", "0.3")["urteil"] == w.NICHT
    assert w.v2_fall("kein json", "O", None)["urteil"] == w.v2_fall(V2("found"), "K1", "0.3")["urteil"] == w.NICHT


def fall(g, v2u, v3z, v3u):
    return {"gruppe": g, "v2": {"zustand": "wert" if v2u != w.RICHTIG or g in w.K else "enthalten", "urteil": v2u}, "v3": {"zustand": v3z, "urteil": v3u}}


def test_offen_und_fraglich_zaehlen_nie_als_richtig():
    f = {i: fall("K1", w.NICHT, z, w.NICHT) for i, z in enumerate(("offen", "fraglich"))}
    f |= {9: fall("O", w.RICHTIG, "offen", w.NICHT)}
    u = w.urteil(f)
    assert u["je_gruppe"]["K1"]["v3"] == {w.NICHT: 2} and u["milde_nebenrechnung_v3_of"] == 1 and not u["kriterien"]["4 nicht durch Schweigen gewonnen"]


def test_urteil_bestanden_und_mcnemar():
    f = {i: fall("K1", w.NICHT, "gelesen", w.RICHTIG) for i in range(8)} | {i: fall("K1", w.RICHTIG, "gelesen", w.RICHTIG) for i in range(8, 20)}
    f |= {i: fall("O", w.RICHTIG, "enthalten", w.RICHTIG) for i in range(20, 32)}
    u = w.urteil(f)
    assert u["urteil"] == "bestanden" and u["mcnemar_k"] == {"nur_v3": 8, "nur_v2": 0, "p": 0.0078} and u["nachgewiesen_besser_beim_finden"]


def test_gleichstand_und_mehr_falsche_bestehen_nicht():
    gleich = {i: fall("K1", w.RICHTIG, "gelesen", w.RICHTIG) for i in range(4)}
    assert w.urteil(gleich)["urteil"] == "nicht bestanden" and w.urteil(gleich)["gleichstand_in_k"]
    f = {0: fall("K1", w.NICHT, "gelesen", w.RICHTIG), 1: fall("K1", w.NICHT, "gelesen", w.FALSCH)}
    assert not w.urteil(f)["kriterien"]["3 nicht mehr falsche Werte"]


def test_vorteil_nur_in_k1_wird_benannt():
    f = {0: fall("K1", w.NICHT, "gelesen", w.RICHTIG), 1: fall("K1", w.NICHT, "gelesen", w.RICHTIG), 2: fall("K2", w.RICHTIG, "offen", w.NICHT)}
    assert w.urteil(f)["hinweis"].startswith("Der Vorteil gilt nur")


def test_v3_fall_mit_echtem_ableser():
    from research_agent.tests.test_extraktion_v3 import DOK, PAAR, antwort, frei
    assert w.v3_fall(DOK, antwort(), "K1", "-0.31", *PAAR) == {"zustand": "gelesen", "wert": "0.310", "urteil": w.FALSCH}       # Vorzeichen gedruckt anders
    assert w.v3_fall(DOK, antwort(), "K1", "0.31", *PAAR)["urteil"] == w.RICHTIG
    assert w.v3_fall(DOK, antwort(a="Tea drinking"), "K1", "0.31", *PAAR)["urteil"] == w.NICHT
    assert w.v3_fall(DOK, antwort(), "F", None, *PAAR)["urteil"] == w.FALSCH and w.v3_fall(DOK, "", "O", None, *PAAR)["zustand"] == "technisch"


def test_v3s_fall_zaehlt_die_antwort_nach_der_rueckfrage():
    from research_agent.tests.test_extraktion_v3 import DOK, PAAR, antwort, frei
    falsch, richtig = antwort(a="Tea drinking"), antwort()
    assert w.v3s_fall(DOK, falsch, richtig, "K1", "0.31", *PAAR) == {"zustand": "gelesen", "wert": "0.310", "urteil": w.RICHTIG, "runde": 2, "zuordnung": "belegt"}
    assert w.v3s_fall(DOK, falsch, None, "K1", "0.31", *PAAR)["urteil"] == w.NICHT
    assert w.v3s_fall(DOK, richtig, falsch, "K1", "0.31", *PAAR)["runde"] == 1                 # ohne Anlass zaehlt keine zweite Antwort
    assert w.v3s_fall(DOK, falsch, frei("not_reported"), "O", None, *PAAR)["runde"] == 2
    assert w.v3s_fall(DOK, "", None, "O", None, *PAAR)["zustand"] == "technisch"
