"""Deterministische Mehrfenster-Lesung und Fallzahl-Verknuepfung (Teil B).

Der Effekt-Extraktor liest heute **ein** Fenster von 24.000 Zeichen
(`extraction.TEXT_BUDGET`), gefuellt aus dem ganzen Dokument. Zwei Folgen, die
sich messen lassen (Bericht `05_mehrfenster.md`):

* Ein Dokument ueber dem Budget wird irgendwo gekuerzt. Bei S003 liegen
  Methoden (35.738-41.856) und Ergebnisse (14.516-25.479) so weit auseinander,
  dass ein Fenster nicht beide enthaelt.
* Fallzahlen stehen im Methodenteil, Effekte im Ergebnisteil. Ohne Fallzahl je
  Arm bleibt eine Effektzeile auf ihrer Rohskala (`standardize` konvertiert
  nur, was belegbar ist).

Dieses Modul schneidet deshalb nach **Abschnittsgrenzen** und liefert zwei
Fenster: Studien-Kontext (Methods/Participants) und Ergebnis. Es liest nur.

Zwei Regeln, die hier gelten und nicht verhandelbar sind:

1. **Keine Schaetzung.** Was nicht gedruckt ist, fehlt. Eine einzelne Zahl
   "300 participants per condition" wird als solche gespeichert und **nicht**
   in zwei Armzahlen zerlegt: das waere eine Annahme ueber den Vergleich.
2. **Unsicher heisst abstinieren.** Zwei verschiedene Gesamtzahlen im selben
   Dokument (S002: 10.417 und 5.198) ergeben keine Stichprobe, sondern einen
   Grund. Die Zeile bleibt NULL.

Jedes Zitat wird gegen den Text geprueft: `fulltext[start:end] == quote`.
"""

from __future__ import annotations

import logging
import math
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

# Budget wie im Extraktor; die Aufteilung ist eine Leseordnung, keine Messung.
DEFAULT_BUDGET = 24000
KONTEXT_ANTEIL = 0.45

# Abschnittsschluessel, die den Studien-Kontext tragen. `participants` steht
# bei einigen Verlagen als eigener Abschnitt, `front_matter`/`introduction`
# sind der Ersatz, wenn die Abschnittskarte keinen Methodenteil kennt (S005).
KONTEXT_SCHLUESSEL = ("methods", "method", "materials_and_methods",
                      "participants", "study_design", "design")
KONTEXT_ERSATZ = ("front_matter", "introduction")

# Ergebnis-Abschnitte. Tabellen liegen bei den XML-Volltexten im Ergebnis.
ERGEBNIS_SCHLUESSEL = ("results", "results_and_discussion", "outcome_measures")

# Anzahl-Token wie im Textlayer gedruckt: "5, 198", "3, 412", "1203".
# Der Leerraum nach dem Komma kommt aus dem PDF-Textlayer, nicht aus dem
# Original - ohne ihn waeren "5, 198" zwei Zahlen (5 und 198).
_ANZAHL = r"(\d{1,3}(?:[,\s]+\d{3})+|\d+)"

# Schwach: die Zahl steht neben einem N oder einem Teilnehmerwort, ist aber
# nicht als **die** Stichprobe formuliert ("from 5 participants is missing",
# "N = 8122 observations"). Wird gelesen und als Zitat gefuehrt, aber nicht
# uebernommen.
_TOTAL_N = re.compile(r"\b[Nn]\s*=\s*" + _ANZAHL)
_TEILNEHMER = re.compile(_ANZAHL + r"\s+(?:US\s+)?(?:unique\s+)?participants\b",
                         re.I)

# Stark: die Formulierung sagt selbst, dass hier die Stichprobe steht. Nur
# diese Zahlen duerfen eine Gesamtzahl begruenden.
_STARK = (
    re.compile(r"final sample\s*(?:\(|was|of)?\s*(?:[Nn]\s*=\s*)?" + _ANZAHL,
               re.I),
    re.compile(r"sample size of\s+" + _ANZAHL, re.I),
    re.compile(r"a total of\s+" + _ANZAHL +
               r"\s+(?:[A-Za-z]+\s+){0,2}(?:participants?|respondents?)", re.I),
    re.compile(r"(?:we|authors?)\s+(?:recruited|randomi[sz]ed|enrolled)"
               r"\s+(?:a total of\s+)?" + _ANZAHL + r"\s+participants", re.I),
    re.compile(r"participants?\s*\(\s*[Nn]\s*=\s*" + _ANZAHL + r"\s*\)?", re.I),
    re.compile(r"[Nn]\s*=\s*" + _ANZAHL +
               r"\s+(?:unique\s+)?(?:participants?|respondents?)\b", re.I),
)
_PRO_ARM = re.compile(
    _ANZAHL + r"\s+(?:participants?\s+)?(?:per\s+(?:condition|arm|group)"
              r"|in\s+each\s+(?:condition|arm|group))", re.I)
# Ausdrueckliche Aufteilung auf zwei Arme ("1300 vs. 1300 participants").
_AUFTEILUNG = re.compile(
    _ANZAHL + r"\s*(?:vs\.?|versus|and)\s*" + _ANZAHL +
    r"\s*(?:participants?|per\s+(?:arm|condition|group))", re.I)


@dataclass
class Fenster:
    """Ein Lesebereich, der genau auf `text[start:end]` liegt."""

    key: str
    start: int
    end: int
    text: str
    roh_laenge: int = 0
    abgeschnitten: bool = False
    grund: str = ""

    def als_dict(self) -> dict:
        return {"key": self.key, "start": self.start, "end": self.end,
                "zeichen": len(self.text), "roh_laenge": self.roh_laenge,
                "abgeschnitten": self.abgeschnitten, "grund": self.grund}


@dataclass
class Stichprobe:
    """Eine gedruckte Fallzahl mit Belegspan."""

    art: str                 # total | per_condition | split
    n_total: Optional[int] = None
    n_treatment: Optional[int] = None
    n_control: Optional[int] = None
    quote: str = ""
    start: int = -1
    end: int = -1
    # True, wenn die Zahl an ein Teilnehmer- oder Stichprobenwort gebunden ist
    # ("5198 participants", "final sample was 1203", "sample size of 1200").
    # Eine blosse "N ="-Angabe ist schwach: sie kann jede gezaehlte Menge
    # sein und begruendet fuer sich keine Stichprobe.
    stark: bool = False

    def als_dict(self) -> dict:
        return {"art": self.art, "n_total": self.n_total,
                "n_treatment": self.n_treatment, "n_control": self.n_control,
                "quote": self.quote, "start": self.start, "end": self.end,
                "stark": self.stark}


def _zahl(token: str) -> Optional[int]:
    """'5, 198' -> 5198; alles andere -> None (nicht raten)."""
    roh = re.sub(r"[,\s]", "", token or "")
    if not roh.isdigit():
        return None
    wert = int(roh)
    return wert if 0 < wert <= 10_000_000 else None


def _schnitt_bis_absatz(text: str, start: int, ende: int) -> int:
    """Ende eines Fensters auf eine Absatzgrenze legen (nie mitten im Satz)."""
    if ende >= len(text):
        return len(text)
    rest = text[start:ende]
    grenze = max(rest.rfind("\n\n"), rest.rfind(". "), rest.rfind(".\n"))
    if grenze <= 0:
        return ende
    versatz = 2 if rest[grenze:grenze + 2] == "\n\n" else 1
    return start + grenze + versatz


def _rollen(sections: Sequence[dict]) -> Tuple[List[dict], List[dict], bool]:
    """(Kontext-Abschnitte, Ergebnis-Abschnitte, Ersatz verwendet?)."""
    if not sections:
        return [], [], False
    ergebnis = [s for s in sections
                if str(s.get("key") or "") in ERGEBNIS_SCHLUESSEL
                and not s.get("is_references")]
    kontext = [s for s in sections
               if str(s.get("key") or "") in KONTEXT_SCHLUESSEL]
    ersatz = False
    if not kontext and ergebnis:
        kontext = [s for s in sections
                   if str(s.get("key") or "") in KONTEXT_ERSATZ
                   and not s.get("is_references")]
        ersatz = bool(kontext)
    if not ergebnis:
        # Ohne Ergebnisabschnitt traegt die Karte keine Fenster: dann bleibt
        # es beim ganzen Dokument. Ein Kopfbereich-Fenster waere hier eine
        # Kuerzung ohne Grund (S002: Karte kennt nur abstract/conclusion).
        return [], [], False
    return kontext, ergebnis, ersatz


def fenster(text: str, sections: Optional[Sequence[dict]] = None,
            budget: int = DEFAULT_BUDGET) -> List[Fenster]:
    """Zwei Lesebereiche: Studien-Kontext und Ergebnis.

    Ohne Abschnittskarte bleibt es bei einem Fenster ueber das ganze Dokument
    (altes Verhalten) - mit `grund`, damit der Bericht den Unterschied
    ausweisen kann.
    """
    body = text or ""
    if budget <= 0:
        budget = DEFAULT_BUDGET
    kontext, ergebnis, ersatz = _rollen(list(sections or []))
    if not kontext and not ergebnis:
        return [Fenster(key="full_text", start=0, end=min(len(body), budget),
                        text=body[:budget], roh_laenge=len(body),
                        abgeschnitten=len(body) > budget,
                        grund="keine Abschnittskarte: ein Fenster ueber das "
                              "ganze Dokument")]

    aus: List[Fenster] = []
    for key, gruppe, anteil, grund in (
            ("context", kontext, KONTEXT_ANTEIL,
             "Ersatz: kein Methodenabschnitt, Kopfbereich gelesen" if ersatz
             else ""),
            ("results", ergebnis, 1.0 - KONTEXT_ANTEIL, "")):
        if not gruppe:
            continue
        start = min(int(s.get("start", 0)) for s in gruppe)
        ende = max(int(s.get("end", 0)) for s in gruppe)
        roh = max(0, ende - start)
        soll = int(budget * anteil)
        if roh > soll:
            stelle = _schnitt_bis_absatz(body, start, start + soll)
            aus.append(Fenster(key=key, start=start, end=stelle,
                               text=body[start:stelle], roh_laenge=roh,
                               abgeschnitten=True,
                               grund=grund + ("; " if grund else "") +
                               "Budget %d von %d Zeichen" % (soll, roh)))
        else:
            aus.append(Fenster(key=key, start=start, end=ende,
                               text=body[start:ende], roh_laenge=roh,
                               abgeschnitten=False, grund=grund))
    return aus


# Gedruckte Dezimalzahl im Textlayer (3.42, 0.93, .05 ohne Null davor).
_DEZIMAL = re.compile(r"\d+\.\d{1,2}\b")
# Gedrucktes Zahlenpaar "M (SD)": 4.21 (0.51), 3.6 (0.64).
_MSD_PAAR = re.compile(r"\d+\.\d+\s*\(\s*\d+\.\d+\s*\)")
# Tabellenunterschrift ohne Satzzeichen dahinter ("Table 1   Study 2").
_TABELLE_LOSE = re.compile(r"^\s*Table\s+[A-Z]?\.?\s*\d+[a-z]?\b")
# Eine Zahlenzelle des Textlayers ("3.42", "0.93", "-.05").
_ZAHLZELLE = re.compile(r"^[-\u2212]?\d+(?:\.\d+)?$")
# Wie weit ein Ergebnisfenster ueber das Abschnittsende hinaus greifen darf,
# um die direkt folgende Tabellenzeile noch mitzunehmen.
MAX_ANSCHLUSS = 2500


