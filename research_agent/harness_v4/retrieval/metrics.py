"""Retrieval-Metriken und Recall-Audit (Auftrag §8).

Gold wird **nur hier** gelesen, ausschliesslich zur Diagnose. Der
Produktivpfad (Index, Suche) kennt keine Goldzelle und keinen Zielwert.

Zwei Recall-Zahlen, weil eine allein irrefuehrt:

* ``value_recall`` - irgendein Treffer enthaelt den Goldwert als Zahl. Das ist
  die Obergrenze der Verfuegbarkeit, kein Beleg.
* ``context_recall`` - der Treffer enthaelt den Wert **und** sein Kontext
  (Kopfpfad, Zeilenschild, Abschnitt) nennt die Groessenart oder den Arm. Das
  ist die belastbarere Zahl; sie ist absichtlich streng.

Beide werden je Kanal und insgesamt ausgewiesen. Der Nenner ist immer die Zahl
der numerischen Goldzellen im Auswertungsumfang.
"""

from __future__ import annotations

import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from ...harness_v3.schema import FIELD_KIND, KIND_TOKENS
from .expansion import stem, tokens
from .index import ARM_TERMS, CHANNELS, ChannelHit

TOLERANCE = 1e-6
NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")


def numbers_in(text: str) -> List[float]:
    normalized = re.sub(r"-\s+(?=\d)", "-", (text or "").replace("\u2212", "-"))
    out: List[float] = []
    for match in NUMBER_RE.finditer(normalized):
        token = match.group(0)
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+", token):
            token = token.replace(",", "")
        elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", token):
            token = token.replace(".", "")
        else:
            token = token.replace(",", ".")
        try:
            out.append(float(token))
        except ValueError:
            continue
    return out


def contains_value(text: str, value: float) -> bool:
    return any(abs(number - value) <= TOLERANCE for number in numbers_in(text))


def _gold_cells(record: Dict[str, Any]) -> List[Dict[str, Any]]:
    cells = []
    for cell in ((record.get("gold") or {}).get("cells") or []):
        value = cell.get("value")
        if value is None or isinstance(value, bool):
            continue
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            continue
        field_name = str(cell.get("field") or "")
        arm = str(cell.get("arm") or "")
        if not arm:
            if field_name.startswith("intervention"):
                arm = "intervention"
            elif field_name.startswith("comparator"):
                arm = "comparator"
        cells.append({"field": field_name, "arm": arm, "value": numeric})
    return cells


SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def sentences_with_value(text: str, value: float) -> List[str]:
    """Nur die Saetze, in denen der Wert steht.

    Der Abschnitt ist zu grob: Steht "mean" in Satz 1 und der Wert in Satz 4,
    waere der Kontext faelschlich belegt. Geprueft wird deshalb satzweise.
    """
    return [
        sentence for sentence in SENTENCE_SPLIT.split(text or "")
        if contains_value(sentence, value)
    ]


def _context_matches(hit: ChannelHit, field_name: str, arm: str, value: float) -> bool:
    kind_terms = {stem(term) for term in KIND_TOKENS.get(FIELD_KIND.get(field_name, ""), ())}
    context = _tokens(hit.header, hit.row_label)
    if kind_terms & context:
        return True
    if ARM_TERMS.get(arm, set()) & context:
        return True
    # Prosa (E2): Der Ergebnissatz selbst traegt Groessenart und Arm, nicht der
    # Abschnittstitel - und nur der Satz mit der Zahl zaehlt.
    if hit.channel in ("C", "D"):
        for sentence in sentences_with_value(hit.text, value):
            sentence_tokens = _tokens(sentence)
            if kind_terms & sentence_tokens and ARM_TERMS.get(arm, set()) & sentence_tokens:
                return True
    return False


def _tokens(*parts: str) -> Set[str]:
    out: Set[str] = set()
    for part in parts:
        for token in tokens(part or ""):
            out.add(stem(token))
    return out


def retrieval_metrics(
    records: Sequence[Dict[str, Any]],
    reports: Dict[str, Dict[str, Dict[str, Any]]],
    indexes: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Recall je Kanal plus Audit der verfehlten Goldzellen."""
    gold_total = 0
    value_hits = 0
    context_hits = 0
    per_channel: Dict[str, Dict[str, int]] = {
        channel: {"value_hits": 0, "context_hits": 0, "available_hits": 0}
        for channel in CHANNELS
    }
    unavailable: Counter = Counter()
    misses: List[Dict[str, Any]] = []
    hits_total = 0
    hit_channels: Counter = Counter()

    for record in records:
        record_id = str(record.get("record_id") or "")
        report = reports.get(record_id) or {}
        for cell in _gold_cells(record):
            field_name = cell["field"]
            arm = cell["arm"]
            value = cell["value"]
            channels = report.get(field_name) or {}
            gold_total += 1
            found_value = False
            found_context = False
            index = (indexes or {}).get(record_id)
            for channel in CHANNELS:
                if index is not None:
                    available_units = index.units.get(channel, [])
                    if any(contains_value(unit.text, value) for unit in available_units):
                        per_channel[channel]["available_hits"] += 1
                result = channels.get(channel)
                if result is None:
                    continue
                if not result.available:
                    unavailable[channel] += 1
                    continue
                hits = [hit for hit in result.hits
                        if contains_value(hit.text, value)]
                if hits:
                    per_channel[channel]["value_hits"] += 1
                    found_value = True
                    hits_total += len(hits)
                    hit_channels[channel] += len(hits)
                if any(_context_matches(hit, field_name, arm, value) for hit in hits):
                    per_channel[channel]["context_hits"] += 1
                    found_context = True
            value_hits += int(found_value)
            context_hits += int(found_context)
            if not found_value and len(misses) < 30:
                misses.append({
                    "record_id": record_id,
                    "field": field_name,
                    "arm": arm,
                    "value": value,
                })

    def share(count: int) -> float | None:
        return round(count / gold_total, 6) if gold_total else None

    return {
        "gold_cells": gold_total,
        "value_recall": {"hits": value_hits, "share": share(value_hits)},
        "context_recall": {"hits": context_hits, "share": share(context_hits)},
        "per_channel": {
            channel: {
                "value_hits": block["value_hits"],
                "context_hits": block["context_hits"],
                "available_hits": block["available_hits"],
                "value_share": share(block["value_hits"]),
                "context_share": share(block["context_hits"]),
                "available_share": share(block["available_hits"]),
                "ranking_gap": block["available_hits"] - block["value_hits"],
            }
            for channel, block in per_channel.items()
        },
        "unavailable_cells": dict(unavailable),
        "hits": {"total": hits_total, "per_channel": dict(hit_channels)},
        "audit_misses": misses,
        "definition": (
            "Nenner = numerische Goldzellen im Split; value_recall = Goldwert "
            "kommt in einem Treffertext vor; context_recall = zusaetzlich nennt "
            "Kopf/Zeile die Groessenart oder den Arm. Gold nur in dieser Auswertung."
        ),
    }
