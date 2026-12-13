"""Markdown-Leseansicht fuer den Volltext-Reader der Review-Oberflaeche.

Der Reader zeigt den Volltext als formatiertes Dokument: Ueberschriften,
Absaetze, Listen und echte Tabellen aus Pipe-Zeilen. Die Anker bleiben der
**unveraenderte Rohtext**: jeder Block traegt `data-start` und `data-ende`
als Zeichen-Offsets, damit die Span-Pruefung (`fulltext[start:end] == quote`)
weiter gegen den Rohtext laeuft und die Ansicht trotzdem zur richtigen
Stelle springt.

Nur Standardbibliothek, kein Markdown-Paket. Nicht unterstuetzt und deshalb
bewusst nicht umgesetzt: eingebettetes HTML (wird escaped), Fussnoten,
Referenz-Links.
"""

from __future__ import annotations

import html
import re
from typing import Dict, Iterable, List, Optional, Sequence

_UEBERSCHRIFT = re.compile(r"^(#{1,6})\s+(.*)$")
_LISTE = re.compile(r"^\s*(?:[-*+]\s+|\d{1,3}[.)]\s+)(.*)$")
_TRENNER = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)+\|?\s*$")


def _inline(roh: str) -> str:
    """Fett, kursiv und Code - alles andere wird escaped."""
    text = html.escape(roh, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<em>\1</em>", text)
    return text


def _zellen(zeile: str) -> List[str]:
    roh = zeile.strip()
    if roh.startswith("|"):
        roh = roh[1:]
    if roh.endswith("|"):
        roh = roh[:-1]
    return [z.strip() for z in roh.split("|")]


def bloecke(text: str) -> List[Dict]:
    """Zerlegt den Rohtext in Bloecke - mit exakten Offsets je Block."""
    aus: List[Dict] = []
    if not text:
        return aus
    pos = 0
    aktuell: Optional[Dict] = None

    def schliesse() -> None:
        nonlocal aktuell
        if aktuell is not None:
            aus.append(aktuell)
            aktuell = None

    for zeile in text.split("\n"):
        start, ende = pos, pos + len(zeile)
        pos = ende + 1
        leer = not zeile.strip()
        if leer:
            schliesse()
            continue
        ueberschrift = _UEBERSCHRIFT.match(zeile)
        liste = _LISTE.match(zeile)
        tabelle = zeile.strip().startswith("|")
        if ueberschrift:
            schliesse()
            aus.append({"art": "h%d" % len(ueberschrift.group(1)),
                        "start": start, "ende": ende,
                        "zeilen": [(start, ueberschrift.group(2).strip())]})
            continue
        if tabelle:
            if aktuell is None or aktuell["art"] != "tabelle":
                schliesse()
                aktuell = {"art": "tabelle", "start": start, "ende": ende,
                           "zeilen": []}
            aktuell["zeilen"].append((start, zeile))
            aktuell["ende"] = ende
            continue
        if liste:
            if aktuell is None or aktuell["art"] != "liste":
                schliesse()
                aktuell = {"art": "liste", "start": start, "ende": ende,
                           "zeilen": []}
            aktuell["zeilen"].append((start, liste.group(1)))
            aktuell["ende"] = ende
            continue
        if aktuell is None or aktuell["art"] != "absatz":
            schliesse()
            aktuell = {"art": "absatz", "start": start, "ende": ende,
                       "zeilen": []}
        aktuell["zeilen"].append((start, zeile))
        aktuell["ende"] = ende
    schliesse()
    return aus


def _marken_im_block(block: Dict, marken: Sequence[Dict]) -> List[Dict]:
    return [m for m in marken
            if int(m.get("start", -1)) >= 0
            and int(m["start"]) < block["ende"]
            and int(m.get("ende", 0)) > block["start"]]


# Marken, die als einzelne Textstelle erscheinen. `quote` ist die Wertzeile,
# `fallzahl` die Fallzahl im Tabellenkopf (n1/n2), `wert` eine einzelne Zahl
# eines Vorschlags.
MARKIERTE = ("quote", "fallzahl", "wert")


def _marke_id(marke: Dict) -> str:
    return str(marke.get("id") or "ziel")


def _stellen(roh: str, block_start: int, marken: Sequence[Dict]) -> str:
    """Alle markierten Stellen eines Texts setzen, ohne Ueberlappung.

    Eine Marke, die eine andere schneidet, faellt weg: sonst entstehen
    verschachtelte `<mark>`. Ein Absatz mit zwei Zahlen bekommt so zwei
    eigene Marken, eine Zelle ihre Zitatstelle.
    """
    treffer = []
    for marke in marken:
        if str(marke.get("klasse")) not in MARKIERTE:
            continue
        a = max(0, int(marke["start"]) - block_start)
        b = min(len(roh), int(marke.get("ende", 0)) - block_start)
        if b > a:
            treffer.append((a, b, marke))
    if not treffer:
        return _inline(roh)
    treffer.sort(key=lambda t: (t[0], -t[1]))
    teile: List[str] = []
    pos = 0
    for a, b, marke in treffer:
        if a < pos:
            continue                       # schneidet die Marke davor
        klasse = "ziel wert" if str(marke.get("klasse")) == "wert" else "ziel"
        teile.append(_inline(roh[pos:a]))
        teile.append('<mark class="%s" id="%s">' % (klasse, _marke_id(marke)))
        teile.append(_inline(roh[a:b]))
        teile.append("</mark>")
        pos = b
    teile.append(_inline(roh[pos:]))
    return "".join(teile)


def _mit_marke(roh: str, block_start: int, marken: Sequence[Dict]) -> str:
    """Text eines Blocks escapen und die markierten Stellen setzen."""
    return _stellen(roh, block_start, marken)


def _zellen_mit_start(zeile: str) -> List[Dict]:
    """Zellen einer Pipe-Zeile mit ihrer Position in der Zeile."""
    aus: List[Dict] = []
    pos = 0
    for teil in zeile.split("|"):  # noqa: B007 - Position je Zelle
        inhalt = teil.strip()
        versatz = len(teil) - len(teil.lstrip())
        aus.append({"text": inhalt, "start": pos + versatz,
                    "ende": pos + versatz + len(inhalt)})
        pos += len(teil) + 1
    # Nur die Stuecke vor dem ersten und nach dem letzten Randstrich fallen
    # weg. Eine leere Zelle *zwischen* zwei Strichen ist eine echte Spalte:
    # `|  | Propofol n=412 |` hat eine leere Labelspalte - wer sie verwirft,
    # schiebt den Kopf eine Spalte nach links und setzt Armnamen ueber
    # fremde Zahlen (UI-Demo PMC13450604).
    if len(aus) > 1 and zeile.lstrip().startswith("|") and not aus[0]["text"]:
        aus = aus[1:]
    if len(aus) > 1 and zeile.rstrip().endswith("|") and not aus[-1]["text"]:
        aus = aus[:-1]
    return aus


def _zelle_html(zelle: Dict, zeile_start: int,
                marken: Sequence[Dict]) -> str:
    """Eine Zelle rendern - mit `<mark>` dort, wo eine Marke liegt."""
    return _stellen(zelle["text"], zeile_start + zelle["start"], marken)


def _tabelle_html(block: Dict, text: str, marken: Sequence[Dict]) -> str:
    kopf: Optional[Dict] = None
    koerper: List[Dict] = []
    for start, zeile in block["zeilen"]:
        if _TRENNER.match(zeile):
            continue
        eintrag = {"start": start, "zellen": _zellen_mit_start(zeile)}
        if kopf is None:
            kopf = eintrag
        else:
            koerper.append(eintrag)
    teile = ['<div class="tab-scroll"><table class="md-table">']
    if kopf is not None:
        kopf_rolle = ""
        if any(str(m.get("klasse")) == "kopf"
               and kopf["start"] <= int(m.get("start", -1)) <= kopf["start"] + 400
               for m in marken):
            kopf_rolle = ' data-rolle="kopf"'
        teile.append('<thead><tr data-start="%d"%s>' % (kopf["start"], kopf_rolle)
                     + "".join(
            "<th>%s</th>" % _zelle_html(z, kopf["start"], marken)
            for z in kopf["zellen"]) + "</tr></thead>")
    teile.append("<tbody>")
    for eintrag in koerper:
        marken_zeile = [m for m in marken
                        if int(m.get("start", -1)) >= eintrag["start"]
                        and int(m["start"]) <= eintrag["start"] + 400]
        klasse, rolle = "", ""
        # Fallzahlmarken im Kopf duerfen keine Koerperzeile einfaerben.
        wert_marken = [m for m in marken_zeile
                       if str(m.get("klasse")) in ("quote", "kopf", "kandidat")]
        if any(str(m.get("klasse")) == "quote" for m in wert_marken):
            klasse, rolle = ' class="hl-quote"', ' data-rolle="quote"'
        elif any(str(m.get("klasse")) == "kopf" for m in wert_marken):
            klasse, rolle = ' class="hl-kopf"', ' data-rolle="kopf"'
        elif wert_marken:
            klasse, rolle = ' class="kandidat"', ' data-rolle="kandidat"'
        # Abweichende Zellzahl: die Spalten stehen nicht sicher unter ihrem
        # Kopf. Sichtbar machen statt still ausrichten.
        schief = ""
        # Weniger Zellen (Zwischenueberschrift) ist harmlos; mehr Zellen als
        # der Kopf heisst: mindestens eine Zahl hat keine eigene Kopfspalte.
        if kopf is not None and len(eintrag["zellen"]) > len(kopf["zellen"]):
            schief = (' data-schief="1" title="Zeile hat %d Zellen, der Kopf %d '
                      '- Spaltenzuordnung pruefen"'
                      % (len(eintrag["zellen"]), len(kopf["zellen"])))
        teile.append('<tr%s data-start="%d"%s%s>' % (klasse, eintrag["start"],
                                                      rolle, schief) + "".join(
            "<td>%s</td>" % _zelle_html(z, eintrag["start"], marken)
            for z in eintrag["zellen"]) + "</tr>")
    teile.append("</tbody></table></div>")
    return "".join(teile)


def zu_html(text: str, marken: Optional[Iterable[Dict]] = None) -> str:
    """Der Volltext als HTML mit Ankern auf den Rohtext.

    `marken` sind Spans `{start, ende, klasse}` mit `klasse` in
    `quote`, `kopf`, `kandidat`, `fallzahl` oder `wert`. `quote`,
    `fallzahl` und `wert` bekommen ein `<mark>`; `kopf` und `kandidat`
    markieren den Block.
    """
    text = text or ""
    marken = [m for m in (marken or []) if isinstance(m, dict)]
    teile: List[str] = []
    for block in bloecke(text):
        treffer = _marken_im_block(block, marken)
        rolle = ""
        if any(str(m.get("klasse")) == "quote" for m in treffer):
            rolle = "quote"
        elif any(str(m.get("klasse")) == "kopf" for m in treffer):
            rolle = "kopf"
        elif treffer:
            rolle = "kandidat"
        kopf = ('<div class="md-block md-%s" data-start="%d" data-ende="%d"%s>'
                % (block["art"], block["start"], block["ende"],
                   ' data-rolle="%s"' % rolle if rolle else ""))
        if block["art"] == "tabelle":
            inhalt = _tabelle_html(block, text, treffer)
        elif block["art"] == "liste":
            punkte = "".join("<li>%s</li>" % _mit_marke(z, s, treffer)
                             for s, z in block["zeilen"])
            inhalt = "<ul>%s</ul>" % punkte
        elif block["art"].startswith("h"):
            stufe = block["art"][1]
            roh = " ".join(z for _s, z in block["zeilen"])
            inhalt = "<h%s>%s</h%s>" % (stufe,
                                        _mit_marke(roh, block["start"], treffer),
                                        stufe)
        else:
            roh = ""
            for i, (s, z) in enumerate(block["zeilen"]):
                roh += (" " if i else "") + z
            inhalt = "<p>%s</p>" % _mit_marke(roh, block["start"], treffer)
        teile.append(kopf + inhalt + "</div>")
    return "".join(teile) or '<p class="empty">Kein Volltext gespeichert.</p>'


def text_zu_html(text: str) -> str:
    """Vollstaendiges Dokument (fuer Export und Vorschau-Modal)."""
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>Vorschau</title><style>%s</style></head><body>%s"
            "</body></html>" % (EXPORT_CSS, zu_html(text)))


EXPORT_CSS = """
body { font-family: Georgia, "Times New Roman", serif; line-height:1.5;
       max-width:52rem; margin:2rem auto; padding:0 1rem; color:#1b1b1b;
       background:#fff; }
h1,h2,h3,h4 { font-family: system-ui, sans-serif; line-height:1.25; }
h1 { font-size:1.6rem; } h2 { font-size:1.25rem; margin-top:1.6rem; }
table { border-collapse:collapse; width:100%; margin:.8rem 0; font-size:.9rem; }
th, td { border:1px solid #cbd2d9; padding:.3rem .45rem; text-align:left;
         vertical-align:top; }
th { background:#eef2f6; }
code { background:#f1f3f5; padding:0 .2rem; border-radius:3px; }
blockquote { border-left:3px solid #cbd2d9; margin:.8rem 0; padding:.2rem .8rem;
             color:#444; }
"""


__all__ = ["zu_html", "text_zu_html", "bloecke", "EXPORT_CSS"]