def ergebnisfenster(text: str, sections: Optional[Sequence[dict]] = None,
                    ab: str = "",
                    max_anschluss: int = MAX_ANSCHLUSS) -> dict:
    """Nur der Ergebnisteil, mit den Tabellenzeilen, die direkt folgen.

    Ein Ergebnisfenster ohne Tabellenzeile ist fuer die Armwerte wertlos: in
    S006 endet der Abschnitt `6.2 Results` mitten in Tabelle 7 (die zweite
    Haelfte "Actual GPT-3" liegt dahinter). Darum greift das Fenster hoechstens
    `max_anschluss` Zeichen ueber das Abschnittsende hinaus und endet an der
    letzten gedruckten Zahlenzeile (>= 6 Dezimalzahlen) dieses Anschlusses.
    Eine **neue** Tabellenunterschrift beendet den Anschluss: ab dort druckt
    das Papier eine andere Tabelle (S006: Tabelle 8 mit Kovariate). Nichts
    wird geraten - ohne Zahlenzeile bleibt es beim Abschnittsende.

    `ab` ist eine gedruckte Ueberschrift ("5.2 Results"). Sie setzt den
    Anfang, damit ein Papier mit zwei Ergebnisteilen nicht den ersten
    (Methoden-nahen) Teil mitliest. Steht sie nicht im Text, bleibt es beim
    ersten Ergebnisabschnitt, und der Grund nennt das.

    Ohne Ergebnisspalte in der Abschnittskarte gibt es kein Fenster. Das ist
    ein Befund (S004: die Karte kennt nur Seitenbloecke), keine Ausnahme - der
    Aufrufer entscheidet, was er stattdessen liest.
    """
    body = text or ""
    leer = {"start": -1, "end": -1, "zeichen": 0, "text": "",
            "abschnitte": [], "tabellen": [], "zahlenzeilen": 0,
            "anschluss": 0, "anschluss_zeile": "", "ab": "",
            "fallback": "", "anker": {}, "gruende": []}
    ergebnis = [s for s in (sections or [])
                if str(s.get("key") or "") in ERGEBNIS_SCHLUESSEL
                and not s.get("is_references")]
    if not ergebnis:
        # Keine Ergebnisspalte (S004: die Karte kennt nur Seitenbloecke).
        # Statt bei Zeichen 0..Budget abzuschneiden, wird das Fenster um die
        # gedruckten Tabellenanker gelegt.
        return _anker_fenster(body, list(sections or []), max_anschluss, leer)

    start = max(0, min(int(s.get("start", 0)) for s in ergebnis))
    ende = min(len(body), max(int(s.get("end", 0)) for s in ergebnis))
    if ende <= start:
        return {**leer, "gruende": ["Ergebnisabschnitte sind leer"]}

    gruende: List[str] = []
    if ab:
        stelle = body.find(ab, start, ende)
        if stelle < 0:
            gruende.append("Ueberschrift '%s' steht nicht im Ergebnisbereich"
                           % ab)
        else:
            start = stelle

    # Anschluss: die letzte Zahlenzeile vor der naechsten Tabellenunterschrift.
    grenze = min(len(body), ende + max(0, int(max_anschluss)))
    letzte = None
    for zeile, offset in _zeilen_mit_span(body[ende:grenze]):
        if _TABELLE.match(zeile) and letzte is not None:
            break
        if len(_DEZIMAL.findall(zeile)) >= 6:
            letzte = (ende + offset, ende + offset + len(zeile))
    anschluss = 0
    if letzte and letzte[1] > ende:
        anschluss = letzte[1] - ende
        ende = letzte[1]

    fenster_text = body[start:ende]
    tabellen = [
        {"caption": zeile.strip()[:90], "start": start + offset,
         "end": start + offset + len(zeile.strip())}
        for zeile, offset in _zeilen_mit_span(fenster_text)
        if _TABELLE.match(zeile)
    ]
    return {
        "start": start, "end": ende, "zeichen": len(fenster_text),
        "text": fenster_text,
        "abschnitte": [{"key": s.get("key"), "start": s.get("start"),
                        "end": s.get("end")} for s in ergebnis],
        "tabellen": tabellen,
        "zahlenzeilen": sum(1 for zeile, _ in _zeilen_mit_span(fenster_text)
                            if len(_DEZIMAL.findall(zeile)) >= 6),
        "anschluss": anschluss,
        "anschluss_zeile": (body[ende - anschluss:ende].strip()[:90]
                            if anschluss else ""),
        "ab": ab if (ab and not gruende) else "",
        "fallback": "",
        "anker": {},
        "gruende": gruende,
    }


# ---------------------------------------------------------------------------
# Tabellen-Anker (Studien ohne Ergebnisspalte) und M/SD-Spaltenleser
# ---------------------------------------------------------------------------

def tabelle_anker(text: str) -> dict:
    """Gedruckte Tabellenstellen: Unterschriften und Zeilen mit `M (SD)`.

    Das sind die zwei Muster, die im Textlayer ohne Layoutdaten belastbar
    sind: `Table N` und `4.21 (0.51)`. Jeder Anker ist eine Textstelle mit
    geprueftem Span, keine Vermutung ueber den Tabellenaufbau.
    """
    body = text or ""
    zeilen: List[dict] = []
    captions: List[dict] = []
    for zeile, offset in _zeilen_mit_span(body):
        quote, start, ende = _span(zeile, offset)
        if not quote:
            continue
        if _TABELLE_LOSE.match(zeile):
            captions.append({"quote": quote[:90], "start": start, "end": ende})
        paare = _MSD_PAAR.findall(zeile)
        if len(paare) >= 2:
            zeilen.append({"quote": quote[:120], "start": start, "end": ende,
                           "paare": len(paare)})
    return {"zeilen": zeilen, "captions": captions,
            "stellen": sorted({a["start"] for a in zeilen + captions})}


def _anker_fenster(body: str, sections: Sequence[dict], max_anschluss: int,
                   leer: dict) -> dict:
    """Fenster um die gedruckten Tabellenanker statt `0..Budget`.

    Die Anker werden nach ihrem umschliessenden Abschnitt gruppiert; die
    Gruppe mit den meisten Ankern bestimmt das Fenster. Das ist die Stelle,
    an der das Papier seine Tabellen druckt (S004: Seite 7), nicht der
    Dokumentanfang. Ohne Abschnittskarte gilt der Bereich der Anker selbst,
    beidseitig um `max_anschluss` Zeichen erweitert.
    """
    anker = tabelle_anker(body)
    if not anker["stellen"]:
        return {**leer, "anker": anker,
                "gruende": ["keine Ergebnisspalte und kein Tabellenanker"]}
    gruppen: Dict[int, List[int]] = {}
    for stelle in anker["stellen"]:
        index = -1
        for i, abschnitt in enumerate(sections):
            if int(abschnitt.get("start", 0)) <= stelle < int(
                    abschnitt.get("end", len(body))):
                index = i
                break
        gruppen.setdefault(index, []).append(stelle)
    beste = max(gruppen, key=lambda i: (len(gruppen[i]), -i))
    gewaehlt = [s for i, s in enumerate(sections) if i == beste]
    if gewaehlt:
        start = max(0, int(gewaehlt[0].get("start", 0)))
        ende = min(len(body), int(gewaehlt[0].get("end", len(body))))
        herkunft = ("keine Ergebnisspalte: Fenster um die %d Tabellenanker "
                    "im Abschnitt '%s'"
                    % (len(gruppen[beste]),
                       str(gewaehlt[0].get("title") or "?")[:40]))
    else:
        start = max(0, min(anker["stellen"]) - max(0, int(max_anschluss)))
        ende = min(len(body), max(anker["stellen"]) + max(0,
                                                          int(max_anschluss)))
        herkunft = ("keine Abschnittskarte: Fenster um die Tabellenanker "
                    "(+-%d Zeichen)" % max_anschluss)
    if ende <= start:
        return {**leer, "anker": anker, "gruende": ["Ankerfenster ist leer"]}
    ausschnitt = body[start:ende]
    return {
        "start": start, "end": ende, "zeichen": len(ausschnitt),
        "text": ausschnitt,
        "abschnitte": [{"key": s.get("key"), "start": s.get("start"),
                        "end": s.get("end")} for s in gewaehlt],
        "tabellen": [{"caption": c["quote"][:90], "start": c["start"],
                       "end": c["end"]} for c in anker["captions"]
                      if start <= c["start"] < ende],
        "zahlenzeilen": sum(1 for zeile, _ in _zeilen_mit_span(ausschnitt)
                            if len(_DEZIMAL.findall(zeile)) >= 6),
        "anschluss": 0, "anschluss_zeile": "", "ab": "",
        "fallback": "tabellen_anker", "herkunft": herkunft,
        "anker": anker, "gruende": [],
    }


def msd_tabellen(text: str) -> List[dict]:
    """Gedruckte M/SD-Tabellen als Bloecke, Kopfzeile gegen Spaltenzahl geprueft.

    Eine Kopfzeile nennt je Spalte ein Label **und** das Paar `M SD`
    (S006 Tabelle 7: `... CDC Doctors AI None M SD M SD M SD M SD`). Gezaehlt
    werden die `M SD`-Paare; die Zahl der Labels davor muss dazu passen. Steht
    links ein Blocktitel (`Actual CDC Labeled`), bleibt er als `blocktitel`
    stehen und zaehlt nicht als Spalte. Passt die Zahl nicht, wird der Block
    abgelehnt (`grund`) - eine verschobene Spalte wird nie geraten.
    """
    body = text or ""
    bloecke: List[dict] = []
    offen: Optional[dict] = None
    letzte_zeile = 0
    for zeile, offset in _zeilen_mit_span(body):
        # Wortmarken mit Offset: der Textlayer setzt Kopfzeile **und** Zeilen
        # in eine Zeile. Wer nur `zeile.split()` liest, verliert die Zeilen.
        tokens = [(m.group(0), offset + m.start(), offset + m.end())
                  for m in re.finditer(r"\S+", zeile)]
        if not tokens:
            continue
        if not zeile.strip() or _TABELLE.match(zeile):
            offen = None          # Leerzeile oder neue Unterschrift: neuer Block
        paare, erste, letztes_sd = 0, -1, -1
        i = 0
        while i < len(tokens) - 1:
            if tokens[i][0] == "M" and tokens[i + 1][0] == "SD":
                if erste < 0:
                    erste = i
                paare += 1
                letztes_sd = i + 1
                i += 2
            else:
                i += 1
        rest = 0
        if paare >= 2:
            quote, start, ende = _span(zeile, offset)
            labels = [t[0] for t in tokens[:erste]]
            block = {"caption": "", "blocktitel": "", "vorspann": "",
                     "spalten": [], "spaltenzahl": paare,
                     "kopf": {"quote": quote, "start": start, "end": ende},
                     "zeilen": [], "grund": ""}
            praefix = labels[:-paare]
            if len(labels) < paare:
                block["grund"] = ("%d Spaltenpaare, aber nur %d Labels"
                                 % (paare, len(labels)))
            else:
                block["spalten"] = labels[-paare:]
                block["blocktitel"] = " ".join(praefix)
                if len(set(block["spalten"])) != len(block["spalten"]):
                    block["grund"] = ("Spaltenlabel doppelt (%s)"
                                     % ", ".join(block["spalten"]))
                elif not all(_label_plausibel(t) for t in block["spalten"]):
                    # Ein um eine Stelle verschobener Kopf faengt hier: ein
                    # Satzwort ist kein Spaltenlabel.
                    block["grund"] = ("Spaltenlabel nicht plausibel (%s)"
                                     % ", ".join(block["spalten"]))
                elif praefix and not (set(praefix) & set(block["spalten"])):
                    # Steht links ein Vorspann, muss er eine Spalte benennen
                    # ("Actual CDC Labeled" nennt `CDC`). Sonst koennen die
                    # Labels verschoben sein - dann wird nicht gelesen.
                    block["grund"] = ("%d Labels fuer %d Spalten, kein Bezug "
                                     "im Vorspann (%s)"
                                     % (len(labels), paare,
                                        " ".join(praefix)[:40]))
                if block["grund"]:
                    # Ein abgelehnter Kopf traegt keine Spalten: sonst faende
                    # `msd_paare` die Spalte in einem Block, den es nicht liest.
                    block["spalten"] = []
            if bloecke:
                # Der Blocktitel der zweiten Tabellenhaelfte steht oft in den
                # Zeilen davor (S006: `Actual GPT-3 Labeled`). Er wird als
                # Vorspann gefuehrt, nicht als Spaltenlabel.
                block["vorspann"] = body[letzte_zeile:start].strip()[-160:]
            bloecke.append(block)
            offen = block
            rest = letztes_sd + 1
        if offen is None:
            continue
        ende_zeile =         _zeilen_in_linie(body, tokens, rest, offen)
        if ende_zeile:
            letzte_zeile = ende_zeile
    # Zweiter Modus: Kopfzeile mit Bedingungsnamen und Zeilen der Form
    # `Label  M (SD)  M (SD)` (S004). Beide Modi teilen sich die Blockform.
    bloecke.extend(_bedingungskopf_bloecke(body,
                                          list(_zeilen_mit_span(body))))
    bloecke.sort(key=lambda b: b["kopf"].get("start", 0))
    return bloecke


