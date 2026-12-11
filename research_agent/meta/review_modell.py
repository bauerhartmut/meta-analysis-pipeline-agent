"""Gespeicherte Modellantworten als Vorschlagsquelle der Review-Oberflaeche.

Liest `harness_*/answers.jsonl` im Laufverzeichnis (geschrieben von
`scripts/harness_ui_demo_tudagpt2.py`, Harness v3) - **kein Netz**. Aus einer
Antwort wird nur dann ein Vorschlag, wenn

* alle vier Felder (Ereignisse und Fallzahl je Arm) als Zahl vorliegen und
* beide Ereigniszellen woertlich in **derselben** Tabellenzeile des
  Volltexts stehen (Zellvergleich, nicht Teilstring).

Sonst bleibt es bei einer Notiz mit Grund ("Antwort unvollstaendig",
"Zeile nicht eindeutig"). Ob die Zahlen im richtigen Arm stehen, entscheidet
danach die Kopfpruefung (`review_pruefung`), nicht dieses Modul: das Modell
vertauscht Arme (UI-Demo PMC13450604) und liest auch Metaanalyse-Summen.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional

from . import review_pruefung

FELDER = ("intervention_events", "intervention_group_size",
          "comparator_events", "comparator_group_size")
_CACHE: Dict[str, Dict[str, dict]] = {}


def _zahl(roh) -> Optional[int]:
    treffer = re.match(r"\s*(\d{1,6})(?!\s*[.,]\d)", str(roh or ""))
    return int(treffer.group(1)) if treffer else None


def lade_antworten(basis: Path | str) -> Dict[str, dict]:
    """Dokument-ID -> Antwortzeile (die juengste Laufmappe gewinnt)."""
    basis = Path(basis)
    schluessel = str(basis.resolve())
    if schluessel in _CACHE:
        return _CACHE[schluessel]
    aus: Dict[str, dict] = {}
    for datei in sorted(basis.glob("harness_*/answers.jsonl")):
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            if not zeile.strip():
                continue
            try:
                row = json.loads(zeile)
            except ValueError:
                continue
            if row.get("document_id"):
                aus[str(row["document_id"])] = dict(row, datei=str(datei.relative_to(basis)))
    _CACHE[schluessel] = aus
    return aus


def _zelle_gleich(zelle: str, roh: str) -> bool:
    norm = lambda s: re.sub(r"\s+", "", s or "")  # noqa: E731
    return bool(roh) and norm(zelle) == norm(roh)


def vorschlag(text: str, antwort: Optional[dict], pico: Optional[dict] = None) -> dict:
    """`{"vorschlag": {...}}` oder `{"notiz": "..."}`; nie geraten."""
    if not antwort:
        return {}
    modell = str(antwort.get("model") or "Modell")
    zellen = ((antwort.get("answer") or {}).get("cells") or []) \
        if isinstance(antwort.get("answer"), dict) else []
    erste: Dict[str, dict] = {}
    for zelle in zellen:
        if isinstance(zelle, dict) and zelle.get("field") in FELDER:
            erste.setdefault(zelle["field"], zelle)
    if not erste:
        return {"notiz": "%s nennt keine Zahlen für diese Studie." % modell,
                "modell": modell}
    werte = {f: _zahl(erste[f].get("raw_value")) if f in erste else None for f in FELDER}
    kurz = "%s/%s vs %s/%s" % tuple("?" if werte[f] is None else werte[f] for f in FELDER)
    if any(v is None for v in werte.values()):
        return {"notiz": "%s antwortet unvollständig (%s) - kein Vorschlag."
                % (modell, kurz), "modell": modell, "werte": werte}
    roh_i = str(erste["intervention_events"].get("raw_value") or "")
    roh_k = str(erste["comparator_events"].get("raw_value") or "")
    treffer = []
    for zeile, offset in review_pruefung._zeilen_offsets(text):
        if not zeile.lstrip().startswith("|"):
            continue
        teile = review_pruefung._zellen(zeile)
        i = [n for n, z in enumerate(teile) if _zelle_gleich(z, roh_i)]
        k = [n for n, z in enumerate(teile) if _zelle_gleich(z, roh_k)]
        if i and k and (len(i) + len(k) > 2 or i[0] != k[0]):
            treffer.append((zeile.rstrip(), offset))
    if len(treffer) > 1 and pico:
        # Gleiche Zahlen in mehreren Zeilen: nur die Zeile, deren Label das
        # Outcome nennt - eindeutig oder gar nicht.
        from .review_ursache import kern_muster

        kern = kern_muster(pico)
        if kern is not None:
            passend = [t for t in treffer
                       if kern.search((review_pruefung._zellen(t[0]) or [""])[0])]
            if len(passend) == 1:
                treffer = passend
    if len(treffer) != 1:
        return {"notiz": "%s nennt %s, aber %s." % (
            modell, kurz, "die Zeile steht nicht so in einer Tabelle" if not treffer
            else "%d Tabellenzeilen passen - nicht eindeutig" % len(treffer)),
            "modell": modell, "werte": werte}
    zeile, start = treffer[0]
    return {"modell": modell, "vorschlag": {
        "e1": werte["intervention_events"], "n1": werte["intervention_group_size"],
        "e2": werte["comparator_events"], "n2": werte["comparator_group_size"],
        "quote": zeile, "start": start, "ende": start + len(zeile),
        "art": "modell", "vorschlag": True,
        "label": review_pruefung._zellen(zeile)[0] if review_pruefung._zellen(zeile) else "",
        "herleitung": "%s (gespeicherte Antwort, %s): Zeile '%s'. "
                      "Armzuordnung vom Modell - erst nach Kopfprüfung übernehmen."
                      % (modell, antwort.get("datei", ""),
                         (review_pruefung._zellen(zeile) or [""])[0][:80])}}


__all__ = ["lade_antworten", "vorschlag"]
