"""Read-only: was hat die Doppellektuere je Studie gelesen (lauf.db)?"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from research_agent.database import Database  # noqa: E402

db = Database("data/meta_nachbau/fremd_audit_20261210/lauf.db")
for pmcid in ("PMC10318106", "PMC11609288", "PMC11495772", "PMC12335161",
              "PMC10943442"):
    quelle = "review-pmc:" + pmcid
    zeilen = db.get_study_effects(source_id=quelle) or []
    print("== %s: %d Zeilen" % (pmcid, len(zeilen)))
    for z in zeilen:
        print("   ev=%s/%s ctl=%s/%s eff=%s type=%s kind=%s out=%r q=%r" % (
            z.get("events"), z.get("n_treatment"), z.get("events_control"),
            z.get("n_control"), z.get("effect"), z.get("effect_type"),
            z.get("extraction_kind"), (z.get("outcome") or "")[:40],
            (z.get("quote") or "")[:70]))