def _bedingungskopf_bloecke(body: str,
                            zeilen: Sequence[Tuple[str, int]]) -> List[dict]:
    """Tabellen, deren Kopfzeile die Bedingung selbst nennt (S004-Form).

    Kopf: eine Zeile ohne Ziffern mit 2 bis 6 plausiblen Labels
    (`AI-generated  Human-generated`). Zeile: `Label  M (SD)  M (SD)`, genau
    so viele Paare wie Bedingungen und **keine** weitere Zahl.

    Die Zahl der Paare muss zur Zahl der Kopf-Labels passen; jede andere Zahl
    auf der Zeile (F, p, partielles eta) macht daraus keine Armzeile. Beides
    wird abgelehnt, nie umgedeutet.
    """
    bloecke: List[dict] = []
    offen: Optional[dict] = None
    # Eine Kopfzeile ohne Paar-Zeile in den naechsten drei Zeilen ist keine
    # Tabellenkopfzeile (S004: `Message Label`, `Skin Protection` sind Fragmente).
    paar_zeile = [bool(_MSD_PAAR.search(z or "")) for z, _ in zeilen]
    for index, (zeile, offset) in enumerate(zeilen):
        s = (zeile or "").strip()
        if not s:
            offen = None
            continue
        if _TABELLE.match(zeile):
            offen = None
        paare = list(_MSD_PAAR.finditer(zeile))
        tokens = [(m.group(0), offset + m.start(), offset + m.end())
                  for m in re.finditer(r"\S+", zeile)]
        if not paare:
            if (2 <= len(tokens) <= 6 and not re.search(r"\d", s)
                    and all(_label_plausibel(t[0]) for t in tokens)
                    and any(paar_zeile[index + 1:index + 4])):
                quote, start, ende = _span(zeile, offset)
                offen = {"caption": "", "blocktitel": " ".join(t[0] for t in tokens),
                         "vorspann": "", "modus": "bedingungskopf",
                         "spalten": [t[0] for t in tokens],
                         "spaltenzahl": len(tokens),
                         "kopf": {"quote": quote, "start": start, "end": ende},
                         "zeilen": [], "grund": ""}
                bloecke.append(offen)
            continue
        if offen is None:
            continue
        label = zeile[:paare[0].start()].strip()
        rest = _MSD_PAAR.sub(" ", zeile)
        fremd = [t for t in rest.split() if _ZAHLZELLE.match(t.rstrip("*.,"))]
        quote, start, ende = _span(zeile, offset)
        eintrag = {"label": label, "quote": quote, "start": start,
                   "end": ende, "ok": False, "paare": {}, "grund": ""}
        if not label:
            eintrag["grund"] = "keine Zeilenbeschriftung"
        elif len(paare) != offen["spaltenzahl"]:
            eintrag["grund"] = ("%d M/SD-Paare fuer %d Bedingungen"
                                % (len(paare), offen["spaltenzahl"]))
        elif fremd:
            eintrag["grund"] = ("weitere Zahlen ausserhalb der Paare (%s)"
                                % " ".join(fremd)[:40])
        elif not quote or body[start:ende] != quote:
            eintrag["grund"] = "Zeile ohne verifizierten Span"
        else:
            eintrag["ok"] = True
            eintrag["paare"] = {
                name: (float(paare[i].group(0).split("(")[0].strip()),
                       float(paare[i].group(0).split("(")[1].strip(" )")))
                for i, name in enumerate(offen["spalten"])}
        offen["zeilen"].append(eintrag)
    # Ein Kopf ohne eine einzige Wertzeile ist kein Tabellenblock, sondern ein
    # Zeilenlabel oder ein Spaltenfragment (`Skin Protection`, `Message Label`).
    return [b for b in bloecke if b["zeilen"]]


def _label_plausibel(token: str) -> bool:
    """Sieht das Token wie ein gedrucktes Spaltenlabel aus?"""
    wort = str(token or "").strip()
    if not wort or len(wort) > 20:
        return False
    return wort[:1].isupper() or wort[:1].isdigit()


def _zeilen_in_linie(body: str, tokens: Sequence[Tuple[str, int, int]],
                     ab: int, block: dict) -> int:
    """Die Tabellenzeilen einer Textzeile, jede mit eigenem Span.

    Eine Zeile im Textlayer kann Kopfzeile und alle Datenzeilen enthalten. Eine
    Datenzeile ist eine Folge von Wortlabels und danach genau
    `2 * Spaltenzahl` Zahlen. Endet die Zahlenfolge, ist die Zeile zu Ende -
    passt die Zahl nicht, wird **diese** Zeile abgelehnt, nicht der Block.
    """
    label: List[Tuple[str, int, int]] = []
    zahlen: List[Tuple[str, int, int]] = []

    letztes_ende = 0

    def abschliessen() -> None:
        nonlocal letztes_ende
        if not zahlen:
            return
        start = label[0][1] if label else zahlen[0][1]
        ende = zahlen[-1][2]
        quote = body[start:ende]
        eintrag = {"label": " ".join(t[0] for t in label).strip(),
                   "quote": quote, "start": start, "end": ende,
                   "ok": False, "paare": {}, "grund": ""}
        if block.get("grund"):
            eintrag["grund"] = "Kopfzeile abgelehnt"
        elif not eintrag["label"]:
            eintrag["grund"] = "keine Zeilenbeschriftung"
        elif len(zahlen) != 2 * block["spaltenzahl"]:
            eintrag["grund"] = ("%d Zahlen fuer %d Spalten"
                                % (len(zahlen), block["spaltenzahl"]))
        elif len(quote) > 250:
            # Ein Fliesstextabschnitt mit Zahlen ist keine Tabellenzeile.
            eintrag["grund"] = "Zeile zu lang fuer eine Tabellenzeile"
        elif body[start:ende] != quote:
            eintrag["grund"] = "Zeile ohne verifizierten Span"
        else:
            werte = [float(t[0].replace("\u2212", "-")) for t in zahlen]
            eintrag["ok"] = True
            eintrag["paare"] = {name: (werte[2 * i], werte[2 * i + 1])
                               for i, name in enumerate(block["spalten"])}
        block["zeilen"].append(eintrag)
        if eintrag["ok"]:
            # Nur eine gelesene Zeile verschiebt den Vorspann: abgelehnte
            # Zahlenfetzen (S006: die umgebrochene "2.40") sind kein Anker.
            letztes_ende = ende
        label.clear()
        zahlen.clear()

    for token, start, ende in list(tokens)[ab:]:
        if _ZAHLZELLE.match(token):
            zahlen.append((token, start, ende))
            continue
        if zahlen:
            abschliessen()    # die Zahlenfolge ist zu Ende: Zeile schliessen
        label.append((token, start, ende))
    abschliessen()
    return letztes_ende


def msd_paare(text: str, spalte: str, zeile: str = "") -> dict:
    """(M, SD)-Paare einer gedruckten Spalte, ein Eintrag je Tabellenblock.

    Gesucht wird die Spalte **ueber ihren gedruckten Namen** und die Zeile
    ueber ihr Label (`Msg. Eff.`). Je Block muss genau eine Zeile passen und
    der Spaltenname genau einmal dort stehen. Sonst wird abgestanden: ein
    falsches Paar ist schlimmer als ein fehlendes.
    """
    aus = {"spalte": spalte, "zeile": zeile, "paare": [], "bloecke": 0,
           "abgelehnt": [], "grund": ""}
    gruende: List[str] = []
    for index, block in enumerate(msd_tabellen(text or "")):
        if spalte not in (block.get("spalten") or []):
            continue
        aus["bloecke"] += 1
        if (block.get("spalten") or []).count(spalte) != 1:
            gruende.append("Block %d nennt die Spalte '%s' mehrfach"
                           % (index, spalte))
            continue
        if block.get("grund"):
            gruende.append("Block %d: %s" % (index, block["grund"]))
            continue
        passend = [z for z in block["zeilen"] if z.get("ok")
                   and (not zeile or zeile.lower() in z["label"].lower())]
        if len(passend) != 1:
            gruende.append("Block %d: %d Zeilen passen auf '%s'"
                           % (index, len(passend), zeile or "(alle)"))
            continue
        treffer = passend[0]
        aus["paare"].append({
            "block": index,
            "blocktitel": (block.get("blocktitel") or "").strip(),
            "vorspann": (block.get("vorspann") or "").strip(),
            "zeile": treffer["label"],
            "m": treffer["paare"][spalte][0],
            "sd": treffer["paare"][spalte][1],
            "quote": treffer["quote"], "start": treffer["start"],
            "end": treffer["end"], "header": block["kopf"],
        })
    if not aus["bloecke"]:
        gruende.append("kein Tabellenblock mit der Spalte '%s'" % spalte)
    aus["grund"] = "; ".join(gruende)
    return aus


def kontext_fenster(text: str, sections: Optional[Sequence[dict]] = None,
                    budget: int = DEFAULT_BUDGET) -> Optional[Fenster]:
    for f in fenster(text, sections, budget):
        if f.key in ("context", "full_text"):
            return f
    return None


def _satz_span(text: str, stelle: int) -> Tuple[str, int, int]:
    """Der Satz um `stelle`, mit einem Span, der genau auf das Zitat passt."""
    from .arm_text import split_sentences

    for start, ende, satz in split_sentences(text):
        if start <= stelle < ende:
            roh = text[start:ende]
            links = len(roh) - len(roh.lstrip())
            rechts = len(roh.rstrip())
            if rechts <= links:
                return "", -1, -1
            return roh.strip(), start + links, start + rechts
    return "", -1, -1


