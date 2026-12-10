"""Lokale Review-Oberflaeche fuer einen hybriden Metaanalyse-Lauf.

Der hybride Lauf pausiert nach Extraktion, Vergleichs-Gate und Span-Pruefung.
Diese Oberflaeche zeigt den Zwischenstand (`berichte/review.json`), nimmt
menschliche Entscheidungen je Zeile entgegen und loest auf Knopfdruck das
Pooling aus.

Bewusst schlank: Standardbibliothek (`http.server`), kein JavaScript, keine
zusaetzliche Abhaengigkeit. Der Server bindet nur an `127.0.0.1`.

Drei Regeln, die die Oberflaeche durchsetzt:

1. **Ein Zitat ohne Treffer im Volltext ist keine Korrektur.** Wird das Zitat
   geaendert, laeuft `locate_quote` gegen den gespeicherten Volltext; ohne
   Treffer bleibt alles, wie es war.
2. **Zahlen werden geprueft, nicht geglaubt.** `events > n` wird abgelehnt.
3. **Der Mensch entscheidet je Zeile.** Offen, freigegeben, abgelehnt - und
   jede Entscheidung steht in `review.json` und in der Lauf-Datenbank.
"""

from __future__ import annotations

import html
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, List, Optional
from urllib.parse import parse_qs

from . import review

CSS = """
body { font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
       margin: 1.5rem; color: #1b1b1b; background: #fbfbfb; }
h1 { font-size: 1.4rem; margin-bottom: .2rem; }
h2 { font-size: 1.1rem; margin-top: 1.6rem; }
p.hinweis { color: #444; max-width: 60rem; }
table { border-collapse: collapse; width: 100%; margin-top: .8rem;
        font-size: .86rem; background: #fff; }
th, td { border: 1px solid #d8d8d8; padding: .35rem .45rem;
         vertical-align: top; text-align: left; }
th { background: #f0f0f0; font-weight: 600; }
tr.freigegeben td { background: #f2fbf2; }
tr.abgelehnt td { background: #fdf2f2; }
mark { background: #ffe58f; padding: 0 .1rem; }
code, .mono { font-family: ui-monospace, Consolas, monospace; font-size: .8rem; }
.ausschnitt { max-width: 34rem; white-space: pre-wrap; }
.knopf { display: inline-block; padding: .35rem .7rem; margin: .15rem .2rem
         .15rem 0; border: 1px solid #999; border-radius: .3rem;
         background: #fff; cursor: pointer; font-size: .82rem; }
.knopf.haupt { background: #14532d; color: #fff; border-color: #14532d; }
.knopf.stop { background: #7f1d1d; color: #fff; border-color: #7f1d1d; }
form.inline { display: inline; }
.fehler { background: #fdecec; border: 1px solid #b91c1c; color: #7f1d1d;
          padding: .5rem .7rem; margin: .8rem 0; border-radius: .3rem; }
.status { color: #555; font-size: .85rem; }
input[type=number] { width: 5.5rem; }
input[type=text] { width: 100%; }
"""


# ------------------------------------------------------------------ Hilfsmittel
def _text(wert, standard: str = "-") -> str:
    """Ein Anzeigewert als Text; fehlende Werte werden zum Platzhalter."""
    if wert is None or wert == "":
        return standard
    return str(wert)


def _zahl(wert, stellen: int = 3) -> str:
    if wert is None or wert == "":
        return "-"
    try:
        return ("%." + str(int(stellen)) + "f") % float(wert)
    except (TypeError, ValueError):
        return _text(wert)


def _esc(wert) -> str:
    return html.escape(_text(wert), quote=True)


