"""Version 3 mit Skill: Anweisung, Rueckfrage und Ergebnis. Nur erfundene Tabellen. Ohne Netz, ohne Modell."""
import json
import re

from research_agent.meta.extraktion_skills import dokument
from research_agent.meta.extraktion_skills.v3 import lader as v3
from research_agent.meta.extraktion_skills.v3s import lader, zuordnung
from research_agent.tests.test_extraktion_v3 import DOK, PAAR, antwort, frei, tabelle


def test_aus_ist_der_standard_und_v3_bleibt_unveraendert():
    bisher = [{"role": "user", "content": "x"}]
    assert lader.nachrichten(bisher, DOK, *PAAR) is bisher
    m, m3 = lader.nachrichten([], DOK, *PAAR, einstellung=lader.Einstellung(aktiv=True)), v3.nachrichten([], DOK, *PAAR, einstellung=v3.Einstellung(aktiv=True))
    assert m[0]["content"].startswith(v3.anweisung()) and m[0]["content"] != m3[0]["content"] and m[1:] == m3[1:]
    assert "How to find the coefficient" in m[0]["content"] and '"search"' in m[0]["content"]


def test_skill_nennt_keine_echten_studien():
    text = lader.SKILL.read_text(encoding="utf-8")
    assert not re.search(r"PMC\d|loneliness|sleep|BMI|locomotive|health", text, re.I)


def test_rueckfrage_nicht_bei_gelesen():
    for a in (antwort(),):
        e = lader.lies(DOK, a, *PAAR)
        assert lader.rueckfrage(DOK, e, a) is None
    a = antwort(a="Tea drinking")
    e = lader.lies(DOK, a, *PAAR)
    f = lader.rueckfrage(DOK, e, a)
    assert e["zustand"] == "offen" and "Tea drinking" in f and "table T1" in f and '"not_reported"' in f


def test_rueckfrage_nennt_beschriftungen_vollstaendig_auch_mit_klammern():
    a = antwort(a="Tea (cups/day)", b="Speed (wpm)ab")
    e = lader.lies(DOK, a, *PAAR)
    f = lader.rueckfrage(DOK, e, a)
    assert e["zustand"] == "offen" and '"Tea (cups/day)"' in f and '"Speed (wpm)ab"' in f
    b = antwort(a="Tea consumption", b="Speed (wpm)")
    f = lader.rueckfrage(DOK, lader.lies(DOK, b, *PAAR), b)
    assert '"Speed (wpm)"' in f and '"Tea consumption"' not in f          # nur die fehlende Beschriftung


def test_skill_folgt_v3_bei_wellen():
    assert "If the task names no wave, the first measurement (baseline) is the one" in lader.SKILL.read_text(encoding="utf-8")


def test_rueckfrage_verraet_keinen_wert_und_keine_zelle():
    for a in (antwort(a="Tea drinking"), antwort(b="Mood"), antwort(weitere=["Group A"]), antwort(tab="T9"), frei("found", {"paragraph": "P1", "quote": "nichts", "coefficient": "0.9"})):
        e = lader.lies(DOK, a, *PAAR)
        f = lader.rueckfrage(DOK, e, a)
        if f:
            assert not re.search(r"\d\.\d|\brow \d|\bcolumn \d|0\.31|\.13", f), f


def test_jeder_offene_grund_der_v3_hat_einen_satz_oder_bewusst_keinen():
    quelle = (lader.Path(v3.__file__).with_name("ablesen.py").read_text(encoding="utf-8") + lader.Path(v3.__file__).with_name("auswertung.py").read_text(encoding="utf-8"))
    gruende = set(re.findall(r'(?:offen\(|OFFEN, |"offen", )f?"([^"{]+)', quelle))
    ohne = {"die Zelle ist leer", "in der Zelle steht kein eindeutiger Koeffizient", "beide Hälften der Tabelle drucken verschiedene Werte",
            "ungewöhnlich viele Nachkommastellen, vielleicht eine Fußnotenziffer", "Modell nennt ungefragt einen anderen Wert als gedruckt"}
    fehlt = {g for g in gruende if not any(g.startswith(a) for a, _ in lader.RUECKFRAGE) and g.strip() not in ohne}
    assert not fehlt, fehlt


def test_ergebnis_nach_rueckfrage():
    falsch, richtig = antwort(a="Tea drinking"), antwort()
    assert lader.ergebnis(DOK, *PAAR, richtig)["runde"] == 1
    e = lader.ergebnis(DOK, *PAAR, falsch, richtig)
    assert (e["zustand"], e["wert"], e["runde"]) == ("gelesen", "0.310", 2) and e["erster_grund"].startswith("so nicht")
    assert lader.ergebnis(DOK, *PAAR, falsch, "kaputt")["zustand"] == "offen"            # zweite unlesbar: erstes Ergebnis bleibt
    assert lader.ergebnis(DOK, *PAAR, falsch, frei("not_reported"))["zustand"] in ("fraglich", "enthalten")
    assert lader.ergebnis(DOK, *PAAR, richtig, falsch)["wert"] == "0.310"               # ohne Rueckfrage zaehlt eine zweite Antwort nicht