def read_sample_mentions(text: str, start: int = 0,
                         end: Optional[int] = None) -> List[Stichprobe]:
    """Alle gedruckten Fallzahlen im Bereich, jede mit verifiziertem Zitat.

    Reihenfolge im Text, Dubletten (gleiche Stelle, gleiche Zahl) entfernt.
    Eine Zahl ausserhalb des Bereichs zaehlt nicht: gelesen wird das Fenster.
    """
    body = text or ""
    von = max(0, int(start))
    bis = len(body) if end is None else min(len(body), int(end))
    ausschnitt = body[von:bis]
    gefunden: Dict[Tuple[int, str], Stichprobe] = {}

    def merke(art: str, treffer, gruppen: Sequence[int], stark: bool):
        tokens = [_zahl(treffer.group(i)) for i in gruppen]
        if not tokens or tokens[0] is None:
            return
        stelle = von + treffer.start()
        quote, q_start, q_ende = _satz_span(body, stelle)
        if not quote or body[q_start:q_ende] != quote:
            return
        schluessel = (q_start, art + ":" + ",".join(str(t) for t in tokens))
        if schluessel in gefunden:
            # Ein schwacher Treffer macht einen starken nicht schwaecher.
            gefunden[schluessel].stark = gefunden[schluessel].stark or stark
            return
        if art == "split":
            if len(tokens) < 2 or tokens[1] is None:
                return
            gefunden[schluessel] = Stichprobe(
                art=art, n_treatment=tokens[0], n_control=tokens[1],
                n_total=(tokens[0] + tokens[1]), quote=quote,
                start=q_start, end=q_ende, stark=stark)
        else:
            gefunden[schluessel] = Stichprobe(
                art=art, n_total=tokens[0], quote=quote,
                start=q_start, end=q_ende, stark=stark)

    for treffer in _AUFTEILUNG.finditer(ausschnitt):
        merke("split", treffer, (1, 2), True)
    for treffer in _PRO_ARM.finditer(ausschnitt):
        merke("per_condition", treffer, (1,), True)
    for muster in _STARK:
        for treffer in muster.finditer(ausschnitt):
            merke("total", treffer, (1,), True)
    for treffer in _TOTAL_N.finditer(ausschnitt):
        merke("total", treffer, (1,), False)
    for treffer in _TEILNEHMER.finditer(ausschnitt):
        merke("total", treffer, (1,), False)

    return sorted(gefunden.values(), key=lambda s: (s.start, s.art))


def study_sample(text: str, sections: Optional[Sequence[dict]] = None,
                 budget: int = DEFAULT_BUDGET) -> dict:
    """Was das Kontextfenster ueber die Stichprobe sagt - oder warum nichts.

    Ergebnis ist immer ein Dict mit `n_total`, `n_treatment`, `n_control`,
    `n_per_condition`, den Zitaten und einem `grund`, wenn abgestanden wird.
    `n_per_condition` ist **keine** Armzahl: aus einer Zahl pro Bedingung zwei
    Arme zu machen, waere eine Annahme ueber den Vergleich.
    """
    f = kontext_fenster(text, sections, budget)
    if f is None:
        return {"n_total": None, "n_treatment": None, "n_control": None,
                "n_per_condition": None, "zitate": [], "fenster": None,
                "grund": "kein Kontextfenster"}
    treffer = read_sample_mentions(text, f.start, f.end)
    # Nur an Teilnehmer-/Stichprobenwort gebundene Zahlen begruenden eine
    # Gesamtzahl. Eine blosse "N ="-Angabe ist eine gezaehlte Menge, keine
    # Stichprobe - sie wird als Zitat gefuehrt, aber nicht uebernommen.
    totals = {t.n_total for t in treffer
              if t.art == "total" and t.n_total and t.stark}
    schwach = {t.n_total for t in treffer
               if t.art == "total" and t.n_total and not t.stark}
    pro_arm = [t for t in treffer if t.art == "per_condition"]
    splits = [t for t in treffer if t.art == "split"]
    gruende: List[str] = []

    n_total = None
    if len(totals) == 1:
        n_total = totals.pop()
    elif len(totals) > 1:
        gruende.append(
            "mehrere Gesamtzahlen im Kontextfenster (%s)"
            % ", ".join(str(v) for v in sorted(totals)))
    elif schwach:
        gruende.append(
            "nur schwache N-Angaben ohne Teilnehmerwort (%s)"
            % ", ".join(str(v) for v in sorted(schwach))
            if len(schwach) > 1 else
            "nur eine schwache N-Angabe ohne Teilnehmerwort (%s)"
            % ", ".join(str(v) for v in sorted(schwach)))
    if not treffer:
        gruende.append("keine Fallzahl im Kontextfenster")

    n_treatment = n_control = None
    if len(splits) == 1:
        n_treatment, n_control = splits[0].n_treatment, splits[0].n_control
    elif len(splits) > 1:
        gruende.append("mehrere Armaufteilungen (%d)" % len(splits))

    n_pro_arm = None
    if len(pro_arm) == 1:
        n_pro_arm = pro_arm[0].n_total
    elif len(pro_arm) > 1:
        werte = {p.n_total for p in pro_arm}
        if len(werte) == 1:
            n_pro_arm = werte.pop()
        else:
            gruende.append("mehrere Zahlen pro Bedingung (%s)"
                           % ", ".join(str(v) for v in sorted(werte)))

    return {
        "n_total": n_total, "n_treatment": n_treatment,
        "n_control": n_control, "n_per_condition": n_pro_arm,
        "zitate": [t.als_dict() for t in treffer],
        "fenster": f.als_dict(),
        "grund": "; ".join(gruende),
    }


# Gedruckte Bedingungszahl (09.12.2026): "assigned to 1 of 12 conditions".
# Nur Ziffern zaehlen - "four treatment conditions" ist keine gedruckte Zahl.
_BEDINGUNGEN = re.compile(
    r"\bassigned\s+to\s+1\s+of\s+(\d{1,2})\s+conditions", re.I)
# Gedrucktes faktorielles Design: "2 x 2 x 3 design" (auch mit U+00D7).
_DESIGN = re.compile(r"\b(\d{1,2})\s*[\u00d7x]\s*(\d{1,2})"
                     r"(?:\s*[\u00d7x]\s*(\d{1,2}))?\s+design", re.I)


def equal_split_sample(text: str, sections: Optional[Sequence[dict]] = None,
                       budget: int = DEFAULT_BUDGET) -> dict:
    """Gedrucktes Gesamt-N **und** gedruckte Bedingungszahl k - oder warum nicht.

    Das ist die Zutat fuer `n_source='derived_equal_split'`: aus N und k folgt
    N/k je Bedingung. Beide Groessen brauchen einen verifizierten Span, und k
    wird zusaetzlich gegen ein gedrucktes faktorielles Design geprueft (S003:
    "1 of 12 conditions in a 2 x 2 x 3 design" - 2*2*3 = 12). Widerspricht die
    Bedingungszahl dem Design, wird abgestanden statt addiert.

    Die Gleichheit der Bedingungen steht **nicht** im Text: sie ist die
    Annahme, die `equal_split_arms` ausrechnet und die den Lauf zur
    Sensitivitaet macht.
    """
    aus = {"n_total": None, "n_quote": "", "n_start": -1, "n_end": -1,
           "k": None, "k_quote": "", "k_start": -1, "k_end": -1,
           "n_per_condition": None, "design": [], "grund": ""}
    gruende: List[str] = []
    body = text or ""

    treffer = [t for t in read_sample_mentions(body, 0, len(body))
               if t.art == "total" and t.stark and t.n_total]
    werte = {t.n_total for t in treffer}
    if len(werte) == 1:
        erste = treffer[0]
        aus.update({"n_total": erste.n_total, "n_quote": erste.quote,
                    "n_start": erste.start, "n_end": erste.end})
    elif len(werte) > 1:
        gruende.append("mehrere gedruckte Gesamtzahlen (%s)"
                       % ", ".join(str(v) for v in sorted(werte)))
    else:
        gruende.append("keine gedruckte Gesamtzahl")

    bedingungen = list(_BEDINGUNGEN.finditer(body))
    zahlen = {int(m.group(1)) for m in bedingungen}
    if len(zahlen) == 1:
        m = bedingungen[0]
        aus.update({"k": int(m.group(1)), "k_quote": m.group(0),
                    "k_start": m.start(), "k_end": m.end()})
    elif len(zahlen) > 1:
        gruende.append("mehrere gedruckte Bedingungszahlen (%s)"
                       % ", ".join(str(v) for v in sorted(zahlen)))
    else:
        gruende.append("keine gedruckte Bedingungszahl")

    aus["design"] = sorted({"x".join(g for g in m.groups() if g)
                            for m in _DESIGN.finditer(body)})
    produkte = set()
    for m in _DESIGN.finditer(body):
        produkt = 1
        for g in m.groups():
            if g:
                produkt *= int(g)
        produkte.add(produkt)
    if aus["k"] and produkte and aus["k"] not in produkte:
        gruende.append("Bedingungszahl %d widerspricht dem gedruckten Design "
                       "(%s)" % (aus["k"], ", ".join(sorted(aus["design"]))))

    if not gruende and aus["n_total"] and aus["k"]:
        arme = equal_split_arms(aus["n_total"], aus["k"])
        if arme:
            aus["n_per_condition"] = arme[0]
    aus["grund"] = "; ".join(gruende)
    return aus


def vererbungs_gate(studie: dict, zeilen: Sequence[dict],
                    studien_pro_quelle: int = 1,
                    quellen_der_studie: int = 1,
                    sensitivitaet: bool = False) -> dict:
    """Darf die Stichprobe dieser Studie auf ihre Effektzeilen?

    Erlaubt nur, wenn **alle** Bedingungen belegt sind:

    * genau eine Studie fuer die Quelle und genau eine Quelle fuer die Studie -
      sonst ist "die Stichprobe dieser Zeile" nicht bestimmt;
    * beide Armzahlen gedruckt (`n_treatment` und `n_control`, aus einer
      ausdruecklichen Aufteilung, nicht aus einer Zahl pro Bedingung);
    * ein verifiziertes Zitat als Beleg;
    * keine Zeile traegt schon eine andere Armzahl (Widerspruch = abstinieren);
    * eine **abgeleitete** Armzahl (`derived_equal_split`) nur, wenn der Lauf
      ausdruecklich eine Sensitivitaet ist, und nur mit beiden Belegen (N und k).
    """
    gruende: List[str] = []
    if studien_pro_quelle > 1:
        gruende.append("%d Studien teilen sich diese Quelle" % studien_pro_quelle)
    if quellen_der_studie > 1:
        gruende.append("%d Quellen gehoeren zu dieser Studie"
                       % quellen_der_studie)
    herkunft = str(studie.get("n_source") or "").strip().lower()
    nt, nc = studie.get("n_treatment"), studie.get("n_control")
    if herkunft == "derived_equal_split":
        # Die Arme stehen nicht in der Studie, sie folgen aus N und k.
        arme = equal_split_arms(studie.get("n_total"), studie.get("n_k"))
        nt, nc = arme if arme else (None, None)
        if not str(studie.get("n_k_quote") or "").strip():
            gruende.append("abgeleitete Armzahl ohne Beleg fuer die "
                           "Gruppenzahl k")
        if not nt:
            gruende.append("abgeleitete Armzahl ohne gedrucktes N und k")
    if not nt or not nc:
        gruende.append("keine gedruckte Armaufteilung")
    quote = str(studie.get("n_quote") or "")
    if herkunft == "table_reported" and not str(
            studie.get("n_header_quote") or "").strip():
        gruende.append("Tabellen-Armzahl ohne Kopfzeilen-Beleg")
    if not quote:
        gruende.append("kein Zitatbeleg fuer die Fallzahl")
    if herkunft == "derived_equal_split" and not sensitivitaet:
        gruende.append("abgeleitete Armzahl (N/k) - nur in der Sensitivitaet")
    for zeile in zeilen:
        alt_t = zeile.get("n_treatment")
        alt_c = zeile.get("n_control")
        if alt_t or alt_c:
            if nt and alt_t and int(alt_t) != int(nt):
                gruende.append("Zeile %s traegt schon n_treatment=%s"
                               % (zeile.get("id", "?"), alt_t))
                break
            if nc and alt_c and int(alt_c) != int(nc):
                gruende.append("Zeile %s traegt schon n_control=%s"
                               % (zeile.get("id", "?"), alt_c))
                break
    return {"erlaubt": not gruende, "gruende": gruende,
            "n_treatment": nt if not gruende else None,
            "n_control": nc if not gruende else None,
            "zeilen": [z.get("id") for z in zeilen]}


