"""Schritt 4: Goldzeilen aus Registry-Results bauen und gegen die Publikation pruefen.

Goldwert ist der strukturierte Registry-Wert (maschinenlesbarer Zeiger).
Die Publikation ist der Extraktionsinput. Eine Zeile gilt als loesbar, wenn
- die gedruckten Armwerte in derselben Tabellenzeile stehen (oder, im
  Challenge-Set, in einem Satz),
- die Gruppengroessen irgendwo in der Publikation gedruckt sind und
- die Armidentitaet aus der Publikation hervorgeht (Label im Tabellenkopf
  oder im Text; bei Arm-als-Zeile im Zeilenlabel).

Armrollen werden nur ueber exakte Labelgleichheit zwischen Outcome-Gruppe und
Armgruppe gebunden; sonst wird abgestinent.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
from decimal import Decimal
from typing import Any

from common import (
    DIRS,
    canonical_unit,
    decimals_of,
    ensure_dirs,
    norm_label,
    now_utc,
    number_tokens,
    progress,
    read_gz_json,
    read_json,
    read_jsonl,
    sha256_bytes,
    token_value,
    write_json,
    write_jsonl,
)
from jats import classify_license, parse_jats

COMPARATOR_TYPES = {"PLACEBO_COMPARATOR", "ACTIVE_COMPARATOR", "SHAM_COMPARATOR", "NO_INTERVENTION"}
CONTINUOUS_TYPES = {"MEAN", "LEAST_SQUARES_MEAN", "MEDIAN"}
EVENT_TYPES = {"COUNT_OF_PARTICIPANTS", "NUMBER"}
DISPERSION_MAP = {
    "STANDARD DEVIATION": "sd",
    "STANDARD ERROR": "se",
    "95% CONFIDENCE INTERVAL": "ci95",
    "INTERQUARTILE RANGE": "iqr",
    "FULL RANGE": "range",
    "NONE": "none",
}
CLEAN_EVIDENCE_TIERS = {"table_row_bound", "table_row"}
REVIEW_RE = re.compile(
    r"\b(systematic review|meta-analysis|meta analysis|scoping review|literature review|"
    r"review|overview)\b",
    re.IGNORECASE,
)
PROTOCOL_RE = re.compile(
    r"\b(protocol|study design|design and rationale|rationale and design)\b",
    re.IGNORECASE,
)
SECONDARY_RE = re.compile(
    r"\b(subgroup|sub-group|post hoc|post-hoc|secondary analysis|exploratory|pooled analysis)\b",
    re.IGNORECASE,
)
FOLLOWUP_RE = re.compile(
    r"\b(follow-up|follow up|extension|long-term|long term|final results)\b",
    re.IGNORECASE,
)


def publication_role(title: str, sections: list[str]) -> str:
    if REVIEW_RE.search(title or ""):
        return "review"
    if PROTOCOL_RE.search(title or ""):
        return "protokoll"
    if is_review_sections(sections):
        return "review"
    if SECONDARY_RE.search(title) or any(
        "pooled analysis" in section.lower() for section in sections or []
    ):
        return "sekundaeranalyse"
    if FOLLOWUP_RE.search(title):
        return "folgepublikation"
    return "primaerpublikation_vermutet"


def is_review_sections(sections: list[str]) -> bool:
    """Narrative Reviews haben keine Ergebnis- oder Methodensektion."""
    text = " ".join(sections or []).lower()
    return bool(text) and not re.search(r"result|finding|method|outcome", text)



GENERIC_OUTCOME_TOKENS = {
    "change",
    "baseline",
    "week",
    "weeks",
    "month",
    "months",
    "mean",
    "score",
    "total",
    "patients",
    "participants",
    "subjects",
    "treatment",
    "group",
    "effect",
    "outcome",
    "results",
    "value",
    "values",
    "measured",
    "measure",
    "during",
    "after",
    "before",
    "from",
    "with",
    "without",
    "study",
    "trial",
    "therapy",
    "dose",
    "daily",
    "incidence",
    "number",
    "percentage",
}
GENERIC_LABEL_TOKENS = {
    "group",
    "arm",
    "treatment",
    "therapy",
    "participants",
    "patients",
    "subjects",
    "daily",
    "dose",
    "twice",
    "once",
    "open",
    "label",
    "period",
    "phase",
    "study",
    "trial",
    "control",
    "active",
    "comparator",
    "placebo",
}


def dec(value: Any) -> Decimal | None:
    if value is None:
        return None
    text = str(value).strip()
    if text in ("", "NA", "N/A", "None", "nan"):
        return None
    try:
        return Decimal(text)
    except Exception:  # noqa: BLE001
        return None


def clean_text(value: Any) -> str:
    return str(value).strip() if value is not None else ""


def denom_block(om: dict, group_ids: list[str]) -> tuple[int | None, str, dict[str, Any]]:
    blocks = om.get("denoms") or []
    for want_participants in (True, False):
        for idx, block in enumerate(blocks):
            units = clean_text(block.get("units"))
            if want_participants and "participant" not in units.lower():
                continue
            counts = {c.get("groupId"): c.get("value") for c in block.get("counts") or []}
            if all(dec(counts.get(gid)) is not None for gid in group_ids):
                return idx, units, counts
    return None, "", {}


def arm_roles(arm_groups: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
    experimental: list[dict] = []
    comparators: list[dict] = []
    others: list[dict] = []
    for arm in arm_groups:
        kind = clean_text(arm.get("type")).upper()
        if kind == "EXPERIMENTAL":
            experimental.append(arm)
        elif kind in COMPARATOR_TYPES:
            comparators.append(arm)
        else:
            others.append(arm)
    return experimental, comparators, others


def bind_groups(om: dict, arm_groups: list[dict]) -> tuple[dict[str, dict] | None, str]:
    by_label: dict[str, list[dict]] = {}
    for arm in arm_groups:
        by_label.setdefault(norm_label(arm.get("label")), []).append(arm)
    mapping: dict[str, dict] = {}
    for group in om.get("groups") or []:
        key = norm_label(group.get("title"))
        hits = by_label.get(key, []) if key else []
        if len(hits) != 1:
            return None, "label_nicht_eindeutig"
        mapping[group["id"]] = hits[0]
    if len(mapping) != len(om.get("groups") or []):
        return None, "gruppe_ohne_arm"
    return mapping, "label"


def iter_sets(om: dict):
    classes = om.get("classes") or [{}]
    for ci, cls in enumerate(classes):
        ctitle = clean_text(cls.get("title"))
        categories = cls.get("categories") or [{}]
        for ai, cat in enumerate(categories):
            atitle = clean_text(cat.get("title"))
            measurements = cat.get("measurements") or []
            if measurements:
                yield ci, ctitle, ai, atitle, measurements


def classify_assessment(title: str, description: str, time_frame: str) -> str:
    text = " ".join([title, description, time_frame]).lower()
    if re.search(r"change\s+(from|in)\s+baseline|change from baseline|\bdelta\b", text):
        return "change_from_baseline"
    if re.search(r"\bbaseline\b", text):
        return "baseline"
    return "endpoint"


def token_matches(token: str, req: dict) -> bool:
    value = token_value(token)
    if value is None or value != req["value"]:
        return False
    if req["integer_only"]:
        return decimals_of(token) == 0
    if decimals_of(token) >= 1:
        return True
    return req["allow_zero_decimals"]


def match_requirements(tokens: list[tuple[str, str]], reqs: list[dict]) -> list[int] | None:
    used: set[int] = set()
    out: list[int] = []
    for req in reqs:
        hit = None
        for idx, (token, _raw) in enumerate(tokens):
            if idx in used:
                continue
            if token_matches(token, req):
                hit = idx
                break
        if hit is None:
            return None
        used.add(hit)
        out.append(hit)
    return out


def req_for(value: Decimal, kind: str, integer_only: bool, allow_zero: bool) -> dict:
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    return {
        "kind": kind,
        "value": value,
        "integer_only": integer_only,
        "allow_zero_decimals": allow_zero,
    }


def requirement_list(arm: dict) -> list[dict]:
    reqs = [
        req_for(
            arm["value"],
            "value",
            arm["value_type"] == "events",
            decimals_of(arm["printed"]["value"]) == 0,
        )
    ]
    if arm["spread"] is not None and arm["spread_type"] not in ("sd", "ci95"):
        reqs.append(
            req_for(
                arm["spread"],
                "spread",
                False,
                decimals_of(arm["printed"]["spread"]) == 0,
            )
        )
    if arm["sd"] is not None:
        reqs.append(req_for(arm["sd"], "sd", False, decimals_of(arm["printed"]["sd"]) == 0))
    for key in ("ci_lower", "ci_upper"):
        if arm[key] is not None:
            reqs.append(req_for(arm[key], key, False, decimals_of(arm["printed"][key]) == 0))
    return reqs


def make_arm(
    group: dict,
    arm_group: dict,
    measurement: dict,
    n_text: Any,
    param_type: str,
    disp_type: str,
) -> dict | None:
    n = dec(n_text)
    value = dec(measurement.get("value"))
    spread = dec(measurement.get("spread"))
    lower = dec(measurement.get("lowerLimit"))
    upper = dec(measurement.get("upperLimit"))
    if n is None or value is None:
        return None
    spread_type = DISPERSION_MAP.get(disp_type, "none")
    if param_type == "MEAN":
        value_type = "mean"
    elif param_type == "LEAST_SQUARES_MEAN":
        value_type = "least_squares_mean"
    elif param_type == "MEDIAN":
        value_type = "median"
    else:
        value_type = "events"
    if value_type == "events" and spread is not None:
        return None
    if value_type == "mean" and spread_type == "sd" and spread is None:
        return None
    if spread_type == "ci95" and (lower is None or upper is None):
        return None
    return {
        "group_id": group["id"],
        "label": clean_text(group.get("title")),
        "arm_label": clean_text(arm_group.get("label")),
        "arm_type": clean_text(arm_group.get("type")),
        "n": n,
        "value": value,
        "value_type": value_type,
        "mean": value if value_type == "mean" else None,
        "sd": spread if spread_type == "sd" else None,
        "events": value if value_type == "events" else None,
        "spread": spread if spread_type not in ("sd", "ci95") else None,
        "spread_type": spread_type,
        "ci_lower": lower if spread_type == "ci95" else None,
        "ci_upper": upper if spread_type == "ci95" else None,
        "printed": {
            "n": clean_text(n_text),
            "value": clean_text(measurement.get("value")),
            "mean": clean_text(measurement.get("value")) if value_type == "mean" else "",
            "sd": clean_text(measurement.get("spread")) if spread_type == "sd" else "",
            "events": clean_text(measurement.get("value")) if value_type == "events" else "",
            "spread": clean_text(measurement.get("spread")) if spread_type not in ("sd", "ci95") else "",
            "ci_lower": clean_text(measurement.get("lowerLimit")) if spread_type == "ci95" else "",
            "ci_upper": clean_text(measurement.get("upperLimit")) if spread_type == "ci95" else "",
        },
    }


def arm_json(arm: dict) -> dict:
    def num(value: Decimal | None) -> float | None:
        return None if value is None else float(value)

    return {
        "label": arm["label"],
        "arm_label": arm["arm_label"],
        "arm_type": arm["arm_type"],
        "n": int(arm["n"]),
        "value": num(arm["value"]),
        "value_type": arm["value_type"],
        "mean": num(arm["mean"]),
        "sd": num(arm["sd"]),
        "events": int(arm["events"]) if arm["events"] is not None else None,
        "spread": num(arm["spread"]),
        "spread_type": arm["spread_type"],
        "ci_lower": num(arm["ci_lower"]),
        "ci_upper": num(arm["ci_upper"]),
        "printed": arm["printed"],
    }


def stem_word(word: str) -> str:
    if len(word) > 4 and word.endswith("s"):
        return word[:-1]
    return word


def outcome_token_list(title: str, description: str) -> list[str]:
    tokens = []
    for value in (title, description):
        for word in norm_label(value).split():
            if len(word) >= 4 and word not in GENERIC_OUTCOME_TOKENS and not word.isdigit():
                tokens.append(stem_word(word))
    return sorted(set(tokens))


def has_outcome_token(text_norm: str, tokens: list[str]) -> bool:
    words = {stem_word(w) for w in text_norm.split()}
    return any(token in words for token in tokens)


def n_in_table(table: dict, exp: dict, comp: dict) -> bool:
    req_e = req_for(exp["n"], "n", True, True)
    req_c = req_for(comp["n"], "n", True, True)
    tokens = [tok for row in table.get("rows", []) for tok in row["tokens"]]
    return match_requirements(tokens, [req_e]) is not None and match_requirements(tokens, [req_c]) is not None


def pub_text(jats: dict) -> str:
    parts = [jats.get("title", ""), jats.get("journal", "")]
    parts.extend(jats.get("paragraphs", []))
    parts.extend(t.get("text", "") for t in jats.get("tables", []))
    return " ".join(parts)


def label_tokens(arm: dict, other: dict) -> list[str]:
    def toks(value: str) -> set[str]:
        return {
            w
            for w in norm_label(value).split()
            if len(w) >= 4 and w not in GENERIC_LABEL_TOKENS and not w.isdigit()
        }

    mine = toks(arm["label"]) | toks(arm["arm_label"])
    theirs = toks(other["label"]) | toks(other["arm_label"])
    # Klammer-Alias aus dem Registry-Label, z. B. "Arm I (THL)" -> "thl".
    # Nur Abkuerzungen ab drei Zeichen, damit kurze Tokens nicht zufaellig
    # in Fliesstext treffen; die Alias-Menge wird um das andere Arm-Label
    # bereinigt.
    alias_text = f"{arm['label']} {arm['arm_label']}"
    for alias in re.findall(r"\(([^)]+)\)", alias_text):
        mine |= {
            w
            for w in norm_label(alias).split()
            if len(w) >= 3 and w not in GENERIC_LABEL_TOKENS and not w.isdigit()
        }
    return sorted(mine - theirs)


def label_present(text_norm: str, arm: dict, other: dict) -> bool:
    for token in label_tokens(arm, other):
        if re.search(rf"\b{re.escape(token)}\b", text_norm):
            return True
    for value in (arm["label"], arm["arm_label"]):
        if value and norm_label(value) and norm_label(value) in text_norm:
            return True
    return False


def number_in_text(jats: dict, value: Decimal, integer_only: bool) -> bool:
    for table in jats.get("tables", []):
        for row in table.get("rows", []):
            if any(
                token_matches(tok, req_for(value, "n", integer_only, True))
                for tok, _raw in row["tokens"]
            ):
                return True
    for paragraph in jats.get("paragraphs", []):
        if any(
            token_matches(tok, req_for(value, "n", integer_only, True))
            for tok, _raw in number_tokens(paragraph)
        ):
            return True
    return False


def timepoint_matches(
    time_frame: str, qualifier: str, label_text: str, table_text: str
) -> bool:
    """Zeitpunkt muss belegt sein, ohne Zahlen aus Wertspalten zu nutzen.

    Steht im Zeilenlabel ein Zeitpunkt, muss er zum letzten Zeitpunkt des
    timeFrame passen (faengt die 6-vs-12-Monats-Verwechslung). Steht dort
    keiner, reicht der Beleg in Caption/Kopf. Reine Dauerangaben ("up to",
    "followed until") werden nicht erzwungen, weil sie keinen Endpunkt
    benennen.
    """
    label_norm = norm_label(label_text)
    table_norm = norm_label(table_text)
    if qualifier and norm_label(qualifier) in f"{label_norm} {table_norm}":
        return True
    numbers = re.findall(r"\b(\d{1,3})\b", time_frame or "")
    if not numbers:
        return True
    last = numbers[-1]
    label_numbers = re.findall(r"\b(\d{1,3})\b", label_norm)
    if label_numbers:
        return last in label_numbers
    if re.search(r"\b(up to|followed|until|from)\b", (time_frame or "").lower()):
        return True
    header_numbers = re.findall(r"\b(\d{1,3})\b", table_norm)
    if not header_numbers:
        return True
    return last in header_numbers


def find_evidence(
    jats: dict,
    exp: dict,
    comp: dict,
    outcome_tokens: list[str],
    qualifier: str,
    time_frame: str,
) -> dict:
    reqs = requirement_list(exp) + requirement_list(comp)
    n_ok = number_in_text(jats, exp["n"], True) and number_in_text(jats, comp["n"], True)
    full_text = norm_label(pub_text(jats))
    labels_in_pub = label_present(full_text, exp, comp) and label_present(full_text, comp, exp)
    n_exp_reqs = len(requirement_list(exp))

    best: dict | None = None
    for table in jats.get("tables", []):
        table_norm = norm_label(table.get("text", ""))
        labels_in_table = label_present(table_norm, exp, comp) and label_present(
            table_norm, comp, exp
        )
        column_texts: dict[int, list[str]] = {}
        for other_row in table.get("rows", []):
            for ci, group in enumerate(other_row.get("cell_tokens", [])):
                text = " ".join(raw for _tok, raw in group)
                if text.strip():
                    column_texts.setdefault(ci, []).append(text)
        table_label_cols = {
            ci
            for ci, texts in column_texts.items()
            if texts
            and sum(1 for text in texts if re.search(r"[A-Za-z]", text)) / len(texts)
            >= 0.6
        }
        table_outcome = has_outcome_token(table_norm, outcome_tokens)
        table_n = n_in_table(table, exp, comp)
        for row in table.get("rows", []):
            row_norm = norm_label(row.get("text", ""))
            row_outcome = has_outcome_token(row_norm, outcome_tokens)
            qualifier_ok = bool(qualifier) and norm_label(qualifier) in row_norm
            if not row_outcome and not (table_outcome and qualifier_ok):
                continue
            cell_texts = [
                " ".join(raw for _tok, raw in group)
                for group in row.get("cell_tokens", [])
            ]
            row_label = row.get("text", "").split("|")[0]
            label_cols = table_label_cols | {
                ci
                for ci, text in enumerate(cell_texts)
                if has_outcome_token(norm_label(text), outcome_tokens)
            }
            # Zeilenbezogene Regel: Beginnt die Zeile mit einem Textlabel und
            # hat sie mehr als zwei Zellen, ist Spalte 0 die Labelspalte.
            # Das faengt Tabellen, deren Spalte 0 ueberwiegend numerisch ist.
            if len(cell_texts) > 2 and re.search(r"[A-Za-z]", row_label):
                label_cols.add(0)
            # Je Arm zuerst alle Anforderungen in einer Zelle suchen
            # (Mittelwert und Streuung stehen oft gemeinsam in einer Zelle).
            # Das verhindert, dass eine Streuung aus einer fremden Armspalte
            # gezogen wird.
            exp_reqs = requirement_list(exp)
            comp_reqs = requirement_list(comp)

            def single_cell(
                arm_reqs: list[dict],
            ) -> tuple[int, list[tuple[str, str]], list[int]] | None:
                for ci, group in enumerate(row.get("cell_tokens", [])):
                    if ci in label_cols:
                        continue
                    local_hits = match_requirements(group, arm_reqs)
                    if local_hits is not None:
                        return ci, group, local_hits
                return None

            exp_single = single_cell(exp_reqs)
            comp_single = single_cell(comp_reqs)
            if exp_single is not None and comp_single is not None:
                exp_ci, exp_group, exp_hits = exp_single
                comp_ci, comp_group, comp_hits = comp_single
                flat = exp_group + comp_group
                cell_of = [exp_ci] * len(exp_group) + [comp_ci] * len(comp_group)
                hits = exp_hits + [len(exp_group) + i for i in comp_hits]
            else:
                flat = []
                cell_of = []
                for ci, group in enumerate(row.get("cell_tokens", [])):
                    if ci in label_cols:
                        continue
                    for tok in group:
                        flat.append(tok)
                        cell_of.append(ci)
                hits = match_requirements(flat, reqs)
            if hits is None:
                continue
            columns = sorted(
                {row["cols"][cell_of[i]] for i in hits if cell_of[i] < len(row["cols"])}
            )
            cells = {"intervention": [], "comparator": []}
            for j, hit in enumerate(hits):
                column = row["cols"][cell_of[hit]] if cell_of[hit] < len(row["cols"]) else -1
                arm_key = "intervention" if j < n_exp_reqs else "comparator"
                cells[arm_key].append(
                    {"column": column, "text": cell_texts[cell_of[hit]]}
                    if 0 <= cell_of[hit] < len(cell_texts)
                    else {"column": column, "text": ""}
                )
            for arm_key, arm_cells in cells.items():
                unique: list[dict] = []
                seen_cells: set[tuple[int, str]] = set()
                for cell in arm_cells:
                    marker = (cell["column"], cell["text"])
                    if marker in seen_cells:
                        continue
                    seen_cells.add(marker)
                    unique.append(cell)
                cells[arm_key] = unique
            label_text = row_label
            if not re.search(r"[A-Za-z]", label_text):
                label_text = " ".join(
                    text for text in cell_texts if re.search(r"[A-Za-z]", text)
                )
            header_text = " ".join(
                r.get("text", "")
                for r in table.get("rows", [])
                if r["row"] < row["row"]
            )
            timepoint_ok = timepoint_matches(
                time_frame,
                qualifier,
                label_text,
                f"{header_text} {table.get('label', '')}",
            )
            if labels_in_table:
                tier = "table_row_bound"
            elif labels_in_pub:
                tier = "table_row"
            else:
                tier = "table_row_values_only"
            score = (
                1 if timepoint_ok else 0,
                1 if labels_in_table else 0,
                1 if labels_in_pub else 0,
                1 if n_ok else 0,
                1 if table_n else 0,
                len(columns),
                -table["index"],
                -row["row"],
            )
            if best is None or score > best["score"]:
                best = {
                    "score": score,
                    "tier": tier,
                    "table_index": table["index"],
                    "table_label": table.get("label", ""),
                    "row_index": row["row"],
                    "columns": columns,
                    "labels_in_table": labels_in_table,
                    "labels_in_pub": labels_in_pub,
                    "n_in_pub": n_ok,
                    "n_in_table": table_n,
                    "cells": cells,
                    "labels_in_sentence": False,
                    "timepoint_ok": timepoint_ok,
                    "outcome_anchor": True,
                    "match_kind": "zeile_alle_werte",
                }

    if best is not None:
        if not best["n_in_pub"]:
            best["tier"] = "table_row_values_only"
        return best

    # Arm-als-Zeile: je Arm eine Zeile mit Label und Werten, beide in derselben Tabelle.
    for table in jats.get("tables", []):
        table_norm = norm_label(table.get("text", ""))
        if not has_outcome_token(table_norm, outcome_tokens):
            continue
        exp_row = find_arm_row(table, exp, comp, outcome_tokens)
        comp_row = find_arm_row(table, comp, exp, outcome_tokens)
        if exp_row is None or comp_row is None:
            continue
        tier = "table_arm_rows" if n_ok else "table_row_values_only"
        exp_text = next(
            (
                row.get("text", "")
                for row in table.get("rows", [])
                if row["row"] == exp_row
            ),
            "",
        )
        comp_text = next(
            (
                row.get("text", "")
                for row in table.get("rows", [])
                if row["row"] == comp_row
            ),
            "",
        )
        def label_only(text: str) -> str:
            first = text.split("|")[0]
            return first if re.search(r"[A-Za-z]", first) else ""

        header_text = " ".join(
            r.get("text", "")
            for r in table.get("rows", [])
            if r["row"] < min(exp_row, comp_row)
        )
        timepoint_ok = timepoint_matches(
            time_frame,
            qualifier,
            label_only(exp_text) + " " + label_only(comp_text),
            f"{header_text} {table.get('label', '')}",
        )
        return {
            "score": (1 if timepoint_ok else 0, 1, 1 if n_ok else 0, 0, -table["index"], 0),
            "tier": tier,
            "table_index": table["index"],
            "table_label": table.get("label", ""),
            "row_index": exp_row,
            "second_row_index": comp_row,
            "columns": [],
            "labels_in_table": True,
            "labels_in_pub": labels_in_pub,
            "n_in_pub": n_ok,
            "n_in_table": n_in_table(table, exp, comp),
            "cells": {"intervention": [], "comparator": []},
            "labels_in_sentence": False,
            "timepoint_ok": timepoint_ok,
            "outcome_anchor": True,
            "match_kind": "arm_zeilen",
        }

    for paragraph in jats.get("paragraphs", []):
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            sentence_norm = norm_label(sentence)
            if not has_outcome_token(sentence_norm, outcome_tokens):
                continue
            if match_requirements(number_tokens(sentence), reqs) is not None:
                labels_in_sentence = label_present(
                    sentence_norm, exp, comp
                ) and label_present(sentence_norm, comp, exp)
                return {
                    "score": (0, 0, 1 if n_ok else 0, 0, 0, 0),
                    "tier": "text_values_only",
                    "table_index": None,
                    "table_label": "",
                    "row_index": None,
                    "columns": [],
                    "labels_in_table": False,
                    "labels_in_pub": labels_in_pub,
                    "labels_in_sentence": labels_in_sentence,
                    "timepoint_ok": timepoint_matches(time_frame, qualifier, "", sentence),
                    "cells": {"intervention": [], "comparator": []},
                    "text_excerpt": sentence[:500],
                    "n_in_pub": n_ok,
                    "n_in_table": False,
                    "outcome_anchor": True,
                    "match_kind": "satz",
                }

    return {
        "score": (0, 0, 0, 0, 0, 0),
        "tier": "not_found",
        "table_index": None,
        "table_label": "",
        "row_index": None,
        "columns": [],
        "labels_in_table": False,
        "labels_in_pub": labels_in_pub,
        "n_in_pub": n_ok,
        "n_in_table": False,
        "cells": {"intervention": [], "comparator": []},
        "labels_in_sentence": False,
        "timepoint_ok": False,
        "outcome_anchor": False,
        "match_kind": "keine",
    }


def find_arm_row(table: dict, arm: dict, other: dict, outcome_tokens: list[str]) -> int | None:
    reqs = requirement_list(arm)
    for row in table.get("rows", []):
        row_norm = norm_label(row.get("text", ""))
        if not label_present(row_norm, arm, other):
            continue
        if not has_outcome_token(row_norm, outcome_tokens):
            continue
        flat = list(row["tokens"])
        if match_requirements(flat, reqs) is not None:
            return row["row"]
    return None


def row_is_bound(row: dict) -> bool:
    loc = row["publication_location"]
    identity_ok = loc["labels_in_pub"] or loc["labels_in_table"]
    n_ok = loc["n_in_pub"] or loc["n_in_table"]
    if not (identity_ok and n_ok and loc["timepoint_ok"]):
        return False
    if loc["tier"] == "text_values_only":
        # Text-only-Zeilen bleiben Wertebeleg, nicht Gold: Zahlen in Saetzen
        # lassen sich nicht zuverlaessig von Dosis-, Kohorten- oder
        # Zeitangaben trennen (Beleg: NCT00771030).
        return False
    # Arm-als-Zeile ohne belegte Arm-zu-Zeile-Identitaet ist kein Gold.
    if loc["tier"] == "table_arm_rows":
        return False
    return loc["tier"] in ("table_row", "table_row_bound") and len(
        set(loc["columns"])
    ) >= 2


def build_rows_for_pub(
    *,
    nct: str,
    record_sha: str,
    pub: dict,
    jats: dict,
    protocol: dict,
    results: dict,
) -> tuple[list[dict], list[str], list[dict]]:
    arms = protocol.get("armsInterventionsModule", {}).get("armGroups", [])
    outcomes = (results.get("outcomeMeasuresModule") or {}).get("outcomeMeasures") or []
    rows: list[dict] = []
    reasons: list[str] = []
    missing: list[dict] = []
    for oi, om in enumerate(outcomes):
        if clean_text(om.get("reportingStatus")).upper() == "NOT POSTED":
            continue
        param_type = clean_text(om.get("paramType")).upper()
        unit_original = clean_text(om.get("unitOfMeasure"))
        unit_lower = unit_original.lower()
        if param_type not in CONTINUOUS_TYPES | EVENT_TYPES:
            continue
        if param_type == "NUMBER" and not re.search(
            r"participant|subject|event|episode|patient", unit_lower
        ):
            continue
        if param_type == "NUMBER" and re.search(r"percentage|proportion|percent", unit_lower):
            continue
        if not unit_original and param_type not in EVENT_TYPES:
            continue
        groups = om.get("groups") or []
        if len(groups) < 2 or not arms:
            continue
        mapping, bind_method = bind_groups(om, arms)
        if mapping is None:
            reasons.append("arm_bindung_unklar")
            continue
        experimental, comparators, others = arm_roles(list(mapping.values()))
        if not experimental or not comparators:
            reasons.append("kein_vergleichsarm")
            continue
        gid_to_group = {g["id"]: g for g in groups}
        gid_by_arm = {id(arm): gid for gid, arm in mapping.items()}
        denom_idx, denom_units, denom_counts = denom_block(om, [g["id"] for g in groups])
        if denom_idx is None:
            reasons.append("kein_n")
            continue

        title_om = clean_text(om.get("title"))
        description = clean_text(om.get("description"))
        time_frame = clean_text(om.get("timeFrame"))
        population = clean_text(om.get("populationDescription"))
        assessment = classify_assessment(title_om, description, time_frame)
        subgroup = "subgroup" in population.lower()
        disp_type = clean_text(om.get("dispersionType")).upper()
        multiple_timepoints = len(om.get("classes") or []) > 1
        sets = list(iter_sets(om))
        if not sets:
            continue
        outcome_type = "binary" if param_type in EVENT_TYPES else "continuous"

        for ci, class_title, ai, category_title, measurements in sets:
            by_gid = {m.get("groupId"): m for m in measurements}
            num_sets = len(sets)
            for exp_arm in experimental:
                for comp_arm in comparators:
                    exp_group = gid_to_group.get(gid_by_arm.get(id(exp_arm), ""))
                    comp_group = gid_to_group.get(gid_by_arm.get(id(comp_arm), ""))
                    if exp_group is None or comp_group is None:
                        continue
                    exp_ms = by_gid.get(exp_group["id"])
                    comp_ms = by_gid.get(comp_group["id"])
                    if not exp_ms or not comp_ms:
                        continue
                    exp = make_arm(
                        exp_group, exp_arm, exp_ms, denom_counts.get(exp_group["id"]), param_type, disp_type
                    )
                    comp = make_arm(
                        comp_group, comp_arm, comp_ms, denom_counts.get(comp_group["id"]), param_type, disp_type
                    )
                    if exp is None or comp is None:
                        reasons.append("messwert_unvollstaendig")
                        continue
                    if exp["n"] <= 0 or comp["n"] <= 0:
                        reasons.append("n_null")
                        continue

                    evidence = find_evidence(
                        jats,
                        exp,
                        comp,
                        outcome_token_list(title_om, description),
                        class_title or category_title,
                        time_frame,
                    )
                    if evidence["tier"] == "not_found":
                        missing.append(
                            {
                                "study_id": nct,
                                "pmcid": pub.get("pmcid"),
                                "outcome_index": oi,
                                "outcome": title_om,
                                "timepoint": time_frame,
                                "values": {
                                    "intervention": exp["printed"],
                                    "comparator": comp["printed"],
                                },
                                "reason": "werte_nicht_in_publikation",
                            }
                        )
                        continue

                    tags: list[str] = []
                    if len(experimental) > 1 or len(comparators) > 1 or len(groups) > 2:
                        tags.append("multi_arm")
                    if len(comparators) > 1:
                        tags.append("multi_comparator")
                    if disp_type not in ("STANDARD DEVIATION", ""):
                        tags.append("streuung_" + DISPERSION_MAP.get(disp_type, "andere"))
                    if assessment != "endpoint":
                        tags.append(assessment)
                    if multiple_timepoints:
                        tags.append("mehrere_messpunkte")
                    if category_title:
                        tags.append("mehrere_kategorien")
                    timepoint_ok = evidence["timepoint_ok"]
                    if not timepoint_ok:
                        tags.append("zeitpunkt_nicht_belegt")
                    if subgroup:
                        tags.append("subgruppe")
                    if not evidence["labels_in_table"]:
                        tags.append("label_nicht_in_tabelle")

                    clean_structure = (
                        num_sets == 1
                        and timepoint_ok
                        and len(experimental) == 1
                        and len(comparators) == 1
                        and not category_title
                        and assessment == "endpoint"
                        and not subgroup
                        and comp_arm.get("type") in COMPARATOR_TYPES
                        and (
                            (exp["value_type"] == "mean" and exp["spread_type"] == "sd")
                            or exp["value_type"] == "events"
                        )
                        and (outcome_type == "binary" or unit_original != "")
                    )
                    clean_evidence = (
                        evidence["tier"] in CLEAN_EVIDENCE_TIERS
                        and (evidence["labels_in_pub"] or evidence["labels_in_table"])
                        and (evidence["n_in_pub"] or evidence["n_in_table"])
                        and timepoint_ok
                        and len(set(evidence["columns"])) in (2, 4)
                        and (outcome_type == "continuous" or evidence["n_in_table"])
                    )
                    clean_ok = clean_structure and clean_evidence

                    if not clean_ok:
                        complex_tag = any(
                            tag
                            for tag in tags
                            if tag
                            in {
                                "streuung_se",
                                "streuung_ci95",
                                "streuung_iqr",
                                "streuung_range",
                                "change_from_baseline",
                                "baseline",
                                "mehrere_messpunkte",
                                "mehrere_kategorien",
                                "zeitpunkt_nicht_belegt",
                                "subgruppe",
                            }
                        )
                        if not (
                            complex_tag
                            or evidence["tier"] in ("table_row_values_only", "text_values_only")
                        ):
                            reasons.append("nicht_klassifizierbar")
                            continue

                    timepoint = time_frame
                    if class_title and norm_label(class_title) not in norm_label(time_frame):
                        timepoint = f"{time_frame} | {class_title}" if time_frame else class_title

                    key = (
                        nct,
                        norm_label(title_om),
                        norm_label(timepoint),
                        norm_label(category_title),
                        exp["group_id"],
                        comp["group_id"],
                        exp["printed"]["n"],
                        exp["printed"]["value"],
                        exp["printed"]["sd"],
                        comp["printed"]["n"],
                        comp["printed"]["value"],
                        comp["printed"]["sd"],
                    )
                    row_key = hashlib.sha256(
                        json.dumps(key, ensure_ascii=False, sort_keys=True).encode("utf-8")
                    ).hexdigest()[:16]
                    rows.append(
                        {
                            "_key": key,
                            "row_key": row_key,
                            "_clean_structure": clean_structure,
                            "_clean_evidence": clean_evidence,
                            "dataset": "clean_gold" if clean_ok else "challenge_set",
                            "study_id": nct,
                            "identification": {
                                "pmid": pub.get("pmid"),
                                "pmcid": pub.get("pmcid"),
                                "doi": pub.get("doi", ""),
                                "journal": pub.get("journal", ""),
                                "license_class": pub.get("license_class", "unknown"),
                                "xml_sha256": pub.get("xml_sha256", ""),
                                "publication_title": pub.get("publication_title", ""),
                            },
                            "population": population,
                            "outcome": {
                                "name": title_om,
                                "description": description,
                                "type": outcome_type,
                                "param_type": param_type,
                                "unit_original": unit_original,
                                "unit_normalized": canonical_unit(unit_original),
                                "timepoint": timepoint,
                                "timeframe_raw": time_frame,
                                "class_title": class_title,
                                "category_title": category_title,
                                "assessment": assessment,
                                "outcome_rank": clean_text(om.get("type")),
                            },
                            "intervention": arm_json(exp),
                            "comparator": arm_json(comp),
                            "source": {
                                "type": "clinical_trial_registry",
                                "reference": nct,
                                "record_sha256": record_sha,
                                "outcome_index": oi,
                                "class_index": ci,
                                "category_index": ai,
                                "group_ids": {
                                    "intervention": exp["group_id"],
                                    "comparator": comp["group_id"],
                                },
                                "denom_index": denom_idx,
                                "denom_units": denom_units,
                                "field": (
                                    f"resultsSection.outcomeMeasuresModule.outcomeMeasures[{oi}]"
                                    f".classes[{ci}].categories[{ai}].measurements"
                                ),
                            },
                            "publication_location": {
                                "tier": evidence["tier"],
                                "table_index": evidence["table_index"],
                                "table_label": evidence["table_label"],
                                "row_index": evidence["row_index"],
                                "second_row_index": evidence.get("second_row_index"),
                                "columns": evidence["columns"],
                                "cells": evidence["cells"],
                                "text_excerpt": evidence.get("text_excerpt", ""),
                                "match_kind": evidence["match_kind"],
                                "labels_in_table": evidence["labels_in_table"],
                                "labels_in_pub": evidence["labels_in_pub"],
                                "labels_in_sentence": evidence["labels_in_sentence"],
                                "timepoint_ok": evidence["timepoint_ok"],
                                "n_in_pub": evidence["n_in_pub"],
                                "n_in_table": evidence["n_in_table"],
                                "outcome_anchor": evidence["outcome_anchor"],
                            },
                            "verification": {
                                "status": "table_verified"
                                if evidence["tier"] != "text_values_only"
                                else "text_verified",
                                "method": "deterministic_reparse",
                            },
                            "challenge_tags": sorted(tags),
                        }
                    )
            if len(rows) > 400:
                break
    return rows, reasons, missing


def main() -> int:
    argparse.ArgumentParser().parse_args()
    ensure_dirs()
    candidates = {c["nct_id"]: c for c in read_jsonl(DIRS["candidates"] / "kandidaten.jsonl")}
    manifest = {
        row["pmcid"]: row
        for row in read_jsonl(DIRS["pmc"].parent / "abruf_manifest.jsonl")
        if row.get("status") == "geliefert"
    }
    record_manifest = {
        row["nct_id"]: row
        for row in read_jsonl(DIRS["ctgov_cache"].parent / "record_manifest.jsonl")
    }
    linker_refs: dict[str, list[dict]] = {}
    linker_roles: dict[str, str] = {}
    linker_path = DIRS["pmc"].parent / "linker.jsonl"
    if linker_path.exists():
        for row in read_jsonl(linker_path):
            linker_refs.setdefault(row["nct_id"], []).append(
                {"pmcid": row["pmcid"], "pmid": None, "type": "PMC_LINKER"}
            )
    roles_path = DIRS["pmc"].parent / "linker_publikationen.jsonl"
    if roles_path.exists():
        for row in read_jsonl(roles_path):
            linker_roles[row["pmcid"]] = row.get("role", "")

    clean_rows: list[dict] = []
    challenge_rows: list[dict] = []
    quarantine: list[dict] = []
    decisions: list[dict] = []
    study_meta: dict[str, dict] = {}
    selected_raw: set[str] = set()
    seen_keys: set[tuple] = set()
    duplicate_count = 0
    values_only_rows: list[dict] = []
    discrepancies: list[dict] = []
    pub_choices: dict[str, dict] = {}
    studies_with_publication = 0

    cache_files = {p.name.split(".")[0]: p for p in DIRS["ctgov_cache"].glob("NCT*.json.gz")}
    progress(f"Records im Cache: {len(cache_files)}")

    for study_no, nct in enumerate(sorted(cache_files), 1):
        if study_no % 25 == 0 or study_no == len(cache_files):
            progress(f"  Studie {study_no}/{len(cache_files)}: {nct}")
        record = read_gz_json(cache_files[nct])
        protocol = record.get("protocolSection", {})
        results = record.get("resultsSection", {})
        ident = protocol.get("identificationModule", {})
        design = protocol.get("designModule", {})
        status = protocol.get("statusModule", {})
        refs = protocol.get("referencesModule", {}).get("references", [])
        record_sha = sha256_bytes(gzip.decompress(cache_files[nct].read_bytes()))

        pubs: list[dict] = []
        seen_pmcid: set[str] = set()
        refs_all = list(candidates.get(nct, {}).get("refs", [])) + linker_refs.get(nct, [])
        for ref in refs_all:
            pmcid = ref.get("pmcid")
            if not pmcid or pmcid in seen_pmcid:
                continue
            if linker_roles.get(pmcid) in ("review", "protokoll", "sekundaeranalyse"):
                continue
            row = manifest.get(pmcid)
            if not row or not row.get("has_body") or row.get("n_tables", 0) == 0:
                continue
            if row.get("license_class") == "unknown":
                continue
            path = DIRS["pmc"] / f"{pmcid}.xml.gz"
            if not path.exists():
                continue
            seen_pmcid.add(pmcid)
            pubs.append(
                {
                    "pmcid": pmcid,
                    "role": linker_roles.get(pmcid, "primaerpublikation_vermutet"),
                    "pmid": row.get("pmid") or ref.get("pmid"),
                    "license_class": row["license_class"],
                    "journal": row.get("journal", ""),
                    "xml_sha256": row.get("sha256_uncompressed"),
                    "path": path,
                }
            )

        study_meta[nct] = {
            "study_id": nct,
            "title": clean_text(ident.get("briefTitle")),
            "acronym": clean_text(ident.get("acronym")),
            "registry": {
                "nct_id": nct,
                "phase": design.get("phases", []),
                "enrollment": design.get("enrollmentInfo", {}).get("count"),
                "sponsor": protocol.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name"),
                "conditions": protocol.get("conditionsModule", {}).get("conditions", []),
                "interventions": [
                    i.get("name")
                    for i in protocol.get("armsInterventionsModule", {}).get("interventions", [])
                ],
                "allocation": design.get("designInfo", {}).get("allocation"),
                "intervention_model": design.get("designInfo", {}).get("interventionModel"),
                "results_first_posted": status.get("resultsFirstPostDateStruct", {}).get("date"),
                "last_update_posted": status.get("lastUpdatePostDateStruct", {}).get("date"),
                "record_sha256": record_sha,
                "derived_references": [
                    {"pmid": r.get("pmid"), "pmcid": r.get("pmcid")}
                    for r in refs
                    if r.get("type") == "DERIVED"
                ],
            },
            "publication": {},
            "rows": {"clean_gold": 0, "challenge_set": 0},
            "challenge_tags": [],
        }

        if pubs:
            studies_with_publication += 1
        if not pubs:
            quarantine.append(
                {
                    "study_id": nct,
                    "reasons": ["keine_publikation_mit_tabellen_und_lizenz"],
                    "outcomes": len(
                        (results.get("outcomeMeasuresModule") or {}).get("outcomeMeasures") or []
                    ),
                    "rows": 0,
                }
            )
            decisions.append(
                {
                    "nct_id": nct,
                    "status": "quarantaene",
                    "clean_rows": 0,
                    "challenge_rows": 0,
                    "gruende": ["keine_publikation_mit_tabellen_und_lizenz"],
                }
            )
            continue

        best: dict | None = None
        for pub in pubs:
            xml = gzip.decompress(pub["path"].read_bytes())
            jats = parse_jats(xml)
            pub["doi"] = jats.get("doi", "")
            pub["publication_title"] = jats.get("title", "")
            if pmcid not in linker_roles:
                pub["role"] = publication_role(
                    pub["publication_title"], jats.get("section_titles", [])
                )
            if pub.get("role") in ("review", "protokoll", "sekundaeranalyse"):
                continue
            rows, reasons, missing = build_rows_for_pub(
                nct=nct,
                record_sha=record_sha,
                pub=pub,
                jats=jats,
                protocol=protocol,
                results=results,
            )
            score = (
                sum(
                    1
                    for r in rows
                    if r["dataset"] == "clean_gold" or row_is_bound(r)
                ),
                sum(1 for r in rows if r["dataset"] == "clean_gold"),
                len(rows),
            )
            if best is None or score > best["score"]:
                best = {
                    "score": score,
                    "pub": pub,
                    "rows": rows,
                    "reasons": reasons,
                    "missing": missing,
                }

        if not best or not best["rows"]:
            reasons = sorted(set(best["reasons"])) if best else ["keine_verwertbaren_outcomes"]
            quarantine.append(
                {
                    "study_id": nct,
                    "reasons": reasons or ["publikation_ohne_werte"],
                    "outcomes": len(
                        (results.get("outcomeMeasuresModule") or {}).get("outcomeMeasures") or []
                    ),
                    "rows": 0,
                }
            )
            decisions.append(
                {
                    "nct_id": nct,
                    "status": "quarantaene",
                    "clean_rows": 0,
                    "challenge_rows": 0,
                    "gruende": reasons or ["publikation_ohne_werte"],
                }
            )
            continue

        pub = best["pub"]
        for item in best["missing"]:
            item["pmcid"] = pub.get("pmcid")
            discrepancies.append(item)
        pub_choices[nct] = {
            "pmcid": pub["pmcid"],
            "pmid": pub["pmid"],
            "license_class": pub["license_class"],
            "score": list(best["score"]),
        }
        study_meta[nct]["publication"] = {
            "pmid": pub.get("pmid"),
            "pmcid": pub.get("pmcid"),
            "doi": pub.get("doi", ""),
            "journal": pub.get("journal", ""),
            "license_class": pub.get("license_class", "unknown"),
            "xml_sha256": pub.get("xml_sha256"),
        }
        study_clean = 0
        study_challenge = 0
        study_values_only = 0
        study_tags: set[str] = set()
        for row in best["rows"]:
            key = row.pop("_key")
            clean_structure = row.pop("_clean_structure")
            clean_evidence = row.pop("_clean_evidence")
            if key in seen_keys:
                duplicate_count += 1
                continue
            seen_keys.add(key)
            if row["dataset"] == "clean_gold":
                clean_rows.append(row)
                study_clean += 1
            else:
                if row_is_bound(row):
                    challenge_rows.append(row)
                    study_challenge += 1
                else:
                    row["dataset"] = "values_only"
                    row["verification"]["status"] = "unbound"
                    values_only_rows.append(row)
                    study_values_only += 1
            study_tags.update(row["challenge_tags"])
            selected_raw.add(nct)
        study_meta[nct]["rows"] = {
            "clean_gold": study_clean,
            "challenge_set": study_challenge,
            "values_only": study_values_only,
        }
        study_meta[nct]["challenge_tags"] = sorted(study_tags)
        decisions.append(
            {
                "nct_id": nct,
                "status": "beide"
                if study_clean and study_challenge
                else (
                    "clean_gold"
                    if study_clean
                    else ("challenge_set" if study_challenge else "values_only")
                ),
                "clean_rows": study_clean,
                "challenge_rows": study_challenge,
                "values_only_rows": study_values_only,
                "gruende": sorted(set(best["reasons"])),
            }
        )

    for nct, cand in candidates.items():
        if nct in cache_files:
            continue
        status = "kein_pmcid" if not cand.get("pmcid") else "kein_record"
        decisions.append(
            {
                "nct_id": nct,
                "pmcid": cand.get("pmcid"),
                "status": status,
                "clean_rows": 0,
                "challenge_rows": 0,
                "gruende": [status],
            }
        )

    clean_rows.sort(key=row_sort_key)
    challenge_rows.sort(key=row_sort_key)
    values_only_rows.sort(key=row_sort_key)
    for i, row in enumerate(clean_rows, 1):
        row["row_id"] = f"CG-{i:04d}"
    for i, row in enumerate(challenge_rows, 1):
        row["row_id"] = f"CH-{i:04d}"
    for i, row in enumerate(values_only_rows, 1):
        row["row_id"] = f"VO-{i:04d}"

    DIRS["ctgov_raw"].mkdir(parents=True, exist_ok=True)
    auswahl_manifest = []
    for nct in sorted(selected_raw):
        src = cache_files[nct]
        dst = DIRS["ctgov_raw"] / src.name
        if not dst.exists() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
        auswahl_manifest.append(
            {
                "nct_id": nct,
                "file": f"raw/{src.name}",
                "sha256_uncompressed": sha256_bytes(gzip.decompress(src.read_bytes())),
                "source_url": record_manifest.get(nct, {}).get("url"),
                "retrieved_at": record_manifest.get(nct, {}).get("retrieved_at"),
            }
        )
    write_jsonl(DIRS["ctgov_raw"].parent / "auswahl_manifest.jsonl", auswahl_manifest)
    write_json(DIRS["pmc"].parent / "auswahl_beste.json", pub_choices)

    write_jsonl(DIRS["clean"] / "effects.jsonl", clean_rows)
    write_jsonl(DIRS["challenge"] / "effects.jsonl", challenge_rows)
    write_jsonl(DIRS["challenge"] / "values_only.jsonl", values_only_rows)
    write_jsonl(
        DIRS["clean"] / "studies.jsonl",
        [study_meta[s] for s in sorted({r["study_id"] for r in clean_rows})],
    )
    write_jsonl(
        DIRS["challenge"] / "studies.jsonl",
        [study_meta[s] for s in sorted({r["study_id"] for r in challenge_rows})],
    )
    write_jsonl(
        DIRS["challenge"] / "values_only_studies.jsonl",
        [study_meta[s] for s in sorted({r["study_id"] for r in values_only_rows})],
    )
    write_jsonl(DIRS["clean"] / "quarantaene.jsonl", quarantine)
    write_jsonl(DIRS["candidates"] / "entscheidungen.jsonl", decisions)
    seen_disc: set[tuple] = set()
    unique_disc: list[dict] = []
    for item in discrepancies:
        key = (item["study_id"], item["outcome_index"], item["reason"])
        if key in seen_disc:
            continue
        seen_disc.add(key)
        unique_disc.append(item)
    write_jsonl(DIRS["audits"] / "diskordanzen.jsonl", unique_disc)

    tier_counts: dict[str, int] = {}
    for row in clean_rows + challenge_rows:
        tier = row["publication_location"]["tier"]
        tier_counts[tier] = tier_counts.get(tier, 0) + 1
    values_tier_counts: dict[str, int] = {}
    for row in values_only_rows:
        tier = row["publication_location"]["tier"]
        values_tier_counts[tier] = values_tier_counts.get(tier, 0) + 1
    reasons: dict[str, int] = {}
    for rec in quarantine:
        for reason in rec["reasons"]:
            reasons[reason] = reasons.get(reason, 0) + 1

    funnel = {
        "built_at": now_utc(),
        "candidates_total": len(candidates),
        "candidates_with_pmcid": sum(1 for c in candidates.values() if c.get("pmcid")),
        "records_available": len(cache_files),
        "studies_with_publication": studies_with_publication,
        "studies_with_rows": len(selected_raw),
        "studies_with_gold_rows": len(
            {r["study_id"] for r in clean_rows + challenge_rows}
        ),
        "clean_gold": {
            "studies": len({r["study_id"] for r in clean_rows}),
            "rows": len(clean_rows),
        },
        "challenge_set": {
            "studies": len({r["study_id"] for r in challenge_rows}),
            "rows": len(challenge_rows),
        },
        "values_only": {
            "studies": len({r["study_id"] for r in values_only_rows}),
            "rows": len(values_only_rows),
        },
        "quarantine_studies": len(quarantine),
        "publication_tiers": tier_counts,
        "values_only_tiers": values_tier_counts,
        "quarantine_reasons": dict(sorted(reasons.items())),
        "duplicates_skipped": duplicate_count,
        "discrepancy_rows": len(unique_disc),
    }
    write_json(DIRS["reports"] / "trichter.json", funnel)
    progress(
        f"Fertig: Clean {funnel['clean_gold']['studies']} Studien / {len(clean_rows)} Zeilen; "
        f"Challenge {funnel['challenge_set']['studies']} Studien / {len(challenge_rows)} Zeilen; "
        f"Values-only {len(values_only_rows)} Zeilen; Quarantaene {len(quarantine)}"
    )
    progress(f"Evidenzstufen: {tier_counts}")
    return 0


def row_sort_key(row: dict) -> tuple:
    src = row["source"]
    return (
        row["study_id"],
        src["outcome_index"],
        src["class_index"],
        src["category_index"],
        row["intervention"]["label"],
        row["comparator"]["label"],
    )


if __name__ == "__main__":
    raise SystemExit(main())
