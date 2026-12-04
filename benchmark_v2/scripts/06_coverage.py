"""Schritt 6: Abdeckungsmatrix des Datensatzes.

Zaehlt Studien und Zeilen je Schwierigkeitskategorie. Die Kategorien folgen
dem Abdeckungskatalog des Auftrags. Status: fehlend (0), unterrepraesentiert
(<5 Studien), abgedeckt (>=5 Studien).
"""

from __future__ import annotations

import gzip
from collections import Counter, defaultdict

from common import DIRS, read_jsonl, write_json
from jats import parse_jats


def status(count: int) -> str:
    if count == 0:
        return "fehlend"
    if count < 5:
        return "unterrepraesentiert"
    return "abgedeckt"


def main() -> int:
    rows = list(read_jsonl(DIRS["clean"] / "effects.jsonl")) + list(
        read_jsonl(DIRS["challenge"] / "effects.jsonl")
    )
    candidates = {c["nct_id"]: c for c in read_jsonl(DIRS["candidates"] / "kandidaten.jsonl")}
    nested_cache: dict[str, bool] = {}

    def nested(pmcid: str, table_index: int | None) -> bool:
        if table_index is None:
            return False
        key = f"{pmcid}:{table_index}"
        if key not in nested_cache:
            path = DIRS["pmc"] / f"{pmcid}.xml.gz"
            if not path.exists():
                nested_cache[key] = False
            else:
                jats = parse_jats(gzip.decompress(path.read_bytes()))
                table = jats["tables"][table_index]
                spans = any(
                    any(span > 1 for span in row.get("colspans", []))
                    for row in table["rows"][:2]
                )
                nested_cache[key] = spans
        return nested_cache[key]

    categories: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    row_counts: dict[str, Counter] = defaultdict(Counter)
    units: Counter = Counter()
    for row in rows:
        sid = row["study_id"]
        cats = {
            "effektart": row["outcome"]["type"],
            "arme": "3+" if "multi_arm" in row["challenge_tags"] else "2",
            "population": "subgruppe" if "subgruppe" in row["challenge_tags"] else "gesamt",
            "zeitpunkt": "mehrere" if "mehrere_messpunkte" in row["challenge_tags"] else "einzeln",
            "tabelle": "verschachtelt" if nested(row["identification"]["pmcid"], row["publication_location"]["table_index"]) else "einfach",
            "daten": "events" if row["outcome"]["type"] == "binary" else "mean_sd",
            "streuung": row["intervention"]["spread_type"],
            "darstellung": "text" if row["publication_location"]["tier"] == "text_values_only" else ("tabelle_label" if row["publication_location"]["labels_in_table"] else "tabelle_ohne_armlabel"),
            "komplexitaet": "crossover" if (candidates.get(sid, {}).get("phase") and False) else "parallel",
        }
        if row["outcome"]["param_type"] == "MEDIAN" or row["intervention"]["spread_type"] == "iqr":
            cats["daten"] = "median_iqr"
        if row["identification"]["license_class"] == "pmc_text_mining":
            cats["darstellung"] += "_textmining"
        for key, value in cats.items():
            categories[key][value].add(sid)
            row_counts[key][value] += 1
        units[row["outcome"]["unit_normalized"] or "(ohne)"] += 1

    # Interventionsmodell aus dem Registry nachziehen (crossover/cluster).
    import json

    for row in rows:
        raw = DIRS["ctgov_raw"] / f"{row['study_id']}.json.gz"
        if not raw.exists():
            continue
        rec = json.loads(gzip.decompress(raw.read_bytes()).decode("utf-8"))
        model = (rec.get("protocolSection", {}).get("designModule", {}).get("designInfo", {}) or {}).get("interventionModel") or ""
        if model:
            key = "crossover" if "CROSSOVER" in model.upper() else ("cluster" if "CLUSTER" in model.upper() else "parallel")
            categories["komplexitaet"][key].add(row["study_id"])
            row_counts["komplexitaet"][key] += 1

    matrix = {}
    for axis, values in categories.items():
        matrix[axis] = {
            value: {
                "studien": len(ids),
                "zeilen": row_counts[axis][value],
                "status": status(len(ids)),
            }
            for value, ids in sorted(values.items())
        }
    result = {
        "rows": len(rows),
        "studies": len({r["study_id"] for r in rows}),
        "axes": matrix,
        "units_top": units.most_common(20),
        "units_distinct": len([u for u in units if u != "(ohne)"]),
    }
    write_json(DIRS["reports"] / "abdeckung.json", result)

    lines = [
        "# Abdeckungsmatrix",
        "",
        f"Datensatz: {result['rows']} Zeilen aus {result['studies']} Studien.",
        "",
        "| Achse | Kategorie | Studien | Zeilen | Status |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for axis, values in matrix.items():
        for value, info in values.items():
            lines.append(f"| {axis} | {value} | {info['studien']} | {info['zeilen']} | {info['status']} |")
    lines += [
        "",
        "## Einheiten",
        "",
        f"Distinkte normalisierte Einheiten: {result['units_distinct']}.",
        "",
        "| Einheit | Zeilen |",
        "| --- | ---: |",
    ]
    lines += [f"| {unit} | {count} |" for unit, count in result["units_top"]]
    lines += [
        "",
        "## Grenzen der Matrix",
        "",
        "- Die Unterscheidung einfach/verschachtelt ist ein Proxy: geprueft wird, ob die",
        "  ersten beiden Zeilen der zitierten Tabelle Spalten-Spans enthalten.",
        "- Supplemente werden nicht als eigener Darstellungstyp erfasst, weil der",
        "  Datensatz nur PMC-Volltexte als Extraktionsinput nutzt.",
    ]
    (DIRS["reports"] / "abdeckung.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Abdeckung: {len(matrix)} Achsen, {result['studies']} Studien, {result['rows']} Zeilen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
