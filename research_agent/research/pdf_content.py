"""Content-Stream-Geometrie fuer M(SD)-Tabellen (Phase E3).

Anlass: Der pypdf-Visitor (``table_msd.geo_zeilen``) ist keine verlustfreie
Sicht. Fehlt einer Zahlenzeile das Label auf derselben Grundlinie, fasst er
die ganze Zeile zu einem Textstueck zusammen und die Spaltenzuordnung geht
verloren (S004: 7 Zeilen je Tabelle). Der Content-Stream enthaelt dagegen
jede ``Tj``/``TJ``-Operation mit Textmatrix; Breiten kommen aus ``/Widths``,
nicht aus einer Schaetzung.

Dieses Modul ist die **lesende** Umsetzung von Phase E2. Es aendert keinen
bestehenden Pfad: ``table_msd.msd_zellen`` und
``table_msd.msd_zellen_geometrisch`` bleiben unveraendert. Der neue Pfad wird
nur explizit aufgerufen.

Ehrlichkeitsregeln:

- Faktorebene nur ueber einen Residualtest (Labelmitte gegen Gruppenmitte)
  mit dokumentiertem Abstand zur zweitbesten Gruppe. Ohne Trennschaerfe
  bleibt der Faktor leer.
- Zeilenlabel nur, wenn es auf der Grundlinie steht oder als zweizeilige
  Zelle **symmetrisch** um die Zahlenzeile liegt (eine Zeilenhoehe, gleiche
  Tiefe oben und unten). Eine einseitige Zeile daneben ist kein Label: sie
  ist von der Fortsetzung einer Nachbarzeile nicht zu unterscheiden.
- Keine Zuordnung ohne Geometrie: Slot, Gruppe und Label brauchen x- bzw.
  y-Naehe innerhalb der dokumentierten Toleranz. Mehrdeutig bleibt mehrdeutig
  und traegt einen Abstentionsgrund.
- Die Struktur ist ANOVA-spezifisch (``Partial``-Spalte, ``F``-Spalte). Wird
  sie nicht erkannt, entstehen Zellen ohne Faktor und Stufe - mit Grund,
  nicht mit geratenem Wert.
"""

from __future__ import annotations

import math
import re
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from .table_extractor import _caption_re
from .table_msd import (
    GEO_SLOT_TOLERANZ,
    GEO_ZEILEN_TOLERANZ,
    PAAR_RE,
    GeoZelle,
    _beleg,
    _caption,
    geo_bloecke,
    ist_paar,
)

__all__ = [
    "content_operationen", "zeilen_bilden", "paare_der_zeile",
    "gruppen_aus_armzeile", "zeilenlabel_bestimmen", "seite_analysieren",
    "msd_zellen_contentstream",
]

# Residualtest Faktorlabel -> Gruppenmitte. 6 pt sind bewusst grosszuegig:
# in S004 liegt die richtige Zuordnung bei 1,26-3,60 pt.
GRUPPEN_TOLERANZ = 6.0
# Zusatzbedingung (verschaerfend, nicht lockernd): die zweitbeste Gruppe muss
# deutlich weiter weg sein. In S004 sind es ueber 160 pt.
GRUPPEN_MINDESTABSTAND = 20.0
# Eine Zeilenhoehe. S004: 5,64-5,76 pt Abstand zur Zahlenzeile.
LABEL_ZEILE_MAX = 9.0
# Zwei Zeilen eines umgebrochenen Labels liegen eine Zeilenhoehe auseinander.
LABEL_ZEILENABSTAND_MAX = 14.0
# Symmetrie der beiden Labelzeilen um die Zahlenzeile.
LABEL_SYMMETRIE_TOLERANZ = 2.0
# Sehr kurze Stuecke ("F", "2") sind keine Faktorlabels.
FAKTORLABEL_MINDESTLAENGE = 4
# Ohne Caption: Faktorlabels stehen hoechstens so weit ueber der Armlabel-Zeile.
# S004: 6-24 pt; der Wert deckt vier Zeilenhoehen ab.
KOPF_BAND_MAX = 45.0

# Reste ohne Wortsinn: Klammern, Ziffern, Sternchen, Minus.
_REST_RE = re.compile(r"^[\(\*\d.,\s\u2212\-]+\)?$")
# Ein Bindestrich als eigenes Stueck ist ein Trenner im Zelltext
# ("Attribution - Social Cause") und bleibt im Label erhalten; Sternchen und
# Ziffern dagegen sind Fussnoten- und Superscriptreste.
_DASH_RE = re.compile(r"^[\u2212-]$")

_IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)


# --------------------------------------------------------------------------
# Content-Stream: Textoperationen mit Position und Matrix
# --------------------------------------------------------------------------

def _mmul(a, b):
    """6-Tupel-Matrixmultiplikation in PDF-Reihenfolge (row vector)."""
    return (
        a[0] * b[0] + a[1] * b[2],
        a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2],
        a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4],
        a[4] * b[1] + a[5] * b[3] + b[5],
    )


def _anwenden(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def _uebersetze(m):
    return (1.0, 0.0, 0.0, 1.0, m[0], m[1])


def _zahl(operand) -> float:
    try:
        return float(operand)
    except (TypeError, ValueError):
        return 0.0


def content_operationen(reader, seite) -> Tuple[List[dict], int]:
    """Textoperationen einer Seite plus Zaehler der ``Do``-Operationen.

    Je Operation: Operator, Text, TJ-Elemente, x, y, Font, Fontgroesse,
    effektive Groesse (Matrixskalierung) und Textmatrix. Text in Form-
    XObjects (``Do``) wird nicht gelesen und deshalb gezaehlt.
    """
    from pypdf.generic import ContentStream

    ergebnis: List[dict] = []
    do_anzahl = 0
    try:
        cs = ContentStream(seite.get_contents(), reader)
    except Exception:  # noqa: BLE001 - defekte Seite: keine Operationen
        return ergebnis, do_anzahl

    ctm = _IDENT
    stack: List[Tuple[float, ...]] = []
    tm = tlm = _IDENT
    font_size = 0.0
    font_name = ""
    leading = 0.0

    for operanden, operator in cs.operations:
        op = operator.decode("latin-1") if isinstance(operator, bytes) else str(operator)
        if op == "q":
            stack.append(ctm)
        elif op == "Q":
            ctm = stack.pop() if stack else _IDENT
        elif op == "cm" and len(operanden) >= 6:
            ctm = _mmul(tuple(_zahl(o) for o in operanden[:6]), ctm)
        elif op == "Do":
            do_anzahl += 1
        elif op == "BT":
            tm = tlm = _IDENT
        elif op == "Tf" and len(operanden) >= 2:
            font_name = str(operanden[0])
            font_size = _zahl(operanden[1])
        elif op == "TL" and operanden:
            leading = _zahl(operanden[0])
        elif op == "Td" and len(operanden) >= 2:
            tlm = _mmul(_uebersetze((_zahl(operanden[0]), _zahl(operanden[1]))), tlm)
            tm = tlm
        elif op == "TD" and len(operanden) >= 2:
            tx, ty = _zahl(operanden[0]), _zahl(operanden[1])
            leading = -ty
            tlm = _mmul(_uebersetze((tx, ty)), tlm)
            tm = tlm
        elif op == "Tm" and len(operanden) >= 6:
            tm = tlm = tuple(_zahl(o) for o in operanden[:6])
        elif op == "T*":
            tlm = _mmul(_uebersetze((0.0, -leading)), tlm)
            tm = tlm
        elif op in ("Tj", "TJ", "'", '"'):
            if op in ("'", '"'):
                tlm = _mmul(_uebersetze((0.0, -leading)), tlm)
                tm = tlm
            if op == "TJ" and operanden:
                elemente = []
                for teil in operanden[0]:
                    if isinstance(teil, (int, float)) or hasattr(teil, "as_numeric"):
                        try:
                            elemente.append({"kerning": float(teil)})
                            continue
                        except (TypeError, ValueError):
                            pass
                    elemente.append({"text": str(teil)})
                text = "".join(e.get("text", "") for e in elemente)
            else:
                text = str(operanden[-1]) if operanden else ""
                elemente = [{"text": text}]
            m = _mmul(tm, ctm)
            x, y = _anwenden(m, 0.0, 0.0)
            skala = math.hypot(m[0], m[1]) or 1.0
            ergebnis.append({
                "operator": op,
                "text": text,
                "elemente": elemente,
                "x": round(x, 2),
                "y": round(y, 2),
                "font": font_name,
                "groesse": round(font_size, 3),
                "effektiv": round(font_size * skala, 3),
                "matrix": [round(v, 4) for v in m],
            })
            # Show-Operatoren verschieben die Textmatrix nur um die
            # Glyphenbreite; fuer Startpositionen der Folgeoperationen ist die
            # Zeilenmatrix massgeblich.
            tm = tlm
    return ergebnis, do_anzahl


def font_breiten(font_dict) -> Optional[Dict[int, float]]:
    """Zeichenbreiten (1/1000 em) als {code: breite} oder ``None``."""
    try:
        widths = font_dict.get("/Widths")
        first = font_dict.get("/FirstChar")
        if widths is None or first is None:
            return None
        return {int(first) + i: float(w) for i, w in enumerate(widths)}
    except Exception:  # noqa: BLE001
        return None


def _breite(op: dict, fonts) -> float:
    """Breite einer Show-Operation in pt; -1.0, wenn die Metrik fehlt."""
    font = fonts.get(op["font"]) if fonts is not None else None
    tabelle = font_breiten(font) if font is not None else None
    if not tabelle:
        return -1.0
    einheit = op["effektiv"] / 1000.0
    summe = 0.0
    for element in op["elemente"]:
        if "kerning" in element:
            summe -= element["kerning"] * einheit
            continue
        for zeichen in element.get("text", ""):
            summe += tabelle.get(ord(zeichen), 0.0) * einheit
    return summe


# --------------------------------------------------------------------------
# Zeilen, Paare, Gruppen
# --------------------------------------------------------------------------

def zeilen_bilden(ops: Sequence[dict],
                  toleranz: float = GEO_ZEILEN_TOLERANZ) -> List[dict]:
    """Textoperationen ueber y zu Zeilen gruppieren (aufsteigend nach x)."""
    sortiert = sorted(ops, key=lambda o: (-o["y"], o["x"]))
    zeilen: List[dict] = []
    for op in sortiert:
        if zeilen and abs(zeilen[-1]["y"] - op["y"]) <= toleranz:
            zeilen[-1]["stuecke"].append(op)
        else:
            zeilen.append({"y": op["y"], "stuecke": [op]})
    for zeile in zeilen:
        zeile["stuecke"].sort(key=lambda o: o["x"])
        zeile["text"] = " ".join(o["text"] for o in zeile["stuecke"]).strip()
    return zeilen


def paare_der_zeile(stuecke: Sequence[dict]) -> List[dict]:
    """M(SD)-Paare einer Zeile, auch wenn ``M`` und ``(SD)`` getrennt stehen."""
    paare: List[dict] = []
    i = 0
    while i < len(stuecke):
        text = stuecke[i]["text"].strip()
        if not text:
            i += 1
            continue
        if ist_paar(text):
            paare.append({"x": stuecke[i]["x"], "wert": text, "stuecke": [i]})
            i += 1
            continue
        j = i + 1
        while j < len(stuecke) and not stuecke[j]["text"].strip():
            j += 1
        if j < len(stuecke):
            zusammen = "%s %s" % (text, stuecke[j]["text"].strip())
            if ist_paar(zusammen):
                # x des zahlentragenden Stuecks, nicht des Leerzeichens.
                paare.append({"x": stuecke[i]["x"], "wert": zusammen.strip(),
                              "stuecke": [i, j]})
                i = j + 1
                continue
        i += 1
    return paare


def gruppen_aus_armzeile(stuecke: Sequence[dict]) -> List[List[dict]]:
    """Spaltengruppen aus einer ANOVA-Kopfzeile.

    Eine Gruppe endet nach dem Stueck, das auf ``Partial`` folgt (das ist die
    eta-Spalte). ``Partial`` ist als Text lesbar; das eta-Zeichen ist in der
    Type0-Schrift als Steuerzeichen kodiert und als Merkmal unbrauchbar.
    """
    gruppen: List[List[dict]] = []
    aktuell: List[dict] = []
    schliessen = False
    for stueck in stuecke:
        if not stueck["text"].strip():
            continue
        aktuell.append(stueck)
        if schliessen:
            gruppen.append(aktuell)
            aktuell = []
            schliessen = False
        elif "Partial" in stueck["text"]:
            schliessen = True
    if aktuell:
        gruppen.append(aktuell)  # unvollstaendig - wird als solche markiert
    return gruppen


def _gruppe_info(gruppen: Sequence[Sequence[dict]]) -> List[dict]:
    """Gruppengeometrie und Stufen einer Kopfzeile.

    Stufen sind die Stuecke **vor** der F-Spalte. Eine Gruppe ohne F-Spalte
    (Interaktion) hat keine Stufen; ihre Spalte traegt nur F und eta.
    """
    info: List[dict] = []
    for index, mitglieder in enumerate(gruppen, start=1):
        texte = [m["text"].strip() for m in mitglieder]
        f_index = next((j for j, t in enumerate(texte)
                        if t == "F" or t.startswith("F (")), None)
        partial_index = next((j for j, t in enumerate(texte) if "Partial" in t), None)
        level_ops = [m for m in mitglieder[:f_index]] if f_index is not None else []
        info.append({
            "index": index,
            "spalten": [t for t in texte if t],
            "von_x": mitglieder[0]["x"],
            "bis_x": mitglieder[-1]["x"],
            "mitte_x": round((mitglieder[0]["x"] + mitglieder[-1]["x"]) / 2.0, 2),
            "level_ops": level_ops,
            "n_level": len(level_ops),
            "f_index": f_index if f_index is not None else -1,
            "partial_index": partial_index if partial_index is not None else -1,
            "vollstaendig": (f_index is not None and partial_index is not None
                             and partial_index > f_index),
        })
    return info


def _faktorlabels(ops: Sequence[dict], gruppen: Sequence[dict],
                  breite_fuer: Callable[[dict], float]) -> List[dict]:
    """Faktorlabels ueber dem Armlabel per Zentrentest zuordnen.

    Kriterium: Labelmitte (x + gemessene Breite / 2) gegen Gruppenmitte.
    Zugeordnet wird nur mit Residuum <= 6 pt **und** mindestens 20 pt Abstand
    zur zweitbesten Gruppe.
    """
    labels: List[dict] = []
    for op in ops:
        text = op["text"].strip()
        if len(text) < FAKTORLABEL_MINDESTLAENGE or ist_paar(text):
            continue
        breite = breite_fuer(op)
        if breite is None or breite <= 0:
            labels.append({"text": text, "x": op["x"], "y": op["y"],
                           "breite": -1.0, "mitte_x": -1.0, "gruppe": -1,
                           "residuum": -1.0, "residuum_zweite_gruppe": -1.0,
                           "status": "ohne fontmetrik"})
            continue
        mitte = op["x"] + breite / 2.0
        bester, abstand = None, float("inf")
        for gruppe in gruppen:
            d = abs(mitte - gruppe["mitte_x"])
            if d < abstand:
                bester, abstand = gruppe, d
        zweit = min((abs(mitte - g["mitte_x"]) for g in gruppen if g is not bester),
                    default=float("inf"))
        if bester is None:
            status = "keine gruppe"
        elif abstand > GRUPPEN_TOLERANZ:
            status = "verworfen"
        elif zweit < GRUPPEN_MINDESTABSTAND:
            status = "mehrdeutig"
        else:
            status = "zugeordnet"
        labels.append({
            "text": text, "x": op["x"], "y": op["y"],
            "breite": round(breite, 2), "mitte_x": round(mitte, 2),
            "gruppe": bester["index"] if bester else -1,
            "residuum": round(abstand, 2) if abstand != float("inf") else -1.0,
            "residuum_zweite_gruppe": (round(zweit, 2)
                                       if zweit != float("inf") else -1.0),
            "status": status,
        })
    return labels


def _faktoren_je_gruppe(labels: Sequence[dict],
                        gruppen: Sequence[dict]) -> Tuple[dict, dict]:
    """Einen Faktor je Gruppe - oder einen Grund, warum keiner gilt.

    Mehrzeilig wird nur verbunden, wenn die obere Zeile mit dem Produktzeichen
    ``x`` endet (S004: ``Message Source x`` / ``Message Label``) und die Zeilen
    eine Zeilenhoehe auseinander liegen. Sonst bleibt der Faktor leer: zwei
    gestapelte Labels sind ohne Produktzeichen kein belegtes Produkt.
    """
    faktoren: Dict[int, str] = {}
    gruende: Dict[int, str] = {}
    for gruppe in gruppen:
        treffer = sorted(
            (l for l in labels
             if l["gruppe"] == gruppe["index"] and l["status"] == "zugeordnet"),
            key=lambda l: -l["y"],
        )
        if not treffer:
            faktoren[gruppe["index"]] = ""
            gruende[gruppe["index"]] = ("kein faktorlabel mit residuum <= %.0f pt"
                                        % GRUPPEN_TOLERANZ)
            continue
        texte = [l["text"] for l in treffer]
        if len(texte) == 1:
            faktoren[gruppe["index"]] = texte[0]
            continue
        abstaende = [a["y"] - b["y"] for a, b in zip(treffer, treffer[1:])]
        if (all(t.endswith("\u00d7") for t in texte[:-1])
                and all(0 < d <= LABEL_ZEILENABSTAND_MAX for d in abstaende)):
            faktoren[gruppe["index"]] = " \u00d7 ".join(
                t.rstrip("\u00d7").strip() for t in texte)
        else:
            faktoren[gruppe["index"]] = ""
            gruende[gruppe["index"]] = ("mehrzeiliges faktorlabel ohne "
                                        "produktzeichen")
    return faktoren, gruende


def _slots_fuer(messkopf_stuecke: Sequence[dict], gruppen: Sequence[dict],
                faktoren: Dict[int, str],
                gruende: Dict[int, str]) -> List[dict]:
    """Messslots aus der ``M (SD)``-Zeile, Stufe per x-Naehe (12 pt)."""
    level_ops: List[Tuple[dict, int]] = []
    for gruppe in gruppen:
        for op in gruppe["level_ops"]:
            level_ops.append((op, gruppe["index"]))
    slots: List[dict] = []
    for stueck in messkopf_stuecke:
        if "M (SD)" not in stueck["text"]:
            continue
        abstaende = sorted((abs(stueck["x"] - op["x"]), i)
                           for i, (op, _) in enumerate(level_ops))
        naechster = None
        abstand = -1.0
        if abstaende and abstaende[0][0] <= GEO_SLOT_TOLERANZ:
            abstand = abstaende[0][0]
            # Zwei gleich nahe Stufen sind keine Zuordnung.
            if len(abstaende) > 1 and abs(abstaende[0][0] - abstaende[1][0]) < 0.01:
                naechster = None
            else:
                naechster = level_ops[abstaende[0][1]]
        gruppe = naechster[1] if naechster else -1
        slots.append({
            "x": stueck["x"],
            "level": naechster[0]["text"].strip() if naechster else "",
            "level_x": naechster[0]["x"] if naechster else -1.0,
            "abstand": round(abstand, 2),
            "gruppe": gruppe,
            "faktor": faktoren.get(gruppe, "") if naechster else "",
            "faktor_grund": gruende.get(gruppe, "") if naechster else "",
        })
    return slots


# --------------------------------------------------------------------------
# Zeilenlabel (unabhaengig von Faktor und Stufe)
# --------------------------------------------------------------------------

def _labelstuecke(zeile: dict, erste_paar_x: float) -> List[str]:
    """Woertliche Labelstuecke links der ersten Messspalte."""
    return [s["text"].strip() for s in zeile["stuecke"]
            if s["x"] < erste_paar_x and s["text"].strip()
            and not (_REST_RE.match(s["text"].strip())
                     and not _DASH_RE.match(s["text"].strip()))]


def _labelzeile(zeile: dict, erste_paar_x: float) -> Optional[str]:
    """Labeltext einer Zeile, wenn **alle** Stuecke in der Labelspalte liegen."""
    if not zeile["stuecke"]:
        return None
    if any(s["x"] >= erste_paar_x for s in zeile["stuecke"] if s["text"].strip()):
        return None
    teile = _labelstuecke(zeile, erste_paar_x)
    return re.sub(r"\s+", " ", " ".join(teile)).strip() or None


def zeilenlabel_bestimmen(zeile: dict, zeilen: Sequence[dict],
                          erste_paar_x: float) -> dict:
    """Zeilenlabel aus der Labelspalte - ohne Faktor- oder Slotwissen.

    Drei belegte Faelle:

    1. Label auf der Grundlinie der Zahlenzeile.
    2. Umgebrochene Zelle: eine Labelzeile **ueber** und eine **unter** der
       Zahlenzeile, je eine halbe Zeilenhoehe entfernt (S004: 5,64-5,76 pt).
       Die Symmetrie ist der Nachweis, dass beide Zeilen zu dieser Zelle
       gehoeren; die Leserichtung oben nach unten ist Geometrie.
    3. Nur eine Zeile daneben: kein Label. Sie ist von der Fortsetzung einer
       Nachbarzeile nicht zu unterscheiden.
    """
    eigene = _labelstuecke(zeile, erste_paar_x)
    if eigene:
        return {"text": re.sub(r"\s+", " ", " ".join(eigene)).strip(),
                "oben_tiefe": 0.0, "unten_tiefe": 0.0,
                "regel": "label auf der grundlinie", "abstention": ""}

    oben: List[Tuple[float, str]] = []
    unten: List[Tuple[float, str]] = []
    for andere in zeilen:
        if andere is zeile:
            continue
        # d ist positiv, wenn die andere Zeile unter der Zahlenzeile liegt.
        d = zeile["y"] - andere["y"]
        if 0 < d <= LABEL_ZEILE_MAX and not any(
                paare_der_zeile(andere["stuecke"])):
            text = _labelzeile(andere, erste_paar_x)
            if text:
                unten.append((d, text))
        elif 0 < -d <= LABEL_ZEILE_MAX and not any(
                paare_der_zeile(andere["stuecke"])):
            text = _labelzeile(andere, erste_paar_x)
            if text:
                oben.append((-d, text))

    oben.sort()
    unten.sort()
    if oben and unten:
        d_oben, text_oben = oben[0]
        d_unten, text_unten = unten[0]
        if (len(oben) == 1 and len(unten) == 1
                and abs(d_oben - d_unten) <= LABEL_SYMMETRIE_TOLERANZ
                and d_oben + d_unten <= LABEL_ZEILENABSTAND_MAX):
            return {"text": re.sub(r"\s+", " ", "%s %s" % (text_oben, text_unten)).strip(),
                    "oben_tiefe": round(d_oben, 2), "unten_tiefe": round(d_unten, 2),
                    "regel": "zweiszeilig symmetrisch (%.2f/%.2f pt)"
                             % (d_oben, d_unten),
                    "abstention": ""}
        return {"text": "", "oben_tiefe": round(d_oben, 2),
                "unten_tiefe": round(d_unten, 2),
                "regel": "zweiszeilig, nicht eindeutig symmetrisch",
                "abstention": ("labelzeilen nicht symmetrisch (%d oben, %d unten; "
                               "%.2f/%.2f pt)" % (len(oben), len(unten),
                                                   d_oben, d_unten))}

    if oben or unten:
        tiefe = (unten[0][0] if unten else oben[0][0])
        return {"text": "", "oben_tiefe": round(oben[0][0], 2) if oben else 0.0,
                "unten_tiefe": round(unten[0][0], 2) if unten else 0.0,
                "regel": "labelzeile ohne gegenstueck",
                "abstention": ("labelzeile nur einseitig (%.2f pt), keine "
                               "symmetrische zelle" % tiefe)}
    return {"text": "", "oben_tiefe": 0.0, "unten_tiefe": 0.0,
            "regel": "kein label",
            "abstention": "kein label in der labelspalte"}


# --------------------------------------------------------------------------
# Seitenanalyse
# --------------------------------------------------------------------------

def _kopfzeilen(zeilen: Sequence[dict]) -> Tuple[Optional[dict], Optional[dict]]:
    """Messkopf-Zeile (``M (SD)``) und Armlabel-Zeile darueber."""
    kandidaten = []
    for zeile in zeilen:
        if any(paare_der_zeile(zeile["stuecke"])):
            continue
        anzahl = sum(1 for s in zeile["stuecke"] if "M (SD)" in s["text"])
        if anzahl:
            kandidaten.append((anzahl, zeile))
    if not kandidaten:
        return None, None
    # Meiste Messspalten, bei Gleichstand die tiefere Zeile (naeher an Daten).
    kandidaten.sort(key=lambda p: (p[0], p[1]["y"]), reverse=True)
    messkopf = kandidaten[0][1]

    armzeile = None
    for zeile in zeilen:
        if zeile["y"] <= messkopf["y"]:
            continue
        if sum(1 for s in zeile["stuecke"] if "Partial" in s["text"]) >= 2:
            if armzeile is None or zeile["y"] < armzeile["y"]:
                armzeile = zeile
    if armzeile is None and any("Partial" in s["text"] for s in messkopf["stuecke"]):
        armzeile = messkopf
    return messkopf, armzeile


def _tabelle_der_seite(zeilen: Sequence[dict]) -> str:
    for zeile in zeilen:
        if _caption_re.match(zeile["text"]):
            return _caption(zeile["text"])
    return ""


def _kopf_obergrenze(zeilen: Sequence[dict], armzeile: dict) -> float:
    """Oberkante des Tabellenkopfs: die Caption direkt ueber der Tabelle.

    Ohne diese Grenze zaehlt jeder Text der Seite als Faktorlabel-Kandidat.
    In S004 liegt der Watermark ``PREPRINT`` genau auf der Gruppenmitte von
    ``Message Source`` (Residuum 4,83 pt) und wuerde als zweites Label
    durchgehen - die Caption schliesst ihn aus. Ohne Caption gilt ein
    begrenztes Band ueber der Armlabel-Zeile.
    """
    kandidaten = [z["y"] for z in zeilen
                  if z["y"] > armzeile["y"] and _caption_re.match(z["text"])]
    if kandidaten:
        return min(kandidaten)
    return armzeile["y"] + KOPF_BAND_MAX


def seite_analysieren(reader, seite, tabelle: str = "") -> dict:
    """Eine Seite lesen: Gruppen, Faktorlabels, Slots, Bloecke, Zellen."""
    res = seite.get("/Resources") or {}
    fonts = res.get("/Font") or {}
    ops, do_anzahl = content_operationen(reader, seite)
    zeilen = zeilen_bilden(ops)
    if not tabelle:
        tabelle = _tabelle_der_seite(zeilen)

    messkopf, armzeile = _kopfzeilen(zeilen)
    gruppen: List[dict] = []
    labels: List[dict] = []
    faktoren: Dict[int, str] = {}
    gruende: Dict[int, str] = {}
    slots: List[dict] = []
    kopf_abstention = ""

    if messkopf is None:
        kopf_abstention = "keine messkopfzeile (M (SD)) auf der seite"
    elif armzeile is None:
        kopf_abstention = "keine armlabel-zeile mit Partial-spalten"
    else:
        gruppen = _gruppe_info(gruppen_aus_armzeile(armzeile["stuecke"]))
        if not any(g["vollstaendig"] for g in gruppen):
            kopf_abstention = ("kopfzeile ohne F/Partial-struktur; "
                               "faktorebene nicht belegt")
            gruppen = []
        else:
            obergrenze = _kopf_obergrenze(zeilen, armzeile)
            labels = _faktorlabels(
                [o for o in ops if armzeile["y"] < o["y"] < obergrenze], gruppen,
                lambda op: _breite(op, fonts))
            faktoren, gruende = _faktoren_je_gruppe(labels, gruppen)
            slots = _slots_fuer(messkopf["stuecke"], gruppen, faktoren, gruende)

    zellen: List[GeoZelle] = []
    bloecke_info: List[dict] = []
    for block in geo_bloecke(zeilen):
        block_zellen: List[GeoZelle] = []
        for zeile in block["zeilen"]:
            paare = paare_der_zeile(zeile["stuecke"])
            if not paare:
                continue
            erste_x = min(p["x"] for p in paare)
            label = zeilenlabel_bestimmen(zeile, zeilen, erste_x)
            for paar in paare:
                m = PAAR_RE.match(paar["wert"])
                if not m:
                    continue
                slot = None
                if slots:
                    bester = min(slots, key=lambda s: abs(paar["x"] - s["x"]))
                    if abs(paar["x"] - bester["x"]) <= GEO_SLOT_TOLERANZ:
                        slot = bester
                beleg, offset = _beleg("", m.group("m"), m.group("sd"))
                zelle = GeoZelle(
                    tabelle=tabelle,
                    zeile=label["text"],
                    arm="",
                    spalte=slots.index(slot) if slot else -1,
                    mittelwert=m.group("m"),
                    streuung=m.group("sd"),
                    zitat=beleg,
                    offset=offset,
                    gruppe_raw=slot["faktor"] if slot else "",
                    spalte_spanne=((slot["x"], slot["x"]) if slot else (-1, -1)),
                    regel="geometrie: content-stream, x-naehe zum messslot",
                    study=block["study"],
                    study_y=block["y"],
                    paar_x=paar["x"],
                    paar_y=zeile["y"],
                    slot_x=slot["x"] if slot else -1.0,
                    faktor=slot["faktor"] if slot else "",
                    level=slot["level"] if slot else "",
                    gruppe=(slot["gruppe"] if slot else -1),
                    label_residuum=(next(
                        (l["residuum"] for l in labels
                         if l["gruppe"] == slot["gruppe"]
                         and l["status"] == "zugeordnet"), -1.0)
                        if slot and slot["faktor"] else -1.0),
                    label_zweitbester_abstand=(next(
                        (l["residuum_zweite_gruppe"] for l in labels
                         if l["gruppe"] == slot["gruppe"]
                         and l["status"] == "zugeordnet"), -1.0)
                        if slot and slot["faktor"] else -1.0),
                    label_unterzeile_tiefe=label["unten_tiefe"],
                    label_regel=label["regel"],
                    label_abstention=label["abstention"],
                    slot_abstand=(abs(paar["x"] - slot["x"]) if slot else -1.0),
                    quelle="contentstream",
                )
                if not label["text"]:
                    zelle.arm = ""
                    zelle.abstention = zelle.label_abstention
                elif not slot:
                    zelle.abstention = ("kein messslot in reichweite (>= %.0f pt)"
                                        % GEO_SLOT_TOLERANZ)
                elif not slot["level"]:
                    zelle.abstention = "messslot ohne armlabel"
                elif not slot["faktor"]:
                    zelle.abstention = ("faktor unbekannt: %s"
                                        % (slot["faktor_grund"] or "kein label"))
                block_zellen.append(zelle)

        # Eindeutigkeit: (study, zeile, faktor, level) nur einmal je Block.
        zaehlung: Dict[tuple, int] = {}
        for zelle in block_zellen:
            schluessel = (zelle.zeile, zelle.faktor, zelle.level)
            zaehlung[schluessel] = zaehlung.get(schluessel, 0) + 1
        for zelle in block_zellen:
            if zelle.abstention:
                continue
            schluessel = (zelle.zeile, zelle.faktor, zelle.level)
            if zaehlung.get(schluessel, 0) > 1:
                zelle.abstention = ("arm %s / %s kommt in %s %dx vor"
                                    % (zelle.faktor, zelle.level, zelle.study,
                                       zaehlung[schluessel]))
            else:
                zelle.arm = "%s / %s" % (zelle.faktor, zelle.level)
                zelle.eindeutig = True
        zellen.extend(block_zellen)
        bloecke_info.append({
            "study": block["study"], "y": block["y"],
            "zellen": len(block_zellen),
            "mit_faktor": sum(1 for z in block_zellen if z.faktor),
            "mit_label": sum(1 for z in block_zellen if z.zeile),
            "eindeutig": sum(1 for z in block_zellen if z.arm),
        })

    return {
        "tabelle": tabelle,
        "textoperationen": len(ops),
        "do_operationen": do_anzahl,
        "kopf_abstention": kopf_abstention,
        "armzeile_y": armzeile["y"] if armzeile else -1.0,
        "messkopf_y": messkopf["y"] if messkopf else -1.0,
        "gruppen": gruppen,
        "faktoren": {str(k): v for k, v in faktoren.items()},
        "faktor_gruende": {str(k): v for k, v in gruende.items()},
        "faktorlabels": labels,
        "messslots": slots,
        "bloecke": bloecke_info,
        "zellen": zellen,
    }


def msd_zellen_contentstream(pdf_pfad: str, text: str = "",
                             max_seiten: int = 20) -> List[GeoZelle]:
    """M(SD)-Zellen aus dem Content-Stream, inklusive Faktor und Stufe.

    Nicht im produktiven Pfad. ``text`` ist der gespeicherte Dokumenttext fuer
    den Zitatbeleg; ohne ihn bleiben Zellen unbelegt (``zitat`` leer).
    """
    try:
        from pypdf import PdfReader
    except Exception:  # noqa: BLE001 - ohne pypdf keine Content-Stream-Lesung
        return []
    try:
        reader = PdfReader(str(pdf_pfad))
    except Exception:  # noqa: BLE001 - defektes PDF: keine Zellen, kein Absturz
        return []
    zellen: List[GeoZelle] = []
    for seite in list(reader.pages)[:max_seiten]:
        try:
            analyse = seite_analysieren(reader, seite)
        except Exception:  # noqa: BLE001 - defekte Seite: weiter, nicht raten
            continue
        for zelle in analyse["zellen"]:
            if text:
                beleg, offset = _beleg(text, zelle.mittelwert, zelle.streuung)
                zelle.zitat = beleg
                zelle.offset = offset
            zellen.append(zelle)
    return zellen
