"""Autonome End-to-End-Metaanalyse (10.12.2026).

Ein Aufruf, sechs Schritte, kein themenspezifischer Code:

1. Zwei Suchabfragen (je ein Modellaufruf: PICO-Worte und Synonyme) gegen
   Europe PMC, zusammengefuehrt und per PMCID/DOI dedupliziert
   (`literature.py`),
2. deterministisches Titel-/Abstract-Screening (`screening.py`),
3. Volltextbeschaffung und Vorpruefung auf gedruckte 2x2-Zahlen
   (`reading.gedruckte_2x2`),
4. Doppellektuere mit Zitat-Span-Pruefung und Wiederholung bei
   `json_parse_failed` (`extraction.EffectExtractor`),
5. Validierung, 2x2-Konvertierung und REML/HKSJ-Pooling (`validation.py`,
   `convert.py`, `pooling.py`), Gegenrechnung in R `metafor`,
6. Manuskript und Audit-Tabelle (`manuscript.py`).

Zwei Betriebsmodi: `autonom` laeuft bis zum Manuskript durch; `hybrid` haelt
nach Schritt 4 an (`awaiting_human_review`), zeigt die Zeilen in einer lokalen
Oberflaeche (`review_ui.py`) und poolt erst nach menschlicher Freigabe.

Die Themenwoerter kommen ausschliesslich aus `forschungsfrage` und `pico`.
Dieses Modul enthaelt kein Krankheits-, Medikamenten- oder Outcome-Wort.
"""

from __future__ import annotations

import asyncio
import csv
import json
import math
import os
import re
import subprocess
import time
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from ..database import Database
from ..models import gen_id, now_iso
from . import literature, manuscript, screening, validation
from .convert import log_or_from_2x2
from .pooling import SCALE_Z, egger, leave_one_out, pool, standardize
from .reading import (abgeleitete_2x2_zeile, ergebnisfenster, gedruckte_2x2,
                      gedruckte_korrelationen,
                      outcome_muster, zwei_mal_zwei_beleg)
from . import review
from .studies import (ensure_study_schema, link_publication_to_study,
                      register_publication, register_study, set_study_sample)

ROOT = Path(__file__).resolve().parents[2]

# R-Begleitumgebung des Repos (Rscript + metafor). Ueber die Umgebung
# ueberschreibbar; fehlt sie, laeuft der Lauf ohne Gegenrechnung weiter.
RSCRIPT = os.environ.get(
    "RSCRIPT", str(ROOT / ".r-env" / "lib" / "R" / "bin" / "x64" / "Rscript.exe"))
RBIN = [ROOT / ".r-env" / "lib" / "R" / "bin" / "x64",
        ROOT / ".r-env" / "lib" / "R" / "bin",
        ROOT / ".r-env" / "Library" / "bin" / "x64",
        ROOT / ".r-env" / "Library" / "bin"]

# Lese-Budget der Extraktion: das Ergebnisfenster, hart gekuerzt.
LESE_BUDGET = 22000

# Generische Kontrollbegriffe: ein gepoolter Vergleich braucht eine
# Kontrollbedingung. Ohne dieses Gate ginge "Wirkstoff A plus Wirkstoff B"
# gegen "Wirkstoff A" als "Intervention gegen Kontrolle" in den Pool - der
# Effekt waere dann der einer Zusatzgabe, nicht der der Intervention.
_KONTROLLE = re.compile(
    r"\bplacebo\b|\bcontrol\b|\bsham\b|\bsaline\b|\bvehicle\b|usual care|"
    r"standard care|no treatment|no prophylaxis|\bdummy\b|no intervention|"
    r"keine? (?:gabe|prophylaxe|behandlung)", re.I)

# Sonder-Leerzeichen des Textlayers -> ASCII (1:1, Offsets bleiben gueltig).
_LEERZEICHEN = {"\u00a0": " ", "\u2007": " ", "\u2008": " ", "\u2009": " ",
                "\u200a": " ", "\u2002": " ", "\u2003": " ", "\u2004": " ",
                "\u2005": " ", "\u2006": " ", "\u202f": " "}


# ------------------------------------------------------------------ Hilfsmittel
def _write(berichte: Path, name: str, inhalt) -> Path:
    berichte.mkdir(parents=True, exist_ok=True)
    ziel = berichte / name
    if isinstance(inhalt, (dict, list)):
        ziel.write_text(json.dumps(inhalt, ensure_ascii=False, indent=2),
                        encoding="utf-8")
    else:
        ziel.write_text(inhalt, encoding="utf-8")
    return ziel


def _lies(berichte: Path, name: str, standard=None):
    pfad = berichte / name
    if not pfad.exists():
        return standard
    try:
        return json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return standard


def _num(value, decimals: int = 4) -> str:
    if value is None:
        return "-"
    try:
        return "%.*f" % (int(decimals), float(value))
    except (TypeError, ValueError):
        return str(value)


def _komma(value, decimals: int = 4) -> str:
    """Deutsche Schreibweise mit Komma (Berichte sind deutsch)."""
    return _num(value, decimals).replace(".", ",")


def _insert_row(db, table: str, values: Dict) -> None:
    """Zeile einfuegen; NOT-NULL-Spalten ohne Default neutral fuellen."""
    with db._conn() as conn:
        info = [dict(r) for r in conn.execute("PRAGMA table_info(%s)" % table)]
        known = {c["name"] for c in info}
        row = {k: v for k, v in values.items() if k in known}
        for column in info:
            name = column["name"]
            if name in row or column.get("pk"):
                continue
            if column.get("notnull") and column.get("dflt_value") is None:
                row[name] = 0 if "INT" in str(column.get("type", "")).upper() else ""
        cols = ", ".join(row)
        marks = ", ".join("?" for _ in row)
        conn.execute("INSERT OR REPLACE INTO %s (%s) VALUES (%s)"
                     % (table, cols, marks), list(row.values()))


def _speichere_quelle(db, source_id: str, titel: str, url: str = "") -> None:
    _insert_row(db, "sources", {
        "id": source_id, "url": url or source_id, "title": titel,
        "source_type": "paper", "date_added": now_iso(),
        "relevance": 1.0, "relevance_scored": 1, "summary": "",
        "raw_content": "",
    })


def _normalisiere(text: str) -> str:
    """Sonder-Leerzeichen zu ASCII: ein Modellzitat muss zeichengleich passen."""
    for alt, neu in _LEERZEICHEN.items():
        text = text.replace(alt, neu)
    return text


_RCT_FILTER_TERM = re.compile(
    r'\s*AND\s+PUB_TYPE:\s*"Randomized Controlled Trial"', re.I)


def _suchplan_aus_strategie(strategie: Dict) -> Dict:
    """Abfrageplan aus der im Studio geprueften Suchstrategie.

    Die Vorschau im Studio zeigt eine Trefferzahl fuer `query_eng` bzw.
    `query_weit`. Der Lauf muss genau diese Abfrage senden, sonst sagt die
    Zahl nichts ueber den Lauf aus (Lauf 20261214_101944: Vorschau 61, Lauf 0).

    `rct_filter=False` heisst: die Frage ist beobachtend, es gibt keine
    randomisierten Studien. Dann faellt `PUB_TYPE:"Randomized Controlled
    Trial"` aus der Abfrage, auch wenn eine Modellabfrage ihn traegt.
    """
    eng = str(strategie.get("query_eng") or "").strip()
    weit = str(strategie.get("query_weit") or "").strip()
    gewaehlt = str(strategie.get("gewaehlt") or "").strip()
    query = str(strategie.get("query") or "").strip()
    if not query:
        query = weit if (gewaehlt == "weit" and weit) else (eng or weit)
    # Die andere Stufe laeuft als zweite Abfrage mit; doppelte Treffer
    # entfernt `literature.suche_zweistufig` per PMCID/DOI.
    zweit = eng if query == weit else weit
    if not zweit or zweit == query:
        zweit = ""
    entfernt = False
    if strategie.get("rct_filter") is False:
        for name in ("query", "zweit"):
            wert = query if name == "query" else zweit
            sauber = _RCT_FILTER_TERM.sub("", wert).strip()
            if sauber != wert:
                entfernt = True
                if name == "query":
                    query = sauber
                else:
                    zweit = sauber
    return {"query": query, "zweit": zweit, "entfernt": entfernt,
            "rct_filter": strategie.get("rct_filter"),
            "design": strategie.get("design") or "",
            "quelle": str(strategie.get("quelle") or "gespeichert"),
            "hinweis": "gepruefte Studio-Strategie (design=%s)"
                       % (strategie.get("design") or "-")}


def _protokoll_text(forschungsfrage: str, pico: Dict[str, str],
                    query: str, design: str = "rct") -> str:
    """Protokoll vor der ersten Zahl - deterministisch aus Frage und PICO.

    `design='beobachtung'` schreibt das Protokoll des Korrelationspfads:
    Kohorten- und Querschnittsstudien, gedruckte Korrelation r mit n,
    Fisher-z. Das RCT-Protokoll passte nicht zu einer Prognosefrage
    (Lauf 20261214_151250).
    """
    felder = (("population", "Population"), ("intervention", "Intervention"),
              ("comparison", "Comparison"), ("outcome", "Outcome"))
    zeilen = [
        "## Frage (PICO)", "",
        "**Forschungsfrage.** %s" % (forschungsfrage or "-"), "",
        "| Element | Festlegung |", "|---|---|",
    ]
    for schluessel, name in felder:
        zeilen.append("| %s | %s |" % (name, (pico or {}).get(schluessel) or "-"))
    if design == DESIGN_BEOBACHTUNG:
        zeilen += [
            "", "## Einschlusskriterien", "",
            "- Beobachtungsstudie (Kohorte, Querschnitt, Registerdaten) mit "
            "Exposition und Outcome derselben Personen,",
            "- Korrelation r zwischen Exposition und Outcome mit Fallzahl n "
            "im Volltext gedruckt,",
            "- Volltext frei zugaenglich (Europe PMC, Open Access).",
            "", "## Ausschlusskriterien", "",
            "- kein freier Volltext,",
            "- nur adjustierte Regressionsgewichte (beta) oder Odds Ratios "
            "ohne Korrelation,",
            "- Korrelation ohne Fallzahl oder ohne Nennung der Exposition in "
            "der Zeile.",
            "", "## Primaeres Outcome", "",
            "Zusammenhang Exposition - %s als Korrelation r. Gepoolt wird "
            "Fisher-z (z = atanh r, SE = 1/sqrt(n - 3)); berichtet wird der "
            "gepoolte Wert zurueck nach r (tanh). Je Studie geht eine Zeile "
            "in den Pool." % ((pico or {}).get("outcome") or "-"),
            "", "## Suchstring (vor dem Screening festgelegt)", "", "```",
            query or "-", "```", "",
            "## Geplante Zaehlungen", "",
            "Gefunden (Europe PMC), gescreent (Titel/Abstract), ausgeschlossen "
            "mit Grund, im Volltext geprueft, eingeschlossen, davon poolbar, "
            "gepoolt. Random-Effects-Modell mit REML-Schaetzer, Hartung-Knapp-"
            "Sidak-Intervall, I^2, tau^2, Q, Egger-Test und Leave-one-out.",
        ]
        return "\n".join(zeilen) + "\n"
    zeilen += [
        "", "## Einschlusskriterien", "",
        "- randomisierte kontrollierte Studie (einzeln oder geclustert) mit "
        "Parallelgruppen,",
        "- Vergleich der Intervention gegen die genannte Kontrolle,",
        "- beide Armzahlen und beide Ereigniszahlen des Outcomes im Volltext "
        "gedruckt,",
        "- Volltext frei zugaenglich (Europe PMC, Open Access).",
        "", "## Ausschlusskriterien", "",
        "- keine Randomisierung oder Crossover ohne auswertbare erste Periode,",
        "- kein freier Volltext,",
        "- Outcome nicht als Ereignis pro Arm gedruckt (nur Mittelwerte, nur "
        "Prozentangaben ohne Nenner, nur Grafiken),",
        "- Intervention nur als Kointervention ohne eigenen Arm.",
        "", "## Primaeres Outcome", "",
        "Dichotomer Endpunkt pro Arm: %s. Gepoolt wird der standardisierte "
        "Mittelwertsunterschied (Hedges' g) der 2x2-Konversion aus "
        "`meta/convert.py`; als zweite, deskriptive Skala wird ln(OR) mit "
        "derselben 2x2-Tafel berichtet." % ((pico or {}).get("outcome") or "-"),
        "", "## Suchstring (vor dem Screening festgelegt)", "", "```",
        query or "-", "```", "",
        "## Geplante Zaehlungen", "",
        "Gefunden (Europe PMC), gescreent (Titel/Abstract), ausgeschlossen mit "
        "Grund, im Volltext geprueft, eingeschlossen, davon poolbar, gepoolt. "
        "Random-Effects-Modell mit REML-Schaetzer, Hartung-Knapp-Sidak-"
        "Intervall, I^2, tau^2, Q, Egger-Test und Leave-one-out.",
    ]
    return "\n".join(zeilen) + "\n"


# Lesefenster V2 (analysis/schlaf_regeln_20261216/lesefenster_vorregistrierung
# .md, Ergebnis lesefenster_ergebnis.md): dreistufig statt hart bei 22.000
# Zeichen. Aus, bis ein Lauf mit Modell den Ertrag zeigt.
# An seit 16.12.2026: Messung 42/47 mit Regel K2 (lesefenster_ergebnis.md,
# konstrukte_ergebnis.md). Wirkt nur im Beobachtungspfad mit Konstrukten.
LESEFENSTER_V2_AKTIV = True
LESE_BUDGET_V2 = 32000
_V2_WERT = re.compile(r"(?<![A-Za-z])(?:r|\u03c1|rho)\s*[=:]\s*"
                      r"[-\u2212\u2013]?\s*0?\.\d+", re.I)
_V2_DEZ = re.compile(r"[-\u2212\u2013]?\d?\.\d+")
_V2_MARKER = re.compile(r"(?<![A-Za-z])(?:r|\u03c1|rho)\s*[=:]|correlat", re.I)


def _v2_zielstellen(text: str, sperre, trifft_e, trifft_o) -> List[Tuple[int, int]]:
    """Saetze mit r/rho und beiden Konstrukten; Tabellenzeilen mit einem
    Konstrukt als Label, >= 2 Dezimalzahlen und dem anderen Konstrukt in
    +-4000 Zeichen. Das Literaturverzeichnis (`sperre`) zaehlt nicht."""
    aus, pos = [], 0
    for satz in re.split(r"(?<=[.!?])\s+|\n", text):
        i = text.find(satz, pos)
        pos = max(pos, i)
        if i < 0 or not satz or any(a <= i < e for a, e in sperre):
            continue
        e, o = bool(trifft_e(satz)), bool(trifft_o(satz))
        if "|" in satz:
            if (e or o) and len(_V2_DEZ.findall(satz)) >= 2:
                umfeld = text[max(0, i - 4000): i + len(satz) + 4000]
                if (trifft_o if e else trifft_e)(umfeld):
                    aus.append((i, i + len(satz)))
            continue
        if e and o and _V2_WERT.search(satz):
            aus.append((i, i + len(satz)))
    return aus


def _lesetext_v2(text: str, abschnitte: List[dict], trifft_e,
                 trifft_o) -> Tuple[str, str]:
    """Stufe 1: Ergebnisfenster ganz, wenn <= LESE_BUDGET_V2 und mit
    Zielstelle. Stufe 2: Absaetze und Tabellen mit Korrelationsmarker und
    einem Konstrukt aus dem ganzen Text ohne Literatur, in Textreihenfolge
    bis LESE_BUDGET_V2. Was danach nicht passt, nennt die Herkunft (Stufe 3:
    in der Messung 0 von 61 Studien)."""
    sperre = [(int(s.get("start", 0)), int(s.get("end", 0)))
              for s in abschnitte or [] if s.get("is_references")]
    ziel = _v2_zielstellen(text, sperre, trifft_e, trifft_o)
    fenster = ergebnisfenster(text, abschnitte)
    inhalt = fenster.get("text") or ""
    start = int(fenster.get("start", -1))
    if (inhalt and start >= 0 and len(inhalt) <= LESE_BUDGET_V2
            and any(start <= s < start + len(inhalt) for s, _ in ziel)):
        return inhalt, "V2 Stufe 1: Ergebnisfenster ganz (%d Zeichen)" % len(inhalt)
    teile, summe, rest, pos = [], 0, 0, 0
    for absatz in re.split(r"\n\s*\n|\n(?=\|)|(?<=\|)\n(?!\|)", text):
        i = text.find(absatz, pos)
        if i < 0:
            continue
        pos = i + len(absatz)
        if any(a <= i < e for a, e in sperre):
            continue
        if _V2_MARKER.search(absatz) and (trifft_e(absatz) or trifft_o(absatz)):
            if summe + len(absatz) <= LESE_BUDGET_V2:
                teile.append(absatz)
                summe += len(absatz)
            else:
                rest += len(absatz)
    if not teile:
        return _lesetext(text, abschnitte)
    herkunft = "V2 Stufe 2: %d Korrelationsabsaetze (%d Zeichen)" % (
        len(teile), summe)
    if rest:
        herkunft += ", %d Zeichen nicht gelesen (Stufe 3)" % rest
    return "\n\n".join(teile), herkunft


def _konstrukte(begriffe: Optional[Dict]):
    """Exposition und Outcome als Suchfunktionen (nur Beobachtungspfad)."""
    if not begriffe or not _beobachtend(begriffe):
        return None
    expo = _expositionsmuster_zeile(begriffe)
    phrasen = _phrasen(begriffe, "outcome")
    out = [m for m in ((phrasen,) if phrasen is not None else
                       (outcome_muster(begriffe.get("outcome") or []),
                        literature.muster_englisch(
                            begriffe.get("outcome_englisch") or [])))
           + (literature.muster_englisch(
               begriffe.get("outcome_synonyme") or []),)
           if m is not None]
    if expo is None or not out:
        return None
    return (lambda s: bool(expo.search(s)),
            lambda s: any(m.search(s) for m in out))


def _lesetext(text: str, abschnitte: List[dict],
              begriffe: Optional[Dict] = None) -> Tuple[str, str]:
    """Das Ergebnisfenster (mit den direkt folgenden Tabellenzeilen)."""
    if LESEFENSTER_V2_AKTIV and begriffe is not None:
        konstrukte = _konstrukte(begriffe)
        if konstrukte is not None:
            return _lesetext_v2(text, abschnitte, *konstrukte)
    fenster = ergebnisfenster(text, abschnitte)
    inhalt = fenster.get("text") or ""
    if not inhalt:
        return text[:LESE_BUDGET], "ganzer Text (kein Ergebnisfenster)"
    if len(inhalt) > LESE_BUDGET:
        return inhalt[:LESE_BUDGET], (
            "Ergebnisfenster, auf %d Zeichen gekuerzt" % LESE_BUDGET)
    return inhalt, "Ergebnisfenster (%d Zeichen)" % len(inhalt)


