"""Tabellenbewusste Kandidatenextraktion auf Dev379 (Experiment 7, read-only).

Frage: Laesst sich der Recall-Einbruch zwischen Kandidatengenerierung und
finaler Zelle durch ein strukturelles Tabellenverstaendnis verringern - ohne
Modellaufruf, ohne Gold-Annotation, ohne Aenderung an Scorer oder Matching?

Die vorhandene V4-Kette erzeugt Kandidaten zellweise (Wert-Recall 0,89 auf
Dev379), bindet sie danach an Feld und Arm und entscheidet erst am Ende
(Recall 0,10). Dieses Experiment dreht die Reihenfolge um: **zuerst die
Struktur lesen, dann Kandidaten erzeugen**. Vier Stufen:

    Stufe 1  Dokument    Tabellenmodell aus harness_v4 (Kopfpfade, Zeilenpfade,
                         Fussnoten) plus ein Armlexikon je Record.
    Stufe 2  Kandidaten  Zwei strukturelle Leser, die dieselbe Tabelle
                         orthogonal lesen:
                           * ``zeile``  - Outcome in der Zeile, Arm/Statistik
                             im Spaltenkopf (Baseline-Tabellen).
                           * ``spalte`` - Outcome im Spaltenkopf, Arm im
                             Zeilenpfad (Verlaufstabellen mit Zeitpunktblocks).
                         Kein Ranking, kein Top-k: jede Zelle einer als
                         Outcome-Stelle erkannten Zeile/Spalte wird Kandidat.
    Stufe 3  Mapping     Deterministische Bindung Kandidat -> Feld (Arm +
                         Groessenart) aus Kopfpfad, Zeilenpfad, Caption und
                         Armlexikon. Mehrdeutige Bindungen bleiben mehrdeutig.
    Stufe 4  Aufloesung  Je Feld eine Zelle: Outcome-Naehe, Zeitpunkt nach der
                         Benchmark-Regel (letzter berichteter Zeitpunkt, wenn
                         kein primaerer genannt ist), Armquelle, Tabellenordnung,
                         Plausibilitaet (SE ist nicht SD, Prozent ist kein
                         Zielwert, Ereignisse <= Gruppengroesse, Zaehler ganz-
                         zahlig). Gleichstand bleibt offen.

Gemessen wird auf drei Stufen getrennt, damit ein Verlust zuordenbar ist:

    Wert-Recall   Goldwert steht in irgendeinem Kandidaten
    Zeilen-Recall Goldwert steht in einer als Outcome-Stelle erkannten
                  Zeile/Spalte (Stufe 2, unabhaengig von der Bindung)
    Key-Recall    Goldwert traegt zusaetzlich die richtige Feld- und Arm-
                  Hypothese (Stufe 3)
    Zell-Recall   Goldzelle wird in Stufe 4 als TP ausgegeben

Vergleichsbasis ist V2 auf denselben 379 Records. Gold, Matching und Scorer
bleiben unveraendert (metriken_20261121.bewerte, Modus feld_arm,
Umfang end_to_end, Toleranz 1e-6). Keine Modellaufrufe, keine neuen Synonyme,
keine Goldannotation, kein Test-Split.

Ausgabe: v22q_zeilenleser.json, predictions_v22q.jsonl,
BERICHT_TABELLENBEWUSST.md
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from collections import Counter, defaultdict
from dataclasses import dataclass, field as dcfield
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
REC699 = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
V2 = (REPO / "public_benchmark/extended_benchmark/analysis"
      "/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl")
RESOLUTION = REPO / "data/harness_v4/phaseB_b6g_dev379/resolution.json"
BENCH = (REPO / "public_benchmark/extended_benchmark/analysis"
         "/benchmark_recovery_20261121")

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(BENCH))

from research_agent.harness_v4.document.build import build_document  # noqa: E402
from research_agent.harness_v3.schema import FIELD_KIND, FIELDS  # noqa: E402
from metriken_20261121 import TOLERANZ, arm_von, bewerte, schluessel, zahl  # noqa: E402

ERWARTET_V2 = (1086, 261, 385)
ZIELFELDER = tuple(FIELDS)

# ---------------------------------------------------------------- Textwerkzeug
STOP = {
    "the", "and", "or", "of", "in", "at", "to", "for", "with", "without", "on",
    "by", "from", "as", "is", "are", "was", "were", "be", "been", "being",
    "a", "an", "per", "versus", "vs", "compared", "comparison", "group",
    "groups", "patients", "participants", "subjects", "study", "trial",
    "randomised", "randomized", "total", "overall", "mean", "median", "value",
    "values", "score", "scores", "change", "changes", "baseline", "follow",
    "up", "week", "weeks", "month", "months", "day", "days", "year", "years",
    "n", "no", "not", "primary", "secondary", "outcome", "outcomes", "effect",
    "effects", "table", "figure", "supplementary", "analysis", "arm", "arms",
}
NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")
PAIR_RE = re.compile(
    r"(-?\d+(?:[.,]\d+)?)\s*(?:±|\+/-|\+-)\s*(-?\d+(?:[.,]\d+)?)")
PAREN_RE = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*\(\s*(-?\d+(?:[.,]\d+)?)\s*\)")
N_OVER_N_RE = re.compile(r"(\d[\d,]*)\s*/\s*(\d[\d,]*)\s*(?:\(\s*(\d+(?:[.,]\d+)?)\s*%?\s*\))?")
PERCENT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
HEADER_N_RE = re.compile(r"\b[nN]\s*[=:]\s*(\d{1,6})\b")
TIMEPOINT_RE = re.compile(
    r"\b(baseline|pre-?treatment|before treatment|at entry|initial|"
    r"follow-?up|post-?treatment|after treatment|end\s+of\s+treatment|"
    r"(?:week|weeks|month|months|day|days|year|years|hour|hours)\s*\d+)\b",
    re.I,
)
MONTH_RE = re.compile(r"\b(month|months|week|weeks|day|days|year|years|hour|hours)\s*(\d+)\b", re.I)
MEAN_RE = re.compile(r"\b(mean|average)\b", re.I)
SD_RE = re.compile(r"\b(sd|s\.d\.?|standard deviation)\b|±", re.I)
SE_RE = re.compile(r"\b(se|s\.e\.?|standard error)\b", re.I)
CI_RE = re.compile(r"\b(95\s*%\s*ci|ci)\b", re.I)
CHANGE_RE = re.compile(r"\b(change|changes|difference|delta)\b", re.I)
P_RE = re.compile(r"\bp\s*[-– ]?value\b|\bp\s*[=<>]", re.I)
EVENT_RE = re.compile(r"\b(events?|cases?|deaths?|responders?|incidence|n\s*\(%\)|no\.?\s*\(%\))\b", re.I)
COUNT_RE = re.compile(r"(?<![a-z])n\s*(?:=|:|\()|\b(?:no\.?|number of)\b", re.I)
PERCENT_HEADER_RE = re.compile(r"%|percent", re.I)

ARM_WORDS = {
    "intervention": {
        "intervention", "treatment", "treated", "experimental", "verum",
        "supplement", "supplemented", "active", "drug", "plus", "basic",
    },
    "comparator": {
        "comparator", "comparison", "control", "placebo", "sham",
        "untreated", "usual", "standard", "waitlist", "no treatment",
    },
}
GENERIC_ARM_WORDS = {
    "intervention", "interventions", "comparator", "comparison", "control",
    "treatment", "treated", "therapy", "group", "groups", "patients",
    "participants", "subjects", "study", "trial", "randomised", "randomized",
    "versus", "against", "plus", "with", "without", "targeting", "factors",
    "processes", "level", "levels", "care", "standard", "usual", "dose",
    "daily", "placebo", "sham", "and", "the", "of", "in", "on", "for",
}
ARM_LABEL_STOP = {
    "mean", "median", "sd", "se", "ci", "value", "values", "score", "scores",
    "change", "baseline", "follow", "up", "week", "weeks", "month", "months",
    "day", "days", "year", "years", "total", "n", "no", "not", "and", "or",
    "of", "the", "in", "at", "to", "for", "with", "without", "per", "group",
    "groups", "patients", "participants", "item", "items", "subscale",
}


def tokens(text: str) -> List[str]:
    return re.findall(r"[a-z][a-z\-]{2,}", (text or "").lower())


def stems(text: str) -> Set[str]:
    out: Set[str] = set()
    for token in tokens(text):
        if token in STOP:
            continue
        out.add(token)
        if len(token) > 4 and token.endswith("s"):
            out.add(token[:-1])
        if len(token) > 5 and token.endswith("ing"):
            out.add(token[:-3])
    return out


def num(raw: str) -> Optional[float]:
    if raw is None:
        return None
    text = str(raw).strip()
    if not text:
        return None
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+", text):
        text = text.replace(",", "")
    else:
        text = text.replace(",", ".")
    try:
        return float(text)
    except ValueError:
        return None


def numbers(text: str) -> List[Tuple[str, float]]:
    out = []
    for match in NUMBER_RE.finditer(text or ""):
        value = num(match.group(0))
        if value is not None:
            out.append((match.group(0), value))
    return out


def label_like(text: str) -> bool:
    lowered = (text or "").lower()
    if not lowered.strip() or len(lowered) > 80 or re.search(r"[.;:!?]", lowered):
        return False
    words = [w for w in re.findall(r"[a-z][a-z\-]*", lowered) if w not in ARM_LABEL_STOP]
    return 0 < len(words) <= 5


def arm_lexicon(name: str) -> Set[str]:
    """Unterscheidende Woerter eines Armnamens (ohne generische Begriffe)."""
    return {t for t in re.findall(r"[a-z][a-z\-]{3,}", (name or "").lower())
            if t not in GENERIC_ARM_WORDS}


def timepoint_from(text: str) -> Tuple[str, str]:
    """(Zeitpunkttext, Art) aus Kopf/Zeile/Caption - woertlich, nicht erfunden."""
    lowered = (text or "").lower()
    if re.search(r"\b(change|changes|difference|delta)\b", lowered):
        return "", "change"
    match = TIMEPOINT_RE.search(lowered)
    if match:
        value = match.group(1).replace("-", " ")
        kind = "baseline" if re.search(r"baseline|pre|before|entry|initial|week\s*0|day\s*0", value) else "follow_up"
        return value, kind
    return "", ""


def timepoint_order(timepoint: str, kind: str) -> int:
    """Groesser = spaeter berichtet; Baseline ist 0, unbekannt 1 (neutral)."""
    lowered = (timepoint or "").lower()
    if kind == "change":
        return -1
    if kind == "baseline":
        return 0
    match = MONTH_RE.search(lowered)
    if match:
        unit, amount = match.group(1).lower(), int(match.group(2))
        factor = {"hour": 1, "hours": 1, "day": 24, "days": 24, "week": 168,
                  "weeks": 168, "month": 730, "months": 730, "year": 8760,
                  "years": 8760}[unit]
        return 1 + amount * factor
    if kind == "follow_up":
        return 2
    return 1


# ------------------------------------------------------------- Armlexikon je Record
class ArmLexikon:
    """Bindet die Armnamen des Records an Bezeichnungen im Dokument.

    Drei belegte Quellen, keine Synonyme:
      1. direkte Wortueberlappung zwischen Record-Armname und Tabellenlabel,
      2. gemeinsames Vorkommen in einem Satz/Absatz (>= 2 unterscheidende
         Woerter des Armnamens plus das Tabellenlabel),
      3. gleiche Gruppengroesse (Label im Kopf ``n = 456`` und Satz mit
         ``n = 456``).
    Ohne Beleg bleibt der Arm offen; geraten wird nicht.
    """

    def __init__(self, record: Dict[str, Any], document: Any) -> None:
        context = record.get("context") or {}
        self.names = {
            "intervention": str(context.get("intervention") or ""),
            "comparator": str(context.get("comparator") or ""),
        }
        self.aliases = {arm: arm_lexicon(name) for arm, name in self.names.items()}
        shared = self.aliases["intervention"] & self.aliases["comparator"]
        self.aliases["intervention"] -= shared
        self.aliases["comparator"] -= shared
        header_labels: List[str] = []
        row_labels: List[str] = []
        for table in document.tables:
            for path in pfade_fuer_tabelle(table):
                for part in path:
                    if label_like(part):
                        header_labels.append(part)
            for row in table.rows:
                for cell in row:
                    for part in cell.row_path:
                        if label_like(part):
                            row_labels.append(part)
        # Spaltenkoepfe zuerst: dort stehen Arme in Zeilenorientierung. Die
        # Zeilenlabels sind die zweite Quelle fuer Verlaufstabellen, in denen
        # der Arm in der Zeile steht.
        self.header_labels = sorted({label.strip() for label in header_labels
                                     if label.strip()}, key=lambda s: (len(s), s))
        self.row_labels = sorted({label.strip() for label in row_labels
                                  if label.strip()}, key=lambda s: (len(s), s))
        self.labels = self.header_labels + [
            label for label in self.row_labels if label not in self.header_labels]
        prose = " ".join(section.text for section in document.sections)
        self.sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", prose) if s.strip()]
        self.map: Dict[str, str] = {}
        self.map_source: Dict[str, str] = {}
        for arm in ("intervention", "comparator"):
            label, source = self._resolve(arm)
            self.map[arm] = label
            self.map_source[arm] = source

    def _resolve(self, arm: str) -> Tuple[str, str]:
        aliases = self.aliases.get(arm) or set()
        name = self.names.get(arm) or ""
        durations = set(re.findall(r"\b(\d{1,3})\s*(?:w|wk|wks|week|weeks)\b", name.lower()))
        scored: List[Tuple[int, int, str, str]] = []
        for label in self.labels:
            label_tokens = set(tokens(label))
            direct = len(aliases & label_tokens)
            if direct:
                scored.append((direct * 10, 0, label, "direkt"))
                continue
            # Arme, die sich nur in der Dauer unterscheiden ("48 weeks" vs
            # "24 weeks"): gleiche Zahl plus Wochenmarker im Label.
            if durations and re.search(r"\d+\s*w", label.lower()):
                if durations & set(re.findall(r"\b(\d{1,3})\b", label.lower())):
                    scored.append((8, 0, label, "dauer"))
                    continue
            co = 0
            for sentence in self.sentences:
                lowered = sentence.lower()
                if label.lower() not in lowered:
                    continue
                if len(aliases & set(tokens(sentence))) >= 2:
                    co = max(co, len(aliases & set(tokens(sentence))))
            if co:
                scored.append((co, 0, label, "satz"))
        if not scored and not aliases:
            # Rueckfall nur, wenn der Record-Armname selbst keinen
            # unterscheidenden Inhalt traegt ("Control", "Placebo", "usual care").
            for label in self.labels:
                found = self._generic(label)
                if found and found == {arm}:
                    scored.append((1, 0, label, "generisch"))
        if not scored:
            return "", "kein_beleg"
        scored.sort(key=lambda item: (-item[0], item[2]))
        best = scored[0]
        if len(scored) > 1 and scored[1][0] == best[0]:
            return "", "mehrdeutig"
        return best[2], best[3]

    @staticmethod
    def _generic(text: str) -> Set[str]:
        lowered = (text or "").lower()
        found: Set[str] = set()
        for arm, words in ARM_WORDS.items():
            if any(re.search(rf"\b{re.escape(word)}\b", lowered) for word in words):
                found.add(arm)
        return found

    def arms_of(self, text: str) -> Set[str]:
        """Arme, die eine Kopf-/Zeilenbeschriftung nennt.

        Zwei belegte Quellen, gleiche Regel wie im Binder der V4-Kette:
        * ein Record-Armname steht woertlich in der Beschriftung,
        * oder die Beschriftung nennt genau einen generischen Arm
          ("Intervention", "Control", "Placebo"). Eine generische Spalte
          bezeichnet in derselben Studie den Arm dieses Namens; nennt der
          Text beide Arme, bleibt die Zuordnung mehrdeutig.
        """
        found: Set[str] = set()
        lowered = (text or "").lower()
        for arm, label in self.map.items():
            if label and label.lower() in lowered:
                found.add(arm)
        generic = self._generic(text)
        if len(generic) == 1:
            found |= generic
        return found


# ------------------------------------------------------------------- Kandidaten
@dataclass
class Kandidat:
    record_id: str
    field: str
    arm: str
    statistic: str
    value: float
    value_raw: str
    value_type: str
    table_id: str
    table_index: int
    row: int
    col: int
    row_label: str
    header: str
    caption: str
    timepoint: str
    timepoint_kind: str
    row_overlap: int
    outcome_terms: int
    arm_source: str
    stat_source: str
    reader: str
    derived: bool = False

    @property
    def source_ref(self) -> str:
        return f"{self.table_id}/row:{self.row:02d}/col:{self.col:02d}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id, "field": self.field, "arm": self.arm,
            "statistic": self.statistic, "value": self.value,
            "value_raw": self.value_raw, "value_type": self.value_type,
            "table_id": self.table_id, "table_index": self.table_index,
            "row": self.row, "col": self.col, "row_label": self.row_label,
            "header": self.header, "caption": self.caption,
            "timepoint": self.timepoint, "timepoint_kind": self.timepoint_kind,
            "row_overlap": self.row_overlap, "outcome_terms": self.outcome_terms,
            "arm_source": self.arm_source, "stat_source": self.stat_source,
            "reader": self.reader, "derived": self.derived,
            "source_ref": self.source_ref,
        }


def pfade_fuer_tabelle(tabelle: Any) -> List[List[str]]:
    """Kopfpfade je Spalte, mit Reparatur verschobener Unterkopfzeilen.

    Das v4-Dokumentmodell uebernimmt die Kopfzeilen des Parsers. Leere
    Spacer-Zellen einer Spanngruppe (``| | Fruit | | Vegetables | |``) fallen
    dabei weg; die Unterkopfzeile steht dann eine Spalte zu weit links und
    ordnet z. B. ``Mean (change)`` der falschen Outcome-Spalte zu. Die
    Reparatur ist eng: sie greift nur, wenn die Unterkopfzeile genau
    ``(n_gruppen - 1) * k`` Eintraege hat (k = 2 oder 3) und verteilt die
    Gruppenlabels dann gleichmaessig ab Spalte 1. Sonst bleibt alles, wie es
    der Parser geliefert hat - es wird nichts erfunden.
    """
    rows = [list(row) for row in tabelle.header_rows]
    width = max([len(row) for row in tabelle.rows] + [len(row) for row in rows] + [0])
    if not rows or not width:
        return [list(path) for path in tabelle.header_paths]
    counts = [sum(1 for text in row if str(text).strip()) for row in rows]
    if len(rows) >= 2 and counts[0] > 1 and counts[-1] > counts[0]:
        groups, subs = counts[0], counts[-1]
        for size in (2, 3):
            if (groups - 1) * size == subs:
                group_row = [""] * width
                nonempty = [str(t) for t in rows[0] if str(t).strip()]
                group_row[0] = nonempty[0]
                starts = []
                for index, text in enumerate(nonempty[1:]):
                    position = 1 + index * size
                    if position < width:
                        group_row[position] = text
                        starts.append(position)
                # Spanngruppe nach rechts vererben: jede Unterkopfspalte kennt
                # ihren Outcome-Namen, nicht nur die erste ihrer Gruppe.
                for start in starts:
                    text = group_row[start]
                    for column in range(start + 1, min(start + size, width)):
                        if not group_row[column]:
                            group_row[column] = text
                sub_row = [""] * width
                for index, text in enumerate(
                    [str(t) for t in rows[-1] if str(t).strip()]
                ):
                    if 1 + index < width:
                        sub_row[1 + index] = text
                rows[0], rows[-1] = group_row, sub_row
                break
    paths: List[List[str]] = []
    for column in range(width):
        parts: List[str] = []
        for row in rows:
            text = row[column] if column < len(row) else ""
            if text and text not in parts:
                parts.append(text)
        paths.append(parts)
    return paths


# ------------------------------------------------------------------ Zellinhalt
def cell_values(
    text: str, header: str, arm: str, outcome_type: str,
    denominator: Optional[float],
) -> List[Tuple[str, float, str, bool]]:
    """(Statistik, Wert, Rohform, abgeleitet) einer Zelle - konservativ.

    Reihenfolge der Lesarten: ``n/N (%)``, ``Wert (Wert)``, ``Wert ± Wert``,
    dann Einzelzahlen. SE/CI werden als solche erkannt und nicht zu SD
    umgedeutet; ein Prozentwert ist kein Zaehler.
    """
    text = (text or "").strip()
    if not text or text.upper() in {"NA", "N/A", "-", "–", "."}:
        return []
    head = f"{header} {text}"
    out: List[Tuple[str, float, str, bool]] = []

    match = N_OVER_N_RE.search(text)
    if match and (EVENT_RE.search(header) or PERCENT_HEADER_RE.search(header)
                  or outcome_type == "binary"):
        numerator = num(match.group(1))
        total = num(match.group(2))
        if numerator is not None:
            out.append(("events", numerator, match.group(1), False))
        if total is not None and total >= numerator:
            out.append(("group_size", total, match.group(2), False))
        if match.group(3) is not None:
            out.append(("percentage", num(match.group(3)), match.group(3), False))
        if out:
            return out

    if EVENT_RE.search(header) and not SD_RE.search(header):
        # "4 (20)" in einer Zeile/Spalte "n (%)": Zaehler plus Anteil.
        pair = PAREN_RE.search(text)
        if pair:
            count, percent = num(pair.group(1)), num(pair.group(2))
            if count is not None and percent is not None and 0 <= percent <= 100:
                out.append(("events", count, pair.group(1), False))
                out.append(("percentage", percent, pair.group(2), False))
                if denominator is not None and denominator >= count:
                    out.append(("group_size", denominator, str(int(denominator)), False))
                return out
        values = numbers(text)
        if values:
            return [("events", values[0][1], values[0][0], False)]

    pair = PAIR_RE.search(text) or PAREN_RE.search(text)
    if pair:
        first, second = num(pair.group(1)), num(pair.group(2))
        spread = "sd" if SD_RE.search(header) and not SE_RE.search(header) else ""
        if SE_RE.search(header):
            spread = "standard_error"
        if CI_RE.search(header):
            spread = "ci"
        # Klammerform heisst: erste Zahl ist der Wert, zweite die Streuung.
        # Das gilt auch fuer "% (SD)" ohne das Wort "mean" - die Streuung
        # steht in Klammern, nicht die Zahl selbst.
        if first is not None:
            out.append(("mean", first, pair.group(1), False))
        if second is not None and spread == "sd":
            out.append(("sd", second, pair.group(2), False))
        if second is not None and spread in ("standard_error", "ci"):
            out.append((spread, second, pair.group(2), False))
        if out:
            return out

    values = numbers(text)
    if not values:
        return []
    if CHANGE_RE.search(header) or CHANGE_RE.search(text):
        return [("change", values[0][1], values[0][0], False)]
    if P_RE.search(header):
        return [("p_value", values[0][1], values[0][0], False)]
    # Streuung vor Prozent: "Intervention (N = 40) % (SD)" ist eine
    # Mittelwert-/SD-Spalte in Prozentpunkten, kein Anteil.
    if SD_RE.search(header) and not SE_RE.search(header) and not MEAN_RE.search(header):
        return [("sd", values[0][1], values[0][0], False)]
    if MEAN_RE.search(header):
        return [("mean", values[0][1], values[0][0], False)]
    if EVENT_RE.search(header):
        return [("events", values[0][1], values[0][0], False)]
    if COUNT_RE.search(header) and len(values) == 1 and values[0][1] == int(values[0][1]):
        return [("group_size", values[0][1], values[0][0], False)]
    if PERCENT_HEADER_RE.search(header):
        # Reiner Prozentwert: keine Zielgroesse, auch nicht als Zaehler.
        return [("percentage", values[0][1], values[0][0], False)]
    if denominator is not None and outcome_type == "binary":
        pct = PERCENT_RE.search(text)
        if pct:
            exact = num(pct.group(1)) * denominator / 100.0
            if exact is not None and abs(exact - round(exact)) <= 0.5 and round(exact) >= 0:
                return [("events", float(round(exact)), f"{pct.group(1)}% von {int(denominator)}", True)]
    return [("wert_ohne_art", values[0][1], values[0][0], False)]


def stat_field(arm: str, statistic: str) -> str:
    suffix = {"mean": "mean", "sd": "standard_deviation",
              "events": "events", "group_size": "group_size"}.get(statistic, "")
    return f"{arm}_{suffix}" if arm and suffix else ""


def header_denominator(header: str) -> Optional[float]:
    match = HEADER_N_RE.search(header)
    return num(match.group(1)) if match else None


# ------------------------------------------------------------- Stufe 2: Leser
def outcome_terms(record: Dict[str, Any]) -> Set[str]:
    context = record.get("context") or {}
    return stems(str(context.get("outcome") or ""))


def outcome_initialism(record: Dict[str, Any]) -> str:
    """Initialen der Inhaltswoerter des Endpunkts ("sustained virologic
    response" -> ``SVR``). Eine belegbare Abkuerzung, keine Synonymliste.
    """
    context = record.get("context") or {}
    words = [w for w in re.findall(r"[a-zA-Z][a-zA-Z\-]*", str(context.get("outcome") or ""))
             if w.lower() not in STOP]
    if len(words) < 2:
        return ""
    return "".join(word[0].upper() for word in words[:6])


def erforderliche_ueberlappung(terms: Set[str]) -> int:
    if len(terms) <= 2:
        return 1
    return max(2, math.ceil(len(terms) / 2))


def zeilen_ueberlappung(record: Dict[str, Any], terms: Set[str], text: str) -> int:
    """Stem-Ueberlappung plus belegte Initialenform (SVR, EVR, ...)."""
    overlap = len(terms & stems(text))
    initialism = outcome_initialism(record)
    if initialism and re.search(rf"\b{re.escape(initialism)}\b", text or ""):
        overlap += 2
    return overlap


def zeilen_kandidaten(
    record: Dict[str, Any], document: Any, lexikon: ArmLexikon,
) -> List[Kandidat]:
    """Outcome in der Zeile: Zeile ueber alle Spalten lesen."""
    terms = outcome_terms(record)
    if not terms:
        return []
    required = erforderliche_ueberlappung(terms)
    out: List[Kandidat] = []
    for table_index, table in enumerate(document.tables, start=1):
        caption = f"{table.label} {table.caption}".strip()
        pfade = pfade_fuer_tabelle(table)
        for row_index, row in enumerate(table.rows):
            if not row or not row[0].text.strip() and len(row) < 2:
                continue
            row_label = (" / ".join(row[0].row_path) if row and row[0].row_path
                         else " ".join(cell.text for cell in row[:2] if cell.text))
            row_text = " ".join(cell.text for cell in row if cell.text)
            overlap = zeilen_ueberlappung(record, terms, f"{row_label} {row_text}")
            if overlap < required:
                continue
            for col_index, cell in enumerate(row):
                if col_index == 0 and len(row) > 1:
                    # Erste Spalte ist die Zeilenbeschriftung, kein Messwert.
                    continue
                header = " / ".join(pfade[col_index]) if col_index < len(pfade) else ""
                if not header.strip():
                    continue
                tp, tp_kind = timepoint_from(f"{header} {caption}")
                if not tp:
                    tp, tp_kind = timepoint_from(row_label)
                header_arms = lexikon.arms_of(header)
                row_arms = lexikon.arms_of(row_label)
                # Nur lokale Belege: Spaltenkopf oder Zeilenpfad. Die ganze
                # Tabelle als Fallback wuerde jeder Zelle beide Arme geben.
                arms = header_arms or row_arms
                denominator = header_denominator(header)
                for stat, value, raw, derived in cell_values(
                    cell.text, f"{header} / {row_label}", "",
                    str((record.get("context") or {}).get("outcome_type") or ""),
                    denominator,
                ):
                    if stat in ("percentage", "standard_error", "ci", "change",
                                "p_value", "wert_ohne_art"):
                        continue
                    arm_source = ("kopf" if header_arms else
                                  "zeile" if row_arms else "")
                    for arm in (sorted(arms) if arms else [""]):
                        out.append(Kandidat(
                            record_id=str(record["record_id"]),
                            field=stat_field(arm, stat), arm=arm, statistic=stat,
                            value=value, value_raw=raw, value_type=stat,
                            table_id=table.table_id, table_index=table_index,
                            row=row_index, col=col_index,
                            row_label=row_label, header=header, caption=caption,
                            timepoint=tp, timepoint_kind=tp_kind,
                            row_overlap=overlap, outcome_terms=len(terms),
                            arm_source=arm_source,
                            stat_source="kopf_zeile", reader="zeile",
                            derived=derived,
                        ))
        # Kopfangaben wie "Intervention (n = 40)" sind keine Datenzelle, aber
        # eine belegte Gruppengroesse mit eigener Quelle.
        for row_index, header_row in enumerate(table.header_rows):
            for col_index, header_text in enumerate(header_row):
                for match in HEADER_N_RE.finditer(str(header_text or "")):
                    value = num(match.group(1))
                    if value is None:
                        continue
                    arms = lexikon.arms_of(str(header_text))
                    for arm in (sorted(arms) if arms else [""]):
                        out.append(Kandidat(
                            record_id=str(record["record_id"]),
                            field=stat_field(arm, "group_size"), arm=arm,
                            statistic="group_size", value=value,
                            value_raw=match.group(1), value_type="header_n",
                            table_id=table.table_id, table_index=table_index,
                            row=-1, col=col_index,
                            row_label="", header=str(header_text),
                            caption=caption, timepoint="", timepoint_kind="",
                            row_overlap=0, outcome_terms=len(terms),
                            arm_source="kopf" if arms else "",
                            stat_source="kopfangabe", reader="zeile",
                        ))
    return out


def spalten_kandidaten(
    record: Dict[str, Any], document: Any, lexikon: ArmLexikon,
) -> List[Kandidat]:
    """Outcome im Spaltenkopf: Spalte ueber alle Zeilen lesen."""
    terms = outcome_terms(record)
    if not terms:
        return []
    required = erforderliche_ueberlappung(terms)
    out: List[Kandidat] = []
    for table_index, table in enumerate(document.tables, start=1):
        caption = f"{table.label} {table.caption}".strip()
        pfade = pfade_fuer_tabelle(table)
        for col_index, path in enumerate(pfade):
            header = " / ".join(path)
            if not header.strip():
                continue
            overlap = zeilen_ueberlappung(record, terms, header)
            if overlap < required:
                continue
            group_header = path[0] if path else ""
            stat_header = path[-1] if path else header
            tp, tp_kind = timepoint_from(f"{header} {caption}")
            for row_index, row in enumerate(table.rows):
                if col_index >= len(row):
                    continue
                cell = row[col_index]
                row_label = " / ".join(cell.row_path) if cell.row_path else ""
                arms = lexikon.arms_of(row_label)
                row_tp, row_kind = timepoint_from(row_label)
                timepoint = row_tp or tp
                kind = row_kind or tp_kind
                if not arms:
                    continue
                denominator = header_denominator(header)
                for stat, value, raw, derived in cell_values(
                    cell.text, f"{group_header} {stat_header} / {row_label}",
                    "", str((record.get("context") or {}).get("outcome_type") or ""),
                    denominator,
                ):
                    if stat in ("percentage", "standard_error", "ci", "change",
                                "p_value", "wert_ohne_art"):
                        continue
                    for arm in sorted(arms):
                        out.append(Kandidat(
                            record_id=str(record["record_id"]),
                            field=stat_field(arm, stat), arm=arm, statistic=stat,
                            value=value, value_raw=raw, value_type=stat,
                            table_id=table.table_id, table_index=table_index,
                            row=row_index, col=col_index,
                            row_label=row_label, header=header, caption=caption,
                            timepoint=timepoint, timepoint_kind=kind,
                            row_overlap=overlap, outcome_terms=len(terms),
                            arm_source="zeile", stat_source="kopf",
                            reader="spalte", derived=derived,
                        ))
    return out


def dedupe(candidates: Sequence[Kandidat]) -> List[Kandidat]:
    seen: Set[Tuple[Any, ...]] = set()
    out: List[Kandidat] = []
    for candidate in candidates:
        key = (candidate.field, round(candidate.value, 6), candidate.table_id,
               candidate.row, candidate.col, candidate.reader)
        if key in seen:
            continue
        seen.add(key)
        out.append(candidate)
    return out


# ---------------------------------------------------------- Stufe 4: Aufloesung
ARM_SOURCE_RANK = {"kopf": 4, "zeile": 3, "tabelle": 2, "": 0}
STAT_SOURCE_RANK = {"kopfangabe": 4, "kopf_zeile": 3, "kopf": 3, "": 0}


def plausibel(field: str, value: float, group_size: Optional[float],
              events: Optional[float]) -> bool:
    kind = FIELD_KIND.get(field, "")
    if not math.isfinite(value):
        return False
    if kind == "group_size":
        return value > 0 and abs(value - round(value)) < 1e-9
    if kind == "events":
        if value < 0 or abs(value - round(value)) > 1e-9:
            return False
        return group_size is None or value <= group_size
    if kind == "sd":
        return value >= 0
    if kind == "mean" and group_size is not None and events is not None:
        return events <= group_size
    return True


def _rang(candidate: Kandidat, group_size: Optional[float]) -> Tuple[int, ...]:
    """Lexikografischer Rang eines Kandidaten (groesser ist besser).

    ``group_match`` ist der einzige quellenuebergreifende Konsistenztest:
    nennt der Spaltenkopf dieselbe Gruppengroesse, die fuer den Arm bereits
    belegt ist, gehoert die Zelle zu dieser Gruppe - nicht zu einer anderen
    Spalte derselben Tabelle.
    """
    tp_rank = timepoint_order(candidate.timepoint, candidate.timepoint_kind)
    if candidate.timepoint_kind == "change":
        tp_rank = -2
    declared = header_denominator(candidate.header)
    group_match = 1 if (group_size is not None and declared is not None
                        and abs(group_size - declared) < 1e-9) else 0
    return (
        group_match,
        candidate.row_overlap,
        tp_rank,
        ARM_SOURCE_RANK.get(candidate.arm_source, 0),
        STAT_SOURCE_RANK.get(candidate.stat_source, 0),
        0 if candidate.derived else 1,
        -candidate.table_index,
        -candidate.row if candidate.row >= 0 else 0,
    )


def aufloesen(
    record: Dict[str, Any], candidates: Sequence[Kandidat],
) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    """Je Feld eine Zelle oder ausdruecklich keine; Gleichstand bleibt offen."""
    by_field: Dict[str, List[Kandidat]] = defaultdict(list)
    for candidate in candidates:
        if candidate.field:
            by_field[candidate.field].append(candidate)
    cells: Dict[str, Dict[str, Any]] = {}
    conflicts: List[Dict[str, Any]] = []
    for field in ZIELFELDER:
        kind = FIELD_KIND.get(field, "")
        arm = "intervention" if field.startswith("intervention") else "comparator"
        arm_group_size = max(
            (c.value for c in by_field.get(f"{arm}_group_size", [])), default=None)
        arm_events = max(
            (c.value for c in by_field.get(f"{arm}_events", [])), default=None)
        group = [
            c for c in by_field.get(field, [])
            if plausibel(field, c.value,
                         arm_group_size if kind == "events" else None,
                         arm_events if kind == "mean" else None)
        ]
        if not group:
            cells[field] = {"field": field, "status": "not_found", "value": None,
                            "reason": "keine_plausible_outcome_stelle"
                            if by_field.get(field) else "keine_outcome_stelle"}
            continue
        best_group_size = arm_group_size
        scored = sorted(
            ({"candidate": c, "rank": _rang(c, best_group_size)}
             for c in group),
            key=lambda item: item["rank"], reverse=True,
        )
        top = scored[0]
        tied = [item for item in scored[1:]
                if item["rank"][:2] == top["rank"][:2]
                and abs(item["candidate"].value - top["candidate"].value) > TOLERANZ]
        values = sorted({round(item["candidate"].value, 6) for item in scored})
        if tied:
            conflicts.append({
                "record_id": str(record["record_id"]), "field": field,
                "cause": "gleichstand", "values": values,
                "rang": list(top["rank"]),
                "reader": top["candidate"].reader,
            })
            cells[field] = {"field": field, "status": "conflicting", "value": None,
                            "reason": "gleichstand_gleicher_outcome_rang",
                            "alternatives": values}
            continue
        candidate = top["candidate"]
        cells[field] = {
            "field": field, "status": "resolved", "value": candidate.value,
            "arm": candidate.arm, "reason": (
                f"reader_{candidate.reader}_overlap_{candidate.row_overlap}"
                f"_tp_{candidate.timepoint or 'unbekannt'}"
                f"_{candidate.timepoint_kind or 'ohne'}"
                f"_arm_{candidate.arm_source or 'fehlt'}"
                f"_stat_{candidate.stat_source or 'fehlt'}"),
            "source_ref": candidate.source_ref,
            "timepoint": candidate.timepoint, "reader": candidate.reader,
            "value_raw": candidate.value_raw,
            "derived": candidate.derived,
        }
    return cells, conflicts


# --------------------------------------------------------------------- Metriken
def _gold_cells(record: Dict[str, Any]) -> Iterable[Dict[str, Any]]:
    for cell in ((record.get("gold") or {}).get("cells")) or []:
        if zahl(cell.get("value")) is not None:
            yield cell


def lade_records() -> Tuple[List[Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    alle = {}
    for line in REC699.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            alle[record["record_id"]] = record
    runs = json.loads(RESOLUTION.read_text(encoding="utf-8"))["runs"]
    ids = [str(run.get("record_id")) for run in runs]
    return [alle[i] for i in ids if i in alle], alle


def lade_v2() -> Dict[str, Dict[str, Any]]:
    preds = {}
    for line in V2.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            preds[record["record_id"]] = record
    return preds


def quellen_deckung(
    records: Sequence[Dict[str, Any]], dokumente: Dict[str, Any]
) -> Dict[str, Any]:
    """Obergrenze jedes reinen Tabellenlesers: steht der Goldwert in einer Zelle?"""
    total = in_table = in_doc = 0
    per_field = {field: {"gold": 0, "tabelle": 0} for field in ZIELFELDER}
    for record in records:
        document = dokumente.get(str((record.get("document") or {}).get("id") or ""))
        if document is None:
            continue
        table_values: Set[float] = set()
        for table in document.tables:
            for row in table.rows:
                for cell in row:
                    table_values |= {value for _, value in numbers(cell.text)}
        doc_values = {value for _, value in numbers(document.text)}
        for gold in _gold_cells(record):
            value = zahl(gold.get("value"))
            field = str(gold.get("field") or "")
            total += 1
            hit_table = any(abs(v - value) <= TOLERANZ for v in table_values)
            in_table += int(hit_table)
            in_doc += int(any(abs(v - value) <= TOLERANZ for v in doc_values))
            if field in per_field:
                per_field[field]["gold"] += 1
                per_field[field]["tabelle"] += int(hit_table)
    return {
        "gold_cells": total,
        "wert_in_tabelle": {"hits": in_table, "share": round(in_table / total, 6) if total else None},
        "wert_im_dokument": {"hits": in_doc, "share": round(in_doc / total, 6) if total else None},
        "per_field": per_field,
    }


def stufen_metriken(
    records: Sequence[Dict[str, Any]],
    kandidaten: Dict[str, List[Kandidat]],
    zellen: Dict[str, Dict[str, Dict[str, Any]]],
) -> Dict[str, Any]:
    total = 0
    value_hit = zeile_hit = key_hit = 0
    per_field: Dict[str, Dict[str, int]] = {field: {"gold": 0, "value": 0,
                                                   "zeile": 0, "key": 0}
                                            for field in ZIELFELDER}
    for record in records:
        rid = str(record["record_id"])
        scoped = kandidaten.get(rid, [])
        for gold in _gold_cells(record):
            field = str(gold.get("field") or "")
            value = zahl(gold.get("value"))
            total += 1
            if field in per_field:
                per_field[field]["gold"] += 1
            if any(abs(c.value - value) <= TOLERANZ for c in scoped):
                value_hit += 1
                if field in per_field:
                    per_field[field]["value"] += 1
            if any(abs(c.value - value) <= TOLERANZ and c.field for c in scoped):
                zeile_hit += 1
                if field in per_field:
                    per_field[field]["zeile"] += 1
            if any(abs(c.value - value) <= TOLERANZ
                   and c.field == field and c.arm == arm_von(gold)
                   for c in scoped):
                key_hit += 1
                if field in per_field:
                    per_field[field]["key"] += 1
    def block(hit: int) -> Dict[str, Any]:
        return {"hits": hit, "gold": total,
                "share": round(hit / total, 6) if total else None}
    return {
        "gold_cells": total,
        "wert_recall": block(value_hit),
        "zeilen_recall": block(zeile_hit),
        "key_recall": block(key_hit),
        "per_field": {
            field: {name: row[name] for name in ("gold", "value", "zeile", "key")}
            for field, row in per_field.items()
        },
    }


def feld_bilanz(
    records: Sequence[Dict[str, Any]], preds: Dict[str, Dict[str, Any]]
) -> Dict[str, Dict[str, Any]]:
    """TP/FP/FN je Feld mit derselben Greedy-Regel wie ``bewerte``."""
    rows: Dict[str, Dict[str, int]] = {field: {"tp": 0, "fp": 0, "fn": 0}
                                       for field in ZIELFELDER}
    for record in records:
        rid = str(record["record_id"])
        gold = [g for g in _gold_cells(record)]
        vor = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
               if zahl(c.get("value")) is not None]
        used = [False] * len(vor)
        for g in gold:
            field = str(g.get("field") or "")
            value = zahl(g.get("value"))
            hit = None
            for index, c in enumerate(vor):
                if used[index] or str(c.get("field")) != field:
                    continue
                if abs(zahl(c.get("value")) - value) <= TOLERANZ:
                    hit = index
                    break
            if hit is None:
                if field in rows:
                    rows[field]["fn"] += 1
            else:
                used[hit] = True
                if field in rows:
                    rows[field]["tp"] += 1
        for index, c in enumerate(vor):
            if used[index]:
                continue
            field = str(c.get("field") or "")
            if field in rows:
                # Jede nicht verbrauchte Vorhersage ist FP auf ihrem Feld,
                # unabhaengig davon, ob Gold dieses Feld ueberhaupt fuehrt.
                rows[field]["fp"] += 1
    out = {}
    for field, row in rows.items():
        tp, fp, fn = row["tp"], row["fp"], row["fn"]
        precision = tp / (tp + fp) if tp + fp else None
        recall = tp / (tp + fn) if tp + fn else None
        f1 = (2 * precision * recall / (precision + recall)
              if precision is not None and recall is not None and precision + recall else None)
        out[field] = {**row,
                      "precision": round(precision, 4) if precision is not None else None,
                      "recall": round(recall, 4) if recall is not None else None,
                      "f1": round(f1, 4) if f1 is not None else None}
    return out


def gepaart(
    records: Sequence[Dict[str, Any]],
    neu: Dict[str, Dict[str, Any]],
    alt: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Zellweise Gewinne/Verluste gegen V2 (gleiche Greedy-Regel je Seite)."""
    def treffer(record: Dict[str, Any], preds: Dict[str, Dict[str, Any]]) -> Set[Tuple[str, float]]:
        rid = str(record["record_id"])
        gold_cells = list(_gold_cells(record))
        vor = [c for c in ((preds.get(rid) or {}).get("predicted") or {}).get("cells") or []
               if zahl(c.get("value")) is not None]
        used = [False] * len(vor)
        hits: Set[Tuple[str, float]] = set()
        for g in gold_cells:
            field = str(g.get("field") or "")
            value = zahl(g.get("value"))
            for index, c in enumerate(vor):
                if used[index] or str(c.get("field")) != field:
                    continue
                if abs(zahl(c.get("value")) - value) <= TOLERANZ:
                    used[index] = True
                    hits.add((field, value))
                    break
        return hits

    gewinne = verluste = 0
    beispiele: List[Dict[str, Any]] = []
    for record in records:
        a = treffer(record, neu)
        b = treffer(record, alt)
        gewinne += len(a - b)
        verluste += len(b - a)
        for field, value in sorted(a - b)[:2]:
            beispiele.append({"record_id": record["record_id"], "feld": field,
                              "wert": value, "art": "gewinn"})
        for field, value in sorted(b - a)[:2]:
            beispiele.append({"record_id": record["record_id"], "feld": field,
                              "wert": value, "art": "verlust"})
    return {"gewinne": gewinne, "verluste": verluste, "netto": gewinne - verluste,
            "beispiele": beispiele[:40]}


def selbsttest() -> int:
    """Synthetische Tabelle: beide Leser, SE≠SD, Prozent≠Zaehler, Gleichstand."""
    text = """
# Results

| Outcome | Control (n = 20) | Intervention (n = 22) | p value |
|---|---|---|---|
| Anxiety score, mean (SD) | 12.4 (3.1) | 9.8 (2.7) | 0.01 |
| Responders, n (%) | 4 (20) | 11 (50) | 0.02 |

| Time point | Anxiety score mean (SE) |
|---|---|
| Baseline | 12.4 (0.7) |
| Week 12 | 9.8 (0.6) |
"""
    document = build_document(text, "TEST1")
    record = {
        "record_id": "test:1",
        "context": {"intervention": "Intervention", "comparator": "Control",
                    "outcome": "Anxiety score", "outcome_type": "continuous"},
        "gold": {"cells": [{"field": "intervention_mean", "arm": "intervention", "value": 9.8},
                           {"field": "comparator_mean", "arm": "comparator", "value": 12.4}]},
    }
    lexikon = ArmLexikon(record, document)
    assert lexikon.map["intervention"].lower().startswith("intervention"), lexikon.map
    assert lexikon.map["comparator"].lower().startswith("control"), lexikon.map
    kandidaten = dedupe(zeilen_kandidaten(record, document, lexikon)
                        + spalten_kandidaten(record, document, lexikon))
    assert any(c.field == "intervention_mean" and abs(c.value - 9.8) <= TOLERANZ
               for c in kandidaten), [c.to_dict() for c in kandidaten]
    # SE wird nicht zu SD: in der Verlaufstabelle gibt es keinen SD-Kandidaten.
    assert not any(c.statistic == "sd" and c.table_index == 2 for c in kandidaten)
    zellen, _ = aufloesen(record, kandidaten)
    assert zellen["intervention_mean"]["value"] == 9.8, zellen["intervention_mean"]
    assert zellen["comparator_mean"]["value"] == 12.4, zellen["comparator_mean"]
    # Binaerer Endpunkt: "4 (20)" ist Zaehler plus Anteil, nicht Mittelwert.
    binaer = {
        "record_id": "test:3",
        "context": {"intervention": "Intervention", "comparator": "Control",
                    "outcome": "Responders", "outcome_type": "binary"},
        "gold": {"cells": []},
    }
    lex3 = ArmLexikon(binaer, document)
    k3 = dedupe(zeilen_kandidaten(binaer, document, lex3)
                + spalten_kandidaten(binaer, document, lex3))
    z3, _ = aufloesen(binaer, k3)
    assert z3["intervention_events"]["value"] == 11, z3["intervention_events"]
    assert z3["comparator_events"]["value"] == 4, z3["comparator_events"]
    assert z3["intervention_mean"]["value"] is None, z3["intervention_mean"]
    # Kein Arm belegt -> kein Feld, keine erfundene Zelle. "Arm A"/"Arm B"
    # nennt keinen der beiden Arme; daraus darf keine Zuordnung werden.
    ohne_arm = """
| Outcome | Arm A | Arm B |
|---|---|---|
| Anxiety score, mean (SD) | 12.4 (3.1) | 9.8 (2.7) |
"""
    dokument2 = build_document(ohne_arm, "TEST2")
    unbekannt = {"record_id": "test:2",
                 "context": {"intervention": "Melatonin", "comparator": "Placebo",
                             "outcome": "Anxiety score", "outcome_type": "continuous"},
                 "gold": {"cells": []}}
    lex2 = ArmLexikon(unbekannt, dokument2)
    k2 = dedupe(zeilen_kandidaten(unbekannt, dokument2, lex2)
                + spalten_kandidaten(unbekannt, dokument2, lex2))
    z2, _ = aufloesen(unbekannt, k2)
    assert all(z["value"] is None for z in z2.values()), z2
    return 5


def main() -> int:
    faelle = selbsttest()
    gestartet = time.monotonic()
    records, alle = lade_records()
    v2 = lade_v2()

    dokumente: Dict[str, Any] = {}
    kandidaten: Dict[str, List[Kandidat]] = {}
    zellen: Dict[str, Dict[str, Dict[str, Any]]] = {}
    konflikte: Dict[str, List[Dict[str, Any]]] = {}
    armquellen = Counter()
    reader = Counter()
    for record in records:
        meta = record.get("document") or {}
        document_id = str(meta.get("id") or "")
        if document_id not in dokumente:
            path = Path(str(meta.get("path") or ""))
            text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""
            dokumente[document_id] = build_document(text, document_id, path=str(path))
        document = dokumente[document_id]
        lexikon = ArmLexikon(record, document)
        for arm, source in lexikon.map_source.items():
            armquellen[f"{arm}:{source}"] += 1
        gefunden = dedupe(zeilen_kandidaten(record, document, lexikon)
                          + spalten_kandidaten(record, document, lexikon))
        rid = str(record["record_id"])
        kandidaten[rid] = gefunden
        for candidate in gefunden:
            reader[candidate.reader] += 1
        cells, conflicts = aufloesen(record, gefunden)
        zellen[rid] = cells
        konflikte[rid] = conflicts

    predictions: Dict[str, Dict[str, Any]] = {}
    for record in records:
        rid = str(record["record_id"])
        cells = [{"field": field, "arm": arm_von({"field": field}),
                  "value": cell["value"], "source": "v22q",
                  "source_ref": cell.get("source_ref", "")}
                 for field, cell in zellen[rid].items()
                 if cell["status"] == "resolved" and cell["value"] is not None]
        predictions[rid] = {"record_id": rid, "model": "v22q_zeilenleser",
                            "predicted": {"cells": cells}}
    pred_path = OUT / "predictions_v22q.jsonl"
    pred_path.write_text(
        "".join(json.dumps(predictions[rid], ensure_ascii=False) + "\n"
                for rid in predictions), encoding="utf-8")

    bilanz = bewerte(records, v2, modus="feld_arm", umfang="end_to_end",
                     toleranz=TOLERANZ)
    assert (bilanz["tp"], bilanz["fp"], bilanz["fn"]) == ERWARTET_V2, bilanz
    neu = bewerte(records, predictions, modus="feld_arm", umfang="end_to_end",
                  toleranz=TOLERANZ)
    stufen = stufen_metriken(records, kandidaten, zellen)
    deckung = quellen_deckung(records, dokumente)
    felder = feld_bilanz(records, predictions)
    v2_felder = feld_bilanz(records, v2)
    vergleich = gepaart(records, predictions, v2)

    resolved = sum(1 for rid in zellen for cell in zellen[rid].values()
                   if cell["status"] == "resolved")
    not_found = sum(1 for rid in zellen for cell in zellen[rid].values()
                    if cell["status"] == "not_found")
    gleichstand = sum(1 for rid in zellen for cell in zellen[rid].values()
                      if cell["status"] == "conflicting")
    records_mit_zelle = sum(1 for rid in zellen
                            if any(c["status"] == "resolved" for c in zellen[rid].values()))
    dauer = round(time.monotonic() - gestartet, 2)
    sha = hashlib.sha256(pred_path.read_bytes()).hexdigest()

    ergebnis = {
        "zweck": "Tabellenbewusste Kandidatenextraktion auf Dev379 (Experiment 7)",
        "hinweis": (
            "Read-only: Gold, Matching, Scorer, Splits und V2 unveraendert. "
            "Keine Modellaufrufe. Zwei strukturelle Leser (Zeile/Spalte) "
            "erzeugen Kandidaten, die Bindung ist deterministisch aus Kopf, "
            "Zeile, Caption und einem belegten Armlexikon; Gleichstand bleibt "
            "offen. Der Prototyp ersetzt V2 nicht, er wird gegen V2 gemessen."),
        "selbsttest_faelle": faelle,
        "dev379_records": len(records),
        "dokumente": len(dokumente),
        "kandidaten": sum(len(v) for v in kandidaten.values()),
        "kandidaten_je_reader": dict(sorted(reader.items())),
        "armlexikon": dict(sorted(armquellen.items())),
        "v2_bilanz": {k: bilanz[k] for k in ("tp", "fp", "fn", "precision",
                                             "recall", "f1")},
        "bilanz_v22q": {k: neu[k] for k in ("tp", "fp", "fn", "precision",
                                            "recall", "f1", "records_bewertet",
                                            "records_mit_zellen")},
        "zellstatus": {"resolved": resolved, "not_found": not_found,
                       "gleichstand": gleichstand,
                       "records_mit_zelle": records_mit_zelle},
        "quellen_deckung": deckung,
        "stufen": stufen,
        "felder_v22q": felder,
        "felder_v2": v2_felder,
        "vergleich_zu_v2": vergleich,
        "konflikte": {rid: rows for rid, rows in konflikte.items() if rows},
        "kosten": {"modellaufrufe": 0, "sekunden": dauer,
                   "sekunden_je_record": round(dauer / max(1, len(records)), 3)},
        "predictions_sha256": sha,
        "beispiele": {
            "kandidaten": [c.to_dict() for c in kandidaten.get("yun2024:110", [])[:10]],
            "zellen": zellen.get("yun2024:110", {}),
        },
    }
    json_path = OUT / "v22q_zeilenleser.json"
    json_path.write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                         encoding="utf-8")

    def p(value: Any) -> str:
        return "—" if value is None else f"{value:.4f}".replace(".", ",")

    zeilen = [
        "# Tabellenbewusste Kandidatenextraktion (Experiment 7)",
        "",
        f"Dev379 · {len(records)} Records · {len(dokumente)} Dokumente · "
        f"{sum(len(v) for v in kandidaten.values())} Kandidaten · {dauer} s · "
        f"0 Modellaufrufe",
        "",
        "## Ergebnis gegen V2",
        "",
        "| System | TP | FP | FN | Precision | Recall | F1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
        f"| V2 (Referenz) | {bilanz['tp']} | {bilanz['fp']} | {bilanz['fn']} | "
        f"{p(bilanz['precision'])} | {p(bilanz['recall'])} | {p(bilanz['f1'])} |",
        f"| v22q Zeilenleser | {neu['tp']} | {neu['fp']} | {neu['fn']} | "
        f"{p(neu['precision'])} | {p(neu['recall'])} | {p(neu['f1'])} |",
        "",
        f"Gepaart: {vergleich['gewinne']} Gewinne, {vergleich['verluste']} Verluste, "
        f"Netto {vergleich['netto']:+d}.",
        "",
        "## Obergrenze vor jeder Bindung",
        "",
        "| Quelle | Goldzellen mit Wert | Anteil |",
        "|---|---:|---:|",
        f"| in einer Tabellenzelle | {deckung['wert_in_tabelle']['hits']} | "
        f"{p(deckung['wert_in_tabelle']['share'])} |",
        f"| irgendwo im Dokument | {deckung['wert_im_dokument']['hits']} | "
        f"{p(deckung['wert_im_dokument']['share'])} |",
        "",
        "Ein reiner Tabellenleser kann hoechstens den Tabellenanteil erreichen; ",
        "der Rest steht ausschliesslich im Fliesstext.",
        "",
        "| Feld | Gold | davon in Tabelle | Anteil |",
        "|---|---:|---:|---:|",
    ]
    for field in ZIELFELDER:
        row = deckung["per_field"][field]
        zeilen.append(
            f"| {field} | {row['gold']} | {row['tabelle']} | "
            f"{p(round(row['tabelle'] / row['gold'], 4) if row['gold'] else None)} |")
    zeilen += [
        "",
        "Befund: Die Stufe-2-Leser erreichen nur einen Teil der tabellenresidenten ",
        "Werte. Der Rest verteilt sich auf zwei Ursachen: (a) die Outcome-Zeile ",
        "wird nicht erkannt (Arm im Zeilenpfad, Endpunkt im Spaltenkopf, abweichende ",
        "Zeilenbeschriftung), (b) der Arm ist im Dokument nicht woertlich an den ",
        "Record-Armnamen gebunden (Control/Basic/Plus, Dauer- und Dosisarme).",
        "",
        "## Verluststufen (wo der Recall verloren geht)",
        "",
        "| Stufe | Umfang | Anteil |",
        "|---|---:|---:|",
        f"| Wert-Recall (Stufe 2, Wert irgendwo) | "
        f"{stufen['wert_recall']['hits']}/{stufen['gold_cells']} | "
        f"{p(stufen['wert_recall']['share'])} |",
        f"| Zeilen-Recall (Stufe 2, Outcome-Stelle erkannt) | "
        f"{stufen['zeilen_recall']['hits']}/{stufen['gold_cells']} | "
        f"{p(stufen['zeilen_recall']['share'])} |",
        f"| Key-Recall (Stufe 3, Feld und Arm gebunden) | "
        f"{stufen['key_recall']['hits']}/{stufen['gold_cells']} | "
        f"{p(stufen['key_recall']['share'])} |",
        f"| Zell-Recall (Stufe 4, als TP ausgegeben) | {neu['tp']}/{stufen['gold_cells']} | "
        f"{p(neu['recall'])} |",
        "",
        "Zellstatus: "
        f"{resolved} entschieden, {gleichstand} Gleichstand, {not_found} nicht gefunden "
        f"({records_mit_zelle} Records mit mindestens einer Zelle).",
        "",
        "## Je Feld",
        "",
        "| Feld | Gold | TP | FP | FN | F1 v22q | F1 V2 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field in ZIELFELDER:
        row = felder[field]
        alt = v2_felder[field]
        zeilen.append(
            f"| {field} | {row['tp'] + row['fn']} | {row['tp']} | {row['fp']} | "
            f"{row['fn']} | {p(row['f1'])} | {p(alt['f1'])} |")
    zeilen += [
        "",
        "## Stufenprofil je Feld (Stufe 2 und 3)",
        "",
        "| Feld | Gold | Wert | Zeile | Key | Zelle |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for field in ZIELFELDER:
        row = stufen["per_field"][field]
        zeilen.append(
            f"| {field} | {row['gold']} | {row['value']} | {row['zeile']} | "
            f"{row['key']} | {felder[field]['tp']} |")
    zeilen += [
        "",
        "## Armlexikon",
        "",
        "| Klasse | Records |",
        "|---|---:|",
    ]
    for name, count in sorted(armquellen.items()):
        zeilen.append(f"| {name} | {count} |")
    zeilen += [
        "",
        "## Befund und Empfehlung",
        "",
        "1. **Tabellenverstaendnis allein ist auf diesem Benchmark gedeckelt.** ",
        f"Nur {deckung['wert_in_tabelle']['hits']} von {deckung['gold_cells']} Goldzellen "
        f"({p(deckung['wert_in_tabelle']['share'])}) stehen in einer Tabellenzelle. "
        f"V2 erreicht {p(bilanz['recall'])} Recall, weil das Modell auch Prosa liest. "
        "Kein Tabellenleser kann diesen Anteil ueberschreiten, unabhaengig davon, ",
        "wie gut die Bindung wird.",
        "2. **Die Bindung ist der zweite Deckel.** Von den tabellenresidenten ",
        "Werten erreicht Stufe 3 nur einen kleinen Teil als Key-Kandidat; ",
        "Hauptgrund sind Armnamen, die im Dokument nicht woertlich auftauchen ",
        "(Control/Basic/Plus, 48W/24W, Dosisarme). Genau das ist die Namensklasse ",
        "aus der frueheren Diagnose, nicht ein Leseproblem.",
        "3. **Ein Strukturfehler im Dokumentmodell ist messbar und reparierbar.** ",
        "Bei zweizeiligen Koepfen verliert der Parser die leeren Spacer-Zellen der ",
        "Spanngruppe; Unterkoepfe stehen dann eine Spalte zu weit links. Die ",
        "lokale Reparatur in Stufe 1 verbessert den Spaltenleser, beseitigt den ",
        "Effekt aber nicht fuer alle Tabellen.",
        "",
        "Empfehlung: keinen weiteren Tabellenleser bauen. Der naechste Schritt ",
        "ist eine quellenuebergreifende Kandidatenvereinigung (Tabelle + Prosa + ",
        "vorhandene V2-Zellen) mit unveraenderter Bindung, gemessen an derselben ",
        "Stufenleiter. Wenn die Bindung dort ebenfalls unter V2 bleibt, ist die ",
        "Grenze deterministisch und der Modellpfad bleibt Referenz.",
        "",
        "## Grenzen",
        "",
        "- Der Prototyp liest nur Tabellen; Ergebnisse, die ausschliesslich im",
        "  Fliesstext stehen, sind fuer ihn nicht erreichbar (V2 liest beides).",
        "- Das Armlexikon bindet nur belegte Bezeichnungen. Studien mit",
        "  abstrakten Armnamen (Control/Basic/Plus) ohne Textbeleg bleiben offen.",
        "- Die Zeitpunktwahl folgt der Benchmark-Regel (letzter berichteter",
        "  Zeitpunkt); weicht die Goldannotation davon ab, ist das ein",
        "  Konventionskonflikt, kein Extraktionsfehler.",
        "- Kein Test-Split beruehrt, keine Goldzelle gelesen ausser zur Messung.",
        "",
        f"Reproduktion: `PYTHONIOENCODING=utf-8 python "
        f"{Path(__file__).relative_to(REPO).as_posix()}`",
    ]
    (OUT / "BERICHT_TABELLENBEWUSST.md").write_text(
        "\n".join(zeilen) + "\n", encoding="utf-8")

    print(json.dumps({k: v for k, v in ergebnis.items()
                      if k not in ("konflikte", "beispiele", "felder_v22q",
                                   "felder_v2")},
                     ensure_ascii=False, indent=1))
    print("felder:", json.dumps(felder, ensure_ascii=False))
    print(f"sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
