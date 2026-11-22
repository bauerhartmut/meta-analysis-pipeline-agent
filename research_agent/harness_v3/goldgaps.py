"""Auftrag §17: die nicht extrahierten Goldwerte klassifizieren.

Für jeden Goldwert, der im Lauf nicht getroffen wurde, wird **dokumentiert**,
warum:

    dokument_fehlt            kein Volltextpfad oder Datei nicht lesbar
    volltext_leer             Datei vorhanden, aber kein Text
    wert_im_volltext          Zahl steht woertlich im Text -> extrahierbar
    supplement_fehlt          nur im Supplement vermutet, Datei fehlt
    nur_indirekt_ableitbar    Endpunktbegriffe vorhanden, Zahl nicht woertlich
    unklar                    keine der obigen Aussagen belegbar

Es wird **nichts** am Gold geaendert. Die Klassifikation ist eine Sichtung
mit Beleg (Fundstelle oder deren Fehlen), keine Korrektur. Eine manuelle
Goldrevision bleibt ein eigener, nachvollziehbarer Prozess.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .evaluation import gold_cells, prediction_cells, zahl

GAP_STATUSES = (
    "dokument_fehlt",
    "volltext_leer",
    "wert_im_volltext",
    "supplement_fehlt",
    "nur_indirekt_ableitbar",
    "unklar",
)

GOLD_CHANGED = False


@dataclass
class GapRecord:
    record_id: str
    document_id: str
    field: str
    arm: str
    value: float
    status: str = "unklar"
    evidence: str = ""
    note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "document_id": self.document_id,
            "field": self.field,
            "arm": self.arm,
            "value": self.value,
            "status": self.status,
            "evidence": self.evidence,
            "note": self.note,
        }


def _number_forms(value: float) -> List[str]:
    forms = {f"{value:g}", f"{value:.1f}", f"{value:.2f}", f"{value:.3f}"}
    return sorted(forms | {form.replace(".", ",") for form in forms})


def classify_gap(
    record: Dict[str, Any],
    cell: Dict[str, Any],
    fulltext: str,
    *,
    document_available: bool,
    supplement_paths: Sequence[str] = (),
    supplement_available: bool = False,
    repo_root: Path | str = ".",
) -> GapRecord:
    record_id = str(record.get("record_id") or "")
    document_id = str((record.get("document") or {}).get("id") or "")
    value = zahl(cell.get("value"))
    if value is None:
        raise ValueError("Goldzelle ohne Zahl ist nicht klassifizierbar")
    base = GapRecord(
        record_id=record_id,
        document_id=document_id,
        field=str(cell.get("field") or ""),
        arm=str(cell.get("arm") or ""),
        value=value,
    )
    if not document_available:
        base.status = "dokument_fehlt"
        base.note = "kein lesbarer Volltextpfad"
        return base
    if not fulltext.strip():
        base.status = "volltext_leer"
        base.note = "Datei vorhanden, Text leer"
        return base
    for form in _number_forms(value):
        position = fulltext.find(form)
        if position >= 0:
            base.status = "wert_im_volltext"
            base.evidence = fulltext[max(0, position - 80): position + len(form) + 80]
            base.note = "Zahl steht woertlich im Volltext -> Extraktion pruefen"
            return base
    if supplement_paths and not supplement_available:
        base.status = "supplement_fehlt"
        base.note = f"Supplement referenziert, nicht lesbar: {', '.join(supplement_paths[:3])}"
        return base
    endpoint = str((record.get("context") or {}).get("outcome") or "").lower()
    tokens = [token for token in endpoint.split() if len(token) > 3]
    if tokens and all(token in fulltext.lower() for token in tokens):
        base.status = "nur_indirekt_ableitbar"
        base.note = "Endpunktbegriffe vorhanden, Zahl nicht woertlich"
        return base
    base.status = "unklar"
    return base


def classify_missing(
    records: Sequence[Dict[str, Any]],
    predictions: Dict[str, Dict[str, Any]],
    repo_root: Path | str = ".",
    document_refs: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Alle nicht getroffenen Goldzellen mit Status und Zaehlung."""
    root = Path(repo_root)
    gaps: List[GapRecord] = []
    cache: Dict[str, str] = {}
    for record in records:
        record_id = str(record.get("record_id") or "")
        row = predictions.get(record_id)
        hit_values = {
            (str(cell.get("field")), str(cell.get("arm") or "").lower(),
             round(zahl(cell.get("value")), 6))
            for cell in prediction_cells(row)
            if zahl(cell.get("value")) is not None
        }
        document = record.get("document") or {}
        path = str(document.get("path") or "")
        document_id = str(document.get("id") or "")
        if document_id not in cache:
            try:
                cache[document_id] = (root / path).read_text(encoding="utf-8", errors="replace") if path else ""
            except OSError:
                cache[document_id] = ""
        fulltext = cache[document_id]
        ref = (document_refs or {}).get(document_id)
        supplement_paths = list(getattr(ref, "supplements", []) or [])
        supplement_available = any((root / p).exists() for p in supplement_paths)
        for cell in gold_cells(record):
            value = zahl(cell.get("value"))
            if value is None:
                continue
            key = (str(cell.get("field") or ""), str(cell.get("arm") or "").lower(), round(value, 6))
            if key in hit_values:
                continue
            gaps.append(
                classify_gap(
                    record, cell, fulltext,
                    document_available=bool(path) and bool(fulltext),
                    supplement_paths=supplement_paths,
                    supplement_available=supplement_available,
                    repo_root=root,
                )
            )
    counts: Dict[str, int] = {}
    for gap in gaps:
        counts[gap.status] = counts.get(gap.status, 0) + 1
    return {
        "gaps": len(gaps),
        "counts": counts,
        "records": len({gap.record_id for gap in gaps}),
        "gold_changed": GOLD_CHANGED,
        "detail": [gap.to_dict() for gap in gaps],
        "note": (
            "Sichtung, keine Goldaenderung. 'wert_im_volltext' heisst: die Zahl "
            "ist extrahierbar und der Lauf hat sie verfehlt."
        ),
    }
