"""Tests des Laufs mit erfundenen Auftraegen und nachgestelltem Anbieter. Nie ein echtes Modell."""
import asyncio
import csv
import json
import subprocess
import sys

import pytest

import lauf as l
from nachgestellt import Anbieter, koerper

AUF = {f"PMC{i}_{arm}": {"nr": f"PMC{i}_{arm}"} for i in (1, 2, 3) for arm in l.ARME}
ERSTER, ZWEITER = list(AUF)[:2]


class Welt:
    """Geplante Schritte je Auftrag; ohne Plan kommt eine Antwort."""

    def __init__(self, ordner, **plan):
        self.ab, self.plan, self.gesendet, self.pausen = l.Ablage(ordner), plan, [], []

    async def sende(self, payload):
        k = payload["nr"]
        letzter = self.ab.eintraege()[-1]
        assert letzter["was"] == "gesendet" and letzter["auftrag"] == k      # steht vor dem Senden auf der Platte
        assert all(self.ab.fertig(g) for g in self.gesendet if g != k and g not in self.plan)   # Vorgaenger sind schon gesichert
        self.gesendet.append(k)
        x = self.plan[k].pop(0) if self.plan.get(k) else ("antwort", 200, koerper(f"Text {k}"), None)
        if isinstance(x, BaseException):
            raise x
        return x

    async def schlafe(self, s):
        self.pausen.append(s)

    def lauf(self, hoechstens=None):
        return asyncio.run(l.laufe(self.ab, AUF, self.sende, hoechstens, self.schlafe, lambda t: None))

    def text(self, k):
        return (self.ab.antworten / f"{k}.txt").read_text(encoding="utf-8")


FEHLER = ("gescheitert", 503, b"", None)
VOLL = ("warten", 429, b"", "7")


def test_glatter_lauf_und_neustart_sendet_nichts(tmp_path):
    w = Welt(tmp_path)
    e = w.lauf()
    assert (e["erledigt"], e["gesendet"], w.text(ERSTER)) == (6, 6, f"Text {ERSTER}") and w.gesendet == list(AUF)
    assert w.lauf()["gesendet"] == 6 and len(list(w.ab.roh.glob("*"))) == 6 and {f.name for f in w.ab.antworten.iterdir()} == {f"{k}.txt" for k in AUF}


def test_gescheiterter_versuch_wird_einmal_am_ende_nachgeholt(tmp_path):
    w = Welt(tmp_path, **{ERSTER: [FEHLER]})
    assert w.lauf()["beantwortet"] == 6 and w.gesendet == list(AUF) + [ERSTER]


def test_zweimal_gescheitert_gibt_leere_datei_und_nie_einen_dritten_versuch(tmp_path):
    w = Welt(tmp_path, **{ERSTER: [FEHLER, FEHLER]})
    e = w.lauf()
    assert (e["erledigt"], e["beantwortet"], e["gesendet"], w.text(ERSTER)) == (6, 5, 7, "")
    assert w.lauf()["gesendet"] == 7


@pytest.mark.parametrize("roh, text", [(koerper('{"halb'), '{"halb'), (koerper("kein JSON", "length"), "kein JSON")])
def test_unbrauchbarer_text_ist_eine_antwort_und_wird_nicht_wiederholt(tmp_path, roh, text):
    w = Welt(tmp_path, **{ERSTER: [("antwort", 200, roh, None)]})
    e = w.lauf()
    assert e["gesendet"] == 6 and w.text(ERSTER) == text and e["abgeschnitten"] == ("length" in roh.decode())


@pytest.mark.parametrize("roh", [koerper(""), koerper("  "), koerper(None), b"<html>", b"{}", b'{"choices": []}', b""])
def test_leere_antwort_zaehlt_als_versuch(tmp_path, roh):
    w = Welt(tmp_path, **{ERSTER: [("antwort", 200, roh, None)]})
    e = w.lauf()
    assert (e["gesendet"], e["gescheitert"], w.text(ERSTER)) == (7, 1, f"Text {ERSTER}")


def test_zu_viele_anfragen_warten_ohne_versuch_zu_verbrauchen(tmp_path):
    w = Welt(tmp_path, **{ERSTER: [VOLL, VOLL, FEHLER, VOLL]})
    e = w.lauf()
    assert w.pausen == [7, 7, 7] and (e["beantwortet"], e["nicht angenommen"], w.ab.versuche(ERSTER)) == (6, 3, 2)


def test_dauernd_zu_viele_anfragen_haelt_an_und_laesst_sich_fortsetzen(tmp_path):
    w = Welt(tmp_path, **{ERSTER: [VOLL] * 6})
    with pytest.raises(l.Halt):
        w.lauf()
    assert w.ab.versuche(ERSTER) == 0 and len(w.gesendet) == 6 and w.lauf()["beantwortet"] == 6