def inherit_arm_counts(db, study_id: str, dry_run: bool = True,
                       sensitivitaet: bool = False,
                       nur_ids: Sequence[str] = ()) -> dict:
    """Verebt die Stichprobe einer Studie an ihre Effektzeilen (mit Gate).

    Schreibt nur, was `vererbungs_gate` erlaubt, und nur in Zeilen ohne
    Armzahl. Die Herkunft steht in `meta_studies` (`n_quote` +
    `n_quote_start`/`n_quote_end`), nicht als Zahl ohne Beleg: die Studie ist
    die Eigentuemerin der Stichprobe, die Effektzeile erbt sie.

    `sensitivitaet=True` ist die einzige Freigabe fuer eine abgeleitete
    Armzahl (N/k). Die Zeile traegt die Herkunft dann selbst, damit das
    Pooling sie im Hauptlauf wieder verweigert - die Vererbung oeffnet keinen
    stillen Weg in den Hauptpool.

    `nur_ids` begrenzt die Vererbung auf benannte Zeilen (leer = alle). Eine
    abgeleitete Armzahl ist eine Aussage ueber **eine** Bedingung; fuer einen
    Vergleich, der mehrere Bedingungen zusammenfasst, ist sie nicht belegt.
    Wer die Ableitung nur fuer bestimmte Reports will, nennt sie hier.
    """
    from .studies import get_study_sample

    studie = get_study_sample(db, study_id) or {}
    source_id = str(studie.get("source_id") or "")
    zeilen = [dict(r) for r in db.get_study_effects(source_id=source_id)] \
        if source_id else []
    if nur_ids:
        erlaubt = set(nur_ids)
        zeilen = [z for z in zeilen if z.get("id") in erlaubt]
    with db._conn() as conn:
        studien = conn.execute(
            "SELECT COUNT(*) FROM meta_publications WHERE source_id = ?",
            (source_id,)).fetchone()[0] if source_id else 0
        quellen = conn.execute(
            "SELECT COUNT(DISTINCT source_id) FROM meta_publications "
            "WHERE study_id = ?", (study_id,)).fetchone()[0]
    gate = vererbungs_gate(studie, zeilen, int(studien or 1),
                           int(quellen or 1), sensitivitaet=sensitivitaet)
    herkunft = str(studie.get("n_source") or "").strip().lower()
    geschrieben = 0
    if gate["erlaubt"] and not dry_run:
        with db._conn() as conn:
            for zeile in zeilen:
                if zeile.get("n_treatment") or zeile.get("n_control"):
                    continue
                conn.execute(
                    "UPDATE study_effects SET n_treatment = ?, n_control = ?, "
                    "n_source = ? WHERE id = ? "
                    "AND COALESCE(n_treatment, 0) = 0 "
                    "AND COALESCE(n_control, 0) = 0",
                    (gate["n_treatment"], gate["n_control"], herkunft,
                     zeile["id"]))
                geschrieben += 1
    return {"studie": study_id, "quelle": source_id,
            "zeilen": len(zeilen), "gate": gate, "geschrieben": geschrieben,
            "herkunft": herkunft, "dry_run": bool(dry_run)}


# ---------------------------------------------------------------------------
# Tabellen-Armzahlen (Teil C, 08.12.2026)
#
# Der PDF-Textlayer druckt Tabellen als Zeilen, aber er verschiebt die
# Zeilenschilder: in S002 steht das "N" auf der p-Wert-Zeile, und die
# Armzahlen stehen zwei Zeilen tiefer ohne Schild. Wer das Schild liest,
# speichert `n = 0.50`. Dieser Leser liest deshalb die **Spalten** (Kopfzeile)
# und die **ganzzahlige Zeile**, nie das Schild.
# ---------------------------------------------------------------------------

# Tabellenunterschrift im Textlayer: "Table A.2: Study 1 Balance Check".
_TABELLE = re.compile(r"^\s*Table\s+([A-Z]?\.?\s*\d+[a-z]?)\s*[:.]\s*(.*)$")
_N_SCHILD = re.compile(r"^\s*N\b")
# Zellentrenner im Textlayer sind Spaltenluecken, keine einzelnen Leerzeichen.
_ZELLE = re.compile(r"\s{2,}")
_STATLABEL = {"p", "pvalue", "p-value", "p-value.", "sig", "significance"}


def _zeilen_mit_span(text: str):
    """(Zeile ohne Zeilenende, Offset) - damit jeder Beleg einen Span hat."""
    pos = 0
    for roh in (text or "").splitlines(keepends=True):
        yield roh.rstrip("\r\n"), pos
        pos += len(roh)


def _span(zeile: str, offset: int):
    """(Zitat, start, ende) einer Zeile, ohne Rand-Leerraum."""
    quote = zeile.strip()
    if not quote:
        return "", -1, -1
    start = offset + (len(zeile) - len(zeile.lstrip()))
    return quote, start, start + len(quote)


def _zahl_zelle(token: str):
    """'1272.00' -> 1272; '0.50' -> None (kein Zaehlwert); '-' -> None."""
    roh = token.strip().rstrip(",")
    if not roh:
        return None
    if re.fullmatch(r"\d{1,3}(?:,\d{3})+", roh):
        return int(roh.replace(",", ""))
    ganz = re.fullmatch(r"(\d+)(?:\.0+)?", roh)
    if ganz:
        return int(ganz.group(1))
    return None


def _hat_bruch(token: str) -> bool:
    """Echte Dezimalzelle (0.50, 2.63) - das ist keine Fallzahl."""
    treffer = re.fullmatch(r"\d+\.(\d+)", token.strip())
    return bool(treffer) and treffer.group(1).strip("0") != ""


def _konzepte(text: str) -> List[str]:
    """Welche Arme ein Textstueck benennt - alle, nicht den ersten Treffer.

    Genau darum geht es: "AI/Human persuasion" benennt **zwei** Arme und darf
    nicht als ein Arm durchgehen. Darum wird gesammelt und spaeter `len == 1`
    verlangt.
    """
    t = " " + str(text or "").strip().lower().replace("-", "_") + " "
    treffer: List[str] = []
    if "placebo" in t or "control" in t:
        treffer.append("placebo")
    if "teacher" in t:
        treffer.append("teacher")
    if "in_the_loop" in t:
        treffer.append("in_the_loop")
    if "assistant" in t or "chatbot" in t or re.search(r"\bai\b", t):
        treffer.append("assistant")
    if "human" in t:
        treffer.append("human")
    return sorted(set(treffer))


def _zeitpunkt(text: str) -> str:
    """Zeitpunkt eines Vergleichs aus dem gedruckten Textstueck."""
    t = str(text or "").lower()
    if "immediate" in t:
        return "immediate"
    if re.search(r"long[- ]?term|week|month|later|follow[- ]?up", t):
        return "long_term"
    return ""


# Gedruckte Abschnittsueberschrift: "Study 1", "1.5 Covariate Balance Check".
# Nur solche Zeilen duerfen eine Tabelle oder eine Effektzeile an eine Studie
# binden - die normalisierte `population`-Spalte darf es nicht.
_UEBERSCHRIFT_NR = re.compile(r"^\d{1,2}(?:\.\d{1,2})*\s+[A-Z]")
_UEBERSCHRIFT_STUDIE = re.compile(r"^study\s+\d+$", re.I)
_MAX_UEBERSCHRIFT = 90


def _ist_ueberschrift(zeile: str) -> bool:
    """Kurze Zeile ohne Satzende, numeriert oder "Study N"."""
    s = str(zeile or "").strip()
    if not s or len(s) > _MAX_UEBERSCHRIFT:
        return False
    if s.endswith((".", ",", ";", ":")):
        return False
    return bool(_UEBERSCHRIFT_NR.match(s) or _UEBERSCHRIFT_STUDIE.match(s))


def _studiennummern(text: str) -> List[str]:
    """Alle gedruckten Studiennummern eines Textstuecks, ohne Dubletten."""
    return sorted(set(re.findall(r"\bstudy\s*(\d)\b", str(text or ""), re.I)))


def ueberschrift_ueber(text: str, start: int) -> Optional[dict]:
    """Die naechste gedruckte Ueberschrift ueber `start`, mit geprueftem Span.

    Das ist der Beleg, der die `population`-Spalte ersetzt: die Studie einer
    Effektzeile steht in der Ueberschrift, unter der ihr Zitat gedruckt ist -
    nicht in einem vom Extraktor normalisierten Feld.
    """
    if not text or start is None or int(start) < 0:
        return None
    for zeile, offset in reversed(list(_zeilen_mit_span(text[:int(start)]))):
        if not _ist_ueberschrift(zeile):
            continue
        quote, q_start, q_end = _span(zeile, offset)
        if not quote or text[q_start:q_end] != quote:
            continue
        return {"quote": quote, "start": q_start, "end": q_end,
                "studie": (_studiennummern(quote) or [""])[0]}
    return None


def _zitat_treffer(text: str, quote: str, start: int):
    """(start, ende) des Zitats an `start`; Zeilenumbrueche duerfen abweichen."""
    if not text or not quote or start is None or int(start) < 0:
        return None
    muster = re.compile(r"\s+".join(re.escape(teil) for teil in quote.split()))
    treffer = muster.match(text, int(start))
    if not treffer:
        return None
    return treffer.start(), treffer.end()


def _zeitpunkt_gedruckt(quote: str, zeitpunkt: str) -> bool:
    """Steht der Zeitpunkt, den die Zeile nennt, auch in ihrem Zitat?"""
    t = str(quote or "").lower()
    if zeitpunkt == "immediate":
        return bool(re.search(r"immediate|post[- ]treatment|right after", t))
    if zeitpunkt == "long_term":
        return bool(re.search(r"week|month|later|follow[- ]?up|long[- ]?term", t))
    return False


def zeilen_beleg(text: str, zeile: dict) -> dict:
    """Was eine Effektzeile gedruckt belegt: Zitat, Ueberschrift, Studie.

    Drei Belege, jeder gegen den Text geprueft:

    1. das Zitat steht an `quote_start` (Leerraum darf abweichen);
    2. die Ueberschrift ueber dem Zitat nennt die Studie (`Study 1`,
       `1.5 Covariate Balance Check` unter `1 Study 1`);
    3. der Zeitpunkt, den die Zeile nennt, steht in ihrem Zitat.

    Fehlt einer, bleibt die Zeile ohne Tabellen-Armzahl. Die normalisierte
    `population`-Spalte wird hier bewusst nicht gelesen.
    """
    aus = {"erlaubt": False, "gruende": [], "studie": "", "zeitpunkt": "",
           "ueberschrift": None, "zitat_start": -1, "zitat_ende": -1}
    quote = str(zeile.get("quote") or "")
    start = int(zeile.get("quote_start") or -1)
    treffer = _zitat_treffer(text or "", quote, start)
    if treffer is None:
        aus["gruende"].append("Zitat steht nicht an quote_start im Text")
        return aus
    aus["zitat_start"], aus["zitat_ende"] = treffer
    kopf = ueberschrift_ueber(text or "", treffer[0])
    aus["ueberschrift"] = kopf
    im_zitat = _studiennummern(quote)
    in_zeile = _studiennummern(kopf["quote"]) if kopf else []
    if im_zitat and in_zeile and im_zitat != in_zeile:
        aus["gruende"].append("Zitat und Ueberschrift nennen verschiedene "
                              "Studien (%s / %s)" % (",".join(im_zitat),
                                                      ",".join(in_zeile)))
    studien = in_zeile or im_zitat
    if not studien:
        aus["gruende"].append("weder Zitat noch Ueberschrift nennen die Studie")
    elif len(studien) > 1:
        aus["gruende"].append("mehrere Studien in Zitat/Ueberschrift (%s)"
                              % ",".join(studien))
    else:
        aus["studie"] = studien[0]
    zeit = _zeitpunkt(str(zeile.get("time_point") or ""))
    if not zeit:
        aus["gruende"].append("Zeile nennt ihren Zeitpunkt nicht")
    elif not _zeitpunkt_gedruckt(quote, zeit):
        aus["gruende"].append("Zeitpunkt steht nicht im Zitat der Zeile")
    else:
        aus["zeitpunkt"] = zeit
    aus["erlaubt"] = not aus["gruende"]
    return aus


