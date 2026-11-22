"""Stufe 4: Gold-agnostisches Structural Retrieval (Auftrag §7).

Die Suchanfrage enthaelt ausschliesslich Zielmerkmale: Feld, Arm, Population,
Zeitpunkt, Statistiktyp, Einheit, Endpunktdefinition. Ein Goldwert oder ein
aus dem Gold abgeleiteter Hinweis ist nicht Teil der Anfrage; ``RetrievalQuery``
weist unbekannte Felder ab, und ``build_queries`` liest nur ``context`` und
``timepoint.target`` aus dem Record — nie ``gold``.

Priorisierung der Fundstellen (Auftrag §7):

1. Tabelle mit passendem Endpunkt-/Feldhinweis
2. Tabellenzeile, Tabellenzelle
3. Tabellenkopf (Spaltenzuordnung), Tabellenfussnote (Definition, Einheit)
4. Results-Abschnitt
5. Methods (statistische Definitionen)
6. Supplement
7. Abstract

Widersprechende Fundstellen werden nicht verworfen: ``retrieve`` gibt alle
Treffer mit Relevanz und Begruendung zurueck. Die Auswahl eines Wertes ist
nicht Aufgabe des Retrievals.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dcfield
from typing import Any, Dict, List, Tuple

from .evidence_index import EvidenceIndex
from .schema import FIELDS, FIELD_KIND, RetrievalHit, RetrievalQuery, UnitKind

KIND_PRIORITY: Dict[UnitKind, float] = {
    UnitKind.TABLE: 0.30,
    UnitKind.TABLE_ROW: 0.25,
    UnitKind.TABLE_CELL: 0.25,
    UnitKind.TABLE_HEADER: 0.15,
    UnitKind.FOOTNOTE: 0.15,
    UnitKind.SECTION: 0.05,
    UnitKind.PARAGRAPH: 0.0,
    UnitKind.CAPTION: 0.10,
}

# Abschnittsgewicht (Auftrag §7 Prioritaet 4-7).
SECTION_PRIORITY = {
    "results": 0.20,
    "result": 0.20,
    "methods": 0.10,
    "method": 0.10,
    "supplement": 0.05,
    "abstract": 0.0,
    "discussion": -0.05,
}


@dataclass
class RetrievalResult:
    query: RetrievalQuery
    hits: List[RetrievalHit] = dcfield(default_factory=list)
    notes: List[str] = dcfield(default_factory=list)

    def evidence_ids(self) -> List[str]:
        return [hit.evidence_id for hit in self.hits]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "query": self.query.to_dict(),
            "hits": [
                {"evidence_id": h.evidence_id, "relevance": h.relevance,
                 "reasons": h.reasons, "kind": h.kind.value}
                for h in self.hits
            ],
            "notes": self.notes,
        }


def build_queries(record: Dict[str, Any]) -> List[RetrievalQuery]:
    """Anfragen fuer alle acht Felder aus Record-Metadaten (ohne Gold).

    Gelesen werden ausschliesslich ``context`` (Intervention, Comparator,
    Endpunkt, Endpunkttyp) und ``timepoint.target``. ``gold`` wird nicht
    angefasst; das ist die Data-Leakage-Grenze des Auftrags.
    """
    context = record.get("context") or {}
    endpoint = str(context.get("outcome") or "").strip()
    timepoint_block = record.get("timepoint") or {}
    target = str(timepoint_block.get("target") or "").strip()
    if "not stated" in target.lower():
        target = ""
    queries: List[RetrievalQuery] = []
    for field_name in FIELDS:
        kind = FIELD_KIND[field_name]
        statistic = {
            "group_size": "count",
            "events": "event_count",
            "mean": "arithmetic_mean",
            "sd": "standard_deviation",
        }[kind]
        queries.append(
            RetrievalQuery(
                field=field_name,
                arm="intervention" if field_name.startswith("intervention") else "comparator",
                timepoint=target,
                statistic=statistic,
                endpoint=endpoint,
            )
        )
    return queries


def retrieve(
    index: EvidenceIndex,
    query: RetrievalQuery,
    limit: int = 8,
    min_relevance: float = 0.20,
) -> RetrievalResult:
    """Feldbezogene Suche mit nachvollziehbarer Relevanz."""
    result = RetrievalResult(query=query)
    raw = index.structural_search(query, limit=limit * 3)
    hits: List[RetrievalHit] = []
    for evidence_id, score, reasons in raw:
        unit = index.get(evidence_id)
        if unit is None:
            continue
        adjusted = score + KIND_PRIORITY.get(unit.kind, 0.0)
        section = (unit.section or "").lower()
        for key, bonus in SECTION_PRIORITY.items():
            if key in section:
                adjusted += bonus
                reasons.append(f"abschnitt:{key}")
                break
        if unit.kind is UnitKind.SECTION and "methods" in section and query.statistic:
            adjusted += 0.10
            reasons.append("statistische_definition")
        adjusted = round(adjusted, 4)
        if adjusted < min_relevance:
            continue
        hits.append(
            RetrievalHit(evidence_id=evidence_id, relevance=adjusted,
                         reasons=reasons, kind=unit.kind)
        )
    hits.sort(key=lambda h: (-h.relevance, h.evidence_id))
    result.hits = hits[:limit]
    if not hits:
        result.notes.append("keine_fundstelle")
    if len({h.relevance for h in hits}) == 1 and len(hits) > 1:
        result.notes.append("gleichstand_mehrere_fundstellen")
    return result


def retrieve_record(
    index: EvidenceIndex, record: Dict[str, Any], limit: int = 6
) -> Dict[str, RetrievalResult]:
    """Alle acht Anfragen eines Records; gibt ``{feld: Ergebnis}`` zurueck."""
    out: Dict[str, RetrievalResult] = {}
    for query in build_queries(record):
        out[query.field] = retrieve(index, query, limit=limit)
    return out


def priority_table(hits: List[RetrievalHit]) -> List[Tuple[str, float]]:
    """Fuer Berichte: Fundstellen in Rangfolge, ohne Auswahl."""
    return [(h.evidence_id, h.relevance) for h in hits]
