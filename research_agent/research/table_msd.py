"""Mittelwert/Streuungs-Zellen aus gerastertem PDF-Layout (Phase 3, S004).

Anlass (Phase 2D, Schritt 1): Der Textlayer verliert die Spaltenordnung einer
ANOVA-Tabelle. `pypdf` im Layoutmodus haelt sie. Dieses Modul liest daraus
M(SD)-Paare, ordnet sie ueber die x-Position ihrer Spalte zu und belegt jede
Zahl im gespeicherten Dokumenttext.

Ehrlichkeitsregeln (bewusst eng):

- Keine Interpretation. Es wird nicht entschieden, welche Spalte Behandlung
  und welche Kontrolle ist - das leistet die semantische Zuordnung.
- SD bleibt SD. Der Wert wird nie als Standardfehler ausgegeben; Kennzahlen,
  die SE erwarten, duerfen diese Zellen nicht ungeprueft verwenden.
- Kein Beleg, keine Zelle: ohne Fundstelle im Text bleibt ``zitat`` leer und
  ``offset`` -1. Die Zelle wird dann nicht als belegt gezaehlt.
- Mehrdeutiger Kopf, mehrdeutige Zelle: sind zwei Spaltenlabels gleich, bleibt
  ``arm`` leer. Der Spaltenindex bleibt erhalten - geraten wird nicht.
- Zahlen werden wie gedruckt gefuehrt (``mittelwert``/``streuung`` als Text)
  und zusaetzlich als Float angeboten (Komma und Unicode-Minus normalisiert).

Oeffentliches Modul: keine Abhaengigkeit auf geschuetzte Kerndateien ausser
den reinen Hilfsfunktionen ``_split_cols``/``_layout_header``/``_caption_re``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence, Tuple

from .table_extractor import _caption_re, _layout_header, _split_cols

__all__ = [
    "MsdZelle", "Spalte", "ist_paar", "spalten_aus_kopf", "msd_zellen",
    "msd_zellen_aus_pdf", "zahl",
]


_ZAHL = r"[\u2212-]?\d+(?:[.,]\d+)?"
PAAR_RE = re.compile(r"^(?P<m>%s)\s*\(\s*(?P<sd>%s)\s*\)$" % (_ZAHL, _ZAHL))


def zahl(text: str) -> Optional[float]:
    """Zahl aus dem Druckformat: Dezimalkomma, Unicode-Minus."""
    if text is None:
        return None
    roh = str(text).strip().replace("\u2212", "-").replace(",", ".")
    try:
        return float(roh)
    except ValueError:
        return None


def ist_paar(text: str) -> bool:
    return bool(PAAR_RE.match(str(text).strip()))


@dataclass(frozen=True)
class Spalte:
    start: int
    end: int
    label: str
    arm: str = ""      # Kopfanteil ueber der Messspalte, z. B. "Human"
    messung: str = ""  # Kopf der Messspalte, z. B. "M (SD)"
    gruppe_start: int = -1
    gruppe_ende: int = -1
    regel: str = ""
    eindeutig: bool = False


@dataclass
class MsdZelle:
    tabelle: str
    zeile: str
    arm: str
    spalte: int
    mittelwert: str
    streuung: str
    zitat: str = ""
    offset: int = -1
    gruppe_raw: str = ""
    gruppe_spanne: Tuple[int, int] = (-1, -1)
    spalte_spanne: Tuple[int, int] = (-1, -1)
    regel: str = ""
    eindeutig: bool = False

    @property
    def m(self) -> Optional[float]:
        return zahl(self.mittelwert)

    @property
    def sd(self) -> Optional[float]:
        return zahl(self.streuung)

    @property
    def belegt(self) -> bool:
        return bool(self.zitat) and self.offset >= 0

    def to_dict(self) -> dict:
        return {
            "tabelle": self.tabelle, "zeile": self.zeile, "arm": self.arm,
            "spalte": self.spalte, "mittelwert": self.mittelwert,
            "streuung": self.streuung, "streuung_art": "SD",
            "zitat": self.zitat, "offset": self.offset, "belegt": self.belegt,
            "gruppe_raw": self.gruppe_raw, "gruppe_spanne": list(self.gruppe_spanne),
            "spalte_spanne": list(self.spalte_spanne), "regel": self.regel,
            "eindeutig": self.eindeutig,
        }


def spalten_aus_kopf(kopf_zeilen: Sequence[Sequence[Tuple[int, int, str]]]
                     ) -> List[Spalte]:
    """Spaltenlabels aus mehreren Kopfzeilen zusammensetzen.

    Die letzte Kopfzeile traegt die Messspalten (``M (SD)``); jede fruehere
    Kopfzeile liefert das Label, das ueber dieser Spalte steht (x-Ueberlappung,
    je Zeile das beste). Ergebnis z. B. ``Human / M (SD)``. Ohne Ueberlappung
    bleibt der Kopf der Messspalte allein stehen - dann ist der Arm unbekannt
    und ``arm`` bleibt in der Zelle leer.
    """
    if not kopf_zeilen:
        return []
    basis = list(kopf_zeilen[-1])
    spalten: List[Spalte] = []
    for start, ende, mess_label in basis:
        labels = [mess_label]
        breite = max(ende - start, 1)
        for frueher in reversed(list(kopf_zeilen[:-1])):
            bestes, beste_ueberlappung = "", 0
            for s2, e2, text2 in frueher:
                ueberlappung = min(ende, e2) - max(start, s2)
                # Bezug ist das schmalere Intervall: ein kurzes Label ("AI")
                # deckt eine breite Messspalte nur teilweise ab und ist
                # trotzdem ihr Kopf; ein breites Label muss die Messspalte
                # ueberwiegend treffen, sonst gehoert es zur Nachbarspalte.
                bezug = min(breite, max(e2 - s2, 1))
                if ueberlappung > beste_ueberlappung and ueberlappung >= 0.5 * bezug:
                    bestes, beste_ueberlappung = text2, ueberlappung
            if bestes and bestes not in labels and not ist_paar(bestes):
                labels.insert(0, bestes)
        spalten.append(Spalte(start, ende, " / ".join(labels),
                              arm=" / ".join(labels[:-1]), messung=mess_label))
    return spalten


def _deckung(label: Tuple[int, int], ziel: Tuple[int, int]) -> Tuple[float, str]:
    """Wie gut deckt ein Label die Zielspanne - und nach welcher Regel."""
    s, e = label
    zs, ze_ = ziel
    breite = max(ze_ - zs, 1)
    ueber = min(ze_, e) - max(zs, s)
    if e <= ze_ and s >= zs:
        return 1.0, "label liegt innerhalb der messspalte"
    if ueber <= 0:
        return 0.0, "keine ueberlappung"
    anteil = ueber / breite
    return anteil, "ueberlappung %.0f %% der messspalte" % (100 * anteil)


def hierarchie(kopf_zeilen: Sequence[Sequence[Tuple[int, int, str]]],
               paar_intervalle: Sequence[Tuple[int, int]]) -> List[Spalte]:
    """Spaltenhierarchie aus mehreren Kopfzeilen und den beobachteten Paaren.

    Die Messebene wird geometrisch bestimmt: die Kopfzeile, deren Zellen die
    Intervalle der tatsaechlich gefundenen M(SD)-Paare am besten abdecken -
    nicht einfach die letzte Kopfzeile (die ist bei S004 ein Superscript-
    Fragment). Uebergeordnete Labels werden anschliessend aus den uebrigen
    Kopfzeilen uebernommen, wenn sie die Messspalte enthalten oder zur Haelfte
    decken. Bleibt ein Label mehrdeutig, traegt die Spalte keinen Arm.
    """
    if not kopf_zeilen or not paar_intervalle:
        return []
    basis_idx, basis_score = 0, -1.0
    for idx, zeile in enumerate(kopf_zeilen):
        summe = 0.0
        for ps, pe in paar_intervalle:
            bestes = 0.0
            for s, e, _ in zeile:
                ueber = min(pe, e) - max(ps, s)
                if ueber > 0:
                    bestes = max(bestes, ueber / max(pe - ps, 1))
            summe += bestes
        score = summe / max(len(paar_intervalle), 1)
        if score > basis_score:
            basis_idx, basis_score = idx, score

    spalten: List[Spalte] = []
    for s, e, mess in kopf_zeilen[basis_idx]:
        treffer = []
        for zidx, zeile in enumerate(kopf_zeilen):
            if zidx == basis_idx:
                continue
            bestes = None
            for s2, e2, text2 in zeile:
                deckung, regel = _deckung((s2, e2), (s, e))
                if deckung >= 0.5 and (bestes is None or deckung > bestes[3]):
                    bestes = (text2, s2, e2, deckung, regel)
            if bestes and _arm_tauglich(bestes[0]):
                treffer.append(bestes)
        arm = " / ".join(t[0] for t in treffer)
        # Steht ueber der Messspalte keine Gruppe, benennt das Basislabel
        # selbst den Arm ("Human", "AI") - sofern es kein Messmuster ist.
        # Traegt es beides in einer Zelle ("Human M (SD)"), ist der Teil vor
        # dem Messmuster der Arm.
        if not arm:
            vor_muster = re.split(r"M\s*\(\s*SD\s*\)", mess)[0].strip(" -/")
            if _arm_tauglich(vor_muster):
                arm = vor_muster
        spalten.append(Spalte(
            start=s, end=e, label=" / ".join([t[0] for t in treffer] + [mess]),
            arm=arm, messung=mess,
            # Ohne Gruppenzeile sitzt der Armname in der Messspaltenzelle
            # selbst - dann ist deren Spanne auch die Gruppenspanne.
            gruppe_start=treffer[0][1] if treffer else s,
            gruppe_ende=treffer[0][2] if treffer else e,
            regel=treffer[0][4] if treffer else "arm aus der messspaltenzelle",
        ))
    return spalten


def _spalte_fuer(start: int, ende: int, spalten: Sequence[Spalte]) -> int:
    """Index der Spalte mit der groessten x-Ueberlappung, sonst -1."""
    bester, beste = -1, 0
    for idx, sp in enumerate(spalten):
        ueberlappung = min(ende, sp.end) - max(start, sp.start)
        if ueberlappung > beste:
            bester, beste = idx, ueberlappung
    return bester


def _arm_tauglich(label: str) -> bool:
    """Ein Armlabel muss ein Wort sein, kein Ziffernfragment.

    Layout-Fragmente wie ``2 / Study 12`` entstehen aus Superscripts und
    Zeilennummern. Sie sehen wie ein Label aus, benennen aber keinen Arm -
    lieber leer als falsch.
    """
    label = (label or "").strip()
    if not label or len(label) > 40:
        return False
    # Superscript-Reste kleben an einem Buchstaben ("Study12", "\u03b72");
    # "Study 1" mit Leerzeichen ist dagegen ein normaler Armname.
    if re.search(r"[A-Za-z]\d", label):
        return False
    if re.search(r"M\s*\(\s*SD\s*\)", label):
        return False
    return re.search(r"[A-Za-z]{2,}", label) is not None


def _einheitslabel(spalten: Sequence[Spalte]) -> List[str]:
    """Armlabel je Spalte - leer, wenn es fehlt oder nicht eindeutig ist."""
    zaehlung = {}
    for sp in spalten:
        if _arm_tauglich(sp.arm):
            zaehlung[sp.arm] = zaehlung.get(sp.arm, 0) + 1
    return [sp.arm if zaehlung.get(sp.arm) == 1 and _arm_tauglich(sp.arm)
            else "" for sp in spalten]


def _beleg(text: str, mittelwert: str, streuung: str) -> Tuple[str, int]:
    """Fundstelle des Paares im gespeicherten Text (Whitespace-tolerant)."""
    if not text:
        return "", -1
    muster = (re.escape(mittelwert) + r"\s*\(\s*" + re.escape(streuung)
              + r"\s*\)")
    treffer = re.search(muster, text)
    if not treffer:
        return "", -1
    return treffer.group(0), treffer.start()


def _caption(text: str) -> str:
    m = _caption_re.match(text)
    if not m:
        return ""
    titel = (m.group("title") or "").strip()
    kennung = "%s %s" % (m.group("label"), m.group("num"))
    return "%s. %s" % (kennung, titel) if titel else kennung


def _kopf_verdacht(zellen: Sequence[Tuple[int, int, str]]) -> bool:
    """Spaltenkopf auch dann, wenn er wenige Zellen hat.

    ``_layout_header`` verlangt drei Woerter - die Armzeile ``Human   AI``
    hat zwei. Kriterien hier: zwei bis sechs kurze Zellen, hoechstens vier
    Ziffern, kein Satzende. Lange Prosa faellt damit heraus.
    """
    # Breite Tabellen haben viele Spalten (S004: zehn in einer Kopfzeile);
    # die Zellenzahl allein sagt nichts ueber Prosa aus.
    if not 2 <= len(zellen) <= 12:
        return False
    if any(len(text) > 20 for _, _, text in zellen):
        return False
    gesamt = " ".join(text for _, _, text in zellen)
    if gesamt.strip()[-1:] in ".?!:":
        return False
    if any(text.strip().isdigit() for _, _, text in zellen):
        # Reine Zahlen sind Datenspalten oder Fussnoten, kein Kopf.
        return False
    return sum(ch.isdigit() for ch in gesamt) <= 4


def msd_zellen(layout: str, text: str = "") -> List[MsdZelle]:
    """Alle M(SD)-Zellen einer Layoutseite.

    ``layout`` ist der Layouttext (pypdf), ``text`` der gespeicherte
    Dokumenttext fuer den Zitatbeleg. Ohne ``text`` bleiben Zellen unbelegt.
    """
    # Erster Durchlauf: Kopfzeilen und Datenzeilen je Tabelle sammeln. Die
    # Messebene laesst sich erst bestimmen, wenn die Paarintervalle bekannt
    # sind - deshalb zwei Durchgaenge und keine "letzte Kopfzeile"-Regel.
    abschnitte: List[tuple] = []
    caption = ""
    kopf: List[Sequence[Tuple[int, int, str]]] = []
    daten: List[tuple] = []
    for roh in layout.splitlines():
        if _caption_re.match(roh):
            if caption or kopf or daten:
                abschnitte.append((caption, kopf, daten))
            caption = _caption(roh)
            kopf, daten = [], []
            continue
        zellen = _split_cols(roh)
        if not zellen:
            continue
        paare = [z for z in zellen if ist_paar(z[2])]
        if paare:
            daten.append((zellen, paare))
        elif _layout_header(roh) or _kopf_verdacht(zellen):
            kopf.append(zellen)
        elif roh.strip() and len(roh.strip()) > 80 and roh.strip()[-1] in ".?!":
            # Prosa beendet den Kopf: was danach kommt, ist keine Tabelle.
            kopf = []
    abschnitte.append((caption, kopf, daten))

    ergebnis: List[MsdZelle] = []
    for caption, kopf_zeilen, datenzeilen in abschnitte:
        if not datenzeilen:
            continue
        intervalle = [(s, e) for _, paare in datenzeilen for s, e, _ in paare]
        spalten = hierarchie(kopf_zeilen, intervalle)
        zaehlung: dict = {}
        for sp in spalten:
            if sp.arm:
                zaehlung[sp.arm] = zaehlung.get(sp.arm, 0) + 1
        for zellen, paare in datenzeilen:
            zeilen_label = " ".join(z[2] for z in zellen if not ist_paar(z[2])).strip()
            for start, ende, wert in paare:
                m = PAAR_RE.match(wert)
                if not m:
                    continue
                idx = _spalte_fuer(start, ende, spalten) if spalten else -1
                sp = spalten[idx] if 0 <= idx < len(spalten) else None
                # Ein Arm ist nur gueltig, wenn er in dieser Tabelle genau
                # einmal vorkommt - sonst ist die Spalte nicht zuordenbar.
                eindeutig = bool(sp and sp.arm and zaehlung.get(sp.arm) == 1)
                beleg, offset = _beleg(text, m.group("m"), m.group("sd"))
                ergebnis.append(MsdZelle(
                    tabelle=caption,
                    zeile=zeilen_label,
                    arm=sp.arm if eindeutig else "",
                    spalte=idx,
                    mittelwert=m.group("m"),
                    streuung=m.group("sd"),
                    zitat=beleg,
                    offset=offset,
                    gruppe_raw=sp.arm if sp else "",
                    gruppe_spanne=((sp.gruppe_start, sp.gruppe_ende) if sp else (-1, -1)),
                    spalte_spanne=((sp.start, sp.end) if sp else (-1, -1)),
                    regel=sp.regel if sp else "",
                    eindeutig=eindeutig,
                ))
    return ergebnis


def msd_zellen_aus_pdf(pdf_pfad: str, text: str = "",
                       max_seiten: int = 20) -> List[MsdZelle]:
    """Layoutlesung ueber die ersten ``max_seiten`` Seiten eines PDFs."""
    try:
        from pypdf import PdfReader
    except Exception:  # noqa: BLE001 - ohne pypdf keine Layoutlesung
        return []
    try:
        reader = PdfReader(str(pdf_pfad))
    except Exception:  # noqa: BLE001 - defektes PDF: keine Zellen, kein Absturz
        return []
    zellen: List[MsdZelle] = []
    for seite in list(reader.pages)[:max_seiten]:
        try:
            layout = seite.extract_text(extraction_mode="layout") or ""
        except Exception:  # noqa: BLE001
            continue
        zellen.extend(msd_zellen(layout, text))
    return zellen