def table_arm_counts(text: str) -> Dict[str, List[dict]]:
    """Armzahlen aus Tabellen lesen: `{"tabellen": [...], "abgelehnt": [...]}`.

    Eine Tabelle zaehlt nur, wenn **beides** belegt ist: eine Kopfzeile, die
    die Bedingungen benennt, und eine Zeile mit lauter positiven Ganzzahlen in
    ebenso vielen Zellen. Alles andere landet in `abgelehnt` mit Grund - eine
    abgelehnte Tabelle ist ein Befund, keine Ausnahme.
    """
    zeilen = list(_zeilen_mit_span(text))
    tabellen: List[dict] = []
    abgelehnt: List[dict] = []
    for i, (zeile, offset) in enumerate(zeilen):
        if not _TABELLE.match(zeile):
            continue
        befund = _tabelle_aus_block(zeile.strip(), offset,
                                    zeilen[i + 1:i + 40], text)
        (tabellen if befund.get("werte") else abgelehnt).append(befund)
    return {"tabellen": tabellen, "abgelehnt": abgelehnt}


def _tabelle_aus_block(caption: str, caption_start: int, block,
                       text: str = "") -> dict:
    """Eine Tabelle pruefen: Ueberschrift, Kopfzeile, Zahlenzeile."""
    kopf = ueberschrift_ueber(text, caption_start)
    basis = {"caption": caption, "caption_start": caption_start,
             "ueberschrift": kopf,
             "beleg": caption + (" | " + kopf["quote"] if kopf else ""),
             "studie": "", "zeitpunkt": "",
             "kopf_quote": "", "kopf_start": -1, "kopf_end": -1,
             "werte_quote": "", "werte_start": -1, "werte_end": -1,
             "bedingungen": [], "werte": [], "konzepte": {},
             "verschoben": False, "grund": ""}
    studien = {"caption": _studiennummern(caption),
               "ueberschrift": _studiennummern(kopf["quote"]) if kopf else []}
    if any(len(v) > 1 for v in studien.values()):
        basis["grund"] = "mehrere Studien in Ueberschrift oder Tabellenkopf"
        return basis
    gefunden = {v[0] for v in studien.values() if v}
    if len(gefunden) > 1:
        basis["grund"] = ("Ueberschrift und Tabellenkopf nennen verschiedene "
                          "Studien (%s / %s)"
                          % (studien["ueberschrift"], studien["caption"]))
        return basis
    if gefunden:
        basis["studie"] = gefunden.pop()
    zeiten = {"caption": _zeitpunkt(caption),
              "ueberschrift": _zeitpunkt(kopf["quote"]) if kopf else ""}
    zeiten = {k: v for k, v in zeiten.items() if v}
    if len(set(zeiten.values())) > 1:
        basis["grund"] = ("Ueberschrift und Tabellenkopf nennen verschiedene "
                          "Zeitpunkte")
        return basis
    if zeiten:
        basis["zeitpunkt"] = next(iter(zeiten.values()))

    # Die Kopfzeile darf im Textlayer umgebrochen sein: in S002 endet die
    # Zeile bei "human", "placebo   P-value" steht in der naechsten. Deshalb
    # werden bis zu drei Folgezeilen als Fortsetzung angeboten; welche Variante
    # gilt, entscheidet die Spaltenzahl der Zahlenzeile, nicht die Zeilenlaenge.
    varianten: List[dict] = []
    for idx, (zeile, offset) in enumerate(block):
        zellen = [z for z in _ZELLE.split(zeile.strip()) if z]
        if len(zellen) < 3:
            continue
        if any(_zahl_zelle(z) is not None for z in zellen):
            continue          # Zahlenzeile, nicht der Kopf
        labels = _labels(zellen)
        if len(labels) < 2:
            continue
        gesammelt = list(labels)
        quote, start, ende = _span(zeile, offset)
        varianten.append({"labels": list(gesammelt), "quote": quote,
                          "start": start, "end": ende})
        for weile, woffset in block[idx + 1:idx + 4]:
            wzellen = [z for z in _ZELLE.split(weile.strip()) if z]
            if not wzellen or re.search(r"\d", weile):
                break
            wlabels = _labels(wzellen)
            if not wlabels:
                break
            gesammelt = gesammelt + wlabels
            varianten.append({"labels": list(gesammelt), "quote": quote,
                              "start": start, "end": ende})
        break
    if not varianten:
        basis["grund"] = "keine Kopfzeile mit Bedingungsspalten"
        return basis
    if any(z.endswith("-") for z in varianten[0]["labels"]):
        basis["grund"] = ("Kopfzeile abgeschnitten (%s)"
                          % ", ".join(varianten[0]["labels"]))
        return basis

    n_schild = False
    for zeile, offset in block:
        if zeile is not None and _N_SCHILD.match(zeile):
            n_schild = True
            continue
        zellen = [z for z in _ZELLE.split(zeile.strip()) if z]
        if not zellen or re.search(r"[A-Za-z]{2,}", zeile):
            continue
        if any(_hat_bruch(z) for z in zellen):
            continue           # Dezimalzeile: keine Fallzahlen
        zahlen = [w for w in (_zahl_zelle(z) for z in zellen)
                  if w is not None]
        if len(zahlen) < 3 or any(not 50 <= w <= 20000 for w in zahlen):
            continue
        gewaehlt = _kopf_variante(varianten, len(zahlen))
        if gewaehlt is None:
            continue           # Spaltenzahl passt zu keiner Kopfzeile
        quote, start, ende = _span(zeile, offset)
        basis.update({
            "kopf_quote": gewaehlt["quote"], "kopf_start": gewaehlt["start"],
            "kopf_end": gewaehlt["end"],
            "werte_quote": quote, "werte_start": start, "werte_end": ende,
            "bedingungen": gewaehlt["labels"], "werte": zahlen,
            "verschoben": n_schild,
            "konzepte": {b: _konzepte(b)[0] for b in gewaehlt["labels"]},
        })
        return basis
    basis["grund"] = "keine ganzzahlige Stichprobenzeile zur Kopfzeile"
    return basis


def _labels(zellen: Sequence[str]) -> List[str]:
    """Spaltenlabels einer Kopfzeile, ohne die Statistikspalte."""
    return [z.strip() for z in zellen
            if z.strip() and z.strip().rstrip(".").lower() not in _STATLABEL]


def _kopf_variante(varianten: List[dict], n: int):
    """Welche Kopfzeilen-Variante passt zu n Zahlenspalten?

    Zwei Faelle sind belegt: `len == n` (die Kopfzeile beginnt bei der ersten
    Bedingung) und `len == n + 1` (links steht eine Zeilenlabel-Spalte, in S002
    `pre_gun_rights`). Mehr Labels heisst: es ist keine Armzahlen-Tabelle.
    """
    for variante in varianten:
        labels = list(variante["labels"])
        if len(labels) == n + 1:
            if _konzepte(labels[0]):
                continue      # nicht unterscheidbar, welche Spalte das Label ist
            labels = labels[1:]
        if len(labels) != n:
            continue
        if any(z.endswith("-") for z in labels):
            continue
        normal = [z.lower().replace("_", " ") for z in labels]
        if len(set(normal)) != len(normal):
            continue          # Bedingung doppelt genannt
        konzepte = [_konzepte(z) for z in labels]
        if any(len(k) != 1 for k in konzepte):
            continue          # ein Label nennt keinen oder mehrere Arme
        if len({k[0] for k in konzepte}) != len(konzepte):
            continue          # zwei Labels meinen denselben Arm
        return {"labels": labels, "quote": variante["quote"],
                "start": variante["start"], "end": variante["end"]}
    return None


def tabellen_armpaar(tabelle: dict, vergleich: str):
    """(arm1, arm2, n1, n2, grund) eines Vergleichs in einer Tabelle."""
    if not tabelle.get("werte"):
        return None, None, None, None, tabelle.get("grund") or "keine Tabelle"
    seiten = re.split(r"\s+vs\.?\s+", str(vergleich or ""), flags=re.I)
    if len(seiten) != 2:
        return None, None, None, None, "Vergleich nennt nicht genau zwei Arme"
    konzepte_je_seite = []
    for seite in seiten:
        gefunden = _konzepte(seite)
        if len(gefunden) != 1:
            return None, None, None, None, (
                "Vergleichsseite '%s' nennt %d Arme"
                % (seite.strip()[:40], len(gefunden)))
        konzepte_je_seite.append(gefunden[0])
    if konzepte_je_seite[0] == konzepte_je_seite[1]:
        return None, None, None, None, "beide Vergleichsseiten meinen denselben Arm"
    paare: Dict[str, List[str]] = {}
    for bedingung, konzept in (tabelle.get("konzepte") or {}).items():
        paare.setdefault(konzept, []).append(bedingung)
    werte = dict(zip(tabelle["bedingungen"], tabelle["werte"]))
    arme: List[str] = []
    for konzept in konzepte_je_seite:
        treffer = paare.get(konzept) or []
        if len(treffer) != 1:
            return None, None, None, None, (
                "Arm '%s' steht nicht (eindeutig) in der Kopfzeile" % konzept)
        arme.append(treffer[0])
    return arme[0], arme[1], werte[arme[0]], werte[arme[1]], ""


def equal_split_arms(n_total, k):
    """Gleiche Aufteilung als **Annahme**: N/k je Gruppe, ohne Rundung.

    Das ist keine Lesung, sondern die dokumentierte Unterstellung, dass alle
    k Gruppen gleich gross sind. Sie bleibt deshalb aus dem Hauptlauf
    (`n_source='derived_equal_split'`) und traegt bewusst einen Float: aus
    5198 und k=4 folgt 1299.5, nicht 1300.
    """
    try:
        gesamt, gruppen = int(n_total), int(k)
    except (TypeError, ValueError):
        return None
    if gesamt <= 0 or gruppen < 2:
        return None
    je = gesamt / gruppen
    return je, je


