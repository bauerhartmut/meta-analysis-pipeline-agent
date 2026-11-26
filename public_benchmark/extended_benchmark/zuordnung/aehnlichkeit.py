"""Getrennte Aehnlichkeitssignale fuer die Namensaufloesung (Auftrag P3b).

Jedes Signal ist einzeln benannt, einzeln pruefbar und traegt seine Fundstelle.
`stark` heisst: das Signal kann allein eine Bindung tragen. `stark=False` heisst:
es darf nur bestaetigen (Position, Gruppengroesse, schwache Token-Ueberlappung).

Kein Referenzwert, keine Netz- oder Modellaufrufe.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Generische Woerter, die eine Gruppe benennen, aber keinen Arm unterscheiden.
# Sie werden nur entfernt, wenn danach noch ein unterscheidendes Wort bleibt.
GENERISCH = {
    "group", "groups", "arm", "arms", "condition", "conditions", "study",
    "studies", "trial", "trials", "branch", "cohort", "category", "categories",
    "subgroup", "subgroups", "participants", "patients", "subjects",
    # Mengen- und Einheitenwoerter: sie sagen, wie gemessen wurde, nicht was.
    "intake", "consumption", "servings", "serving", "pieces", "piece",
    "amount", "amounts", "frequency", "daily", "per", "day", "week",
    "month", "year", "baseline", "followup", "change", "total", "mean",
    # Masseinheiten: "Dose (mg)" ist ein Spaltenkopf, kein Armname.
    "dose", "doses", "mg", "ml", "dl", "kg", "iu", "ug", "mmol", "l",
}

# Reine Rollenbezeichnungen. Sie sind untereinander synonym, aber nicht
# generisch: "control" allein ist ein gueltiger Armname.
ROLLEN_SYNONYME = {
    "comparator": {
        "control", "controls", "comparator", "comparison", "usual care",
        "standard care", "routine care", "no intervention", "placebo", "sham",
        "waitlist", "waiting list", "inactive", "untreated", "non intervention",
    },
    "intervention": {
        "intervention", "experimental", "treatment", "active", "treated",
        "supplemented", "supplement", "program", "programme", "training",
    },
}

# Schreibvarianten, die denselben Begriff meinen.
VARIANTEN = {
    "behavior": "behaviour", "behaviors": "behaviour", "tumor": "tumour",
    "tumors": "tumour", "anemia": "anaemia", "hemoglobin": "haemoglobin",
    "randomized": "randomised", "organization": "organisation",
    "counseling": "counselling", "modeling": "modelling", "aging": "ageing",
    "pediatric": "paediatric", "fiber": "fibre", "liter": "litre",
}

MIN_TOKEN_LAENGE = 3


@dataclass(frozen=True)
class Signal:
    """Ein einzelnes Aehnlichkeitssignal zwischen zwei Namen."""

    art: str
    wert: float
    stark: bool
    detail: str

    def als_dict(self) -> dict:
        return {"art": self.art, "wert": round(self.wert, 3), "stark": self.stark,
                "detail": self.detail}


def _grundform(wort: str) -> str:
    """Grober Stamm: Schreibvarianten, Pluralendung, doppelte Konsonanten."""
    wort = VARIANTEN.get(wort, wort)
    if len(wort) > 4 and wort.endswith("ies"):
        wort = wort[:-3] + "y"
    elif len(wort) > 4 and wort.endswith("es") and wort[-3] in "sxzv":
        wort = wort[:-2]
    elif len(wort) > MIN_TOKEN_LAENGE and wort.endswith("s") and not wort.endswith("ss"):
        wort = wort[:-1]
    if len(wort) > 5 and wort.endswith("ing"):
        wort = wort[:-3]
    return wort


def tokenisiere(text: str) -> list[str]:
    """Kleingeschriebene Inhaltstoken ohne Generika, in Textreihenfolge."""
    roh = re.findall(r"[A-Za-zÄÖÜäöüß]{2,}", (text or "").lower())
    roh = [VARIANTEN.get(w, w) for w in roh]
    inhalt = [w for w in roh if w not in GENERISCH]
    return [_grundform(w) for w in (inhalt or roh)]


def normalisiere(text: str) -> str:
    """Normalisierte Bezeichnung: Kleinschreibung, Klammern weg, Generika weg."""
    text = re.sub(r"\([^)]*\)", " ", (text or "").lower())
    text = re.sub(r"[^a-zäöüß0-9]+", " ", text)
    token = [w for w in text.split() if w]
    inhalt = [w for w in token if w not in GENERISCH]
    return " ".join(_grundform(w) for w in (inhalt or token))


def _ist_reine_rolle(text: str) -> str:
    """Rolle, wenn der ganze Name nur eine Rollenbezeichnung ist."""
    sauber = " ".join(re.findall(r"[a-zäöüß]+", (text or "").lower()))
    for rolle, namen in ROLLEN_SYNONYME.items():
        if sauber in namen:
            return rolle
    return ""


def rolle_aus_name(text: str) -> str:
    """Oeffentliche Abfrage: Rolle, wenn der ganze Name nur eine Rollenbezeichnung ist."""
    return _ist_reine_rolle(text)


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _ueberdeckung(a: set[str], b: set[str]) -> float:
    """Anteil der Token des kuerzeren Namens, die im anderen vorkommen."""
    if not a or not b:
        return 0.0
    klein, gross = (a, b) if len(a) <= len(b) else (b, a)
    return len(klein & gross) / len(klein)


def _akronym(text: str) -> str:
    woerter = re.findall(r"[A-Za-zÄÖÜäöüß]+", text or "")
    return "".join(w[0] for w in woerter).lower()


def signale(register: str, kandidat: str) -> list[Signal]:
    """Alle Aehnlichkeitssignale zwischen Registername und Tabellenname."""
    ergebnis: list[Signal] = []
    reg_norm, kand_norm = normalisiere(register), normalisiere(kandidat)
    if not reg_norm or not kand_norm:
        return ergebnis

    if reg_norm == kand_norm:
        ergebnis.append(Signal("normalisiert", 1.0, True,
                               f"identisch nach Normalisierung: {reg_norm!r}"))
    elif reg_norm.replace(" ", "") == kand_norm.replace(" ", ""):
        ergebnis.append(Signal("normalisiert", 0.95, True,
                               "identisch ohne Leerzeichen"))

    rolle_reg, rolle_kand = _ist_reine_rolle(register), _ist_reine_rolle(kandidat)
    if rolle_reg and rolle_reg == rolle_kand:
        ergebnis.append(Signal("synonym", 0.9, True,
                               f"beide reine Rollenbezeichnung {rolle_reg!r}"))

    reg_token, kand_token = set(tokenisiere(register)), set(tokenisiere(kandidat))
    jaccard = _jaccard(reg_token, kand_token)
    ueberdeckung = _ueberdeckung(reg_token, kand_token)
    if jaccard:
        ergebnis.append(Signal("token", jaccard, jaccard >= 0.75,
                               f"Jaccard {jaccard:.2f} auf {sorted(reg_token & kand_token)}"))
    if ueberdeckung == 1.0 and len(reg_token & kand_token) >= 2 and reg_token != kand_token:
        ergebnis.append(Signal("teilmenge", 0.85, True,
                               f"{len(reg_token & kand_token)} Token vollstaendig enthalten"))

    kurz = re.sub(r"[^a-z]", "", (kandidat or "").lower())
    if 2 <= len(kurz) <= 6 and _akronym(register).startswith(kurz):
        ergebnis.append(Signal("abkuerzung", 0.85, True,
                               f"{kandidat!r} ist Akronym von {register!r}"))
    kurz_reg = re.sub(r"[^a-z]", "", (register or "").lower())
    if 2 <= len(kurz_reg) <= 6 and _akronym(kandidat).startswith(kurz_reg):
        ergebnis.append(Signal("abkuerzung", 0.85, True,
                               f"{register!r} ist Akronym von {kandidat!r}"))

    reg_klein = f" {normalisiere_roh(register)} "
    kand_klein = f" {normalisiere_roh(kandidat)} "
    if reg_klein.strip() and reg_klein in kand_klein and len(reg_klein.split()) >= 3:
        ergebnis.append(Signal("querverweis", 0.8, True,
                               f"Registername vollstaendig im Tabellennamen enthalten"))
    elif kand_klein.strip() and kand_klein in reg_klein and len(kand_klein.split()) >= 3:
        ergebnis.append(Signal("querverweis", 0.8, True,
                               f"Tabellenname vollstaendig im Registernamen enthalten"))

    if reg_token and kand_token and reg_token != kand_token:
        if _grundform(" ".join(sorted(reg_token)).split()[0]) == \
                _grundform(" ".join(sorted(kand_token)).split()[0]):
            ergebnis.append(Signal("sprachvariante", 0.4, False,
                                   "gleiches fuehrendes Stammwort"))
    return ergebnis


def zahlen(text: str) -> set[str]:
    """Zahlen im Namen, normalisiert ("500,0" und "500" sind gleich)."""
    roh = re.findall(r"\d+(?:[.,]\d+)?", text or "")
    return {z.replace(",", ".").rstrip("0").rstrip(".") or "0" for z in roh}


def zahlenkonflikt(register: str, kandidat: str) -> str:
    """Widerspruch, wenn beide Namen Zahlen nennen und keine gemeinsam ist.

    "naproxen 500 mg" und "Naproxen 1000 mg" meinen nicht denselben Arm, auch
    wenn alle Woerter passen. Ohne Zahlen auf einer Seite gibt es keinen
    Widerspruch - dann entscheidet die Struktur.
    """
    links, rechts = zahlen(register), zahlen(kandidat)
    fremd = rechts - links
    # Der Tabellenname darf praeziser sein (mehr Zahlen), aber keine fremde
    # Zahl nennen: "naproxen 500 mg" ist nicht "Naproxen 1000 mg".
    if links and rechts and fremd:
        return f"Zahlenkonflikt: Tabelle nennt {sorted(fremd)}, Register {sorted(links)}"
    return ""


def normalisiere_roh(text: str) -> str:
    """Nur Kleinschreibung und Satzzeichen, ohne Generika-Entfernung."""
    text = re.sub(r"\([^)]*\)", " ", (text or "").lower())
    return " ".join(re.findall(r"[a-zäöüß0-9]+", text))


def positionssignal(rolle: str, index: int, anzahl: int) -> Signal:
    """Positionsrolle als **bestaetigende** Evidenz (erster/letzter Arm)."""
    if anzahl < 2:
        return Signal("position", 0.0, False, "nur ein Arm, Position sagt nichts")
    if rolle == "intervention" and index == 0:
        return Signal("position", 0.3, False, "Intervention steht an erster Stelle")
    if rolle == "comparator" and index == anzahl - 1:
        return Signal("position", 0.3, False, "Comparator steht an letzter Stelle")
    return Signal("position", 0.0, False, f"Position {index + 1} von {anzahl} passt nicht zur Rolle")


def gruppengroessensignal(n_register: int | None, n_kandidat: int | None) -> Signal:
    """Gleiche Fallzahl als **bestaetigende** Evidenz. Ohne Zahlen: wertlos."""
    if not n_register or not n_kandidat:
        return Signal("gruppengroesse", 0.0, False, "keine Fallzahl bekannt")
    if n_register == n_kandidat:
        return Signal("gruppengroesse", 0.3, False, f"Fallzahl {n_register} stimmt ueberein")
    return Signal("gruppengroesse", 0.0, False,
                  f"Fallzahl {n_register} vs {n_kandidat} passt nicht")