# --------------------------------------------------------------- Doppellektuere
def _extractor_klasse():
    """Die Extraktor-Klasse mit einer allgemeinen 2x2-Regel im Prompt.

    Der Standardprompt fragt nach "effect sizes" und erlaubt bei fehlender
    Effektgroesse eine leere Liste. Ein Papier, das nur Ereignisse je Arm
    druckt, wurde damit als "kein Effekt" gelesen. Die Regel benennt diesen
    Fall; alle harten Regeln (nur gedruckte Zahlen, kein Schaetzen,
    Zitatpflicht) bleiben unveraendert.
    """
    from .extraction import EffectExtractor

    class TabellenLeser(EffectExtractor):
        ZUSATZ = (
            "\nA printed table row that gives the number of events in each "
            "arm together with both arm sizes IS a reported result: return "
            "one row with `events`, `events_control`, `n_treatment` and "
            "`n_control` (leave `effect` empty when no effect size is "
            "printed). Do not answer with an empty list while such a row "
            "exists.\n"
            "When the numbers come from a table, `quote` must be the table "
            "row copied VERBATIM, pipe characters included. When they come "
            "from a sentence, `quote` is that sentence, copied verbatim, and "
            "must not be joined across a line break.\n")

        def _messages(self, *args, **kwargs):
            msgs = super()._messages(*args, **kwargs)
            try:
                msgs[0]["content"] = msgs[0]["content"] + self.ZUSATZ
            except (KeyError, IndexError, TypeError):
                pass
            return msgs

    return TabellenLeser


# ------------------------------------------------------------------- Analyse
# Design der Frage, wie die Suchstrategie es erkannt hat. Es reist in
# `begriffe["design"]` mit, weil `begriffe` jeden Schritt erreicht - auch
# den zweiten Aufruf nach der menschlichen Freigabe.
DESIGN_BEOBACHTUNG = "beobachtung"


def _beobachtend(begriffe: Optional[Dict]) -> bool:
    """Beobachtende Frage (Kohorte/Querschnitt): Korrelationspfad statt 2x2."""
    return DESIGN_BEOBACHTUNG in ((begriffe or {}).get("design") or [])


def mit_design(begriffe: Dict, design: str) -> Dict:
    """`begriffe` um das Design der Frage ergaenzen (`rct`/`beobachtung`)."""
    aus = dict(begriffe or {})
    if design:
        aus["design"] = [str(design)]
    return aus


# Zeit- und Alterswoerter sagen, *wann* eine Exposition gemessen wird, nicht
# *was* sie ist. Auf Zeilenebene traegt sonst `early` aus `early tracking`
# eine Korrelation von Bildungspolitik als IQ-Zeile (PMC10850557, Diagnose
# analysis/iq_schule_extraktion_20261214).
_ZEITWOERTER = literature.ZEITWOERTER


def _expositionswoerter(begriffe: Optional[Dict]) -> List[str]:
    """Interventionswoerter ohne Zeit-/Alters- und Richtungswoerter.

    Bleibt nichts uebrig, gelten alle Woerter (lieber zu streng als leer).
    """
    alle = list((begriffe or {}).get("intervention") or []) + list(
        (begriffe or {}).get("intervention_englisch") or [])
    kern = [w for w in alle
            if str(w).lower() not in _ZEITWOERTER
            and str(w).lower() not in literature.RICHTUNGSWOERTER]
    return list(dict.fromkeys(kern or alle))


# Uebersichtsarbeiten zaehlen Primaerstudien doppelt (PMC13490195 meldet eine
# `pooled association`): im Beobachtungspfad werden sie nicht ausgewaehlt.
_UEBERSICHT = re.compile(r"\breview\b|meta-?analy|\bsystematic\b", re.I)

# Aggregierte Analyseeinheit (vorregistriert in analysis/iq_schule_
# extraktion_20261214/aggregat_vorregistrierung.md): eine Korrelation ueber
# 16 Bundeslaender (PMC10850557) oder Schulbezirke (PMC4274497) sagt nichts
# ueber Kinder. Nur eine ausdrueckliche Aggregationsformel schliesst aus; eine
# blosse Laendernennung (`data from 77 countries`, PISA) oder `ecological
# validity` nicht - unsicher heisst: nicht ausschliessen.
_GEBIET = (r"(?:school[- ]district|country|state|province|district|county|"
           r"municipality|census[- ]tract|city)")
_GEBIETE = (r"(?:countries|nations|states|provinces|districts|counties|"
            r"municipalities|census[- ]tracts|cities)")
_AGGREGAT = re.compile(
    r"\b(?:at|to) the " + _GEBIET + r"[- ]level\b"
    r"|\bat the level of (?:the )?(?:\d+ )?" + _GEBIETE + r"\b"
    r"|\b" + _GEBIET + r"[- ]level (?:data|analys[ie]s|correlations?|"
    r"associations?|means?|averages?|scores?)\b"
    r"|\becological (?:study|studies|analys[ie]s|design|correlations?|"
    r"relationships?|associations?)\b", re.I)


def _relevanz(eintrag: dict, treffer: List[dict],
              begriffe: Optional[Dict]) -> Dict:
    """Relevanz eines Kandidaten im Beobachtungspfad (deterministisch).

    Regel vorregistriert in analysis/iq_schule_extraktion_20261214/
    relevanz_vorregistrierung.md: E/O = Exposition/Outcome im Titel (2)
    oder nur im Abstract (1); K = Korrelationszeilen, deren Zeile oder
    Caption ein Expositionswort traegt (hoechstens 3); Uebersichtsarbeiten
    werden nicht ausgewaehlt. Die rohe Trefferzahl entscheidet nur noch bei
    Gleichstand.
    """
    b = begriffe or {}
    expo = _expositionswoerter(b)
    expo = expo + [w for w in literature._suchfamilie(
        expo, literature.EXPOSITIONS_SUCHFAMILIEN) if w not in expo]
    outcome = list(b.get("outcome") or []) + [
        w for w in (b.get("outcome_englisch") or [])
        if w not in (b.get("outcome") or [])]
    outcome = outcome + [w for w in literature._suchfamilie(
        outcome, literature.OUTCOME_SUCHFAMILIEN) if w not in outcome]
    m_expo = literature.muster_englisch(expo)
    m_out = literature.muster_englisch(outcome)
    titel = str(eintrag.get("title") or "")
    abstract = str(eintrag.get("abstract") or "")

    def punkte(muster) -> int:
        if muster is None:
            return 0
        if muster.search(titel):
            return 2
        return 1 if muster.search(abstract) else 0

    e, o = punkte(m_expo), punkte(m_out)
    k = 0
    if m_expo is not None:
        k = sum(1 for t in treffer or []
                if m_expo.search(str(t.get("quote") or "") + " "
                                 + str(t.get("kopf") or "")))
    uebersicht = bool(_UEBERSICHT.search(titel))
    aggregat = _AGGREGAT.search(" ".join((titel + " " + abstract).split()))
    grund = ""
    if uebersicht:
        grund = "Uebersichtsarbeit (Titel) - nicht ausgewaehlt"
    elif aggregat:
        grund = ("aggregierte Analyseeinheit ('%s') - nicht ausgewaehlt"
                 % aggregat.group(0))
    return {"E": e, "O": o, "K": min(k, 3), "K_roh": k,
            "uebersicht": uebersicht, "aggregat": bool(aggregat),
            "grund": grund}


def _rang_beobachtung(eintrag: dict) -> tuple:
    """Sortierschluessel der vorregistrierten Relevanzregel."""
    r = eintrag.get("relevanz") or {}
    e, o = int(r.get("E") or 0), int(r.get("O") or 0)
    return (-(1 if e > 0 and o > 0 else 0), -int(r.get("K") or 0), -(e + o),
            -int(eintrag.get("anzahl_treffer") or 0),
            -int(eintrag.get("year") or 0), eintrag.get("pmcid") or "")


def _gatekeeper_tabelle(geprueft: List[dict], beobachtend: bool) -> List[str]:
    """Tabelle fuer 03_gatekeeper.md; der RCT-Pfad bleibt zeilengleich."""
    zeilen = [e for e in geprueft if e.get("vorpruefung") == "pruefen"]

    def entscheidung(e):
        return ("**eingeschlossen**" if e.get("eingeschlossen")
                else (e.get("befund") or e.get("vorpruefung") or ""))
    if not beobachtend:
        return ["| PMCID | Jahr | Treffer | Fenster (Zeichen) | Entscheidung |",
                "|---|---|---|---|---|"] + [
            "| %s | %s | %d | %d | %s |" % (
                e.get("pmcid") or "-", e.get("year") or "-",
                int(e.get("anzahl_treffer") or 0),
                int(e.get("fenster_zeichen") or 0), entscheidung(e))
            for e in zeilen]
    aus = ["Im Beobachtungspfad entscheidet die Relevanz (E/O: Exposition/"
           "Outcome im Titel 2, nur im Abstract 1; K: Korrelationszeilen mit "
           "Expositionswort, hoechstens 3), nicht die Trefferzahl.", "",
           "| PMCID | Jahr | Treffer | Relevanz | Fenster (Zeichen) | "
           "Entscheidung |", "|---|---|---|---|---|---|"]
    for e in zeilen:
        r = e.get("relevanz") or {}
        aus.append("| %s | %s | %d | %s | %d | %s |" % (
            e.get("pmcid") or "-", e.get("year") or "-",
            int(e.get("anzahl_treffer") or 0),
            "E%d O%d K%d" % (r.get("E") or 0, r.get("O") or 0, r.get("K") or 0)
            if r else "-",
            int(e.get("fenster_zeichen") or 0), entscheidung(e)))
    return aus


# Zieltor v2 (vorregistriert in analysis/iq_schule_extraktion_20261214/
# zieltor_v2_vorregistrierung.md). Standardisierte Leistungstests zaehlen
# als Schulleistung, wenn die Outcome-Familie `bildung` greift (Entscheidung
# des Nutzers, 14.12.2026).
_LEISTUNGSTESTS = ("reading comprehension", "reading", "math", "mathematics",
                   "arithmetic", "spelling", "literacy", "numeracy",
                   "written calculation", "AC-MT")
# Fallzahl aus Titel/Abstract: nur ein eindeutiger Wert, sonst Abstinenz.
_STICHPROBE = re.compile(
    r"\b[Nn]\s*=\s*(\d{1,3}(?:,\d{3})+|\d{2,6})\b"
    r"|\b(\d{1,3}(?:,\d{3})+|\d{2,6})\s+(?:[A-Za-z-]+\s+){0,2}?"
    r"(?:students|participants|children|adolescents|pupils|subjects|"
    r"individuals|schoolchildren)\b")


def _n_aus_quelle(text: str) -> Optional[int]:
    """Eindeutige Stichprobengroesse aus Titel/Abstract oder None."""
    werte = set()
    for m in _STICHPROBE.finditer(" ".join(str(text or "").split())):
        roh = (m.group(1) or m.group(2) or "").replace(",", "")
        if roh.isdigit():
            werte.add(int(roh))
    return werte.pop() if len(werte) == 1 else None


# Tabellenregel fuer n (tabellen_n_vorregistrierung.md): deaktiviert, bis
# die Out-of-Sample-Abnahme vorliegt; die In-Sample-Abnahme verfehlte ihr
# Muss-Kriterium (tabellen_n_abnahme.json).
TABELLEN_N_AKTIV = False

# Drei Regeln aus dem IQ-Projekt (analysis/schlaf_regeln_20261216/
# vorregistrierung.md). Aus, bis die Abnahme auf Lauf schlafqualitaet/
# 20261216_110525 vorliegt.
# Regel A ist eingeschaltet: Abnahme bestanden (abnahme.md, Lauf
# 20261216_120450: 2 falsche Paare entfernt, 0 richtige), Freigabe 16.12.2026.
VARIABLENPAAR_AKTIV = True      # Regel A: Outcome in den Variablen der r-Zeile
FACHNOTEN_AKTIV = False         # Regel B: Fachnoten zaehlen als Schulleistung
TEILGRUPPEN_N_AKTIV = False     # Regel C: kein Abstract-n fuer Teilgruppen-r

_FACHNOTEN = re.compile(
    r"\b(?:mathematics|maths?|arithmetic|reading|writing|spelling|language|"
    r"english|arabic|german|french|spanish|chinese|science|biology|"
    r"chemistry|physics|history|geography)\s+"
    r"(?:scores?|grades?|marks?|achievement)\b"
    r"|\bGPA\b|\bgrade point average\b|\bschool grades\b", re.I)
_TEILGRUPPE = re.compile(
    r"\b(?:boys|girls|males?|females?|men|women|subgroups?|subsamples?|"
    r"stratified|migrants?|migration background|native|first-year|freshmen|"
    r"sophomores?|juniors?|seniors?)\b"
    r"|\b(?:grade|year|sample|study|cohort|wave)\s+\d+\b"
    r"|\bgroup\s+[A-Z\d]\b|\baged?\s+\d+", re.I)


PAARWAHL_D1_AKTIV = False      # Regel D1: Paarwahl im Zitat (Fliesstext)

# Regel K (analysis/schlaf_regeln_20261216/konstrukte_vorregistrierung.md):
# Konstrukte als Phrasen und PICO-Abkuerzungen statt Einzelwoerter.
# An seit 16.12.2026: Abnahme K2 bestanden (konstrukte_ergebnis.md).
KONSTRUKT_PHRASEN_AKTIV = True
_ABKUERZUNG = re.compile(r"^[A-Z0-9][A-Z0-9\-]{1,5}$")


def konstrukt_phrasen(pico: Optional[Dict], suchstrategie: Optional[Dict]
                      ) -> Dict[str, List[str]]:
    """`intervention_phrasen` und `outcome_phrasen` nach Regel K.

    Quellen: das englische PICO-Feld des Laufs (ganz), nicht deutsche Teile
    aus `pico_original` (Klammern und Kommateile), Abkuerzungen aus
    `suchstrategie.begriffe`. Weitere Modell-Synonyme bleiben draussen.
    """
    strategie = suchstrategie or {}
    original = strategie.get("pico_original") or {}
    liste = strategie.get("begriffe") or {}
    aus: Dict[str, List[str]] = {}
    for feld in ("intervention", "outcome"):
        werte: List[str] = []
        kandidaten = [str((pico or {}).get(feld) or "")]
        roh = str(original.get(feld) or "")
        teile = re.findall(r"\(([^()]*)\)", roh) + [re.sub(r"\([^()]*\)", " ", roh)]
        for teil in teile:
            kandidaten += re.split(r"[,;]", teil)
        kandidaten += [str(w) for w in (liste.get(feld) or [])
                       if _ABKUERZUNG.match(str(w).strip())]
        try:
            from .projects import _ist_deutsch
        except Exception:                     # pragma: no cover
            _ist_deutsch = literature.sieht_deutsch_aus
        for k in kandidaten:
            k = re.sub(r"\s+", " ", k).strip(" .")
            if (len(k) < 2 or literature.sieht_deutsch_aus(k)
                    or (not _ABKUERZUNG.match(k) and _ist_deutsch(k))):
                continue
            if k not in werte:
                werte.append(k)
        if feld == "outcome":
            # K2: alle Outcome-Begriffe der Strategie (ganz) und die Phrasen
            # der ausgeloesten Outcome-Suchfamilie (`academic performance`).
            zusatz = [str(w) for w in (liste.get("outcome") or [])]
            zusatz += literature._suchfamilie(
                werte + zusatz + [str((pico or {}).get("outcome") or "")],
                literature.OUTCOME_SUCHFAMILIEN)
            for k in zusatz:
                k = re.sub(r"\s+", " ", k).strip(" .")
                if len(k) >= 2 and k not in werte:
                    werte.append(k)
        aus["%s_phrasen" % feld] = werte
    return aus


def _phrasenmuster(werte) -> Optional["re.Pattern"]:
    """Phrasen ohne Gross-/Kleinschreibung, Abkuerzungen mit; Wortgrenzen."""
    teile = []
    for w in werte or []:
        w = str(w).strip()
        if not w:
            continue
        kern = r"\s+".join(re.escape(x) for x in w.split())
        teile.append(r"\b%s\b" % kern if _ABKUERZUNG.match(w)
                     else r"(?i:\b%s\b)" % kern)
    return re.compile("|".join(teile)) if teile else None


# Regel I (analysis/schlaf_regeln_20261216/instrument_vorregistrierung.md):
# Veraenderungswerte verwerfen (I1), Kerninstrument (I2) und nullte Ordnung
# (I3) je Studie bevorzugen. Geprueft wird nur der Variablentext.
INSTRUMENTWAHL_AKTIV = True
_VERAENDERUNG = re.compile(
    r"[\u0394\u2206]|\bchanges?\s+in\b|\bchange\s+scores?\b|"
    r"\bdifference\s+scores?\b|\bpre\s*[-\u2013]\s*post\b|\bfrom\s+baseline\b",
    re.I)
_PARTIELL = re.compile(r"\bcontrolling\b|\bcontrolled\s+for\b|\badjusted\b|"
                       r"\bpartial\b|\bcovariat", re.I)


def _variablentext(row: Dict) -> str:
    return " ".join(str(row.get(f) or "") for f in ("outcome", "comparison"))


def _kerninstrumente(begriffe: Optional[Dict]) -> List["re.Pattern"]:
    """Je Konstrukt ein Muster aus den Abkuerzungen der K2-Phrasen."""
    aus = []
    for feld in ("intervention", "outcome"):
        abk = [w for w in (begriffe or {}).get("%s_phrasen" % feld) or []
               if _ABKUERZUNG.match(str(w).strip())]
        muster = _phrasenmuster(abk) if abk else None
        if muster is not None:
            aus.append(muster)
    return aus


def _instrumentwert(row: Dict, kern: List["re.Pattern"]) -> int:
    text = _variablentext(row)
    return sum(1 for m in kern if m.search(text))


# Regel G (analysis/gleichstand_20261217/vorregistrierung.md): wo Regel I
# gleichsteht, Gesamtskala vor Teilskala (G1) und manifest vor latent (G2);
# verbleibende inhaltliche Gleichstaende werden vermerkt, nicht entschieden
# (G3). Geprueft wird nur der Variablentext.
GLEICHSTAND_AKTIV = False
_TEILSKALA_WORT = re.compile(
    r"\bsub-?scales?\b|(?<!five )(?<!five-)\bfacets?\b|\bdimensions?\b|"
    r"\bdomains?\b|\bcomponents?\b", re.I)
_SKALA_SUFFIX = re.compile(r"\b[A-Z]{2,}[-_]([A-Z]{1,4})\b")
_GESAMT_SUFFIX = {"T", "TOT"}
_KEINE_TEILSKALA_SUFFIX = {"T", "TOT", "R", "SF"}
_GESAMT_WORT = re.compile(r"\btotal\b|\boverall\b|\bglobal\b|\bcomposite\b|"
                          r"\bsum\s+score\b", re.I)
