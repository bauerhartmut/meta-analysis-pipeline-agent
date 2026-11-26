"""Namensaufloesung mit Konfliktbehandlung (Auftrag P3b/P3c).

Entscheidungsregel:

* ``bound``     - mindestens ein **starkes** Signal (identische Normalform,
                  Rollensynonym, Akronym, Querverweis, vollstaendige Teilmenge).
* ``ambiguous`` - mehrere Kandidaten mit starkem Signal **oder** nur schwache
                  Signale (Token-Aehnlichkeit, Position, Fallzahl).
* ``unbound``   - kein Signal.
* ``invalid``   - widerspruechliche Evidenz (zwei Registerarme zeigen auf
                  denselben Tabellennamen, ein Registerarm auf zwei Tabellennamen
                  derselben Rolle).

Position und Gruppengroesse sind ausschliesslich bestaetigende Signale: sie
koennen einen Status nicht erzeugen und nicht allein tragen.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .aehnlichkeit import (
    Signal,
    gruppengroessensignal,
    normalisiere,
    positionssignal,
    zahlenkonflikt,
    signale as aehnlichkeitssignale,
)
from .namen import Namenskandidat

BOUND = "bound"
AMBIGUOUS = "ambiguous"
UNBOUND = "unbound"
INVALID = "invalid"

STARK = {"normalisiert", "synonym", "abkuerzung", "querverweis", "teilmenge"}


@dataclass
class Namenszuordnung:
    register: str
    rolle: str  # intervention | comparator | outcome
    dokument: str
    status: str
    kandidat: Namenskandidat | None = None
    signale: list[Signal] = field(default_factory=list)
    bewertung: str = ""
    konflikt: str = ""
    fundstellen: list[str] = field(default_factory=list)

    @property
    def tabellenname(self) -> str:
        return self.kandidat.text if self.kandidat else ""

    def als_dict(self) -> dict:
        return {
            "register": self.register,
            "rolle": self.rolle,
            "dokument": self.dokument,
            "status": self.status,
            "tabellenname": self.tabellenname,
            "fundstelle": self.kandidat.fundstelle if self.kandidat else "",
            "fundstellen": self.fundstellen,
            "tabelle_id": self.kandidat.tabelle_id if self.kandidat else "",
            "signale": [s.als_dict() for s in self.signale],
            "bewertung": self.bewertung,
            "konflikt": self.konflikt,
        }


def _bewerte(register: str, kandidat: Namenskandidat, rolle: str,
             index: int, anzahl: int, n_register: int | None,
             n_kandidat: int | None) -> tuple[list[Signal], bool]:
    signale = aehnlichkeitssignale(register, kandidat.text)
    bestaetigend = [positionssignal(rolle, index, anzahl),
                    gruppengroessensignal(n_register, n_kandidat)]
    signale.extend(s for s in bestaetigend if s.wert > 0)
    stark = any(s.stark and s.art in STARK for s in signale)
    return signale, stark


def loese_auf(
    register: str,
    rolle: str,
    dokument: str,
    kandidaten: list[Namenskandidat],
    index: int = 0,
    anzahl: int = 1,
    n_register: int | None = None,
    n_kandidat: int | None = None,
) -> Namenszuordnung:
    """Loest einen Registernamen gegen die Kandidaten eines Dokuments auf."""
    if not (register or "").strip():
        return Namenszuordnung(register, rolle, dokument, UNBOUND,
                               bewertung="kein Registername im Kontext")

    bewertet = []
    for kandidat in kandidaten:
        signale, stark = _bewerte(register, kandidat, rolle, index, anzahl,
                                  n_register, n_kandidat)
        if signale:
            bewertet.append((kandidat, signale, stark))

    starke = [(k, s) for k, s, stark in bewertet if stark]
    # Derselbe Name in mehreren Tabellen ist **eine** Loesung, keine Mehrdeutigkeit:
    # gruppiert wird nach normalisierter Schreibweise.
    if starke:
        gruppen: dict[str, list[tuple[Namenskandidat, list[Signal]]]] = {}
        for kandidat, signale in starke:
            gruppen.setdefault(normalisiere(kandidat.text), []).append((kandidat, signale))
        if len(gruppen) == 1:
            eintraege = next(iter(gruppen.values()))
            kandidat, signale = eintraege[0]
            arten = ", ".join(sorted({s.art for s in signale if s.stark}))
            widerspruch = zahlenkonflikt(register, kandidat.text)
            if widerspruch:
                return Namenszuordnung(
                    register, rolle, dokument, INVALID, kandidat, signale,
                    f"starkes Signal: {arten}", konflikt=widerspruch,
                    fundstellen=[k.fundstelle for k, _ in eintraege],
                )
            return Namenszuordnung(
                register, rolle, dokument, BOUND, kandidat, signale,
                f"starkes Signal: {arten}",
                fundstellen=[k.fundstelle for k, _ in eintraege],
            )
        namen = sorted({k.text for k, _ in starke})
        return Namenszuordnung(
            register, rolle, dokument, AMBIGUOUS, None,
            [s for _, signale in starke for s in signale],
            f"{len(namen)} Tabellennamen mit starkem Signal: {namen[:4]}",
        )

    schwache = [(k, s) for k, s, _ in bewertet]
    if schwache:
        namen = sorted({k.text for k, _ in schwache})
        return Namenszuordnung(
            register, rolle, dokument, AMBIGUOUS, None,
            [s for _, signale in schwache for s in signale],
            f"nur schwache Signale fuer {namen[:4]}; Aehnlichkeit allein bindet nicht",
        )
    return Namenszuordnung(register, rolle, dokument, UNBOUND,
                           bewertung="kein Kandidat mit Signal")


def pruefe_konflikte(zuordnungen: list[Namenszuordnung]) -> list[Namenszuordnung]:
    """Widerspruechliche Evidenz markieren und dokumentieren (P3c)."""
    je_tabellenname: dict[str, set[str]] = {}
    for z in zuordnungen:
        if z.status != BOUND:
            continue
        je_tabellenname.setdefault(z.tabellenname.lower(), set()).add(z.register.lower())

    je_register: dict[tuple[str, str], set[str]] = {}
    for z in zuordnungen:
        if z.status != BOUND:
            continue
        je_register.setdefault((z.register.lower(), z.rolle), set()).add(z.tabellenname.lower())

    rollen_je_name: dict[str, set[str]] = {}
    for z in zuordnungen:
        if z.status == BOUND:
            rollen_je_name.setdefault(z.tabellenname.lower(), set()).add(z.rolle)

    for z in zuordnungen:
        if z.status != BOUND:
            continue
        andere = je_tabellenname.get(z.tabellenname.lower(), set()) - {z.register.lower()}
        if andere:
            z.status = INVALID
            z.konflikt = (f"Tabellenname {z.tabellenname!r} ist auch fuer "
                          f"{sorted(andere)} gebunden")
            continue
        if len(rollen_je_name.get(z.tabellenname.lower(), set())) > 1:
            z.status = INVALID
            z.konflikt = (f"Tabellenname {z.tabellenname!r} zugleich "
                          f"{sorted(rollen_je_name[z.tabellenname.lower()])}")
            continue
        mehrere = je_register.get((z.register.lower(), z.rolle), set())
        if len(mehrere) > 1:
            z.status = INVALID
            z.konflikt = f"Registername {z.register!r} zeigt auf {sorted(mehrere)}"
    return zuordnungen


def loese_dokument_auf(
    register: dict[str, str | list[str]],
    kandidaten_nach_tabelle: dict[str, list[Namenskandidat]],
    dokument: str,
) -> list[Namenszuordnung]:
    """Alle Registerfelder eines Dokuments gegen alle Tabellenkandidaten.

    `register` bildet Feldname auf Text oder Textliste ab
    (intervention/comparator/outcome), `kandidaten_nach_tabelle` die Tabelle auf
    ihre Kandidatenliste. Konflikte werden ueber **alle** Felder geprueft - nur
    so faellt derselbe Tabellenname fuer zwei Registerarme auf.
    """
    alle: list[Namenskandidat] = []
    for liste in kandidaten_nach_tabelle.values():
        alle.extend(liste)
    reihenfolge: list[str] = []
    for liste in kandidaten_nach_tabelle.values():
        for k in liste:
            if k.text not in reihenfolge:
                reihenfolge.append(k.text)

    felder: dict[str, list[str]] = {}
    for feld in ("intervention", "comparator", "outcome"):
        wert = register.get(feld, "")
        texte = [wert] if isinstance(wert, str) else list(wert or [])
        felder[feld] = [t.strip() for t in texte if t and t.strip()]
    arm_felder = [f for f in ("intervention", "comparator") if felder[f]]

    ergebnis: list[Namenszuordnung] = []
    for feld in ("intervention", "comparator", "outcome"):
        index = arm_felder.index(feld) if feld in arm_felder else 0
        for text in felder[feld]:
            ergebnis.append(loese_auf(text, feld, dokument, alle, index,
                                      len(arm_felder) or 1))
    return pruefe_konflikte(ergebnis)
