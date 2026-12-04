"""Probe: Feldpfade der ClinicalTrials.gov API v2 und Europe-PMC-Verknuepfung.

Read-only Diagnose. Schreibt nichts in das Projekt.
"""

from __future__ import annotations

import json
import sys

import requests

CTG = "https://clinicaltrials.gov/api/v2/studies"
EPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"

FIELDS = ",".join(
    [
        "NCTId",
        "BriefTitle",
        "HasResults",
        "StudyType",
        "DesignAllocation",
        "Phase",
        "EnrollmentCount",
        "Condition",
        "InterventionName",
        "LeadSponsorName",
        "StartDate",
        "CompletionDate",
        "ResultsFirstPostDate",
        "LastUpdatePostDate",
        "ReferencePMID",
        "ReferenceType",
        "ReferenceCitation",
    ]
)


def main() -> int:
    s = requests.Session()
    s.headers["User-Agent"] = "benchmark-v2-source-audit/0.1 (research; contact: local)"

    params = {
        "filter.advanced": (
            "AREA[HasResults]true AND AREA[StudyType]INTERVENTIONAL "
            "AND AREA[DesignAllocation]RANDOMIZED AND AREA[OverallStatus]COMPLETED"
        ),
        "query.cond": "type 2 diabetes",
        "pageSize": "5",
        "countTotal": "true",
        "fields": FIELDS,
    }
    r = s.get(CTG, params=params, timeout=60)
    print("search status", r.status_code)
    r.raise_for_status()
    d = r.json()
    print("totalCount", d.get("totalCount"), "returned", len(d.get("studies", [])))
    print("top keys", sorted(d.keys()))
    first = d["studies"][0]
    print("study keys", sorted(first.keys()))
    print("protocol keys", sorted(first.get("protocolSection", {}).keys()))
    print(json.dumps(first, indent=1, ensure_ascii=False)[:2500])

    nct = first["protocolSection"]["identificationModule"]["nctId"]
    full = s.get(f"{CTG}/{nct}", timeout=60)
    print("\nfull status", full.status_code, "bytes", len(full.content))
    full.raise_for_status()
    fs = full.json()
    print("full top keys", sorted(fs.keys()))
    rs = fs.get("resultsSection", {})
    print("results keys", sorted(rs.keys()))
    oms = rs.get("outcomeMeasuresModule", {}).get("outcomeMeasures", [])
    print("outcome measures", len(oms))
    for om in oms[:2]:
        print(" OM keys", sorted(om.keys()))
        print(
            " ",
            om.get("type"),
            "|",
            om.get("paramType"),
            "|",
            om.get("dispersionType"),
            "|",
            om.get("unitOfMeasure"),
            "|",
            (om.get("title") or "")[:70],
        )
        print("  groups", json.dumps(om.get("groups"), ensure_ascii=False)[:300])
        print("  denoms", json.dumps(om.get("denoms"), ensure_ascii=False)[:300])
        print("  classes", json.dumps(om.get("classes"), ensure_ascii=False)[:600])

    refs = fs["protocolSection"].get("referencesModule", {}).get("references", [])
    print("references", len(refs))
    for ref in refs:
        print("  ", {k: ref.get(k) for k in ("type", "pmid", "pmcid", "citation")})

    pmids = [ref.get("pmid") for ref in refs if ref.get("pmid")]
    if pmids:
        q = f"EXT_ID:{pmids[0]} AND SRC:MED"
        e = s.get(
            EPMC,
            params={"query": q, "format": "json", "resultType": "core", "pageSize": "1"},
            timeout=60,
        )
        print("\nEPMC status", e.status_code)
        e.raise_for_status()
        ed = e.json()
        hits = ed.get("resultList", {}).get("result", [])
        if hits:
            h = hits[0]
            keep = {
                k: h.get(k)
                for k in (
                    "id",
                    "pmid",
                    "pmcid",
                    "doi",
                    "title",
                    "isOpenAccess",
                    "inEPMC",
                    "hasPDF",
                    "license",
                    "pubYear",
                    "journalTitle",
                )
            }
            print("EPMC core", json.dumps(keep, indent=1, ensure_ascii=False)[:1200])
        else:
            print("EPMC no hit")
    return 0


if __name__ == "__main__":
    sys.exit(main())
