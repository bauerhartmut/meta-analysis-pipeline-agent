"""Stufe: Evidence Graph (Auftrag §12).

Beziehungen, die erhalten bleiben muessen:

    Document -> Study(Record) -> Population / Arm -> Timepoint -> Endpoint
             -> Statistic -> Value -> Evidence Cell

Keine Graphdatenbank: ein JSON-Objekt mit Knoten und Kanten genuegt, solange
jede Kante auf existierende Knoten zeigt. ``validate()`` prueft genau das —
eine Kante ins Leere waere eine erfundene Provenienz.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dcfield
from typing import Dict, Iterable, List, Optional

from .evidence_index import EvidenceIndex
from .schema import Candidate, FinalCell, VerificationResult

NODE_KINDS = (
    "document", "study", "population", "arm", "timepoint", "endpoint",
    "statistic", "value", "evidence",
)


@dataclass
class GraphNode:
    kind: str
    node_id: str
    label: str = ""
    attributes: Dict[str, object] = dcfield(default_factory=dict)

    def to_dict(self) -> Dict[str, object]:
        return {
            "kind": self.kind,
            "id": self.node_id,
            "label": self.label,
            "attributes": self.attributes,
        }


@dataclass
class GraphEdge:
    source: str
    target: str
    relation: str

    def to_dict(self) -> Dict[str, str]:
        return {"source": self.source, "target": self.target, "relation": self.relation}


@dataclass
class EvidenceGraph:
    nodes: Dict[str, GraphNode] = dcfield(default_factory=dict)
    edges: List[GraphEdge] = dcfield(default_factory=list)

    def add_node(self, node_kind: str, node_id: str, label: str = "", **attributes: object) -> str:
        if node_kind not in NODE_KINDS:
            raise ValueError(f"unbekannter Knotentyp: {node_kind!r}")
        if node_id not in self.nodes:
            self.nodes[node_id] = GraphNode(kind=node_kind, node_id=node_id, label=label,
                                            attributes=dict(attributes))
        return node_id

    def add_edge(self, source: str, target: str, relation: str) -> None:
        edge = GraphEdge(source=source, target=target, relation=relation)
        if edge not in self.edges:
            self.edges.append(edge)

    def validate(self) -> List[str]:
        problems: List[str] = []
        for edge in self.edges:
            if edge.source not in self.nodes:
                problems.append(f"kante_ohne_quelle: {edge.source} -> {edge.target}")
            if edge.target not in self.nodes:
                problems.append(f"kante_ohne_ziel: {edge.source} -> {edge.target}")
        return problems

    def to_dict(self) -> Dict[str, object]:
        return {
            "nodes": [node.to_dict() for node in self.nodes.values()],
            "edges": [edge.to_dict() for edge in self.edges],
            "checks": {"valid": not self.validate(), "problems": self.validate()},
        }


def build_record_graph(
    record_id: str,
    document_id: str,
    cells: Iterable[FinalCell],
    candidates: Iterable[Candidate],
    verifications: Iterable[VerificationResult],
    index: EvidenceIndex,
    context: Optional[Dict[str, object]] = None,
) -> EvidenceGraph:
    """Graph eines Records; nur belegte Beziehungen werden gezeichnet."""
    context = context or {}
    graph = EvidenceGraph()
    document_node = graph.add_node("document", f"document:{document_id}", document_id)
    study_node = graph.add_node("study", f"study:{record_id or document_id}", record_id or document_id)
    graph.add_edge(document_node, study_node, "beschreibt")

    population_label = str(context.get("population") or "")
    population_node = ""
    if population_label:
        population_node = graph.add_node(
            "population", f"population:{record_id}:{population_label}", population_label
        )
        graph.add_edge(study_node, population_node, "population")

    endpoint_label = str(context.get("outcome") or "")
    endpoint_node = ""
    if endpoint_label:
        endpoint_node = graph.add_node("endpoint", f"endpoint:{record_id}", endpoint_label)

    candidate_by_id = {c.candidate_id: c for c in candidates}
    for cell in cells:
        if cell.state != "FOUND" or cell.value is None:
            continue
        arm_node = graph.add_node("arm", f"arm:{record_id}:{cell.arm}", cell.arm)
        graph.add_edge(study_node, arm_node, "arm")
        if population_node:
            graph.add_edge(population_node, arm_node, "enthaelt")
        statistic_node = graph.add_node(
            "statistic", f"statistic:{record_id}:{cell.field}:{cell.statistic}",
            cell.statistic or "unknown",
        )
        graph.add_edge(arm_node, statistic_node, "kennzahl")
        if endpoint_node:
            graph.add_edge(endpoint_node, statistic_node, "gemessen_als")
        value_node = graph.add_node(
            "value", f"value:{record_id}:{cell.field}:{cell.arm}",
            f"{cell.raw_value or cell.value}",
            normalized=cell.value, field=cell.field,
        )
        graph.add_edge(statistic_node, value_node, "wert")
        timepoint = str(context.get("timepoint") or "")
        if timepoint:
            tp_node = graph.add_node("timepoint", f"timepoint:{record_id}:{timepoint}", timepoint)
            graph.add_edge(value_node, tp_node, "zeitpunkt")
        for evidence_id in cell.evidence_ids:
            unit = index.get(evidence_id)
            if unit is None:
                continue
            evidence_node = graph.add_node(
                "evidence", f"evidence:{evidence_id}", evidence_id,
                kind=unit.kind.value, start=unit.start, end=unit.end,
                content_hash=unit.content_hash, parser=unit.parser_source,
            )
            graph.add_edge(value_node, evidence_node, "belegt_durch")
    return graph