_LATENT = re.compile(r"\blatent\b|\bstructural(?:\s+equation)?\s+model|"
                     r"disattenuat|\bcorrected\s+for\s+(?:attenuation|unreliability)",
                     re.I)
_LATENT_KUERZEL = re.compile(r"\bCFA\b|\bSEM\b")
GLEICHSTAND_R_DIFFERENZ = 0.005
# Regel V (analysis/gleichstand_20261217/vorregistrierung_vermerk.md): nur
# Vermerk, keine Umwahl. Schluessel nur aus Regel I (einig, Instrumentwert,
# nullte Ordnung); die Wahl der Zeile bleibt unveraendert.
GLEICHSTAND_VERMERK_AKTIV = True


def _skalenwert(row: Dict) -> int:
    """G1: 0 Teilskala, 1 neutral, 2 Gesamtskala (Mischfall gilt als 0)."""
    text = _variablentext(row)
    suffixe = [m.group(1) for m in _SKALA_SUFFIX.finditer(text)]
    if _TEILSKALA_WORT.search(text) or any(
            x not in _KEINE_TEILSKALA_SUFFIX for x in suffixe):
        return 0
    if _GESAMT_WORT.search(text) or any(x in _GESAMT_SUFFIX for x in suffixe):
        return 2
    return 1


def _ist_latent(row: Dict) -> bool:
    """G2: latente Korrelation laut Variablentext."""
    text = _variablentext(row)
    return bool(_LATENT.search(text) or _LATENT_KUERZEL.search(text))


def _phrasen(begriffe: Optional[Dict], feld: str) -> Optional["re.Pattern"]:
    if not KONSTRUKT_PHRASEN_AKTIV or not begriffe:
        return None
    return _phrasenmuster(begriffe.get("%s_phrasen" % feld) or [])

_D1_ZAHL = r"[-\u2212\u2013]?\s*(?:0?\.\d+|1(?:\.0+)?)"
_D1_MASS = (r"(?P<m>\br\b|\u03c1|\brho\b)\s*=\s*(?P<v>" + _D1_ZAHL + r")"
            r"(?P<mehr>\s*(?:,|and)\s*" + _D1_ZAHL + r")?")
_D1_VAR = r"[^,;()]{2,80}?"
_D1_MUSTER = [
    re.compile(r"\bbetween\s+(?:the\s+)?(?P<a>" + _D1_VAR + r")\s+and\s+"
               r"(?P<b>" + _D1_VAR + r")\s*(?:\b(?:was|were|of|is)\b\s*)?\(?\s*"
               + _D1_MASS, re.I),
    re.compile(r"(?P<a>[A-Za-z]" + _D1_VAR + r")\s+and\s+(?P<b>" + _D1_VAR
               + r")\s+were\s+(?:(?:also|positively|negatively|weakly|"
               r"moderately|strongly|significantly)\s+)*(?:inter)?correlated"
               r"[^.;]{0,40}?" + _D1_MASS, re.I),
    re.compile(r"(?P<a>[A-Za-z]" + _D1_VAR + r")\s+(?:(?:was|were)\s+)?"
               r"(?:(?:positively|negatively|weakly|moderately|strongly|"
               r"significantly)\s+)*correlated\s+with\s+(?P<b>" + _D1_VAR
               + r")\b\s*\(\s*(?:[^()]{0,30}?[,;]\s*)?" + _D1_MASS, re.I),
]


def _d1_paare(quote: str) -> List[Tuple[str, str, str, float]]:
    """Explizite Paare (A, B, Mass, Wert) aus einem Zitat, je Satz.

    Nur r und rho; ein Muster mit mehreren Werten (`r = .40 and .35`) gilt
    als nicht eindeutig und faellt weg.
    """
    text = re.sub(r"[\s\u2009\u00a0\u202f]+", " ", str(quote or ""))
    paare = []
    for satz in re.split(r"(?<=[.!?])\s+(?=[A-Z])", text):
        for muster in _D1_MUSTER:
            for m in muster.finditer(satz):
                if m.group("mehr"):
                    continue
                roh = re.sub(r"\s+", "", m.group("v")).replace(
                    "\u2212", "-").replace("\u2013", "-")
                try:
                    wert = float(roh)
                except ValueError:
                    continue
                mass = "r" if m.group("m").lower() == "r" else "rho"
                paare.append((m.group("a").strip(), m.group("b").strip(),
                              mass, wert))
    return list(dict.fromkeys(paare))


def _d1_paarwahl(row: dict, trifft_expo, trifft_out) -> Optional[dict]:
    """Regel D1: genau ein Paar des Zitats nennt Exposition und Outcome."""
    try:
        if int(row.get("quote_start")) < 0:
            return None
    except (TypeError, ValueError):
        return None
    treffer = []
    for a, b, mass, wert in _d1_paare(row.get("quote") or ""):
        e = (bool(trifft_expo(a)), bool(trifft_expo(b)))
        o = (bool(trifft_out(a)), bool(trifft_out(b)))
        if sum(e) != 1 or sum(o) != 1 or e == o:
            continue
        treffer.append((a, b, mass, wert, b if o[1] else a))
    if len(treffer) != 1:
        return None
    a, b, mass, wert, out = treffer[0]
    return dict(row, effect=wert, comparison="%s vs %s" % (a, b),
                outcome=out, paar_quelle="zitat_d1", mass=mass)


def _teilgruppenmarker(row: dict) -> str:
    """Erster Teilgruppenmarker in Outcome, Vergleich oder Zitat - sonst leer."""
    for feld in ("outcome", "comparison", "quote"):
        m = _TEILGRUPPE.search(str(row.get(feld) or ""))
        if m:
            return m.group(0)
    return ""


def _ganzzahl(zelle: str) -> Optional[int]:
    roh = str(zelle or "").strip().replace(",", "")
    return int(roh) if roh.isdigit() else None


def _koeffizient(zelle: str) -> Optional[Tuple[float, int]]:
    """Gedruckter Koeffizient einer Zelle: (Betrag, Nachkommastellen)."""
    roh = str(zelle or "").replace("*", "").replace("\u2212", "-").strip()
    m = re.fullmatch(r"-?(\d*)\.(\d+)", roh)
    if not m:
        return None
    return abs(float(roh)), len(m.group(2))


def _n_aus_tabelle(volltext: str, quote_start, effekt) -> Optional[Tuple[int, str]]:
    """Fallzahl einer r-Zeile aus ihrer Pipe-Tabelle (vorregistriert).

    Stufe `tabelle_paar`: min(Zeilen-N, Spalten-N), wenn der Partner der
    r-Zelle eindeutig ist; Stufe `tabelle_zeile`: Zeilen-N als Obergrenze.
    Jede Mehrdeutigkeit ergibt None (der Abstract-Fallback folgt).
    """
    try:
        start = int(quote_start)
        r = abs(float(effekt))
    except (TypeError, ValueError):
        return None
    if not volltext or start < 0 or start >= len(volltext):
        return None
    zeilen = volltext.split("\n")
    pos, idx = 0, -1
    for i, z in enumerate(zeilen):
        if pos <= start <= pos + len(z):
            idx = i
            break
        pos += len(z) + 1
    if idx < 0 or not zeilen[idx].lstrip().startswith("|"):
        return None
    oben = idx
    while oben > 0 and zeilen[oben - 1].lstrip().startswith("|"):
        oben -= 1
    unten = idx
    while unten + 1 < len(zeilen) and zeilen[unten + 1].lstrip().startswith("|"):
        unten += 1
    if oben == idx:
        return None                       # die Fundzeile ist selbst der Kopf
    zellen = lambda z: z.strip().split("|")
    kopf = zellen(zeilen[oben])
    n_spalten = [i for i, c in enumerate(kopf) if c.strip() in ("N", "n")]
    if len(n_spalten) != 1:
        return None
    ns = n_spalten[0]
    fund = zellen(zeilen[idx])
    n_zeile = _ganzzahl(fund[ns]) if ns < len(fund) else None
    if not n_zeile or n_zeile < 4:
        return None
    r_zellen = []
    for i, c in enumerate(fund):
        if i == ns or i < 2:
            continue
        k = _koeffizient(c)
        if k is not None and round(r, k[1]) == round(k[0], k[1]):
            r_zellen.append(i)
    if len(r_zellen) == 1 and r_zellen[0] < len(kopf):
        j = kopf[r_zellen[0]].strip()
        if j.isdigit():
            partner = [zellen(zeilen[i]) for i in range(oben + 1, unten + 1)
                       if re.match(r"\s*%s\s*[:.]" % j,
                                   (zellen(zeilen[i]) + ["", ""])[1])]
            if len(partner) == 1 and ns < len(partner[0]):
                n_partner = _ganzzahl(partner[0][ns])
                if n_partner and n_partner >= 4:
                    return min(n_zeile, n_partner), "tabelle_paar"
    return n_zeile, "tabelle_zeile"


def _expositionsmuster_zeile(begriffe: Optional[Dict]):
    """Exposition fuer die Variablenpruefung einer Korrelationszeile.

    Greift die Expositionsfamilie, zaehlen nur ihre spezifischen Phrasen
    (keine Einzelwoerter wie `cognitive`, keine Zeitphrasen); sonst bleibt es
    bei den Expositionswoertern.
    """
    expo = _expositionswoerter(begriffe or {})
    familie = literature._suchfamilie(expo, literature.EXPOSITIONS_SUCHFAMILIEN)
    phrasen = _phrasen(begriffe, "intervention")
    if phrasen is not None:
        # Regel K: Phrasen der PICO, dazu die Familie, falls sie greift.
        if not familie:
            return phrasen
        fam = list(familie) + [w + "s" for w in familie if w.endswith("ability")]
        fam = [w.replace("ability" + "s", "abilities") for w in fam]
        fam_muster = literature.muster_englisch(list(dict.fromkeys(fam)))
        return re.compile("(?:%s)|(?:%s)" % (phrasen.pattern, fam_muster.pattern)
                          if fam_muster is not None else phrasen.pattern)
    if familie:
        phrasen = list(familie)
        phrasen += [w + "s" for w in familie if w.endswith("ability")]
        phrasen = [w.replace("ability" + "s", "abilities") for w in phrasen]
        return literature.muster_englisch(list(dict.fromkeys(phrasen)))
    return literature.muster_englisch(expo)


def _korrelation_grund(row: dict, trifft_exposition=None) -> str:
    """Leer, wenn die Zeile eine poolbare Korrelation ist - sonst der Grund.

    Poolbar heisst: Effekttyp `r`, Wert in [-1, 1], Fallzahl n > 3 (Fisher-z)
    und die Exposition steht in Outcome, Vergleich oder Zitat der Zeile.
    Regressionsgewichte (beta) bleiben draussen: sie sind adjustiert und
    nicht ohne weitere Annahmen mit r vergleichbar.
    """
    art = str(row.get("effect_type") or "").strip().lower()
    if art != "r":
        return ("Effekttyp '%s' im Beobachtungspfad nicht poolbar "
                "(nur Korrelation r mit n)" % (art or "-"))
    try:
        wert = float(row.get("effect"))
    except (TypeError, ValueError):
        return "kein Effektwert gelesen"
    if not -1.0 <= wert <= 1.0:
        return "r ausserhalb [-1, 1]"
    try:
        n = int(row.get("n"))
    except (TypeError, ValueError):
        n = 0
    if n <= 3:
        return GRUND_KORRELATION
    if trifft_exposition is not None:
        # v2: nur die Variablen der Zeile, nicht das Zitat (PMC13230833:
        # `physical activity vs academic performance` lief ueber das Zitat).
        text = " ".join(str(row.get(f) or "")
                        for f in ("outcome", "comparison"))
        if not trifft_exposition(text):
            return "Korrelation nennt die Exposition nicht (Zeile)"
    return ""


def _zielzeilen(db, begriffe: Dict[str, List[str]],
                quellen: Optional[Dict[str, str]] = None
                ) -> Tuple[List[dict], List[dict]]:
    """Ziel-Outcome-Zeilen je Quelle: beide Arme, beide Ereigniszahlen.

    Gewaehlt wird deterministisch: je Quelle die Zeile mit der groessten
    Armzahl, dann das Outcome-Wort in der Zeile selbst. Eine Zeile ohne
    Ereigniszahlen bleibt draussen und wird mit Grund gezaehlt.

    Zusaetzlich muss die **Studie** ihren Vergleich benennen: Intervention und
    Kontrollbedingung stehen im Titel/Abstract der Quelle (`quellen`). Eine
    Zusatzgabe gegen die Intervention ("A plus B vs A") ist ein Vergleich,
    den die Frage nicht stellt; der Vergleichsname im Modellfeld `comparison`
    traegt diese Pruefung nicht, weil er oft nur den Zeitpunkt nennt
    (belegt im Lauf autonom_e2e_20261210).

    Die Pruefung ist **zweisprachig**: die PICO kommt oft deutsch, die Texte
    sind englisch (`*_englisch` aus `literature.zweisprachige_begriffe`).
    Jede Zeile, die draussen bleibt, steht mit Grund in `verworfen` - auch
    die ohne Outcome-Treffer. Lauf 20261213_190602 verlor 188 gelesene Werte
    still, weil nur `Schulleistung` geprueft wurde und nicht
    `academic achievement`.
    """
    muster = outcome_muster(begriffe.get("outcome") or [])
    muster_en = literature.muster_englisch(begriffe.get("outcome_englisch") or [])
    # Messbegriffe der Outcome-Familie: `WIAT Math` ist Schulleistung, nennt
    # aber den Wortlaut `academic achievement` nicht.
    muster_mess = literature.muster_englisch(begriffe.get("outcome_synonyme") or [])
    intervention = outcome_muster(begriffe.get("intervention") or [])
    intervention_en = literature.muster_englisch(
        begriffe.get("intervention_englisch") or [])
    beobachtend = _beobachtend(begriffe)
    muster_test = None
    if beobachtend and literature._suchfamilie(
            list(begriffe.get("outcome") or [])
            + list(begriffe.get("outcome_englisch") or []),
            literature.OUTCOME_SUCHFAMILIEN):
        muster_test = literature.muster_englisch(list(_LEISTUNGSTESTS))
    out_phrasen = _phrasen(begriffe, "outcome") if beobachtend else None
    int_phrasen = _phrasen(begriffe, "intervention") if beobachtend else None
    if out_phrasen is not None:
        # Regel K: Phrasen statt Einzelwoerter; kuratierte Listen bleiben.
        muster, muster_en = out_phrasen, None
    if int_phrasen is not None:
        intervention, intervention_en = int_phrasen, None
    hat_outcome = (muster is not None or muster_en is not None
                   or muster_mess is not None)
    hat_intervention = intervention is not None or intervention_en is not None

    def trifft_outcome(text: str) -> bool:
        return bool((muster is not None and muster.search(text))
                    or (muster_en is not None and muster_en.search(text))
                    or (muster_mess is not None and muster_mess.search(text))
                    or (muster_test is not None and muster_test.search(text))
                    or (muster_test is not None and FACHNOTEN_AKTIV
                        and _FACHNOTEN.search(text)))

    def wortlaut_trifft(text: str) -> bool:
        """Steht der Wortlaut der Frage (deutsch/englisch) im Text?"""
        return bool((muster is not None and muster.search(text))
                    or (muster_en is not None and muster_en.search(text)))

    exposition = (_expositionsmuster_zeile(begriffe)
                  if beobachtend else None)

    def trifft_intervention(text: str) -> bool:
        # Beobachtungspfad: auch die Expositionsfamilie zaehlt (Filter v3,
        # Regel 1); die Modelluebersetzung der Intervention schwankt je Lauf.
        return bool((intervention is not None and intervention.search(text))
                    or (intervention_en is not None
                        and intervention_en.search(text))
                    or (exposition is not None and exposition.search(text)))
    rows = db.get_study_effects() or []
    kandidaten, verworfen = [], []
    for row in rows:
        if str(row.get("extraction_kind") or "") == "deterministic_2x2":
            continue          # abgeleitete Zeile: wird aus der Lesezeile gebaut
        outcome = str(row.get("outcome") or "")
        quote = str(row.get("quote") or "")
        if hat_outcome and not (trifft_outcome(outcome) or trifft_outcome(quote)):
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Outcome nennt nicht die Frage "
                                        "(deutsch/englisch)"})
            continue
        quelle = (quellen or {}).get(row.get("source_id") or "", "")
        if not quelle:
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "kein Quellentext fuer die "
                                        "Vergleichspruefung"})
            continue
        if hat_intervention and not trifft_intervention(quelle):
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Studie nennt die Intervention nicht "
                                        "(Titel/Abstract)"})
            continue
        a_verfehlt = (beobachtend and hat_outcome
                      and str(row.get("effect_type") or "").lower() == "r"
                      and not trifft_outcome(" ".join(
                          str(row.get(f) or "")
                          for f in ("outcome", "comparison"))))
        if a_verfehlt and PAARWAHL_D1_AKTIV and exposition is not None:
            neu = _d1_paarwahl(row, exposition.search, trifft_outcome)
            if neu is not None:
                row, outcome, a_verfehlt = neu, str(neu.get("outcome") or ""), False
        if a_verfehlt and VARIABLENPAAR_AKTIV:
            # Regel A: das Zitat traegt das Variablenpaar nicht (PMC13230833).
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Korrelation nennt das Outcome nicht "
                                        "(Zeile)"})
            continue
        if (INSTRUMENTWAHL_AKTIV and beobachtend
                and str(row.get("effect_type") or "").lower() == "r"
                and _VERAENDERUNG.search(_variablentext(row))):
            # Regel I1: Korrelation von Veraenderungswerten (PMC13362819).
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Korrelation von Veraenderungswerten "
                                        "(Regel I1)"})
            continue
        if beobachtend:
            # Beobachtungspfad: keine Arme, keine Kontrollbedingung. Poolbar
            # ist nur eine gedruckte Korrelation r mit Fallzahl n; sie muss
            # die Exposition (Interventionswort) selbst nennen, denn ohne
            # Arme traegt nur die Zeile den Vergleich.
            if (str(row.get("effect_type") or "").lower() == "r"
                    and not row.get("n")):
                # Vorrang: n aus der Tabelle der Zeile, dann das Abstract
                # (tabellen_n_vorregistrierung.md).
                volltext_r = ""
                try:
                    text_id = row.get("source_text_id") or ""
                    if not text_id:
                        sq = db.get_source_text_for_source(
                            row.get("source_id") or "")
                        text_id = (sq or {}).get("id", "")
                    volltext_r = (db.read_source_text(text_id) or ""
                                  if text_id else "")
                except AttributeError:
                    volltext_r = ""        # DB ohne Volltextzugriff
                tab = (_n_aus_tabelle(volltext_r, row.get("quote_start"),
                                      row.get("effect"))
                       if TABELLEN_N_AKTIV else None)
                n_quelle = _n_aus_quelle(quelle)
                marker = (_teilgruppenmarker(row)
                          if TEILGRUPPEN_N_AKTIV and n_quelle and not tab else "")
                if marker:
                    # Regel C: Gesamt-n passt nicht zu einem Teilgruppen-r.
                    verworfen.append({"id": row.get("id"),
                                      "source_id": row.get("source_id"),
                                      "outcome": outcome,
                                      "grund": "Abstract-n blockiert: Teilgruppe "
                                                "('%s')" % marker})
                    continue
                if tab:
                    row = dict(row, n=tab[0], n_source="reported",
                               n_quelle=tab[1])
                elif n_quelle:
                    # Gedruckte Gesamtstichprobe (`reported`); die Herkunft
                    # steht in `n_quelle`, pooling.py bleibt unberuehrt.
                    row = dict(row, n=n_quelle, n_source="reported",
                               n_quelle="abstract")
            grund = _korrelation_grund(
                row, (lambda text: bool(exposition.search(text)))
                if exposition is not None else None)
            if grund:
                verworfen.append({"id": row.get("id"),
                                  "source_id": row.get("source_id"),
                                  "outcome": outcome, "grund": grund})
                continue
            treffer = ("outcome-wortlaut" if wortlaut_trifft(outcome)
                       or wortlaut_trifft(quote) else "outcome-synonym")
            kandidaten.append(dict(row, tor_treffer=treffer))
            continue
        if not _KONTROLLE.search(quelle):
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Studie nennt keine Kontrollbedingung "
                                        "(Titel/Abstract)"})
            continue
        ev_t, ev_c = row.get("events"), row.get("events_control")
        n_t, n_c = row.get("n_treatment"), row.get("n_control")
        if ev_t is None or ev_c is None:
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "keine Ereigniszahlen fuer beide Arme"})
            continue
        if not n_t or not n_c:
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "keine Fallzahl je Arm"})
            continue
        if int(ev_t) > int(n_t) or int(ev_c) > int(n_c):
            verworfen.append({"id": row.get("id"),
                              "source_id": row.get("source_id"),
                              "outcome": outcome,
                              "grund": "Ereignisse groesser als Armzahl"})
            continue
        treffer = ("outcome-wortlaut" if wortlaut_trifft(outcome)
                   or wortlaut_trifft(quote) else "outcome-synonym")
        kandidaten.append(dict(row, tor_treffer=treffer))

    def rang(row: dict):
        outcome = str(row.get("outcome") or "")
        treffer = str(row.get("tor_treffer") or "")
        direkt = 0 if treffer == "outcome-synonym" else 1
        groesse = (int(row.get("n") or 0) if beobachtend else
                   int(row.get("n_treatment") or 0) + int(row.get("n_control") or 0))
        einig = 0 if int(row.get("disputed") or 0) else 1
        if INSTRUMENTWAHL_AKTIV and beobachtend:
            # Regel I2/I3: Kerninstrument, dann nullte Ordnung (PMC10594478).
            if GLEICHSTAND_AKTIV:
                # Regel G1/G2 nur innerhalb gleichen I-Rangs.
                return inhalt(row) + (direkt, groesse)
            return (einig, _instrumentwert(row, kern),
                    0 if _PARTIELL.search(_variablentext(row)) else 1,
                    direkt, groesse)
        return (einig, direkt, groesse)

    def inhalt(row: dict):
        # Inhaltliche Rangteile; nur sie entscheiden, ob ein Gleichstand
        # vorliegt (G3). direkt und groesse waehlen nur den Gewinner.
        return (0 if int(row.get("disputed") or 0) else 1,
                _instrumentwert(row, kern),
                0 if _PARTIELL.search(_variablentext(row)) else 1,
                _skalenwert(row), 0 if _ist_latent(row) else 1)

    kern = _kerninstrumente(begriffe) if INSTRUMENTWAHL_AKTIV else []

    beste: Dict[str, dict] = {}
    for row in kandidaten:
        quelle = row.get("source_id") or ""
        alt = beste.get(quelle)
        if alt is None or rang(row) > rang(alt):
            beste[quelle] = row
    if (GLEICHSTAND_VERMERK_AKTIV and not GLEICHSTAND_AKTIV
            and INSTRUMENTWAHL_AKTIV and beobachtend):
        # Regel V: gleicher I-Rang, anderes r -> vermerken, nicht waehlen.
        def v_schluessel(row):
            return (0 if int(row.get("disputed") or 0) else 1,
                    _instrumentwert(row, kern),
                    0 if _PARTIELL.search(_variablentext(row)) else 1)

        for quelle, sieger in list(beste.items()):
            try:
                r_sieger = float(sieger.get("effect"))
            except (TypeError, ValueError):
                continue
            alternativen, gesehen = [], []
            for row in kandidaten:
                if (row is sieger or (row.get("source_id") or "") != quelle
                        or v_schluessel(row) != v_schluessel(sieger)):
                    continue
                try:
                    r_alt = float(row.get("effect"))
                except (TypeError, ValueError):
                    continue
                if abs(r_alt - r_sieger) <= GLEICHSTAND_R_DIFFERENZ:
                    continue
                if any(abs(r_alt - g) <= GLEICHSTAND_R_DIFFERENZ for g in gesehen):
                    continue  # Duplikat einer schon vermerkten Alternative
                gesehen.append(r_alt)
                alternativen.append({"id": row.get("id"), "effect": r_alt,
                                     "variablentext": _variablentext(row)[:200],
                                     "latent": _ist_latent(row)})
            if alternativen:
                beste[quelle] = dict(sieger, gleichstand=alternativen)
    if GLEICHSTAND_AKTIV and INSTRUMENTWAHL_AKTIV and beobachtend:
        # Regel G3: gleicher Inhaltsrang, anderes r -> vermerken, nicht waehlen.
        for quelle, sieger in list(beste.items()):
            schluessel = inhalt(sieger)
            try:
                r_sieger = float(sieger.get("effect"))
            except (TypeError, ValueError):
                continue
            alternativen = []
            for row in kandidaten:
                if (row is sieger or (row.get("source_id") or "") != quelle
                        or inhalt(row) != schluessel):
                    continue
                try:
                    r_alt = float(row.get("effect"))
                except (TypeError, ValueError):
                    continue
                if abs(r_alt - r_sieger) > GLEICHSTAND_R_DIFFERENZ:
                    alternativen.append({"id": row.get("id"), "effect": r_alt})
            if alternativen:
                beste[quelle] = dict(sieger, gleichstand=alternativen)
    return list(beste.values()), verworfen


