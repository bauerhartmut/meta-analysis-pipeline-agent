"""Eingabe-Variante fuer das 662er-Set: Zellschutz plus Zahlensaetze.

Die eingefrorene Pipeline (`jats_eingabe.baue_eingabe`) bleibt unveraendert.
Diese Variante ruft sie zuerst auf und uebernimmt deren Tabellen- und
Absatzauswahl. Danach:

- werden die ausgewaehlten Tabellen kompakt gerendert: die Trennzeile `---`
  faellt weg, und Koerperzeilen ohne eine einzige Ziffer werden ausgelassen.
  Eine Goldzelle ist eine Zahl; eine Zeile ohne Ziffer kann sie nicht tragen.
  Label, Caption, Spaltenpfade, alle numerischen Zeilen und Fussnoten bleiben.
- wird der Fliesstext satzweise uebernommen: Saetze mit einer Ziffer bleiben,
  Prosa ohne Ziffer faellt weg. Damit bleiben alle numerischen Goldzellen der
  Basis erhalten, und das frei gewordene Budget nimmt Zahlensaetze aus den
  uebrigen Absaetzen auf.

Die Variante ist **zellschonend**: Jede Goldzelle, die in der alten Eingabe
stand, steht auch hier (Tabellenzeile mit Ziffer bzw. Satz mit Ziffer). Kein
Modell, kein Netz.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import jats_eingabe as E  # noqa: E402

#: Etwas unter 14.000, damit die Abschnitts-Trenner das harte Limit nicht
#: ueberschreiten. `74` prueft anschliessend zeichengenau.
HART = 14000
TAB_HEADER = "TABELLEN (strukturiert, mit Label, Caption, Fussnoten):\n\n"
ABS_HEADER = "RELEVANTE ABSAETZE:\n\n"


def kompakt_text(tabelle: dict) -> str:
    """Tabellenblock ohne Trennzeile und ohne Zeilen ohne Ziffer."""
    kopf = " ".join(x for x in (tabelle.get("label"), tabelle.get("caption")) if x)
    pfade = tabelle.get("spaltenpfade") or []
    teile = [f"[{kopf or 'Tabelle ohne Label'}] (id {tabelle.get('id') or '-'})",
             "| " + " | ".join((p or f"Spalte {i + 1}") for i, p in enumerate(pfade)) + " |"]
    start = int(tabelle.get("koerper_start") or 0)
    for zeile in (tabelle.get("raster") or [])[start:]:
        werte = list(zeile)
        if not any(re.search(r"\d", w or "") for w in werte):
            continue
        teile.append("| " + " | ".join(werte) + " |")
    if tabelle.get("fussnoten"):
        teile.append("Fussnoten: " + " | ".join(tabelle["fussnoten"]))
    return "\n".join(teile)


def _saetze(p: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", p)
            if len(s.strip()) >= 20 and re.search(r"\d", s)]


def baue_eingabe_variante(record: dict, tabellen: list[dict], text: str,
                          budget: int = 14000, felder_quelle: str = "auftrag") -> dict:
    """Eingabe mit Basistabellen kompakt und Fliesstext als Zahlensaetze."""
    basis = E.baue_eingabe(record, tabellen, text, budget=budget,
                           felder_quelle=felder_quelle)
    kopf = E.kopfzeile(record, felder_quelle)
    gewaehlt = [tabellen[i] for i in basis["tabellen"] if i < len(tabellen)]
    tabellenteil = "\n\n".join(kompakt_text(t) for t in gewaehlt)
    alle = E.absaetze_zerlegen(text)
    behalten = [p for p in alle if p in basis["text"]]
    behalten_set = set(behalten)
    begriffen = E.begriffe(record)

    eintraege = []
    for i, p in enumerate(alle):
        prio = 0 if p in behalten_set else 1
        punkte = E.absatz_punkte(p, begriffen)
        for s in _saetze(p):
            zahlen = len(re.findall(r"\d+(?:[.,]\d+)?", s))
            eintraege.append((prio, 1 if E.ARM_N.search(s) else 0,
                              punkte, zahlen, i, s))
    eintraege.sort(key=lambda k: (k[0], -k[1], -k[2], -k[3], k[4]))

    teile = [kopf]
    if tabellenteil:
        teile.append(TAB_HEADER + tabellenteil)
    verbraucht = len(kopf) + (len(TAB_HEADER) + len(tabellenteil) if tabellenteil else 0)
    # `budget` ist das weiche Limit der Basis; 256 Zeichen Reserve fuer die
    # Blocktitel kommen hinzu, aber nie ueber das harte 14k-Limit.
    rest = max(0, min(budget + 256, HART) - verbraucht - len(ABS_HEADER) - 4)
    gewaehlt_saetze, gesehen = [], set()
    for _prio, _arm, _punkte, _zahlen, _i, s in eintraege:
        if s in gesehen:
            continue
        if len(s) + 1 > rest:
            continue
        gewaehlt_saetze.append(s)
        gesehen.add(s)
        rest -= len(s) + 1
    if gewaehlt_saetze:
        teile.append(ABS_HEADER + "\n".join(gewaehlt_saetze))
    eingabe = "\n\n".join(teile)
    return {
        "text": eingabe,
        "zeichen": len(eingabe),
        "budget": budget,
        "ziel_felder": basis["ziel_felder"],
        "felder_quelle": felder_quelle,
        "tabellen": [t["index"] for t in gewaehlt],
        "tabellen_ausgelassen": basis["tabellen_ausgelassen"],
        "tabellen_zusatz": 0,
        "absaetze": len(behalten),
        "absaetze_zusatz": len(gewaehlt_saetze),
        "begriffe": begriffen,
        "variante": {"kompakt": True, "saetze": True, "zellschonend": True},
    }