def ausschnitt_html(ausschnitt: str, quote: str) -> str:
    """Der Ausschnitt mit fett markiertem Zitat - vollstaendig escaped.

    Gesucht wird der erste Treffer des Zitats im Ausschnitt. Ein Zitat, das
    im Ausschnitt nicht steht (etwa nach einer Kuerzung), bleibt unmarkiert;
    die Stelle wird dann nicht erfunden.
    """
    roh = _text(ausschnitt, "")
    zit = _text(quote, "")
    if not roh:
        return "<em>kein Kontext-Ausschnitt</em>"
    stelle = roh.find(zit) if zit else -1
    if stelle < 0:
        return html.escape(roh, quote=False)
    vorher = html.escape(roh[:stelle], quote=False)
    mitte = html.escape(roh[stelle:stelle + len(zit)], quote=False)
    nachher = html.escape(roh[stelle + len(zit):], quote=False)
    return vorher + "<mark>" + mitte + "</mark>" + nachher


def _form(felder: Dict[str, str], knopf: str, klasse: str = "knopf",
          ziel: str = "/entscheidung") -> str:
    teile = ['<form class="inline" method="post" action="%s">' % _esc(ziel)]
    for name, wert in felder.items():
        if name in ("events", "events_control", "n_treatment", "n_control"):
            teile.append('<input type="number" name="%s" value="%s" '
                         'placeholder="%s">' % (_esc(name), _esc(wert), _esc(name)))
        elif name == "quote":
            teile.append('<input type="text" name="quote" value="%s">' % _esc(wert))
        else:
            teile.append('<input type="hidden" name="%s" value="%s">'
                         % (_esc(name), _esc(wert)))
    teile.append('<button class="%s" type="submit">%s</button></form>'
                 % (_esc(klasse), _esc(knopf)))
    return "".join(teile)


def _kopfzeile(zustand: dict) -> str:
    pico = zustand.get("pico") or {}
    zeilen = ["<h1>Review: %s</h1>" % _esc(zustand.get("lauf") or "Lauf"),
              '<p class="status">Status: %s · Modus: %s</p>'
              % (_esc(zustand.get("status") or "-"),
                 _esc(zustand.get("modus") or "hybrid")),
              '<p class="hinweis">Pruefen Sie je Zeile die Rohzahlen, das '
              'Vergleichs-Gate und das Zitat im Kontext. Freigegebene Zeilen '
              'gehen in das Pooling; abgelehnte bleiben sichtbar und draussen. '
              'Erst <strong>Freigeben &amp; Poolen</strong> startet Pooling, '
              'R-Gegenrechnung und Manuskript.</p>',
              '<table><tr><th>Population</th><th>Intervention</th>'
              '<th>Comparison</th><th>Outcome</th></tr><tr>'
              '<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr></table>'
              % (_esc((pico or {}).get("population")),
                 _esc((pico or {}).get("intervention")),
                 _esc((pico or {}).get("comparison")),
                 _esc((pico or {}).get("outcome")))]
    return "".join(zeilen)


def _knopfleiste(zustand: dict) -> str:
    offen = sum(1 for z in (zustand.get("zeilen") or [])
                if str(z.get("entscheidung") or review.OFFEN) == review.OFFEN)
    freigegeben = sum(1 for z in (zustand.get("zeilen") or [])
                      if z.get("entscheidung") == review.FREIGEGEBEN)
    abgelehnt = sum(1 for z in (zustand.get("zeilen") or [])
                    if z.get("entscheidung") == review.ABGELEHNT)
    return ('<p class="status">Zeilen: %d offen, %d freigegeben, %d abgelehnt.'
            '</p><p><form class="inline" method="post" action="/freigeben">'
            '<button class="knopf haupt" type="submit">Freigeben &amp; Poolen'
            '</button></form> <form class="inline" method="post" '
            'action="/abbrechen"><button class="knopf stop" type="submit">'
            'Abbrechen</button></form></p>'
            % (offen, freigegeben, abgelehnt))


