"""Validator (Auftrag P2).

Fuehrt Arm-, Outcome-, Zeitpunkt- und Kennzahlbeleg zu einer Zuordnung
zusammen und vergibt genau einen Status:

    bound      eindeutig belegt
    ambiguous  mehrere plausible Belege
    unbound    keine belastbare Zuordnung
    invalid    strukturell widerspruechliche Evidenz

Regel: ``bound`` verlangt Arm, Outcome und Kennzahl. Der Zeitpunkt darf offen
bleiben (er ist im Yun-Schema kein Pflichtfeld), wird aber markiert.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from ..xmlkandidaten.kandidaten import Kandidat
from .evidence_graph import Beleg, Graph, rolle_an_position
from .orientation import Orientierung, bestimme_orientierung
from .arm_binding import ArmBindung, binde_arm
from .outcome_binding import OutcomeBindung, binde_outcome
from .timepoint_binding import ZeitpunktBindung, binde_zeitpunkt

BOUND, AMBIGUOUS, UNBOUND, INVALID = "bound", "ambiguous", "unbound", "invalid"


@dataclass
class Zuordnung:
    dokument: str
    tabelle_id: str
    zeile: int
    spalte: int
    zahl: float
    zahl_text: str
    position: int
    zelltext: str
    kopfkette: tuple[str, ...]
    zeilenlabel: str
    orientierung: str
    arm: str
    arm_status: str
    outcome: str
    outcome_status: str
    zeitpunkt: str
    zeitpunkt_status: str
    statistik: str
    status: str
    begruendung: str
    belege: list[Beleg] = field(default_factory=list)
    zeitpunkt_offen: bool = False
    xml_pfad: str = ""

    def als_dict(self) -> dict:
        daten = asdict(self)
        daten["belege"] = [asdict(b) for b in self.belege]
        daten["kopfkette"] = list(self.kopfkette)
        return daten


def validiere(
    kandidat: Kandidat,
    graph: Graph,
    orientierung: Orientierung,
    arm: ArmBindung,
    outcome: OutcomeBindung,
    zeitpunkt: ZeitpunktBindung,
) -> Zuordnung:
    zahl_text, statistik = rolle_an_position(kandidat.zelltext, kandidat.header_kette,
                                             kandidat.position, kandidat.zeilenlabel)
    belege: list[Beleg] = [*arm.belege, *outcome.belege, *zeitpunkt.belege]

    status = BOUND
    gruende: list[str] = []

    if statistik == "unbekannt":
        status = UNBOUND
        gruende.append("Kennzahl der Zahl nicht bestimmbar")
    # Widerspruch nur, wenn die Spalte ausdruecklich *n* ist - nicht, wenn irgendwo
    # in der Kopfkette ein "n = 743" als Stichprobenangabe steht.
    letzter_kopf = (kandidat.header_kette[-1] if kandidat.header_kette else "").strip().lower()
    if ("±" in kandidat.zelltext or "+/-" in kandidat.zelltext) and re.fullmatch(
            r"n\s*(=\s*\d+)?", letzter_kopf):
        status = INVALID
        gruende.append("Zelle nennt Streuung (mean±SD), Spalte ist n")

    if arm.status == "ambiguous" or outcome.status == "ambiguous" or zeitpunkt.status == "ambiguous":
        status = AMBIGUOUS if status != INVALID else status
        gruende.append("mindestens ein Teil mehrdeutig")
    if arm.status == "unbound" and status != INVALID:
        status = UNBOUND
        gruende.append(f"Arm: {arm.begruendung}")
    if outcome.status == "unbound" and status != INVALID:
        status = UNBOUND
        gruende.append(f"Outcome: {outcome.begruendung}")

    # Zeilenidentitaet: bei Arme-in-Spalten muss die Zeile selbst etwas
    # unterscheiden (Outcome oder Zeitpunkt im Label). Steht das Outcome nur in
    # Caption/Abschnitt, sind alle Zeilen der Tabelle gleich plausibel.
    zellnah = ("zeilenlabel", "gruppenzeile", "kopf")
    outcome_zellnah = any(b.art in zellnah for b in outcome.belege)
    zeitpunkt_zellnah = any(b.art in ("zeilenlabel", "gruppenzeile") for b in zeitpunkt.belege)
    if (status == BOUND and orientierung.art == "arme_in_spalten"
            and not (outcome_zellnah or zeitpunkt_zellnah)):
        status = AMBIGUOUS
        gruende.append("Zeile nicht identifiziert: Outcome und Zeitpunkt nur dokumentweit belegt")

    zeitpunkt_offen = zeitpunkt.zeitpunkt == "offen"
    if zeitpunkt.status == "unbound" and status == BOUND:
        gruende.append("Zeitpunkt offen (kein Pflichtfeld)")

    return Zuordnung(
        dokument=kandidat.dokument,
        tabelle_id=kandidat.tabelle_id,
        zeile=kandidat.zeile,
        spalte=kandidat.spalte,
        zahl=kandidat.zahl,
        zahl_text=kandidat.zahl_text,
        position=kandidat.position,
        zelltext=kandidat.zelltext,
        kopfkette=kandidat.header_kette,
        zeilenlabel=kandidat.zeilenlabel,
        orientierung=orientierung.art,
        arm=arm.arm,
        arm_status=arm.status,
        outcome=outcome.outcome,
        outcome_status=outcome.status,
        zeitpunkt=zeitpunkt.zeitpunkt,
        zeitpunkt_status=zeitpunkt.status,
        statistik=statistik,
        status=status,
        begruendung="; ".join(gruende) if gruende else "Arm, Outcome und Kennzahl belegt",
        belege=belege,
        zeitpunkt_offen=zeitpunkt_offen,
        xml_pfad=kandidat.xml_pfad,
    )


def entdopple(zuordnungen: list[Zuordnung]) -> list[Zuordnung]:
    """Konkurrierende Werte derselben Signatur als mehrdeutig markieren.

    Signatur = Dokument, Tabelle, Arm, Outcome, Zeitpunkt, Kennzahl. Stehen
    darunter mehrere verschiedene Zahlen, kann die Struktur allein nicht
    entscheiden, welche gilt - dann wird nichts als gebunden ausgegeben.
    """
    gruppen: dict[tuple, set[float]] = {}
    zell_outcomes: dict[tuple, set[str]] = {}
    zell_arme: dict[tuple, set[str]] = {}
    for z in zuordnungen:
        if z.status != BOUND:
            continue
        schluessel = (z.dokument, z.tabelle_id, z.arm, z.outcome, z.zeitpunkt, z.statistik)
        gruppen.setdefault(schluessel, set()).add(round(z.zahl, 9))
        zelle = (z.dokument, z.tabelle_id, z.zeile, z.spalte, z.position)
        zell_outcomes.setdefault(zelle, set()).add(z.outcome)
        zell_arme.setdefault(zelle, set()).add(z.arm)
    for z in zuordnungen:
        if z.status != BOUND:
            continue
        schluessel = (z.dokument, z.tabelle_id, z.arm, z.outcome, z.zeitpunkt, z.statistik)
        werte = gruppen.get(schluessel, set())
        if len(werte) > 1:
            z.status = AMBIGUOUS
            z.begruendung = (
                f"{len(werte)} konkurrierende Werte fuer dieselbe Signatur "
                f"({z.arm}/{z.statistik}); Auswahl strukturell nicht entscheidbar"
            )
            continue
        # Dieselbe Zelle kann nicht zu mehreren Outcomes oder Armen gehoeren.
        zelle = (z.dokument, z.tabelle_id, z.zeile, z.spalte, z.position)
        if len(zell_outcomes.get(zelle, set())) > 1:
            z.status = AMBIGUOUS
            z.begruendung = (f"Zelle auf {len(zell_outcomes[zelle])} Outcomes gebunden; "
                             "keine davon strukturell bevorzugt")
        elif len(zell_arme.get(zelle, set())) > 1:
            z.status = AMBIGUOUS
            z.begruendung = f"Zelle auf {len(zell_arme[zelle])} Arme gebunden"
    return zuordnungen


def ordne(
    kandidat: Kandidat,
    graph: Graph,
    arm_namen: list[str],
    rollen: dict[str, str],
    outcome_text: str,
) -> Zuordnung:
    """Kompletter Durchlauf fuer einen Kandidaten."""
    orientierung = bestimme_orientierung(graph, arm_namen)
    arm = binde_arm(graph, kandidat.zeile, kandidat.spalte, orientierung, rollen)
    outcome = binde_outcome(graph, kandidat.zeile, kandidat.spalte, outcome_text)
    zeitpunkt = binde_zeitpunkt(graph, kandidat.zeile, kandidat.spalte)
    return validiere(kandidat, graph, orientierung, arm, outcome, zeitpunkt)