@pytest.mark.parametrize("status", [401, 404, 302, "nicht erreichbar"])
def test_falsche_einrichtung_haelt_sofort_an_und_verbraucht_nichts(tmp_path, status):
    w = Welt(tmp_path, **{ZWEITER: [("halt", status, b"", None)]})
    with pytest.raises(l.Halt):
        w.lauf()
    assert w.gesendet == [ERSTER, ZWEITER] and w.ab.versuche(ZWEITER) == 0 and w.lauf()["beantwortet"] == 6


def test_stoerung_haelt_nach_drei_fehlern_an(tmp_path):
    w = Welt(tmp_path, **{k: [FEHLER] for k in AUF})
    with pytest.raises(l.Halt):
        w.lauf()
    assert len(w.gesendet) == 3 and not list(w.ab.antworten.iterdir())


def test_einzelne_stoerungen_halten_nicht_an(tmp_path):
    w = Welt(tmp_path, **{k: [FEHLER] for k in list(AUF)[::2]})
    assert w.lauf()["beantwortet"] == 6 and len(w.gesendet) == 9


def test_nach_dem_fortsetzen_kommt_der_zweite_versuch_zuletzt(tmp_path):
    w = Welt(tmp_path, **{ERSTER: [FEHLER]})
    w.lauf(hoechstens=1)
    w.lauf()
    assert w.gesendet == list(AUF) + [ERSTER]


def test_absturz_waehrend_des_wartens_zaehlt_als_versuch(tmp_path):
    w = Welt(tmp_path, **{ZWEITER: [KeyboardInterrupt()]})
    with pytest.raises(KeyboardInterrupt):
        w.lauf()
    assert w.ab.versuche(ZWEITER) == 1 and w.lauf()["beantwortet"] == 6 and w.gesendet.count(ERSTER) == 1 and w.gesendet.count(ZWEITER) == 2


def test_gesicherte_antwort_wird_nicht_neu_gekauft(tmp_path):
    w = Welt(tmp_path)
    w.lauf()
    (w.ab.antworten / f"{ERSTER}.txt").unlink()        # Absturz zwischen Rohantwort und Textdatei
    assert w.lauf()["gesendet"] == 6 and w.text(ERSTER) == f"Text {ERSTER}"


def test_halb_geschriebene_journalzeile(tmp_path):
    w = Welt(tmp_path)
    w.lauf(hoechstens=1)
    with open(w.ab.journal, "ab") as f:
        f.write(b'{"was": "gesen')
    e = w.lauf()
    assert e["beantwortet"] == e["gesendet"] == 6


def test_hoechstens(tmp_path):
    w = Welt(tmp_path)
    assert [w.lauf(hoechstens=2)["erledigt"], w.lauf(hoechstens=0)["erledigt"], w.lauf()["erledigt"]] == [2, 2, 6]


def test_zweiter_lauf_gleichzeitig_gesperrt(tmp_path):
    a, b = l.Ablage(tmp_path), l.Ablage(tmp_path)
    a.sperren()
    with pytest.raises(l.Halt):
        b.sperren()
    a.freigeben()
    b.sperren()
    b.freigeben()


@pytest.mark.parametrize("schritt, art, status", [("Text", "antwort", 200), (("status", 429), "warten", 429), (("status", 500), "gescheitert", 500), (("status", 401), "halt", 401), (("status", 307), "halt", 307), (("abriss",), "gescheitert", None), (("lang", 1.5), "gescheitert", "TimeoutError")])
def test_sende_ueber_echtes_http(schritt, art, status):
    s = Anbieter({"x": [schritt, "zweite"]}, lambda p: "x")
    e = asyncio.run(l.sende(s.url, "geheim", {"a": 1}, 0.5))
    s.zu()
    assert e[0] == art and (status is None or e[1] == status) and len(s.anfragen) == 1     # genau einmal gesendet
    assert s.anfragen[0][1:] == ("/chat/completions", "Bearer geheim", {"a": 1})


def test_server_nicht_erreichbar():
    s = Anbieter({}, lambda p: "x")
    s.zu()
    assert asyncio.run(l.sende(s.url, "x", {}, 5))[:2] == ("halt", "nicht erreichbar")


@pytest.mark.parametrize("wert, nr, soll", [("7", 0, 7), ("99999", 0, 600), ("-3", 0, 0), (None, 0, 10), ("Wed, 21 Oct", 2, 40), (None, 9, 300)])
def test_pause(wert, nr, soll):
    assert l.pause(wert, nr) == soll


# --- Was das Modell bekommt ---

