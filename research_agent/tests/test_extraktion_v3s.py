"""Version 3 mit Skill: Anweisung, Rueckfrage und Ergebnis. Nur erfundene Tabellen. Ohne Netz, ohne Modell."""
import json
import re

from research_agent.meta.extraktion_skills.v3 import lader as v3
from research_agent.meta.extraktion_skills.v3s import lader
from research_agent.tests.test_extraktion_v3 import DOK, PAAR, antwort, frei


def test_aus_ist_der_standard_und_v3_bleibt_unveraendert():
    bisher = [{"role": "user", "content": "x"}]
    assert lader.nachrichten(bisher, DOK, *PAAR) is bisher
    m, m3 = lader.nachrichten([], DOK, *PAAR, einstellung=lader.Einstellung(aktiv=True)), v3.nachrichten([], DOK, *PAAR, einstellung=v3.Einstellung(aktiv=True))
    assert m[0]["content"].startswith(v3.anweisung()) and m[0]["content"] != m3[0]["content"] and m[1:] == m3[1:]
    assert "How to find the coefficient" in m[0]["content"] and '"search"' in m[0]["content"]


def test_skill_nennt_keine_echten_studien():
    text = lader.SKILL.read_text(encoding="utf-8")
    assert not re.search(r"PMC\d|loneliness|sleep|BMI|locomotive|health", text, re.I)


def test_rueckfrage_nur_bei_offen():
    for a, z in ((antwort(), "gelesen"), (frei("not_reported"), None)):
        e = lader.auswertung.lies(DOK, a, *PAAR)
        assert lader.rueckfrage(e, a) is None
    a = antwort(a="Tea drinking")
    e = lader.auswertung.lies(DOK, a, *PAAR)
    f = lader.rueckfrage(e, a)
    assert e["zustand"] == "offen" and "Tea drinking" in f and "table T1" in f and '"not_reported"' in f


def test_rueckfrage_nennt_beschriftungen_vollstaendig_auch_mit_klammern():
    a = antwort(a="Tea (cups/day)", b="Speed (wpm)ab")
    e = lader.auswertung.lies(DOK, a, *PAAR)
    f = lader.rueckfrage(e, a)
    assert e["zustand"] == "offen" and '"Tea (cups/day)"' in f and '"Speed (wpm)ab"' in f
    b = antwort(a="Tea consumption", b="Speed (wpm)")
    f = lader.rueckfrage(lader.auswertung.lies(DOK, b, *PAAR), b)
    assert '"Speed (wpm)"' in f and '"Tea consumption"' not in f          # nur die fehlende Beschriftung


def test_skill_folgt_v3_bei_wellen():
    assert "If the task names no wave, the first measurement (baseline) is the one" in lader.SKILL.read_text(encoding="utf-8")


def test_rueckfrage_verraet_keinen_wert_und_keine_zelle():
    for a in (antwort(a="Tea drinking"), antwort(b="Mood"), antwort(weitere=["Group A"]), antwort(tab="T9"), frei("found", {"paragraph": "P1", "quote": "nichts", "coefficient": "0.9"})):
        e = lader.auswertung.lies(DOK, a, *PAAR)
        f = lader.rueckfrage(e, a)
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
            assert set(namen) <= {"__future__", "dataclasses", "hashlib", "pathlib", "typing"}, (p.name, namen)
