"""Stufe: Error Learning Loop (Auftrag §15).

Fehler werden nach den Klassen des Auftrags geordnet, gezaehlt, geclustert
und in **Vorschlaege** uebersetzt. Ein Vorschlag ist kein Eingriff:

* Status ist immer ``proposed``; aktiviert wird nichts automatisch.
* Gold wird nicht veraendert (``GOLD_UNCHANGED = True``), Matchingregeln
  werden nicht gelockert, Testdaten werden nicht zur Optimierung benutzt.
* Die Zuordnung ist eine dokumentierte Prioritaetskette, keine Heuristik
  ueber "wahrscheinliche" Ursachen. Eine Zelle kann mehrere Merkmale tragen;
  gezaehlt wird das erste zutreffende.

Reihenfolge (wie ``fp_zerlegung_20261121``):

1. ``fehlende_evidenz`` - keine Belegstelle
2. ``schluessel_ohne_gold`` - Feld/Arm im Gold nicht vorhanden
3. ``dublette`` - derselbe Schluessel schon belegt
4. ``falscher_arm`` - Wert ist der Wert des anderen Arms
5. ``falscher_zeitpunkt`` - Wert gehoert zu einem anderen Zeitpunkt
6. ``falsche_statistik`` - Mean/Median, SD/SE, Prozent/Anzahl
7. ``falsche_population`` - Subgruppe/ITT/PP verwechselt
8. ``skalierung`` - Faktor 100 oder Gruppengroesse
9. ``wert_anderer_record`` - Wert stammt aus einem anderen Record
10. ``wert_anderer_schluessel`` - Wert eines anderen Feldes desselben Records
11. ``wert_im_dokument`` - Zahl steht im Dokument, Zuordnung ist falsch
12. ``unbekannt`` - keine Ursache belegbar
"""

from __future__ import annotations

from dataclasses import dataclass, field as dcfield
from typing import Any, Dict, Iterable, List, Optional, Sequence

from .schema import ErrorClass, Severity

# Das Gold wird von diesem Modul nie veraendert. Der Bericht traegt beide
# Schreibweisen, damit ein Leser den Zustand pruefen kann statt ihn zu glauben.
GOLD_CHANGED = False
GOLD_UNCHANGED = True

# Klassen, die eine strukturelle Reparatur erlauben (Regel/Parser), ohne das
# Modell zu wechseln. Andere brauchen Prompt-/Evidenzarbeit.
STRUCTURAL_CLASSES = {
    ErrorClass.SKALIERUNG,
    ErrorClass.DUBLETTE,
    ErrorClass.FEHLENDE_EVIDENZ,
}


@dataclass
class Observation:
    """Ein beobachteter Fehler mit den Merkmalen, die ihn erklaeren koennen."""

    record_id: str
    field: str
    arm: str = ""
    value: Optional[float] = None
    expected: Optional[float] = None
    key_in_gold: bool = True
    duplicate_key: bool = False
    has_evidence: bool = True
    in_document: bool = True
    other_arm_value: Optional[float] = None
    other_timepoint_value: Optional[float] = None
    other_statistic_value: Optional[float] = None
    other_population_value: Optional[float] = None
    other_record_value: Optional[float] = None
    other_field_value: Optional[float] = None
    scale_hint: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "field": self.field,
            "arm": self.arm,
            "value": self.value,
            "expected": self.expected,
        }


@dataclass
class ErrorCluster:
    error_class: ErrorClass
    count: int
    share: float
    severity: Severity
    records: List[str] = dcfield(default_factory=list)
    examples: List[Dict[str, Any]] = dcfield(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_class": self.error_class.value,
            "count": self.count,
            "share": round(self.share, 4),
            "severity": self.severity.value,
            "records": self.records[:20],
            "examples": self.examples[:5],
        }


@dataclass
class ImprovementProposal:
    error_class: ErrorClass
    hypothesis: str
    change: str
    validation: str
    status: str = "proposed"
    gold_changed: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error_class": self.error_class.value,
            "hypothesis": self.hypothesis,
            "change": self.change,
            "validation": self.validation,
            "status": self.status,
            "gold_changed": self.gold_changed,
        }


def _close(a: Optional[float], b: Optional[float], tol: float = 1e-6) -> bool:
    return a is not None and b is not None and abs(a - b) <= tol


def classify(observation: Observation, *, check_evidence: bool = True) -> ErrorClass:
    """Eine Klasse je Fehler, nach dokumentierter Reihenfolge.

    ``check_evidence=False`` blendet die Belegpruefung aus. Das ist fuer
    Laeufe ohne Evidence-IDs (v2) notwendig, sonst faellt jede Zelle in
    ``fehlende_evidenz`` und die eigentliche Ursache bleibt unsichtbar.
    """
    o = observation
    if check_evidence and not o.has_evidence:
        return ErrorClass.FEHLENDE_EVIDENZ
    if not o.key_in_gold:
        return ErrorClass.SCHLUESSEL_OHNE_GOLD
    if o.duplicate_key:
        return ErrorClass.DUBLETTE
    if _close(o.value, o.other_arm_value):
        return ErrorClass.FALSCHER_ARM
    if _close(o.value, o.other_timepoint_value):
        return ErrorClass.FALSCHER_ZEITPUNKT
    if _close(o.value, o.other_statistic_value):
        return ErrorClass.FALSCHE_STATISTIK
    if _close(o.value, o.other_population_value):
        return ErrorClass.FALSCHE_POPULATION
    if o.scale_hint and o.value is not None and o.expected is not None:
        # Beide Richtungen: Prozent statt Anzahl (Wert zu gross) und Anzahl
        # statt Prozent (Wert zu klein).
        if abs(o.value / o.scale_hint - o.expected) <= 1e-6 or \
                abs(o.value * o.scale_hint - o.expected) <= 1e-6:
            return ErrorClass.SKALIERUNG
    if _close(o.value, o.other_record_value):
        return ErrorClass.WERT_ANDERER_RECORD
    if _close(o.value, o.other_field_value):
        return ErrorClass.WERT_ANDERER_SCHLUESSEL
    if o.in_document:
        return ErrorClass.WERT_IM_DOKUMENT
    return ErrorClass.UNBEKANNT


