#!/usr/bin/env python3
"""Gemeinsame Prompt-Bausteine fuer Phase 23.

Plan und Runner muessen denselben Prompt erzeugen. Sonst ist der im Plan
protokollierte Hash nicht der ausgeführte Prompt - und der Vergleich waere
nicht mehr replaybar. Die Vorlage stand vorher zweimal im Code; der Runner
normalisierte die Zielgroesse, der Plan nicht.
"""

from __future__ import annotations

import hashlib

PROMPT_B = """You see one page of an academic paper. A meta-analysis needs exactly one
effect with this contract:

- target outcome: {zielgroesse}
- timepoint: {zeitpunkt}
- treatment arm: {treatment}
- control arm: {control}
- required statistics: {benoetigt}
- calculation method: {methode}

List every candidate cell on this page that could serve this contract.
Do not compute anything. Do not choose a "best" value.

Answer ONLY with one JSON object per line, no wrapper, no commentary:
{{"id":"{ident}","feld":"<M_treatment|SD_treatment|n_treatment|M_control|SD_control|n_control|M_diff|SE_diff|odds_ratio|F_value|df>","wert":"<value exactly as printed>","einheit":"<unit as printed>","tabelle":"<caption exactly as printed>","zeile":"<row label exactly as printed>","spalte":"<column header exactly as printed>","zeitpunkt":"<pre|post|unbestimmt>","herkunft":"<berichtet|abgeleitet|nicht_verfuegbar>"}}

Rules: `berichtet` only if the number is printed in that cell. If a required
statistic does not appear on the page, answer
{{"id":"{ident}","nicht_verfuegbar":true,"grund":"<one sentence>"}}.
Never infer a unit from the size of a number."""


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def zielgroesse_sauber(text: str | None) -> str:
    """'compliance rate (Compliance rate)' -> 'compliance rate'.

    Nur eine wortgleiche Klammer wird entfernt. 'policy support (5-point
    Likert scale)' bleibt unveraendert, weil die Klammer eine Einheit nennt.
    """
    if not text:
        return ""
    t = text.strip()
    if t.endswith(")") and "(" in t:
        vor, klammer = t.rsplit("(", 1)
        if klammer.rstrip(")").strip().lower() == vor.strip().lower():
            return vor.strip()
    return t


def prompt_b_bauen(ident: str, vertrag: dict) -> str:
    """Der einzige Ort, an dem der Vertragsprompt instanziiert wird."""
    return PROMPT_B.format(
        ident=ident,
        zielgroesse=zielgroesse_sauber(vertrag.get("zielgroesse")),
        zeitpunkt=vertrag.get("zeitpunkt") or "",
        treatment=vertrag.get("treatment") or "",
        control=vertrag.get("control") or "",
        benoetigt=", ".join(vertrag.get("benoetigt") or []),
        methode=vertrag.get("methode") or "",
    )
