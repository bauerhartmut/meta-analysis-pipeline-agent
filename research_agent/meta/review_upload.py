"""Datei-Upload fuer die Review-Oberflaeche: PDF, Markdown, JATS-XML, Text.

Der Mensch soll eigene Studien in einen laufenden Review nachreichen koennen.
Dieses Modul macht die drei Schritte ohne Netz und ohne Modell:

1. **Datei lesen** - PDF ueber den Textlayer (pypdf), JATS-XML ueber die
   Absaetze und Tabellenzeilen, Markdown und Text direkt.
2. **Volltext speichern** - ueber `Database.save_source_text`, damit Reader
   und Span-Pruefung denselben Rohtext sehen.
3. **Zeile lesen** - die deterministische 2x2-Lesung (`reviewer`) gegen die
   PICO des Laufs. Ohne eindeutige Zeile wird die Studie zur Abstinenz, mit
   Grund - nie mit geratenen Zahlen.

Die Doppellektuere mit Modell laeuft nur, wenn der Aufrufer eine Funktion
mitgibt; ohne Modell bleibt `pass2` leer und das steht in der Zeile.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
from typing import Dict, List, Optional, Sequence, Tuple

ERLAUBTE_ENDUNGEN = (".pdf", ".md", ".markdown", ".txt", ".xml", ".jats")
MAX_BYTES = 40 * 1024 * 1024


def zerlege_multipart(inhalt: bytes, content_type: str) -> List[Dict]:
    """Felder aus einem `multipart/form-data`-Rumpf (nur Standardbibliothek)."""
    treffer = re.search(r'boundary="?([^";]+)"?', content_type or "")
    if not treffer:
        return []
    trenner = b"--" + treffer.group(1).encode("latin-1")
    felder: List[Dict] = []
    for teil in inhalt.split(trenner):
        teil = teil.strip(b"\r\n")
        if not teil or teil == b"--":
            continue
        kopf_ende = teil.find(b"\r\n\r\n")
        if kopf_ende < 0:
            continue
        roh_kopf = teil[:kopf_ende].decode("latin-1", "replace")
        daten = teil[kopf_ende + 4:]
        name = re.search(r'name="([^"]*)"', roh_kopf)
        dateiname = re.search(r'filename="([^"]*)"', roh_kopf)
        felder.append({"name": name.group(1) if name else "",
                       "dateiname": dateiname.group(1) if dateiname else "",
                       "daten": daten})
    return felder


def _xml_zu_text(daten: bytes) -> str:
    """JATS-XML als lesbarer Text: Absaetze, Titel, Tabellenzeilen als Pipes."""
    try:
        wurzel = ET.fromstring(daten)
    except ET.ParseError as exc:
        raise ValueError("XML nicht lesbar: %s" % exc)
    zeilen: List[str] = []

    def text_von(knoten) -> str:
        return re.sub(r"\s+", " ", "".join(knoten.itertext())).strip()

    for tabelle in wurzel.iter("table-wrap"):
        beschriftung = tabelle.find("label")
        titel = tabelle.find("caption")
        if beschriftung is not None or titel is not None:
            zeilen.append(text_von(beschriftung) if beschriftung is not None
                          else "")
            zeilen.append(text_von(titel) if titel is not None else "")
        for reihe in tabelle.iter("tr"):
            zellen = [text_von(z) for z in reihe]
            if any(zellen):
                zeilen.append("| " + " | ".join(zellen) + " |")
        zeilen.append("")
    for absatz in wurzel.iter("p"):
        text = text_von(absatz)
        if text:
            zeilen.append(text)
            zeilen.append("")
    if not any(z.strip() for z in zeilen):
        zeilen = [text_von(wurzel)]
    return "\n".join(zeilen).strip()


def text_aus_datei(dateiname: str, daten: bytes) -> Tuple[str, str, str]:
    """(text, art, fehler) - Art ist `pdf`, `xml`, `markdown` oder `text`."""
    name = (dateiname or "").strip().lower()
    if not name.endswith(ERLAUBTE_ENDUNGEN):
        return "", "", ("nicht unterstuetzt: %s (erlaubt: %s)"
                        % (dateiname, ", ".join(ERLAUBTE_ENDUNGEN)))
    if len(daten or b"") > MAX_BYTES:
        return "", "", "Datei ist groesser als 40 MB"
    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except Exception as exc:            # pragma: no cover - Umgebung
            return "", "", "PDF ohne pypdf nicht lesbar: %r" % (exc,)
        try:
            leser = PdfReader(io.BytesIO(daten))
            text = "\n".join((seite.extract_text() or "") for seite in leser.pages)
        except Exception as exc:
            return "", "", "PDF nicht lesbar: %r" % (exc,)
        if not text.strip():
            return "", "", "PDF ohne Textlayer (Scan) - bitte Text nachreichen"
        return text, "pdf", ""
    if name.endswith((".xml", ".jats")):
        try:
            return _xml_zu_text(daten), "xml", ""
        except ValueError as exc:
            return "", "", str(exc)
    text = daten.decode("utf-8", "replace")
    if not text.strip():
        return "", "", "Datei ist leer"
    return text, ("markdown" if name.endswith((".md", ".markdown")) else "text"), ""


def _sicherer_name(dateiname: str) -> str:
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", (dateiname or "studie").strip())
    return name[:80] or "studie"


def _titel(text: str, dateiname: str) -> str:
    for zeile in (text or "").split("\n")[:40]:
        roh = zeile.strip().lstrip("#").strip()
        if len(roh) >= 12 and not re.fullmatch(r"[\d\s.,;:|\-]+", roh):
            return roh[:180]
    return _sicherer_name(dateiname)


def _stunden_from_pico(outcome: str) -> Optional[int]:
    from .reviewer import _stunden

    return _stunden(outcome or "")


def registriere_studie(zustand: dict, db, dateiname: str, text: str,
                       verzeichnis, art: str = "") -> Dict:
    """Studie speichern und als Zeile oder Abstinenz in den Zustand haengen.

    Rueckgabe: `{"ok": True, "eintrag": {...}}` oder `{"ok": False, "fehler": ...}`.
    Der Aufrufer schreibt `review.json` und antwortet.
    """
    from pathlib import Path

    from . import reviewer
    from .literature import pico_begriffe
    from ..models import now_iso

    if not (text or "").strip():
        return {"ok": False, "fehler": "kein Text"}
    name = _sicherer_name(dateiname)
    ziel_ordner = Path(verzeichnis) / "hochgeladen"
    try:
        ziel_ordner.mkdir(parents=True, exist_ok=True)
        (ziel_ordner / name).write_bytes(text.encode("utf-8"))
    except OSError as exc:
        return {"ok": False, "fehler": "Datei nicht speicherbar: %r" % (exc,)}
    quelle = "upload:%s" % name
    text_id = ""
    if db is not None:
        zeile = db.save_source_text(quelle, text, kind=art or "text",
                                    origin_url="", sections=[]) or {}
        text_id = str(zeile.get("id") or "")
        try:
            db.save_source({"id": quelle, "title": _titel(text, name),
                            "url": "", "source_type": "upload",
                            "date_added": now_iso()})
        except Exception:
            pass           # die Quelle ist Komfort, kein Gate
    pico = zustand.get("pico") or {}
    begriffe = pico_begriffe(pico)
    kandidaten = reviewer._kandidaten_2x2(text, begriffe) if text else []
    ziel = _stunden_from_pico(str(pico.get("outcome") or ""))
    if ziel is not None:
        passend = [k for k in kandidaten if k.get("fenster") == ziel]
        if not passend:
            # Zeile ohne gedrucktes Zeitfenster gilt als kumulativ (wie im Auditor).
            passend = [k for k in kandidaten if k.get("fenster") is None]
    else:
        passend = [k for k in kandidaten if k.get("fenster") is None]
    titel = _titel(text, name)
    if len(passend) != 1:
        grund = ("keine Tabellenzeile mit zwei Ereigniszellen und "
                 "aufloesbaren Armnamen" if not kandidaten else
                 "%d Tabellenzeilen fuer das Outcome - Zuordnung nicht eindeutig"
                 % len(passend))
        zustand.setdefault("abstinenz", []).append({
            "source_id": name, "pmcid": name, "titel": titel,
            "text_id": text_id, "grund": grund})
        return {"ok": True, "art": "abstinenz", "titel": titel,
                "source_id": name, "grund": grund, "text_id": text_id}
    treffer = passend[0]
    row_id = "upload-%s" % name
    zeile = {
        "row_id": row_id, "text_id": text_id, "source_id": name,
        "pmcid": name, "titel": titel,
        "outcome": str(pico.get("outcome") or ""),
        "comparison": str(pico.get("comparison") or ""),
        "events": treffer["e1"], "n_treatment": treffer["n1"],
        "events_control": treffer["e2"], "n_control": treffer["n2"],
        "quote": treffer["quote"], "quote_start": treffer["start"],
        "quote_end": treffer["start"] + len(treffer["quote"]),
        "kopf": treffer["kopf"], "kopf_start": treffer["kopf_start"],
        "vergleich_gate": "offen (Upload, ohne Modell)",
        "vergleich_grund": "",
        "verifikation": "ok (Upload, zeichengleich)",
        "herkunft": "Upload (%s)" % (art or "text"),
        "pass1": {"e1": treffer["e1"], "n1": treffer["n1"],
                  "e2": treffer["e2"], "n2": treffer["n2"],
                  "art": "deterministisch"},
        "pass2": {"e1": None, "n1": None, "e2": None, "n2": None,
                  "art": "nicht gelesen (kein Modell im Upload)"},
        "entscheidung": "offen", "hochgeladen_am": now_iso(),
    }
    from . import review as review_mod

    ausschnitt = review_mod.kontext_ausschnitt(
        text, treffer["start"], treffer["start"] + len(treffer["quote"]))
    zeile.update({"ausschnitt": ausschnitt["ausschnitt"],
                  "ausschnitt_start": ausschnitt["ausschnitt_start"],
                  "ausschnitt_ende": ausschnitt["ausschnitt_ende"]})
    zustand.setdefault("zeilen", []).append(zeile)
    return {"ok": True, "art": "zeile", "row_id": row_id, "titel": titel,
            "source_id": name, "text_id": text_id,
            "e1": treffer["e1"], "n1": treffer["n1"],
            "e2": treffer["e2"], "n2": treffer["n2"]}


__all__ = ["text_aus_datei", "zerlege_multipart", "registriere_studie",
           "ERLAUBTE_ENDUNGEN"]
