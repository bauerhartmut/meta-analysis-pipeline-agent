"""Study-level data model (order Phase 2 / §5): publications vs. studies.

A publication is not a study. Several publications can describe the same
cohort (multi-paper reporting of one trial), and one publication can contain
several studies/outcomes. The model is additive (no schema break): existing
tables keep working; ``study_effects« carries an additive ``study_id`` column
(the empty string means "assignment unknown and unclaimed", never "no
dependency") and a registry keeps every assignment reversible and auditable.
No assignment is automatic: candidates are stored with a rationale and a
status, never silently merged (order §5.2).
"""

from __future__ import annotations

import json
import logging
import sqlite3
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


def ensure_study_schema(db) -> None:
    """Additive migrations for the study-level model; idempotent."""
    with db._conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS meta_publications (
                publication_id TEXT PRIMARY KEY,
                doi TEXT DEFAULT '',
                pmid TEXT DEFAULT '',
                title TEXT DEFAULT '',
                year INTEGER DEFAULT 0,
                journal TEXT DEFAULT '',
                source_id TEXT DEFAULT '',
                study_id TEXT DEFAULT '',
                link_reason TEXT DEFAULT '',
                created_at TEXT DEFAULT ''
            );
            """)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS meta_studies (
                study_id TEXT PRIMARY KEY,
                first_publication_doi TEXT DEFAULT '',
                design TEXT DEFAULT '',
                recruitment TEXT DEFAULT '',
                setting TEXT DEFAULT '',
                follow_up TEXT DEFAULT '',
                -- Stichprobe (08.12.2026): nur was gedruckt ist, mit
                -- Belegspan. `n_treatment`/`n_control` bleiben NULL, wenn
                -- der Text nur eine Gesamtzahl oder eine Zahl pro Bedingung
                -- nennt - eine Zahl pro Bedingung ist keine Armzahl.
                n_total INTEGER,
                n_treatment INTEGER,
                n_control INTEGER,
                n_per_condition INTEGER,
                n_quote TEXT DEFAULT '',
                n_quote_start INTEGER DEFAULT -1,
                n_quote_end INTEGER DEFAULT -1,
                n_reason TEXT DEFAULT '',
                created_at TEXT DEFAULT ''
            );
            """)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS meta_overlap_candidates (
                id TEXT PRIMARY KEY,
                study_id_a TEXT DEFAULT '',
                study_id_b TEXT DEFAULT '',
                doi_a TEXT DEFAULT '',
                doi_b TEXT DEFAULT '',
                reason TEXT DEFAULT '',
                status TEXT DEFAULT 'candidate',
                rationale TEXT DEFAULT '',
                decided_by TEXT DEFAULT '',
                created_at TEXT DEFAULT '',
                updated_at TEXT DEFAULT ''
            );
            """)
        # additive column on the existing table (kept inside a try: column
        # already existing on older DBs is the normal path, not an error).
        for col, ddl, label in (
                ("study_id", "TEXT DEFAULT ''", "study_id"),
                ("adjusted", "INTEGER DEFAULT -1", "adjusted"),
                ("time_point", "TEXT DEFAULT ''", "time_point"),
        ):
            try:
                conn.execute(f"ALTER TABLE study_effects ADD COLUMN {col} {ddl}")
                logger.info("study_effects: added additive column %s", label)
            except sqlite3.OperationalError:
                pass
        # Stichproben-Spalten additiv auf bestehenden Datenbanken. Eigene
        # Schleife, weil `meta_studies` schon existieren kann, ohne dass
        # `CREATE TABLE IF NOT EXISTS` etwas nachzieht.
        for col, ddl in (("n_total", "INTEGER"),
                         ("n_treatment", "INTEGER"),
                         ("n_control", "INTEGER"),
                         ("n_per_condition", "INTEGER"),
                         ("n_quote", "TEXT DEFAULT ''"),
                         ("n_quote_start", "INTEGER DEFAULT -1"),
                         ("n_quote_end", "INTEGER DEFAULT -1"),
                         ("n_reason", "TEXT DEFAULT ''")):
            try:
                conn.execute(f"ALTER TABLE meta_studies ADD COLUMN {col} {ddl}")
                logger.info("meta_studies: added additive column %s", col)
            except sqlite3.OperationalError:
                pass
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_study_effects_study "
            "ON study_effects(study_id)")
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_meta_publications_doi "
            "ON meta_publications(doi)")


def register_study(db, study_id: str, first_publication_doi: str = "",
                   design: str = "", recruitment: str = "",
                   setting: str = "", follow_up: str = "") -> None:
    with db._conn() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO meta_studies
                    (study_id, first_publication_doi, design, recruitment,
                     setting, follow_up, created_at)
                VALUES (?, ?, ?, ?, ?, ?, datetime('now'))""",
            (study_id, first_publication_doi, design, recruitment,
             setting, follow_up))
    # the DB helper writes timestamps differently; created_at stays ISO
    # through the generic stores below when a run needs it.


