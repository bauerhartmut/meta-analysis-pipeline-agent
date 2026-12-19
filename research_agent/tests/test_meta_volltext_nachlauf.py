"""Volltextabruf: Cache aus anderen Laeufen und Nachlauf fuer Fehlschlaege."""
from __future__ import annotations

import gzip
import io
from collections import deque

import pytest

from research_agent.meta import literature as L

_XML = ("<article><body><p>" + "Cognitive ability and school grades. " * 200
        + "</p></body></article>")


def _ohne_netz(monkeypatch, antworten, ncbi=None):
    """`abrufen` liefert der Reihe nach die Eintraege (Exception wird geworfen)."""
    aufrufe = []

    def von_ncbi(pmcid):
        if ncbi is None:
            raise RuntimeError("NCBI weg")
        return ncbi
    monkeypatch.setattr(L, "_von_ncbi", von_ncbi)
    monkeypatch.setattr(L, "_NETZ", deque())

    def abrufen(url, *a, **kw):
        aufrufe.append((url, kw.get("timeout"), kw.get("gesamt_limit")))
        wert = antworten.pop(0)
        if isinstance(wert, Exception):
            raise wert
        return wert
    monkeypatch.setattr(L, "abrufen", abrufen)
    return aufrufe


def test_text_aus_anderem_lauf_ersetzt_den_abruf(tmp_path, monkeypatch):
    alt = tmp_path / "lauf_alt" / "fulltext"
    alt.mkdir(parents=True)
    (alt / "PMC1.txt").write_text("x" * 6000, encoding="utf-8")
    aufrufe = _ohne_netz(monkeypatch, [])
    neu = tmp_path / "lauf_neu" / "fulltext"
    erg = L.hole_volltexte(["PMC1"], neu, cache_ordner=[alt], nachlauf_pause=0)
    assert erg["PMC1"]["fehler"] == ""
    assert erg["PMC1"]["herkunft"] == "anderer_lauf"
    assert (neu / "PMC1.txt").exists() and aufrufe == []


def test_zu_kurzer_fremdtext_zaehlt_nicht(tmp_path, monkeypatch):
    alt = tmp_path / "a" / "fulltext"
    alt.mkdir(parents=True)
    (alt / "PMC1.txt").write_text("kurz", encoding="utf-8")
    aufrufe = _ohne_netz(monkeypatch, [_XML.encode()])
    erg = L.hole_volltexte(["PMC1"], tmp_path / "b", cache_ordner=[alt],
                           max_workers=1, nachlauf_pause=0)
    assert erg["PMC1"]["fehler"] == "" and len(aufrufe) == 1


def test_nachlauf_holt_gescheiterten_abruf(tmp_path, monkeypatch):
    # Je Runde: kurzer Versuch, NCBI, dann Europe PMC mit vollen Zeitlimits.
    aufrufe = _ohne_netz(monkeypatch, [RuntimeError("Timeout")] * 3 + [_XML.encode()])
    meldungen = []
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1,
                           nachlauf_pause=0, log=meldungen.append)
    assert erg["PMC1"]["fehler"] == "" and erg["PMC1"]["nachlauf"] is True
    # Der Nachlauf nutzt die laengeren Zeitlimits.
    assert aufrufe[3][1:] == (L.NACHLAUF_SOCKET, L.NACHLAUF_GESAMT)
    assert any("Nachlauf" in m for m in meldungen)


def test_nachlauf_gibt_beide_gruende_bei_erneutem_fehler(tmp_path, monkeypatch):
    _ohne_netz(monkeypatch, [RuntimeError("erst")] * 2 + [RuntimeError("dann")] * 2)
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1,
                           nachlauf_pause=0)
    assert "erst" in erg["PMC1"]["fehler"] and "dann" in erg["PMC1"]["fehler"]


def test_kein_nachlauf_fuer_zu_kurzen_volltext(tmp_path, monkeypatch):
    aufrufe = _ohne_netz(monkeypatch, [b"<article><body><p>kurz</p></body></article>"])
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1,
                           nachlauf_pause=0)
    assert "zu kurz" in erg["PMC1"]["fehler"] and len(aufrufe) == 1


def test_ncbi_springt_ein_und_wird_als_herkunft_genannt(tmp_path, monkeypatch):
    aufrufe = _ohne_netz(monkeypatch, [RuntimeError("503")], ncbi=_XML.encode())
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1, nachlauf_pause=0)["PMC1"]
    assert erg["fehler"] == "" and erg["herkunft"] == "ncbi" and "nachlauf" not in erg
    assert len(aufrufe) == 1 and aufrufe[0][2] == L.ERSTVERSUCH_SEKUNDEN


def test_europe_pmc_bleibt_erste_quelle(tmp_path, monkeypatch):
    _ohne_netz(monkeypatch, [_XML.encode()], ncbi=b"falsch")
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1, nachlauf_pause=0)["PMC1"]
    assert erg["fehler"] == "" and "herkunft" not in erg


def test_bei_gemessener_stoerung_geht_es_direkt_zu_ncbi(tmp_path, monkeypatch):
    aufrufe = _ohne_netz(monkeypatch, [], ncbi=_XML.encode())
    for _ in range(3):
        L._merke_abruf(L.EPMC_REST, L.time.monotonic(), 0, False)
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1, nachlauf_pause=0)["PMC1"]
    assert erg["herkunft"] == "ncbi" and aufrufe == []


def test_ncbi_ohne_volltext_zaehlt_nicht_und_stoert_die_messung_nicht(monkeypatch):
    monkeypatch.setattr(L, "_NETZ", deque())
    monkeypatch.setattr(L, "NCBI_ABSTAND", 0)
    monkeypatch.setattr(L.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"<article><front/></article>"))
    with pytest.raises(ValueError, match="kein Volltext"):
        L._von_ncbi("PMC1")
    assert L.netz_lage()["abrufe"] == 0


def test_abruf_bittet_um_komprimierung_und_packt_aus(monkeypatch):
    gesehen = []

    def auf(req, timeout):
        gesehen.append(req.get_header("Accept-encoding"))
        return io.BytesIO(gzip.compress(b"inhalt"))
    monkeypatch.setattr(L, "_NETZ", deque())
    monkeypatch.setattr(L.urllib.request, "urlopen", auf)
    assert L.abrufen("http://x") == b"inhalt" and gesehen == ["gzip"]