def _zeilentabelle(zustand: dict) -> str:
    zeilen = zustand.get("zeilen") or []
    if not zeilen:
        return "<p>Keine Effektzeilen im Zwischenstand.</p>"
    kopf = ("<tr><th>Zeile</th><th>Studie</th><th>Outcome / Vergleich</th>"
            "<th>E1/n1</th><th>E2/n2</th><th>g</th><th>Gate</th>"
            "<th>Span</th><th>Beleg im Kontext</th><th>Entscheidung</th></tr>")
    teile = ['<table>', kopf]
    for zeile in zeilen:
        entscheidung = str(zeile.get("entscheidung") or review.OFFEN)
        klasse = {review.FREIGEGEBEN: "freigegeben",
                  review.ABGELEHNT: "abgelehnt"}.get(entscheidung, "")
        row_id = _text(zeile.get("row_id"), "")
        e1 = "%s/%s" % (_text(zeile.get("events")), _text(zeile.get("n_treatment")))
        e2 = "%s/%s" % (_text(zeile.get("events_control")),
                        _text(zeile.get("n_control")))
        gate = _text(zeile.get("vergleich_gate"))
        if zeile.get("vergleich_grund"):
            gate += " (%s)" % _text(zeile.get("vergleich_grund"))
        span = _text(zeile.get("verifikation"))
        if zeile.get("quarantaene"):
            span += " · Quarantaene: %s" % _text(zeile.get("quarantaene"))
        if zeile.get("korrigiert"):
            span += " · korrigiert"
        knopf_frei = _form({"row_id": row_id,
                            "entscheidung": review.FREIGEGEBEN}, "Freigeben",
                           "knopf haupt")
        knopf_ab = _form({"row_id": row_id,
                          "entscheidung": review.ABGELEHNT}, "Ablehnen")
        knopf_korr = _form({"row_id": row_id,
                            "entscheidung": review.FREIGEGEBEN,
                            "events": _text(zeile.get("events"), ""),
                            "events_control": _text(zeile.get("events_control"), ""),
                            "n_treatment": _text(zeile.get("n_treatment"), ""),
                            "n_control": _text(zeile.get("n_control"), ""),
                            "quote": _text(zeile.get("quote"), "")},
                           "Korrigieren & freigeben")
        teile.append(
            '<tr class="%s"><td class="mono">%s</td>'
            '<td>%s<br><span class="status">%s</span></td>'
            '<td>%s<br><span class="status">%s</span></td>'
            '<td class="mono">%s</td><td class="mono">%s</td>'
            '<td class="mono">%s</td><td>%s</td><td>%s</td>'
            '<td class="ausschnitt">%s</td>'
            '<td>%s<br>%s%s%s</td></tr>'
            % (klasse, _esc(row_id), _esc(zeile.get("pmcid")),
               _esc(zeile.get("titel")), _esc(zeile.get("outcome")),
               _esc(zeile.get("comparison")), _esc(e1), _esc(e2),
               _esc(_zahl(zeile.get("est"))), _esc(gate), _esc(span),
               ausschnitt_html(zeile.get("ausschnitt") or "",
                               zeile.get("quote") or ""),
               _esc(entscheidung), knopf_frei, knopf_ab, knopf_korr))
    teile.append("</table>")
    return "".join(teile)


def _listen(zustand: dict) -> str:
    teile: List[str] = []
    entfernt = zustand.get("entfernt") or []
    teile.append("<h2>Von der Armpruefung entfernt (%d)</h2>" % len(entfernt))
    if entfernt:
        teile.append("<table><tr><th>Studie</th><th>Zeile</th><th>Grund</th></tr>")
        for eintrag in entfernt:
            teile.append("<tr><td>%s</td><td class=\"mono\">%s</td><td>%s</td></tr>"
                         % (_esc(eintrag.get("source_id")),
                            _esc(eintrag.get("row_id")),
                            _esc(eintrag.get("grund"))))
        teile.append("</table>")
    else:
        teile.append("<p>Keine Zeile wurde entfernt.</p>")
    abstinenz = zustand.get("abstinenz") or []
    teile.append("<h2>Abstinenz je Studie (%d)</h2>" % len(abstinenz))
    if abstinenz:
        teile.append("<table><tr><th>Studie</th><th>Grund</th></tr>")
        for eintrag in abstinenz:
            teile.append("<tr><td>%s</td><td>%s</td></tr>"
                         % (_esc(eintrag.get("source_id")),
                            _esc(eintrag.get("grund"))))
        teile.append("</table>")
    else:
        teile.append("<p>Keine Studie ohne poolbare Zeile.</p>")
    return "".join(teile)


