"""Die drei Copilot-Werkzeuge: strikte Schemas und Pruefung der Aufrufe.

Reine Funktionen, kein Schreibzugriff. Ein Aufruf ist nur gueltig, wenn jedes
Feld genau dem Schema entspricht: keine unbekannten Felder, keine Typumwege
(`True` ist keine Zahl, `"0.5"` ist kein r), keine Steuerzeichen.

Die Grenzen hier sind die erste, billige Schranke. Die zweite ist die
Korrekturfunktion der Review (`_wende_korrektur`), die strenger ist: r strikt
zwischen -1 und 1, n > 3, r im Zitat, n im Volltext.
"""
from __future__ import annotations

import math
import re
from typing import Any, Dict, List, Optional, Tuple

UPDATE = "update_study_row"
AUSSCHLUSS = "exclude_study"
VORSCHLAG = "propose_code_patch"
SCHREIBEND = (UPDATE, AUSSCHLUSS)          # brauchen die Bestaetigung per Klick

# Feste Liste: das Modell waehlt, es erfindet keine Codes.
AUSSCHLUSSCODES = (
    "keine_primaerstudie", "andere_fragestellung", "falsche_population",
    "falsches_konstrukt", "veraenderungswert", "interventionseffekt",
    "dublette_stichprobe", "kein_beleg", "sonstiges",
)

_PMCID = re.compile(r"PMC\d{4,9}")
_STEUER = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

# Beschreibung fuers Modell (JSON-Protokoll in dialog.py): Name -> Felder.
SCHEMAS: Dict[str, Dict[str, Any]] = {
    UPDATE: {
        "beschreibung": "Korrigiert r und n einer Studienzeile. Es wird nichts "
                        "geschrieben, bis der Mensch die Aktionskarte bestaetigt.",
        "pflicht": ["pmcid", "r", "n", "measure_x", "measure_y",
                    "source_quote", "reason"],
        "optional": ["n_quote"],
        "felder": {
            "pmcid": "PMC-Nummer der Studie, z. B. PMC8516329",
            "r": "Korrelation wie gedruckt, hoechstens 4 Nachkommastellen",
            "n": "Fallzahl der Korrelation (ganze Zahl, mindestens 2)",
            "measure_x": "Messinstrument oder Konstrukt X (nur Notiz)",
            "measure_y": "Messinstrument oder Konstrukt Y (nur Notiz)",
            "source_quote": "woertliches Zitat aus dem Volltext, enthaelt r",
            "reason": "Begruendung in einem Satz",
            "n_quote": "optional: woertliches Zitat aus dem Volltext, enthaelt n "
                       "(wenn n nicht in source_quote steht)",
        },
    },
    AUSSCHLUSS: {
        "beschreibung": "Schliesst eine Studie aus der Review aus (alle Zeilen "
                        "werden abgelehnt), nach Bestaetigung.",
        "pflicht": ["pmcid", "exclusion_code", "reason"],
        "optional": ["source_quote"],
        "felder": {
            "pmcid": "PMC-Nummer der Studie",
            "exclusion_code": "einer aus: " + ", ".join(AUSSCHLUSSCODES),
            "reason": "Begruendung in einem Satz",
            "source_quote": "optional: Zitat, das den Grund belegt",
        },
    },
    VORSCHLAG: {
        "beschreibung": "Notiert einen Verbesserungsvorschlag fuer den Code in "
                        "einer Ticket-Datei. Aendert keinen Code.",
        "pflicht": ["title", "description"],
        "optional": ["file_hint", "example_pmcid"],
        "felder": {
            "title": "Titel, hoechstens 120 Zeichen",
            "description": "Beschreibung des Problems und des Wunsches",
            "file_hint": "optional: vermutete Datei",
            "example_pmcid": "optional: Studie, an der es auffiel",
        },
    },
}


def _text(wert: Any, name: str, *, maximal: int, leer_ok: bool = False
          ) -> Tuple[Optional[str], str]:
    if not isinstance(wert, str):
        return None, "'%s' muss ein Text sein" % name
    wert = wert.strip()
    if not wert and not leer_ok:
        return None, "'%s' darf nicht leer sein" % name
    if len(wert) > maximal:
        return None, "'%s' ist laenger als %d Zeichen" % (name, maximal)
    if _STEUER.search(wert):
        return None, "'%s' enthaelt Steuerzeichen" % name
    return wert, ""


