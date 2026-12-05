"""Rollenklassifikation fuer PMC-Publikationen (eine Quelle fuer 03b und 04)."""

from __future__ import annotations

import re

REVIEW_RE = re.compile(
    r"\b(systematic review|meta-analysis|meta analysis|scoping review|literature review|"
    r"review|overview)\b",
    re.IGNORECASE,
)
PROTOCOL_RE = re.compile(
    r"\b(protocol|study design|design and rationale|rationale and design)\b",
    re.IGNORECASE,
)
SECONDARY_RE = re.compile(
    r"\b(subgroup|sub-group|post hoc|post-hoc|secondary analysis|exploratory|pooled analysis)\b",
    re.IGNORECASE,
)
FOLLOWUP_RE = re.compile(
    r"\b(follow-up|follow up|extension|long-term|long term|final results)\b",
    re.IGNORECASE,
)


def is_review_sections(sections: list[str] | None) -> bool:
    """Narrative Reviews haben keine Ergebnis- oder Methodensektion."""
    text = " ".join(sections or []).lower()
    return bool(text) and not re.search(r"result|finding|method|outcome", text)


def role_of(title: str, sections: list[str] | None = None) -> str:
    text = re.sub(r"\s+", " ", (title or "").lower())
    if PROTOCOL_RE.search(text):
        return "protokoll"
    if REVIEW_RE.search(text):
        return "review"
    if SECONDARY_RE.search(text) or any(
        "pooled analysis" in section.lower() for section in sections or []
    ):
        return "sekundaeranalyse"
    if FOLLOWUP_RE.search(text):
        return "folgepublikation"
    if is_review_sections(sections):
        return "review"
    return "primaerpublikation_vermutet"
