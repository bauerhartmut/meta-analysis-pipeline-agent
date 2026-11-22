"""Stufe 5: Candidate Extraction (Auftrag §8).

Ein Kandidat ist ein **gelesener** Wert mit Arm, Zeitpunkt, Endpunkt,
Statistik, Einheit und Beleg-IDs — kein Ergebnis. Das Urteil faellt erst in
Verifikation, Semantik und Regeln.

Aufbau der Extraktion:

1. Fuer jede Tabelle und jede Datenzeile wird geprueft, welche Spalte zu
   welchem Arm gehoert (Spaltenkopf oder Zeilenschild) und welche Groesse sie
   traegt (Gruppengroesse, Ereigniszahl, Mittelwert, Streuung).
2. Zellformate werden gelesen, nicht gerechnet:
   ``8 (33)`` bei binaerem Endpunkt = Ereigniszahl + Prozentwert,
   ``35.6 (14.5)`` bei kontinuierlichem Endpunkt = Mean + SD,
   ``12.4`` = Wert der Spalte.
3. Original und normalisiert bleiben getrennt. Die einzige automatische
   Skalierung ist ein ausdruecklich genannter Tausenderfaktor
   (``RULE-SCALE-1000``); sonst bleibt der Faktor 1.
4. Ein fehlendes Feld wird als ``NOT_FOUND`` gefuehrt, nie als ``null``.
   Mehrere gleich gute Kandidaten heissen ``AMBIGUOUS``, nicht "der erste
   gewinnt".

Die modellgestuetzte Extraktion ist ein Protokoll (``CandidateExtractor``).
Der Offline-Standard (``NullCandidateExtractor``) ruft kein Modell: nichts
kostet Guthaben, und der deterministische Pfad bleibt messbar.

Vorrang im Modellpfad: nennt das Modell fuer **(Feld, Arm)** eine belegte
Zelle, treten die Heuristik-Kandidaten dieses Schluessels zurueck. Ohne diese
Regel ueberflutet die Tabellenheuristik das Feld mit Werten aus allen Tabellen
und erzeugt einen Scheinkonflikt, obwohl eine Zelle belegt ist. Fuer Felder,
die das Modell auslaesst, bleibt die Heuristik der Rueckfall.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Protocol, Sequence, Tuple

from .evidence_index import EvidenceIndex
from .schema import (
    ARMS,
    FIELDS,
    FIELD_KIND,
    Candidate,
    CandidateState,
    Table,
    number_value,
)
from .semantic import (
    cell_statistic,
    classify_statistic,
    is_non_endpoint_row,
    normalize_unit,
)

# Spalten, die keinem Arm gehoeren und deshalb nie einen Armwert tragen.
SKIP_COLUMN = re.compile(
    r"^\s*(?:p[\s-]*value|p\b|95\s*%\s*ci|ci\s*95|overall|total|all patients|"
    r"difference|change|md\b|smd\b|effect)\s*$",
    re.I,
)
GROUP_SIZE_HEADER = re.compile(
    r"\(?\s*n\s*=|^\s*n\s*$|number|patients|participants|subjects|randomi[sz]ed",
    re.I,
)
EVENT_HEADER = re.compile(r"event|cases|deaths|responders|n\s*\(%\)|no\.\s*\(", re.I)
SD_HEADER = re.compile(
    r"\bsd\b|s\.d\.|standard\s+deviation|±|plus[- ]minus|\bse\b|s\.e\.|"
    r"standard\s+error|iqr|interquartile|95\s*%\s*ci|confidence",
    re.I,
)
MEAN_HEADER = re.compile(r"mean|average|score|change|value|level", re.I)
TIMEPOINT_TOKEN = re.compile(
    r"\b(?:baseline|week|wk|day|month|mo|year|yr|hour|h|follow[- ]?up|"
    r"end\s+of\s+treatment)\s*[-#]?\s*\d+(?:\.\d+)?\b",
    re.I,
)
# Groessenart -> Feldname der Zielstruktur (Yun-Schema).
FIELD_SUFFIX = {
    "group_size": "group_size",
    "events": "events",
    "mean": "mean",
    "sd": "standard_deviation",
}

PAIR_RE = re.compile(
    r"(?P<a>-?\d+(?:[.,]\d+)?)\s*\(\s*(?P<b>-?\d+(?:[.,]\d+)?)\s*%?\s*\)"
)


class CandidateExtractor(Protocol):
    """Modellgestuetzte Extraktion: bekommt Anfrage und Fundstellen."""

    def extract(
        self,
        record: Dict[str, Any],
        field_name: str,
        hit_ids: Sequence[str],
        index: EvidenceIndex,
    ) -> List[Candidate]:
        ...


class NullCandidateExtractor:
    """Offline-Standard: kein Modellaufruf, keine erfundenen Kandidaten."""

    name = "null"

    def extract(self, record, field_name, hit_ids, index) -> List[Candidate]:  # noqa: ARG002
        return []


@dataclass
class ExtractionStats:
    tables_seen: int = 0
    rows_seen: int = 0
    candidates: int = 0
    ambiguous: int = 0
    not_found: int = 0
    skipped_columns: int = 0
    non_endpoint_rows: int = 0


def classify_column_kind(header: str, row_label: str) -> str:
    """Groesse einer Spalte: ``group_size``, ``events``, ``mean``, ``sd`` oder ``""``."""
    label = row_label or ""
    if re.match(r"^\s*(?:n|no\.|number|group size|patients|participants|subjects)\b",
                label, re.I) and not EVENT_HEADER.search(label):
        return "group_size"
    text = f"{header} {label}"
    if GROUP_SIZE_HEADER.search(header) and not EVENT_HEADER.search(header):
        return "group_size"
    if EVENT_HEADER.search(header):
        return "events"
    if SD_HEADER.search(header):
        return "sd"
    if MEAN_HEADER.search(header):
        return "mean"
    if GROUP_SIZE_HEADER.search(text) and re.match(r"^\s*(n|patients|participants)\b", row_label, re.I):
        return "group_size"
    return ""


def arm_from_header(header: str, row_label: str, context: Dict[str, Any]) -> str:
    """Arm aus Spaltenkopf, sonst aus dem Zeilenschild — ueber die Armnamen.

    Zusaetzlich werden die generischen Begriffe erkannt
    (``intervention``/``treatment`` vs. ``control``/``placebo``). Ohne
    eindeutigen Arm bleibt das Ergebnis leer; die Zelle wird dann nicht
    zugeordnet (Auftrag §8: unklare Zuordnung nicht erzwingen).
    """
    intervention = str(context.get("intervention") or "").strip()
    comparator = str(context.get("comparator") or "").strip()
    for candidate_text in (header, row_label):
        if not candidate_text:
            continue
        if comparator and _name_in(candidate_text, comparator):
            return "comparator"
        if intervention and _name_in(candidate_text, intervention):
            return "intervention"
    # Generische Begriffe zaehlen nur im Spaltenkopf. Zeilenschilder tragen
    # sie oft als Teil eines Eingriffs- oder Endpunktnamens ("Percutaneous
    # coronary intervention related") und wuerden die Zelle sonst dem
    # Interventionsarm zuschlagen.
    lowered = (header or "").lower()
    if re.search(r"\b(control|placebo|usual care|sham|untreated|comparator)\b", lowered):
        return "comparator"
    if re.search(r"\b(intervention|treatment|treated|experimental|active)\b", lowered):
        if not re.search(r"\b(control|placebo)\b", lowered):
            return "intervention"
    return ""


GENERIC_ARM_WORDS = {
    "drug", "drugs", "group", "groups", "arm", "arms", "therapy",
    "treatment", "dose", "tablet", "plus", "care", "study", "trial",
}


def _name_in(text: str, name: str) -> bool:
    """Armname im Text: voller Name oder eindeutiges Wort (>= 4 Zeichen).

    Generische Woerter ("drug", "group", "treatment") zaehlen nicht als
    Beweis: sonst wuerde "Drug B" zum Arm "Drug A". Bleibt nach dem Filtern
    kein Wort uebrig, entscheidet nur der volle Name. Lieber kein Arm als
    der falsche (Auftrag §8).
    """
    lowered = (text or "").lower()
    needle = name.lower().strip()
    if not needle:
        return False
    if needle in lowered:
        return True
    words = [
        word for word in re.findall(r"[a-zäöüß0-9-]+", needle)
        if len(word) >= 4 and word not in GENERIC_ARM_WORDS
    ]
    if not words:
        words = [
            word for word in re.findall(r"[a-zäöüß0-9-]+", needle)
            if len(word) >= 2 and word not in GENERIC_ARM_WORDS
        ]
    for word in words:
        if re.search(r"\b" + re.escape(word) + r"\b", lowered):
            return True
        if len(word) >= 6 and word[:6] in lowered:
            return True
    return False


def _raw_number(cell_text: str, which: str = "first") -> str:
    """Woertlicher Zahltext aus der Zelle (fuer die Verbatim-Pruefung)."""
    pair = PAIR_RE.search(cell_text or "")
    if pair:
        return pair.group("a") if which == "first" else pair.group("b")
    match = re.search(r"-?\d[\d.,]*", cell_text or "")
    return match.group(0) if match else ""


def _timepoint_from(header: str, caption: str) -> str:
    for text in (header, caption):
        match = TIMEPOINT_TOKEN.search(text or "")
        if match:
            return match.group(0).strip()
    return ""


def table_candidates(
    table: Table,
    *,
    document_id: str,
    record_id: str = "",
    context: Optional[Dict[str, Any]] = None,
    stats: Optional[ExtractionStats] = None,
    counter_start: int = 0,
) -> List[Candidate]:
    """Alle Kandidaten einer Tabelle, deterministisch und ohne Gold.

    ``counter_start`` setzt den Zaehler der ``candidate_id`` fort. Ohne das
    begann jede Tabelle bei 001, sodass derselbe Record fuer dasselbe Feld
    mehrere Kandidaten mit identischer ID bekam (auf dem Holdout 407 IDs,
    ``yun2024:474``-``482``). ``extract_candidates`` zaehlt deshalb ueber alle
    Tabellen eines Records durch.
    """
    context = context or {}
    outcome_type = str(context.get("outcome_type") or "").lower()
    out: List[Candidate] = []
    counter = counter_start
    for row_index, row in enumerate(table.rows):
        if not row:
            continue
        if stats:
            stats.rows_seen += 1
        row_label = next((cell.text for cell in row if cell.text), "")
        for col_index, cell in enumerate(row):
            if col_index == 0 or not cell.text:
                continue
            header = table.header[col_index] if col_index < len(table.header) else ""
            if SKIP_COLUMN.match(header or ""):
                if stats:
                    stats.skipped_columns += 1
                continue
            value = number_value(cell.text)
            if value is None:
                continue
            arm = arm_from_header(header, row_label, context)
            if arm not in ARMS:
                continue
            kind = classify_column_kind(header, row_label)
            suffix = ""
            if not kind:
                # Weiter Tabellenform: der Kopf nennt nur den Arm. Dann
                # entscheidet die Zellform und der Endpunkttyp, nicht die
                # Kopfzeile. Das ist im Bericht als Merkmal markiert.
                kind = "events" if outcome_type == "binary" else "mean"
                suffix = "_spaltenkopf_ohne_groesse"
            elif kind == "group_size" and PAIR_RE.search(cell.text):
                # "0 (0)" ist Ereignis plus Prozent bzw. Wert plus Streuung,
                # niemals eine Gruppengroesse; die ist eine einzelne Zahl.
                # Der Kopf nennt zwar n =, die Zelle traegt aber ein Paar.
                kind = "events" if outcome_type == "binary" else "mean"
                suffix = "_paarwert_statt_gruppengroesse"
            evidence_id = f"{table.table_id}_cell_{row_index:02d}_{col_index:02d}"
            unit_text = f"{header} {cell.text}"
            unit_normalized, factor, rule = normalize_unit(unit_text)
            timepoint = _timepoint_from(header, table.caption or "")
            non_endpoint = is_non_endpoint_row(row_label)
            context_stat = classify_statistic(table.caption or "")

            if kind in ("mean", "sd") and PAIR_RE.search(cell.text):
                statistic, reason = cell_statistic(cell.text, kind, outcome_type)
                first_raw = _raw_number(cell.text, "first")
                second_raw = _raw_number(cell.text, "second")
                first_value = number_value(first_raw)
                second_value = number_value(second_raw)
                if kind == "events" or outcome_type == "binary":
                    counter += 1
                    out.append(
                        _make_candidate(
                            counter, document_id, record_id, arm, "events",
                            first_raw, first_value, factor, unit_normalized, rule,
                            evidence_id, timepoint, statistic, "table", reason + suffix,
                            non_endpoint,
                        )
                    )
                elif first_value is not None:
                    counter += 1
                    out.append(
                        _make_candidate(
                            counter, document_id, record_id, arm, "mean",
                            first_raw, first_value, factor, unit_normalized, rule,
                            evidence_id, timepoint,
                            "median" if context_stat in ("median", "iqr") else statistic,
                            "table", reason + suffix, non_endpoint,
                        )
                    )
                    # Zweite Zahl ist die Streuung. Ob SD, SE oder IQR, sagt der
                    # Kopf; der Kandidat traegt die Kopf-Angabe, damit die
                    # Verifikation sie pruefen kann.
                    if second_value is not None:
                        header_stat = classify_statistic(header)
                        if header_stat == "unknown" and context_stat in ("iqr", "standard_error"):
                            header_stat = context_stat
                        counter += 1
                        out.append(
                            _make_candidate(
                                counter, document_id, record_id, arm, "sd",
                                second_raw, second_value, factor, unit_normalized,
                                rule, evidence_id, timepoint,
                                header_stat if header_stat != "unknown" else "standard_deviation",
                                "table", f"{reason}_streuung{suffix}", non_endpoint,
                            )
                        )
                continue

            statistic, reason = cell_statistic(cell.text, kind, outcome_type)
            raw = _raw_number(cell.text)
            counter += 1
            out.append(
                _make_candidate(
                    counter, document_id, record_id, arm, kind, raw, value, factor,
                    unit_normalized, rule, evidence_id, timepoint, statistic,
                    "table", reason + suffix, non_endpoint,
                )
            )
    return out


def _make_candidate(
    counter: int,
    document_id: str,
    record_id: str,
    arm: str,
    kind: str,
    raw: str,
    value: Optional[float],
    factor: float,
    unit: str,
    rule: str,
    evidence_id: str,
    timepoint: str,
    statistic: str,
    source_type: str,
    note: str,
    non_endpoint: bool,
) -> Candidate:
    field_name = f"{arm}_{FIELD_SUFFIX.get(kind, kind)}"
    normalized = value * factor if value is not None else None
    notes = [note]
    if non_endpoint:
        notes.append("zeile_baseline_eigenschaft")
    return Candidate(
        candidate_id=f"{record_id or document_id}:{field_name}:{counter:03d}",
        document_id=document_id,
        record_id=record_id,
        raw_value=raw,
        value=normalized,
        field=field_name,
        arm=arm,
        timepoint=timepoint,
        endpoint="",
        statistic=statistic,
        unit_original=unit,
        unit_normalized=unit,
        normalization_rule=rule,
        source_type=source_type,
        evidence_ids=[evidence_id],
        state=CandidateState.FOUND,
        note=";".join(notes),
    )


class DuplicateCandidateId(RuntimeError):
    """Zwei Kandidaten eines Records tragen dieselbe ``candidate_id``.

    Die ID ist der Schluessel in ``pipeline`` (Verifikation je Kandidat) und in
    ``conflicts`` (Befund je Kandidat). Bei einer doppelten ID ueberschreibt
    eine Verifikation die andere — das Ergebnis waere still falsch. Deshalb
    bricht die Extraktion ab, statt weiterzurechnen.
    """


def assert_unique_candidate_ids(
    candidates: Iterable[Candidate], record_id: str = ""
) -> None:
    """Prueft, dass jede ``candidate_id`` im Record genau einmal vorkommt."""
    seen: Dict[str, str] = {}
    for candidate in candidates:
        previous = seen.get(candidate.candidate_id)
        if previous is not None:
            raise DuplicateCandidateId(
                f"{record_id or candidate.record_id or 'record'}: candidate_id "
                f"{candidate.candidate_id!r} doppelt vergeben ({previous} und "
                f"{candidate.field}/{candidate.arm})"
            )
        seen[candidate.candidate_id] = f"{candidate.field}/{candidate.arm}"


def extract_candidates(
    index: EvidenceIndex,
    record: Dict[str, Any],
    *,
    document_id: str = "",
    extractor: Optional[CandidateExtractor] = None,
    hit_ids_by_field: Optional[Dict[str, Sequence[str]]] = None,
) -> Tuple[List[Candidate], ExtractionStats]:
    """Kandidaten eines Records: Tabellenpfad plus optionale Modellstufe.

    Die Modellstufe bekommt nur die Fundstellen der Retrieval-Anfrage, nie
    Gold und nie das ganze Dokument im Blindflug. Ihre Kandidaten werden
    derselben Verifikation unterzogen wie die deterministischen.
    """
    stats = ExtractionStats()
    context = record.get("context") or {}
    record_id = str(record.get("record_id") or "")
    candidates: List[Candidate] = []
    table_counter = 0  # eine ID je (Record, Feld) - auch ueber Tabellengrenzen
    for unit in index.tables():
        table = index.table_objects.get(unit.table_id)
        if table is None:
            continue
        stats.tables_seen += 1
        produced = table_candidates(
            table,
            document_id=document_id or index.document_id,
            record_id=record_id,
            context=context,
            stats=stats,
            counter_start=table_counter,
        )
        # Jeder Kandidat erhoeht den Zaehler genau einmal.
        table_counter += len(produced)
        candidates.extend(produced)
    stats.non_endpoint_rows = sum(
        1 for c in candidates if "zeile_baseline_eigenschaft" in c.note
    )

    if extractor is not None and hit_ids_by_field:
        model_candidates: List[Candidate] = []
        for field_name, hit_ids in hit_ids_by_field.items():
            for candidate in extractor.extract(record, field_name, list(hit_ids), index):
                candidate.record_id = candidate.record_id or record_id
                candidate.source_type = candidate.source_type or "model"
                model_candidates.append(candidate)
        if model_candidates:
            # Vorrang fuer das Modell: nennt es fuer (Feld, Arm) eine belegte
            # Zelle, treten die Heuristik-Kandidaten dieses Schluessels
            # zurueck. Sonst ueberflutet die Tabellenheuristik das Feld mit
            # Werten aus allen Tabellen und erzeugt einen Scheinkonflikt,
            # obwohl genau eine Zelle belegt ist. Fuer Felder, die das Modell
            # auslaesst, bleibt der Tabellenpfad der Rueckfall.
            model_keys = {(c.field, c.arm) for c in model_candidates}
            candidates = [
                c for c in candidates
                if c.source_type == "model" or (c.field, c.arm) not in model_keys
            ]
        candidates.extend(model_candidates)

    deduped = _dedupe(candidates)
    stats.candidates = len(deduped)

    # Zustand je (Feld, Arm): eindeutig, mehrdeutig oder fehlend.
    grouped: Dict[Tuple[str, str], List[Candidate]] = {}
    for candidate in deduped:
        grouped.setdefault((candidate.field, candidate.arm), []).append(candidate)
    for (field_name, arm), group in grouped.items():
        values = {round(c.value, 6) for c in group if c.value is not None}
        if len(group) > 1 and len(values) > 1:
            for candidate in group:
                candidate.state = CandidateState.AMBIGUOUS
            stats.ambiguous += 1
    for field_name in FIELDS:
        arm = "intervention" if field_name.startswith("intervention") else "comparator"
        if (field_name, arm) not in grouped:
            stats.not_found += 1
            deduped.append(
                Candidate(
                    candidate_id=f"{record_id or document_id}:{field_name}:not_found",
                    document_id=document_id or index.document_id,
                    record_id=record_id,
                    field=field_name,
                    arm=arm,
                    state=CandidateState.NOT_FOUND,
                    note="kein Kandidat in den Fundstellen",
                )
            )
    assert_unique_candidate_ids(deduped, record_id=record_id)
    return deduped, stats


def _dedupe(candidates: Iterable[Candidate]) -> List[Candidate]:
    """Gleiche Zelle, gleicher Wert: ein Kandidat mit beiden Beleg-IDs.

    Nennt das Modell eine Zelle und findet die Tabellenheuristik denselben Wert
    woanders, bleibt der **Modellkandidat** der Traeger: er zeigt auf die exakte
    Zelle, die Heuristik nur auf eine Zeile oder Tabelle mit derselben Zahl.
    Die uebrigen Beleg-IDs bleiben erhalten und werden mitgeprueft.
    """
    out: Dict[Tuple[str, str, str, Optional[float]], Candidate] = {}
    for candidate in candidates:
        key = (candidate.field, candidate.arm, candidate.raw_value, candidate.value)
        existing = out.get(key)
        if existing is None:
            out[key] = candidate
            continue
        if candidate.source_type == "model" and existing.source_type != "model":
            for evidence_id in existing.evidence_ids:
                if evidence_id not in candidate.evidence_ids:
                    candidate.evidence_ids.append(evidence_id)
            out[key] = candidate
            continue
        for evidence_id in candidate.evidence_ids:
            if evidence_id not in existing.evidence_ids:
                existing.evidence_ids.append(evidence_id)
    return list(out.values())


def group_by_field(candidates: Iterable[Candidate]) -> Dict[Tuple[str, str], List[Candidate]]:
    grouped: Dict[Tuple[str, str], List[Candidate]] = {}
    for candidate in candidates:
        if candidate.state is CandidateState.NOT_FOUND:
            continue
        grouped.setdefault((candidate.field, candidate.arm), []).append(candidate)
    return grouped


def kind_of_field(field_name: str) -> str:
    return FIELD_KIND[field_name]
