"""Tests der zweistufigen Suche: Zusammenfuehrung und Deduplizierung."""

from __future__ import annotations

import asyncio
import threading
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from research_agent.meta import literature
from research_agent.meta.literature import baue_synonym_suchstring, suche_zweistufig


def _k(pmcid=None, doi=None, pmid=None, titel="", jahr=2020):
    return {"pmcid": pmcid, "doi": doi, "pmid": pmid, "title": titel,
            "year": jahr}


def test_dedupliziert_ueber_pmcid_ohne_acht_auf_schreibweise():
    q1 = {"query": "A", "treffer_gesamt": 2,
          "kandidaten": [_k(pmcid="PMC1"), _k(pmcid="PMC2")]}
    q2 = {"query": "B", "treffer_gesamt": 2,
          "kandidaten": [_k(pmcid="pmc1"), _k(pmcid="PMC3")]}
    gesamt = suche_zweistufig(q1, q2)
    assert [k["pmcid"] for k in gesamt["kandidaten"]] == ["PMC1", "PMC2", "PMC3"]
    assert gesamt["ueberschneidung"] == 1
    assert gesamt["nach_deduplizierung"] == 3
    assert gesamt["q1"]["uebernommen"] == 2
    assert gesamt["q2"]["uebernommen"] == 1
    # Die Summe der Rohtreffer bleibt sichtbar, auch wenn sie doppelt zaehlt.
    assert gesamt["treffer_gesamt"] == 4
    assert gesamt["kandidaten"][0]["herkunft"] == "q1+q2"


def test_dedupliziert_ueber_doi_wenn_eine_abfrage_keinen_pmcid_hat():
    # Eine Abfrage findet den Datensatz mit DOI, die andere mit PMCID: es ist
    # dieselbe Publikation und darf nicht zweimal gescreent werden.
    q1 = {"query": "A", "treffer_gesamt": 1,
          "kandidaten": [_k(doi="10.1000/ABC")]}
    q2 = {"query": "B", "treffer_gesamt": 1,
          "kandidaten": [_k(pmcid="PMC9", doi="10.1000/abc")]}
    gesamt = suche_zweistufig(q1, q2)
    assert len(gesamt["kandidaten"]) == 1
    einziger = gesamt["kandidaten"][0]
    assert einziger["pmcid"] == "PMC9"      # fehlendes Feld wird ergaenzt
    assert einziger["doi"] == "10.1000/ABC"  # erster Wert bleibt
    assert einziger["herkunft"] == "q1+q2"
    assert gesamt["ueberschneidung"] == 1


def test_dedupliziert_ueber_pmid():
    q1 = {"query": "A", "treffer_gesamt": 1, "kandidaten": [_k(pmid="123")]}
    q2 = {"query": "B", "treffer_gesamt": 1, "kandidaten": [_k(pmid="123")]}
    gesamt = suche_zweistufig(q1, q2)
    assert len(gesamt["kandidaten"]) == 1
    assert gesamt["nach_deduplizierung"] == 1


def test_titel_ist_der_letzte_schluessel():
    q1 = {"query": "A", "treffer_gesamt": 1,
          "kandidaten": [_k(titel="A Trial  Of Ondansetron")]}
    q2 = {"query": "B", "treffer_gesamt": 1,
          "kandidaten": [_k(titel="a trial of ondansetron")]}
    gesamt = suche_zweistufig(q1, q2)
    assert len(gesamt["kandidaten"]) == 1
    assert gesamt["ueberschneidung"] == 1


def test_verschiedene_publikationen_bleiben_getrennt():
    q1 = {"query": "A", "treffer_gesamt": 1, "kandidaten": [_k(pmcid="PMC1")]}
    q2 = {"query": "B", "treffer_gesamt": 1, "kandidaten": [_k(pmcid="PMC2")]}
    gesamt = suche_zweistufig(q1, q2)
    assert [k["herkunft"] for k in gesamt["kandidaten"]] == ["q1", "q2"]
    assert gesamt["ueberschneidung"] == 0


def test_ohne_zweite_abfrage_bleibt_die_erste():
    q1 = {"query": "A", "treffer_gesamt": 2,
          "kandidaten": [_k(pmcid="PMC1"), _k(pmcid="PMC2")]}
    gesamt = suche_zweistufig(q1, {"query": "", "kandidaten": [],
                                   "treffer_gesamt": 0})
    assert gesamt["nach_deduplizierung"] == 2
    assert gesamt["q2"]["treffer_gesamt"] == 0
    assert gesamt["q2"]["uebernommen"] == 0
    assert gesamt["treffer_gesamt"] == 2


