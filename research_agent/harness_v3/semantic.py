"""Stufe 7: Semantic Validation (Auftrag §10).

Klassifiziert, was eine Zelle bedeutet, bevor sie als Wert gilt:

* Statistiktyp (Mean, Median, SD, SE, IQR, CI, Prozent, Anzahl, Ereigniszahl,
  HR/OR/RR, Differenz, Change from baseline),
* Arm und Population (Intervention, Kontrolle, Placebo, Subgruppe, ITT/PP),
* Zeitpunkt (Baseline, Follow-up, End of treatment, konkrete Angabe),
* Einheit (Original, Skalierung, Prozent vs. Anzahl, Dezimalkomma),
* Studiendesign (Parallel, Crossover, Cluster, Mehrarm, Wiederholungsmessung).

Regeln des Moduls:

* Nur **belegbare** Klassifikationen. Was nicht erkannt wird, heisst
  ``unknown`` und wird als unklar gemeldet, nicht geraten.
* Einheiten werden **nicht** still umgerechnet. ``normalize_unit`` liefert
  einen Faktor nur mit dokumentierter Regel; ohne Regel bleibt Faktor 1 und
  ``rule = ""``.
* Crossover wird nur erkannt, wenn der Text es sagt. Ein gepaarter Test wird
  daraus nicht abgeleitet; die Streuungsart bleibt unklar markiert.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from .schema import FIELDS, FIELD_KIND, Finding, Severity

# Reihenfolge ist bindend: "mean (SD)" ist SD fuer die Streuung und Mean fuer
# den Wert - die Erkennung laeuft deshalb getrennt fuer Zelle und Kopf.
STATISTIC_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"interquartile|\biqr\b", "iqr"),
    (r"standard\s+error|\bs\.?e\.?\b|\bsem\b", "standard_error"),
    (r"standard\s+deviation|\bs\.?d\.?\b|plus[- ]minus|±", "standard_deviation"),
    (r"95\s*%\s*(?:confidence|ci)|\bci\b", "confidence_interval"),
    (r"\bmedian\b", "median"),
    (r"\bmean\b|\baverage\b|arithmetic", "arithmetic_mean"),
    (r"hazard\s+ratio|\bhr\b", "hazard_ratio"),
    (r"odds\s+ratio|\bor\b", "odds_ratio"),
    (r"risk\s+ratio|relative\s+risk|\brr\b", "risk_ratio"),
    (r"change\s+from\s+baseline|\bchange\b", "change_from_baseline"),
    (r"\bdifference\b|mean\s+diff", "difference"),
    (r"\bpercentage\b|\bproportion\b|\bpercent\b|%", "percentage"),
    (r"\bevents?\b|\bcases\b|\bdeaths\b", "event_count"),
    (r"\bnumber\b|\bcount\b|\bn\b", "count"),
)

DESIGN_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"cross[- ]?over|within[- ]subject|crossed over", "crossover"),
    (r"cluster[- ]randomi[sz]ed|cluster[- ]rct|cluster randomised", "cluster_rct"),
    (r"factorial", "factorial"),
    (r"three[- ]arm|three groups|four groups|multi[- ]arm|multiple arms", "multi_arm"),
    (r"repeated measures|repeated[- ]measure", "repeated_measures"),
    (r"randomi[sz]ed|randomly assigned|random allocation", "parallel_rct"),
)

# Einheiten, die im Korpus als Kopf oder Zellzusatz vorkommen.
UNIT_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"×\s*10\s*[\^³]?\s*3?|x\s*10\s*[\^³]?\s*3?|10\s*[\^³]{1}\s*3|thousands",
     "scale_1000"),
    (r"\bmmhg\b", "mmHg"),
    (r"\bmg/dl\b|\bmg\s*/\s*dl\b", "mg/dL"),
    (r"\bkg/m2\b|\bkg\s*/\s*m2\b", "kg/m2"),
    (r"\bmmol/l\b", "mmol/L"),
    (r"\bkg\b", "kg"),
    (r"\bcm\b", "cm"),
    (r"%", "%"),
)

POPULATION_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"intention[- ]to[- ]treat|\bitt\b", "intention_to_treat"),
    (r"per[- ]protocol|\bpp\b", "per_protocol"),
    (r"subgroup|sub-group|stratum", "subgroup"),
    (r"overall|total|whole cohort|entire cohort", "overall_cohort"),
)

TIMEPOINT_PATTERNS: Tuple[Tuple[str, str], ...] = (
    (r"baseline|week\s*0|day\s*0|month\s*0", "baseline"),
    (r"end of treatment|end[- ]of[- ]study|post[- ]test", "end_of_treatment"),
    (r"follow[- ]?up|final", "follow_up"),
)


@dataclass
class SemanticContext:
    design: str = "unknown"
    design_evidence: str = ""
    population: str = ""


def classify_statistic(text: str) -> str:
    """Erster passender Statistiktyp; ``unknown``, wenn keiner passt."""
    lowered = (text or "").lower()
    for pattern, name in STATISTIC_PATTERNS:
        if re.search(pattern, lowered, re.I):
            return name
    return "unknown"


def classify_design(text: str) -> Tuple[str, str]:
    """Design plus woertliche Textstelle, die es belegt (leer = unklar)."""
    for pattern, name in DESIGN_PATTERNS:
        match = re.search(pattern, text or "", re.I)
        if match:
            return name, match.group(0)
    return "unknown", ""


def detect_design(text: str) -> SemanticContext:
    design, evidence = classify_design(text)
    population = "unknown"
    for pattern, name in POPULATION_PATTERNS:
        if re.search(pattern, text or "", re.I):
            population = name
            break
    return SemanticContext(design=design, design_evidence=evidence, population=population)


def classify_timepoint(text: str) -> str:
    for pattern, name in TIMEPOINT_PATTERNS:
        if re.search(pattern, text or "", re.I):
            return name
    return "unknown"


def normalize_unit(text: str) -> Tuple[str, float, str]:
    """(Einheit, Faktor, Regel-ID). Ohne Regel bleibt der Faktor 1.

    Die einzige Skalierung, die automatisch angewandt wird, ist ein
    **ausdruecklich im Kopf/Fussnote genannter** Tausenderfaktor. Ein
    Dezimalkomma wird nicht als Skalierung behandelt, sondern bei der
    Zahlenlesung aufgeloest.
    """
    lowered = (text or "").lower()
    for pattern, name in UNIT_PATTERNS:
        if re.search(pattern, lowered, re.I):
            if name == "scale_1000":
                return "x1000", 1000.0, "RULE-SCALE-1000"
            return name, 1.0, ""
    return "", 1.0, ""


def percent_in_cell(text: str) -> bool:
    return "%" in (text or "")


def cell_statistic(text: str, kind: str, outcome_type: str = "") -> Tuple[str, str]:
    """Statistik einer Zelle plus Begruendung.

    ``8 (33)`` bei binaerem Endpunkt ist Ereigniszahl plus Prozentwert;
    ``35.6 (14.5)`` bei kontinuierlichem Endpunkt ist Mean plus SD. Die
    Unterscheidung kommt aus ``context.outcome_type`` — einer
    Record-Eigenschaft, nicht aus Gold.
    """
    stripped = (text or "").strip()
    pair = re.fullmatch(
        r"(?P<a>-?\d+(?:[.,]\d+)?)\s*\(\s*(?P<b>-?\d+(?:[.,]\d+)?)\s*%?\s*\)", stripped
    )
    if pair:
        if kind == "events" or outcome_type.lower() == "binary":
            return "event_count", "ereigniszahl_mit_prozent"
        if kind == "sd":
            return "unknown", "streuungspaar"
        return "arithmetic_mean", "mean_mit_streuung"
    if percent_in_cell(stripped):
        return "percentage", "prozentzeichen"
    if kind == "group_size":
        return "count", "gruppengroesse"
    if kind == "events":
        return "event_count", "ereignisfeld"
    if kind == "sd":
        return classify_statistic(text) if classify_statistic(text) != "unknown" else "standard_deviation", "streuungsfeld"
    statistic = classify_statistic(text)
    return (statistic if statistic != "unknown" else "arithmetic_mean"), "feldsemantik"


# Administrative Zeilen, die nie den gesuchten Endpunkt tragen. Bewusst eine
# kurze, belegbare Liste — keine Heuristik ueber "unwahrscheinliche" Zahlen.
# "Weight" und "BMI" sind nur dann Baseline-Eigenschaften, wenn die Zeile
# keine Veraenderung nennt: "Weight gain" ist der Endpunkt, "Weight (kg)" in
# der Baseline-Tabelle nicht. Ohne diese Unterscheidung wuerde die
# Endpunktpruefung genau die Zeile ueberspringen, die sie pruefen soll.
NON_ENDPOINT_LABELS = re.compile(
    r"^\s*(?:age|ages|sex|gender|male|female|men|women|"
    r"bmi(?!\s*(?:change|gain|loss|increase|decrease|reduction))|"
    r"body mass index|weight(?!\s*(?:change|gain|loss|increase|decrease|reduction))|"
    r"height|race|ethnicity|smoking|smokers|education|income|"
    r"duration of (?:surgery|anaesthesia|anesthesia|operation)|"
    r"p[\s-]*value|baseline characteristics|demographic[s]?)\b",
    re.I,
)


def is_non_endpoint_row(row_label: str) -> bool:
    return bool(NON_ENDPOINT_LABELS.match(row_label or ""))


def semantic_findings(
    field_name: str,
    arm: str,
    statistic: str,
    unit_original: str,
    header: str,
    row_label: str,
    evidence_ids: List[str],
    timepoint: str = "",
    context: Optional[SemanticContext] = None,
) -> List[Finding]:
    """Widersprueche zwischen Feld, Arm, Zeitpunkt, Statistik und Einheit.

    Alle Befunde sind ``REVIEW``: sie sind ein Verdacht, keine Widerlegung.
    Die harte Entscheidung treffen die deterministischen Regeln (``rules.py``).
    """
    findings: List[Finding] = []
    kind = FIELD_KIND.get(field_name, "")
    header_stat = classify_statistic(header)

    if kind == "sd" and header_stat in ("arithmetic_mean", "median") and "sd" not in header.lower():
        # Kopf nennt nur den Mittelwert; die Zelle ist dann meist "(SD)"
        # in Klammern, was der Zellparser bereits getrennt hat.
        if "(sd" not in header.lower() and "(se" not in header.lower():
            findings.append(
                Finding(
                    rule_id="H3-SEM-001",
                    severity=Severity.REVIEW,
                    message="Streuungsfeld, aber der Spaltenkopf nennt keine Streuung",
                    evidence_ids=evidence_ids,
                )
            )
    if kind == "sd" and header_stat in ("standard_error", "iqr", "confidence_interval"):
        findings.append(
            Finding(
                rule_id="H3-SEM-002",
                severity=Severity.REVIEW,
                message=f"Spaltenkopf nennt {header_stat}, nicht SD",
                evidence_ids=evidence_ids,
            )
        )
    if kind == "events" and percent_in_cell(statistic) or (kind == "events" and statistic == "percentage"):
        findings.append(
            Finding(
                rule_id="H3-SEM-003",
                severity=Severity.REVIEW,
                message="Prozentwert in einem Ereigniszahl-Feld",
                evidence_ids=evidence_ids,
            )
        )
    if kind == "group_size" and unit_original == "%":
        findings.append(
            Finding(
                rule_id="H3-SEM-004",
                severity=Severity.REVIEW,
                message="Prozentwert als Gruppengroesse",
                evidence_ids=evidence_ids,
            )
        )
    if is_non_endpoint_row(row_label) and kind in ("mean", "sd", "events"):
        findings.append(
            Finding(
                rule_id="H3-SEM-005",
                severity=Severity.REVIEW,
                message=f"Zeilenschild '{row_label}' beschreibt eine Baseline-Eigenschaft, nicht den Endpunkt",
                evidence_ids=evidence_ids,
            )
        )
    if timepoint:
        haystack = f"{header} {row_label}".lower()
        if timepoint.lower() not in haystack:
            findings.append(
                Finding(
                    rule_id="H3-SEM-006",
                    severity=Severity.REVIEW,
                    message=f"Zeitpunkt '{timepoint}' steht nicht im Spaltenkopf oder Zeilenschild",
                    evidence_ids=evidence_ids,
                )
            )
    if context and context.design == "crossover" and kind == "sd":
        findings.append(
            Finding(
                rule_id="H3-SEM-007",
                severity=Severity.REVIEW,
                message="Crossover-Design: gepaarte und unabhaengige Streuung nicht unterscheidbar",
                evidence_ids=evidence_ids,
            )
        )
    if arm and header:
        other = "comparator" if arm == "intervention" else "intervention"
        if _arm_terms(other) & set(re.findall(r"[a-z]+", header.lower())) and not (
            _arm_terms(arm) & set(re.findall(r"[a-z]+", header.lower()))
        ):
            findings.append(
                Finding(
                    rule_id="H3-SEM-008",
                    severity=Severity.REVIEW,
                    message=f"Spaltenkopf gehoert eher zum {other} als zum {arm}",
                    evidence_ids=evidence_ids,
                )
            )
    return findings


def _arm_terms(arm: str) -> set:
    if arm == "intervention":
        return {"intervention", "treatment", "treated", "experimental", "active"}
    if arm == "comparator":
        return {"comparator", "control", "placebo", "usual", "sham", "untreated"}
    return set()


def field_kind(field_name: str) -> str:
    if field_name not in FIELDS:
        raise ValueError(f"unbekanntes Feld: {field_name!r}")
    return FIELD_KIND[field_name]