def _standardisierte(db, begriffe: Dict[str, List[str]],
                     quellen: Optional[Dict[str, str]] = None, korrekturen: Optional[Dict[str, dict]] = None) -> Dict:
    """Zielzeilen durch die Gates von `pooling.standardize` schicken.

    Eine Zeile mit gedruckten 2x2-Zellen wird als `deterministic_2x2` neu
    gebaut: die vier gedruckten Zellen sind die Rechengrundlage, der gelesene
    Effektwert reist nur als Beschreibung mit. Alle anderen Gates bleiben
    unveraendert.
    """
    import sqlite3

    conn = sqlite3.connect(str(db.db_path))
    try:
        conn.execute("DELETE FROM study_effects "
                     "WHERE extraction_kind = 'deterministic_2x2'")
        conn.commit()
    finally:
        conn.close()

    ziel, verworfen = _zielzeilen(db, begriffe, quellen)
    if korrekturen:
        # Menschlich geprueft: die Zahlen ersetzen die Modellwerte, das
        # Zitat traegt die neu geprueften Grenzen. Erst danach laufen
        # Gatekeeper und Standardisierung - eine Korrektur ist kein
        # Freifahrtschein.
        for row in ziel:
            neu = korrekturen.get(str(row.get("id") or ""))
            if not neu:
                continue
            for feld in ("events", "events_control", "n_treatment",
                         "n_control"):
                if neu.get(feld) is not None:
                    row[feld] = neu[feld]
            if neu.get("n") is not None:
                # Von Hand korrigierte, im Text belegte Fallzahl (r-Zeile).
                row["n"] = int(neu["n"])
                row["n_source"] = "reported"
                row["n_quelle"] = "hand"
            if neu.get("effect") is not None:
                # Von Hand korrigiertes r: est/se rechnet `standardize` neu.
                row["effect"] = float(neu["effect"])
                row["r_quelle"] = "hand"
            if neu.get("quote"):
                row["quote"] = neu["quote"]
                row["quote_start"] = int(neu.get("quote_start") or -1)
                row["quote_end"] = int(neu.get("quote_end") or -1)
                row["rejection_reason"] = ""
    usable, refused = [], []
    for row in ziel:
        abgeleitet = False
        gelesen = row.get("effect")
        zellen = (row.get("events") is not None
                  and row.get("events_control") is not None
                  and row.get("n_treatment") and row.get("n_control"))
        gate_grund = str(row.get("rejection_reason") or "").strip()
        zellen_erlaubt = gate_grund in ("", "kein Effektwert gelesen")
        volltext = ""
        if zellen and zellen_erlaubt and not int(row.get("disputed") or 0):
            text_id = row.get("source_text_id") or ""
            if not text_id:
                quelle = db.get_source_text_for_source(row.get("source_id") or "")
                text_id = (quelle or {}).get("id", "")
            volltext = db.read_source_text(text_id) or ""
            neu = abgeleitete_2x2_zeile(row, volltext, text_id,
                                        begriffe.get("outcome") or [])
            if neu is not None:
                db.save_study_effect(neu.to_dict())
                row = neu.to_dict()
                abgeleitet = True
            else:
                verworfen.append({
                    "id": row.get("id"), "source_id": row.get("source_id"),
                    "outcome": row.get("outcome"),
                    "grund": "2x2-Zahlen ohne verifizierten Tabellenbeleg"})
                continue
        est, se, scale, reason = standardize(row)
        eintrag = {
            "label": "%s: %s" % (row.get("source_id"),
                                 str(row.get("outcome") or "")[:60]),
            "source_id": row.get("source_id"), "row_id": row.get("id"),
            "outcome": row.get("outcome"), "comparison": row.get("comparison"),
            "scale": scale, "est": est, "se": se,
            "events": row.get("events"),
            "events_control": row.get("events_control"),
            "n_treatment": row.get("n_treatment"),
            "n_control": row.get("n_control"), "n": row.get("n"),
            "effect": row.get("effect"), "effect_type": row.get("effect_type"),
            "quote": row.get("quote"),
            "quote_start": int(row.get("quote_start") or -1),
            "quote_end": int(row.get("quote_end") or -1),
            "design": row.get("design"), "population": row.get("population"),
            "disputed": int(row.get("disputed") or 0),
            "study_id": row.get("study_id") or "",
            "n_source": row.get("n_source") or "",
            "n_quelle": row.get("n_quelle") or "",
            "abgeleitet": abgeleitet,
            "kopfzeile": "", "kopf_start": -1,
            "gelesener_effekt": gelesen,
            "extraction_kind": row.get("extraction_kind") or "llm",
        }
        if abgeleitet and volltext:
            belege = zwei_mal_zwei_beleg(
                volltext, int(row["events"]), int(row["events_control"]),
                int(row["n_treatment"]), int(row["n_control"]),
                begriffe.get("outcome") or [])
            if belege:
                eintrag["kopfzeile"] = belege[0]["kopf"]
                eintrag["kopf_start"] = belege[0]["kopf_start"]
        if reason:
            eintrag["reason"] = reason
            refused.append(eintrag)
        else:
            usable.append(eintrag)
    return {"usable": usable, "refused": refused, "verworfen": verworfen}


def _als_r(pool_ergebnis: Dict) -> Dict:
    """Gepoolten Fisher-z-Wert nach r zuruecktransformieren (tanh).

    Gerechnet und berichtet wird auf der z-Skala; r ist nur die lesbare
    Fassung. Fehlt ein Wert, bleibt er None (nie 0).
    """
    def r(wert):
        return None if wert is None else math.tanh(float(wert))
    return {"k": pool_ergebnis.get("k"),
            "r": r(pool_ergebnis.get("pooled")),
            "ci_low": r(pool_ergebnis.get("ci_low")),
            "ci_high": r(pool_ergebnis.get("ci_high")),
            "hksj_low": r(pool_ergebnis.get("hksj_low")),
            "hksj_high": r(pool_ergebnis.get("hksj_high")),
            "skala": "Fisher-z, zurueck nach r (tanh)"}


# Grund einer verworfenen Zielzeile, so wie ihn ein Mensch lesen soll.
GRUND_KORRELATION = "Korrelation ohne Fallzahl - nicht poolbar"


def _abstinenz_grund(grund: str, effect_type: str = "",
                     outcome: str = "") -> str:
    """Lesbarer Grund fuer die Oberflaeche; nennt das Outcome der Zeile.

    `keine Ereigniszahlen fuer beide Arme` heisst bei einer Korrelation
    nichts: dort gibt es keine Arme. Der Grund nennt deshalb die Art.
    """
    text = str(grund or "").strip()
    art = str(effect_type or "").strip().lower()
    if art == "r" and text.startswith("keine Ereigniszahlen"):
        text = GRUND_KORRELATION
    benannt = str(outcome or "").strip()
    if benannt and text:
        return "%s (%s)" % (text, benannt[:60])
    return text or benannt[:60]


def _verworfene_als_review(verworfen: List[dict],
                           rows: Optional[List[dict]] = None) -> List[dict]:
    """Verworfene Zielzeilen als Zeile am Plausibilitätsgate, mit Grund.

    Diese Zeilen erreichen `standardize` nicht. Ohne diesen Schritt fehlten
    sie in `refused`, und die Oberflaeche zeigt nur eine leere Liste, obwohl
    der Lauf Werte gelesen hat (Lauf 20261213_203943: 98 Zeilen, 0 sichtbar).
    `herkunft = 'zieltor'` trennt sie von den Zeilen, die das Gate geprueft
    hat; der Bericht zaehlt beide getrennt.
    """
    art_je_id = {str(r.get("id") or ""): r for r in rows or []}
    aus: List[dict] = []
    for e in verworfen or []:
        row = art_je_id.get(str(e.get("id") or "")) or {}
        outcome = str(e.get("outcome") or "")
        aus.append({
            "label": "%s: %s" % (e.get("source_id"), outcome[:60]),
            "source_id": e.get("source_id"), "row_id": e.get("id"),
            "outcome": outcome, "comparison": row.get("comparison"),
            "scale": "", "est": None, "se": None,
            "events": row.get("events"),
            "events_control": row.get("events_control"),
            "n_treatment": row.get("n_treatment"),
            "n_control": row.get("n_control"), "n": row.get("n"),
            "effect": row.get("effect"), "effect_type": row.get("effect_type"),
            "quote": row.get("quote"),
            "quote_start": int(row.get("quote_start") or -1),
            "quote_end": int(row.get("quote_end") or -1),
            "design": row.get("design"), "population": row.get("population"),
            "disputed": int(row.get("disputed") or 0),
            "study_id": row.get("study_id") or "",
            "n_source": row.get("n_source") or "",
            "abgeleitet": False, "kopfzeile": "", "kopf_start": -1,
            "gelesener_effekt": row.get("effect"),
            "extraction_kind": row.get("extraction_kind") or "llm",
            "reason": _abstinenz_grund(e.get("grund") or "",
                                       row.get("effect_type") or "", outcome),
            "herkunft": "zieltor",
        })
    return aus


def _wende_freigaben(usable: List[dict],
                     entscheidungen: Optional[Dict[str, dict]],
                     modus: str = "autonom"):
    """Freigabe je Zeile: autonom alles, hybrid nur ausdruecklich Freigegebenes.

    Eine offene Zeile ist keine Zustimmung. Sie verlaesst den Pool mit Grund
    ("nicht menschlich freigegeben"), damit die Abstinenz sichtbar bleibt.
    """
    usable = [dict(eintrag) for eintrag in (usable or [])]
    for eintrag in usable:
        eintrag["freigabe"] = "automatisch"
    if modus != "hybrid":
        return usable, []
    behalten, abgelehnt = [], []
    for eintrag in usable:
        entschieden = ((entscheidungen or {}).get(
            str(eintrag.get("row_id") or "")) or {})
        art = str(entschieden.get("entscheidung") or review.OFFEN)
        # `human_edited` ist eine Freigabe mit Korrektur: die Zahlen hat der
        # Mensch geaendert, also zaehlt sie wie eine Freigabe.
        if art in (review.FREIGEGEBEN, review.BEARBEITET):
            eintrag["freigabe"] = "mensch"
            behalten.append(eintrag)
            continue
        kopie = dict(eintrag)
        kopie["reason"] = ("menschlich abgelehnt" if art == review.ABGELEHNT
                           else "nicht menschlich freigegeben")
        abgelehnt.append(kopie)
    return behalten, abgelehnt


def _ln_or(zeile: dict) -> Optional[dict]:
    """ln(OR) und Varianz aus der gedruckten 2x2-Tafel (`convert.py`)."""
    if None in (zeile.get("events"), zeile.get("events_control"),
                zeile.get("n_treatment"), zeile.get("n_control")):
        return None
    log_or, var, note = log_or_from_2x2(zeile["events"], zeile["n_treatment"],
                                       zeile["events_control"],
                                       zeile["n_control"])
    if log_or is None or not var:
        return None
    return {"label": zeile["label"], "source_id": zeile["source_id"],
            "est": log_or, "se": math.sqrt(var), "note": note}


_ZITATRAND = " \t\r\n|"


def _zitatrand(db) -> List[dict]:
    """Zitate ohne Span am Rand von `|` und Leerraum befreien (Filter v3).

    Nur der Rand, nie das Innere. Uebernommen wird der Span nur, wenn das
    gekuerzte Zitat (mindestens 12 Zeichen, mit dem gelesenen Effektwert als
    Text) genau einmal zeichengleich im Volltext steht.
    """
    rows = db.get_study_effects() or []
    offen = [r for r in rows
             if int(r.get("quote_start") if r.get("quote_start") is not None
                    else -1) < 0
             and not str(r.get("rejection_reason") or "").strip()
             and str(r.get("quote") or "").strip(_ZITATRAND)
             != str(r.get("quote") or "")]
    gerettet: List[dict] = []
    texte: Dict[str, str] = {}
    for row in offen:
        kurz = str(row.get("quote") or "").strip(_ZITATRAND)
        wert = row.get("effect")
        if len(kurz) < 12 or wert in (None, ""):
            continue
        if not any(f in kurz for f in {str(wert), ("%g" % float(wert)),
                                       ("%g" % float(wert)).replace("0.", ".", 1)}):
            continue
        quelle = str(row.get("source_id") or "")
        if quelle not in texte:
            try:
                st = db.get_source_text_for_source(quelle) or {}
                texte[quelle] = db.read_source_text(st.get("id", "")) or ""
            except AttributeError:
                texte[quelle] = ""
        text = texte[quelle]
        if not text or text.count(kurz) != 1:
            continue
        start = text.index(kurz)
        with db._conn() as conn:
            conn.execute(
                "UPDATE study_effects SET quote = ?, quote_start = ?, "
                "quote_end = ? WHERE id = ?",
                (kurz, start, start + len(kurz), row["id"]))
        gerettet.append({"id": row["id"], "source_id": quelle,
                         "start": start, "zitat": kurz})
    return gerettet


