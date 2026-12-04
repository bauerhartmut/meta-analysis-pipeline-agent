"""Schritt 5: Schema- und Semantikpruefung des Datensatzes.

Geprueft wird gegen drei unabhaengige Quellen:
1. das JSON-Schema (Struktur, Typen, Enums),
2. die Registry-Rohdatei (Werte, N, Labels, Zeiger),
3. die PMC-XML (Tabellenzeile, Spalten, Evidenzstufe).

Die Pruefung ist read-only und bricht mit Exit-Code 1 ab, wenn ein Fehler
gefunden wird. Sie ersetzt nicht die 10-%-Stichprobe in 08_audit.py.
"""

from __future__ import annotations

import gzip
import json
import re
from decimal import Decimal
from pathlib import Path
from typing import Any

from common import (
    DIRS,
    decimals_of,
    read_gz_json,
    read_json,
    number_tokens,
    read_jsonl,
    sha256_bytes,
    token_value,
    write_json,
)
from jats import parse_jats

ERRORS: list[str] = []
WARNINGS: list[str] = []
CHECKS = 0


def err(message: str) -> None:
    ERRORS.append(message)


def warn(message: str) -> None:
    WARNINGS.append(message)


def typename(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def resolve(schema: dict, root: dict) -> dict:
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/"):
            raise ValueError(f"externer $ref nicht erlaubt: {ref}")
        target: Any = root
        for part in ref[2:].split("/"):
            target = target[part.replace("~1", "/").replace("~0", "~")]
        merged = dict(target)
        for key, value in schema.items():
            if key != "$ref":
                merged[key] = value
        return merged
    return schema


def validate_schema(value: Any, schema: dict, root: dict, path: str) -> None:
    global CHECKS
    CHECKS += 1
    schema = resolve(schema, root)
    if "const" in schema and value != schema["const"]:
        err(f"{path}: const {schema['const']!r} erwartet, {value!r} gefunden")
    if "enum" in schema and value not in schema["enum"]:
        err(f"{path}: {value!r} nicht in {schema['enum']}")
    expected = schema.get("type")
    if expected is not None:
        allowed = expected if isinstance(expected, list) else [expected]
        actual = typename(value)
        ok = actual in allowed or (actual == "integer" and "number" in allowed)
        if not ok:
            err(f"{path}: Typ {actual}, erwartet {allowed}")
            return
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                err(f"{path}: Pflichtfeld fehlt: {key}")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    err(f"{path}: unerlaubtes Feld {key}")
        for key, sub in props.items():
            if key in value:
                validate_schema(value[key], sub, root, f"{path}.{key}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            err(f"{path}: zu wenige Elemente")
        item_schema = schema.get("items")
        if item_schema:
            for i, item in enumerate(value):
                validate_schema(item, item_schema, root, f"{path}[{i}]")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            err(f"{path}: {value!r} passt nicht auf {schema['pattern']}")
        if "minLength" in schema and len(value) < schema["minLength"]:
            err(f"{path}: zu kurz")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            err(f"{path}: {value} < minimum {schema['minimum']}")


def dec(value: Any) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(str(value))
    except Exception:  # noqa: BLE001
        return None


def check_arm_consistency(arm: dict, path: str) -> None:
    n = arm["n"]
    if n <= 0:
        err(f"{path}.n: {n} <= 0")
    printed = arm["printed"]
    if str(n) != printed["n"]:
        err(f"{path}: n {n} != printed {printed['n']!r}")
    for key in ("value", "mean", "sd", "spread", "ci_lower", "ci_upper"):
        value = arm[key]
        text = printed[key]
        if value is None:
            if text:
                err(f"{path}.{key}: null, aber printed {text!r}")
        else:
            if not text:
                err(f"{path}.{key}: Wert ohne printed-Form")
            elif dec(value) != dec(text):
                err(f"{path}.{key}: {value} != printed {text!r}")
    if arm["events"] is not None:
        if str(arm["events"]) != printed["events"]:
            err(f"{path}.events: {arm['events']} != printed {printed['events']!r}")
    if arm["value_type"] == "mean":
        if arm["mean"] is None:
            err(f"{path}: value_type mean ohne mean")
    elif arm["mean"] is not None:
        err(f"{path}: mean gesetzt bei value_type {arm['value_type']}")
    if arm["spread_type"] == "sd" and arm["sd"] is None and arm["value_type"] == "mean":
        err(f"{path}: SD angekuendigt, aber sd null")


def token_matches(token: str, value: Decimal, integer_only: bool, allow_zero: bool) -> bool:
    parsed = token_value(token)
    if parsed is None or parsed != value:
        return False
    if integer_only:
        return decimals_of(token) == 0
    if decimals_of(token) >= 1:
        return True
    return allow_zero


def find_token(tokens: list[tuple[str, str]], value: Decimal, integer_only: bool, allow_zero: bool) -> bool:
    return any(token_matches(tok, value, integer_only, allow_zero) for tok, _raw in tokens)


def label_columns(table: dict) -> set[int]:
    column_texts: dict[int, list[str]] = {}
    for row in table.get("rows", []):
        for ci, group in enumerate(row.get("cell_tokens", [])):
            text = " ".join(raw for _tok, raw in group)
            if text.strip():
                column_texts.setdefault(ci, []).append(text)
    return {
        ci
        for ci, texts in column_texts.items()
        if texts
        and sum(1 for text in texts if re.search(r"[A-Za-z]", text)) / len(texts) >= 0.6
    }


def main() -> int:
    global CHECKS
    schema_row = read_json(DIRS["schemas"] / "effect_row.schema.json")
    schema_study = read_json(DIRS["schemas"] / "study.schema.json")
    manifest = {}
    for row in read_jsonl(DIRS["pmc"].parent / "abruf_manifest.jsonl"):
        if row.get("status") == "geliefert":
            manifest[row["pmcid"]] = row

    datasets = {
        "clean_gold": DIRS["clean"],
        "challenge_set": DIRS["challenge"],
        "values_only": DIRS["challenge"],
    }
    all_rows: list[dict] = []
    seen_ids: set[str] = set()
    seen_row_keys: set[str] = set()
    seen_keys: set[str] = set()
    for name, folder in datasets.items():
        row_file = "values_only.jsonl" if name == "values_only" else "effects.jsonl"
        rows = list(read_jsonl(folder / row_file))
        for i, row in enumerate(rows):
            path = f"{name}[{i}]"
            validate_schema(row, schema_row, schema_row, path)
            if row.get("dataset") != name:
                err(f"{path}: dataset {row.get('dataset')!r} != {name}")
            rid = row.get("row_id")
            if rid in seen_ids:
                err(f"{path}: doppelte row_id {rid}")
            seen_ids.add(rid)
            row_key = row.get("row_key")
            if row_key in seen_row_keys:
                err(f"{path}: doppelter row_key {row_key}")
            seen_row_keys.add(row_key)
            all_rows.append(row)

    by_study: dict[str, dict[str, int]] = {}
    for row in all_rows:
        path = row.get("row_id", "?")
        nct = row["study_id"]
        if row["source"]["reference"] != nct:
            err(f"{path}: source.reference != study_id")
        if not re.search(r"^NCT[0-9]{8}$", nct):
            continue
        by_study.setdefault(
            nct, {"clean_gold": 0, "challenge_set": 0, "values_only": 0}
        )
        by_study[nct][row["dataset"]] += 1

        check_arm_consistency(row["intervention"], f"{path}.intervention")
        check_arm_consistency(row["comparator"], f"{path}.comparator")

        key = json.dumps(
            [
                nct,
                row["outcome"]["name"],
                row["outcome"]["timepoint"],
                row["outcome"]["class_title"],
                row["outcome"]["category_title"],
                row["intervention"]["label"],
                row["comparator"]["label"],
                row["intervention"]["printed"]["n"],
                row["intervention"]["printed"]["value"],
                row["comparator"]["printed"]["n"],
                row["comparator"]["printed"]["value"],
            ],
            ensure_ascii=False,
        )
        if key in seen_keys:
            err(f"{path}: doppelte Zeile (Studie/Outcome/Arm/Werte)")
        seen_keys.add(key)

        raw_path = DIRS["ctgov_raw"] / f"{nct}.json.gz"
        if not raw_path.exists():
            err(f"{path}: Registry-Rohdatei fehlt: {raw_path.name}")
            continue
        record = read_gz_json(raw_path)
        digest = sha256_bytes(gzip.decompress(raw_path.read_bytes()))
        if digest != row["source"]["record_sha256"]:
            err(f"{path}: Registry-SHA256 stimmt nicht")
        try:
            om = record["resultsSection"]["outcomeMeasuresModule"]["outcomeMeasures"][
                row["source"]["outcome_index"]
            ]
            cls = om["classes"][row["source"]["class_index"]]
            cat = cls["categories"][row["source"]["category_index"]]
            measurements = {m["groupId"]: m for m in cat["measurements"]}
            denom = om["denoms"][row["source"]["denom_index"]]
            counts = {c["groupId"]: c["value"] for c in denom["counts"]}
            groups = {g["id"]: g for g in om["groups"]}
            arm_groups = {
                a.get("label"): a
                for a in record["protocolSection"]["armsInterventionsModule"]["armGroups"]
            }
        except Exception as exc:  # noqa: BLE001
            err(f"{path}: Registry-Zeiger nicht aufloesbar: {exc}")
            continue
        for side in ("intervention", "comparator"):
            arm = row[side]
            gid = row["source"]["group_ids"][side]
            ms = measurements.get(gid)
            if ms is None:
                err(f"{path}.{side}: groupId {gid} fehlt")
                continue
            if counts.get(gid) is None:
                err(f"{path}.{side}: N fehlt")
            elif str(counts[gid]) != arm["printed"]["n"]:
                err(f"{path}.{side}: N {arm['printed']['n']!r} != Registry {counts[gid]!r}")
            if ms.get("value") != arm["printed"]["value"]:
                err(f"{path}.{side}: value {arm['printed']['value']!r} != Registry {ms.get('value')!r}")
            if arm["sd"] is not None and ms.get("spread") != arm["printed"]["sd"]:
                err(f"{path}.{side}: sd {arm['printed']['sd']!r} != Registry {ms.get('spread')!r}")
            if arm["events"] is not None and ms.get("value") != arm["printed"]["events"]:
                err(f"{path}.{side}: events {arm['printed']['events']!r} != Registry {ms.get('value')!r}")
            gtitle = groups.get(gid, {}).get("title")
            if (gtitle or "").strip() != arm["label"]:
                err(f"{path}.{side}: Label {arm['label']!r} != Registry {gtitle!r}")
            ag = arm_groups.get(arm["arm_label"])
            if ag is None:
                err(f"{path}.{side}: Armgruppe {arm['arm_label']!r} fehlt")
            elif (ag.get("type") or "") != arm["arm_type"]:
                err(f"{path}.{side}: Armtyp {arm['arm_type']!r} != Registry {ag.get('type')!r}")

        # Publikation
        loc = row["publication_location"]
        pmcid = row["identification"]["pmcid"]
        man = manifest.get(pmcid)
        if not man:
            err(f"{path}: PMCID {pmcid} nicht im Manifest")
            continue
        if man.get("license_class") != row["identification"]["license_class"]:
            err(f"{path}: Lizenzklasse != Manifest")
        xml_path = DIRS["pmc"] / f"{pmcid}.xml.gz"
        if not xml_path.exists():
            err(f"{path}: PMC-XML fehlt")
            continue
        xml = gzip.decompress(xml_path.read_bytes())
        if sha256_bytes(xml) != man.get("sha256_uncompressed"):
            err(f"{path}: PMC-SHA256 stimmt nicht")
        if man.get("sha256_uncompressed") != row["identification"].get("xml_sha256"):
            err(f"{path}: Identifikations-SHA256 != Manifest")
        jats = parse_jats(xml)
        if loc["tier"] in ("table_row_bound", "table_row", "table_arm_rows", "table_row_values_only"):
            ti = loc["table_index"]
            ri = loc["row_index"]
            if ti is None or ri is None or ti >= len(jats["tables"]):
                err(f"{path}: Tabellenzeiger ungueltig")
                continue
            table = jats["tables"][ti]
            if ri >= len(table["rows"]):
                err(f"{path}: Zeilenzeiger ungueltig")
                continue
            row_tokens = table["rows"][ri]["tokens"]
            second = loc.get("second_row_index")
            if second is not None:
                if second >= len(table["rows"]):
                    err(f"{path}: zweiter Zeilenzeiger ungueltig")
                    continue
                row_tokens = row_tokens + table["rows"][second]["tokens"]
            label_cols = label_columns(table)
            cited = table["rows"][ri]
            if len(cited.get("cell_tokens", [])) > 2 and re.search(
                r"[A-Za-z]", cited.get("text", "").split("|")[0]
            ):
                label_cols.add(0)
            for side in ("intervention", "comparator"):
                arm = row[side]
                for key in ("value", "mean", "sd", "spread", "ci_lower", "ci_upper"):
                    if arm[key] is None:
                        continue
                    allow_zero = decimals_of(arm["printed"][key]) == 0
                    if not find_token(row_tokens, dec(arm[key]), False, allow_zero):
                        err(f"{path}: {side}.{key} {arm[key]} nicht in der zitierten Zeile")
                if row["outcome"]["type"] == "binary" and arm["events"] is not None:
                    if not find_token(row_tokens, dec(arm["events"]), True, True):
                        err(f"{path}: {side}.events nicht in der zitierten Zeile")
                if loc["n_in_table"]:
                    table_tokens = [tok for r in table["rows"] for tok in r["tokens"]]
                    if not find_token(table_tokens, dec(arm["n"]), True, True):
                        err(f"{path}: {side}.n nicht in der Tabelle")
                for cell in loc["cells"][side]:
                    if cell["column"] in label_cols:
                        err(f"{path}: {side} bindet an Label-Spalte {cell['column']}")
                    cell_tokens = number_tokens(cell["text"])
                    expected = [
                        value
                        for value in (
                            arm["value"],
                            arm["mean"],
                            arm["sd"],
                            arm["events"],
                            arm["spread"],
                            arm["ci_lower"],
                            arm["ci_upper"],
                        )
                        if value is not None
                    ]
                    if not any(
                        find_token(cell_tokens, dec(value), False, True)
                        for value in expected
                    ):
                        err(f"{path}: {side} Zelltext ohne Armwert")
            if loc["columns"]:
                row_cols = table["rows"][ri]["cols"]
                if any(c not in row_cols and c not in range(min(row_cols), max(row_cols) + 1) for c in loc["columns"]):
                    warn(f"{path}: Spaltenzeiger ausserhalb der Zeile")
        elif loc["tier"] == "text_values_only":
            if loc["table_index"] is not None:
                err(f"{path}: Text-Evidenz mit Tabellenzeiger")
        else:
            err(f"{path}: unbekannte Evidenzstufe {loc['tier']!r}")

        if row["dataset"] == "values_only":
            expected_status = "unbound"
        else:
            expected_status = (
                "text_verified"
                if loc["tier"] == "text_values_only"
                else "table_verified"
            )
        if row["verification"]["status"] != expected_status:
            err(f"{path}: Verifikationsstatus != Evidenzstufe")

        if row["dataset"] != "values_only" and not loc["timepoint_ok"]:
            err(f"{path}: Zeitpunkt nicht in Zeile oder Caption belegt")

        # Publikationszellen: je Arm genau eine Spalte, Werte in den Zellen.
        if row["dataset"] != "values_only" and loc["tier"] in (
            "table_row_bound",
            "table_row",
            "table_row_values_only",
        ):
            cell_cols = []
            arm_cols: dict[str, set[int]] = {}
            for side in ("intervention", "comparator"):
                cells = loc["cells"][side]
                if not cells:
                    err(f"{path}: {side} ohne Publikationszelle")
                    continue
                cols = {c["column"] for c in cells}
                if not 1 <= len(cols) <= 2:
                    err(f"{path}: {side} ueber {len(cols)} Datenspalten")
                arm_cols[side] = cols
                cell_cols.extend(cols)
            if len(set(cell_cols)) < 2:
                err(f"{path}: Arme teilen sich eine Datenspalte")
            if arm_cols.get("intervention", set()) & arm_cols.get("comparator", set()):
                err(f"{path}: Arme teilen sich eine Spalte")
            if set(cell_cols) != set(loc["columns"]):
                err(f"{path}: Zellspalten {sorted(set(cell_cols))} != columns {loc['columns']}")

        if row["dataset"] != "values_only" and loc["tier"] == "text_values_only":
            if not loc.get("text_excerpt"):
                err(f"{path}: Text-Evidenz ohne Textausschnitt")

        if row["dataset"] == "clean_gold":
            if loc["tier"] not in ("table_row_bound", "table_row", "table_arm_rows"):
                err(f"{path}: Clean Gold mit Evidenz {loc['tier']}")
            if row["outcome"]["assessment"] != "endpoint":
                err(f"{path}: Clean Gold ohne Endpunkt")
            if "subgruppe" in row["challenge_tags"]:
                err(f"{path}: Clean Gold mit Subgruppe")
            if not (loc["labels_in_pub"] or loc["labels_in_table"]):
                err(f"{path}: Clean Gold ohne Armidentitaet")
            if not (loc["n_in_pub"] or loc["n_in_table"]):
                err(f"{path}: Clean Gold ohne N in der Publikation")
            if not loc["outcome_anchor"]:
                err(f"{path}: Clean Gold ohne Outcome-Anker")
            if not loc["timepoint_ok"]:
                err(f"{path}: Clean Gold ohne Zeitpunktbeleg")
            if "multi_arm" in row["challenge_tags"]:
                err(f"{path}: Clean Gold mit mehr als zwei Armen")
            if loc["tier"] != "table_arm_rows" and len(set(loc["columns"])) not in (2, 4):
                err(f"{path}: Clean Gold ohne getrennte Datenspalten")
            if row["outcome"]["type"] == "binary" and not loc["n_in_table"]:
                err(f"{path}: Clean Gold binaer ohne N in der Tabelle")
            if row["outcome"]["type"] == "continuous":
                if not row["outcome"]["unit_original"]:
                    err(f"{path}: Clean Gold kontinuierlich ohne Einheit")
                if row["intervention"]["spread_type"] != "sd":
                    err(f"{path}: Clean Gold ohne SD")

    # Studienrecords
    for name, folder in datasets.items():
        study_file = "values_only_studies.jsonl" if name == "values_only" else "studies.jsonl"
        studies = list(read_jsonl(folder / study_file))
        for i, study in enumerate(studies):
            path = f"{name}.studies[{i}]"
            validate_schema(study, schema_study, schema_study, path)
            nct = study.get("study_id")
            expected = by_study.get(
                nct, {"clean_gold": 0, "challenge_set": 0, "values_only": 0}
            )
            if study["rows"]["clean_gold"] != expected["clean_gold"]:
                err(f"{path}: clean_rows {study['rows']['clean_gold']} != {expected['clean_gold']}")
            if study["rows"]["challenge_set"] != expected["challenge_set"]:
                err(f"{path}: challenge_rows {study['rows']['challenge_set']} != {expected['challenge_set']}")
            if study["rows"].get("values_only", 0) != expected["values_only"]:
                err(f"{path}: values_only_rows != {expected['values_only']}")
            if name == "clean_gold" and expected["clean_gold"] == 0:
                err(f"{path}: Studie ohne Clean-Zeilen in Clean-Gold-Liste")
            if name == "challenge_set" and expected["challenge_set"] == 0:
                err(f"{path}: Studie ohne Challenge-Zeilen in Challenge-Liste")
            if name == "values_only" and expected["values_only"] == 0:
                err(f"{path}: Studie ohne Values-only-Zeilen")
            raw = DIRS["ctgov_raw"] / f"{nct}.json.gz"
            if raw.exists():
                if sha256_bytes(gzip.decompress(raw.read_bytes())) != study["registry"]["record_sha256"]:
                    err(f"{path}: Registry-SHA256 != Rohdatei")

    # Splits
    split_path = DIRS["splits"] / "splits.json"
    if split_path.exists():
        splits = read_json(split_path)
        assignment = splits.get("assignments", {})
        studies_all = {
            row["study_id"] for row in all_rows if row["dataset"] != "values_only"
        }
        if set(assignment) != studies_all:
            err("Splits: Studienmenge != Datensatzstudien")
        for split in ("train", "dev", "test"):
            ids = splits.get("studies", {}).get(split, [])
            if len(ids) != len(set(ids)):
                err(f"Splits: doppelte Studien in {split}")
    else:
        warn("Splits noch nicht erzeugt")

    summary = {
        "rows": len(all_rows),
        "clean_rows": sum(1 for r in all_rows if r["dataset"] == "clean_gold"),
        "challenge_rows": sum(1 for r in all_rows if r["dataset"] == "challenge_set"),
        "studies": len(by_study),
        "clean_studies": len({r["study_id"] for r in all_rows if r["dataset"] == "clean_gold"}),
        "challenge_studies": len({r["study_id"] for r in all_rows if r["dataset"] == "challenge_set"}),
        "gold_studies": len(
            {
                r["study_id"]
                for r in all_rows
                if r["dataset"] in ("clean_gold", "challenge_set")
            }
        ),
        "values_only_rows": sum(1 for r in all_rows if r["dataset"] == "values_only"),
        "values_only_studies": len({r["study_id"] for r in all_rows if r["dataset"] == "values_only"}),
        "schema_checks": CHECKS,
        "errors": len(ERRORS),
        "warnings": len(WARNINGS),
        "error_examples": ERRORS[:40],
        "warning_examples": WARNINGS[:20],
    }
    write_json(DIRS["audits"] / "validierung.json", summary)
    lines = [
        "# Validierung",
        "",
        f"- Gold-Zeilen: {summary['clean_rows'] + summary['challenge_rows']} "
        f"(Clean {summary['clean_rows']}, Challenge {summary['challenge_rows']})",
        f"- Values-only-Zeilen: {summary['values_only_rows']} (nicht Gold)",
        f"- Studien mit Zeilen: {summary['studies']} "
        f"(Gold {summary['gold_studies']}, "
        f"Values-only {summary['values_only_studies']})",
        f"- Schema-Pruefungen: {summary['schema_checks']}",
        f"- Fehler: {summary['errors']}",
        f"- Warnungen: {summary['warnings']}",
        "",
        "## Fehler",
        "",
    ]
    lines.extend(f"- {message}" for message in ERRORS[:100]) if ERRORS else lines.append("- keine")
    lines.extend(["", "## Warnungen", ""])
    lines.extend(f"- {message}" for message in WARNINGS[:50]) if WARNINGS else lines.append("- keine")
    (DIRS["audits"] / "validierung.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0 if not ERRORS else 1


if __name__ == "__main__":
    raise SystemExit(main())
