"""Schritt 1: Kandidaten aus ClinicalTrials.gov ziehen und mit PMC verknuepfen.

Filter: interventionell, randomisiert, abgeschlossen, Ergebnisse hinterlegt,
Phase 2-4. Pro klinischem Bereich wird die erste Ergebnisseite (max. 100)
gespeichert. Die Auswahl ist eine Kandidatenstichprobe, keine
Haeufigkeitsschaetzung fuer das gesamte Register.
"""

from __future__ import annotations

import argparse
import time

from common import (
    CTG_BASE,
    DIRS,
    NCBI_IDCONV,
    NCBI_EMAIL,
    NCBI_TOOL,
    append_jsonl,
    ensure_dirs,
    http_get,
    now_utc,
    progress,
    session,
    sha256_bytes,
    write_gz_json,
    write_json,
    write_jsonl,
)

AREAS: list[tuple[str, str]] = [
    ("typ2_diabetes", "type 2 diabetes"),
    ("hypertonie", "hypertension"),
    ("depression", "major depressive disorder"),
    ("asthma", "asthma"),
    ("adipositas", "obesity"),
    ("rueckenschmerz", "chronic low back pain"),
    ("knie_arthrose", "knee osteoarthritis"),
    ("migraene", "migraine"),
    ("schizophrenie", "schizophrenia"),
    ("herzinsuffizienz", "heart failure"),
    ("copd", "chronic obstructive pulmonary disease"),
    ("brustkrebs", "breast cancer"),
    ("hiv", "HIV infection"),
    ("insomnie", "insomnia"),
    ("rauchstopp", "smoking cessation"),
    ("reizdarm", "irritable bowel syndrome"),
    ("rheuma", "rheumatoid arthritis"),
    ("multiple_sklerose", "multiple sclerosis"),
    ("epilepsie", "epilepsy"),
    ("ueberaktive_blase", "overactive bladder"),
]

BASE_FILTER = (
    "AREA[HasResults]true AND AREA[StudyType]INTERVENTIONAL "
    "AND AREA[DesignAllocation]RANDOMIZED AND AREA[OverallStatus]COMPLETED "
    "AND AREA[Phase](PHASE2 OR PHASE3 OR PHASE4)"
)

