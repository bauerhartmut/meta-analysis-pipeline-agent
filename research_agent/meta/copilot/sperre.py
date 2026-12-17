"""Pool-Status nach dem Abschluss: wann `dirty` wieder `sauber` wird.

Der Abschluss (Pooling, R-metafor-Gegenrechnung, Manuskript mit PRISMA) laeuft
ueber die Freigabe-Route. Danach prueft diese Datei **aus den geschriebenen
Dateien**, ob alle drei Pruefungen zu den heutigen Review-Zeilen passen. Nur
dann wird der Status `sauber`. Jede fehlende Pruefung nennt ihren Grund.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Tuple

from .. import review
from . import aktionen as A

R_GRENZE = 1e-5


def _json(pfad: Path) -> dict:
    try:
        d = json.loads(pfad.read_text(encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def pruefe_nach_pooling(verzeichnis) -> Dict[str, object]:
    """{"pooling", "metafor", "prisma_probe": bool, "gruende": [..]}."""
    berichte = Path(verzeichnis) / "berichte"
    zustand = review.lade_review(verzeichnis)
    gruende: List[str] = []

    analyse = _json(berichte / "analyse.json")
    freigegeben = {str(z.get("row_id")) for z in zustand.get("zeilen") or []
                   if z.get("entscheidung") in review.FREIGABEN}
    gepoolt = {str(u.get("row_id")) for u in analyse.get("usable") or []}
    abgelehnt = {str(u.get("row_id")) for u in analyse.get("refused") or []}
    pooling = bool(analyse) and gepoolt <= freigegeben \
        and not (freigegeben - gepoolt - abgelehnt)
    if not analyse:
        gruende.append("Pooling: analyse.json fehlt")
    elif not pooling:
        gruende.append("Pooling: analyse.json passt nicht zu den freigegebenen Zeilen")

    abgleich = _json(berichte / "metafor_abgleich.json")
    abw = abgleich.get("max_abweichung")
    metafor = False
    if abgleich and analyse and isinstance(abw, (int, float)) and abw <= R_GRENZE:
        try:   # Die Gegenrechnung muss zur heutigen analyse.json gehoeren.
            metafor = ((berichte / "metafor_abgleich.json").stat().st_mtime
                       >= (berichte / "analyse.json").stat().st_mtime - 2)
        except OSError:
            metafor = False
    if not metafor:
        gruende.append("R-metafor: %s" % (
            "keine Gegenrechnung" if not isinstance(abw, (int, float))
            else "Abweichung %.3g oder veraltet" % abw))

    prisma = False
    try:
        text = (berichte / "metaanalyse_volltext.md").read_text(encoding="utf-8")
        zeile = next((z for z in text.splitlines()
                      if z.startswith("Rechenprobe des Flusses:")), "")
        prisma = ("Übergänge gehen auf" in zeile) or ("Übergang geht auf" in zeile)
        if not prisma:
            gruende.append("PRISMA-Rechenprobe: %s" % (zeile or "Zeile fehlt"))
    except OSError:
        gruende.append("PRISMA-Rechenprobe: Manuskript fehlt")
    return {"pooling": bool(pooling), "metafor": bool(metafor),
            "prisma_probe": bool(prisma), "gruende": gruende}


def nach_abschluss(verzeichnis) -> Tuple[bool, List[str]]:
    """Setzt `sauber`, wenn alle drei stimmen. (ist_sauber, Gruende)."""
    zustand = review.lade_review(verzeichnis)
    if not A.ist_dirty(zustand):
        return True, []
    erg = pruefe_nach_pooling(verzeichnis)
    if erg["pooling"] and erg["metafor"] and erg["prisma_probe"]:
        A.setze_sauber(zustand, pooling=True, metafor=True, prisma_probe=True)
        review.schreibe_review(verzeichnis, zustand)
        return True, []
    return False, list(erg["gruende"])


__all__ = ["pruefe_nach_pooling", "nach_abschluss"]
