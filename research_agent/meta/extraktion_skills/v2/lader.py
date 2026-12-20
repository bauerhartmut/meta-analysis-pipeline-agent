"""Prompt der Version 2. Standard: aus; dann kommen die bisherigen Nachrichten als dasselbe Objekt zurueck."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Sequence

from research_agent.meta.extraktion_skills.dokument import Dokument

DATEI = Path(__file__).with_name("anweisung.md")


@dataclass(frozen=True)
class Einstellung:
    """Nur ein ausdrueckliches `aktiv=True` im Code schaltet Version 2 ein."""
    aktiv: bool = False


def anweisung() -> str:
    return DATEI.read_text(encoding="utf-8").replace("\r\n", "\n").strip()


def pruefsumme() -> str:
    return hashlib.sha256(anweisung().encode("utf-8")).hexdigest()


def nachrichten(bisher: Sequence[Dict], dokument: Dokument, variable_a: str, variable_b: str, welle: str = "",
                einstellung: Einstellung = Einstellung()) -> Sequence[Dict]:
    if not einstellung.aktiv:
        return bisher
    if not variable_a.strip() or not variable_b.strip():
        raise ValueError("beide Variablen muessen aus dem Auftrag kommen")
    auftrag = f"variable_a: {variable_a}\nvariable_b: {variable_b}\n" + (f"measurement time: {welle}\n" if welle else "")
    return [{"role": "system", "content": anweisung()}, {"role": "user", "content": f"{auftrag}\nDocument:\n{dokument.ansicht()}"}]