def inherit_table_arm_counts(db, study_id: str, text: Optional[str] = None,
                            dry_run: bool = True) -> dict:
    """Armzahlen aus einer gedruckten Tabelle an die passenden Zeilen.

    Drei Bedingungen, sonst bleibt die Zeile, wie sie ist:

    1. der Vergleich der Zeile nennt genau zwei Arme, die in der Kopfzeile
       stehen ("AI/Human persuasion vs Placebo" nennt drei - abstinieren);
    2. die Zeile belegt Studie und Zeitpunkt **gedruckt**: die Ueberschrift
       ueber ihrem Zitat nennt die Studie, ihr Zitat nennt den Zeitpunkt. Die
       normalisierte `population`-Spalte zaehlt dafuer nicht (seit 09.12.2026);
    3. genau eine Tabelle passt auf Studie und Zeitpunkt (S002 druckt A.2
       sofort und A.3 langfristig - ohne Zeitpunkt waere es geraten);
    4. die Zeile traegt noch keine Armzahl und keine Herkunft.
    """
    from .studies import get_study_sample

    studie = get_study_sample(db, study_id) or {}
    source_id = str(studie.get("source_id") or "")
    if text is None and source_id:
        zeile = None
        if hasattr(db, "get_source_text_for_source"):
            zeile = db.get_source_text_for_source(source_id)
        if zeile:
            text = db.read_source_text(zeile.get("id") or "")
    befunde = table_arm_counts(text or "")
    zeilen = [dict(r) for r in db.get_study_effects(source_id=source_id)] \
        if source_id else []
    vererbt: List[dict] = []
    abgestanden: List[dict] = []
    for zeile in zeilen:
        if zeile.get("n_treatment") or zeile.get("n_control"):
            abgestanden.append({"id": zeile.get("id"),
                                "grund": "Zeile traegt schon eine Armzahl"})
            continue
        if str(zeile.get("n_source") or "").strip():
            abgestanden.append({"id": zeile.get("id"),
                                "grund": "Zeile traegt schon eine Herkunft"})
            continue
        beleg = zeilen_beleg(text or "", zeile)
        if not beleg["erlaubt"]:
            abgestanden.append({"id": zeile.get("id"),
                                "grund": "; ".join(beleg["gruende"])})
            continue
        kandidaten = [t for t in befunde["tabellen"]
                      if t["studie"] == beleg["studie"]
                      and t["zeitpunkt"] == beleg["zeitpunkt"]]
        if len(kandidaten) != 1:
            abgestanden.append({"id": zeile.get("id"),
                                "grund": ("%d Tabellen passen auf Study %s / %s"
                                          % (len(kandidaten), beleg["studie"],
                                             beleg["zeitpunkt"]))})
            continue
        arm1, arm2, n1, n2, grund = tabellen_armpaar(
            kandidaten[0], str(zeile.get("comparison") or ""))
        if grund:
            abgestanden.append({"id": zeile.get("id"), "grund": grund})
            continue
        vererbt.append({"id": zeile.get("id"), "n_treatment": n1,
                        "n_control": n2, "arme": [arm1, arm2],
                        "tabelle": kandidaten[0]["caption"][:60],
                        "beleg": {"zitat_start": beleg["zitat_start"],
                                  "zitat_ende": beleg["zitat_ende"],
                                  "ueberschrift": (beleg["ueberschrift"] or {}
                                                   ).get("quote", ""),
                                  "tabelle": kandidaten[0]["beleg"]}})
    if vererbt and not dry_run:
        with db._conn() as conn:
            for eintrag in vererbt:
                conn.execute(
                    "UPDATE study_effects SET n_treatment = ?, n_control = ?, "
                    "n_source = 'table_reported' WHERE id = ? "
                    "AND COALESCE(n_treatment, 0) = 0 "
                    "AND COALESCE(n_control, 0) = 0 "
                    "AND COALESCE(n_source, '') = ''",
                    (eintrag["n_treatment"], eintrag["n_control"],
                     eintrag["id"]))
    return {"studie": study_id, "quelle": source_id,
            "tabellen": befunde["tabellen"],
            "abgelehnte_tabellen": befunde["abgelehnt"],
            "zeilen": len(zeilen), "vererbt": vererbt,
            "abgestanden": abgestanden, "dry_run": bool(dry_run)}


# ---------------------------------------------------------------------------
# Gedruckte 2x2-Ereigniszeilen (10.12.2026)
#
# Was hier gelesen wird, ist eine Zeile, in der **beide** Zellen eines Arms
# gedruckt stehen: `12/300` oder `12 of 300`. Das ist die Primaerdatenform
# jeder dichotomen Metaanalyse. Die Funktionen kennen kein Krankheitswort und
# kein Medikament: welche Woerter das Outcome benennen, kommt aus der PICO des
# Laufs (`outcome_begriffe`). Ohne diese Woerter wird nur die Naehe zur
# Tabellenform geprueft, nie ein Themenwort angenommen.
#
# Jeder Beleg ist ein Zeichenbereich im uebergebenen Text; ohne
# `text[start:end] == quote` gibt es keinen Beleg.
# ---------------------------------------------------------------------------

_PAAR_2X2 = re.compile(r"\b(\d{1,4})\s*(?:/|of|von)\s*(\d{1,4})\b", re.I)


# Satzgrenze nur bei Punkt/Strichpunkt vor Weissraum: `10.3 %` bleibt heil.
_SATZ = re.compile(r"(?:(?![.;]\s)[^\n])+")

_PROSA_PAAR = re.compile(
    r"(?<![\d.,])(\d{1,4})\s*(?:/|\s+of\s+|\s+von\s+)\s*(\d{2,5})(?![\d.,])")


def ereignisse_prosa(text: str, begriffe: Dict[str, List[str]],
                     max_laenge: int = 400) -> List[dict]:
    """2x2-Zahlen aus dem Ergebnistext lesen - `12/116 vs 24/116`.

    Viele RCTs drucken die Fallzahlen im Text statt in einer Tabelle. Gelesen
    wird nur, was ohne Annahme dasteht:

    * eine Zeile (Satz) mit dem Outcome-Wort,
    * genau zwei Paare `E/N` mit `0 < E <= N`,
    * beide Armwoerter in derselben Zeile.

    Die Armzuordnung folgt der **Satzreihenfolge**: das Paar, das zuerst
    steht, gehoert zu dem Arm, der zuerst genannt ist. Das ist eine
    Leseordnung, kein Beweis - deshalb tragen die Treffer `vorschlag: True`
    und eine Herleitung, die der Mensch pruefen muss.
    """
    muster = outcome_muster(begriffe.get("outcome") or [])
    if muster is None or not text:
        return []
    arm_i = [w for w in (begriffe.get("intervention") or []) if len(w) > 3]
    arm_k = [w for w in (begriffe.get("comparison") or []) if len(w) > 3]
    if not arm_i or not arm_k:
        return []
    aus: List[dict] = []
    # Satzweise lesen: ein Absatz mit 4000 Zeichen enthaelt mehrere Aussagen.
    # Ein Satz, der nicht das Outcome nennt, ist keine Outcome-Zeile.
    for satz in _SATZ.finditer(text):
        zeile = satz.group(0)
        start = satz.start()
        if len(zeile) > max_laenge or not muster.search(zeile):
            continue
        paare = list(_PROSA_PAAR.finditer(zeile))
        if len(paare) != 2:
            continue
        werte = []
        for treffer in paare:
            e, n = int(treffer.group(1)), int(treffer.group(2))
            if e <= 0 or n < 10 or e > n:
                werte = []
                break
            werte.append((e, n))
        if len(werte) != 2:
            continue
        unten = zeile.lower()
        erste_i = min((unten.find(w.lower()) for w in arm_i
                       if unten.find(w.lower()) >= 0), default=-1)
        erste_k = min((unten.find(w.lower()) for w in arm_k
                       if unten.find(w.lower()) >= 0), default=-1)
        if erste_i < 0 or erste_k < 0:
            continue
        # Nur die Satzreihenfolge entscheidet, welches Paar welcher Arm ist.
        (x1, n1), (x2, n2) = werte
        if erste_i < erste_k:
            e1, n1_, e2, n2_ = x1, n1, x2, n2
        else:
            e1, n1_, e2, n2_ = x2, n2, x1, n1
        quelle = zeile.strip()
        aus.append({
            "e1": e1, "n1": n1_, "e2": e2, "n2": n2_, "quote": quelle,
            "start": start + zeile.find(quelle),
            "ende": start + zeile.find(quelle) + len(quelle),
            "art": "prosa", "vorschlag": True,
            "herleitung": ("Zahlen aus dem Ergebnistext: %d/%d gegen %d/%d; "
                           "Armreihenfolge aus der Satzreihenfolge (%s vor %s) "
                           "- Armnamen und Zuordnung pruefen"
                           % (e1, n1_, e2, n2_,
                              arm_i[0] if erste_i < erste_k else arm_k[0],
                              arm_k[0] if erste_i < erste_k else arm_i[0])),
        })
    return aus


def outcome_muster(begriffe: Sequence[str]) -> Optional[re.Pattern]:
    """Regex aus den Outcome-Woertern der PICO - oder None ohne Woerter.

    Die Woerter kommen aus dem Protokoll des Laufs, nicht aus diesem Modul.
    Nur Woerter ab vier Zeichen zaehlen; ein Abkuerzungstoken wie `AAD` bleibt
    ganz, damit es nicht auf `aad` in einem Fremdwort passt.
    """
    teile: List[str] = []
    for begriff in begriffe or ():
        for wort in re.split(r"\W+", str(begriff or "")):
            # Zwei Zeichen zaehlen nur als Abkuerzung (`IQ`), sonst nie.
            if len(wort) < 2 or (len(wort) == 2 and not wort.isupper()):
                continue
            if len(wort) <= 4 and wort.isupper():
                teile.append(r"\b" + re.escape(wort) + r"\b")
            elif len(wort) >= 4:
                teile.append(r"\b" + re.escape(wort))
    if not teile:
        return None
    # Dubletten entfernen, Reihenfolge erhalten.
    return re.compile("|".join(dict.fromkeys(teile)), re.I)


def _outcome_nah(zeilen: Sequence[str], index: int,
                 muster: Optional[re.Pattern], radius: int = 3) -> bool:
    """Steht ein Outcome-Wort in dieser Zeile oder direkt daneben?"""
    if muster is None:
        return True          # ohne PICO-Woerter keine Naehepruefung
    for j in range(max(0, index - radius), min(len(zeilen), index + radius + 1)):
        if muster.search(zeilen[j]):
            return True
    return False


def gedruckte_2x2(text: str, outcome_begriffe: Sequence[str] = (),
                  bis_zeilen: int = 3, nur_paare: bool = False) -> List[dict]:
    """Zeilen mit gedruckten 2x2-Zahlen, jede mit verifiziertem Span.

    Gelesen wird eine Zeile, die zwei `Ereignisse/N`-Paare traegt, oder (ohne
    `nur_paare`) eine Zahlenzeile mit mindestens vier ganzen Zahlen bis
    `bis_zeilen` Zeilen unter einem Outcome-Wort (Tabellenform: die Kopfzeile
    nennt das Outcome, die Zeilen darunter tragen die Zellen).

    Das ist eine **Anwesenheitspruefung**, keine Zuordnung: welche Zahl welcher
    Arm ist, entscheidet die Doppellektuere mit ihrem eigenen Zitat.
    """
    body = text or ""
    muster = outcome_muster(outcome_begriffe)
    treffer: List[dict] = []
    letzte_outcome = -99
    for index, (zeile, offset) in enumerate(_zeilen_mit_span(body)):
        if muster is not None and muster.search(zeile):
            letzte_outcome = index
        if not zeile.strip():
            continue
        nah = (index - letzte_outcome) <= bis_zeilen
        if not (_outcome_nah([zeile], 0, muster) or nah):
            continue
        paare = []
        for a, b in _PAAR_2X2.findall(zeile):
            ereignis, arm = int(a), int(b)
            if 10 <= arm <= 5000 and 0 <= ereignis <= arm:
                paare.append([ereignis, arm])
        quote, start, ende = _span(zeile, offset)
        if not quote or body[start:ende] != quote:
            continue
        if len(paare) >= 2:
            treffer.append({"art": "paar", "zeile": quote[:200],
                            "quote": quote, "start": start, "end": ende,
                            "paare": paare[:4],
                            "direkt": bool(muster and muster.search(zeile)),
                            "verifiziert": True})
            continue
        if nur_paare or not nah:
            continue
        zahlen = [int(x) for x in re.findall(r"\b\d{1,4}\b", zeile)]
        if len(zahlen) >= 4:
            treffer.append({"art": "tabelle", "zeile": quote[:200],
                            "quote": quote, "start": start, "end": ende,
                            "zahlen": zahlen[:8],
                            "direkt": bool(muster and muster.search(zeile)),
                            "verifiziert": True})
    return treffer


# Gedruckte Korrelation: `r = .30`, `r = 0.30`, `r(405) = -.19`, `r = −0.2`.
# Nur das Symbol r mit Gleichheitszeichen und Dezimalwert unter 1; `R2` und
# `r2` sind keine Korrelation und bleiben draussen.
# v2 (Vorregistrierung detektor_vorregistrierung.md): auch Spearman `rs`,
# `r_s` und `ρ`.
_KORRELATION = re.compile(
    r"(?<![A-Za-z0-9])(?:r(?:_?s)?|\u03c1)\s*(?:\(\s*\d{1,6}\s*\))?\s*=\s*[-−–]?\s*0?\.\d{1,3}")


