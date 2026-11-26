"""Registerkontext-Audit (Auftrag P4).

Vergleicht Registerangaben eines Records (intervention, comparator, outcome) mit
den unabhaengig erfassten Bezeichnungen der Tabellen desselben Dokuments.
Read-only: es wird nichts korrigiert, nichts umgeschrieben und keine Pipeline
angestossen.

Statuswerte (genau einer je Dimension und je Record):

* ``consistent``            - Register und Tabelle stimmen, auch in der Schreibweise
* ``naming_difference``     - derselbe Begriff, andere Bezeichnung
* ``structural_difference`` - andere Struktur (Arm fehlt, andere Anzahl, nur p-Wert-Spalten)
* ``conflicting``           - widerspruechlich (Rollen vertauscht, ein Name fuer zwei Arme)
* ``insufficient_evidence`` - nicht entscheidbar (keine Kandidaten oder nur schwache Evidenz)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .aehnlichkeit import normalisiere, rolle_aus_name, signale

# Kontrollrolle im Registertext. Bewusst tolerant: "control group, which
# received standard care" ist eine Kontrollgruppe, auch wenn sie nicht so heisst.
KONTROLL_MUSTER = re.compile(
    r"\b(control|controls|comparator|comparison|placebo|sham|usual care|standard care|"
    r"routine care|waiting list|waitlist|no intervention|untreated)\b", re.I)
from .evidence_graph import Graph
from .namen import Namenskandidat, tabellenkandidaten
from .timepoint_binding import MUSTER as ZEITPUNKT_MUSTER

CONSISTENT = "consistent"
NAMING = "naming_difference"
STRUCTURAL = "structural_difference"
CONFLICTING = "conflicting"
INSUFFICIENT = "insufficient_evidence"

STATUSWERTE = (CONSISTENT, NAMING, STRUCTURAL, CONFLICTING, INSUFFICIENT)

# Rang fuer den Gesamtstatus eines Records: Konflikt schlaegt Struktur schlaegt
# Nicht-Entscheidbarkeit schlaegt Namensabweichung schlaegt Gleichklang.
RANG = {CONFLICTING: 5, STRUCTURAL: 4, INSUFFICIENT: 3, NAMING: 2, CONSISTENT: 1}


@dataclass
class Dimension:
    """Ein Vergleich Register gegen Tabelle fuer eine Dimension."""

    name: str  # arm | outcome
    register: list[str] = field(default_factory=list)
    kandidaten: list[str] = field(default_factory=list)
    status: str = INSUFFICIENT
    begruendung: str = ""
    quellen: list[str] = field(default_factory=list)
    treffer: list[dict] = field(default_factory=list)
    vertauschung: str = ""
    kontrolle_im_register: bool = True

    def als_dict(self) -> dict:
        return {
            "name": self.name,
            "register": self.register,
            "kandidaten": self.kandidaten,
            "status": self.status,
            "begruendung": self.begruendung,
            "quellen": self.quellen,
            "treffer": self.treffer,
            "vertauschung": self.vertauschung,
            "kontrolle_im_register": self.kontrolle_im_register,
        }


@dataclass
class AuditBefund:
    record_id: str
    dokument: str
    status: str
    begruendung: str
    arm: Dimension
    outcome: Dimension
    zeitpunkte_register: str
    zeitpunkte_tabelle: list[str] = field(default_factory=list)

    def als_dict(self) -> dict:
        return {
            "record_id": self.record_id,
            "dokument": self.dokument,
            "status": self.status,
            "begruendung": self.begruendung,
            "arm": self.arm.als_dict(),
            "outcome": self.outcome.als_dict(),
            "zeitpunkte_register": self.zeitpunkte_register,
            "zeitpunkte_tabelle": self.zeitpunkte_tabelle,
        }


# --------------------------------------------------------------------------
# Erfassung (P4a): Register und Tabelle getrennt, ohne Bewertung
# --------------------------------------------------------------------------


def erfasse_register(record: dict) -> dict:
    """Registerangaben eines Records mit Quelle, ohne die Tabelle zu kennen."""
    return {
        "intervention": (record.get("intervention") or "").strip(),
        "comparator": (record.get("comparator") or "").strip(),
        "outcome": (record.get("outcome") or "").strip(),
        "quelle": f"record:{record.get('record_id', '')}:context",
    }


def _zeitpunkte(graph: Graph) -> list[str]:
    """Zeitpunktlabels aus Gruppenzeilen und Zeilenlabels einer Tabelle."""
    treffer: list[str] = []
    for zeile in graph.tabelle.datenzeilen:
        for text in (graph.gruppe(zeile), graph.label(zeile)):
            if not text or text in treffer:
                continue
            if any(muster.search(text) for muster in ZEITPUNKT_MUSTER.values()):
                treffer.append(text)
    return treffer


def erfasse_tabelle(graph: Graph) -> dict:
    """Tabellenangaben einer Tabelle mit Fundstellen, ohne das Register zu kennen."""
    kandidaten = tabellenkandidaten(graph)
    arme = [k for k in kandidaten
            if k.quelle in ("kopf", "zeilenlabel", "gruppenzeile")]
    outcomes = kandidaten
    return {
        "tabelle_id": graph.tabelle.tabelle_id,
        "caption": graph.caption,
        "armkandidaten": arme,
        "outcomekandidaten": outcomes,
        "zeitpunkte": _zeitpunkte(graph),
    }


def inventar(record: dict, tabellen: list[dict]) -> dict:
    """P4a: Register und Tabelle nebeneinander, ohne Klassifikation."""
    return {
        "record_id": record.get("record_id", ""),
        "dokument": record.get("dokument", ""),
        "register": erfasse_register(record),
        "tabellen": [
            {
                "tabelle_id": t["tabelle_id"],
                "caption": t["caption"],
                "armkandidaten": [k.als_dict() for k in t["armkandidaten"]],
                "outcomekandidaten": [k.als_dict() for k in t["outcomekandidaten"]][:40],
                "zeitpunkte": t["zeitpunkte"],
            }
            for t in tabellen
        ],
    }


# --------------------------------------------------------------------------
# Klassifikation (P4b/P4c)
# --------------------------------------------------------------------------


def _bester(kandidaten: list[Namenskandidat], register: str) -> tuple[Namenskandidat | None,
                                                                   list, bool]:
    """Kandidat mit dem staerksten Signal fuer einen Registernamen."""
    best: Namenskandidat | None = None
    best_signale: list = []
    best_stark = False
    for kandidat in kandidaten:
        gefunden = signale(register, kandidat.text)
        if not gefunden:
            continue
        stark = any(s.stark for s in gefunden)
        rang = (stark, max((s.wert for s in gefunden), default=0.0))
        if best is None or rang > (best_stark, max((s.wert for s in best_signale), default=0.0)):
            best, best_signale, best_stark = kandidat, gefunden, stark
    return best, best_signale, best_stark


def _stark(kandidaten: list[Namenskandidat], register: str) -> list[tuple[Namenskandidat, list]]:
    treffer = []
    for kandidat in kandidaten:
        gefunden = signale(register, kandidat.text)
        if any(s.stark for s in gefunden):
            treffer.append((kandidat, gefunden))
    return treffer


def vergleiche_arm(record: dict, arme: list[Namenskandidat]) -> Dimension:
    intervention = (record.get("intervention") or "").strip()
    comparator = (record.get("comparator") or "").strip()
    dim = Dimension("arm", register=[t for t in (intervention, comparator) if t],
                    kandidaten=sorted({k.text for k in arme}),
                    quellen=[k.fundstelle for k in arme][:12])

    if not (intervention or comparator):
        dim.begruendung = "Register nennt keinen Arm"
        return dim
    if not arme:
        dim.begruendung = "Tabelle enthaelt keine Armbezeichnungen (nur Kennzahlen)"
        return dim

    # Nennt der Comparator keine Kontrollrolle, vergleicht das Register zwei
    # aktive Arme. Das ist kein Fehler, aber fuer die Armfrage entscheidend.
    # Geprueft ueber das Signal, nicht ueber exakte Gleichheit: auch "control
    # group, which received standard care" ist eine Kontrollgruppe.
    dim.kontrolle_im_register = bool(KONTROLL_MUSTER.search(comparator or ""))

    if rolle_aus_name(intervention) == "comparator" and rolle_aus_name(comparator) == "intervention":
        dim.status = CONFLICTING
        dim.vertauschung = "rollen_vertauscht"
        dim.begruendung = ("Register nennt die Kontrollgruppe als Intervention und umgekehrt; "
                           "die Rollen sind vertauscht")
        return dim
    if intervention and intervention.lower() == comparator.lower():
        dim.status = CONFLICTING
        dim.vertauschung = "identische_arme"
        dim.begruendung = "Register nennt fuer Intervention und Comparator denselben Namen"
        return dim

    zuordnung: dict[str, Namenskandidat] = {}
    fehlend: list[str] = []
    for feld, text in (("intervention", intervention), ("comparator", comparator)):
        if not text:
            continue
        kandidat, gefunden, stark = _bester(arme, text)
        if stark and kandidat is not None:
            zuordnung[feld] = kandidat
            dim.treffer.append({
                "feld": feld, "register": text, "tabelle": kandidat.text,
                "fundstelle": kandidat.fundstelle, "tabelle_id": kandidat.tabelle_id,
                "detail": kandidat.detail,
                "signale": [s.als_dict() for s in gefunden if s.stark],
            })
        else:
            fehlend.append(text)
            if kandidat is not None:
                dim.treffer.append({
                    "feld": feld, "register": text, "tabelle": kandidat.text,
                    "fundstelle": kandidat.fundstelle,
                    "signale": [s.als_dict() for s in gefunden],
                })

    namen = list(zuordnung.values())
    if len(zuordnung) == 2 and namen[0].text.lower() == namen[1].text.lower():
        dim.status = CONFLICTING
        dim.vertauschung = "verschmelzung"
        dim.begruendung = (f"Beide Registerarme zeigen auf denselben Tabellennamen "
                           f"{namen[0].text!r}")
        return dim

    if not zuordnung:
        dim.status = INSUFFICIENT
        dim.begruendung = ("kein starkes Signal fuer einen Registerarm; "
                           "Aehnlichkeit allein entscheidet nicht")
        return dim
    if fehlend:
        dim.status = STRUCTURAL
        dim.begruendung = (f"{len(fehlend)} Registerarm(e) ohne Tabellenanker: "
                           f"{fehlend[:2]}")
        return dim

    # Dieselbe Kopfstufe kann weitere Arme fuehren, die das Register nicht nennt
    # ("ACCF group" / "ACVC group" neben "ACVC-HA group"). Das ist Struktur,
    # keine Schreibweise - belegt ueber gleiche Tabelle und gleiche Kopfstufe.
    weitere = _weitere_arme(arme, zuordnung, [intervention, comparator])
    if weitere:
        dim.status = STRUCTURAL
        dim.begruendung = (f"Tabelle fuehrt {len(weitere)} weiteren Arm derselben Kopfstufe: "
                           f"{weitere[:3]}")
        return dim

    nur_schreibweise = all(
        any(s["art"] in ("normalisiert", "synonym") for s in t["signale"])
        for t in dim.treffer
    )
    if nur_schreibweise:
        dim.status = CONSISTENT
        dim.begruendung = "beide Arme ueber identische Normalform oder Rollensynonym belegt"
    else:
        dim.status = NAMING
        dim.begruendung = "beide Arme belegt, aber nur ueber Teilmenge/Akronym/Querverweis"
    return dim


# Strukturwoerter einer Kopfzeile: sie benennen die Tabelle, keinen Arm.
STRUKTURWORTE = {
    "outcome", "outcomes", "characteristic", "characteristics", "variable",
    "variables", "parameter", "parameters", "item", "items", "measure",
    "measures", "endpoint", "endpoints", "factor", "factors", "time point",
    "subgroup", "category", "domain", "scale", "questionnaire", "assessment",
}


def _weitere_arme(arme: list[Namenskandidat], zuordnung: dict[str, Namenskandidat],
                  registertexte: list[str]) -> list[str]:
    """Tabellenarme derselben Kopfstufe, die kein Registerarm ist.

    Nur fuer Kandidaten aus dem Spaltenkopf: dort ist "gleiche Kopfstufe"
    strukturell belegt. Bei armen-in-Zeilen wird bewusst nicht geprueft, weil
    Armzeile und Outcomezeile dieselbe Quelle haben.
    """
    belegt = {(k.tabelle_id, k.text.lower()) for k in zuordnung.values()}
    orte = {(k.tabelle_id, k.detail) for k in zuordnung.values()
            if k.quelle == "kopf"}
    register_norm = [normalisiere(t) for t in registertexte if t]
    weitere: list[str] = []
    for kandidat in arme:
        if kandidat.quelle != "kopf":
            continue
        if normalisiere(kandidat.text) in STRUKTURWORTE:
            continue
        if (kandidat.tabelle_id, kandidat.detail) not in orte:
            continue
        if (kandidat.tabelle_id, kandidat.text.lower()) in belegt:
            continue
        norm = normalisiere(kandidat.text)
        if not norm or any(norm in r or r in norm for r in register_norm if r):
            continue
        if kandidat.text not in weitere:
            weitere.append(kandidat.text)
    return weitere


def vergleiche_outcome(record: dict, kandidaten: list[Namenskandidat]) -> Dimension:
    outcome = (record.get("outcome") or "").strip()
    dim = Dimension("outcome", register=[outcome] if outcome else [],
                    kandidaten=sorted({k.text for k in kandidaten})[:40],
                    quellen=[k.fundstelle for k in kandidaten][:12])
    if not outcome:
        dim.begruendung = "Register nennt kein Outcome"
        return dim
    if not kandidaten:
        dim.begruendung = "Tabelle enthaelt keine Outcomebezeichnungen"
        return dim

    bester, gefunden, stark = _bester(kandidaten, outcome)
    if bester is None:
        dim.begruendung = "kein Kandidat mit Signal"
        return dim
    dim.treffer.append({
        "feld": "outcome", "register": outcome, "tabelle": bester.text,
        "fundstelle": bester.fundstelle,
        "signale": [s.als_dict() for s in gefunden],
    })
    if not stark:
        dim.status = INSUFFICIENT
        dim.begruendung = "nur schwache Signale; Outcome bleibt nicht entscheidbar"
        return dim
    if any(s.art in ("normalisiert", "synonym") for s in gefunden):
        dim.status = CONSISTENT
        dim.begruendung = "Outcome ueber identische Normalform belegt"
    else:
        dim.status = NAMING
        dim.begruendung = "Outcome belegt, aber nur ueber Teilmenge/Akronym/Querverweis"
    return dim


def klassifiziere(record: dict, tabellen: list[dict]) -> AuditBefund:
    """P4b/P4c: einen Record gegen alle Tabellen seines Dokuments pruefen."""
    arme: list[Namenskandidat] = [k for t in tabellen for k in t["armkandidaten"]]
    outcomes: list[Namenskandidat] = [k for t in tabellen for k in t["outcomekandidaten"]]
    dim_arm = vergleiche_arm(record, arme)
    dim_outcome = vergleiche_outcome(record, outcomes)

    # Regel: der Arm entscheidet. Ein belegter Arm bleibt ein Ergebnis, auch wenn
    # das Outcome nicht belegbar ist; nur Strukturunterschied und Konflikt
    # eskalieren aus der Outcome-Dimension.
    if CONFLICTING in (dim_arm.status, dim_outcome.status):
        status = CONFLICTING
    elif STRUCTURAL in (dim_arm.status, dim_outcome.status):
        status = STRUCTURAL
    else:
        # Ohne belegten Arm ist der Record nicht konsistent, auch wenn das
        # Outcome passt: die Armfrage ist die Hauptfrage des Audits.
        status = dim_arm.status
    gruende = [f"Arm: {dim_arm.begruendung}",
               f"Outcome: {dim_outcome.begruendung}"]
    if dim_arm.vertauschung:
        gruende.insert(0, f"Armproblem: {dim_arm.vertauschung}")
    return AuditBefund(
        record_id=record.get("record_id", ""),
        dokument=record.get("dokument", ""),
        status=status,
        begruendung=" | ".join(gruende),
        arm=dim_arm,
        outcome=dim_outcome,
        zeitpunkte_register="Register fuehrt keinen Zeitpunkt (Yun-Schema)",
        zeitpunkte_tabelle=sorted({z for t in tabellen for z in t["zeitpunkte"]}),
    )


def prioritaet(befund: AuditBefund) -> tuple[int, str]:
    """P4b: die beiden genannten Dokumente zuerst, dann der Rest."""
    rang = {"PMC4319071": 0, "PMC5976949": 1}.get(befund.dokument, 2)
    return rang, befund.record_id