def seite(zustand: dict) -> str:
    """Die Uebersichtsseite als vollstaendiges HTML-Dokument."""
    zustand = zustand or {}
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>Review</title><style>%s</style></head><body>%s%s%s%s"
            "</body></html>"
            % (CSS, _kopfzeile(zustand), _knopfleiste(zustand),
               _zeilentabelle(zustand), _listen(zustand)))


def _meldung_seite(titel: str, inhalt: str) -> str:
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>%s</title><style>%s</style></head><body><h1>%s</h1>"
            "%s</body></html>" % (_esc(titel), CSS, _esc(titel), inhalt))


def _ergebnis_seite(ergebnis: Optional[dict]) -> str:
    if ergebnis is None:
        return _meldung_seite("Freigegeben",
                              "<p>Freigabe ohne Rueckgabe.</p>")
    text = json.dumps(ergebnis, ensure_ascii=False, indent=2)
    return _meldung_seite(
        "Freigegeben und gepoolt",
        "<p>Pooling, R-Gegenrechnung und Manuskript sind gelaufen. "
        "Der Server stoppt jetzt.</p><pre>%s</pre>" % html.escape(text))


def _fehler(text: str, zustand: dict) -> str:
    seite_html = seite(zustand).replace(
        "<body>", "<body><div class=\"fehler\">%s</div>" % html.escape(text), 1)
    return seite_html


# ------------------------------------------------------------------ Korrektur
def _pruefe_zitat(db_pfad: str, text_id: str, quote: str):
    """(start, ende, grund): neuer Span fuer ein geaendertes Zitat."""
    if not str(quote or "").strip():
        return None, None, "Zitat ist leer"
    if not db_pfad:
        return None, None, "kein Datenbankpfad gesetzt"
    try:
        from ..database import Database
        from .extraction import locate_quote

        text = Database(str(db_pfad)).read_source_text(str(text_id or "")) or ""
    except Exception as exc:  # Datenbank nicht lesbar: keine Korrektur
        return None, None, "Volltext nicht lesbar (%r)" % (exc,)
    if not text:
        return None, None, "Volltext nicht lesbar"
    span = locate_quote(text, quote)
    if span is None:
        return None, None, "Zitat steht nicht im Volltext"
    return int(span.start), int(span.end), ""


def _zahlen_pruefen(werte: Dict[str, object]) -> str:
    """Grund, warum die Zahlen nicht gelten - oder ''."""
    zahlen = {}
    for name in ("events", "events_control", "n_treatment", "n_control"):
        roh = werte.get(name)
        if roh is None or str(roh).strip() == "":
            continue
        try:
            zahlen[name] = int(str(roh).strip())
        except ValueError:
            return "'%s' ist keine ganze Zahl" % name
        if zahlen[name] < 0:
            return "'%s' ist negativ" % name
    if "events" in zahlen and "n_treatment" in zahlen \
            and zahlen["events"] > zahlen["n_treatment"]:
        return "Ereignisse (Intervention) groesser als Armzahl"
    if "events_control" in zahlen and "n_control" in zahlen \
            and zahlen["events_control"] > zahlen["n_control"]:
        return "Ereignisse (Kontrolle) groesser als Armzahl"
    return ""


