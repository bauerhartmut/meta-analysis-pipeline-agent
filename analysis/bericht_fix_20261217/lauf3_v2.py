"""metaanalyse_volltext_v2.md fuer Lauf 3 Schlafqualitaet erzeugen.

- Laufdaten bleiben unveraendert: analyse.json, lauf.json und der alte
  Bericht werden nur gelesen.
- Das Release-Gate wird auf der DB-Kopie neu bewertet (read-only,
  `validation.run_validation(live_ids=...)`, fa64296) und nur im Speicher in
  die Analyse eingesetzt.
- Geschrieben wird genau eine neue Datei neben dem alten Bericht.

Aufruf: python analysis/bericht_fix_20261217/lauf3_v2.py <kopie_lauf.db>
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research_agent.meta import manuscript as M  # noqa: E402
from research_agent.meta import validation as V  # noqa: E402

LAUF = ROOT / "data/projekte/schlafqualitaet/laeufe/20261216_142219"
ZIEL = LAUF / "berichte" / "metaanalyse_volltext_v2.md"


def main(db_kopie: str):
    b = LAUF / "berichte"
    analyse = M._lies(b / "analyse.json")
    lauf = M._lies(b / "lauf.json")
    abgleich = M._lies(b / "metafor_abgleich.json")
    lauf.setdefault("verzeichnis", str(LAUF.relative_to(ROOT)).replace("\\", "/"))
    alt = copy.deepcopy(analyse["validierung"])

    live = [u["row_id"] for u in analyse["usable"]]
    neu = V.run_validation(V._ReadOnlyAdapter(db_kopie), live_ids=live)
    analyse = copy.deepcopy(analyse)
    analyse["validierung"] = {k: neu[k] for k in
                              ("status", "blockers", "warnings", "checks")}

    text = M.manuskript_text(analyse, lauf, abgleich, lauf.get("topic") or "",
                             lauf.get("forschungsfrage") or "",
                             lauf.get("pico") or {}, lauf.get("query") or "",
                             lauf.get("protokoll") or "")
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                            capture_output=True, text=True).stdout.strip()
    hinweis = (
        "> **Fassung 2 (17.12.2026).** Neu erzeugt aus den unveränderten "
        "Laufdaten mit dem Berichtscode von `%s`: Korrelationstexte statt "
        "RCT-/2x2-Sätzen, PRISMA-Fluss mit Rechenprobe, Prädiktionsintervall "
        "auf der r-Skala, beide I²-Definitionen. Das Release-Gate wurde auf "
        "einer Kopie der Lauf-DB neu bewertet, gekoppelt an die gepoolten "
        "Zeilen: vorher `%s` (%d Blocker, %d Warnungen), jetzt `%s` "
        "(%d Blocker, %d Warnungen). Der ursprüngliche Bericht "
        "`metaanalyse_volltext.md` bleibt unverändert daneben."
        % (commit, alt["status"], len(alt["blockers"]), len(alt["warnings"]),
           neu["status"], len(neu["blockers"]), len(neu["warnings"])))
    zeilen = text.split("\n")
    # Hinweis unter Titel, Untertitel und Leerzeile (Zeilen 0-3).
    zeilen[4:4] = [hinweis, ""]
    if ZIEL.exists():
        raise SystemExit(f"{ZIEL} existiert schon - nicht ueberschrieben.")
    ZIEL.write_text("\n".join(zeilen), encoding="utf-8")
    print(json.dumps({"datei": str(ZIEL.relative_to(ROOT)),
                      "gate_alt": alt["status"], "gate_neu": neu["status"],
                      "blocker_neu": len(neu["blockers"]),
                      "warnungen_neu": len(neu["warnings"])}, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