def _pmcid(wert: Any, name: str = "pmcid") -> Tuple[Optional[str], str]:
    if not isinstance(wert, str):
        return None, "'%s' muss ein Text sein" % name
    roh = wert.strip().upper()
    if not _PMCID.fullmatch(roh):
        return None, "'%s' ist keine PMC-Nummer (PMC und 4 bis 9 Ziffern)" % name
    return roh, ""


def _r(wert: Any) -> Tuple[Optional[float], str]:
    if isinstance(wert, bool) or not isinstance(wert, (int, float)):
        return None, "'r' muss eine Zahl sein"
    if not math.isfinite(wert):
        return None, "'r' ist nicht endlich"
    if not -1.0 <= float(wert) <= 1.0:
        return None, "'r' muss zwischen -1 und 1 liegen"
    if round(float(wert), 4) != float(wert):
        return None, "'r' hat mehr als 4 Nachkommastellen (nicht wie gedruckt)"
    return float(wert), ""


def _n(wert: Any) -> Tuple[Optional[int], str]:
    if isinstance(wert, bool) or not isinstance(wert, int):
        return None, "'n' muss eine ganze Zahl sein"
    if wert < 2:
        return None, "'n' muss mindestens 2 sein"
    return int(wert), ""


def pruefe_aufruf(name: Any, args: Any) -> Tuple[Optional[Dict[str, Any]], str]:
    """(bereinigte Argumente, Fehlergrund). Genau eines von beiden ist leer."""
    if not isinstance(name, str) or name not in SCHEMAS:
        return None, "unbekanntes Werkzeug %r" % (name,)
    if not isinstance(args, dict):
        return None, "die Argumente muessen ein Objekt sein"
    schema = SCHEMAS[name]
    erlaubt = set(schema["pflicht"]) | set(schema["optional"])
    fremd = sorted(str(k) for k in args if k not in erlaubt)
    if fremd:
        return None, "unbekannte Felder: " + ", ".join(fremd)
    fehlend = [k for k in schema["pflicht"] if k not in args]
    if fehlend:
        return None, "fehlende Felder: " + ", ".join(fehlend)

    sauber: Dict[str, Any] = {}
    pruefungen = {
        "pmcid": lambda v: _pmcid(v),
        "r": _r,
        "n": _n,
        "measure_x": lambda v: _text(v, "measure_x", maximal=200, leer_ok=True),
        "measure_y": lambda v: _text(v, "measure_y", maximal=200, leer_ok=True),
        "reason": lambda v: _text(v, "reason", maximal=1000),
        "title": lambda v: _text(v, "title", maximal=120),
        "description": lambda v: _text(v, "description", maximal=4000),
        "file_hint": lambda v: _text(v, "file_hint", maximal=200),
        "example_pmcid": lambda v: _pmcid(v, "example_pmcid"),
        "source_quote": lambda v: _text(v, "source_quote", maximal=2000),
        "n_quote": lambda v: _text(v, "n_quote", maximal=2000),
    }
    for feld, wert in args.items():
        if feld == "exclusion_code":
            if wert not in AUSSCHLUSSCODES:
                return None, "exclusion_code muss einer von %s sein" % (
                    ", ".join(AUSSCHLUSSCODES))
            sauber[feld] = wert
            continue
        bereinigt, grund = pruefungen[feld](wert)
        if grund:
            return None, grund
        sauber[feld] = bereinigt
    return sauber, ""


def schema_fuer_modell() -> List[Dict[str, Any]]:
    """Beschreibung der Werkzeuge fuer den Systemprompt (reine Daten)."""
    return [{"name": n, "beschreibung": s["beschreibung"], "pflicht": s["pflicht"],
             "optional": s["optional"], "felder": s["felder"]}
            for n, s in SCHEMAS.items()]


__all__ = ["UPDATE", "AUSSCHLUSS", "VORSCHLAG", "SCHREIBEND", "AUSSCHLUSSCODES",
           "SCHEMAS", "pruefe_aufruf", "schema_fuer_modell"]
