"""Query Expansion fuer v4 (Auftrag §4.2).

Expansion ist konservativ und versioniert: Sie erfindet keine Endpunkte, sondern
ergaenzt Schreibweisen, Abkuerzungen und typische Ergebnisformulierungen. Die
Liste ist klein und nachpruefbar; jede Erweiterung ist ein Token, kein
Satzverstaendnis.

Kein Gold, keine Zahlen aus dem Ziel. Ein Wert darf nie Teil einer Suchanfrage
werden - sonst waere Retrieval eine verkappte Antwort.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dcfield
from typing import Dict, Iterable, List, Tuple

LEXICON_VERSION = "v4-lexicon/1"

# Nur belegte, haeufige Aequivalenzen. Bewusst keine grosse Ontologie:
# eine falsche Erweiterung kostet Precision, eine fehlende nur Recall.
SYNONYMS: Dict[str, Tuple[str, ...]] = {
    "body mass index": ("bmi",),
    "blood pressure": ("bp",),
    "heart rate": ("hr",),
    "quality of life": ("qol",),
    "standard deviation": ("sd",),
    "standard error": ("se",),
    "confidence interval": ("ci",),
    "visual analogue scale": ("vas",),
    "randomised controlled trial": ("rct",),
    "randomized controlled trial": ("rct",),
    "haemoglobin": ("hemoglobin",),
    "hemoglobin": ("haemoglobin",),
    "randomised": ("randomized",),
    "randomized": ("randomised",),
    "behaviour": ("behavior",),
    "behavior": ("behaviour",),
}

# Typische Formulierungen in Ergebnissaetzen. Sie heben Prosa mit Zahlen,
# ohne einen Endpunkt zu behaupten.
RESULT_PHRASES: Tuple[str, ...] = (
    "mean (sd)", "mean ± sd", "was", "were", "compared with", "compared to",
    "difference", "change from baseline", "increase", "decrease", "no significant",
)

STOPWORDS = {
    "the", "and", "of", "in", "to", "a", "an", "for", "with", "was", "were",
    "is", "are", "on", "by", "as", "at", "from", "that", "this", "be", "or",
    "we", "our", "it", "its", "not", "no", "all", "after", "before", "der",
    "die", "das", "und", "von", "mit", "im", "zu", "den", "dem", "des",
}

TOKEN_RE = re.compile(r"[A-Za-zÄÖÜäöüß0-9]+")


@dataclass
class QueryPlan:
    """Was gesucht wird - und nur das."""

    terms: List[str] = dcfield(default_factory=list)
    phrases: List[str] = dcfield(default_factory=list)
    lexicon_version: str = LEXICON_VERSION

    def to_dict(self) -> Dict[str, object]:
        return {
            "terms": list(self.terms),
            "phrases": list(self.phrases),
            "lexicon_version": self.lexicon_version,
        }


def stem(token: str) -> str:
    """Einfache Pluralform; keine linguistische Stemming-Bibliothek."""
    if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
        return token[:-1]
    return token


def tokens(text: str) -> List[str]:
    return [
        match.group(0).lower()
        for match in TOKEN_RE.finditer(text or "")
        if len(match.group(0)) > 1
    ]


def _singular_forms(token: str) -> Iterable[str]:
    yield token
    if token.endswith("ies") and len(token) > 4:
        yield token[:-3] + "y"
    if token.endswith("es") and len(token) > 4:
        yield token[:-2]
    if token.endswith("s") and not token.endswith("ss") and len(token) > 3:
        yield token[:-1]


def expand_query(*parts: str) -> QueryPlan:
    """Baut Suchbegriffe aus Endpunkt, Feldart, Arm und Zeitpunkt.

    Die Funktion nimmt beliebig viele Textteile. Sie prueft nicht, ob dort eine
    Zahl steht - das ist Aufgabe des Aufrufers; Retrieval erhaelt nur
    Zielmerkmale (Auftrag §4.2).
    """
    text = " ".join(part for part in parts if part)
    lowered = text.lower()
    plan = QueryPlan(phrases=[phrase for phrase in RESULT_PHRASES if phrase in lowered])

    base = [token for token in tokens(lowered) if token not in STOPWORDS]
    for token in base:
        for form in _singular_forms(token):
            if len(form) > 1 and form not in plan.terms:
                plan.terms.append(form)

    # Mehrwort-Synonyme zuerst, damit "body mass index" auch "bmi" liefert.
    for phrase, alternatives in SYNONYMS.items():
        if phrase in lowered:
            for alternative in alternatives:
                if alternative not in plan.terms:
                    plan.terms.append(alternative)
    # Einzelwort-Synonyme (z. B. randomised/randomized).
    for word, alternatives in SYNONYMS.items():
        if " " in word:
            continue
        if word in base:
            for alternative in alternatives:
                if alternative not in plan.terms:
                    plan.terms.append(alternative)
    return plan
