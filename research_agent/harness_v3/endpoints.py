"""Stufe 7b: Endpunktpruefung (Auftrag §9; offener Punkt 8 des Plans).

Ein woertlich belegter Wert aus einer Tabelle zum **falschen Endpunkt** ist
kein Extraktionserfolg. Der Befund aus dem Korpus ist ``yun2024:3``: gesucht
ist die mittlere Gewichtszunahme, gefunden wurde 27,4 als Streuung aus der
Tabelle "Diarrhea Duration" - die Zahl steht dort woertlich, gehoert aber zu
einem anderen Endpunkt.

Die Pruefung ist deterministisch und goldfrei. Sie vergleicht die Fachbegriffe
der Frage mit dem, was Tabelle und Zeile ueber sich selbst sagen:

* ``match``    - mindestens ein tragender Fachbegriff des Endpunkts steht in
                 Caption, Zeilenschild oder Kopf, und die Richtung
                 (Zunahme/Abnahme, systolisch/diastolisch) widerspricht nicht.
* ``mismatch`` - die Quelle nennt einen fachlichen Endpunktbegriff, aber
                 keinen aus der Frage, oder die Richtung widerspricht.
* ``silent``   - die Quelle nennt gar keinen Endpunkt ("Table 1",
                 "Mean (SD)", "N"). Schweigen ist kein Widerspruch: dann
                 entscheidet diese Pruefung nicht, und die Zelle bleibt bei
                 ihrem bisherigen Befund.

Damit wird nur ein **belegbarer** Widerspruch verworfen, nicht jede Tabelle
ohne sprechende Caption. Gruppengroessen sind endpunktunabhaengig und werden
nie geprueft: die Standardtabelle fuer "n" ist die Baseline-Tabelle.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dcfield
from typing import Iterable, List, Optional, Sequence, Set

WORD_RE = re.compile(r"[a-z0-9\u00e4\u00f6\u00fc\u00df]+")

# Bedeutungserhaltende Normalisierung. Sie fasst nur zusammen, was fachlich
# dasselbe meint; "increase" und "decrease" bleiben getrennte Richtungen.
SYNONYMS = {
    "gains": "increase",
    "gain": "increase",
    "gained": "increase",
    "increases": "increase",
    "increase": "increase",
    "increased": "increase",
    "rise": "increase",
    "rises": "increase",
    "elevation": "increase",
    "losses": "decrease",
    "loss": "decrease",
    "decrease": "decrease",
    "decreased": "decrease",
    "reduction": "decrease",
    "reductions": "decrease",
    "decline": "decrease",
    "declined": "decrease",
    "deaths": "death",
    "died": "death",
    "mortality": "death",
    "fatalities": "death",
    "diarrhoea": "diarrhea",
    "haemoglobin": "hemoglobin",
    "tumours": "tumor",
    "tumour": "tumor",
    "tumors": "tumor",
    "weights": "weight",
    "randomised": "randomized",
    "randomization": "randomized",
    "anaemia": "anemia",
    "oedema": "edema",
    "pressure": "pressure",
}

# Struktur-, Statistik-, Einheiten- und Armwoerter. Sie beschreiben keine
# Endpunkte und duerfen deshalb weder einen Treffer noch einen Widerspruch
# begruenden.
GENERIC: Set[str] = {
    "the", "and", "or", "of", "in", "to", "a", "an", "for", "with", "without",
    "from", "at", "by", "on", "as", "after", "before", "during", "between",
    "outcome", "outcomes", "endpoint", "endpoints", "primary", "secondary",
    "result", "results", "table", "tables", "figure", "figures", "data",
    "analysis", "value", "values", "mean", "means", "median", "average",
    "change", "changes", "score", "scores", "level", "levels", "index",
    "baseline", "follow", "week", "weeks", "day", "days", "month", "months",
    "year", "years", "hour", "hours", "hr", "hrs", "min", "minutes",
    "second", "seconds", "visit", "time", "timepoint", "point", "points",
    "period", "group", "groups", "arm", "arms", "patient", "patients",
    "participant", "participants", "subject", "subjects", "trial", "study",
    "randomized", "randomised", "placebo", "control", "controlled",
    "intervention", "treatment", "treated", "comparator", "comparison",
    "versus", "vs", "characteristic", "characteristics", "demographic",
    "demographics", "total", "overall", "all", "number", "numbers", "count",
    "counts", "n", "no", "not", "stated", "reported", "measured",
    "measurement", "measurements", "sd", "se", "sem", "ci", "iqr", "percent",
    "percentage", "proportion", "rate", "ratio", "difference", "differences",
    "effect", "effects", "estimated", "adjusted", "unadjusted", "compared",
    "kg", "cm", "mmhg", "mg", "dl", "mmol", "ml", "g", "l", "m", "m2",
    "unit", "units", "ms", "y", "yr", "yrs",
}

# Allein zu schwach fuer einen Treffer: "blood" verbindet Blutdruck und
# Blutzucker. Ein starkes Wort muss dazukommen.
WEAK: Set[str] = {
    "blood", "serum", "plasma", "body", "clinical", "fasting", "daily",
    "total", "level", "levels", "index", "score",
}

# Richtungen, die sich ausschliessen. Steht in Frage und Quelle je eine
# andere Seite derselben Gruppe, ist das ein belegbarer Widerspruch.
MODIFIER_PAIRS = (
    ({"increase"}, {"decrease"}),
    ({"systolic"}, {"diastolic"}),
    ({"fasting"}, {"postprandial"}),
    ({"left"}, {"right"}),
)

# Fuer Akronyme zaehlen nur Grammatikwoerter als Fuellstoff. "total" ist in
# GENERIC (Statistiksprache), gehoert aber zu "Total nasal resistance" -
# deshalb eine eigene, kurze Liste.
ACRONYM_STOP = {
    "the", "of", "in", "and", "or", "to", "a", "an", "for", "with",
    "at", "by", "on", "as", "from", "versus", "vs",
}


@dataclass
class EndpointVerdict:
    """Ergebnis der Endpunktpruefung mit Begruendung."""

    state: str = "silent"
    reason: str = ""
    shared: List[str] = dcfield(default_factory=list)
    source_terms: List[str] = dcfield(default_factory=list)
    outcome_terms: List[str] = dcfield(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "state": self.state,
            "reason": self.reason,
            "shared": self.shared,
            "source_terms": self.source_terms,
            "outcome_terms": self.outcome_terms,
        }


def _normalize(word: str) -> str:
    return SYNONYMS.get(word, word)


def terms_of(text: str, ignore: Optional[Iterable[str]] = None) -> Set[str]:
    """Fachbegriffe eines Textes, ohne Struktur- und Armwoerter."""
    ignored = set(ignore or ())
    out: Set[str] = set()
    for raw in WORD_RE.findall((text or "").lower()):
        word = _normalize(raw)
        if word in GENERIC or word in ignored or len(word) < 2:
            continue
        out.add(word)
    return out


def _acronym(text: str) -> str:
    """Initialen der Fachwoerter ("Total nasal resistance" -> ``tnr``).

    Tabellen und Abstracts nennen den Endpunkt oft nur als Abkuerzung. Ohne
    diesen Weg wird ein korrekter Wert als "anderer Endpunkt" verworfen
    (gemessen an ``yun2024:150``: "Total nasal resistance" gegen "TNR values").
    """
    words = [
        word for word in WORD_RE.findall((text or "").lower())
        if word not in ACRONYM_STOP and len(word) > 1
    ]
    if not 2 <= len(words) <= 6:
        return ""
    return "".join(word[0] for word in words)


def _conflict(outcome_terms: Set[str], source_terms: Set[str]) -> str:
    for left, right in MODIFIER_PAIRS:
        if outcome_terms & left and source_terms & right:
            return f"richtung:{sorted(left)[0]}_gegen_{sorted(right)[0]}"
        if outcome_terms & right and source_terms & left:
            return f"richtung:{sorted(right)[0]}_gegen_{sorted(left)[0]}"
    return ""


def check_endpoint(
    outcome: str,
    *,
    caption: str = "",
    row_label: str = "",
    header: str = "",
    arm_names: Sequence[str] = (),
    field_kind: str = "",
) -> EndpointVerdict:
    """Vergleicht den Frage-Endpunkt mit der Quelle (goldfrei, ohne Modell)."""
    if field_kind == "group_size":
        return EndpointVerdict(state="silent", reason="gruppengroesse_endpunktunabhaengig")

    ignore: Set[str] = set()
    for name in arm_names:
        ignore |= terms_of(name or "")
    outcome_terms = terms_of(outcome, ignore)
    if not outcome_terms:
        return EndpointVerdict(state="silent", reason="kein_endpunkt_in_der_frage")

    main_terms = terms_of(f"{caption} {row_label}", ignore)
    header_terms = terms_of(header, ignore)
    source_terms = main_terms | header_terms
    if not source_terms:
        return EndpointVerdict(
            state="silent",
            reason="quelle_nennt_keinen_endpunkt",
            outcome_terms=sorted(outcome_terms),
        )

    conflict = _conflict(outcome_terms, source_terms)
    if conflict:
        return EndpointVerdict(
            state="mismatch",
            reason=conflict,
            source_terms=sorted(source_terms),
            outcome_terms=sorted(outcome_terms),
        )

    shared = outcome_terms & source_terms
    strong = shared - WEAK
    if strong:
        return EndpointVerdict(
            state="match",
            reason="endpunktbegriff_gefunden",
            shared=sorted(strong),
            source_terms=sorted(source_terms),
            outcome_terms=sorted(outcome_terms),
        )

    outcome_acronym = _acronym(outcome)
    if outcome_acronym and outcome_acronym in source_terms:
        return EndpointVerdict(
            state="match",
            reason="akronym_gefunden",
            shared=[outcome_acronym],
            source_terms=sorted(source_terms),
            outcome_terms=sorted(outcome_terms),
        )
    source_acronym = _acronym(f"{caption} {row_label}")
    if source_acronym and source_acronym in outcome_terms:
        return EndpointVerdict(
            state="match",
            reason="akronym_in_der_frage",
            shared=[source_acronym],
            source_terms=sorted(source_terms),
            outcome_terms=sorted(outcome_terms),
        )

    # Kein tragender gemeinsamer Begriff. Nur wenn die Quelle selbst einen
    # fachlichen Endpunkt nennt, ist das ein Widerspruch.
    if main_terms:
        return EndpointVerdict(
            state="mismatch",
            reason="zeile_nennt_anderen_endpunkt",
            source_terms=sorted(main_terms)[:8],
            outcome_terms=sorted(outcome_terms),
        )
    if header_terms - WEAK:
        return EndpointVerdict(
            state="mismatch",
            reason="kopf_nennt_anderen_endpunkt",
            source_terms=sorted(header_terms)[:8],
            outcome_terms=sorted(outcome_terms),
        )
    return EndpointVerdict(
        state="silent",
        reason="nur_schwache_gemeinsame_begriffe",
        shared=sorted(shared),
        source_terms=sorted(source_terms),
        outcome_terms=sorted(outcome_terms),
    )


def caption_for(index, unit) -> str:
    """Tabellenbeschriftung einer Belegstelle (leer, wenn keine Tabelle)."""
    if index is None or unit is None or not getattr(unit, "table_id", ""):
        return ""
    table = index.table_objects.get(unit.table_id)
    if table is None:
        return ""
    return (table.caption or table.label or "").strip()


def row_label_for(index, unit) -> str:
    """Zeilenschild einer Belegstelle, aus der Tabelle statt aus der Zelle.

    Zell-Einheiten tragen nur eine zusammengefuehrte ``row_group``; das echte
    Zeilenschild steht in der ersten Zelle der Tabellenzeile.
    """
    if index is None or unit is None:
        return ""
    if getattr(unit, "table_id", ""):
        table = index.table_objects.get(unit.table_id)
        if table is not None and unit.row is not None and unit.row < len(table.rows):
            label = next((cell.text for cell in table.rows[unit.row] if cell.text), "")
            if label:
                return label
    return unit.row_label or ""
