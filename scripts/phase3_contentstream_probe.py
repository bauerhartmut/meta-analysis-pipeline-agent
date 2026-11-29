#!/usr/bin/env python3
"""Phase E2: Content-Stream-Diagnose fuer S004 (read-only).

Frage: Liefert der PDF-Content-Stream die in der Layouttextextraktion
verschmolzene Faktorenebene (``Message Source`` / ``Message Label``)
getrennt - und laesst sie sich geometrisch eindeutig den Messspalten
zuordnen?

Das Skript liest nur: kein Gold, kein Scoring, kein Netz, kein Modellaufruf,
keine Aenderung am produktiven Parser. Es schreibt das Diagnoseartefakt
``daten/phase3_contentstream.json`` und einen Kurzbericht.

Aufruf:
    .venv/bin/python.exe scripts/phase3_contentstream_probe.py
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from research_agent.research.table_msd import ist_paar  # noqa: E402

BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
STUDIEN = BASE / "primaerstudien"
ZIEL = BASE / "daten" / "phase3_contentstream.json"
BERICHT = BASE / "phase3_contentstream_report.md"

SEITEN = {"Table 2": 7, "Table 3": 11}
Y_MIN, Y_MAX = 440.0, 540.0     # Kopfbereich (Content-Stream-y == Visitor-y)
ZEILEN_TOLERANZ = 2.0           # pt, wie im geometrischen Prototyp
SLOT_TOLERANZ = 12.0            # pt, wie GEO_SLOT_TOLERANZ
GRUPPEN_TOLERANZ = 6.0          # pt, Residualtest Faktorlabel -> Gruppe
LABEL_TIEFE = 12.0              # pt, Labelzeile unter der Zahlenzeile

IDENT = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)
_ZAHL_RE = re.compile(r"^[\(\*\d.,\s−-]+\)?$")


# --------------------------------------------------------------------------
# Matrix- und Textzustand
# --------------------------------------------------------------------------

def mmul(a, b):
    """6-Tupel-Matrixmultiplikation in PDF-Reihenfolge (row vector)."""
    return (
        a[0] * b[0] + a[1] * b[2],
        a[0] * b[1] + a[1] * b[3],
        a[2] * b[0] + a[3] * b[2],
        a[2] * b[1] + a[3] * b[3],
        a[4] * b[0] + a[5] * b[2] + b[4],
        a[4] * b[1] + a[5] * b[3] + b[5],
    )


def anwenden(m, x, y):
    return (m[0] * x + m[2] * y + m[4], m[1] * x + m[3] * y + m[5])


def uebersetze(m):
    return (1.0, 0.0, 0.0, 1.0, m[0], m[1])


def zahlen(operand):
    try:
        return float(operand)
    except (TypeError, ValueError):
        return 0.0


def text_operationen(reader, seite) -> tuple:
    """Textoperationen einer Seite plus Zaehler der ``Do``-Operationen.

    Je Textoperation: Operator, Text, TJ-Elemente, x, y, Font, Fontgroesse,
    effektive Groesse (Matrixskalierung) und Textmatrix.
    """
    from pypdf.generic import ContentStream

    ergebnis = []
    do_anzahl = 0
    try:
        cs = ContentStream(seite.get_contents(), reader)
    except Exception:  # noqa: BLE001
        return ergebnis, do_anzahl

    ctm = IDENT
    stack = []
    tm = tlm = IDENT
    font_size = 0.0
    font_name = ""
    leading = 0.0

    for operanden, operator in cs.operations:
        op = operator.decode("latin-1") if isinstance(operator, bytes) else str(operator)
        if op == "q":
            stack.append(ctm)
        elif op == "Q":
            ctm = stack.pop() if stack else IDENT
        elif op == "cm" and len(operanden) >= 6:
            ctm = mmul(tuple(zahlen(o) for o in operanden[:6]), ctm)
        elif op == "Do":
            do_anzahl += 1
        elif op == "BT":
            tm = tlm = IDENT
        elif op == "Tf" and len(operanden) >= 2:
            font_name = str(operanden[0])
            font_size = zahlen(operanden[1])
        elif op == "TL" and operanden:
            leading = zahlen(operanden[0])
        elif op == "Td" and len(operanden) >= 2:
            tlm = mmul(uebersetze((zahlen(operanden[0]), zahlen(operanden[1]))), tlm)
            tm = tlm
        elif op == "TD" and len(operanden) >= 2:
            tx, ty = zahlen(operanden[0]), zahlen(operanden[1])
            leading = -ty
            tlm = mmul(uebersetze((tx, ty)), tlm)
            tm = tlm
        elif op == "Tm" and len(operanden) >= 6:
            tm = tlm = tuple(zahlen(o) for o in operanden[:6])
        elif op == "T*":
            tlm = mmul(uebersetze((0.0, -leading)), tlm)
            tm = tlm
        elif op in ("Tj", "TJ", "'", '"'):
            if op in ("'", '"'):
                tlm = mmul(uebersetze((0.0, -leading)), tlm)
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
            m = mmul(tm, ctm)
            x, y = anwenden(m, 0.0, 0.0)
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
            # Zeilenmatrix massgeblich, deshalb hier zurueck auf tlm.
            tm = tlm
    return ergebnis, do_anzahl


# --------------------------------------------------------------------------
# Breiten aus den Fontmetriken (keine Schaetzung)
# --------------------------------------------------------------------------

def font_breiten(font_dict):
    """Zeichenbreiten (1/1000 em) als {code: breite} oder None."""
    try:
        widths = font_dict.get("/Widths")
        first = font_dict.get("/FirstChar")
        if widths is None or first is None:
            return None
        return {int(first) + i: float(w) for i, w in enumerate(widths)}
    except Exception:  # noqa: BLE001
        return None


def breite_der_operation(op, fonts) -> float:
    """Breite einer Show-Operation in pt; -1.0, wenn die Metrik fehlt."""
    font = fonts.get(op["font"])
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
# Zeilen, Gruppen, Paare
# --------------------------------------------------------------------------

def zeilen_bilden(ops) -> list:
    """Textoperationen ueber y zu Zeilen gruppieren (Toleranz 2 pt)."""
    sortiert = sorted(ops, key=lambda o: (-o["y"], o["x"]))
    zeilen = []
    for op in sortiert:
        if zeilen and abs(zeilen[-1]["y"] - op["y"]) <= ZEILEN_TOLERANZ:
            zeilen[-1]["stuecke"].append(op)
        else:
            zeilen.append({"y": op["y"], "stuecke": [op]})
    for zeile in zeilen:
        zeile["stuecke"].sort(key=lambda o: o["x"])
        zeile["text"] = " ".join(o["text"] for o in zeile["stuecke"]).strip()
    return zeilen


def gruppen_aus_kopfzeile(stuecke) -> list:
    """Spaltengruppen ueber den lesbaren Text ``Partial``.

    Die Kopfzeile ist ``Human AI F Partial eta | Human AI F Partial eta |
    F Partial eta``. Das eta-Symbol ist in der Type0-Schrift als ``\\x02``
    kodiert und als Textmerkmal unbrauchbar; ``Partial`` ist lesbar. Eine
    Gruppe schliesst nach dem Stueck, das auf ``Partial`` folgt.
    """
    gruppen = []
    aktuell = []
    schliessen = False
    for stueck in stuecke:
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


def paare_der_zeile(stuecke) -> list:
    """Paare einer Zeile; auch wenn ``M`` und ``(SD)`` getrennt stehen.

    Rueckgabe je Paar: x, Text und die verbrauchten Stuecke (Indexbereich).
    """
    paare = []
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
        # Naechstes nicht-leeres Stueck fuer ein getrenntes "M" + "(SD)".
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


def zeilenlabel(zeile, paare, erste_paar_x: float) -> str:
    """Zeilenlabel: Text links der ersten Messspalte, ohne Zahlen."""
    verbraucht = {i for paar in paare for i in paar["stuecke"]}
    teile = []
    for index, stueck in enumerate(zeile["stuecke"]):
        if index in verbraucht or stueck["x"] >= erste_paar_x:
            continue
        if _ZAHL_RE.match(stueck["text"].strip()):
            continue
        teile.append(stueck["text"].strip())
    return " ".join(teile).strip()


# --------------------------------------------------------------------------
# Kopfanalyse
# --------------------------------------------------------------------------

def analysiere_seite(reader, nr: int, name: str) -> dict:
    seite = reader.pages[nr - 1]
    res = seite.get("/Resources") or {}
    fonts = res.get("/Font") or {}
    ops, do_anzahl = text_operationen(reader, seite)
    kopf = [o for o in ops if Y_MIN <= o["y"] <= Y_MAX]
    zeilen_kopf = zeilen_bilden(kopf)
    zeilen = zeilen_bilden(ops)

    arm_zeile = max(zeilen_kopf, key=lambda z: sum(
        1 for o in z["stuecke"] if o["text"].strip() in ("Human", "AI")), default=None)
    if arm_zeile is None:
        return {"seite": nr, "fehler": "keine Armlabel-Zeile"}

    arm_stuecke = [o for o in arm_zeile["stuecke"] if o["text"].strip()]
    gruppen = gruppen_aus_kopfzeile(arm_stuecke)
    gruppen_info = []
    for index, mitglieder in enumerate(gruppen, start=1):
        gruppen_info.append({
            "index": index,
            "spalten": [o["text"].strip() for o in mitglieder],
            "von_x": mitglieder[0]["x"],
            "bis_x": mitglieder[-1]["x"],
            # Mittelpunkt der Spaltenstaende: die Groesse, an der sich die
            # Faktorlabels in S004 messen lassen (Residuum < 1,5 pt).
            "mitte_x": round((mitglieder[0]["x"] + mitglieder[-1]["x"]) / 2.0, 2),
            "vollstaendig": (len(mitglieder) >= 3
                             and "Partial" in mitglieder[-2]["text"]),
        })

    # Faktorlabels: Textstuecke oberhalb der Armlabel-Zeile, deren Mitte auf
    # einer Gruppenmitte liegt (Residualtest, keine Reihenfolgeannahme).
    kandidaten = []
    for zeile in zeilen_kopf:
        if zeile["y"] <= arm_zeile["y"]:
            continue
        for op in zeile["stuecke"]:
            text = op["text"].strip()
            if len(text) < 4:
                continue
            breite = breite_der_operation(op, fonts)
            if breite <= 0:
                kandidaten.append({"text": text, "x": op["x"], "y": op["y"],
                                   "breite": -1.0, "mitte_x": -1.0,
                                   "gruppe": -1, "residuum": -1.0,
                                   "residuum_zweite_gruppe": -1.0,
                                   "status": "ohne fontmetrik"})
                continue
            mitte = op["x"] + breite / 2.0
            bester, abstand = None, float("inf")
            for gruppe in gruppen_info:
                d = abs(mitte - gruppe["mitte_x"])
                if d < abstand:
                    bester, abstand = gruppe, d
            zweit = min((abs(mitte - g["mitte_x"]) for g in gruppen_info
                         if g is not bester), default=float("inf"))
            kandidaten.append({
                "text": text, "x": op["x"], "y": op["y"],
                "breite": round(breite, 2), "mitte_x": round(mitte, 2),
                "gruppe": bester["index"] if bester else -1,
                "residuum": round(abstand, 2),
                "residuum_zweite_gruppe": (round(zweit, 2)
                                           if zweit != float("inf") else -1.0),
                # 6 pt sind bewusst grosszuegig: die richtige Zuordnung liegt
                # in S004 bei 1,3 pt, die naechste falsche bei > 45 pt.
                "status": ("zugeordnet" if abstand <= GRUPPEN_TOLERANZ
                           else "verworfen"),
            })

    # Faktor je Gruppe. Mehrzeilige Labels (Interaktion) werden in
    # Leserichtung von oben nach unten verbunden.
    faktoren: dict = {}
    for kandidat in sorted((k for k in kandidaten if k["status"] == "zugeordnet"),
                           key=lambda k: -k["y"]):
        faktoren.setdefault(kandidat["gruppe"], []).append(kandidat["text"])
    faktoren = {g: (texte[0] if len(texte) == 1 else " × ".join(
        t.rstrip("×").strip() for t in texte))
        for g, texte in faktoren.items()}

    # Messslots der Kopfzeile (Vereinigung ueber alle Study-Bloecke der Seite).
    slots = sorted({round(o["x"], 1) for o in kopf if "M (SD)" in o["text"]})
    slot_info = []
    for x in slots:
        naechster, abstand = None, SLOT_TOLERANZ
        for op in arm_stuecke:
            if op["text"].strip() not in ("Human", "AI"):
                continue
            d = abs(x - op["x"])
            if d <= abstand:
                naechster, abstand = op, d
        gruppe = -1
        if naechster is not None:
            for info in gruppen_info:
                if any(o is naechster for o in gruppen[info["index"] - 1]):
                    gruppe = info["index"]
                    break
        slot_info.append({
            "x": x,
            "level": naechster["text"].strip() if naechster else "",
            "level_x": naechster["x"] if naechster else -1.0,
            "abstand": round(abstand, 2) if naechster else -1.0,
            "gruppe": gruppe,
            "faktor": faktoren.get(gruppe, ""),
        })

    studien = [o for o in ops if o["text"].strip().startswith("Study")]
    studien.sort(key=lambda o: -o["y"])

    bloecke = []
    for index, study in enumerate(studien):
        unten = studien[index + 1]["y"] if index + 1 < len(studien) else 0.0
        zellen = []
        for zeile in zeilen:
            if not (unten < zeile["y"] < study["y"]):
                continue
            paare = paare_der_zeile(zeile["stuecke"])
            if not paare:
                continue
            erste_x = min(p["x"] for p in paare)
            label = zeilenlabel(zeile, paare, erste_x)
            label_tiefe = 0.0
            if not label:
                # Labelzeile unter der Zahlenzeile (umgebrochene Zelle)?
                # Nur als Evidenz erfasst, NICHT als Zeilenlabel uebernommen:
                # aus der Geometrie allein ist nicht zu entscheiden, ob die
                # Zeile das Label dieser Zahlenzeile oder die zweite Haelfte
                # eines Spannenlabels ist.
                for andere in zeilen:
                    if not (0 < zeile["y"] - andere["y"] <= LABEL_TIEFE):
                        continue
                    if paare_der_zeile(andere["stuecke"]):
                        continue
                    kandidat = zeilenlabel(andere, [], erste_x)
                    if kandidat:
                        label_tiefe = round(zeile["y"] - andere["y"], 2)
                        break
            for paar in paare:
                naechster = min(slot_info, key=lambda s: abs(paar["x"] - s["x"]),
                                default=None)
                d = abs(paar["x"] - naechster["x"]) if naechster else -1.0
                gilt = bool(naechster and d <= SLOT_TOLERANZ)
                zellen.append({
                    "y": zeile["y"], "x": paar["x"], "wert": paar["wert"],
                    "zeile": label, "label_unterzeile_tiefe": label_tiefe,
                    "slot_x": naechster["x"] if naechster else -1.0,
                    "slot_abstand": round(d, 2),
                    "slot_gilt": gilt,
                    "faktor": naechster["faktor"] if gilt else "",
                    "level": naechster["level"] if gilt else "",
                    "gruppe": naechster["gruppe"] if gilt else -1,
                })
        schluessel = {}
        for zelle in zellen:
            key = (zelle["y"], zelle["gruppe"], zelle["level"])
            schluessel[key] = schluessel.get(key, 0) + 1
        bloecke.append({
            "study": study["text"].strip(),
            "y": study["y"],
            "zellen": len(zellen),
            "slot_gilt": sum(1 for z in zellen if z["slot_gilt"]),
            "mit_zeilenlabel": sum(1 for z in zellen if z["zeile"]),
            "konflikte": sum(v - 1 for v in schluessel.values() if v > 1),
            "paare": zellen,
        })

    return {
        "seite": nr,
        "tabelle": name,
        "mediabox": [float(v) for v in seite.mediabox],
        "textoperationen": len(ops),
        "do_operationen": do_anzahl,
        "textoperationen_kopf": len(kopf),
        "arm_zeile": {"y": arm_zeile["y"],
                      "stuecke": [{"x": o["x"], "text": o["text"]}
                                  for o in arm_stuecke]},
        "gruppen": gruppen_info,
        "faktoren": {str(g): t for g, t in faktoren.items()},
        "faktorlabels": kandidaten,
        "messslots": slot_info,
        "bloecke": bloecke,
    }


def main() -> int:
    from pypdf import PdfReader

    pdf = STUDIEN / "S004.pdf"
    if not pdf.exists():
        print("fehlt:", pdf)
        return 2
    reader = PdfReader(str(pdf))

    daten = {"pdf": pdf.name, "seiten": {}}
    for name, nr in SEITEN.items():
        daten["seiten"][name] = analysiere_seite(reader, nr, name)

    ZIEL.write_text(json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")

    md = ["# Phase E2: Content-Stream-Diagnose S004",
          "",
          "Read-only. Kein Gold, kein Scoring, kein Netz, kein Modellaufruf.",
          "Erzeugt von `scripts/phase3_contentstream_probe.py`.", ""]
    for name, eintrag in daten["seiten"].items():
        if "fehler" in eintrag:
            md.append("## %s: %s" % (name, eintrag["fehler"]))
            continue
        md += ["## %s (S. %d)" % (name, eintrag["seite"]), "",
               "Armlabel-Zeile y = %.2f, %d Textoperationen im Kopfbereich, "
               "%d `Do`-Operationen." % (eintrag["arm_zeile"]["y"],
                                         eintrag["textoperationen_kopf"],
                                         eintrag["do_operationen"]), "",
               "### Spaltengruppen (Mitte der Spaltenstaende)", "",
               "| Gruppe | Spalten | von x | bis x | Mitte | vollstaendig | Faktor |",
               "|---:|---|---:|---:|---:|---|---|"]
        for gruppe in eintrag["gruppen"]:
            md.append("| %d | %s | %.2f | %.2f | %.2f | %s | %s |" % (
                gruppe["index"], ", ".join(gruppe["spalten"]),
                gruppe["von_x"], gruppe["bis_x"], gruppe["mitte_x"],
                "ja" if gruppe["vollstaendig"] else "nein",
                eintrag["faktoren"].get(str(gruppe["index"]), "?")))
        md += ["", "### Faktorlabels und Residualtest", "",
               "| Text | y | x | Breite | Mitte | Gruppe | Residuum | naechste Gruppe | Status |",
               "|---|---:|---:|---:|---:|---:|---:|---:|---|"]
        for label in eintrag["faktorlabels"]:
            md.append("| %s | %.2f | %.2f | %.2f | %.2f | %d | %.2f | %.2f | %s |" % (
                label["text"], label["y"], label["x"], label["breite"],
                label["mitte_x"], label["gruppe"], label["residuum"],
                label["residuum_zweite_gruppe"], label["status"]))
        md += ["", "### Messslot -> Faktor / Stufe", "",
               "| Slot x | Level | Level x | Abstand | Gruppe | Faktor |",
               "|---:|---|---:|---:|---:|---|"]
        for slot in eintrag["messslots"]:
            md.append("| %.2f | %s | %.2f | %.2f | %d | %s |" % (
                slot["x"], slot["level"] or "-", slot["level_x"],
                slot["abstand"], slot["gruppe"], slot["faktor"] or "-"))
        md += ["", "### Study-Bloecke und Messzellen", "",
               "| Block | y | Zellen | Slot belegt | mit Zeilenlabel | Konflikte |",
               "|---|---:|---:|---:|---:|---:|"]
        for block in eintrag["bloecke"]:
            md.append("| %s | %.2f | %d | %d | %d | %d |" % (
                block["study"], block["y"], block["zellen"],
                block["slot_gilt"], block["mit_zeilenlabel"],
                block["konflikte"]))
        md.append("")
    BERICHT.write_text("\n".join(md) + "\n", encoding="utf-8")

    for name, e in daten["seiten"].items():
        print("=== %s (S. %s), %d Do-Ops" % (name, e.get("seite"),
                                             e.get("do_operationen", -1)))
        for gruppe in e.get("gruppen", []):
            print("  Gruppe %d %-42s x %.1f-%.1f Mitte %.2f %s" % (
                gruppe["index"], "/".join(gruppe["spalten"]),
                gruppe["von_x"], gruppe["bis_x"], gruppe["mitte_x"],
                "" if gruppe["vollstaendig"] else "UNVOLLSTAENDIG"))
        for label in e.get("faktorlabels", []):
            print("  Label %-22r Mitte %.2f -> Gruppe %d (Residuum %.2f, "
                  "naechste %.2f) %s" % (label["text"], label["mitte_x"],
                                         label["gruppe"], label["residuum"],
                                         label["residuum_zweite_gruppe"],
                                         label["status"]))
        for slot in e.get("messslots", []):
            print("  Slot %7.2f -> %-5s (Abstand %.2f) Gruppe %d Faktor %r" % (
                slot["x"], slot["level"] or "-", slot["abstand"],
                slot["gruppe"], slot["faktor"]))
        for block in e.get("bloecke", []):
            print("  %s y=%.1f Zellen %d, Slot belegt %d, mit Label %d, "
                  "Konflikte %d" % (
                      block["study"], block["y"], block["zellen"],
                      block["slot_gilt"], block["mit_zeilenlabel"],
                      block["konflikte"]))
    print("\ngeschrieben:", ZIEL.name, "und", BERICHT.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