def test_zweite_nachrichten_haengen_nur_an():
    erste = lader.nachrichten([], DOK, *PAAR, einstellung=lader.Einstellung(aktiv=True))
    z = lader.zweite(erste, "A", "F")
    assert z[:2] == erste and z[2:] == [{"role": "assistant", "content": "A"}, {"role": "user", "content": "F"}]


def test_nirgends_angeschlossen_und_ohne_netz():
    import ast
    from pathlib import Path
    wurzel = Path(lader.__file__).resolve().parents[4]
    paket = Path(lader.__file__).resolve().parent
    for p in (wurzel / "research_agent").rglob("*.py"):
        if paket not in p.parents and "tests" not in p.parts:
            assert "v3s" not in p.read_text(encoding="utf-8", errors="replace"), p
    for p in paket.glob("*.py"):
        for k in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            namen = [a.name for a in k.names] if isinstance(k, ast.Import) else [k.module or ""] if isinstance(k, ast.ImportFrom) and not k.level else []
            assert set(namen) <= {"__future__", "dataclasses", "copy", "hashlib", "json", "pathlib", "re", "typing"}, (p.name, namen)


MATRIX = tabelle(["Variable", "1", "2", "3", "4"], ["1. Boredom (BPS)", "–", "", "", ""], ["2. Self-rated fitnessc", "−0.21", "–", "", ""],
                 ["3. Worries about fitness", "0.12", "0.33", "–", ""], ["4. Grip strength", "0.05", "0.44", "0.07", "–"], fuss="a Women. c Good or very good.")
DM = dokument.Dokument("t", {}, {"T1": MATRIX})
FRAGE = ("boredom", "self-rated fitness")


def test_falsche_nachbarvariable_wird_nicht_gelesen_sondern_nachgefragt():
    falsch = antwort(a="1. Boredom (BPS)", b="3. Worries about fitness")
    assert lader.auswertung.lies(DM, falsch, *FRAGE)["wert"] == "0.12"                    # Version 3 merkt es nicht
    e = lader.lies(DM, falsch, *FRAGE)
    assert (e["zustand"], e["wert"], e["stelle"], e["form_v2"]["correlation"]["coefficient"]) == ("offen", None, None, None)
    f = lader.rueckfrage(DM, e, falsch)
    assert "Self-rated fitnessc" in f and "0.12" not in f and "0.21" not in f
    assert lader.ergebnis(DM, *FRAGE, falsch, antwort(a="1. Boredom (BPS)", b="2. Self-rated fitnessc"))["wert"] == "-0.21"
    assert lader.ergebnis(DM, *FRAGE, falsch, falsch)["zustand"] == "offen"               # Beharren macht den Wert nicht gueltig


def test_gekuerzte_beschriftung_wird_nur_eindeutig_ergaenzt():
    e = lader.lies(DM, antwort(a="Boredom", b="Self-rated fitness"), *FRAGE)
    assert (e["zustand"], e["wert"], e["zuordnung"]) == ("gelesen", "-0.21", "belegt")
    assert zuordnung.ergaenze(MATRIX, "Grip") == "Grip"                                   # Wortteil reicht nicht
    ohne = tabelle(["", "1", "2"], ["Self-rated fitnessc", "–", ""], ["Mood", "0.2", "–"])
    assert zuordnung.ergaenze(ohne, "Self-rated fitness") == "Self-rated fitness"         # Buchstabe nicht erklaert
    zwei = tabelle(["", "1", "2"], ["Fatigue (work)", "–", ""], ["Fatigue (home)", "0.2", "–"])
    assert zuordnung.ergaenze(zwei, "Fatigue") == "Fatigue"                               # zwei kommen in Frage


def test_fremder_name_ohne_bessere_wahl_bleibt_gelesen_aber_unbelegt():
    d = dokument.Dokument("t", {"P1": ("Methods", "Muscular power was tested once.")}, {"T1": MATRIX})      # kaeme das Wort nirgends vor, bliebe der Wert offen
    e = lader.lies(d, antwort(a="1. Boredom (BPS)", b="4. Grip strength"), "boredom", "muscular power")
    assert (e["zustand"], e["zuordnung"]) == ("gelesen", "unbelegt")


def test_enthaltung_mit_passender_stelle_wird_ohne_wert_nachgefragt():
    a = frei("not_reported")
    e = lader.lies(DOK, a, *PAAR)
    f = lader.rueckfrage(DOK, e, a)
    assert e["zustand"] == "fraglich" and "keep your answer" in f and "0.31" not in f and "0.13" not in f
    assert lader.ergebnis(DOK, *PAAR, a, a)["wert"] is None and lader.rueckfrage(DOK, lader.lies(DOK, a, "tea consumption", "shoe size"), a) is None
