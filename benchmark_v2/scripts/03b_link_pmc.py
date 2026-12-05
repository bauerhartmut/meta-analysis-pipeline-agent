"""Schritt 3b: Weitere PMC-Publikationen ueber die NCT-ID finden.

Die Registry-Referenzen sind unvollstaendig. PMC indexiert den Volltext, daher
findet eine Suche nach der NCT-ID auch Artikel, die die Studie nur im Text
nennen. Jeder Treffer wird mit Query, Rang und Abrufzeit protokolliert; die
Rolle wird anschliessend heuristisch aus dem Titel bestimmt. Die Heuristik
entscheidet nur ueber die Dokumentation, nie ueber Gold: `04` bewertet jede
geladene Publikation mit denselben Bindungsregeln.

Aufruf:
  03b_link_pmc.py --search [--limit N] [--resume]
  03b_link_pmc.py --classify
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import time
from collections import Counter

from common import (
    DIRS,
    NCBI_TOOL,
    ensure_dirs,
    http_get,
    now_utc,
    progress,
    read_jsonl,
    session,
    write_json,
    write_jsonl,
)
from jats import parse_jats

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
LINKER = DIRS["pmc"].parent / "linker.jsonl"
PUBLIKATIONEN = DIRS["pmc"].parent / "linker_publikationen.jsonl"
SUMMARY = DIRS["pmc"].parent / "linker_summary.json"


def nct_ids() -> list[str]:
    return sorted(p.name.split(".")[0] for p in DIRS["ctgov_cache"].glob("NCT*.json.gz"))


def search(limit: int, resume: bool) -> int:
    ensure_dirs()
    ids = nct_ids()
    if limit:
        ids = ids[:limit]
    done: set[str] = set()
    if resume and LINKER.exists():
        done = {row["nct_id"] for row in read_jsonl(LINKER)}
    todo = [nct for nct in ids if nct not in done]
    progress(f"NCT-IDs={len(ids)} bereits_verlinkt={len(done)} offen={len(todo)}")

    s = session()
    retrieved_at = now_utc()
    found = 0
    started = time.time()
    for i, nct in enumerate(todo, 1):
        r = http_get(
            s,
            ESEARCH,
            {
                "db": "pmc",
                "term": f"{nct}[All Fields]",
                "retmax": 50,
                "retmode": "json",
                "tool": NCBI_TOOL,
            },
            timeout=60,
        )
        result = r.json().get("esearchresult", {})
        pmcids = [f"PMC{pid}" for pid in result.get("idlist", [])]
        for rank, pmcid in enumerate(pmcids, 1):
            row = {
                "nct_id": nct,
                "pmcid": pmcid,
                "source": "pmc_esearch_nct_id",
                "query": f"{nct}[All Fields]",
                "rank": rank,
                "retrieved_at": retrieved_at,
                "query_url": r.url,
                "http_status": r.status_code,
            }
            with LINKER.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            found += 1
        if i % 25 == 0 or i == len(todo):
            progress(
                f"  {i}/{len(todo)} NCTs, Treffer={found}, "
                f"{time.time() - started:.0f}s"
            )

    rows = list(read_jsonl(LINKER))
    write_json(
        SUMMARY,
        {
            "stage": "search",
            "finished_at": now_utc(),
            "ncts_checked": len(ids),
            "ncts_with_hits": len({r["nct_id"] for r in rows}),
            "link_rows": len(rows),
            "unique_pmcids": len({r["pmcid"] for r in rows}),
            "seconds": round(time.time() - started, 1),
        },
    )
    progress(f"Linker-Suche fertig: {len(rows)} Zeilen, {len({r['pmcid'] for r in rows})} PMCIDs")
    return 0


def role_of(title: str, sections: list[str] | None = None) -> str:
    text = re.sub(r"\s+", " ", title.lower())
    if re.search(r"\b(protocol|study design|design and rationale|rationale and design)\b", text):
        return "protokoll"
    if re.search(
        r"\b(systematic review|meta-analysis|meta analysis|scoping review|literature review|review|overview)\b",
        text,
    ):
        return "review"
    if re.search(
        r"\b(subgroup|sub-group|post hoc|post-hoc|secondary analysis|exploratory|pooled analysis)\b",
        text,
    ) or any("pooled analysis" in section.lower() for section in sections or []):
        return "sekundaeranalyse"
    if re.search(
        r"\b(follow-up|follow up|extension|long-term|long term|final results)\b", text
    ):
        return "folgepublikation"
    section_text = " ".join(sections or []).lower()
    if section_text and not re.search(r"result|finding|method|outcome", section_text):
        return "review"
    return "primaerpublikation_vermutet"


def classify() -> int:
    manifest = {
        row["pmcid"]: row
        for row in read_jsonl(DIRS["pmc"].parent / "abruf_manifest.jsonl")
    }
    links = list(read_jsonl(LINKER))
    rows: list[dict] = []
    for link in links:
        pmcid = link["pmcid"]
        mrow = manifest.get(pmcid, {})
        path = DIRS["pmc"] / f"{pmcid}.xml.gz"
        title = ""
        journal = mrow.get("journal", "")
        year = ""
        sections: list[str] = []
        n_supplements = 0
        n_figures = 0
        if path.exists():
            try:
                jats = parse_jats(gzip.decompress(path.read_bytes()))
                title = jats.get("title", "")
                journal = jats.get("journal", "") or journal
                year = jats.get("year", "")
                sections = jats.get("section_titles", [])
                n_supplements = len(jats.get("supplements", []))
                n_figures = jats.get("n_figures", 0)
            except Exception:  # noqa: BLE001
                pass
        rows.append(
            {
                **link,
                "title": title,
                "journal": journal,
                "year": year,
                "role": role_of(title, sections) if title else "unklar",
                "has_fulltext": bool(mrow.get("has_body")),
                "n_tables": mrow.get("n_tables", 0),
                "license_class": mrow.get("license_class", "unbekannt"),
                "n_supplements": n_supplements,
                "n_figures": n_figures,
            }
        )
    write_jsonl(PUBLIKATIONEN, rows)
    roles = Counter(r["role"] for r in rows)
    licenses = Counter(r["license_class"] for r in rows)
    summary = {
        "stage": "classify",
        "finished_at": now_utc(),
        "publications_total": len(rows),
        "unique_pmcids": len({r["pmcid"] for r in rows}),
        "with_fulltext": sum(1 for r in rows if r["has_fulltext"]),
        "with_tables": sum(1 for r in rows if r["n_tables"] > 0),
        "with_supplements": sum(1 for r in rows if r["n_supplements"] > 0),
        "with_figures": sum(1 for r in rows if r["n_figures"] > 0),
        "roles": dict(roles),
        "licenses": dict(licenses),
        "studies_with_link": len({r["nct_id"] for r in rows}),
    }
    write_json(SUMMARY, summary)
    progress(json.dumps(summary, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--search", action="store_true")
    ap.add_argument("--classify", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args()
    if args.search:
        return search(args.limit, args.resume)
    if args.classify:
        return classify()
    ap.error("--search oder --classify angeben")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