def _quarantaene(db) -> List[dict]:
    """Zeilen mit Wert, aber ohne verifizierten Zitatbeleg, verwerfen.

    `extraction._store` setzt `quote_start = -1`, wenn das Modellzitat nicht
    zeichengleich im Text steht. Die Zeile traegt dann eine Zahl ohne Stelle -
    sie darf nicht poolbar sein. Bisher blieb sie poolbar und
    `validation.run_validation` meldete dafuer einen Release-Blocker
    (`poolable_effect_without_verbatim_quote`), ohne dass der Lauf eine
    Moeglichkeit hatte, die Zeile zu verwerfen. Hier wird der Grund
    eingetragen; der Wert bleibt sichtbar, die Poolbarkeit endet.
    """
    rows = db.get_study_effects() or []
    offen = [r for r in rows
             if int(r.get("quote_start") or -1) < 0
             and not str(r.get("rejection_reason") or "").strip()
             and (r.get("effect") not in (None, "")
                  or r.get("events") is not None)]
    if not offen:
        return []
    with db._conn() as conn:
        for row in offen:
            conn.execute(
                "UPDATE study_effects SET rejection_reason = ? WHERE id = ?",
                ("kein verifizierter Zitatbeleg (Quarantaene der Pipeline)",
                 row["id"]))
    return [{"id": row["id"], "source_id": row.get("source_id"),
             "outcome": row.get("outcome"),
             "grund": "kein verifizierter Zitatbeleg"} for row in offen]


async def _arm_pruefung(llm, pico: Dict[str, str], usable: List[dict],
                        quellen: Dict[str, str], log=print) -> Dict[str, dict]:
    """Ein Modellaufruf: vergleicht jede poolbare Zeile den PICO-Vergleich?

    Das Modellfeld `comparison` ist keine Zusicherung. In einer Studie mit
    drei Armen las der Extraktor im Lauf autonom_e2e_20261210 die
    Ramosetron-Zeile statt der Ondansetron-Zeile - beide Arme sind gedruckt,
    beide haben ein Placebo. Der Aufruf fragt deshalb je Zeile, ob der
    gedruckte Vergleich die Intervention gegen die Vergleichsbedingung
    stellt, und sieht dazu Titel/Abstract der Studie, das Vergleichsfeld und
    das Zitat. Ohne ausdrueckliches `passt: true` faellt die Zeile.

    Scheitert der Aufruf, bleibt keine Zeile im Pool: unsicher heisst
    abstinieren, nicht raten.
    """
    if not usable:
        return {}
    zeilen = [{"id": u.get("row_id"),
               "studie": (quellen.get(u.get("source_id") or "") or "")[:400],
               "vergleich": str(u.get("comparison") or "")[:200],
               "outcome": str(u.get("outcome") or "")[:120],
               "zitat": " ".join(str(u.get("quote") or "").split())[:300]}
              for u in usable]
    messages = [
        {"role": "system", "content": (
            "You check whether a printed result row compares the intervention "
            "of a review against its comparison condition.\n"
            "A trial can print several arms. A row about ANOTHER active agent "
            "does not answer the review question, even when the intervention "
            "also appears in the paper.\n"
            "For every row answer strictly from the given text. When the row "
            "does not show that the intervention arm is compared with the "
            "comparison condition, answer false. Never guess.\n"
            "Answer with ONE JSON object: "
            "{\"entscheidungen\": [{\"id\": ..., \"passt\": true|false, "
            "\"grund\": \"short reason\"}]} - one entry per row.")},
        {"role": "user", "content": (
            "Intervention: %s\nComparison: %s\n\nRows:\n%s"
            % (pico.get("intervention") or "-", pico.get("comparison") or "-",
               json.dumps(zeilen, ensure_ascii=False, indent=1)))},
    ]
    try:
        antwort = await llm.chat_json(messages, temperature=0.0,
                                      max_tokens=1500)
    except Exception as exc:
        log("Armpruefung fehlgeschlagen: %r" % (exc,))
        return {}
    eintraege = []
    if isinstance(antwort, dict):
        for wert in antwort.values():
            if isinstance(wert, list):
                eintraege = wert
                break
        if not eintraege and "id" in antwort:
            eintraege = [antwort]
    elif isinstance(antwort, list):
        eintraege = antwort
    aus: Dict[str, dict] = {}
    for eintrag in eintraege:
        if not isinstance(eintrag, dict):
            continue
        kennung = str(eintrag.get("id") or "")
        if not kennung:
            continue
        passt = eintrag.get("passt")
        if isinstance(passt, str):
            passt = passt.strip().lower() in ("true", "ja", "yes", "1")
        aus[kennung] = {"passt": bool(passt),
                        "grund": str(eintrag.get("grund") or "")[:200]}
    return aus


async def pruefe_zeilen(db, topic: str, begriffe: Dict[str, List[str]],
                        quellen: Optional[Dict[str, str]] = None,
                        llm=None, pico: Optional[Dict[str, str]] = None,
                        korrekturen: Optional[Dict[str, dict]] = None,
                        log=print) -> Dict:
    """Standardisieren und die Arme pruefen - noch ohne Pooling.

    Das ist der Zwischenstand, den ein hybrider Lauf einem Menschen zeigt,
    und zugleich die Vorpruefung, die der autonome Lauf weiterpoolt. Ein
    Aufruf fuer beide Modi: sonst saehe der Mensch andere Zeilen als der
    Pool.

    `korrekturen` traegt menschlich gepruefte Zahlen (`row_id` -> Felder).
    Sie ersetzen die Modellwerte, bevor standardisiert wird; die Span-Pruefung
    der Oberflaeche ist dafuer schon gelaufen.
    """
    std = _standardisierte(db, begriffe, quellen, korrekturen=korrekturen)
    usable, refused = std["usable"], std["refused"]
    armpruefung: Dict = {"ausgefuehrt": False, "entfernt": []}
    if usable and _beobachtend(begriffe):
        # Eine Korrelation hat keine Arme; die Armpruefung fragt nach
        # Intervention und Kontrolle und wuerde jede Zeile verwerfen. Der
        # Vergleich steht hier in der Zeile selbst (`_korrelation_grund`).
        armpruefung["hinweis"] = ("Beobachtungspfad: keine Arme, "
                                  "Armpruefung entfaellt")
    elif usable and llm is not None:
        entscheidungen = await _arm_pruefung(llm, pico or {}, usable, quellen,
                                             log=log)
        armpruefung["ausgefuehrt"] = True
        behalten = []
        for u in usable:
            befund = entscheidungen.get(str(u.get("row_id") or ""))
            if befund and befund.get("passt"):
                behalten.append(u)
                continue
            armpruefung["entfernt"].append({
                "source_id": u.get("source_id"), "row_id": u.get("row_id"),
                "vergleich": u.get("comparison"),
                "grund": (befund or {}).get("grund") or
                         "keine Bestaetigung durch die Armpruefung"})
        usable = behalten
    elif usable:
        armpruefung["hinweis"] = "kein Modell: Armpruefung nicht ausgefuehrt"
    return {"usable": usable, "refused": refused,
            "verworfen": std["verworfen"], "armpruefung": armpruefung}


async def analysiere(db, topic: str, begriffe: Dict[str, List[str]],
                     quellen: Optional[Dict[str, str]] = None,
                     llm=None, pico: Optional[Dict[str, str]] = None,
                     log=print, modus: str = "autonom",
                     entscheidungen: Optional[Dict[str, dict]] = None,
                     vorpruefung: Optional[Dict] = None) -> Dict:
    """Schritt 5a: Standardisierung, Armpruefung, Pooling, Validierung.

    `modus='hybrid'` laesst nur menschlich freigegebene Zeilen in den Pool.
    Eine offene Zeile ist keine Zustimmung: sie wird mit Grund abgelehnt.
    Jede gepoolte Zeile traegt danach `freigabe` (`mensch` oder `automatisch`).
    """
    pruef = vorpruefung or await pruefe_zeilen(
        db, topic, begriffe, quellen, llm=llm, pico=pico, log=log)
    usable, ohne_freigabe = _wende_freigaben(pruef["usable"], entscheidungen,
                                           modus)
    refused = list(pruef["refused"]) + ohne_freigabe
    zieltor = _verworfene_als_review(pruef.get("verworfen") or [],
                                     db.get_study_effects() or [])
    armpruefung = pruef["armpruefung"]
    counts = screening.prisma_counts(db, topic)

    pool_reml = pool(usable, "reml")
    pool_hksj = pool(usable, "hksj")
    loo = leave_one_out(usable)
    egg = egger(usable)
    ln_or = [z for z in (_ln_or(u) for u in usable) if z]
    pool_or = pool(ln_or, "reml") if len(ln_or) >= 2 else None
    pool_or_hksj = pool(ln_or, "hksj") if len(ln_or) >= 2 else None

    pool_r = _als_r(pool_reml) if _beobachtend(begriffe) else None

    tau2 = pool_reml.get("tau2_reml")
    gewichte: Dict[str, float] = {}
    if tau2 is not None and usable:
        roh = [1.0 / (float(u["se"]) ** 2 + tau2) for u in usable]
        summe = sum(roh)
        gewichte = {u["source_id"]: 100.0 * w / summe
                    for u, w in zip(usable, roh)}

    # Die Armzahlen sind gedruckt und stehen im Zitat der Zielzeile, also ist
    # die Herkunft `reported` (mit Belegspan) - keine Ableitung.
    stichproben = []
    for u in usable:
        studien_id = u.get("study_id") or ""
        if not studien_id:
            with db._conn() as conn:
                treffer = conn.execute(
                    "SELECT study_id FROM meta_publications WHERE source_id = ?",
                    (u["source_id"],)).fetchone()
            studien_id = str(treffer[0]) if treffer else ""
        kopf = str(u.get("kopfzeile") or "")
        eintrag = {"source_id": u["source_id"], "study_id": studien_id,
                   "n_treatment": u.get("n_treatment"),
                   "n_control": u.get("n_control")}
        try:
            if not studien_id:
                raise ValueError("keine Studie zur Quelle registriert")
            if u.get("scale") == SCALE_Z and u.get("n"):
                # Korrelation: eine Gesamtfallzahl, keine Arme.
                eintrag["n"] = int(u["n"])
                set_study_sample(
                    db, studien_id, n_total=int(u["n"]),
                    quote=str(u.get("quote") or ""),
                    quote_start=int(u.get("quote_start") or -1),
                    quote_end=int(u.get("quote_end") or -1),
                    n_source="reported")
            elif kopf:
                # Armzahlen in der Kopfzeile, Ereignisse in der Wertzeile:
                # zwei Belege, wie `table_reported` sie verlangt.
                set_study_sample(
                    db, studien_id,
                    n_total=int(u.get("n_treatment") or 0)
                    + int(u.get("n_control") or 0),
                    n_treatment=int(u.get("n_treatment")),
                    n_control=int(u.get("n_control")),
                    quote=str(u.get("quote") or ""),
                    quote_start=int(u.get("quote_start") or -1),
                    quote_end=int(u.get("quote_end") or -1),
                    n_source="table_reported", header_quote=kopf,
                    header_start=int(u.get("kopf_start") or -1),
                    header_end=int(u.get("kopf_start") or -1) + len(kopf))
            else:
                set_study_sample(
                    db, studien_id,
                    n_total=int(u.get("n_treatment") or 0)
                    + int(u.get("n_control") or 0),
                    n_treatment=int(u.get("n_treatment")),
                    n_control=int(u.get("n_control")),
                    quote=str(u.get("quote") or ""),
                    quote_start=int(u.get("quote_start") or -1),
                    quote_end=int(u.get("quote_end") or -1),
                    n_source="reported")
            eintrag["gespeichert"] = True
        except Exception as exc:
            eintrag["gespeichert"] = False
            eintrag["fehler"] = repr(exc)
        stichproben.append(eintrag)

    # Das Gate prueft, was dieser Designpfad poolen kann: die Zeilen, die
    # Zieltor, Armpruefung und Freigabe passiert haben. Vom Zieltor
    # verworfene Zeilen (z. B. beta im Korrelationspfad) warnen nur.
    # Fehlt einer Poolzeile die row_id, bleibt die alte Store-Regel.
    live = [str(u.get("row_id")) for u in usable if u.get("row_id")]
    validierung = validation.run_validation(
        db, live_ids=live if len(live) == len(usable) else None)
    validation.record_validation(db, validierung)

    return {
        "prisma": counts,
        "pool_reml": pool_reml, "pool_hksj": pool_hksj,
        "leave_one_out": loo, "egger": egg,
        "pool_lnor": pool_or, "pool_lnor_hksj": pool_or_hksj,
        "pool_r": pool_r,
        "design": "beobachtung" if _beobachtend(begriffe) else "rct",
        "gewichte": gewichte, "stichproben": stichproben,
        "usable": usable, "refused": refused + zieltor,
        "refused_gate": refused, "refused_zieltor": zieltor,
        "verworfen_ziel": pruef.get("verworfen") or [],
        "validierung": {"status": validierung["status"],
                        "blockers": validierung["blockers"],
                        "warnings": validierung["warnings"],
                        "checks": validierung["checks"]},
        "armpruefung": armpruefung,
        "anzahl_zielzeilen": len(usable) + len(refused),
    }


# -------------------------------------------------------------- R-Gegenrechnung
def _r_umgebung() -> dict:
    """Umgebung fuer Rscript: R-Bin-Pfade **vor** den Systempfaden.

    Ohne die Systempfade findet R seine DLLs nicht und stirbt mit
    `0xC0000005` (Access Violation). Auf Windows steht die Variable mal als
    `PATH`, mal als `Path` in der Umgebung; ein leerer Wert wird deshalb
    durch `os.defpath` ersetzt (belegt im Lauf autonom_e2e_20261210).
    """
    env = dict(os.environ)
    basis = env.get("PATH") or env.get("Path") or os.defpath
    pfad = os.pathsep.join([str(p) for p in RBIN] + [basis])
    env["PATH"] = pfad
    env["Path"] = pfad
    env["R_LIBS_USER"] = str(ROOT / ".r-env" / "lib" / "R" / "library")
    return env


def _r_skript(zeilen: List[dict], or_zeilen: List[dict]) -> str:
    """R-Skript: dieselben yi/vi, `rma(method="REML", test="knha")`."""
    yi = ", ".join("%.12f" % z["est"] for z in zeilen)
    vi = ", ".join("%.12f" % (float(z["se"]) ** 2) for z in zeilen)
    ai = ", ".join(str(int(z["events"])) for z in or_zeilen)
    bi = ", ".join(str(int(z["n_treatment"]) - int(z["events"]))
                   for z in or_zeilen)
    ci = ", ".join(str(int(z["events_control"])) for z in or_zeilen)
    di = ", ".join(str(int(z["n_control"]) - int(z["events_control"]))
                   for z in or_zeilen)
    # Haldane-Anscombe nur bei Nullzelle - sonst rechnet R ohne Korrektur,
    # genau wie `convert.log_or_from_2x2`. Ohne diese Zeile liefert R fuer
    # eine Studie mit 0 Ereignissen `NA` und der Vergleich faellt aus.
    nullzelle = any(
        0 in (int(z["events"]), int(z["n_treatment"]) - int(z["events"]),
              int(z["events_control"]),
              int(z["n_control"]) - int(z["events_control"]))
        for z in or_zeilen)
    add = "0.5" if nullzelle else "0"
    return """suppressPackageStartupMessages(library(metafor))
library(jsonlite)
yi <- c(%s)
vi <- c(%s)
m <- rma(yi = yi, vi = vi, method = "REML", test = "knha")
# Q und I^2 in der Lehrbuch-Definition (Fixed-Effect-Gewichte), weil der
# Harness genau diese Definition speichert. `metafor` meldet QE/I2 auf Basis
# der Random-Effects-Gewichte; beide Werte stehen im Ergebnis.
w <- 1 / vi
mu <- sum(w * yi) / sum(w)
Qfix <- sum(w * (yi - mu)^2)
I2fix <- max(0, (Qfix - (length(yi) - 1)) / Qfix) * 100
# Hartung-Knapp-Sidak ohne metafor-Truncation.
wstar <- 1 / (vi + m$tau2)
sw <- sum(wstar)
yhat <- sum(wstar * yi) / sw
se_hk <- sqrt(sum(wstar * (yi - yhat)^2) / (sw * (length(yi) - 1)))
tc <- qt(0.975, length(yi) - 1)
out <- list(
  k = m$k,
  estimate = as.numeric(m$beta[1]),
  se = as.numeric(m$se),
  ci_lower = as.numeric(m$ci.lb),
  ci_upper = as.numeric(m$ci.ub),
  hksj_low = yhat - tc * se_hk,
  hksj_high = yhat + tc * se_hk,
  hksj_se = se_hk,
  tau2 = as.numeric(m$tau2),
  I2 = as.numeric(m$I2),
  I2_fixed = I2fix,
  Q = Qfix,
  I2_metafor = as.numeric(m$I2),
  QE_metafor = as.numeric(m$QE),
  p_Q = as.numeric(m$QEp),
  method = m$method,
  test = m$test,
  version = as.character(packageVersion("metafor"))
)
if (length(ai <- c(%s)) >= 2) {
      es <- escalc(measure = "OR", ai = c(%s), bi = c(%s),
               ci = c(%s), di = c(%s), add = %s)
  mo <- rma(yi = es$yi, vi = es$vi, method = "REML", test = "knha")
  out$lnor_k <- mo$k
  out$lnor_estimate <- as.numeric(mo$beta[1])
  out$lnor_se <- as.numeric(mo$se)
  out$lnor_ci_lower <- as.numeric(mo$ci.lb)
  out$lnor_ci_upper <- as.numeric(mo$ci.ub)
  out$lnor_tau2 <- as.numeric(mo$tau2)
  out$lnor_I2 <- as.numeric(mo$I2)
  out$lnor_Q <- as.numeric(mo$QE)
  w2 <- 1 / es$vi
  mu2 <- sum(w2 * es$yi) / sum(w2)
  Q2 <- sum(w2 * (es$yi - mu2)^2)
  out$lnor_I2_fixed <- max(0, (Q2 - (mo$k - 1)) / Q2) * 100
  ws2 <- 1 / (es$vi + mo$tau2)
  sw2 <- sum(ws2)
  yh2 <- sum(ws2 * es$yi) / sw2
  se2 <- sqrt(sum(ws2 * (es$yi - yh2)^2) / (sw2 * (mo$k - 1)))
  tc2 <- qt(0.975, mo$k - 1)
  out$lnor_hksj_low <- yh2 - tc2 * se2
  out$lnor_hksj_high <- yh2 + tc2 * se2
}
cat(toJSON(out, auto_unbox = TRUE, digits = 12))
""" % (yi, vi, ai, ai, bi, ci, di, add)