FIELDS = ",".join(
    [
        "NCTId",
        "BriefTitle",
        "Acronym",
        "OverallStatus",
        "HasResults",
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--page-size", type=int, default=100)
    ap.add_argument("--skip-link", action="store_true", help="nur Registry-Seiten laden")
    args = ap.parse_args()

    ensure_dirs()
    s = session()
    retrieved_at = now_utc()
    manifest_path = DIRS["ctgov_search"].parent / "abruf_manifest.jsonl"
    if manifest_path.exists():
        manifest_path.unlink()

    version = http_get(s, f"{CTG_BASE}/version", timeout=60).json()
    write_json(DIRS["ctgov_search"].parent / "version.json", version)
    progress(f"Registry-Datenstand: {version.get('dataTimestamp')} (API {version.get('apiVersion')})")

    by_nct: dict[str, dict] = {}
    per_area: dict[str, dict] = {}

    for slug, term in AREAS:
        url = f"{CTG_BASE}/studies"
        params = {
            "filter.advanced": BASE_FILTER,
            "query.cond": term,
            "pageSize": str(args.page_size),
            "countTotal": "true",
            "fields": FIELDS,
        }
        t0 = time.time()
        r = http_get(s, url, params, timeout=180)
        raw = r.content
        payload = r.json()
        path = DIRS["ctgov_search"] / f"{slug}.json.gz"
        digest = write_gz_json(path, payload)
        studies = payload.get("studies", [])
        append_jsonl(
            manifest_path,
            {
                "kind": "ctgov_search",
                "area": slug,
                "term": term,
                "url": r.url,
                "retrieved_at": retrieved_at,
                "sha256_uncompressed": digest,
                "http_status": r.status_code,
                "total_count": payload.get("totalCount"),
                "returned": len(studies),
                "seconds": round(time.time() - t0, 2),
            },
        )
        per_area[slug] = {
            "term": term,
            "total_count": payload.get("totalCount"),
            "returned": len(studies),
            "new": 0,
            "with_pmid": 0,
            "with_pmcid": 0,
        }
        for st in studies:
            ps = st.get("protocolSection", {})
            nct = ps.get("identificationModule", {}).get("nctId")
            if not nct:
                continue
            if nct in by_nct:
                by_nct[nct]["areas"].append(slug)
                continue
            refs = []
            for ref in ps.get("referencesModule", {}).get("references", []):
                refs.append(
                    {
                        "type": ref.get("type"),
                        "pmid": ref.get("pmid"),
                        "citation": ref.get("citation"),
                    }
                )
            by_nct[nct] = {
                "nct_id": nct,
                "brief_title": ps.get("identificationModule", {}).get("briefTitle"),
                "acronym": ps.get("identificationModule", {}).get("acronym"),
                "status": ps.get("statusModule", {}).get("overallStatus"),
                "phase": ps.get("designModule", {}).get("phases"),
                "enrollment": ps.get("designModule", {}).get("enrollmentInfo", {}).get("count"),
                "sponsor": ps.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name"),
                "conditions": ps.get("conditionsModule", {}).get("conditions", []),
                "interventions": [
                    i.get("name")
                    for i in ps.get("armsInterventionsModule", {}).get("interventions", [])
                ],
                "areas": [slug],
                "refs": refs,
                "search": {"area": slug, "sha256": digest, "retrieved_at": retrieved_at},
            }
            per_area[slug]["new"] += 1
        progress(
            f"{slug}: total={payload.get('totalCount')} geladen={len(studies)} "
            f"neu={per_area[slug]['new']} ({time.time() - t0:.1f}s)"
        )

    # Nur Publikationen, die die Autoren selbst als abgeleitete Referenz fuehren.
    for cand in by_nct.values():
        cand["pmids"] = []
        for ref in cand["refs"]:
            if ref.get("type") == "DERIVED" and ref.get("pmid"):
                if ref["pmid"] not in cand["pmids"]:
                    cand["pmids"].append(ref["pmid"])
        cand["status"] = "kein_pmid" if not cand["pmids"] else "pmid"

    progress(f"Kandidaten dedupliziert: {len(by_nct)}")

    if args.skip_link:
        write_jsonl(DIRS["candidates"] / "kandidaten.jsonl", sorted(by_nct.values(), key=lambda c: c["nct_id"]))
        write_json(
            DIRS["candidates"] / "trichter.json",
            {"retrieved_at": retrieved_at, "registry": version, "areas": per_area, "total": len(by_nct)},
        )
        return 0

    all_pmids = sorted({p for c in by_nct.values() for p in c["pmids"]})
    progress(f"PubMed-IDs fuer PMC-Abgleich: {len(all_pmids)}")
    id_to_pmcid: dict[str, str] = {}
    idconv_requests = 0
    for start in range(0, len(all_pmids), 100):
        batch = all_pmids[start : start + 100]
        r = http_get(
            s,
            NCBI_IDCONV,
            {
                "ids": ",".join(batch),
                "format": "json",
                "tool": NCBI_TOOL,
                "email": NCBI_EMAIL,
            },
            timeout=90,
        )
        idconv_requests += 1
        payload = r.json()
        if payload.get("status") != "ok":
            raise RuntimeError(f"ID-Konverter-Status: {payload.get('status')}")
        for rec in payload.get("records", []):
            pmid = str(rec.get("pmid") or "")
            pmcid = rec.get("pmcid")
            if pmid and pmcid:
                id_to_pmcid[pmid] = pmcid
        progress(f"  ID-Konverter {start + len(batch)}/{len(all_pmids)}: {len(id_to_pmcid)} mit PMC-ID")

    for cand in by_nct.values():
        for ref in cand["refs"]:
            if ref.get("pmid"):
                ref["pmcid"] = id_to_pmcid.get(ref["pmid"])
        cand["pmcid"] = next((r["pmcid"] for r in cand["refs"] if r.get("pmcid")), None)
        if cand["pmids"]:
            cand["status"] = "pmcid" if cand["pmcid"] else "kein_pmcid"

    for slug in per_area:
        pass
    for cand in by_nct.values():
        area = cand["search"]["area"]
        if cand.get("pmids"):
            per_area[area]["with_pmid"] += 1
        if cand.get("pmcid"):
            per_area[area]["with_pmcid"] += 1

    candidates = sorted(by_nct.values(), key=lambda c: c["nct_id"])
    write_jsonl(DIRS["candidates"] / "kandidaten.jsonl", candidates)
    funnel = {
        "retrieved_at": retrieved_at,
        "registry": version,
        "filter": BASE_FILTER,
        "fields": FIELDS,
        "page_size": args.page_size,
        "areas": per_area,
        "total_unique_studies": len(candidates),
        "with_derived_pmid": sum(1 for c in candidates if c.get("pmids")),
        "with_pmcid": sum(1 for c in candidates if c.get("pmcid")),
        "idconv_requests": idconv_requests,
        "pmids_checked": len(all_pmids),
        "pmids_with_pmcid": len(id_to_pmcid),
    }
    write_json(DIRS["candidates"] / "trichter.json", funnel)
    progress(
        f"Fertig: {funnel['total_unique_studies']} Studien, "
        f"{funnel['with_derived_pmid']} mit PMID, {funnel['with_pmcid']} mit PMC-ID"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
