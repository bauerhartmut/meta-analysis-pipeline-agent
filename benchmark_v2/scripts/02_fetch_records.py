"""Schritt 2: Vollstaendige Registry-Records fuer verknuepfte Kandidaten laden.

Die Records landen im lokalen Cache. In das Repo kommen nur die Records, die
spaeter tatsaechlich Goldzeilen tragen (Kopie durch 04_build_gold.py); der
Manifest haelt URL, Abrufzeit und SHA-256 jedes abgerufenen Records fest.
"""

from __future__ import annotations

import argparse
import time

from common import (
    CTG_BASE,
    DIRS,
    append_jsonl,
    ensure_dirs,
    http_get,
    now_utc,
    progress,
    read_jsonl,
    session,
    write_gz_json,
    write_json,
)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--neu", action="store_true", help="Cache ignorieren und neu laden")
    ap.add_argument("--limit", type=int, default=0, help="maximale Anzahl Records (0 = alle)")
    args = ap.parse_args()

    ensure_dirs()
    candidates = [c for c in read_jsonl(DIRS["candidates"] / "kandidaten.jsonl") if c.get("pmcid")]
    if args.limit:
        candidates = candidates[: args.limit]
    progress(f"Records zu laden: {len(candidates)}")

    s = session()
    manifest_path = DIRS["ctgov_cache"].parent / "record_manifest.jsonl"
    if args.neu and manifest_path.exists():
        manifest_path.unlink()
    done = {row["nct_id"] for row in read_jsonl(manifest_path)} if manifest_path.exists() else set()

    fetched = 0
    skipped = 0
    failed: list[str] = []
    t_start = time.time()
    for i, cand in enumerate(candidates, 1):
        nct = cand["nct_id"]
        path = DIRS["ctgov_cache"] / f"{nct}.json.gz"
        if not args.neu and nct in done and path.exists():
            skipped += 1
            continue
        url = f"{CTG_BASE}/studies/{nct}"
        t0 = time.time()
        try:
            r = http_get(s, url, timeout=180)
            payload = r.json()
            digest = write_gz_json(path, payload)
        except Exception as exc:  # noqa: BLE001
            failed.append(nct)
            progress(f"  FEHLER {nct}: {exc}")
            continue
        append_jsonl(
            manifest_path,
            {
                "kind": "ctgov_record",
                "nct_id": nct,
                "url": r.url,
                "retrieved_at": now_utc(),
                "sha256_uncompressed": digest,
                "bytes_uncompressed": len(r.content),
                "http_status": r.status_code,
                "seconds": round(time.time() - t0, 2),
            },
        )
        fetched += 1
        if i % 50 == 0:
            progress(f"  {i}/{len(candidates)} geladen={fetched} uebersprungen={skipped}")

    summary = {
        "finished_at": now_utc(),
        "requested": len(candidates),
        "fetched": fetched,
        "skipped_cached": skipped,
        "failed": failed,
        "seconds": round(time.time() - t_start, 1),
    }
    write_json(DIRS["ctgov_cache"].parent / "record_abruf.json", summary)
    progress(
        f"Fertig: geladen={fetched}, aus Cache={skipped}, Fehler={len(failed)}, "
        f"{summary['seconds']}s"
    )
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