def rechnung_in_r(berichte: Path, daten: Dict) -> Dict:
    """Unabhaengige Gegenrechnung: dieselben yi/vi durch R `metafor`.

    Fehlt Rscript oder `metafor`, ist das ein Befund im Bericht - der Lauf
    bricht nicht ab, und die Abweichung bleibt `None` (nie 0).
    """
    usable = daten.get("usable") or []
    if len(usable) < 2:
        return {"max_abweichung": None,
                "hinweis": "weniger als zwei poolbare Zeilen"}
    # Absolute Pfade: Rscript.exe stirbt auf Windows mit `0xC0000005`, wenn das
    # Arbeitsverzeichnis relativ ist (belegt im Lauf autonom_e2e_20261210:
    # derselbe Aufruf mit `Path.resolve()` liefert das Ergebnis).
    berichte = Path(berichte).resolve()
    if not Path(RSCRIPT).exists():
        return {"max_abweichung": None,
                "hinweis": "Rscript nicht gefunden (%s)" % RSCRIPT}
    or_zeilen = [u for u in usable
                 if None not in (u.get("events"), u.get("events_control"),
                                 u.get("n_treatment"), u.get("n_control"))]
    skript = berichte / "metafor_check.R"
    skript.write_text(_r_skript(usable, or_zeilen), encoding="utf-8")
    with (berichte / "metafor_eingabe.csv").open("w", newline="",
                                                encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["source_id", "yi_g", "vi_g", "events_t", "n_t",
                         "events_c", "n_c"])
        for u in usable:
            writer.writerow([u["source_id"], u["est"], float(u["se"]) ** 2,
                             u.get("events"), u.get("n_treatment"),
                             u.get("events_control"), u.get("n_control")])
    try:
        lauf = subprocess.run([str(RSCRIPT), str(skript)], cwd=str(berichte),
                              env=_r_umgebung(), capture_output=True,
                              text=True, timeout=300)
    except Exception as exc:
        return {"max_abweichung": None, "hinweis": "R-Aufruf: %r" % (exc,)}
    if lauf.returncode != 0:
        return {"max_abweichung": None,
                "hinweis": "R Exit %d: %s" % (lauf.returncode,
                                              (lauf.stderr or "")[-300:])}
    try:
        r = json.loads(lauf.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError) as exc:
        return {"max_abweichung": None, "hinweis": "R-Ausgabe: %r" % (exc,)}

    def abw(a, b):
        # R meldet fuer nicht berechenbare Felder `NA`, `NaN` oder `Inf` -
        # als JSON-Zeichenkette. Das ist kein Wert, sondern ein fehlender
        # Wert: die Abweichung bleibt None, der Lauf bricht nicht ab.
        zahlen = []
        for wert in (a, b):
            if wert is None:
                return None
            try:
                zahl = float(wert)
            except (TypeError, ValueError):
                return None
            if not math.isfinite(zahl):
                return None
            zahlen.append(zahl)
        return abs(zahlen[0] - zahlen[1])

    reml = daten.get("pool_reml") or {}
    lnor = daten.get("pool_lnor") or {}
    abweichungen = {
        "estimate": abw(r.get("estimate"), reml.get("pooled")),
        "ci_lower": abw(r.get("hksj_low"), reml.get("hksj_low")),
        "ci_upper": abw(r.get("hksj_high"), reml.get("hksj_high")),
        "tau2": abw(r.get("tau2"), reml.get("tau2_reml")),
        "I2": abw(r.get("I2_fixed"), reml.get("i2")),
        "Q": abw(r.get("Q"), reml.get("q")),
    }
    if lnor:
        abweichungen["lnor_estimate"] = abw(r.get("lnor_estimate"),
                                            lnor.get("pooled"))
        abweichungen["lnor_ci_lower"] = abw(r.get("lnor_hksj_low"),
                                            lnor.get("hksj_low"))
        abweichungen["lnor_ci_upper"] = abw(r.get("lnor_hksj_high"),
                                            lnor.get("hksj_high"))
        abweichungen["lnor_tau2"] = abw(r.get("lnor_tau2"),
                                        lnor.get("tau2_reml"))
    werte = [v for v in abweichungen.values() if v is not None]
    groesste = max(werte) if werte else None
    ergebnis = {"r": r, "abweichungen": abweichungen,
                "max_abweichung": groesste, "hinweis": ""}
    _write(berichte, "metafor_abgleich.json", ergebnis)

    zeilen = [
        "# Schritt 5b: unabhaengige Gegenrechnung in R `metafor`", "",
        "R %s (`rma`, `method=\"REML\"`, `test=\"knha\"`). Eingabe ist "
        "`metafor_eingabe.csv`: genau die yi/vi-Werte, die der Harness "
        "gepoolt hat, plus %s." % (
            r.get("version", "?"),
            "die gedruckten Korrelationen r mit Fallzahl n"
            if daten.get("design") == "beobachtung"
            else "die gedruckten 2x2-Zellen"),
        "", "| Kennzahl | R `metafor` | Harness | Abweichung |",
        "|---|---|---|---|",
        "| k | %s | %s | - |" % (r.get("k"), reml.get("k")),
        "| g (REML) | %s | %s | %s |" % (
            _num(r.get("estimate"), 10), _num(reml.get("pooled"), 10),
            "%.2e" % abweichungen["estimate"]
            if abweichungen.get("estimate") is not None else "-"),
        "| 95 %%-KI unten (HKSJ) | %s | %s | %s |" % (
            _num(r.get("hksj_low"), 10), _num(reml.get("hksj_low"), 10),
            "%.2e" % abweichungen["ci_lower"]
            if abweichungen.get("ci_lower") is not None else "-"),
        "| 95 %%-KI oben (HKSJ) | %s | %s | %s |" % (
            _num(r.get("hksj_high"), 10), _num(reml.get("hksj_high"), 10),
            "%.2e" % abweichungen["ci_upper"]
            if abweichungen.get("ci_upper") is not None else "-"),
        "| tau^2 | %s | %s | %s |" % (
            _num(r.get("tau2"), 10), _num(reml.get("tau2_reml"), 10),
            "%.2e" % abweichungen["tau2"]
            if abweichungen.get("tau2") is not None else "-"),
        "| I^2 (%%) (Fixed-Effect-Gewichte) | %s | %s | %s |" % (
            _num(r.get("I2_fixed"), 8), _num(reml.get("i2"), 8),
            "%.2e" % abweichungen["I2"]
            if abweichungen.get("I2") is not None else "-"),
        "| Q (Lehrbuch, Fixed-Effect-Gewichte) | %s | %s | %s |" % (
            _num(r.get("Q"), 10), _num(reml.get("q"), 10),
            "%.2e" % abweichungen["Q"]
            if abweichungen.get("Q") is not None else "-"),
        "| I^2 (%%) nach `metafor` (RE-Gewichte) | %s | nicht verglichen "
        "(andere Definition) | - |" % _num(r.get("I2"), 8),
    ]
    if r.get("lnor_estimate") is not None and lnor:
        zeilen += [
            "| ln(OR) (REML) | %s | %s | %s |" % (
                _num(r.get("lnor_estimate"), 10), _num(lnor.get("pooled"), 10),
                "%.2e" % abweichungen["lnor_estimate"]
                if abweichungen.get("lnor_estimate") is not None else "-"),
            "| ln(OR) KI unten (HKSJ) | %s | %s | %s |" % (
                _num(r.get("lnor_hksj_low"), 10), _num(lnor.get("hksj_low"), 10),
                "%.2e" % abweichungen["lnor_ci_lower"]
                if abweichungen.get("lnor_ci_lower") is not None else "-"),
            "| ln(OR) KI oben (HKSJ) | %s | %s | %s |" % (
                _num(r.get("lnor_hksj_high"), 10),
                _num(lnor.get("hksj_high"), 10),
                "%.2e" % abweichungen["lnor_ci_upper"]
                if abweichungen.get("lnor_ci_upper") is not None else "-"),
        ]
    if groesste is None:
        zeilen += ["", "**Keine Abweichung berechenbar** (siehe Hinweis)."]
    elif groesste < 1e-5:
        zeilen += ["", "**Groesste Abweichung: %.2e** (Ziel: < 1e-5)."
                   % groesste]
    else:
        zeilen += ["", "**Groesste Abweichung: %.2e** (ueber dem Ziel 1e-5)."
                   % groesste]
    _write(berichte, "05_metafor_abgleich.md", "\n".join(zeilen) + "\n")
    return ergebnis


# ------------------------------------------------------------------ Ablauf
def _kandidaten_bericht(kandidat: dict, status: str, grund: str) -> dict:
    return {**kandidat, "vorpruefung": status, "vorpruefung_grund": grund,
            "zeichen": 0, "volltext": False, "fehler": ""}