def _wende_korrektur(zeile: dict, form: Dict[str, str], db_pfad: str) -> str:
    """Aendert eine Zeile an Ort und Stelle. Rueckgabe: Fehlergrund oder ''."""
    grund = _zahlen_pruefen(form)
    if grund:
        return grund
    geaendert = False
    for name in ("events", "events_control", "n_treatment", "n_control"):
        roh = form.get(name)
        if roh is None or str(roh).strip() == "":
            continue
        zeile[name] = int(str(roh).strip())
        geaendert = True
    neues_zitat = form.get("quote")
    if neues_zitat is not None and str(neues_zitat) != str(zeile.get("quote") or ""):
        start, ende, fehler = _pruefe_zitat(db_pfad, zeile.get("text_id"),
                                            str(neues_zitat))
        if fehler:
            return fehler
        zeile["quote"] = str(neues_zitat)
        zeile["quote_start"] = start
        zeile["quote_end"] = ende
        zeile["verifikation"] = "ok"
        text = ""
        try:
            from ..database import Database

            if db_pfad:
                text = Database(str(db_pfad)).read_source_text(
                    str(zeile.get("text_id") or "")) or ""
        except Exception:
            text = ""
        if text:
            ausschnitt = review.kontext_ausschnitt(text, start, ende)
            zeile.update({"ausschnitt": ausschnitt["ausschnitt"],
                          "ausschnitt_start": ausschnitt["ausschnitt_start"],
                          "ausschnitt_ende": ausschnitt["ausschnitt_ende"]})
        geaendert = True
    if geaendert:
        zeile["korrigiert"] = True
    return ""


# --------------------------------------------------------------------- Server
class _Lauf:
    """Geteilter Zustand zwischen Handlern und Aufrufer."""

    def __init__(self, verzeichnis: Path, lauf: str, db_pfad: str,
                 bei_freigabe: Optional[Callable[[], dict]],
                 log: Callable[[str], None]):
        self.verzeichnis = verzeichnis
        self.lauf = lauf or ""
        self.db_pfad = db_pfad or ""
        self.bei_freigabe = bei_freigabe
        self.log = log
        self.freigegeben = False
        self.abgebrochen = False
        self.ergebnis: Optional[dict] = None
        self.server: Optional[ThreadingHTTPServer] = None
        self.fehler = ""


