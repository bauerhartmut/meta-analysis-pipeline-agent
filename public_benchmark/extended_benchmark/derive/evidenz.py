"""Evidenz: jede Zahl mit Fundstelle und Rundungs-Halbbreite.

Die Halbbreite kommt aus der Stellenzahl der gedruckten Zahl (0,5 der letzten
berichteten Stelle). Sie ist die Grundlage jeder Toleranz; 1e-6 gilt fuer
abgelesene, nicht fuer gerechnete Werte.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

DECIMAL = re.compile(r"[-+]?\d[\d.,]*")


@dataclass(frozen=True)
class Fundstelle:
    """Wo die Zahl steht: Dokument, Art der Stelle und kurzer Kontext."""

    dokument: str
    art: str  # "markdown_tabelle" | "xml_tabelle" | "prosa"
    detail: str  # z. B. "Table 2 | Zeile 'Surgery time' | Spalte 'ACVC group'"
    text: str  # Kontextauszug, hoechstens 200 Zeichen


@dataclass(frozen=True)
class Zahl:
    """Ein berichteter Wert samt Herkunft."""

    wert: float
    fundstelle: Fundstelle
    halbbreite: float


@dataclass
class Statistik:
    """Die je Arm verfuegbaren Groessen einer Zeile oder eines Satzes.

    Schluessel: n, mean, sd, se, ci_lo, ci_hi, median, iqr, range, p, t, diff,
    events, percent, gesamt, gruppen.
    """

    arm: str
    zahlen: dict[str, Zahl] = field(default_factory=dict)

    def hat(self, *keys: str) -> bool:
        return all(k in self.zahlen for k in keys)


def halbbreite_aus_text(roh: str) -> float:
    """Rundungs-Halbbreite aus der gedruckten Stellenzahl.

    "12" -> 0,5 | "12,5" -> 0,05 | "1,234" -> 0,0005. Ohne Dezimalstelle gilt
    die Einerstelle als letzte berichtete Stelle.
    """
    text = str(roh).strip().replace(" ", "")
    if not text:
        return 0.5
    if "," in text and "." in text:
        # Beide Trenner: der spaetere bestimmt die Dezimalstelle
        # ("1,234.5" -> Punkt, "1.234,5" -> Komma).
        dezimal = len(text.split(".")[-1]) if text.rfind(".") > text.rfind(",") else len(text.split(",")[-1])
    elif "," in text:
        dezimal = len(text.split(",")[-1])
    elif "." in text:
        dezimal = len(text.split(".")[-1])
    else:
        dezimal = 0
    return 0.5 * 10 ** (-dezimal)
