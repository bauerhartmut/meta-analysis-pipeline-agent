"""Die vier Kandidatenpfade (Auftrag §4.3).

Sie sind funktional verschieden, nicht vier Namen fuer denselben Modellaufruf:

1. ``table`` - zaehlt **jede** numerische Zelle strukturell auf, mit Kopfpfad,
   Zeilenschild und Fussnoten. Kein Ranking, kein Top-k.
2. ``prose`` - liest Zahlen aus Prosa (ohne Tabellenblock) und typisiert sie aus
   dem Satz: Mittelwert, Streuung, Anzahl, Ereignisse, Prozent.
3. ``endpoint`` - geht vom **Ziel** aus: je Feld werden passende Spalten
   vollstaendig aufgelistet (Arm + Groessenart im Kopf), nicht einzelne Zellen
   nach Naehe zur Suchanfrage.
4. ``audit`` - erzeugt keine Kandidaten, sondern benennt numerische Stellen, die
   kein Pfad abgedeckt hat (Recall-Audit).

Kein Pfad entscheidet final. Mehrdeutigkeit bleibt als mehrere Hypothesen
erhalten; ``status`` bleibt ``unresolved``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dcfield
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from ...harness_v3.schema import FIELD_KIND, FIELDS
from ..models import DocumentModel, TableModel
from ..retrieval.expansion import stem, tokens
from ..retrieval.index import ARM_TERMS, _without_tables
from .models import Candidate, CandidateFactory, SemanticHypothesis

NUMBER_RE = re.compile(r"-?\d+(?:[.,]\d+)?")
HEADER_N_RE = re.compile(r"\b[nN]\s*[=:]\s*(\d{1,6})\b")
N_OVER_N_RE = re.compile(r"(\d[\d,]*)\s*/\s*(\d[\d,]*)")
PERCENT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
TRAILING_PAREN_RE = re.compile(r"^\s*\(\s*(\d+(?:[.,]\d+)?)\s*\)")

GROUP_TOKENS = {"n", "no", "number", "patients", "participants", "subjects",
                "randomised", "randomized", "enrolled"}
EVENT_TOKENS = {"event", "events", "cases", "deaths", "responders", "incidence",
                "occurrence"}
MEAN_TOKENS = {"mean", "average", "score", "change", "value", "points"}
SD_TOKENS = {"sd", "s.d", "standard", "deviation", "±", "plus-minus"}

KIND_TO_FIELD = {
    "group_size": "group_size",
    "events": "events",
    "mean": "mean",
    "sd": "standard_deviation",
}


def kinds_of(header: str, row_label: str = "", infer_mean_from_sd: bool = True) -> Set[str]:
    """Welche Groessenarten der Kopf/Zeile nennt - ohne Gold, ohne Modell.

    Bewusst auf dem Rohtext statt auf ``tokens()``: die gemeinsame
    Tokenisierung filtert ``n`` als Stoppwort, dann fehlt ``group_size``
    ausgerechnet dort, wo es woertlich steht (``N = 40``).
    """
    text = f"{header} {row_label}".lower()
    found: Set[str] = set()
    if re.search(r"(?<![a-z])n\s*(?:=|:|\(|\s*=\s*\d)", text) or re.search(
        r"\b(?:no\.?|number of|patients|participants|subjects|enrolled|randomi[sz]ed)\b", text
    ):
        found.add("group_size")
    if re.search(r"\b(?:events?|cases?|deaths?|responders?|incidence)\b", text) or (
        "%" in text and re.search(r"(?<![a-z])n\s*[\s(]", text)
    ):
        found.add("events")
    if re.search(r"\b(?:mean|average|score|change|value)\b", text):
        found.add("mean")
    if re.search(r"\b(?:sd|s\.d\.?|standard deviation)\b|±", text):
        found.add("sd")
        # "Mean (SD)" zerlegt der Parser oft in zwei Kopfzeilen; steht nur "SD"
        # im Unterkopf, ist der Mittelwert die naheliegende zweite Lesart.
        # Beide Hypothesen bleiben bestehen - entschieden wird spaeter.
        if infer_mean_from_sd and "mean" not in found:
            found.add("mean")
    return found


def arms_of(header: str, row_label: str = "", context: Optional[Dict[str, Any]] = None) -> Set[str]:
    """Welche Arme der Kopf/Zeile nennt; beide -> mehrdeutig, keine Auswahl."""
    text = f"{header} {row_label}".lower()
    context = context or {}
    names = {
        "intervention": str(context.get("intervention") or "").lower(),
        "comparator": str(context.get("comparator") or "").lower(),
    }
    found: Set[str] = set()
    for arm, terms in ARM_TERMS.items():
        if any(term in text for term in terms):
            found.add(arm)
        own = names.get(arm, "")
        if own and len(own) > 3:
            first = own.split()[0]
            if first and first in text:
                found.add(arm)
    return found


def _hypotheses(
    kinds: Set[str],
    arms: Set[str],
    *,
    rule: str,
    source_refs: Sequence[str],
    timepoint: str = "",
    statistic: str = "",
) -> List[SemanticHypothesis]:
    out: List[SemanticHypothesis] = []
    for kind in sorted(kinds):
        suffix = KIND_TO_FIELD.get(kind)
        if not suffix:
            continue
        if not arms:
            # Art bekannt, Arm offen: Hypothese ohne Feld statt Verwerfen.
            out.append(SemanticHypothesis(
                field="", arm="", timepoint=timepoint, statistic=suffix,
                rule=rule, source_refs=list(source_refs),
            ))
            continue
        for arm in sorted(arms):
            out.append(SemanticHypothesis(
                field=f"{arm}_{suffix}",
                arm=arm,
                timepoint=timepoint,
                statistic=suffix or statistic,
                rule=rule,
                source_refs=list(source_refs),
            ))
    return out


def _number(text: str) -> Optional[float]:
    match = NUMBER_RE.search(text or "")
    if not match:
        return None
    token = match.group(0)
    if re.fullmatch(r"-?\d{1,3}(,\d{3})+", token):
        token = token.replace(",", "")
    else:
        token = token.replace(",", ".")
    try:
        return float(token)
    except ValueError:
        return None


def cell_numbers(text: str) -> List[Tuple[str, float]]:
    """Alle Zahlen einer Zelle in Reihenfolge - ``68.3 (23.4)`` sind zwei."""
    out: List[Tuple[str, float]] = []
    for match in NUMBER_RE.finditer(text or ""):
        value = _number(match.group(0))
        if value is not None:
            out.append((match.group(0), value))
    return out


def _header_denominator(table: TableModel, cell: Any) -> Optional[float]:
    """Nenner aus dem spaltenspezifischen Kopf ("N = 94"), sonst None."""
    header_text = " ".join(cell.header_path or [])
    match = HEADER_N_RE.search(header_text)
    if match:
        return float(match.group(1))
    for row in table.header_rows[:1]:
        if cell.col < len(row):
            match = HEADER_N_RE.search(str(row[cell.col]))
            if match:
                return float(match.group(1))
    return None


def _timepoint_hint(text: str) -> str:
    match = re.search(
        r"\b(week|weeks|month|months|day|days|year|years|hour|hours|"
        r"baseline|follow-?up)\s*\d*\b", text or "", re.I,
    )
    return match.group(0).strip() if match else ""


# ------------------------------------------------------------------ Pfad 1
def generate_table(
    document: DocumentModel, record: Dict[str, Any], factory: CandidateFactory
) -> List[Candidate]:
    """Jede numerische Zelle wird ein Kandidat; Kopf und Zeile bleiben Kontext."""
    context = record.get("context") or {}
    out: List[Candidate] = []
    for table in document.tables:
        label = f"{table.label} {table.caption}".strip()
        for row in table.rows:
            for cell in row:
                text_cell = cell.text or ""
                number_matches = list(NUMBER_RE.finditer(text_cell))
                numbers = [
                    (match.group(0), _number(match.group(0)))
                    for match in number_matches
                ]
                numbers = [(raw, value) for raw, value in numbers if value is not None]
                if not numbers:
                    continue
                header = " / ".join(cell.header_path)
                row_label = " / ".join(cell.row_path)
                kinds = kinds_of(header, row_label)
                arms = arms_of(header, row_label, context)
                timepoint = _timepoint_hint(header)
                source_refs = [cell.source_id, f"{table.table_id}/header"]
                source_refs += [f"{table.table_id}/row:{cell.row:02d}"]
                source_refs += list(cell.footnote_ids)
                base_context = {
                    "header": header,
                    "row_label": row_label,
                    "caption": label,
                    "table_id": table.table_id,
                    "row_id": cell.row_id,
                    "segment_id": cell.segment_id,
                }
                consumed: Set[int] = set()

                # "17/23 (73.9)": 17 ist der Zaehler, 23 der Nenner, 73.9 der
                # Prozentwert. Der Zaehler ist ein Ereignis-Kandidat; der
                # Prozentwert ist nie ein Zaehler.
                for match in N_OVER_N_RE.finditer(text_cell):
                    numerator = _number(match.group(1))
                    denominator = _number(match.group(2))
                    for index, number in enumerate(number_matches):
                        if number.start() >= match.start() and number.end() <= match.end():
                            consumed.add(index)
                    if numerator is None or denominator is None:
                        continue
                    hypotheses = _hypotheses(
                        {"events"}, arms, rule="tabelle_n_ueber_N",
                        source_refs=source_refs, timepoint=timepoint,
                    )
                    out.append(factory.make(
                        "table",
                        value_raw=match.group(1),
                        value=numerator,
                        source_refs=source_refs,
                        context={
                            **base_context,
                            "value_type": "n_over_N",
                            "denominator": match.group(2),
                            "calculation": match.group(0),
                        },
                        hypotheses=hypotheses,
                        status="unresolved" if any(h.field for h in hypotheses) else "ambiguous",
                        note="zaehler_aus_n_ueber_N",
                    ))
                    trailing = TRAILING_PAREN_RE.match(text_cell[match.end():])
                    if trailing:
                        offset = match.end()
                        for index, number in enumerate(number_matches):
                            if number.start() >= offset and number.end() <= offset + trailing.end():
                                consumed.add(index)
                        trailing_value = _number(trailing.group(1))
                        if trailing_value is not None:
                            out.append(factory.make(
                                "table",
                                value_raw=trailing.group(1),
                                value=trailing_value,
                                source_refs=source_refs,
                                context={
                                    **base_context,
                                    "value_type": "percentage",
                                    "denominator": match.group(2),
                                },
                                hypotheses=[],
                                status="ambiguous",
                                note="prozentwert_ist_kein_zaehler",
                            ))

                # Prozentwert allein: mit sicherem Nenner als abgeleiteter
                # Zaehler, sonst bleibt der Zaehler offen.
                denominator = _header_denominator(table, cell)
                for match in PERCENT_RE.finditer(text_cell):
                    if any(
                        number.start() >= match.start() and number.end() <= match.end()
                        for number in number_matches
                    ):
                        for index, number in enumerate(number_matches):
                            if number.start() >= match.start() and number.end() <= match.end():
                                consumed.add(index)
                    percentage = _number(match.group(1))
                    if percentage is None:
                        continue
                    out.append(factory.make(
                        "table",
                        value_raw=match.group(1),
                        value=percentage,
                        source_refs=source_refs,
                        context={
                            **base_context,
                            "value_type": "percentage",
                            "denominator": "" if denominator is None else str(denominator),
                        },
                        hypotheses=[],
                        status="ambiguous",
                        note="prozentwert_ist_kein_zaehler",
                    ))
                    if denominator is None or percentage > 100:
                        continue
                    exact = percentage * denominator / 100.0
                    rounded = round(exact)
                    if abs(exact - rounded) > 0.5 or rounded < 0:
                        continue
                    hypotheses = _hypotheses(
                        {"events"}, arms, rule="tabelle_abgeleiteter_zaehler",
                        source_refs=source_refs, timepoint=timepoint,
                    )
                    out.append(factory.make(
                        "table",
                        value_raw=f"{match.group(1)}% von {int(denominator)}",
                        value=float(rounded),
                        source_refs=source_refs,
                        context={
                            **base_context,
                            "value_type": "derived_count",
                            "denominator": str(int(denominator)),
                            "calculation": (
                                f"{match.group(1)}% * {int(denominator)} / 100 "
                                f"= {exact:.3f} -> {rounded}"
                            ),
                        },
                        hypotheses=hypotheses,
                        status="unresolved" if any(h.field for h in hypotheses) else "ambiguous",
                        note="abgeleiteter_zaehler_mit_nenner",
                    ))

                for index, (raw, value) in enumerate(numbers):
                    if index in consumed:
                        continue
                    # "68.3 (23.4)": erste Zahl Mittelwert, zweite Streuung.
                    if index == 0:
                        number_kinds = kinds
                    elif index == 1 and "sd" in kinds:
                        number_kinds = {"sd"}
                    else:
                        number_kinds = set()  # dritte Zahl: Art unklar, Kandidat bleibt
                    hypotheses = _hypotheses(
                        number_kinds, arms, rule="tabelle_kopf_zeile",
                        source_refs=source_refs, timepoint=timepoint,
                    )
                    out.append(factory.make(
                        "table",
                        value_raw=raw,
                        value=value,
                        source_refs=source_refs,
                        context={
                            **base_context,
                            "cell_number": f"{index + 1}/{len(numbers)}",
                        },
                        hypotheses=hypotheses,
                        status="unresolved" if any(h.field for h in hypotheses) else "ambiguous",
                        note="" if hypotheses else "kopf_nennt_art_oder_arm_nicht",
                    ))

        # Gruppengroessen stehen oft nur im Kopf: "Intervention (N = 40)".
        # Sie sind keine Datenzelle, aber eine belegbare Aussage mit eigener
        # Source-ID der Kopfzelle.
        seen_header: Set[Tuple[str, float]] = set()
        for row_index, header_row in enumerate(table.header_rows, start=1):
            for col_index, header_text in enumerate(header_row, start=1):
                header_text = str(header_text or "")
                for match in HEADER_N_RE.finditer(header_text):
                    value = float(match.group(1))
                    key = (header_text.strip(), value)
                    if key in seen_header:
                        continue
                    seen_header.add(key)
                    source_id = (
                        f"{table.table_id}/header:r{row_index:02d}c{col_index:02d}"
                    )
                    source_refs = [source_id, table.source_id]
                    arms = arms_of(header_text, "", context)
                    hypotheses = _hypotheses(
                        {"group_size"}, arms,
                        rule="kopfangabe_gruppengroesse", source_refs=source_refs,
                    )
                    out.append(factory.make(
                        "table",
                        value_raw=match.group(1),
                        value=value,
                        source_refs=source_refs,
                        context={
                            "header": header_text.strip(),
                            "row_label": "",
                            "caption": label,
                            "table_id": table.table_id,
                            "declared": "group_size",
                            "header_position": f"r{row_index}/c{col_index}",
                        },
                        hypotheses=hypotheses,
                        status="unresolved" if any(h.field for h in hypotheses) else "ambiguous",
                        note="kopfangabe_gruppengroesse",
                    ))
    return out


# ------------------------------------------------------------------ Pfad 2
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
PERCENT_CONTEXT = ("%", "percent", "proportion")


def _prose_units(document: DocumentModel) -> Iterable[Tuple[str, str, str]]:
    for section in document.sections:
        prose = _without_tables(document, section.text, section.char_start, section.char_end)
        yield section.source_id, section.heading or "", prose


def _number_is_group_size(number_text: str, sentence: str, position: int) -> bool:
    """Nur eine Zahl, die selbst als Gruppengroesse dasteht.

    "n=456" oder "456 participants" direkt an der Zahl. Ein "5" oder "1400"
    irgendwo im Satz ist keine Gruppengroesse, auch wenn der Satz ein "n"
    enthaelt; solche Zahlen erzeugten bisher Scheinkonflikte.
    """
    before = sentence[max(0, position - 14):position].lower()
    after = sentence[position + len(number_text):position + len(number_text) + 18].lower()
    if re.search(r"\bn\s*[=:]?\s*$", before):
        return True
    if re.match(r"^\s*(participants|patients|subjects|women|men)\b", after):
        if not re.search(r"\b(total|overall|study|entire|whole)\b", before):
            return True
    return False


def _prose_statistic(number_text: str, sentence: str, position: int) -> Tuple[str, str]:
    """Groessenart aus dem Satz um die Zahl - nur belegbare Naehe."""
    before = sentence[max(0, position - 45):position].lower()
    after = sentence[position + len(number_text):position + len(number_text) + 35].lower()
    # "23 (24.5%)": erst die Anzahl, dann der Anteil.
    if re.match(r"\s*\(\s*-?\d+(?:[.,]\d+)?\s*%\s*\)", after):
        return "group_size", "count"
    # "12.4 (3.1)": Mittelwert mit Streuung in Klammern.
    if re.match(r"\s*\(\s*-?\d", after):
        return "mean", "mean"
    if re.search(r"\(\s*-?\d+(?:[.,]\d+)?\s*$", before):
        return "sd", "sd"
    # "12.4 (SD 3.1)": die Streuung steht hinter ihrem Marker, nicht davor.
    if re.search(r"(?:\bsd\b|s\.d\.|±|plus-minus|standard deviation)\s*\(?\s*$", before):
        return "sd", "sd"
    if "±" in after[:5] or after.strip().startswith("(sd") or "standard deviation" in after:
        return "mean", "mean"
    if "sd" in after or "standard deviation" in after:
        return "sd", "sd"
    if "mean" in before or "average" in before:
        return "mean", "mean"
    if re.search(r"\bn\s*=\s*$", before) or "patients" in after or "participants" in after:
        return "group_size", "count"
    if "events" in after or "cases" in after:
        return "events", "event_count"
    if any(marker in after[:3] for marker in PERCENT_CONTEXT):
        return "", "percentage"
    return "", ""


def generate_prose(
    document: DocumentModel, record: Dict[str, Any], factory: CandidateFactory
) -> List[Candidate]:
    """Zahlen aus Prosa, satzweise typisiert; Tabellenblock ist maskiert."""
    context = record.get("context") or {}
    out: List[Candidate] = []
    for source_id, heading, prose in _prose_units(document):
        for sentence in SENTENCE_SPLIT.split(prose):
            if not NUMBER_RE.search(sentence):
                continue
            arms = arms_of(heading, sentence, context)
            for match in NUMBER_RE.finditer(sentence):
                raw = match.group(0)
                value = _number(raw)
                if value is None:
                    continue
                # Jahreszahlen sind keine Messwerte.
                if 1900 <= value <= 2100 and "." not in raw and "," not in raw:
                    continue
                kind, statistic = _prose_statistic(raw, sentence, match.start())
                if kind == "group_size" and not _number_is_group_size(
                    raw, sentence, match.start()
                ):
                    kind, statistic = "", ""
                kinds = {kind} if kind else set()
                hypotheses = _hypotheses(
                    kinds, arms, rule="prosa_satz",
                    source_refs=[source_id], statistic=statistic,
                    timepoint=_timepoint_hint(sentence),
                )
                out.append(factory.make(
                    "prose",
                    value_raw=raw,
                    value=value,
                    source_refs=[source_id],
                    context={
                        "section": heading,
                        "sentence": sentence.strip()[:400],
                        "statistic": statistic,
                    },
                    hypotheses=hypotheses,
                    status="unresolved" if any(h.field for h in hypotheses) else "ambiguous",
                    note="" if hypotheses else "satz_nennt_art_oder_arm_nicht",
                ))
    return out


# ------------------------------------------------------------------ Pfad 3
def generate_endpoint(
    document: DocumentModel, record: Dict[str, Any], factory: CandidateFactory
) -> List[Candidate]:
    """Vom Ziel aus: passende Spalten vollstaendig, nicht Top-k.

    Fuer jedes Zielfeld (Arm + Groessenart) werden alle Tabellenspalten
    gesucht, deren Kopf beides nennt, und **alle** Zellen dieser Spalte
    ausgegeben - auch die, die eine lexikalische Suche nie in die Top-k
    gebracht haette.
    """
    context = record.get("context") or {}
    out: List[Candidate] = []
    for field_name in FIELDS:
        arm = "intervention" if field_name.startswith("intervention") else "comparator"
        kind = FIELD_KIND.get(field_name, "")
        for table in document.tables:
            for col, path in enumerate(table.header_paths):
                header = " / ".join(path)
                # Im Zielpfad zaehlt die genannte Art strikt; die
                # SD-impliziert-Mittelwert-Lesart gehoert nur zum breiten
                # Tabellenpfad, wo Koepfe zusammengezogen sind.
                if kind not in kinds_of(header, infer_mean_from_sd=False):
                    continue
                column_arms = arms_of(header, "", context)
                if column_arms and arm not in column_arms:
                    continue
                if not column_arms:
                    # Ohne Arm im Kopf bleibt die Spalte mehrdeutig: beide Arme
                    # als Hypothese, keine erzwungene Auswahl.
                    column_arms = {"intervention", "comparator"}
                for row in table.rows:
                    if col >= len(row):
                        continue
                    cell = row[col]
                    numbers = cell_numbers(cell.text)
                    if not numbers:
                        continue
                    # Die Streuung steht in "Mittelwert (SD)" an zweiter Stelle.
                    index = 1 if kind == "sd" and len(numbers) > 1 else 0
                    raw, value = numbers[index]
                    row_label = " / ".join(cell.row_path)
                    source_refs = [cell.source_id, f"{table.table_id}/header"]
                    hypotheses = [
                        SemanticHypothesis(
                            field=field_name, arm=candidate_arm,
                            timepoint=_timepoint_hint(header),
                            statistic=kind, rule="zielspalte",
                            source_refs=source_refs,
                        )
                        for candidate_arm in sorted(column_arms)
                    ]
                    out.append(factory.make(
                        "endpoint",
                        value_raw=raw,
                        value=value,
                        source_refs=source_refs,
                        context={
                            "header": header,
                            "row_label": row_label,
                            "caption": f"{table.label} {table.caption}".strip(),
                            "target_field": field_name,
                            "cell_number": f"{index + 1}/{len(numbers)}",
                        },
                        hypotheses=hypotheses,
                        status="unresolved" if len(column_arms) == 1 else "ambiguous",
                        note="" if len(column_arms) == 1 else "arm_im_kopf_nicht_belegt",
                    ))
    return out


# ------------------------------------------------------------------ Pfad 4
@dataclass
class AuditReport:
    numeric_cells: int = 0
    covered_cells: int = 0
    numeric_prose_sections: int = 0
    covered_prose_sections: int = 0
    uncovered: List[Dict[str, str]] = dcfield(default_factory=list)
    endpoint_coverage: Dict[str, int] = dcfield(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "numeric_cells": self.numeric_cells,
            "covered_cells": self.covered_cells,
            "cell_coverage": round(self.covered_cells / self.numeric_cells, 4)
            if self.numeric_cells else None,
            "numeric_prose_sections": self.numeric_prose_sections,
            "covered_prose_sections": self.covered_prose_sections,
            "uncovered": self.uncovered[:40],
            "endpoint_coverage": dict(self.endpoint_coverage),
        }


def audit(
    document: DocumentModel, candidates: Sequence[Candidate]
) -> AuditReport:
    """Welche numerischen Stellen hat kein Pfad abgedeckt?"""
    refs = {ref for candidate in candidates for ref in candidate.source_refs}
    report = AuditReport()
    fields = {hypothesis.field for candidate in candidates for hypothesis in candidate.hypotheses}
    report.endpoint_coverage = {field_name: int(field_name in fields) for field_name in FIELDS}

    for table in document.tables:
        for cell in table.cells():
            if _number(cell.text) is None:
                continue
            report.numeric_cells += 1
            if cell.source_id in refs:
                report.covered_cells += 1
            elif len(report.uncovered) < 40:
                report.uncovered.append({
                    "kind": "cell",
                    "source_id": cell.source_id,
                    "text": cell.text[:60],
                    "header": " / ".join(cell.header_path)[:80],
                })
    for source_id, heading, prose in _prose_units(document):
        if not NUMBER_RE.search(prose):
            continue
        report.numeric_prose_sections += 1
        if source_id in refs:
            report.covered_prose_sections += 1
        elif len(report.uncovered) < 40:
            report.uncovered.append({
                "kind": "prose",
                "source_id": source_id,
                "text": prose.strip()[:60],
                "header": heading[:80],
            })
    return report