def _handler_klasse(lauf: _Lauf):
    class Handler(BaseHTTPRequestHandler):
        server_version = "MetaReview/1.0"

        def log_message(self, *args, **kwargs):   # Konsole bleibt ruhig
            return

        # ---------------------------------------------------------- Antworten
        def _sende(self, inhalt: str, status: int = 200,
                   kopf: Optional[Dict[str, str]] = None) -> None:
            daten = inhalt.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(daten)))
            for name, wert in (kopf or {}).items():
                self.send_header(name, wert)
            self.end_headers()
            self.wfile.write(daten)

        def _weiter(self) -> None:
            self._sende("", 303, {"Location": "/"})

        def _stoppe_spaeter(self) -> None:
            server = lauf.server
            if server is None:
                return
            threading.Timer(0.3, server.shutdown).start()

        # --------------------------------------------------------------- GET
        def do_GET(self):                        # noqa: N802 (HTTP-API)
            if self.path.split("?")[0] not in ("/", "/index.html"):
                self._sende(_meldung_seite("Nicht gefunden",
                                           "<p>Unbekannter Pfad.</p>"), 404)
                return
            zustand = review.lade_review(lauf.verzeichnis)
            self._sende(seite(zustand))

        # -------------------------------------------------------------- POST
        def do_POST(self):                       # noqa: N802 (HTTP-API)
            pfad = self.path.split("?")[0]
            laenge = int(self.headers.get("Content-Length") or 0)
            roh = self.rfile.read(laenge).decode("utf-8", "replace") if laenge else ""
            form = {k: v[0] for k, v in parse_qs(roh, keep_blank_values=True).items()}
            if pfad == "/entscheidung":
                self._entscheidung(form)
            elif pfad == "/freigeben":
                self._freigeben()
            elif pfad == "/abbrechen":
                lauf.abgebrochen = True
                self._sende(_meldung_seite(
                    "Abgebrochen",
                    "<p>Der Lauf wurde ohne Pooling beendet. Der Zwischenstand "
                    "bleibt in <code>berichte/review.json</code> erhalten.</p>"))
                self._stoppe_spaeter()
            else:
                self._sende(_meldung_seite("Nicht gefunden",
                                           "<p>Unbekannter Pfad.</p>"), 404)

        def _entscheidung(self, form: Dict[str, str]) -> None:
            row_id = str(form.get("row_id") or "")
            entscheidung = str(form.get("entscheidung") or "")
            if entscheidung not in review.ENTSCHEIDUNGEN:
                self._sende(_meldung_seite(
                    "Ungueltige Entscheidung",
                    "<p>Erlaubt sind <code>human_approved</code> und "
                    "<code>human_rejected</code>.</p>"), 400)
                return
            zustand = review.lade_review(lauf.verzeichnis)
            zeile = next((z for z in (zustand.get("zeilen") or [])
                          if str(z.get("row_id")) == row_id), None)
            if zeile is None:
                self._sende(_meldung_seite(
                    "Unbekannte Zeile",
                    "<p>Die Zeile <code>%s</code> steht nicht im "
                    "Zwischenstand.</p>" % html.escape(row_id)), 404)
                return
            review.setze_zeilen_entscheidung(lauf.verzeichnis, row_id,
                                             entscheidung,
                                             str(form.get("notiz") or ""))
            zustand = review.lade_review(lauf.verzeichnis)
            zeile = next((z for z in (zustand.get("zeilen") or [])
                          if str(z.get("row_id")) == row_id), zeile)
            fehler = _wende_korrektur(zeile, form, lauf.db_pfad)
            if fehler:
                self._sende(_fehler(fehler, zustand), 400)
                return
            review.schreibe_review(lauf.verzeichnis, zustand)
            try:
                from ..database import Database

                if lauf.db_pfad:
                    review.speichere_entscheidung(
                        Database(str(lauf.db_pfad)), lauf.lauf, row_id,
                        entscheidung, str(form.get("notiz") or ""))
            except Exception as exc:      # Datenbank ist Protokoll, kein Gate
                lauf.log("Entscheidung nicht in der DB gespeichert: %r" % (exc,))
            self._weiter()

        def _freigeben(self) -> None:
            lauf.freigegeben = True
            if lauf.bei_freigabe is None:
                lauf.ergebnis = {"hinweis": "keine Freigabe-Funktion gesetzt"}
            else:
                try:
                    lauf.ergebnis = lauf.bei_freigabe()
                except Exception as exc:
                    lauf.fehler = repr(exc)
                    lauf.freigegeben = False
                    self._sende(_meldung_seite(
                        "Freigabe fehlgeschlagen",
                        "<p>%s</p>" % html.escape(repr(exc))), 500)
                    self._stoppe_spaeter()
                    return
            if lauf.db_pfad and lauf.lauf:
                try:
                    from ..database import Database

                    db_obj = Database(str(lauf.db_pfad))
                    # Nur aus der Pause heraus: der finale Lauf setzt danach
                    # selbst `complete`, und die Kette soll nicht zurueckfallen.
                    if review.aktueller_status(db_obj, lauf.lauf) in (
                            review.STATUS_WARTET, ""):
                        review.setze_status(
                            db_obj, lauf.lauf, review.STATUS_FREIGEGEBEN,
                            "Freigabe ueber die Review-Oberflaeche")
                except Exception as exc:
                    lauf.log("Status nicht gespeichert: %r" % (exc,))
            self._sende(_ergebnis_seite(lauf.ergebnis))
            self._stoppe_spaeter()

    return Handler