async def run_autonomous_meta_analysis(
        forschungsfrage: str, pico: Dict[str, str],
        arbeitsverzeichnis, max_studien: int = 8,
        mit_modell: bool = True, mit_r: bool = True,
        modus: str = "autonom", review_port: int = 8765,
        llm=None, log=print, suchstrategie: Optional[dict] = None,
        live=None) -> Dict:
    """Vollstaendige Metaanalyse, autonom oder mit menschlicher Pruefung.

    `pico` traegt die vier PICO-Felder; alles Weitere (zwei Suchabfragen,
    Screening, Gatekeeper, Lesung, Pool, Manuskript) folgt aus ihnen und
    aus dem Text.

    `suchstrategie` bindet die Suchabfragen: kommt die im Studio gepruefte
    Fassung (`query_eng`, `query_weit`, `rct_filter`), wird genau diese
    gesendet und kein Modell mehr gefragt. Sonst erfindet das Modell die
    Abfrage neu und die Trefferzahl aus der Vorschau gilt nicht mehr
    (Lauf 20261214_101944: 61 in der Vorschau, 0 im Lauf).

    `modus='autonom'` laeuft bis `metaanalyse_volltext.md` durch.
    `modus='hybrid'` haelt nach Extraktion, Vergleichs-Gate und
    Span-Pruefung an (`status = awaiting_human_review`), startet die
    Oberflaeche auf `127.0.0.1:review_port` und poolt erst nach
    'Freigeben & Poolen'.
    Rueckgabe: Kurzbericht des Laufs (Zaehlungen, Pool, Status, Dateien).
    """
    if modus not in ("autonom", "hybrid"):
        raise ValueError("unbekannter Modus '%s'" % modus)

    verzeichnis = Path(arbeitsverzeichnis)
    berichte = verzeichnis / "berichte"
    volltexte = verzeichnis / "fulltext"
    berichte.mkdir(parents=True, exist_ok=True)
    volltexte.mkdir(parents=True, exist_ok=True)
    db = Database(str(verzeichnis / "lauf.db"))
    ensure_study_schema(db)
    begriffe = literature.pico_begriffe(pico)
    topic = forschungsfrage or "(ohne Forschungsfrage)"
    review.init(db)
    review.setze_status(db, topic, review.STATUS_LAEUFT,
                        "Modus %s, hoechstens %d Studien einschliessen"
                        % (modus, int(max_studien)))
    if live is not None:
        try:
            live.setze_auftrag(thema=topic, pico=pico)
            live.phase("Suche und Screening",
                       "Suchabfrage und Screening (Titel/Abstract)")
        except Exception:
            pass

    if mit_modell and llm is None:
        from ..llm.engine import LLMEngine

        LLMEngine.set_phase("autonom-e2e")
        llm = LLMEngine()

    # Zweisprachige PICO-Woerter: die Pruefung der Zielzeilen darf nicht an
    # der Sprache scheitern. Ein Modellaufruf je Lauf, danach der Cache.
    begriffe = await literature.zweisprachige_begriffe(
        pico, llm, verzeichnis / literature.UEBERSETZUNG_CACHE)
    # Design der Frage (Studio-Strategie): `beobachtung` schaltet den
    # Korrelationspfad ein - Protokoll, Gatekeeper, Zieltor und Pool.
    design = str((suchstrategie or {}).get("design") or "rct")
    begriffe = mit_design(begriffe, design)
    if KONSTRUKT_PHRASEN_AKTIV and design == "beobachtung":
        begriffe.update(konstrukt_phrasen(pico, suchstrategie))
    # Filter v3, Regel 3: die Begriffe des Laufs festhalten (Nachstellung).
    _write(berichte, "begriffe.json", begriffe)

    # 1. Zwei Suchabfragen und Suche --------------------------------------
    # Mit `suchstrategie` gilt die gepruefte Fassung; ohne sie schreibt das
    # Modell je eine Abfrage fuer PICO-Worte und Synonyme.
    plan = _suchplan_aus_strategie(suchstrategie) if suchstrategie else None
    if plan and plan["query"]:
        suchstring = {"query": plan["query"], "quelle": "projekt",
                      "hinweis": plan["hinweis"]}
        zweitstring = ({"query": plan["zweit"], "quelle": "projekt",
                        "hinweis": "zweite Stufe derselben Strategie"}
                       if plan["zweit"] else
                       {"query": "", "quelle": "keine",
                        "hinweis": "die gepruefte Strategie hat keine zweite "
                                   "Abfrage"})
        log("Suchabfrage aus dem Projekt (%s): %s"
            % (plan["quelle"], plan["query"]))
        if plan["entfernt"]:
            log("RCT-Filter aus der Abfrage entfernt: design=%s"
                % (plan.get("design") or "-"))
    else:
        suchstring = await literature.baue_suchstring(llm, forschungsfrage, pico)
        # Zweite Abfrage ueber Synonyme (Wirkstoffklasse, INN, Handelsname,
        # Abkuerzungen) und Zusammenfuehrung per PMCID/DOI. Ohne Modell oder
        # ohne brauchbare Antwort bleibt es bei der Primaerabfrage; das steht
        # dann als Hinweis im Suchbericht, statt mit einer erfundenen Abfrage
        # zu taeuschen.
        zweitstring = await literature.baue_synonym_suchstring(
            llm, forschungsfrage, pico)
    query = suchstring.get("query") or ""
    suchergebnis = literature.suche(query)
    zweit_ergebnis = (literature.suche(zweitstring["query"])
                      if zweitstring.get("query") else
                      {"query": "", "kandidaten": [], "treffer_gesamt": 0,
                       "datenbank": "", "abgerufen": "",
                       "hinweis": zweitstring.get("hinweis") or ""})
    gesamt = literature.suche_zweistufig(suchergebnis, zweit_ergebnis)
    kandidaten = gesamt.get("kandidaten") or []
    protokoll = _protokoll_text(forschungsfrage, pico, query,
                                design=design)
    # Das Protokoll liegt im Lauf-Verzeichnis (`berichte/00_protokoll.md`) und
    # wird vor der ersten Zahl geschrieben. `screening.protocol_path` legt es
    # dagegen neben der Datenbank in einem `data/reviews`-Baum ab; in einem
    # isolierten Lauf entstuende dort ein zweiter Pfadbaum, den kein Bericht
    # liest. Die Einfrier-Regel bleibt: geschrieben wird nur, was fehlt.
    protokoll_pfad = berichte / "00_protokoll.md"
    if not protokoll_pfad.exists() or not protokoll_pfad.read_text(
            encoding="utf-8").strip():
        _write(berichte, "00_protokoll.md",
               "# Protokoll (vor der ersten Zahl)\n\n" + protokoll)
    _write(berichte, "01_suche.md", "\n".join([
        "# Schritt 1: Suchstring und Kandidatenliste", "",
        "**Datenbank:** %s" % gesamt.get("datenbank", ""),
        "", "## Primaerabfrage (PICO-Worte)", "",
        "**Quelle:** %s%s" % (
            suchstring.get("quelle"),
            (" (%s)" % suchstring.get("hinweis")
             if suchstring.get("hinweis") else "")),
        "", "```", query or "-", "```", "",
        "## Zweitabfrage (Synonyme, Wirkstoffklasse)", "",
        "**Quelle:** %s%s" % (
            zweitstring.get("quelle"),
            (" (%s)" % zweitstring.get("hinweis")
             if zweitstring.get("hinweis") else "")),
        "", "```", zweitstring.get("query") or "(keine zweite Abfrage)",
        "```", "",
        "## Fluss (PRISMA)", "",
        "| Stufe | Treffer |", "|---|---|",
        "| Primaerabfrage (Europe PMC) | %s |" % gesamt["q1"]["treffer_gesamt"],
        "| Zweitabfrage (Europe PMC) | %s |" % gesamt["q2"]["treffer_gesamt"],
        "| Treffer zusammen | %s |" % gesamt.get("treffer_gesamt"),
        "| davon dieselbe Publikation (PMCID/DOI) | %s |"
        % gesamt.get("ueberschneidung"),
        "| **nach Deduplizierung** | **%s** |" % gesamt.get("nach_deduplizierung"),
        "| exportiert und gescreent | %d |" % len(kandidaten),
        "",
        "- Abrufzeitpunkt: %s" % (gesamt.get("abgerufen") or "-"),
        "- Datensaetze je Abfrage: %d aus der Primaerabfrage, %d aus der "
        "Zweitabfrage (eine Publikation kann in beiden stehen)."
        % (gesamt["q1"]["uebernommen"], gesamt["q2"]["uebernommen"]),
        "", "| # | PMCID | Jahr | Herkunft | Titel |", "|---|---|---|---|---|",
    ] + ["| %d | %s | %s | %s | %s |" % (i, k.get("pmcid") or "-",
                                         k.get("year") or "-",
                                         k.get("herkunft") or "-",
                                         (k.get("title") or "")[:110].replace("|", "/"))
       for i, k in enumerate(kandidaten, 1)]) + "\n")

    # 2. Screening (deterministisch) --------------------------------------
    geprueft = []
    for kandidat in kandidaten:
        status, grund = literature.screening_regel(kandidat, begriffe)
        geprueft.append(_kandidaten_bericht(kandidat, status, grund))
        source_id = ("pmc:%s" % kandidat["pmcid"] if kandidat.get("pmcid")
                     else "epmc:%s" % (kandidat.get("pmid")
                                       or kandidat.get("doi") or gen_id()))
        _speichere_quelle(db, source_id,
                          kandidat.get("title") or "(ohne Titel)",
                          ("https://doi.org/%s" % kandidat["doi"]
                           if kandidat.get("doi") else ""))
        screening.record_decision(
            db, topic, source_id,
            (screening.DECISION_INCLUDE if status == "pruefen"
             else screening.DECISION_EXCLUDE),
            grund or "Titel/Abstract passen zur PICO",
            decided_by="pico-terme")

    # Quellentext je Quelle: die Vergleichspruefung liest Titel und Abstract,
    # nicht das Modellfeld `comparison`.
    quellen = {("pmc:%s" % e["pmcid"]): " ".join([e.get("title") or "",
                                                   e.get("abstract") or ""])
               for e in geprueft if e.get("pmcid")}

    # 3. Volltexte und Gatekeeper ----------------------------------------
    # Die Volltexte laufen parallel (Europe PMC antwortet langsam); ausgewertet
    # wird danach in diesem Thread, damit keine Datenbankschreibvorgaenge
    # gleichzeitig laufen.
    beobachtend = _beobachtend(begriffe)
    zu_laden = [e for e in geprueft if e["vorpruefung"] == "pruefen"]
    # Volltexte frueherer Laeufe desselben Projekts zuerst (gleicher Artikel,
    # kein Abruf); danach Abruf mit Nachlauf fuer Fehlschlaege.
    fremde_caches = sorted(p for p in verzeichnis.parent.glob("*/fulltext")
                           if p.resolve() != volltexte.resolve())
    log("Volltexte: %d zu laden" % len(zu_laden))
    if live is not None:
        try:
            live.starte_holen([{"pmcid": e.get("pmcid") or "",
                                "titel": e.get("title") or "",
                                "jahr": e.get("year")} for e in zu_laden])
        except Exception:
            pass
    hole_kwargs = {}
    if live is not None:
        def _volltext_gemeldet(pmcid: str, ergebnis: dict) -> None:
            daten = ergebnis or {}
            live.volltext_geholt(
                pmcid, not daten.get("fehler"),
                grund=str(daten.get("fehler") or ""),
                aus_cache=bool(daten.get("aus_cache")))
        hole_kwargs["fortschritt"] = _volltext_gemeldet
    geholt_alle = literature.hole_volltexte(
        [e.get("pmcid") or "" for e in zu_laden], volltexte,
        cache_ordner=fremde_caches, log=log, **hole_kwargs)
    herkunft = {}
    for g in geholt_alle.values():
        k = ("nachlauf" if g.get("nachlauf") and not g.get("fehler")
             else g.get("herkunft") or ("fehler" if g.get("fehler") else "abruf"))
        herkunft[k] = herkunft.get(k, 0) + 1
    log("Volltexte: %s" % ", ".join("%s %d" % kv for kv in sorted(herkunft.items())))
    for eintrag in zu_laden:
        geholt = geholt_alle.get(eintrag.get("pmcid") or "") or {
            "fehler": "kein Abrufergebnis"}
        if geholt.get("fehler"):
            eintrag["vorpruefung"] = "kein_volltext"
            eintrag["vorpruefung_grund"] = "Volltext: %s" % geholt["fehler"]
            continue
        text = _normalisiere(geholt["text"])
        abschnitte = _abschnitte(text)
        fenster = ergebnisfenster(text, abschnitte)
        fenster_text = fenster.get("text") or ""
        if not fenster_text:
            fenster_text, start, fallback = text, 0, \
                "kein Ergebnisfenster: ganzes Dokument gelesen"
        else:
            start = int(fenster.get("start") or 0)
            fallback = fenster.get("fallback") or ""
        if beobachtend:
            # Beobachtungspfad: gesucht wird eine gedruckte Korrelation
            # (`r = .30`), keine `Ereignisse/N`-Paare.
            treffer = gedruckte_korrelationen(fenster_text,
                                              begriffe.get("outcome") or [])
        else:
            treffer = gedruckte_2x2(fenster_text, begriffe.get("outcome") or [])
        for t in treffer:
            t["start"] = start + t.pop("start", 0)
            t["quote_start"], t["quote_end"] = t["start"], \
                t["start"] + len(t["quote"])
        if not treffer:
            # Zweiter, engerer Durchgang: nur `a/N`-Paare. Eine Zahlenzeile
            # ohne Kopf waere im Fliesstext nicht belegbar.
            treffer = (gedruckte_korrelationen(text,
                                               begriffe.get("outcome") or [])
                       if beobachtend else
                       gedruckte_2x2(text, begriffe.get("outcome") or [],
                                     nur_paare=True))
            fallback = ((fallback + "; ") if fallback else "") + \
                "Treffer ausserhalb des Ergebnisfensters"
        treffer.sort(key=lambda t: not t.get("direkt"))
        relevanz = (_relevanz(eintrag, treffer, begriffe) if beobachtend
                    else None)
        eintrag.update({
            "zeichen": len(text), "volltext": True,
            "anzahl_treffer": len(treffer),
            "anzahl_paare": sum(1 for t in treffer
                                if t.get("art") == "paar"),
            "treffer": treffer[:3],
            "fenster_zeichen": len(fenster_text), "fallback": fallback,
            "geeignet": bool(treffer) and not (relevanz or {}).get(
                "grund"),
            "relevanz": relevanz,
            "befund": ((("Korrelationen gedruckt" if beobachtend
                         else "2x2-Zahlen gedruckt") if treffer
                        else ("keine Korrelation im Ergebnisfenster"
                              if beobachtend else
                              "keine 2x2-Zahlen im Ergebnisfenster"))),
            "abschnitte": len(abschnitte),
        })
        if (relevanz or {}).get("grund"):
            eintrag["befund"] = relevanz["grund"]

    geeignet = [e for e in geprueft if e.get("geeignet")]
    # Auswahl in fester Reihenfolge: gedruckte `Ereignisse/N`-Paare zuerst
    # (nur die sind eine 2x2-Zeile), dann alle Treffer, dann Jahr. Zaehlwerte
    # im Fliesstext sind keine Tabelle und sollen die Auswahl nicht tragen.
    # Kein Wert und kein Modell entscheidet ueber die Auswahl.
    if beobachtend:
        # Relevanz statt Trefferzahl: 31 r-Zeilen ueber Bildungspolitik je
        # Bundesland (PMC10850557) standen sonst vor jeder IQ-Studie.
        geeignet.sort(key=_rang_beobachtung)
    else:
        geeignet.sort(key=lambda e: (-int(e.get("anzahl_paare") or 0),
                                     -int(e.get("anzahl_treffer") or 0),
                                     -int(e.get("year") or 0),
                                     e.get("pmcid") or ""))
    gewaehlt = geeignet[:max(1, int(max_studien))]
    for eintrag in geprueft:
        eintrag["eingeschlossen"] = any(eintrag.get("pmcid") == g.get("pmcid")
                                        for g in gewaehlt)
    _write(berichte, "02_volltexte.md", "\n".join([
        "# Schritt 2: Volltexte und Vorpruefung", "",
        "Die Vorpruefung ist deterministisch: nur Datensaetze mit freiem "
        "Volltext, Interventions- und Outcome-Wort im Titel/Abstract werden "
        "geladen.", "",
        "Quelle ist Europe PMC; bei dessen Ausfall von NCBI (PubMed Central) "
        "geladen: %s" % (", ".join(sorted(
            k for k, g in geholt_alle.items()
            if g.get("herkunft") == "ncbi")) or "keine"), "",
        "| PMCID | Jahr | Zeichen | Volltext | Vorpruefung |",
        "|---|---|---|---|---|",
    ] + ["| %s | %s | %d | %s | %s |" % (
        e.get("pmcid") or "-", e.get("year") or "-", int(e.get("zeichen") or 0),
        "ja" if e.get("volltext") else "nein",
        (e.get("vorpruefung_grund") or e.get("vorpruefung") or "")[:80])
        for e in geprueft]) + "\n")
    _write(berichte, "03_gatekeeper.md", "\n".join([
        ("# Schritt 3: Gatekeeper (Korrelation r gedruckt?)" if beobachtend
         else "# Schritt 3: Gatekeeper (2x2-Zahlen gedruckt?)"), "",
        "Geprueft wird deterministisch im gespeicherten Volltext, im "
        "Ergebnisfenster aus `reading.ergebnisfenster`: steht dort eine Zeile "
        + ("mit einer gedruckten Korrelation (`r = .30`)? " if beobachtend
           else "mit zwei `Ereignisse/N`-Paaren? ")
        + "Die Pruefung zeigt nur Anwesenheit; "
        + ("die Zuordnung Konstrukt/Zahl" if beobachtend
           else "die Zuordnung Arm/Zahl")
        + " macht die Doppellektuere, ihr Zitat prueft "
        "`validation.py`.", "",
    ] + _gatekeeper_tabelle(geprueft, beobachtend)) + "\n")

    # 4. Doppellektuere mit Span-Pruefung --------------------------------
    bericht_lesung = []
    retries: List[dict] = []
    if llm is not None and gewaehlt:
        from ..llm.engine import LLMEngine

        klasse = _extractor_klasse()
        log("Doppellektuere: %d Studien zu lesen" % len(gewaehlt))
        llm_lesen = llm
        if live is not None:
            try:
                from .agent_live import LiveLLM

                live.starte_lesen([{"pmcid": k.get("pmcid") or "",
                                    "titel": k.get("title") or "",
                                    "jahr": k.get("year")} for k in gewaehlt])
                llm_lesen = LiveLLM(llm, live)
            except Exception:
                llm_lesen = llm
        for kandidat in gewaehlt:
            pmcid = kandidat["pmcid"]
            text_id, source_id, text, abschnitte, lese, herkunft = \
                _vorbereiten(db, kandidat, volltexte, begriffe)
            if live is not None:
                # Lage des Lesefensters im Volltext, damit das Agent-Fenster
                # zeigt, welcher Teil gelesen wurde. Nur bei eindeutigem
                # zusammenhaengendem Vorkommen; sonst bleibt es offen.
                lese_start = lese_ende = -1
                if lese:
                    stelle = text.find(lese)
                    if stelle >= 0 and text.find(lese, stelle + 1) < 0:
                        lese_start = stelle
                        lese_ende = stelle + len(lese)
                try:
                    live.oeffne_studie(pmcid, text_id,
                                       titel=kandidat.get("title") or "",
                                       jahr=kandidat.get("year"),
                                       zeichen=len(text), lesezeichen=len(lese),
                                       leseherkunft=herkunft,
                                       lese_start=lese_start,
                                       lese_ende=lese_ende)
                except Exception:
                    pass
            studien_id = "STUDY-%s" % pmcid
            register_study(db, studien_id,
                           first_publication_doi=kandidat.get("doi") or "",
                           design=("observational study"
                                   if _beobachtend(begriffe)
                                   else "randomized controlled trial"))
            register_publication(db, "PUB-%s" % pmcid,
                                 doi=kandidat.get("doi") or "",
                                 pmid=kandidat.get("pmid") or "",
                                 title=kandidat.get("title") or "",
                                 year=kandidat.get("year") or 0,
                                 journal=kandidat.get("journal") or "",
                                 source_id=source_id)
            link_publication_to_study(
                db, "PUB-%s" % pmcid, studien_id,
                "PMCID %s ist die einzige Publikation dieser Studie im Korpus"
                % pmcid)
            aufrufe = 0
            fehler = ""
            for versuch in (1, 2):
                vorher = LLMEngine.get_stats()["total_calls"]
                leser = klasse(llm_lesen, db, double_pass=True)
                try:
                    await leser.extract(source_id, lese, topic=topic,
                                        sections=abschnitte,
                                        source_text_id=text_id)
                except Exception as exc:
                    fehler = repr(exc)
                fehler = fehler or leser.last_failure
                aufrufe += LLMEngine.get_stats()["total_calls"] - vorher
                if not fehler:
                    break
                if versuch == 1:
                    # Ein Wiederholungsversuch nur bei einem Lesefehler des
                    # Modells (z. B. `json_parse_failed`) - nie bei 0 Zeilen.
                    retries.append({"pmcid": pmcid, "grund": fehler})
                    log("%s: Wiederholung nach %s" % (pmcid, fehler))
                    fehler = ""
            zeilen = db.get_study_effects(source_id=source_id) or []
            if live is not None:
                try:
                    live.schliesse_studie(pmcid, zeilen, aufrufe=aufrufe,
                                          fehler=fehler)
                except Exception:
                    pass
            bericht_lesung.append({
                "pmcid": pmcid, "doi": kandidat.get("doi") or "",
                "jahr": kandidat.get("year"), "titel": kandidat.get("title"),
                "source_id": source_id, "zeichen": len(text),
                "lesezeichen": len(lese), "leseherkunft": herkunft,
                "modellaufrufe": aufrufe, "zeilen": len(zeilen),
                "fehlschlag": fehler})
            log("%s: %d Zeilen (%d Aufrufe) %s"
                % (pmcid, len(zeilen), aufrufe, fehler))
        stats = LLMEngine.get_stats()
    else:
        stats = {"total_calls": 0, "total_tokens": 0, "errors": 0}
        if gewaehlt and llm is None:
            log("ohne Modell: keine Lesung, nur Gatekeeper")
    _write(berichte, "04_extraktion.md", "\n".join([
        "# Schritt 4: Doppellektuere und Zitat-Span-Pruefung", "",
        "Jede Studie wird zweimal unabhaengig gelesen. Jede Zeile traegt das "
        "woertliche Zitat; `validation.run_validation` prueft den "
        "Zeichenbereich erneut (`fulltext[start:end] == quote`).", "",
        "| PMCID | Zeilen | Modellaufrufe | Fehlschlag |", "|---|---|---|---|",
    ] + ["| %s | %d | %d | %s |" % (
        e["pmcid"], e["zeilen"], e["modellaufrufe"],
        e.get("fehlschlag") or "-") for e in bericht_lesung]
        + (["", "Wiederholungen: " + "; ".join(
            "%s (%s)" % (r["pmcid"], r["grund"]) for r in retries)]
           if retries else [])) + "\n")

    # 5. Zwischenstand (hybrid) oder direkt zum Manuskript (autonom) ------
    zitatrand = _zitatrand(db)
    if zitatrand:
        log("Zitatrand: %d Zeilen mit Span nach Randkuerzung" % len(zitatrand))
    quarantaene = _quarantaene(db)
    if quarantaene:
        with (berichte / "04_extraktion.md").open("a", encoding="utf-8") as f:
            f.write("\n## Quarantaene: Wert ohne verifizierten Zitatbeleg\n\n"
                    "%d Zeilen tragen eine Zahl, deren Zitat nicht "
                    "zeichengleich im Text steht. Sie bleiben sichtbar und "
                    "werden nicht gepoolt.\n\n" % len(quarantaene))
            for eintrag in quarantaene:
                f.write("- `%s` %s: %s\n" % (eintrag["id"],
                                            eintrag.get("source_id"),
                                            eintrag.get("outcome")))
    # Armpruefung genau einmal: der Mensch sieht dasselbe Ergebnis, das
    # spaeter in den Pool geht.
    if live is not None:
        try:
            live.phase("Gate und Validierung",
                       "Zitate, Arme und Zielzeilen werden geprüft")
        except Exception:
            pass
    vorpruefung = await pruefe_zeilen(db, topic, begriffe, quellen, llm=llm,
                                      pico=pico, log=log)
    gemeinsam = {"topic": topic, "forschungsfrage": forschungsfrage,
                 "pico": pico, "query": query, "suchstring": suchstring,
                 "suchergebnis": gesamt, "geprueft": geprueft,
                 "gewaehlt": gewaehlt, "geeignet": geeignet,
                 "kandidaten": kandidaten, "begriffe": begriffe,
                 "quellen": quellen, "stats": stats, "retries": retries,
                 "protokoll": protokoll, "quarantaene": quarantaene}
    if modus == "autonom":
        return await finalisiere(db, verzeichnis, berichte, llm, mit_r,
                                 vorpruefung=vorpruefung, modus="autonom",
                                 entscheidungen=None, log=log, **gemeinsam)
    return await _hybrid_lauf(db, verzeichnis, berichte, llm, mit_r,
                              vorpruefung=vorpruefung, review_port=review_port,
                              log=log, **gemeinsam)


