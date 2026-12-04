"""Probe 6: gebuendeltes efetch fuer mehrere PMC-IDs."""

from __future__ import annotations

import time
import json

import requests
from lxml import etree

EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def localname(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) and "}" in tag else tag


def main() -> int:
    rows = [json.loads(l) for l in open("benchmark_v2/sources/pmc/abruf_manifest.jsonl", encoding="utf-8")]
    pmcids = [r["pmcid"] for r in rows if r.get("has_body")][:8]
    print("ids", pmcids)
    t0 = time.time()
    r = requests.get(
        EFETCH,
        params={
            "db": "pmc",
            "id": ",".join(pmcids),
            "retmode": "xml",
            "tool": "benchmark_v2",
            "email": "local@example.invalid",
        },
        headers={"User-Agent": "benchmark-v2/0.1"},
        timeout=180,
    )
    print("status", r.status_code, "secs", round(time.time() - t0, 1), "bytes", len(r.content))
    root = etree.fromstring(r.content, etree.XMLParser(recover=True, resolve_entities=False, no_network=True))
    print("root", localname(root.tag))
    articles = [el for el in root.iter() if localname(el.tag) == "article"]
    print("articles", len(articles))
    for art in articles[:10]:
        ids = [
            (el.get("pub-id-type"), "".join(el.itertext()).strip())
            for el in art.iter()
            if localname(el.tag) == "article-id"
        ]
        tables = sum(1 for el in art.iter() if localname(el.tag) == "table-wrap")
        print(" ", ids[:3], "tables", tables)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