def cluster(
    observations: Sequence[Observation], *, check_evidence: bool = True
) -> List[ErrorCluster]:
    """Zaehlt und sortiert Cluster nach Haeufigkeit."""
    buckets: Dict[ErrorClass, List[Observation]] = {}
    for observation in observations:
        buckets.setdefault(classify(observation, check_evidence=check_evidence), []).append(observation)
    total = len(observations) or 1
    out: List[ErrorCluster] = []
    for error_class, items in sorted(buckets.items(), key=lambda kv: -len(kv[1])):
        records = sorted({item.record_id for item in items})
        out.append(
            ErrorCluster(
                error_class=error_class,
                count=len(items),
                share=len(items) / total,
                severity=_severity(error_class, len(items) / total),
                records=records,
                examples=[item.to_dict() for item in items[:5]],
            )
        )
    return out


def _severity(error_class: ErrorClass, share: float) -> Severity:
    if share >= 0.15 or error_class in (
        ErrorClass.FALSCHER_ARM,
        ErrorClass.FALSCHE_STATISTIK,
        ErrorClass.FEHLENDE_EVIDENZ,
    ):
        return Severity.HARD_ERROR
    if share >= 0.05 or error_class in STRUCTURAL_CLASSES:
        return Severity.WARNING
    return Severity.REVIEW


PROPOSALS: Dict[ErrorClass, ImprovementProposal] = {
    ErrorClass.FALSCHER_ARM: ImprovementProposal(
        ErrorClass.FALSCHER_ARM,
        "Die Zahl wird richtig gelesen, aber der Spalte des anderen Arms zugeordnet.",
        "Zellbindung erzwingen: Arm nur aus Spaltenkopf/Zeilenschild, Verifikation gegen den Armnamen.",
        "Dev-Split: Anteil Armfehler vor/nach; Holdout bleibt unberuehrt.",
    ),
    ErrorClass.FALSCHE_STATISTIK: ImprovementProposal(
        ErrorClass.FALSCHE_STATISTIK,
        "Kopf nennt SD/SE/IQR, die Zelle wird als andere Statistik gefuehrt.",
        "Statistik aus dem Spaltenkopf lesen und in der Verifikation gegen den Kandidaten pruefen.",
        "Synthetische Faelle (Mean/Median, SD/SE, IQR/SD) plus Dev-Zellen.",
    ),
    ErrorClass.FEHLENDE_EVIDENZ: ImprovementProposal(
        ErrorClass.FEHLENDE_EVIDENZ,
        "Zellen ohne nachpruefbare Fundstelle sind nicht unterscheidbar von Lesefehlern.",
        "Kein Wert ohne Evidence-ID ausgeben; Zustand INSUFFICIENT_EVIDENCE.",
        "DoD-Kriterium: jede Zelle mit Beleg oder explizit unzureichend.",
    ),
    ErrorClass.SKALIERUNG: ImprovementProposal(
        ErrorClass.SKALIERUNG,
        "Prozent/Anzahl oder x1000 werden verwechselt.",
        "Einheit aus Kopf/Fussnote lesen, Faktor nur mit dokumentierter Regel anwenden.",
        "Regeltest H3-PCT-006/H3-CNT-007 und synthetische Skalierungsfaelle.",
    ),
    ErrorClass.DUBLETTE: ImprovementProposal(
        ErrorClass.DUBLETTE,
        "Derselbe Schluessel wird zweimal belegt.",
        "Dublettenpruefung vor der Ausgabe, Konflikt statt stiller Auswahl.",
        "Regressionstest auf der fixierten Predictionsdatei.",
    ),
    ErrorClass.SCHLUESSEL_OHNE_GOLD: ImprovementProposal(
        ErrorClass.SCHLUESSEL_OHNE_GOLD,
        "Das Modell meldet Felder, die das Gold nicht traegt.",
        "Nur Felder ausgeben, deren Groesse im Dokument belegt ist (Tabellenkopf/Zeile).",
        "Dev-Zellen; keine Goldaenderung.",
    ),
}


def propose(clusters: Iterable[ErrorCluster]) -> List[ImprovementProposal]:
    """Vorschlaege fuer die groessten Cluster; nichts wird angewandt."""
    out: List[ImprovementProposal] = []
    for cluster_item in clusters:
        proposal = PROPOSALS.get(cluster_item.error_class)
        if proposal is None:
            continue
        out.append(proposal)
    return out


def learning_report(
    observations: Sequence[Observation], *, check_evidence: bool = True
) -> Dict[str, Any]:
    clusters = cluster(observations, check_evidence=check_evidence)
    return {
        "observations": len(observations),
        "clusters": [c.to_dict() for c in clusters],
        "proposals": [p.to_dict() for p in propose(clusters)],
        "gold_changed": GOLD_CHANGED,
        "note": (
            "Vorschlaege sind nicht aktiv. Aktivierung nur nach Messung auf dem "
            "Dev-Split und dokumentierter Freigabe."
        ),
    }