async def finalisiere(db, verzeichnis: Path, berichte: Path, llm,
                      mit_r: bool, *, topic: str, forschungsfrage: str,
                      pico: Dict[str, str], query: str, suchstring: Dict,
                      suchergebnis: Dict, geprueft: List[dict],
                      gewaehlt: List[dict], geeignet: List[dict],
                      kandidaten: List[dict], begriffe: Dict[str, List[str]],
                      quellen: Dict[str, str], stats: Dict, retries: List[dict],
                      protokoll: str, quarantaene: List[dict],
                      vorpruefung: Optional[Dict] = None,
                      modus: str = "autonom",
                      entscheidungen: Optional[Dict[str, dict]] = None,
                      log=print) -> Dict:
    """Schritte 5 und 6: Pooling, R-Gegenrechnung, Manuskript, Abschluss.

    Beide Modi enden hier. Der Unterschied ist nur, wer die Zeilen freigegeben
    hat: im autonomen Lauf der Ablauf, im hybriden ein Mensch.
    """
    from . import review

    daten = await analysiere(db, topic, begriffe, quellen, llm=llm, pico=pico,
                             log=log, modus=modus,
                             entscheidungen=entscheidungen,
                             vorpruefung=vorpruefung)
    armpruefung = daten.get("armpruefung") or {}
    _write(berichte, "analyse.json", daten)
    r_ergebnis = (rechnung_in_r(berichte, daten) if mit_r
                  else {"max_abweichung": None, "hinweis": "R nicht angefordert"})
    _write(berichte, "05_validierung.md", "\n".join([
        "# Schritt 5a: Validierung und Pooling", "",
        f"- Betriebsmodus: `{modus}`",
        f"- Validierungsstatus: `{daten['validierung']['status']}`",
        f"- Blocker: {len(daten['validierung']['blockers'])}",
        f"- Warnungen: {len(daten['validierung']['warnings'])}",
        f"- k gepoolt: {daten['pool_reml'].get('k')}",
        (f"- Fisher-z (REML): {_komma(daten['pool_reml'].get('pooled'), 4)}"
         f"; zurueck nach r: {_komma((daten.get('pool_r') or {}).get('r'), 4)}"
         f" (HKSJ-KI r: {_komma((daten.get('pool_r') or {}).get('hksj_low'), 4)}"
         f" bis {_komma((daten.get('pool_r') or {}).get('hksj_high'), 4)})"
         if daten.get("design") == "beobachtung" else
         f"- g (REML): {_komma(daten['pool_reml'].get('pooled'), 4)}"),
        f"- HKSJ-KI: {_komma(daten['pool_reml'].get('hksj_low'), 4)} bis "
        f"{_komma(daten['pool_reml'].get('hksj_high'), 4)}",
        f"- I^2: {_komma(daten['pool_reml'].get('i2'), 1)} %, tau^2: "
        f"{_komma(daten['pool_reml'].get('tau2_reml'), 4)}",
        f"- R-Gegenrechnung: "
        + ("%.2e" % r_ergebnis["max_abweichung"]
           if r_ergebnis.get("max_abweichung") is not None
           else "nicht gerechnet (%s)" % (r_ergebnis.get("hinweis") or "-")),
        f"- Armpruefung (ein Modellaufruf): "
        + ("%d Zeilen entfernt" % len(armpruefung["entfernt"])
           if armpruefung.get("ausgefuehrt")
           else (armpruefung.get("hinweis") or "nicht ausgefuehrt")),
    ] + ([""] + ["- `%s` %s: %s" % (e.get("row_id"), e.get("source_id"),
                                     e.get("grund"))
                 for e in armpruefung.get("entfernt") or []]) + [""]))

    # 6. Manuskript ------------------------------------------------------
    freigaben = {"mensch": 0, "automatisch": 0}
    for eintrag in daten.get("usable") or []:
        art = str(eintrag.get("freigabe") or "automatisch")
        freigaben[art] = freigaben.get(art, 0) + 1
    laufdaten = {
        "topic": topic, "forschungsfrage": forschungsfrage,
        "pico": dict(pico or {}), "query": query, "modus": modus,
        "query_quelle": suchstring.get("quelle"),
        "query_zweit": (suchergebnis.get("q2") or {}).get("query", ""),
        "query_zweit_quelle": ("modell"
                               if (suchergebnis.get("q2") or {}).get("query")
                               else "keine"),
        "suche": {"q1": suchergebnis.get("q1"),
                  "q2": suchergebnis.get("q2"),
                  "ueberschneidung": suchergebnis.get("ueberschneidung"),
                  "nach_deduplizierung":
                      suchergebnis.get("nach_deduplizierung")},
        "datenbank": suchergebnis.get("datenbank", ""),
        "abgerufen": suchergebnis.get("abgerufen", ""),
        "treffer_gesamt": suchergebnis.get("treffer_gesamt"),
        "exportiert": len(kandidaten),
        "freigaben": freigaben,
        "kandidaten": [{k: v for k, v in eintrag.items()
                        if k in ("pmcid", "pmid", "doi", "title", "year",
                                 "journal", "authors", "abstract", "herkunft")}
                       for eintrag in geprueft],
        "gatekeeper": [{"pmcid": eintrag.get("pmcid"),
                        "vorpruefung": eintrag.get("vorpruefung"),
                        "befund": eintrag.get("befund") or "",
                        "eingeschlossen": bool(eintrag.get("eingeschlossen")),
                        "anzahl_treffer": int(eintrag.get("anzahl_treffer") or 0)}
                       for eintrag in geprueft],
        "modellaufrufe_gesamt": stats.get("total_calls", 0),
        "tokens_gesamt": stats.get("total_tokens", 0),
        "retries": retries, "protokoll": protokoll,
        "verzeichnis": str(verzeichnis).replace("\\", "/"),
    }
    _write(berichte, "lauf.json", laufdaten)
    dateien: Dict[str, str] = {}
    try:
        dateien = manuscript.schreibe_manuskript(
            verzeichnis, topic, forschungsfrage, dict(pico or {}),
            query=query, protokoll=protokoll)
    except Exception as exc:      # Manuskript ist Bericht, nicht Gate
        log("Manuskript nicht geschrieben: %r" % (exc,))
        dateien = {"fehler": repr(exc)}

    zusammenfassung = {
        "verzeichnis": str(verzeichnis), "modus": modus,
        "forschungsfrage": forschungsfrage,
        "suchstring": query, "suchstring_quelle": suchstring.get("quelle"),
        "suchstring_zweit": (suchergebnis.get("q2") or {}).get("query", ""),
        "treffer_q1": (suchergebnis.get("q1") or {}).get("treffer_gesamt"),
        "treffer_q2": (suchergebnis.get("q2") or {}).get("treffer_gesamt"),
        "ueberschneidung": suchergebnis.get("ueberschneidung"),
        "nach_deduplizierung": suchergebnis.get("nach_deduplizierung"),
        "treffer_gesamt": suchergebnis.get("treffer_gesamt"),
        "exportiert": len(kandidaten),
        "gescreent": len(geprueft),
        "volltext_geprueft": sum(1 for e in geprueft
                                 if e.get("vorpruefung") == "pruefen"),
        "geeignet": len(geeignet),
        "eingeschlossen": len(gewaehlt),
        "gepoolt": (daten.get("pool_reml") or {}).get("k"),
        "freigaben": freigaben,
        "design": daten.get("design") or "rct",
        "skala": ("fisher_z" if daten.get("design") == "beobachtung" else "g"),
        "g": (None if daten.get("design") == "beobachtung"
              else (daten.get("pool_reml") or {}).get("pooled")),
        "fisher_z": ((daten.get("pool_reml") or {}).get("pooled")
                     if daten.get("design") == "beobachtung" else None),
        "r": (daten.get("pool_r") or {}).get("r"),
        "i2": (daten.get("pool_reml") or {}).get("i2"),
        "tau2": (daten.get("pool_reml") or {}).get("tau2_reml"),
        "validierung": daten["validierung"]["status"],
        "blocker": len(daten["validierung"]["blockers"]),
        "max_abweichung_r": r_ergebnis.get("max_abweichung"),
        "r_hinweis": r_ergebnis.get("hinweis") or "",
        "modellaufrufe": stats.get("total_calls", 0),
        "dateien": dateien,
    }
    _write(berichte, "lauf_ergebnis.json", zusammenfassung)
    review.init(db)
    review.setze_status(db, topic, review.STATUS_FERTIG,
                        "%s Zeilen gepoolt" % zusammenfassung["gepoolt"])
    return zusammenfassung


def _review_zustand(db, verzeichnis: Path, topic: str, forschungsfrage: str,
                    pico: Dict[str, str], suchergebnis: Dict,
                    geprueft: List[dict], gewaehlt: List[dict],
                    quellen: Dict[str, str], begriffe: Dict[str, List[str]],
                    vorpruefung: Dict, quarantaene: List[dict]) -> dict:
    """Der Zwischenstand fuer die Oberflaeche: Zeilen, Gruende, Ausschnitte."""
    from . import review

    titel = {str(e.get("pmcid") or ""): e for e in geprueft}
    zeilen = []
    for eintrag in vorpruefung.get("usable") or []:
        quell_id = str(eintrag.get("source_id") or "")
        quelle = db.get_source_text_for_source(quell_id) or {}
        text_id = str(quelle.get("id") or "")
        volltext = db.read_source_text(text_id) if text_id else ""
        start = int(eintrag.get("quote_start") or -1)
        ende = int(eintrag.get("quote_end") or -1)
        ausschnitt = review.kontext_ausschnitt(volltext, start, ende)
        pmcid = quell_id.replace("pmc:", "")
        studie = titel.get(pmcid) or {}
        zeilen.append({
            "row_id": eintrag.get("row_id"), "source_id": quell_id,
            "pmcid": pmcid, "jahr": studie.get("year"),
            "titel": studie.get("title") or "",
            "text_id": text_id,
            "outcome": eintrag.get("outcome"),
            "comparison": eintrag.get("comparison"),
            "events": eintrag.get("events"),
            "events_control": eintrag.get("events_control"),
            "n_treatment": eintrag.get("n_treatment"),
            "n_control": eintrag.get("n_control"),
            # Korrelationspfad: keine Arme, der Mensch prueft r und n.
            "effect": eintrag.get("effect"),
            "effect_type": eintrag.get("effect_type"),
            "n": eintrag.get("n"), "scale": eintrag.get("scale"),
            "n_quelle": eintrag.get("n_quelle") or "",
            "est": eintrag.get("est"), "se": eintrag.get("se"),
            "quote": eintrag.get("quote"),
            "quote_start": start, "quote_end": ende,
            "verifikation": "ok" if start >= 0 else "fehlt",
            "vergleich_gate": "ok", "vergleich_grund": "",
            "quarantaene": "",
            "entscheidung": review.OFFEN, "korrigiert": False,
            "ausschnitt": ausschnitt["ausschnitt"],
            "ausschnitt_start": ausschnitt["ausschnitt_start"],
            "ausschnitt_ende": ausschnitt["ausschnitt_ende"],
        })
    abstinenz = [{"source_id": e.get("source_id"),
                  "grund": e.get("reason") or "kein Effektwert"}
                 for e in vorpruefung.get("refused") or []]
    art_je_id = {str(r.get("id") or ""): r
                 for r in db.get_study_effects() or []}
    abstinenz += [{
        "source_id": e.get("source_id"),
        "outcome": e.get("outcome") or "",
        "grund": _abstinenz_grund(
            e.get("grund") or "ohne verifizierten Beleg",
            (art_je_id.get(str(e.get("id") or "")) or {}).get("effect_type") or "",
            e.get("outcome") or ""),
    } for e in vorpruefung.get("verworfen") or []]
    abstinenz += [{"source_id": e.get("source_id"),
                   "grund": "Quarantaene: %s" % (e.get("rejection_reason")
                                                 or "Zitat nicht im Text")}
                  for e in quarantaene or []]
    zustand = {
        "lauf": topic, "modus": "hybrid",
        "status": review.STATUS_WARTET,
        "forschungsfrage": forschungsfrage, "pico": dict(pico or {}),
        "suche": {"q1": suchergebnis.get("q1"), "q2": suchergebnis.get("q2"),
                  "ueberschneidung": suchergebnis.get("ueberschneidung"),
                  "nach_deduplizierung":
                      suchergebnis.get("nach_deduplizierung")},
        "studien": [{"source_id": e.get("pmcid"), "pmcid": e.get("pmcid"),
                     "jahr": e.get("year"), "titel": e.get("title"),
                     "vorpruefung": e.get("vorpruefung"),
                     "grund": e.get("vorpruefung_grund") or "",
                     "eingeschlossen": bool(e.get("eingeschlossen"))}
                    for e in geprueft],
        "zeilen": zeilen,
        "entfernt": (vorpruefung.get("armpruefung") or {}).get("entfernt") or [],
        "abstinenz": abstinenz,
    }
    review.schreibe_review(verzeichnis, zustand)
    return zustand


def _korrekturen(zustand: dict) -> Dict[str, dict]:
    """Menschlich korrigierte Werte je Zeile (nur markierte Zeilen)."""
    aus: Dict[str, dict] = {}
    for zeile in zustand.get("zeilen") or []:
        if not zeile.get("korrigiert"):
            continue
        aus[str(zeile.get("row_id"))] = {
            "events": zeile.get("events"),
            "events_control": zeile.get("events_control"),
            "n_treatment": zeile.get("n_treatment"),
            "n_control": zeile.get("n_control"),
            # Korrelationspfad: korrigierte Fallzahl (Textbeleg in der UI).
            "n": zeile.get("n") if zeile.get("n_quelle") == "hand" else None,
            # Korrelationspfad: korrigiertes r (Wert im Zitat belegt, UI).
            "effect": zeile.get("effect") if zeile.get("r_quelle") == "hand" else None,
            "quote": zeile.get("quote"),
            "quote_start": zeile.get("quote_start"),
            "quote_end": zeile.get("quote_end")}
    return aus


async def _nach_freigabe(db, verzeichnis: Path, berichte: Path, llm, mit_r: bool,
                         topic: str, forschungsfrage: str, pico: Dict[str, str],
                         query: str, suchstring: Dict, suchergebnis: Dict,
                         geprueft: List[dict], gewaehlt: List[dict],
                         geeignet: List[dict], kandidaten: List[dict],
                         begriffe: Dict[str, List[str]], quellen: Dict[str, str],
                         stats: Dict, retries: List[dict], protokoll: str,
                         quarantaene: List[dict], vorpruefung: Dict,
                         log=print) -> Dict:
    """Nach dem Klick: Entscheidungen lesen, Korrekturen anwenden, poolen."""
    from . import review

    entscheidungen = review.lade_entscheidungen(db, topic)
    korrekturen = _korrekturen(review.lade_review(verzeichnis))
    if korrekturen:
        # Korrigierte Zahlen muessen die Gates erneut passieren - inklusive
        # Span-Pruefung; die Oberflaeche hat das Zitat schon geprueft.
        vorpruefung = await pruefe_zeilen(db, topic, begriffe, quellen,
                                         llm=llm, pico=pico,
                                         korrekturen=korrekturen, log=log)
    freigegeben = sum(1 for e in entscheidungen.values()
                      if e.get("entscheidung") in review.FREIGABEN)
    review.setze_status(db, topic, review.STATUS_FREIGEGEBEN,
                        "%d freigegeben, %d Korrekturen"
                        % (freigegeben, len(korrekturen)))
    return await finalisiere(db, verzeichnis, berichte, llm, mit_r,
                             topic=topic, forschungsfrage=forschungsfrage,
                             pico=pico, query=query, suchstring=suchstring,
                             suchergebnis=suchergebnis, geprueft=geprueft,
                             gewaehlt=gewaehlt, geeignet=geeignet,
                             kandidaten=kandidaten, begriffe=begriffe,
                             quellen=quellen, stats=stats, retries=retries,
                             protokoll=protokoll, quarantaene=quarantaene,
                             vorpruefung=vorpruefung, modus="hybrid",
                             entscheidungen=entscheidungen, log=log)


async def _hybrid_lauf(db, verzeichnis: Path, berichte: Path, llm, mit_r: bool,
                       *, vorpruefung: Dict, review_port: int = 8765,
                       log=print, **gemeinsam) -> Dict:
    """Pausiert nach der Vorpruefung und wartet auf den Menschen.

    Die Oberflaeche laeuft in einem eigenen Thread; dieser Lauf wartet auf
    das Ende. Gibt der Mensch frei, laeuft `_nach_freigabe` im laufenden
    Ereignis-Kreis weiter, damit Modellaufrufe und R im selben Ablauf
    bleiben.
    """
    from . import review, review_ui

    review.init(db)
    zustand = _review_zustand(
        db, verzeichnis, gemeinsam["topic"], gemeinsam["forschungsfrage"],
        gemeinsam["pico"], gemeinsam["suchergebnis"], gemeinsam["geprueft"],
        gemeinsam["gewaehlt"], gemeinsam["quellen"], gemeinsam["begriffe"],
        vorpruefung, gemeinsam["quarantaene"])
    review.setze_status(db, gemeinsam["topic"], review.STATUS_WARTET,
                        "%d Zeilen zur Pruefung, %d von der Armpruefung "
                        "entfernt" % (len(zustand["zeilen"]),
                                      len(zustand["entfernt"])))
    log("Hybrid: Zwischenstand in %s" % (berichte / review.REVIEW_DATEI))

    loop = asyncio.get_running_loop()
    box: Dict[str, dict] = {}

    def bei_freigabe() -> dict:
        zukunft = asyncio.run_coroutine_threadsafe(
            _nach_freigabe(db, verzeichnis, berichte, llm, mit_r,
                           gemeinsam["topic"], gemeinsam["forschungsfrage"],
                           gemeinsam["pico"], gemeinsam["query"],
                           gemeinsam["suchstring"], gemeinsam["suchergebnis"],
                           gemeinsam["geprueft"], gemeinsam["gewaehlt"],
                           gemeinsam["geeignet"], gemeinsam["kandidaten"],
                           gemeinsam["begriffe"], gemeinsam["quellen"],
                           gemeinsam["stats"], gemeinsam["retries"],
                           gemeinsam["protokoll"], gemeinsam["quarantaene"],
                           vorpruefung, log), loop)
        ergebnis = zukunft.result(timeout=3600)
        box["ergebnis"] = ergebnis
        return {"status": review.STATUS_FERTIG,
                "gepoolt": ergebnis.get("gepoolt"), "g": ergebnis.get("g"),
                "blocker": ergebnis.get("blocker"),
                "manuskript": (ergebnis.get("dateien") or {}).get("manuskript")}

    info = review_ui.starte(verzeichnis, bei_freigabe,
                            lauf=gemeinsam["topic"],
                            db_pfad=str(verzeichnis / "lauf.db"),
                            host="127.0.0.1",
                            port=int(8765 if review_port is None
                                     else review_port),
                            blockierend=False, log=log)
    log("Hybrid: Pruefung unter %s (Ende mit 'Freigeben & Poolen' oder "
        "'Abbrechen')" % info.get("url"))
    await loop.run_in_executor(None, info["thread"].join)
    review_ui.stoppe(info.get("server"))
    ergebnis = box.get("ergebnis")
    if not ergebnis:
        review.setze_status(db, gemeinsam["topic"], review.STATUS_ABGEBROCHEN,
                            "ohne Freigabe beendet")
        zusammenfassung = {
            "verzeichnis": str(verzeichnis), "modus": "hybrid",
            "status": review.STATUS_ABGEBROCHEN,
            "hinweis": "Pruefung abgebrochen, kein Pooling, kein Manuskript",
            "review": str(berichte / review.REVIEW_DATEI)}
        _write(berichte, "lauf_ergebnis.json", zusammenfassung)
        return zusammenfassung
    return ergebnis



def _abschnitte(text: str) -> List[dict]:
    """Abschnittskarte des Volltexts (fuer Ergebnisfenster und Lesung)."""
    try:
        from ..research.fulltext import split_sections
    except Exception:                      # pragma: no cover - Importschutz
        return []
    try:
        return split_sections(text)
    except Exception:
        return []


def _vorbereiten(db, kandidat: dict, volltexte: Path,
                 begriffe: Optional[Dict] = None):
    """Volltext normalisieren, speichern und das Lesefenster bestimmen."""
    pmcid = kandidat["pmcid"]
    text = _normalisiere((volltexte / ("%s.txt" % pmcid))
                         .read_text(encoding="utf-8"))
    abschnitte = _abschnitte(text)
    zeile = db.save_source_text(
        "pmc:%s" % pmcid, text, kind="xml",
        origin_url="%s/%s/fullTextXML" % (literature.EPMC_REST, pmcid),
        sections=abschnitte)
    lese, herkunft = _lesetext(text, abschnitte, begriffe)
    return (str((zeile or {}).get("id", "")), "pmc:%s" % pmcid, text,
            abschnitte, lese, herkunft)


async def pruefe_metaanalyse(manuskript_pfad, volltext_verzeichnis,
                             arbeitsverzeichnis, **kwargs) -> Dict:
    """Dritter Betriebsmodus: Manuskript gegen Primaervolltexte auditieren.

    Der Auditor (`reviewer.py`) teilt Gates, Konverter und Pooling mit dem
    Erstellungs-Lauf; er entscheidet nur anders: nicht "was kann ich bauen",
    sondern "was steht im Manuskript, und haelt es dem Volltext stand".
    """
    from .reviewer import run_meta_analysis_review

    return await run_meta_analysis_review(manuskript_pfad, volltext_verzeichnis,
                                         arbeitsverzeichnis, **kwargs)


__all__ = ["run_autonomous_meta_analysis", "analysiere",
           "pruefe_zeilen", "finalisiere", "pruefe_metaanalyse"]