def starte(verzeichnis, bei_freigabe: Optional[Callable[[], dict]] = None, *,
           lauf: str = "", db_pfad: str = "", host: str = "127.0.0.1",
           port: int = 8765, blockierend: bool = True,
           log: Callable[[str], None] = print) -> dict:
    """Startet die Review-Oberflaeche und wartet auf Freigabe oder Abbruch.

    `bei_freigabe` wird beim Klick auf "Freigeben & Poolen" aufgerufen; die
    Rueckgabe ist ein dict, das die Ergebnis-Seite anzeigt. Ohne Funktion
    zeigt die Seite nur einen Hinweis.

    `blockierend=False` startet den Server in einem Thread und gibt ihn im
    Feld `server` zurueck (Feld `offen` sagt, ob der Review noch laeuft).
    """
    basis = Path(verzeichnis)
    laufname = lauf or basis.name
    zustand_lauf = _Lauf(basis, laufname, db_pfad or "", bei_freigabe, log)
    handler = _handler_klasse(zustand_lauf)
    server = ThreadingHTTPServer((host or "127.0.0.1", int(port)), handler)
    server.daemon_threads = True
    zustand_lauf.server = server
    echter_port = int(server.server_address[1])
    url = "http://%s:%d/" % (server.server_address[0], echter_port)
    log("Review-Oberflaeche: %s" % url)

    ergebnis = {"url": url, "port": echter_port, "freigegeben": False,
                "ergebnis": None, "offen": True}
    if blockierend:
        try:
            server.serve_forever(poll_interval=0.2)
        finally:
            server.server_close()
        ergebnis.update({"freigegeben": zustand_lauf.freigegeben,
                         "ergebnis": zustand_lauf.ergebnis,
                         "offen": not (zustand_lauf.freigegeben
                                       or zustand_lauf.abgebrochen),
                         "abgebrochen": zustand_lauf.abgebrochen})
        return ergebnis
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.2}, daemon=True)
    thread.start()
    ergebnis.update({"server": server, "thread": thread})
    return ergebnis


def stoppe(server) -> None:
    """Beendet den Server (aus einem anderen Thread als dem Handler)."""
    if server is None:
        return
    try:
        threading.Thread(target=server.shutdown, daemon=True).start()
    except Exception:
        pass


def main(argv=None) -> int:
    """Startet die Oberflaeche fuer einen vorhandenen Zwischenstand.

    Gedacht fuer einen Lauf, der schon pausiert hat: der Zustand kommt aus
    `berichte/review.json`. Ohne diese Datei gibt es nichts zu pruefen - dann
    endet der Aufruf mit Hinweis und Code 2, statt eine leere Seite zu zeigen.
    """
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m research_agent.meta.review_ui",
        description="Review-Oberflaeche fuer einen pausierten Metaanalyse-Lauf.")
    parser.add_argument("verzeichnis",
                        help="Lauf-Verzeichnis mit berichte/review.json")
    parser.add_argument("--port", type=int, default=8765,
                        help="Port (nur 127.0.0.1), Standard 8765")
    parser.add_argument("--db", default="",
                        help="Pfad der Lauf-Datenbank (Standard: <verzeichnis>/lauf.db)")
    parser.add_argument("--lauf", default="",
                        help="Name des Laufs (Standard: Verzeichnisname)")
    args = parser.parse_args(argv)
    basis = Path(args.verzeichnis)
    zustand = review.lade_review(basis)
    if not (zustand.get("zeilen") or zustand.get("lauf")):
        print("Kein Zwischenstand: %s fehlt oder ist leer."
              % (basis / "berichte" / review.REVIEW_DATEI))
        return 2
    db_pfad = args.db or str(basis / "lauf.db")
    print("Lauf: %s · Modus: %s · Zeilen: %d"
          % (zustand.get("lauf") or args.lauf or basis.name,
             zustand.get("modus") or "hybrid",
             len(zustand.get("zeilen") or [])))
    try:
        starte(basis, None, lauf=args.lauf or str(zustand.get("lauf") or ""),
               db_pfad=db_pfad, port=args.port)
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["starte", "stoppe", "seite", "main"]
