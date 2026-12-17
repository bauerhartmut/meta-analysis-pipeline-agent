"""Phase 7: scientific validation layer over the finished corpus.

Everything here is deterministic over stored data - no LLM call, no fitted
threshold. It re-verifies the machine's own evidence chain (effect quotes
against the stored document text), counts what the pipeline already refuses
to pool (disputed rows) and measures the RoB coverage of the effect corpus.
The verdict is a release-gate status, stored append-only:

- BLOCKED: a hard finding - a stored quote is no longer reproducible or a
  number exists without its verbatim evidence. Such a run must not claim
  machine-validated status.
- NEEDS_REVIEW: warnings only - coverage gaps the pipeline would fill with
  more run time (e.g. sources with effects but no bias assessment yet).
- MACHINE_VALIDATED: no blocker, no warning.
- DRAFT: no verdict recorded yet.

Every entry in blockers or warnings carries a machine-readable ``rule`` and
a German ``detail`` sentence naming what was checked - never a judgement
beyond the data.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
from pathlib import Path
import sqlite3
import uuid as _uuid
from typing import Dict, List, Tuple

VERSION = "validation/1"

STATUS_DRAFT = "draft"
STATUS_NEEDS_REVIEW = "needs_review"
STATUS_BLOCKED = "blocked"
STATUS_MACHINE_VALIDATED = "machine_validated"

# Bounded work: re-reading document bodies is cheap but not free; the check
# samples the stored rows in creation order. Rows beyond the cap stay
# counted, never silently dropped. 500 covers whole real corpora (the
# exercise baseline has 129 rows) - the cap only guards future runs.
_MAX_QUOTE_VERIFICATIONS = 500


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat()


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _text_for(db, text_id: str) -> str:
    if not text_id:
        return ""
    try:
        return db.read_source_text(str(text_id)) or ""
    except Exception:
        return ""


def _verify_effect_quotes(
    db, limit: int = _MAX_QUOTE_VERIFICATIONS, live_ids=None
) -> Tuple[List[dict], List[dict], Dict[str, int]]:
    """Re-check stored effect quotes against the stored document text.

    The invariant mirrors the extractor exactly: a row's (quote, span) pair
    must be reproducible with the same verifier (locate_quote) over the
    stored document body - corruption, migration damage or a lost document
    surfaces here, not inside a pooled claim.

    The contract check rides on top: a row WITHOUT a verbatim span must
    never be poolable. Phase 8 added the quote term to POOLABLE and to
    standardize; this layer now guards the closed contract (defence in
    depth - a rollback would resurface here as a blocker).

    ``live_ids`` couples the gate to the design path: when given, only rows
    the run's target gate (Zieltor) kept are live for pooling. A row the
    Zieltor discarded (e.g. a beta row on the correlation path) cannot reach
    the pool, so a lost text body there is a warning, not a blocker. ``None``
    keeps the store-only rule.
    """
    try:
        from .extraction import locate_quote  # the same verifier
    except Exception:  # pragma: no cover - verifier plumbing broken
        locate_quote = None

    blockers: List[dict] = []
    warnings: List[dict] = []
    counts: Dict[str, int] = {"total": 0, "checked": 0, "unsupported": 0,
                              "unquoted_poolable": 0, "vision_rows": 0,
                              "vision_unverified": 0}
    try:
        counts["total"] = int(db.count_study_effects() or 0)
        rows = db.get_study_effects(limit=limit) or []
    except Exception as e:  # a broken effect store cannot pass silently
        offenders = [{
            "rule": "effect_store_unreadable", "ids": [],
            "detail": f"Effekt-Store nicht lesbar: {e}",
        }]
        return offenders, [], counts
    counts["checked"] = len(rows)
    poolable = ("COALESCE(disputed, 0) = 0 "
                "AND COALESCE(rejection_reason, '') = '' "
                "AND (se IS NOT NULL "
                "OR (ci_low IS NOT NULL AND ci_high IS NOT NULL))")
    for row in rows:
        ids = [str(row.get("id") or "")]
        is_poolable = (int(row.get("disputed") or 0) == 0
                       and not str(row.get("rejection_reason") or "")
                       and (row.get("se") is not None
                            or (row.get("ci_low") is not None
                                and row.get("ci_high") is not None)))
        if live_ids is not None and str(row.get("id") or "") not in live_ids:
            is_poolable = False
        # Sprint 30: Bildlesungen (evidence_kind == "vision_read") haben
        # keinen Textzitat-Span - der locate_quote-Check wuerde die Zeile
        # sinnlos als "unbelegt" werten. Statt dessen deterministische
        # Statusregeln: poolbar nur bei verified (dasselbe Gate wie im
        # Pooling), jede unverified-markierte poolbare Zeile ist ein Blocker.
        is_vision = (str(row.get("evidence_kind") or "").strip().lower()
                     == "vision_read")
        vstatus = str(row.get("vision_status") or "").strip().lower()
        if is_vision:
            counts["vision_rows"] += 1
            if vstatus != "verified":
                counts["vision_unverified"] += 1
                if is_poolable:
                    blockers.append({
                        "rule": "vision_poolable_without_verified",
                        "ids": ids,
                        "detail": "Eine poolbare Bildlesung (disputed=0, "
                                  "Praezision da) traegt vision_status="
                                  f"'{vstatus or "leer"}' - der "
                                  "Verbatim-Vertrag verlangt verified "
                                  "(Uebereinstimmung beider Lesungen).",
                    })
                if not vstatus:
                    warnings.append({
                        "rule": "vision_row_without_status",
                        "ids": ids,
                        "detail": "Eine Bildlesung ohne vision_status - "
                                  "nicht poolbar, solange kein Status da ist.",
                    })
            continue
        quote = str(row.get("quote") or "")
        text = _text_for(db, str(row.get("source_text_id") or ""))
        start = int(row.get("quote_start") or -1)
        end = int(row.get("quote_end") or -1)
        if start < 0 or end <= start:
            counts["unsupported"] += 1
            if is_poolable:
                counts["unquoted_poolable"] += 1
                blockers.append({
                    "rule": "poolable_effect_without_verbatim_quote",
                    "ids": ids,
                    "detail": "Eine poolbare Effektzeile (disputed=0, "
                              "Präzision vorhanden) trägt keinen "
                              "verifizierten Zitatbereich - kein Wert "
                              "ohne wörtlichen Beleg.",
                })
            continue
        if not text:
            # A lost body cannot be re-verified. It only violates the gate
            # when the NUMBER is still live for pooling; rows the pipeline
            # already rejected stay warnings - their release harm is nil.
            entry = {
                "ids": ids,
                "detail": "Effektzitat nicht verifizierbar: der "
                          "Dokumenttext fehlt im Store.",
            }
            if is_poolable:
                entry["rule"] = "poolable_quote_text_missing"
                blockers.append(entry)
            else:
                entry["rule"] = "unverifiable_but_not_poolable"
                warnings.append(entry)
            continue
        if locate_quote is not None:
            span = locate_quote(text, quote)
            span_ok = span is not None and (span.start, span.end) == (start, end)
        else:
            span_ok = text[start:end] == quote
        if not span_ok:
            blockers.append({
                "rule": "quote_mismatch",
                "ids": ids,
                "detail": "Gespeicherte Zitat-Span reproduziert nicht "
                          "mit demselben Verifikator (Text neu indexiert "
                          "oder Doppeleintrag beschädigt).",
            })
    return blockers, warnings, counts


def _disputed_effect_counts(db) -> Tuple[Dict[str, int], List[dict]]:
    """Disputed/rejected rows exist to be excluded from pooling (POOLABLE).

    The layer does not re-judge them - it counts what exists so the release
    gate can show the pipeline state honestly.
    """
    counts: Dict[str, int] = {"disputed": 0, "rejected": 0}
    try:
        rows = db.get_study_effects() or []
    except Exception:
        return counts, []
    for row in rows:
        if int(row.get("disputed") or 0):
            counts["disputed"] += 1
        if str(row.get("rejection_reason") or ""):
            counts["rejected"] += 1
    return counts, []


def _rob_coverage(db) -> Tuple[List[dict], Dict[str, int]]:
    """Coverage gap: sources with effects but no bias assessment yet.

    The RoB machine runs after effect extraction; until then the gap is a
    warning - the report still names it instead of assuming anything.
    """
    warnings: List[dict] = []
    counts: Dict[str, int] = {"without_rob": 0}
    try:
        # The store method's LIMIT 0 returns no rows (limit is a cap, not
        # "unbounded"): the coverage count needs a real, generous cap.
        pending = (db.get_sources_with_effects_without_bias(limit=100000)
                   or [])
        counts["without_rob"] = len(pending)
    except Exception as e:
        warnings.append({
            "rule": "rob_coverage_unreadable", "ids": [],
            "detail": f"RoB-Abdeckung nicht prüfbar: {e}",
        })
    return warnings, counts


def _recovery_coverage(db) -> Tuple[List[dict], Dict[str, int]]:
    """Corpus health without judgement: recovery statuses + lost bodies."""
    warnings: List[dict] = []
    counts: Dict[str, int] = {"lost_bodies": 0}
    try:
        recovery = db.get_fulltext_recovery_counts() or {}
        for key, value in recovery.items():
            counts[str(key)] = int(value)
    except Exception:
        pass  # old read-only adapters may not carry the counting methods
    try:
        lost = int(db.count_lost_text_bodies() or 0)
        counts["lost_bodies"] = lost
    except Exception:
        lost = 0
    if lost:
        warnings.append({
            "rule": "document_body_lost", "ids": [],
            "detail": f"{lost} Dokumenttext(e) sind nur als Zeile "
                      "erinnerbar - der Body (Datei UND Textfeld) fehlt.",
        })
    return warnings, counts


def release_gate_status(blockers: List[dict], warnings: List[dict]) -> str:

    if blockers:
        return STATUS_BLOCKED
    if warnings:
        return STATUS_NEEDS_REVIEW
    return STATUS_MACHINE_VALIDATED


def run_validation(db, live_ids=None) -> dict:
    """Run every deterministic check and grade one release-gate status.

    ``live_ids``: row ids the run's design path can still pool (Zieltor
    output). ``None`` judges poolability from the store alone.
    """
    if live_ids is not None:
        live_ids = {str(i) for i in live_ids}
    quote_blockers, quote_warnings, quote_counts = _verify_effect_quotes(
        db, live_ids=live_ids)
    if live_ids is not None:
        quote_counts["live_rows"] = len(live_ids)
    if int(quote_counts.get("checked") or 0) < int(
            quote_counts.get("total") or 0):
        quote_warnings.append({
            "rule": "quote_check_capped",
            "ids": [],
            "detail": f"Es wurden nur {quote_counts['checked']} von "
                      f"{quote_counts['total']} Effektzeilen auf Beleg "
                      "verifiziert (Kappung produktiv gewählt).",
        })
    disputed_counts, disputed_warnings = _disputed_effect_counts(db)
    rob_warnings, rob_counts = _rob_coverage(db)
    recovery_warnings, recovery_counts = _recovery_coverage(db)
    if rob_counts.get("without_rob"):
        rob_warnings.append({
            "rule": "effects_without_rob",
            "ids": [],
            "detail": f"{rob_counts['without_rob']} Quelle(n) mit "
                      "Effektzeilen haben noch keine maschinelle "
                      "Risk-of-Bias-Lektüre.",
        })
    warnings = (list(quote_warnings) + list(disputed_warnings)
                + list(rob_warnings) + list(recovery_warnings))
    checks = {
        "effect_quotes": quote_counts,
        "disputed": disputed_counts,
        "rob_coverage": rob_counts,
        "recovery": recovery_counts,
    }
    return {
        "version": VERSION,
        "created_at": _now(),
        "blockers": quote_blockers,
        "warnings": warnings,
        "checks": checks,
        "status": release_gate_status(quote_blockers, warnings),
    }


def record_validation(db, result: dict) -> dict:
    """Append the verdict into the topic database (append-only)."""
    row = {
        "id": _uuid.uuid4().hex,
        "status": result.get("status") or "",
        "version": result.get("version") or "",
        "blockers": _json(result.get("blockers") or []),
        "warnings": _json(result.get("warnings") or []),
        "checks": _json(result.get("checks") or {}),
        "created_at": result.get("created_at") or _now(),
    }
    db.save_validation_result(row)
    return row


class _ReadOnlyAdapter:
    """Cursor-level adapter handing run_validation the ro methods it needs.

    topic databases must never be written just for a verdict - measurement
    stays read-only on every database in the project, matching the rule the
    metrics CLI already follows. Real databases keep the document body in
    fulltext/ files rather than the row: read_source_text mirrors
    Database.read_source_text's file loading so quotes verify identically.
    """

    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn = sqlite3.connect(
            f"file:{Path(db_path).as_posix()}?mode=ro", uri=True, timeout=30)
        self.conn.row_factory = sqlite3.Row

    def _fetch(self, sql: str, params: Tuple = ()) -> List[dict]:
        try:
            rows = self.conn.execute(sql, params).fetchall()
        except sqlite3.OperationalError:
            return []
        return [dict(r) for r in rows]

    def count_study_effects(self) -> int:
        rows = self._fetch("SELECT COUNT(*) AS n FROM study_effects")
        return int(rows[0]["n"]) if rows else 0

    def get_study_effects(self, source_id: str = "", outcome: str = "",
                          limit: int = 0) -> List[dict]:
        sql = "SELECT * FROM study_effects ORDER BY created_at"
        if limit:
            sql += f" LIMIT {int(limit)}"
        return self._fetch(sql)

    def read_source_text(self, text_id: str) -> str:
        rows = self._fetch(
            "SELECT text, path FROM source_texts WHERE id = ?", (text_id,))
        if not rows:
            return ""
        row = rows[0]
        rel_path = str(row["path"] or "")
        if rel_path:
            target = Path(self.db_path).parent / rel_path
            try:
                return target.read_text(encoding="utf-8")
            except OSError:
                return ""
        return str(row["text"] or "")

    def get_sources_with_effects_without_bias(
            self, min_relevance: float = 0.25, limit: int = 10) -> List[dict]:
        return self._fetch(
            "SELECT s.id FROM sources s WHERE EXISTS ("
            "SELECT 1 FROM study_effects e WHERE e.source_id = s.id) "
            "AND NOT EXISTS (SELECT 1 FROM risk_of_bias r "
            "WHERE r.source_id = s.id)")

    def get_fulltext_recovery_counts(self) -> Dict[str, int]:
        rows = self._fetch(
            "SELECT CASE WHEN kind = 'abstract' THEN 'abstract_only' "
            "ELSE CASE WHEN chars >= 3000 THEN 'fulltext_available' "
            "ELSE 'snippet_only' END END AS status, COUNT(*) AS n "
            "FROM source_texts GROUP BY status")
        return {str(r["status"]): int(r["n"]) for r in rows}

    def count_lost_text_bodies(self) -> int:
        rows = self._fetch(
            "SELECT COUNT(*) AS n FROM source_texts "
            "WHERE chars > 0 AND path = '' AND text = ''")
        return int(rows[0]["n"]) if rows else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministische wissenschaftliche Validierung "
                    "(Freigabe-Gate, readonly)")
    parser.add_argument("db", help="Topic-DB, die validiert wird")
    args = parser.parse_args(argv)
    adapter = _ReadOnlyAdapter(args.db)
    result = run_validation(adapter)
    print(_json(result))
    return 0 if result["status"] != STATUS_BLOCKED else 2


if __name__ == "__main__":
    raise SystemExit(main())