def test_synonym_abfrage_ohne_modell_erfindet_nichts():
    ergebnis = asyncio.run(baue_synonym_suchstring(None, "Frage", {}))
    assert ergebnis["query"] == ""
    assert ergebnis["quelle"] == "keine"
    assert "kein Modell" in ergebnis["hinweis"]


def test_synonym_abfrage_verwirft_unbrauchbare_antwort():
    class _Modell:
        async def chat(self, *args, **kwargs):
            return "keine Ahnung"

    ergebnis = asyncio.run(baue_synonym_suchstring(_Modell(), "Frage", {}))
    assert ergebnis["query"] == ""
    assert "verworfen" in ergebnis["hinweis"]


def test_synonym_abfrage_nimmt_eine_gefeldete_abfrage():
    class _Modell:
        async def chat(self, *args, **kwargs):
            return ("OPEN_ACCESS:Y AND HAS_FT:Y AND "
                    "PUB_TYPE:\"Randomized Controlled Trial\" AND "
                    "TITLE_ABS:(\"5-HT3\" OR zofran) AND TITLE_ABS:placebo")

    ergebnis = asyncio.run(baue_synonym_suchstring(_Modell(), "Frage", {}))
    assert ergebnis["quelle"] == "modell"
    assert "TITLE_ABS:" in ergebnis["query"]


# ------------------------------------------------- Modell-Abfrage: Klammern
from research_agent.meta import literature  # noqa: E402


class _FakeLLM:
    """Modell fuer Tests: gibt die Antworten der Reihe nach zurueck."""

    def __init__(self, antworten):
        self.antworten = list(antworten)
        self.aufrufe = 0

    async def chat(self, messages, temperature=0.0, max_tokens=0):
        self.aufrufe += 1
        wert = self.antworten.pop(0)
        if isinstance(wert, Exception):
            raise wert
        return wert


def test_abfrage_ohne_klammern_wird_verworfen():
    # Lauf 20261213_180856: UND und ODER ohne Klammern ergab 0 Treffer.
    llm = _FakeLLM(['TITLE_ABS:"early" AND TITLE_ABS:"school" OR '
                    'TITLE_ABS:"grades" AND OPEN_ACCESS:Y'])
    ergebnis = asyncio.run(literature.baue_suchstring(
        llm, "Frage", {"intervention": "early childhood IQ",
                       "outcome": "academic achievement"}))
    assert ergebnis["quelle"] == "regel"
    assert "Klammern" in ergebnis["hinweis"]
    assert ergebnis["query"].startswith("(TITLE_ABS")


def test_abfrage_mit_klammern_wird_uebernommen():
    query = ('(TITLE_ABS:"a" OR TITLE_ABS:"b") AND (TITLE_ABS:"c") '
             'AND OPEN_ACCESS:Y AND HAS_FT:Y')
    llm = _FakeLLM([query])
    ergebnis = asyncio.run(literature.baue_suchstring(
        llm, "Frage", {"intervention": "a", "outcome": "c"}))
    assert ergebnis["quelle"] == "modell"
    assert ergebnis["query"] == query


def test_unausgeglichene_klammern_werden_verworfen():
    assert literature._klammergrund('(TITLE_ABS:"a" AND (TITLE_ABS:"b"') != ""
    assert literature._klammergrund('(TITLE_ABS:"a" OR TITLE_ABS:"b") AND '
                                    'OPEN_ACCESS:Y') == ""


def test_zeitueberschreitung_bekommt_einen_zweiten_versuch():
    query = '(TITLE_ABS:"a") AND OPEN_ACCESS:Y AND HAS_FT:Y'
    llm = _FakeLLM([asyncio.TimeoutError("zu langsam"), query])
    ergebnis = asyncio.run(literature.baue_suchstring(
        llm, "Frage", {"intervention": "a", "outcome": "c"}))
    assert llm.aufrufe == 2
    assert ergebnis["quelle"] == "modell"


def test_suchstring_entfernt_den_populationsblock():
    # Lauf 20261213_190602: die Population in der Kette machte q1 zu 0.
    query = ('TITLE_ABS:"school-age children" AND TITLE_ABS:"early childhood IQ" '
             'AND TITLE_ABS:"academic achievement" AND OPEN_ACCESS:Y AND HAS_FT:Y')
    llm = _FakeLLM([query])
    ergebnis = asyncio.run(literature.baue_suchstring(
        llm, "Frage", {"population": "school-age children",
                       "intervention": "early childhood IQ",
                       "outcome": "academic achievement"}))
    assert ergebnis["quelle"] == "modell"
    assert "school-age children" not in ergebnis["query"]
    assert "Population" in ergebnis["hinweis"]
    assert "OPEN_ACCESS:Y" in ergebnis["query"]


