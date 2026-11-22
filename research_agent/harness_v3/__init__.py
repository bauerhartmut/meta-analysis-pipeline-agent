"""Harness v3 - evidenzgebundene, selbstpruefende Extraktion (Auftrag 22.11.2026).

Die Pipeline ist in einzeln testbare Stufen zerlegt; jede Stufe hat ein
eigenes Modul und ein eigenes Datenobjekt:

    ingestion      -> DocumentRef          (Identitaet, Hash, Supplemente)
    parsing        -> ParsedDocument       (Abschnitte, Tabellen, Fussnoten)
    evidence_index -> EvidenceUnit[]       (IDs, Position, Hash)
    retrieval      -> RetrievalHit[]       (feldbezogen, gold-agnostisch)
    candidates     -> Candidate[]          (Wert + Arm + Zeitpunkt + Beleg)
    verification   -> VerificationResult   (belegt die konkrete Zuordnung?)
    semantic       -> SemanticFinding[]    (Statistik, Arm, Zeitpunkt, Einheit)
    rules          -> Finding[]            (deterministisch, mit Regel-ID)
    conflicts      -> ConflictResolution   (nie nach Reihenfolge/Wahrscheinlichkeit)
    graph          -> EvidenceGraph        (Dokument -> ... -> Evidenzzelle)
    budgets        -> Budget               (Schwierigkeit aus messbaren Merkmalen)
    errors         -> ErrorCluster[]       (Fehlerklassen des Auftrags §15)
    evaluation     -> Varianten A-E        (identisches Gold, unveraenderte Metriken)
    checkpoint     -> Resume               (idempotent, keine stillen Overwrites)

Der Offline-Pfad ist vollstaendig deterministisch: kein Netz, kein Modell,
keine Kosten. Modellgestuetzte Stufen sind als Protokolle vorgesehen; ein
Aufruf derselben Modellstimme gilt nie als unabhaengiger Wahrheitsnachweis.
"""

from .schema import SCHEMA_VERSION, Candidate, CandidateState, DocumentRef, EvidenceUnit
from .evaluation import VARIANTS, aggregate_metrics, run_variant, score_cells

__all__ = [
    "SCHEMA_VERSION",
    "VARIANTS",
    "Candidate",
    "CandidateState",
    "DocumentRef",
    "EvidenceUnit",
    "aggregate_metrics",
    "run_variant",
    "score_cells",
]