def test_anfragen_enthalten_nur_anweisung_frage_und_volltext():
    fragen = {z["pmcid"]: z for z in csv.DictReader(open(l.HIER / "fragen.csv", encoding="utf-8"), delimiter=";")}
    auf = l.auftraege()
    assert len(auf) == 42 and {k: l.summe(x) for k, x in auf.items()} == json.loads((l.HIER / "prompts.json").read_text(encoding="utf-8"))
    system = {"v2": l.lader.anweisung(), "neutral": l.NEUTRAL.read_text(encoding="utf-8").strip()}
    for k, x in auf.items():
        p, arm = k.split("_")
        z = fragen[p]
        d = l.dokument.lade((l.ANALYSE / z["ordner"] / "volltexte" / f"{p}.xml").read_text(encoding="utf-8"))
        assert x["messages"] == [{"role": "system", "content": system[arm]}, {"role": "user", "content": f"variable_a: {z['variable_a']}\nvariable_b: {z['variable_b']}\n\nDocument:\n{d.ansicht()}"}]
        assert (x["model"], x["temperature"], x["max_tokens"]) == ("gwdg/qwen3.5-397b-a17b", 0.0, 8192) and p not in json.dumps(x)


def test_fragen_passen_zum_satz_und_verraten_nichts():
    lies = lambda n: list(csv.DictReader(open(l.HIER / n, encoding="utf-8"), delimiter=";"))
    fragen, satz = lies("fragen.csv"), lies("satz.csv")
    assert set(fragen[0]) == {"pmcid", "ordner", "variable_a", "variable_b"}
    assert sorted((z["pmcid"], z["variable_a"], z["variable_b"]) for z in fragen) == sorted((z["pmcid"], z["variable_a"], z["variable_b"]) for z in satz)


WAECHTER = """
import sys; sys.path.insert(0, {hier!r}); import lauf; from pathlib import Path
lauf.auftraege(); lauf.waechter_an(Path({ziel!r})); lauf.auftraege(); lauf.Ablage(Path({ziel!r})).notiere(was="x")
try: open({datei!r}); print("OFFEN")
except PermissionError as e: print("Waechter" in str(e) and "GESPERRT")
except FileNotFoundError: print("OFFEN")
"""


@pytest.mark.parametrize("datei, soll", [
    ("quelle/flow.csv", "GESPERRT"), ("quelle/arbeit.xlsx", "GESPERRT"), ("satz.csv", "GESPERRT"), ("studienliste.csv", "GESPERRT"), ("auswerten_offen.py", "GESPERRT"), ("lauf/../satz.csv", "GESPERRT"),
    ("../validierung_einsamkeit_20261221/quelle/ausfuehrlich.csv", "GESPERRT"), ("../validierung_einsamkeit_20261221/satz.csv", "GESPERRT"), ("../../kopie.csv", "GESPERRT"), ("volltexte/../quelle/flow.csv", "GESPERRT"),
    ("ergebnis.json", "GESPERRT"), ("fragen.csv", "OFFEN"), ("volltexte/PMC9252439.xml", "OFFEN")])
def test_waechter_sperrt_die_referenz(tmp_path, datei, soll):
    r = subprocess.run([sys.executable, "-c", WAECHTER.format(hier=str(l.HIER), ziel=str(tmp_path), datei=str(l.HIER / datei))], capture_output=True, text=True, encoding="utf-8")
    assert r.stdout.strip() == soll, r.stderr[-400:]


@pytest.mark.parametrize("befehl", [["echt"], ["echt", "--freigegeben", "--url", "http://127.0.0.1:1"], ["echt", "--freigegeben", "--zeit", "1"], ["simulation"], ["simulation", "--url", "https://example.org", "--ziel", "x"],
                                    ["simulation", "--url", "http://127.0.0.1:1"]])
def test_falscher_start_sendet_nichts(befehl):
    def da():
        return sorted(str(p) for o in ("antworten", "lauf") for p in (l.HIER / o).rglob("*"))
    vorher = da()
    r = subprocess.run([sys.executable, str(l.HIER / "lauf.py"), *befehl], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "braucht" in r.stderr and da() == vorher


def test_start_haengt_nicht_vom_ordner_ab(tmp_path):
    def bereit(ordner):
        r = subprocess.run([sys.executable, str(l.HIER / "lauf.py"), "bereit"], cwd=ordner, capture_output=True, text=True, encoding="utf-8")
        return r.returncode, r.stdout, r.stderr
    assert bereit(l.HIER.parents[1]) == bereit(tmp_path) == bereit(l.HIER)


def test_lauf_kennt_die_auswertung_nicht():
    r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(l.HIER)!r}); import lauf; print([m for m in sys.modules if 'auswert' in m or 'auswahl' in m])"], capture_output=True, text=True, encoding="utf-8")
    assert r.stdout.strip() == "[]"
