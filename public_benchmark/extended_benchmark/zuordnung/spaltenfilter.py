"""Spaltenarten im Tabellenkopf (Auftrag P5a).

Unterschieden werden **nur** zwei Arten:

* ``p_wert``            - Signifikanz-/Vergleichsspalte ("p control-GDM1", "p =",
  "p-value", "P for trend"). Sie traegt keinen Arm- und keinen Kennzahlwert;
  eine Zahl daraus darf nicht gebunden werden.
* ``konfidenzintervall``- CI-Spalte ("95 % CI", "confidence interval"). Sie wird
  **nicht** ausgeschlossen: Konfidenzintervalle sind fuer Ableitungen nutzbar.

Alles andere ist keine Vergleichsspalte. Kein Referenzwert, keine Netz- oder
Modellaufrufe.
"""

from __future__ import annotations

import re

# "p" als eigenes Wort am Spaltenanfang, mit optionalem Vergleichszeichen:
# "p", "p value", "p-value", "p = 0.04", "p<0.05", "p control-GDM1", "p for trend".
# "Protein intake" und "PANSS" treffen bewusst nicht (keine Wortgrenze nach p).
P_WERT = re.compile(r"^\s*\(?\s*p\s*(?:[-–—:=<>≤≥]|\s|\)|$)", re.I)
P_WERT_WORT = re.compile(r"\bp\s*[-–—]?\s*(?:value|trend|level|Wert)\b", re.I)

CI = re.compile(
    r"\b(?:95|90|99)\s*%\s*(?:ci|confidence interval)\b"
    r"|\bconfidence interval\b"
    r"|\bci\s*(?:95|90|99)?\b",
    re.I,
)

KENNZAHL = re.compile(
    r"\b(?:mean|median|sd|se|sem|n|nr|range|iqr|min|max|percent|percentage)\b", re.I
)


def ist_p_wert(text: str) -> bool:
    """True, wenn die Kopfzelle eine Signifikanz-/Vergleichsspalte bezeichnet."""
    if not text:
        return False
    return bool(P_WERT.search(text) or P_WERT_WORT.search(text))


def ist_konfidenzintervall(text: str) -> bool:
    """True, wenn die Kopfzelle ein Konfidenzintervall bezeichnet (nicht sperren)."""
    if not text:
        return False
    return bool(CI.search(text))


def spaltenart(text: str) -> str:
    """``p_wert``, ``konfidenzintervall`` oder leer."""
    if ist_p_wert(text):
        return "p_wert"
    if ist_konfidenzintervall(text):
        return "konfidenzintervall"
    return ""


def ist_kennzahlspalte(text: str) -> bool:
    """Kopfzelle nennt eine Kennzahl (Mean, SD, n, ...) statt eines Arms."""
    return bool(KENNZAHL.search(text or "")) or ist_konfidenzintervall(text or "")
