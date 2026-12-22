"""Vergleichslauf gegen den nachgestellten Anbieter, mit erfundenen Volltexten. Kein Modellaufruf, kein Guthaben."""
import json
import subprocess
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER), str(HIER.parent / "validierung_offene_meta_20261221")]
import vergleich as lauf
from nachgestellt import Anbieter
from research_agent.meta.extraktion_skills.v2 import lader as lader2
from research_agent.meta.extraktion_skills.v3 import lader as lader3
from research_agent.tests.test_extraktion_v3 import XML


def satz(tmp: Path) -> Path:
    (tmp / "volltexte").mkdir(parents=True)
    for p in ("PMC1", "PMC2"):
        (tmp / "volltexte" / f"{p}.xml").write_text(XML, encoding="utf-8")
    (tmp / "fragen.csv").write_text("pmcid;variable_a;variable_b;welle\nPMC1;tea consumption;reading speed;\nPMC2;tea consumption;mood;\n", encoding="utf-8")
    return tmp


def befehl(*x):
    return subprocess.run([sys.executable, str(HIER / "vergleich.py"), *x], capture_output=True, text=True, encoding="utf-8", timeout=120)


def test_simulation_sendet_je_frage_beide_arme_genau_einmal(tmp_path):
    s = satz(tmp_path / "satz")
    assert befehl("prompts", "--satz", str(s)).returncode == 0
    auf = lauf.auftraege(s)
    assert list(auf) == ["PMC1_v2", "PMC1_v3", "PMC2_v3", "PMC2_v2"]
    assert auf["PMC1_v2"]["messages"][0]["content"] == lader2.anweisung() and auf["PMC1_v3"]["messages"][0]["content"] == lader3.anweisung()
    kennung = {lauf.basis.summe(x): k for k, x in auf.items()}
    anbieter = Anbieter({k: [json.dumps({"correlation": {"status": "not_reported"}})] for k in auf}, lambda p: kennung.get(lauf.basis.summe(p), "UNBEKANNT"))
    try:
        r = befehl("simulation", "--satz", str(s), "--url", anbieter.url, "--ziel", str(tmp_path / "ziel"), "--zeit", "5")
        assert r.returncode == 0, r.stdout[-500:] + r.stderr[-500:]
        assert sorted(k for k, *_ in anbieter.anfragen) == sorted(auf)
        assert befehl("simulation", "--satz", str(s), "--url", anbieter.url, "--ziel", str(tmp_path / "ziel"), "--zeit", "5").returncode == 0
        assert len(anbieter.anfragen) == 4                                         # fertiger Lauf sendet nichts mehr
        assert not any("PMC1" in json.dumps(x[3]) or "PMC2" in json.dumps(x[3]) for x in anbieter.anfragen)
    finally:
        anbieter.zu()
    assert sorted(f.name for f in (tmp_path / "ziel" / "antworten").iterdir()) == sorted(f"{k}.txt" for k in auf)


def test_ohne_freigabe_oder_mit_geaenderter_frage_wird_nichts_gesendet(tmp_path):
    s = satz(tmp_path / "satz")
    befehl("prompts", "--satz", str(s))
    assert "Freigabe" in befehl("echt", "--satz", str(s)).stderr
    (s / "fragen.csv").write_text((s / "fragen.csv").read_text(encoding="utf-8").replace("mood", "sleep"), encoding="utf-8")
    assert "weicht von prompts.json ab" in befehl("simulation", "--satz", str(s), "--url", "http://127.0.0.1:9", "--ziel", str(tmp_path / "z")).stderr


def test_referenzspalten_in_fragen_csv_werden_abgelehnt(tmp_path):
    s = satz(tmp_path / "satz")
    (s / "fragen.csv").write_text("pmcid;variable_a;variable_b;welle;gruppe\nPMC1;a;b;;K1\n", encoding="utf-8")
    assert "genau diese Spalten" in befehl("prompts", "--satz", str(s)).stderr


def test_arm_v3s_stellt_bei_offen_genau_eine_rueckfrage(tmp_path):
    s = satz(tmp_path / "satz")
    assert befehl("prompts", "--satz", str(s), "--arme", "v3,v3s").returncode == 0
    auf = lauf.auftraege(s, ("v3", "v3s"))
    assert list(auf) == ["PMC1_v3", "PMC1_v3s", "PMC2_v3s", "PMC2_v3"]
    from research_agent.tests.test_extraktion_v3 import antwort
    plan = {k: [antwort()] for k in auf}
    plan["PMC1_v3s"] = [antwort(a="Tea drinking")]                     # offen -> Rueckfrage
    plan["PMC1_v3s_rueck"] = [antwort()]
    plan["PMC2_v3s"] = [json.dumps({"correlation": {"status": "not_reported", "location": None, "reason": ""}})]     # nichts gedruckt: keine Rueckfrage
    gesehen = {}

    def kennung(p):
        if len(p["messages"]) == 4:
            gesehen["rueck"] = p["messages"][3]["content"]
            return "PMC1_v3s_rueck"
        return {lauf.basis.summe(x): k for k, x in auf.items()}.get(lauf.basis.summe(p), "UNBEKANNT")
    anbieter = Anbieter(plan, kennung)
    try:
        for _ in range(2):                                                 # zweiter Aufruf sendet nichts mehr
            r = befehl("simulation", "--satz", str(s), "--url", anbieter.url, "--ziel", str(tmp_path / "ziel"), "--zeit", "5", "--arme", "v3,v3s")
            assert r.returncode == 0, r.stdout[-800:] + r.stderr[-800:]
    finally:
        anbieter.zu()
    assert sorted(k for k, *_ in anbieter.anfragen) == sorted([*auf, "PMC1_v3s_rueck"])
    assert "Tea drinking" in gesehen["rueck"] and "0.31" not in gesehen["rueck"]
    assert json.loads((tmp_path / "ziel" / "rueckfragen.json").read_text(encoding="utf-8")).keys() == {"PMC1_v3s_rueck"}


def test_falsche_arme_werden_abgelehnt(tmp_path):
    s = satz(tmp_path / "satz")
    assert "zwei verschiedene" in befehl("prompts", "--satz", str(s), "--arme", "v3,v3").stderr


def test_ein_einzelner_arm_genuegt(tmp_path):
    s = satz(tmp_path / "satz")
    assert befehl("prompts", "--satz", str(s), "--arme", "v3s").returncode == 0
    assert list(lauf.auftraege(s, ("v3s",))) == ["PMC1_v3s", "PMC2_v3s"]
    assert befehl("prompts", "--satz", str(s), "--arme", "v3s,v3s").returncode != 0
