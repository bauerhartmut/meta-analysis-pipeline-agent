"""Schritt 3: PMC-JATS-XML zu den Registry-Records laden (gebündelt).

NCBI efetch liefert bis zu 25 Artikel pro Anfrage als <pmc-articleset>.
Einzelabrufe waren mit ~12 s pro Record unbrauchbar; gebündelt sind es
~1-2 s pro 25 Artikel.

Die XML-Rohdateien bleiben lokal (Lizenz je Artikel unterschiedlich). Der
Manifest haelt PMCID, PMID, URL, Abrufzeit, SHA-256 und Lizenzklasse fest.
"""

from __future__ import annotations

import argparse
import json
import time
from lxml import etree

from common import (
    DIRS,
    NCBI_EFETCH,
    NCBI_EMAIL,
    NCBI_TOOL,
    append_jsonl,
    ensure_dirs,
    http_get,
    now_utc,
    progress,
    read_gz_json,
    read_jsonl,
    session,
    write_gz_bytes,
    write_json,
)
from jats import classify_license, parse_jats, text_of


def localname(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) and "}" in tag else tag


def tolerant_manifest(path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--neu", action="store_true")
    ap.add_argument("--batch-size", type=int, default=25)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    ensure_dirs()
    candidates = {c["nct_id"]: c for c in read_jsonl(DIRS["candidates"] / "kandidaten.jsonl")}
    records = sorted(DIRS["ctgov_cache"].glob("NCT*.json.gz"))
    if args.limit:
        records = records[: args.limit]

    # PMCID -> PMIDs (ein PMCID kann von mehreren Records referenziert werden)
    wanted: dict[str, set[str]] = {}
    per_study: dict[str, list[str]] = {}
    linker_path = DIRS["pmc"].parent / "linker.jsonl"
    linked: dict[str, list[str]] = {}
    if linker_path.exists():
        for row in read_jsonl(linker_path):
            linked.setdefault(row["nct_id"], []).append(row["pmcid"])

    for rec_path in records:
        nct = rec_path.name.split(".")[0]
        ids: list[str] = []
        record = read_gz_json(rec_path)
        refs = record.get("protocolSection", {}).get("referencesModule", {}).get("references", [])
        for ref in refs:
            if ref.get("pmcid") and ref["pmcid"] not in ids:
                ids.append(ref["pmcid"])
        for ref in candidates.get(nct, {}).get("refs", []):
            if ref.get("pmcid") and ref["pmcid"] not in ids:
                ids.append(ref["pmcid"])
        for pmcid in linked.get(nct, []):
            if pmcid not in ids:
                ids.append(pmcid)
        per_study[nct] = ids
        for pmcid in ids:
            wanted.setdefault(pmcid, set())

    manifest_path = DIRS["pmc"].parent / "abruf_manifest.jsonl"
    if args.neu and manifest_path.exists():
        manifest_path.unlink()
    manifest_by_pmcid = {row["pmcid"]: row for row in tolerant_manifest(manifest_path)}
    for row in manifest_by_pmcid.values():
        if row.get("pmid"):
            wanted.setdefault(row["pmcid"], set()).add(row["pmid"])

    missing = [
        pmcid
        for pmcid, row in manifest_by_pmcid.items()
        if not row.get("has_body") or row.get("n_tables", 0) == 0
    ]
    to_fetch = [p for p in sorted(wanted) if args.neu or p not in manifest_by_pmcid or p in missing]
    progress(
        f"Records={len(records)} PMC-IDs={len(wanted)} bereits={len(manifest_by_pmcid)} "
        f"zu laden={len(to_fetch)}"
    )

    s = session()
    retrieved_at = now_utc()
    batch_size = max(1, min(50, args.batch_size))
    returned_total = 0
    t_start = time.time()

    for start in range(0, len(to_fetch), batch_size):
        batch = to_fetch[start : start + batch_size]
        r = http_get(
            s,
            NCBI_EFETCH,
            {
                "db": "pmc",
                "id": ",".join(batch),
                "retmode": "xml",
                "tool": NCBI_TOOL,
                "email": NCBI_EMAIL,
            },
            timeout=240,
        )
        root = etree.fromstring(
            r.content,
            etree.XMLParser(recover=True, resolve_entities=False, no_network=True, huge_tree=True),
        )
        if root is None:
            progress(f"  Batch {start + 1}-{start + len(batch)}: XML nicht parsebar")
            continue
        articles = {}
        for art in root.iter():
            if localname(art.tag) != "article":
                continue
            pmcid = ""
            pmid = ""
            for el in art.iter():
                if localname(el.tag) == "article-id":
                    kind = el.get("pub-id-type")
                    if kind == "pmcid":
                        pmcid = text_of(el)
                    elif kind == "pmid":
                        pmid = text_of(el)
            if pmcid:
                articles[pmcid] = (art, pmid)
        returned_total += len(articles)
        for pmcid in batch:
            if pmcid not in articles:
                append_jsonl(
                    manifest_path,
                    {
                        "kind": "pmc_fulltext",
                        "pmcid": pmcid,
                        "pmid": "",
                        "url": r.url,
                        "retrieved_at": retrieved_at,
                        "http_status": r.status_code,
                        "status": "nicht_geliefert",
                        "has_body": False,
                        "n_tables": 0,
                        "license_class": "unknown",
                    },
                )
                manifest_by_pmcid[pmcid] = {
                    "pmcid": pmcid,
                    "has_body": False,
                    "n_tables": 0,
                    "license_class": "unknown",
                }
                continue
            art, pmid = articles[pmcid]
            content = etree.tostring(art, encoding="utf-8", xml_declaration=True)
            parsed = parse_jats(content)
            digest = write_gz_bytes(DIRS["pmc"] / f"{pmcid}.xml.gz", content)
            license_class = classify_license(parsed)
            row = {
                "kind": "pmc_fulltext",
                "pmcid": pmcid,
                "pmid": pmid,
                "url": r.url,
                "retrieved_at": retrieved_at,
                "sha256_uncompressed": digest,
                "bytes_uncompressed": len(content),
                "http_status": r.status_code,
                "status": "geliefert",
                "license_class": license_class,
                "license_text": parsed.get("license_text", "")[:300],
                "license_href": parsed.get("license_href", ""),
                "n_tables": len(parsed.get("tables", [])),
                "has_body": bool(parsed.get("paragraphs")),
                "journal": parsed.get("journal", ""),
            }
            append_jsonl(manifest_path, row)
            manifest_by_pmcid[pmcid] = row
        progress(
            f"  Batch {start + 1}-{start + len(batch)}: geliefert={len(articles)} "
            f"({time.time() - t_start:.1f}s)"
        )

    # Auswahl: erster referenzierter PMCID mit Volltext und mindestens einer Tabelle.
    auswahl: dict[str, dict] = {}
    for nct, ids in per_study.items():
        for pmcid in ids:
            row = manifest_by_pmcid.get(pmcid)
            if row and row.get("has_body") and row.get("n_tables", 0) > 0:
                auswahl[nct] = {
                    "pmcid": pmcid,
                    "pmid": row.get("pmid"),
                    "license_class": row["license_class"],
                    "n_tables": row["n_tables"],
                    "sha256_uncompressed": row.get("sha256_uncompressed"),
                    "journal": row.get("journal", ""),
                }
                break

    summary = {
        "finished_at": now_utc(),
        "records_checked": len(records),
        "pmcids_wanted": len(wanted),
        "pmcids_requested": len(to_fetch),
        "articles_returned": returned_total,
        "manifest_rows": len(manifest_by_pmcid),
        "studies_with_selected_publication": len(auswahl),
        "seconds": round(time.time() - t_start, 1),
    }
    write_json(DIRS["pmc"].parent / "abruf_summary.json", summary)
    progress(f"Fertig: {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