# Caption einer Korrelationstabelle und eine Tabellenzeile mit Dezimalwert
# unter 1 (`|IQ|IQ percentile|0.299 **|0.186 **`, PMC5175510 Table 5).
# Die Caption *beginnt* mit der Korrelation (optional `Table 5.`); ein Satz,
# der Korrelationen nur erwaehnt, oeffnet keine Tabelle.
_KORRELATIONS_KOPF = re.compile(
    r"^\s*(?:Table\s+\d+[.:]?\s*)?(?:(?:Pearson|Spearman|Bivariate|Zero-order|"
    r"Partial|Inter)[- ]?)*correlation", re.I)
_KORRELATIONS_WORT = re.compile(r"correlat", re.I)
# Eine Zelle, die nur einen Koeffizienten traegt: `0.299 **`, `-.19*`, `.45`.
_KOEFFIZIENT_ZELLE = re.compile(
    r"^\s*[-\u2212\u2013]?0?\.\d{2,3}\s*\**\s*[\u2020\u2021a-c]?\s*$")


def gedruckte_korrelationen(text: str,
                            outcome_begriffe: Sequence[str] = (),
                            bis_zeilen: int = 15) -> List[dict]:
    """Zeilen mit gedruckter Korrelation r, jede mit verifiziertem Span.

    Gegenstueck zu `gedruckte_2x2` fuer beobachtende Fragen: eine Kohorte
    druckt `r = .30` oder eine Korrelationstabelle, keine
    `Ereignisse/N`-Paare. Tabellenform: eine Zeile mit `|` und Dezimalwerten
    bis `bis_zeilen` Zeilen unter einer Zeile, die `correlat...` nennt.
    Auch das ist nur eine **Anwesenheitspruefung**; was korreliert wird,
    entscheidet die Doppellektuere und danach das Zieltor.
    """
    body = text or ""
    muster = outcome_muster(outcome_begriffe)
    treffer: List[dict] = []
    letzter_kopf = -99
    kopf_text = ""
    zeilen = list(_zeilen_mit_span(body))

    def caption_vor_tabelle(index: int, zeile: str) -> bool:
        """v2: kurze Zeile mit `correlat` direkt (<= 2 Zeilen) vor einer
        Tabelle - `Means, standard deviations, and intercorrelations`
        (PMC9583534). Ein Fliesstextsatz ohne Tabelle danach zaehlt nicht."""
        if len(zeile.strip()) > 250 or not _KORRELATIONS_WORT.search(zeile):
            return False
        for nr in range(index + 1, min(index + 3, len(zeilen))):
            if not zeilen[nr][0].lstrip().startswith("|"):
                continue
            # Die Tabelle muss nach Korrelationen aussehen: mindestens drei
            # Koeffizientenzellen, sonst traegt ein p-Wert (`0.06`) sie.
            zellen = 0
            for folge, _ in zeilen[nr:nr + 30]:
                if not folge.lstrip().startswith("|"):
                    break
                zellen += sum(1 for z in folge.split("|")
                              if _KOEFFIZIENT_ZELLE.match(z))
            return zellen >= 3
        return False

    for index, (zeile, offset) in enumerate(zeilen):
        werte = _KORRELATION.findall(zeile)
        art = "korrelation"
        if not werte and "|" not in zeile and (
                _KORRELATIONS_KOPF.search(zeile)
                or caption_vor_tabelle(index, zeile)):
            letzter_kopf = index
            kopf_text = zeile.strip()[:300]
            continue
        if (not werte and "|" in zeile
                and index - letzter_kopf <= bis_zeilen):
            werte = [z.strip() for z in zeile.split("|")
                     if _KOEFFIZIENT_ZELLE.match(z)]
            art = "korrelationstabelle"
        if not werte:
            continue
        quote, start, ende = _span(zeile, offset)
        if not quote or body[start:ende] != quote:
            continue
        treffer.append({"art": art, "zeile": quote[:200],
                        "quote": quote, "start": start, "end": ende,
                        "kopf": kopf_text if art == "korrelationstabelle" else "",
                        "werte": [w.replace(" ", "") for w in werte[:6]],
                        "direkt": bool(muster and muster.search(zeile)),
                        "verifiziert": True})
    return treffer


def zwei_mal_zwei_beleg(text: str, ev_t: int, ev_c: int, n_t: int, n_c: int,
                        outcome_begriffe: Sequence[str] = (),
                        maximum: int = 5) -> List[dict]:
    """Gedruckte Wertzeile und Kopfzeile als Beleg fuer eine 2x2-Tafel.

    Ein Modell zitiert lieber den Satz als die Tabelle, und ein Satz mit
    doppelten Leerzeichen reproduziert nicht zeichengleich. Die Zahlen sind
    aber gedruckt: hier wird die Zeile gesucht, die beide Ereigniszahlen
    traegt, und die Kopfzeile darueber, die beide Armzahlen traegt. Beide
    Stellen werden gegen den Text geprueft.

    Rueckgabe je Treffer: `quote`, `start`, `kopf`, `kopf_start`. Ohne Treffer
    gibt es keinen Beleg - dann bleibt die Zeile draussen.
    """
    body = text or ""
    if not body:
        return []
    zeilen = body.splitlines(keepends=True)
    offs, pos = [], 0
    for zeile in zeilen:
        offs.append(pos)
        pos += len(zeile)
    roh = [z.rstrip("\n\r") for z in zeilen]
    muster = outcome_muster(outcome_begriffe)
    treffer: List[dict] = []

    def passt(quote: str, start: int) -> bool:
        return bool(quote) and body[start:start + len(quote)] == quote

    # Form 1: die Zeile traegt beide Arme selbst ("26/330 (7.9%) vs. 54/324").
    for i, zeile in enumerate(zeilen):
        paare = [(int(a), int(b)) for a, b in _PAAR_2X2.findall(zeile)]
        if (ev_t, n_t) not in paare or (ev_c, n_c) not in paare:
            continue
        # Zwei vollstaendige Paare sind fuer sich ein starker Beleg; das
        # Outcome-Wort darf auch in einer entfernten Kopfzeile stehen.
        tabellenzeile = "|" in zeile and n_t >= 5 and n_c >= 5
        if not (_outcome_nah(roh, i, muster, 6) or tabellenzeile):
            continue
        quote = roh[i]
        if passt(quote, offs[i]):
            treffer.append({"quote": quote, "start": offs[i], "kopf": "",
                            "kopf_start": -1, "form": "zeile_mit_beiden_armen"})
            if len(treffer) >= maximum:
                return treffer
    # Form 2: Wertzeile plus Kopfzeile mit den Armzahlen.
    for i, zeile in enumerate(zeilen):
        zahlen = [int(x) for x in re.findall(r"\b\d{1,4}\b", zeile)]
        if ev_t not in zahlen or ev_c not in zahlen:
            continue
        for j in range(max(0, i - 8), i):
            kopf = roh[j]
            kz = [int(x) for x in re.findall(r"\b\d{1,4}\b", kopf)]
            if n_t not in kz or n_c not in kz:
                continue
            if not (_outcome_nah(roh, i, muster) or
                    (muster is not None and muster.search(kopf))):
                continue
            quote, kopf_text = roh[i], kopf.strip()
            if not passt(quote, offs[i]) or not passt(kopf_text, offs[j]):
                continue
            treffer.append({"quote": quote, "start": offs[i],
                            "kopf": kopf_text, "kopf_start": offs[j],
                            "form": "wertzeile_plus_kopfzeile"})
            if len(treffer) >= maximum:
                return treffer
    return treffer


def abgeleitete_2x2_zeile(row: dict, volltext: str = "", text_id: str = "",
                          outcome_begriffe: Sequence[str] = ()):
    """Effektzeile aus einer gedruckten 2x2-Tafel (oder None).

    Warum es diese Zeile gibt: der Extraktor liest die Ereigniszahlen, aber
    nicht jede Studie druckt zusaetzlich eine Odds Ratio. `standardize`
    verlangt einen Effektwert; eine 2x2-Tafel ist aber genau das Material,
    fuer das `convert.g_from_2x2` existiert. Die Zeile traegt den belegten
    Zitatspan der Lesung, die vier gedruckten Zellen und die Umrechnung
    `OR = exp(ln OR)`. Sie ist als `deterministic_2x2` markiert und steht
    damit sichtbar neben den gelesenen Zeilen - nicht an ihrer Stelle.

    Kein Beleg, kein Belegtext: ohne verifizierten Span (oder ohne den
    Tabellenbeleg) gibt es keine Zeile. Nie eine Zahl ohne Stelle.
    """
    from ..models import StudyEffect, now_iso
    from .convert import log_or_from_2x2
    from .extraction import locate_quote

    if None in (row.get("events"), row.get("events_control"),
                row.get("n_treatment"), row.get("n_control")):
        return None
    ev_t, ev_c = int(row["events"]), int(row["events_control"])
    n_t, n_c = int(row["n_treatment"]), int(row["n_control"])
    log_or, var, note = log_or_from_2x2(ev_t, n_t, ev_c, n_c)
    if log_or is None or not var:
        return None
    quote = str(row.get("quote") or "")
    start = int(row.get("quote_start") or -1)
    kopf = ""
    # Ein Zitat, das mitten im Wort beginnt, wird verworfen: `locate_quote`
    # normalisiert und findet solche Stellen nicht idempotent. Statt dessen
    # wird die gedruckte Zeile als Beleg gesucht - sie beginnt an einem
    # Wortanfang.
    mitten_im_wort = bool(volltext) and start > 0 \
        and volltext[start - 1].isalnum()
    if start < 0 or not quote or mitten_im_wort \
            or volltext[start:start + len(quote)] != quote:
        if not volltext:
            return None
        belege = zwei_mal_zwei_beleg(volltext, ev_t, ev_c, n_t, n_c,
                                     outcome_begriffe)
        gewaehlt = None
        for kandidat in belege:
            span = locate_quote(volltext, kandidat["quote"])
            if span and (span.start, span.end) == (
                    kandidat["start"],
                    kandidat["start"] + len(kandidat["quote"])):
                gewaehlt = kandidat
                break
        if gewaehlt is None:
            return None
        quote, start, kopf = gewaehlt["quote"], gewaehlt["start"], \
            gewaehlt["kopf"]
    # Der Span kommt aus DEM Verifikator, den auch `validation.py` benutzt:
    # so kann kein Beleg entstehen, den die Pruefung anders liest.
    if volltext:
        span = locate_quote(volltext, quote)
        if span is None:
            return None
        start = span.start
        quote = volltext[span.start:span.end]
    if start < 0 or not quote or volltext[start:start + len(quote)] != quote:
        return None
    return StudyEffect(
        id="2x2-%s" % row.get("id"),
        source_id=row.get("source_id") or "",
        study_id=row.get("study_id") or "",
        outcome=row.get("outcome") or "",
        outcome_key=row.get("outcome_key") or "",
        comparison=row.get("comparison") or "",
        effect_type="or",
        effect=math.exp(log_or), se=math.sqrt(var),
        se_source="derived_from_2x2", ci_level=0.95,
        n=n_t + n_c, n_treatment=n_t, n_control=n_c,
        events=ev_t, events_control=ev_c,
        raw_value="%d/%d vs. %d/%d" % (ev_t, n_t, ev_c, n_c),
        raw_unit="events_per_arm",
        transformation="OR = exp(ln OR) aus gedruckter 2x2-Tafel",
        design=row.get("design") or "",
        population=row.get("population") or "",
        direction=row.get("direction") or "",
        unit="odds_ratio",
        quote=quote, quote_start=start, quote_end=start + len(quote),
        source_text_id=text_id or row.get("source_text_id") or "",
        section=(kopf or "") + ((" | " + note) if note else ""),
        extractor="meta-2x2/2", extraction_kind="deterministic_2x2",
        extraction_pass=0, disputed=int(row.get("disputed") or 0),
        rejection_reason="",
        confidence="exact", created_at=now_iso(),
    )
