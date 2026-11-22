"""Stufe 7e: Baseline-Eigenschaft statt Endpunkt (Befund aus der R2-Messung).

Die Endpunktpruefung (``endpoints.py``) springt Baseline-Zeilen bewusst aus -
eine Zeile "Age" oder "Sex" beschreibt nie den gesuchten Endpunkt. Sie erkennt
diese Zeilen aber nur, wenn das Zeilenschild in der Belegstelle steht. Im
Korpusfall ``yun2024:113``/``115`` (PMC4319071, Tabelle 1 "Participant
characteristics at baseline") traegt die Zelle als ``row_label`` nur das
Gruppenschild "Background characteristics"; das eigentliche Schild
"Age (years), mean (SD)" steht in der Tabellenzeile. Deshalb blieb die
Alterszelle 49,05 (10,62) als Mittelwert unbeanstandet.

Diese Pruefung beantwortet deshalb die Frage: **Steht der Wert in einer Zeile,
die eine Baseline-Eigenschaft beschreibt, obwohl ein anderer Endpunkt gefragt
ist?**

Befund je Kandidat:

* ``baseline_eigenschaft`` - die Zeile beschreibt Alter, Geschlecht, BMI usw.,
                             gefragt ist etwas anderes. Harter
                             Verwerfungsgrund.
* ``endpunktzeile``        - die Zeile nennt keine Baseline-Eigenschaft, oder
                             die Baseline-Eigenschaft **ist** der gefragte
                             Endpunkt ("Age"). Keine Aussage.
* ``stumm``                - kein Zahlenwert, keine Groessenart oder kein
                             Zeilenschild; keine Aussage.

Die Pruefung liest kein Gold und kein Modell. Sie urteilt nur, wenn der
gefragte Endpunkt bekannt ist - ohne Endpunkt in der Frage lieber stumm als
ein falscher Verwerfungsgrund.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dcfield
from typing import List, Optional

from .endpoints import terms_of
from .semantic import is_non_endpoint_row

# Dieselbe Baseline-Eigenschaft, zwei Schreibweisen. Ohne diese
# Zusammenfuehrung gilt eine richtige BMI-Zeile als fremde Baseline-Eigenschaft,
# weil "BMI" und "body mass index" keine gemeinsamen Fachwoerter haben.
EQUIVALENT = (
    (r"\bbody[\s-]*mass[\s-]*(?:index|indices)\b", "bmi"),
    (r"\bbmi\b", "bmi"),
    (r"\bgender\b", "sex"),
)


def _canonical(text: str) -> str:
    """Schreibweisen einer Baseline-Eigenschaft auf einen Nenner bringen."""
    for pattern, token in EQUIVALENT:
        text = re.sub(pattern, token, text or "", flags=re.I)
    return text

STATE_BASELINE = "baseline_eigenschaft"
STATE_ENDPOINT = "endpunktzeile"
STATE_SILENT = "stumm"


@dataclass
class BaselineRow:
    """Befund: beschreibt diese Zeile eine Baseline-Eigenschaft?"""

    state: str = STATE_SILENT
    reason: str = ""
    label: str = ""
    shared: List[str] = dcfield(default_factory=list)

    @property
    def rejected(self) -> bool:
        return self.state == STATE_BASELINE

    def to_dict(self) -> dict:
        return {
            "state": self.state,
            "reason": self.reason,
            "label": self.label,
            "shared": list(self.shared),
        }


def check_baseline_row(
    value: Optional[float],
    *,
    field_kind: str,
    outcome: str = "",
    label: str = "",
) -> BaselineRow:
    """Beschreibt diese Zeile eine Baseline-Eigenschaft statt des Endpunkts?"""
    if not field_kind:
        return BaselineRow(state=STATE_SILENT, reason="keine_groessenart")
    if value is None:
        return BaselineRow(state=STATE_SILENT, reason="kein_zahlenwert")
    if not (label or "").strip():
        return BaselineRow(state=STATE_SILENT, reason="kein_zeilenschild")
    if not is_non_endpoint_row(label):
        return BaselineRow(
            state=STATE_ENDPOINT,
            reason="zeile_nennt_keine_baseline_eigenschaft",
            label=label,
        )

    # Ohne Endpunkt in der Frage gibt es nichts zu vergleichen. "Age" als
    # gefragter Endpunkt schuetzt die Alterszeile: dieselbe Zeile ist dann
    # keine Baseline-Eigenschaft, sondern der Endpunkt. Dasselbe gilt fuer
    # Synonyme ("BMI" gegen "Body mass index").
    requested = terms_of(_canonical(outcome))
    shared = sorted(terms_of(_canonical(label)) & requested) if requested else []
    if not requested:
        return BaselineRow(
            state=STATE_SILENT, reason="kein_endpunkt_in_der_frage", label=label
        )
    if shared:
        return BaselineRow(
            state=STATE_ENDPOINT,
            reason="baseline_eigenschaft_ist_der_endpunkt",
            label=label,
            shared=shared,
        )
    return BaselineRow(
        state=STATE_BASELINE,
        reason="zeile_beschreibt_eine_baseline_eigenschaft",
        label=label,
    )
