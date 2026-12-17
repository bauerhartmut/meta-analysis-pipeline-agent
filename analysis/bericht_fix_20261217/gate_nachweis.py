"""Release-Gate auf der Kopie von Lauf 3 (read-only): alte Store-Regel gegen
Kopplung an die gepoolten Zeilen. Erwartung (vor der Messung notiert):
0 Blocker, 9 zusaetzliche Warnungen `unverifiable_but_not_poolable`,
Status `needs_review`.

Aufruf: python analysis/bericht_fix_20261217/gate_nachweis.py <kopie_lauf.db> <analyse.json>
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research_agent.meta import validation as V  # noqa: E402


def kurz(res):
    return {"status": res["status"], "blocker": len(res["blockers"]),
            "warnungen": len(res["warnings"]),
            "blocker_regeln": dict(Counter(b["rule"] for b in res["blockers"])),
            "warn_regeln": dict(Counter(w["rule"] for w in res["warnings"]))}


def main(db_pfad, analyse_pfad):
    analyse = json.loads(Path(analyse_pfad).read_text(encoding="utf-8"))
    live = [u["row_id"] for u in analyse["usable"]]
    db = V._ReadOnlyAdapter(db_pfad)
    ergebnis = {"lauf": "schlafqualitaet/20261216_142219 (Kopie)",
                "gepoolte_zeilen": len(live),
                "alt_store_regel": kurz(V.run_validation(db)),
                "neu_designpfad": kurz(V.run_validation(db, live_ids=live))}
    ziel = Path(__file__).with_name("gate_nachweis.json")
    ziel.write_text(json.dumps(ergebnis, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(ergebnis, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
