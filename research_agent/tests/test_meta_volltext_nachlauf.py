"""Volltextabruf: Cache aus anderen Laeufen und Nachlauf fuer Fehlschlaege."""
from __future__ import annotations

from research_agent.meta import literature as L

_XML = ("<article><body><p>" + "Cognitive ability and school grades. " * 200
        + "</p></body></article>")


def _ohne_netz(monkeypatch, antworten):
    """`abrufen` liefert der Reihe nach die Eintraege (Exception wird geworfen)."""
    aufrufe = []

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
    aufrufe = _ohne_netz(monkeypatch, [RuntimeError("Abruf fehlgeschlagen (Timeout)"),
                                       _XML.encode()])
    meldungen = []
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1,
                           nachlauf_pause=0, log=meldungen.append)
    assert erg["PMC1"]["fehler"] == "" and erg["PMC1"]["nachlauf"] is True
    # Der Nachlauf nutzt die laengeren Zeitlimits.
    assert aufrufe[1][1:] == (L.NACHLAUF_SOCKET, L.NACHLAUF_GESAMT)
    assert any("Nachlauf" in m for m in meldungen)


def test_nachlauf_gibt_beide_gruende_bei_erneutem_fehler(tmp_path, monkeypatch):
    _ohne_netz(monkeypatch, [RuntimeError("erst"), RuntimeError("dann")])
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1,
                           nachlauf_pause=0)
    assert "erst" in erg["PMC1"]["fehler"] and "dann" in erg["PMC1"]["fehler"]


def test_kein_nachlauf_fuer_zu_kurzen_volltext(tmp_path, monkeypatch):
    aufrufe = _ohne_netz(monkeypatch, [b"<article><body><p>kurz</p></body></article>"])
    erg = L.hole_volltexte(["PMC1"], tmp_path / "f", max_workers=1,
                           nachlauf_pause=0)
    assert "zu kurz" in erg["PMC1"]["fehler"] and len(aufrufe) == 1
