"""Legt Original, Prompt, Modellantwort und Codepruefung getrennt und unveraenderlich ab."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, Sequence

from research_agent.meta.extraktion_skills.dokument import lade
from research_agent.meta.extraktion_skills.pruefung import pruefe


def ablegen(ordner: Path, original: bytes, nachrichten: Sequence[Dict], antwort: str, variable_a: str, variable_b: str, skills: Sequence = ()) -> Dict:
    """Schreibt vier Dateien und einen Nachweis in einen neuen Ordner; ein vorhandener wird nie ueberschrieben."""
    ordner = Path(ordner)
    ergebnis = pruefe(lade(original.decode("utf-8")), antwort, variable_a, variable_b)
    ordner.mkdir(parents=True, exist_ok=False)
    dateien = {"original.xml": original,
               "prompt.json": json.dumps(list(nachrichten), ensure_ascii=False, indent=1).encode("utf-8"),
               "modellantwort.txt": antwort.encode("utf-8"),
               "codepruefung.json": json.dumps(ergebnis, ensure_ascii=False, indent=1).encode("utf-8")}
    for name, inhalt in dateien.items():
        (ordner / name).write_bytes(inhalt)
    nachweis = {"variablen": [variable_a, variable_b], "sha256": {n: hashlib.sha256(i).hexdigest() for n, i in dateien.items()},
                "skills": [{"name": s.name, "version": s.version, "sha256": s.sha256} for s in skills]}
    (ordner / "nachweis.json").write_text(json.dumps(nachweis, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return ergebnis


def unveraendert(ordner: Path) -> bool:
    """Stimmen alle abgelegten Dateien noch mit ihren Pruefsummen ueberein?"""
    ordner = Path(ordner)
    soll = json.loads((ordner / "nachweis.json").read_text(encoding="utf-8"))["sha256"]
    return all((ordner / n).is_file() and hashlib.sha256((ordner / n).read_bytes()).hexdigest() == h for n, h in soll.items())