def set_study_sample(db, study_id: str, n_total: Optional[int] = None,
                     n_treatment: Optional[int] = None,
                     n_control: Optional[int] = None,
                     n_per_condition: Optional[int] = None,
                     quote: str = "", quote_start: int = -1,
                     quote_end: int = -1, reason: str = "") -> bool:
    """Stichprobe einer Studie setzen - nur mit Beleg oder mit Grund.

    `n_treatment`/`n_control` werden nur aus einer ausdruecklichen Aufteilung
    uebernommen; eine Zahl pro Bedingung landet in `n_per_condition` und
    bleibt aus den Armzahlen heraus (siehe `meta/reading.py`). Ohne Zitat
    wird gespeichert, was da ist, und `reason` sagt, was fehlt.
    """
    if (n_treatment or n_control) and not quote.strip():
        raise ValueError("Armzahlen ohne Zitatbeleg werden nicht gespeichert")
    if quote and (quote_start < 0 or quote_end <= quote_start):
        raise ValueError("Zitat ohne gueltigen Span")
    with db._conn() as conn:
        cur = conn.execute(
            """UPDATE meta_studies
               SET n_total = ?, n_treatment = ?, n_control = ?,
                   n_per_condition = ?, n_quote = ?, n_quote_start = ?,
                   n_quote_end = ?, n_reason = ?
               WHERE study_id = ?""",
            (n_total, n_treatment, n_control, n_per_condition, quote,
             int(quote_start), int(quote_end), reason, study_id))
        return cur.rowcount > 0


def get_study_sample(db, study_id: str) -> dict:
    """Die gespeicherte Stichprobe, mit der Quelle der ersten Publikation."""
    with db._conn() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """SELECT s.*, (SELECT p.source_id FROM meta_publications p
                             WHERE p.study_id = s.study_id
                             ORDER BY p.publication_id LIMIT 1) AS source_id,
                            (SELECT p.doi FROM meta_publications p
                             WHERE p.study_id = s.study_id
                             ORDER BY p.publication_id LIMIT 1) AS doi,
                            (SELECT COUNT(*) FROM meta_publications p
                             WHERE p.study_id = s.study_id) AS quellen
               FROM meta_studies s WHERE s.study_id = ?""",
            (study_id,)).fetchone()
        return dict(row) if row else {}


def register_publication(db, publication_id: str, doi: str = "",
                         pmid: str = "", title: str = "", year: int = 0,
                         journal: str = "", source_id: str = "") -> None:
    with db._conn() as conn:
        conn.execute(
            """INSERT OR IGNORE INTO meta_publications
                    (publication_id, doi, pmid, title, year, journal,
                     source_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, datetime('now'))""",
            (publication_id, doi, pmid, title, int(year or 0), journal,
             source_id))


def link_publication_to_study(db, publication_id: str, study_id: str,
                              reason: str) -> None:
    """Publication -> study link. MUST carry a rationale (order §5.2)."""
    if not reason.strip():
        raise ValueError("link requires a documented rationale")
    with db._conn() as conn:
        conn.execute(
            """UPDATE meta_publications
               SET study_id = ?, link_reason = ?
               WHERE publication_id = ?""",
            (study_id, reason, publication_id))
        conn.execute(
            """UPDATE study_effects SET study_id = ?
               WHERE source_id = (SELECT source_id FROM meta_publications
                                  WHERE publication_id = ?)
                 AND study_id = ''""",
            (study_id, publication_id))


def mark_overlap_candidate(db, study_id_a: str, study_id_b: str,
                           doi_a: str = "", doi_b: str = "",
                           reason: str = "") -> str:
    """Register a *possible* cohort overlap. Never resolves automatically."""
    import uuid
    cid = uuid.uuid4().hex[:12]
    with db._conn() as conn:
        conn.execute(
            """INSERT INTO meta_overlap_candidates
                    (id, study_id_a, study_id_b, doi_a, doi_b, reason,
                     status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'candidate', datetime('now'))""",
            (cid, study_id_a, study_id_b, doi_a, doi_b, reason))
    return cid


def resolve_overlap(db, candidate_id: str, status: str,
                    rationale: str, decided_by: str) -> bool:
    """Human or fully-evidenced resolution only; the status list is fixed."""
    if status not in {"confirmed_same_cohort", "separate_cohorts",
                      "needs_more_evidence"}:
        raise ValueError("overlap resolution status not allowed")
    if not rationale.strip() or not decided_by.strip():
        raise ValueError("resolution requires rationale and decided_by")
    with db._conn() as conn:
        cur = conn.execute(
            """UPDATE meta_overlap_candidates
               SET status = ?, rationale = ?, decided_by = ?,
                   updated_at = datetime('now')
               WHERE id = ?""",
            (status, rationale, decided_by, candidate_id))
        return cur.rowcount > 0


def overlap_open_counts(db) -> Dict[str, int]:
    with db._conn() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) FROM meta_overlap_candidates "
            "GROUP BY status").fetchall()
    return {str(r[0]): int(r[1]) for r in rows}
