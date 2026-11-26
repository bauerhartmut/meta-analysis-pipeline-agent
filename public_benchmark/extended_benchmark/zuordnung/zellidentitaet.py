"""Zellidentitaet fuer die Auswertung (P6-Nachtrag).

Bindungen sind Hypothesen; gezaehlt werden soll die Tabellenzelle. Dieses Modul
gehoert zur **Auswertung**, nicht zur Bindungslogik: es aendert keinen Status,
es fasst nur zusammen und weist Konflikte aus.

Drei Regeln:

1. Keine inhaltliche Deduplizierung - zwei verschiedene Zellen mit gleichem
   Zahlenwert bleiben getrennt (der Schluessel enthaelt Zeile und Spalte).
2. Keine Vermischung von Records - derselbe Rasterplatz in zwei Records ist
   zweimal dieselbe Zelle, nicht ein Treffer.
3. Keine stille Auswahl - beanspruchen Bindungen einer Zelle verschiedene
   Arme, Outcomes oder Zeitpunkte, wird die Zelle als ``konflikt`` gefuehrt;
   die erste Bindung wird nicht bevorzugt.
"""

from __future__ import annotations

from dataclasses import dataclass


def zell_schluessel(z: object) -> str:
    """Record, Dokument, Tabelle, Zeile und Spalte - ohne Position im Zelltext."""
    return (f"{getattr(z, 'record_id', '')}|{z.dokument}|{z.tabelle_id}|"
            f"{z.zeile}|{z.spalte}")


@dataclass(frozen=True)
class ZellBefund:
    """Eine Rasterzelle mit allem, was ihre Bindungen behaupten."""

    schluessel: str
    record_id: str
    dokument: str
    tabelle_id: str
    zeile: int
    spalte: int
    arme: tuple[str, ...]
    outcomes: tuple[str, ...]
    zeitpunkte: tuple[str, ...]
    zahlen: tuple[float, ...]
    bindungen: int
    status: str  # eindeutig | konflikt
    begruendung: str


def zellbefunde(zuordnungen: list) -> list[ZellBefund]:
    """Fasst gebundene Zuordnungen je Zelle zusammen und weist Konflikte aus."""
    gruppen: dict[str, list] = {}
    for z in zuordnungen:
        if getattr(z, "status", "") != "bound":
            continue
        gruppen.setdefault(zell_schluessel(z), []).append(z)

    befunde: list[ZellBefund] = []
    for schluessel, zs in gruppen.items():
        erster = zs[0]
        arme = tuple(sorted({z.arm for z in zs}))
        outcomes = tuple(sorted({z.outcome for z in zs}))
        zeitpunkte = tuple(sorted({z.zeitpunkt for z in zs if z.zeitpunkt}))
        konflikt = len(arme) > 1 or len(outcomes) > 1 or len(zeitpunkte) > 1
        if konflikt:
            begruendung = (f"{len(zs)} Bindungen beanspruchen dieselbe Zelle mit "
                           f"{len(arme)} Arm(en), {len(outcomes)} Outcome(s), "
                           f"{len(zeitpunkte)} Zeitpunkt(en); keine Auswahl getroffen")
        else:
            begruendung = "eine Zelle, eine Aussage"
        befunde.append(ZellBefund(
            schluessel=schluessel,
            record_id=getattr(erster, "record_id", ""),
            dokument=erster.dokument,
            tabelle_id=erster.tabelle_id,
            zeile=erster.zeile,
            spalte=erster.spalte,
            arme=arme,
            outcomes=outcomes,
            zeitpunkte=zeitpunkte,
            zahlen=tuple(sorted({round(z.zahl, 9) for z in zs})),
            bindungen=len(zs),
            status="konflikt" if konflikt else "eindeutig",
            begruendung=begruendung,
        ))
    return sorted(befunde, key=lambda b: b.schluessel)
