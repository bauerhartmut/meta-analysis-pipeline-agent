#!/usr/bin/env python3
"""Gemeinsame Blindcheck-Funktion fuer Phase 23.

Ein Goldwert darf nicht im Vertrag oder im Prompt stehen. Geprueft werden
Dezimalzahlen UND ganze Zahlen mit mindestens drei Stellen (n = 354, df = 343),
weil ein eingetragenes n sonst unbemerkt durchrutscht.
"""

from __future__ import annotations

import re

GOLD_SPALTEN = ["M_treatment", "SD_treatment", "n_treatment", "M_control",
                "SD_control", "n_control", "M_diff", "SE_diff", "odds_ratio",
                "CI_lower_or", "CI_upper_or", "F_value", "df"]


def gold_tokens(gold_zeile: dict) -> set[str]:
    """Alle pruefbaren Zahlzeichen eines Golddatensatzes."""
    out = set()
    for spalte in GOLD_SPALTEN:
        for t in re.findall(r"-?\d+(?:[.,]\d+)?", str(gold_zeile.get(spalte) or "")):
            t = t.replace(",", ".")
            ziffern = t.replace(".", "").replace("-", "")
            if len(ziffern) >= 3:
                out.add(t)
    return out


def treffer(text: str, tokens: set[str]) -> list[str]:
    """Welche Goldwerte stehen wortgleich im Text?"""
    return sorted(t for t in tokens if t in text)