# ---------------------------------------------------------------------------
# Volltext-Abruf: parallel, hartes Gesamtlimit, Wiederholung nach 503
# ---------------------------------------------------------------------------

@contextmanager
def _server(handler):
    """Kleiner HTTP-Server auf einem freien Port; liefert seine Basis-URL."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server.daemon_threads = True
    faden = threading.Thread(target=server.serve_forever, daemon=True)
    faden.start()
    try:
        yield "http://127.0.0.1:%d" % server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


class _StillerHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # kein Rauschen im Testlauf
        return


def test_abrufen_wiederholt_nach_zwei_503(tmp_path, monkeypatch):
    """Der dritte Versuch liefert die Datei, die ersten zwei antworten 503."""
    monkeypatch.setattr(literature, "BACKOFF_SEKUNDEN", (0.0, 0.0, 0.0, 0.0))

    class Handler(_StillerHandler):
        aufrufe = 0

        def do_GET(self):
            Handler.aufrufe += 1
            if Handler.aufrufe <= 2:
                self.send_response(503)
                self.send_header("Retry-After", "0")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            inhalt = b"<article>angekommen</article>"
            self.send_response(200)
            self.send_header("Content-Length", str(len(inhalt)))
            self.end_headers()
            self.wfile.write(inhalt)

    with _server(Handler) as basis:
        ergebnis = literature.abrufen(basis + "/PMC1/fullTextXML")
    assert ergebnis == b"<article>angekommen</article>"
    assert Handler.aufrufe == 3


def test_abrufen_bricht_bei_langsamem_troepfeln_nach_dem_gesamtlimit_ab(monkeypatch):
    """Troepfelt der Server, greift das harte Limit, nicht nur die Lesepause."""
    gestoppt = threading.Event()

    class Handler(_StillerHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "100000")
            self.end_headers()
            try:
                while not gestoppt.wait(0.2):
                    self.wfile.write(b"x")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                pass

    with _server(Handler) as basis:
        start = time.monotonic()
        with pytest.raises(RuntimeError) as fehler:
            literature.abrufen(basis + "/PMC1/fullTextXML", versuche=1,
                               timeout=5, gesamt_limit=1.0)
        vergangen = time.monotonic() - start
        gestoppt.set()
    assert "Gesamtlimit" in str(fehler.value)
    assert vergangen < 6.0, "der Abruf haengt trotz Gesamtlimit (%.1f s)" % vergangen


def _xml(zeichen: int = 6000) -> bytes:
    """PMC-aehnliches XML, das als Text deutlich ueber 5000 Zeichen ergibt."""
    absatz = "<p>%s</p>" % ("Ergebnis der Studie mit Zahlen. " * 3)
    anzahl = max(1, zeichen // len(absatz) + 1)
    return ("<article><body>%s</body></article>" % (absatz * anzahl)).encode(
        "utf-8")


def test_hole_volltexte_laedt_vier_studien_parallel(tmp_path, monkeypatch):
    """Vier Abrufe gleichzeitig: die Gesamtzeit bleibt unter der Summe."""
    inhalt = _xml()

    class Handler(_StillerHandler):
        def do_GET(self):
            time.sleep(0.6)          # je Anfrage 0,6 s Wartezeit
            self.send_response(200)
            self.send_header("Content-Type", "application/xml")
            self.send_header("Content-Length", str(len(inhalt)))
            self.end_headers()
            self.wfile.write(inhalt)

    with _server(Handler) as basis:
        monkeypatch.setattr(literature, "EPMC_REST", basis)
        monkeypatch.setattr(literature, "_NETZ", literature.deque())
        start = time.monotonic()
        ergebnis = literature.hole_volltexte(
            ["PMC1", "PMC2", "PMC3", "PMC4"], tmp_path, max_workers=4)
        vergangen = time.monotonic() - start
    assert set(ergebnis) == {"PMC1", "PMC2", "PMC3", "PMC4"}
    for pmcid, eintrag in ergebnis.items():
        assert not eintrag["fehler"], (pmcid, eintrag["fehler"])
        assert len(eintrag["text"]) > 5000
        assert (tmp_path / ("%s.txt" % pmcid)).is_file()
    # Nacheinander waeren es 4 x 0,6 s = 2,4 s; parallel bleibt es bei ~0,6 s.
    assert vergangen < 1.8, "nicht parallel geladen (%.1f s)" % vergangen
