"""Manuskript und Audit-Tabelle aller vorhandenen Laeufe in ein Zielverzeichnis
rendern (read-only auf den Laeufen). Dient als Vorher/Nachher-Vergleich:
RCT-Laeufe muessen nach den Text-Fixes bytegleich bleiben.

Aufruf: python analysis/bericht_fix_20261217/golden.py <zielverzeichnis>
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research_agent.meta import manuscript as M  # noqa: E402

LAEUFE = sorted(p.parent.parent for p in ROOT.glob("data/**/berichte/analyse.json"))


def render(lauf_dir: Path):
    b = lauf_dir / "berichte"
    analyse = M._lies(b / "analyse.json")
    lauf = M._lies(b / "lauf.json")
    abgleich = M._lies(b / "metafor_abgleich.json")
    lauf.setdefault("verzeichnis", lauf_dir.relative_to(ROOT).as_posix())
    text = M.manuskript_text(analyse, lauf, abgleich, lauf.get("topic") or "",
                             lauf.get("forschungsfrage") or "",
                             lauf.get("pico") or {}, lauf.get("query") or "",
                             lauf.get("protokoll") or "")
    return analyse.get("design") or "rct", text, M.audit_text(analyse, lauf, abgleich)


def main(ziel: Path):
    ziel.mkdir(parents=True, exist_ok=True)
    index = {}
    for d in LAEUFE:
        name = d.relative_to(ROOT).as_posix().replace("/", "__")
        design, text, audit = render(d)
        (ziel / f"{name}.md").write_text(text, encoding="utf-8")
        (ziel / f"{name}.audit.md").write_text(audit, encoding="utf-8")
        index[name] = {"design": design,
                       "md": hashlib.sha256(text.encode()).hexdigest()[:16],
                       "audit": hashlib.sha256(audit.encode()).hexdigest()[:16]}
    (ziel / "index.json").write_text(json.dumps(index, indent=1), encoding="utf-8")
    print(json.dumps(index, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
