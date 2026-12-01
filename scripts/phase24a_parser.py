#!/usr/bin/env python3
"""Phase 24A: deterministischer Layout-Parser fuer Ergebnistabellen.

Der Parser liest ausschliesslich den Textlayer der Original-PDFs (pypdf),
rekonstruiert Tabellen-, Studien-, Zeilen- und Spaltenidentitaet und gibt
jede Zelle mit Seite, Position und Rohtext aus. Keine Modellaufrufe, kein
Netzzugriff, kein OCR, keine Goldworteingabe.

Grundsaetze:

* Spalten entstehen aus den x-Positionen der Zahlenruns in den Datenzeilen.
  Die Ueberschrift wird diesen Spalten zugeordnet; dadurch bleiben Tabellen
  lesbar, deren Ueberschrift ueber die Zelle hinausragt.
* Eine Zeile endet mit einer Folge von Zahlenruns; alles davor ist Label.
  Das verhindert Phantomspalten aus Labels wie "2 - year College Degree".
* M und SD sind eine Zelle. Ein M ohne SD erzeugt kein Paar.
* Mehrdeutigkeit ist ein Zustand, keine Auswahl.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
PDFS = {
    "S001": ROOT / "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S001.pdf",
    "S004": ROOT / "data/meta_nachbau/arxiv_2512.01431/primaerstudien/S004.pdf",
}
ZIEL = ROOT / "data/meta_nachbau/phase24a_rekonstruktion"
ANNOTATION = ZIEL / "tabellen_annotation.json"

Y_TOL = 2.5
SUP_TOL = 6.0
COL_GAP = 20.0
KOPF_ABW = 24.0
KOPF_FRAGMENT = 12.0
# Primaer gilt die praeregistrierte Toleranz von 6 pt um die zugewiesene
# Spaltenmitte. 14 pt ist ausschliesslich eine Sensitivitaetsanalyse: die
# gemessene Linkskanten-Streuung betraegt max 7,44 pt, der minimale
# Spaltenabstand 42,84 pt.
SPALTEN_TOL = 6.0
SPALTEN_TOL_SENS = 14.0
GRUPPE_ABW = 20.0

CAPTION = re.compile(r"^Table\s+(S\s?\d+|\d+)\s*(?:[.:]\s*(.*))?$", re.I)
STUDY = re.compile(r"^(Study|Experiment|Panel)\s+([A-Z0-9]+)$", re.I)
NUM = re.compile(r"^[<>]?\s*[-+−]?\s*\.?\d+(?:[.,]\d+)?"
                 r"(?:\s*\([^)]*\))?(?:\s*\[[^\]]*\])?$")
PAAR = re.compile(r"^([-+]?\d+(?:\.\d+)?)\s*\(\s*([-+]?\d+(?:\.\d+)?)\s*\)$")
PROZENT = re.compile(r"^\d+\s*\(\s*\d+(?:\.\d+)?%\s*\)$")
NOTE = re.compile(r"^notes?\b", re.I)
STERN = re.compile(r"^[*†‡§]+$")
FEHLT = {"—", "–", "-", "−", ""}
ABSCHNITT = re.compile(r"^(Figure|Abbildung|References|Appendix)\b", re.I)
FRAGMENT = {"M", "SD", "η", "2", "df", "SE", "CI", "p", "F", "n", "t"}


# --------------------------------------------------------------------------
# Textlayer
# --------------------------------------------------------------------------

def _breite(text: str, size: float, fd) -> float:
    try:
        first = int(fd["/FirstChar"])
        ws = fd["/Widths"] or []
    except Exception:
        return len(text) * size * 0.5
    tot = 0.0
    for ch in text:
        i = ord(ch) - first
        try:
            tot += (float(ws[i]) if 0 <= i < len(ws) else 500.0) / 1000.0
        except Exception:
            tot += 0.5
    return tot * size


def _seiten_runs(page) -> list[dict]:
    out: list[dict] = []

    def v(text, cm, tm, fd, fs):
        t = text.replace("\n", " ")
        if not t.strip():
            return
        x = cm[4] + tm[4] * cm[0] + tm[5] * cm[2]
        y = cm[5] + tm[4] * cm[1] + tm[5] * cm[3]
        size = ((tm[0] ** 2 + tm[1] ** 2) ** 0.5
                * (cm[0] ** 2 + cm[1] ** 2) ** 0.5)
        out.append({"text": t, "x": round(x, 2), "y": round(y, 2),
                    "size": round(size, 2),
                    "w": round(_breite(t, size, fd), 2)})

    page.extract_text(visitor_text=v)
    return out


def _zeilen(runs: list[dict]) -> list[dict]:
    if not runs:
        return []
    groessen = sorted(r["size"] for r in runs)
    body = groessen[len(groessen) // 2]
    basis = [r for r in runs if r["size"] >= 0.85 * body]
    sup = [r for r in runs if r["size"] < 0.85 * body]

    basis.sort(key=lambda r: (-r["y"], r["x"]))
    zeilen: list[dict] = []
    for r in basis:
        if zeilen and abs(zeilen[-1]["y"] - r["y"]) <= Y_TOL:
            zeilen[-1]["runs"].append(r)
            n = len(zeilen[-1]["runs"])
            zeilen[-1]["y"] = (zeilen[-1]["y"] * (n - 1) + r["y"]) / n
        else:
            zeilen.append({"y": r["y"], "runs": [r]})

    for s in sup:
        kandidat, dist = None, 10 ** 9
        for z in zeilen:
            d = abs(z["y"] - s["y"])
            if d <= SUP_TOL and d < dist:
                kandidat, dist = z, d
        if kandidat is None:
            continue
        ziel = min(kandidat["runs"], key=lambda r: abs(r["x"] - s["x"]))
        if abs(ziel["x"] - s["x"]) <= 40:
            ziel["text"] = ziel["text"].rstrip() + s["text"].strip()

    for z in zeilen:
        z["runs"].sort(key=lambda r: r["x"])
        z["text"] = " ".join(r["text"].strip() for r in z["runs"])
        z["x0"] = z["runs"][0]["x"]
    zeilen.sort(key=lambda z: -z["y"])
    return zeilen


# --------------------------------------------------------------------------
# Normalisierung und Klassifikation
# --------------------------------------------------------------------------

def norm(s: str | None) -> str:
    t = str(s or "").lower()
    for a, b in (("\u2013", "-"), ("\u2212", "-"), ("\u2014", "-")):
        t = t.replace(a, b)
    t = re.sub(r"\s*-\s*", "-", t)
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def header_norm(s: str) -> str:
    t = re.sub(r"\s+", " ", s).strip()
    t = t.replace("\u03b7 2", "\u03b7\u00b2").replace("\u03b72", "\u03b7\u00b2")
    t = re.sub(r"\(\s*SD\s*\)", "(SD)", t, flags=re.I)
    t = re.sub(r"\(\s*SE\s*\)", "(SE)", t, flags=re.I)
    t = re.sub(r"\s*\(\s*", " (", t)
    t = re.sub(r"\s*\)", ")", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def kern(text: str) -> str:
    """Zelltext ohne Signifikanzsterne; der Rohtext bleibt erhalten."""
    return re.sub(r"[*\u2020\u2021\u00a7]+$", "", text.strip()).strip()


def ist_note(run: dict) -> bool:
    return bool(STERN.match(run["text"].strip()))


def ist_zahlrun(run: dict) -> bool:
    t = kern(run["text"])
    return bool(NUM.match(t)) or t in FEHLT


def p_control(text: str) -> bool:
    return bool(re.search(r"\bcontrol\b", text, re.I))


def _arm(text: str) -> str | None:
    t = text.lower()
    for arm in ("claude", "deepseek", "human", "ai"):
        if re.search(rf"\b{arm}\b", t):
            return {"ai": "AI", "claude": "Claude", "deepseek": "DeepSeek",
                    "human": "Human"}[arm]
    return None


def _typ(text: str) -> str:
    t = text.lower()
    if re.search(r"m\s*\(sd\)", t):
        return "m_sd"
    if re.match(r"^n\b", t) and "=" not in t:
        return "n"
    if re.search(r"\bpartial\s*\u03b7", t):
        return "eta"
    if re.match(r"^f\b", t) or re.search(r"\bf\s*\(", t):
        return "F"
    if "diff" in t:
        return "diff"
    if re.match(r"^t\b", t):
        return "t"
    if t == "p" or t.startswith("p "):
        return "p"
    if re.match(r"^m\b", t):
        return "m"
    return "sonstige"


# --------------------------------------------------------------------------
# Tabellen finden
# --------------------------------------------------------------------------

def _caption(zeilen: list[dict], i: int, seite: int, pdf: str) -> dict | None:
    m = CAPTION.match(zeilen[i]["text"].strip())
    if not m:
        return None
    kennung = re.sub(r"\s+", "", m.group(1)).upper()
    unter = (m.group(2) or "").strip()
    j = i + 1
    if not unter and j < len(zeilen):
        k = zeilen[j]["text"].strip()
        if k and not CAPTION.match(k) and len(k) < 200:
            unter = k
            j += 1
    return {"id": f"{pdf}/T{kennung}", "kennung": kennung, "pdf": pdf,
            "seite": seite, "caption": unter,
            "caption_zeile": zeilen[i]["text"].strip(),
            "y": zeilen[i]["y"], "start": j}


def _block_ende(zeilen: list[dict], start: int, daten_ab: int | None) -> int:
    for i in range(start, len(zeilen)):
        t = zeilen[i]["text"].strip()
        if CAPTION.match(t) or NOTE.match(t) or ABSCHNITT.match(t):
            return i
        if (daten_ab is not None and len(t) > 120
                and not any(ist_zahlrun(r) for r in zeilen[i]["runs"])):
            return i
    return len(zeilen)


def _studien_marker(z: dict) -> str | None:
    m = STUDY.match(z["text"].strip())
    return m.group(2) if m else None


RECHTS = re.compile(
    r"(?:^|\s)((?:[<>]\s*)?[-+]?\.?\d+(?:\.\d+)?"
    r"(?:\s*\([^)]*\))?(?:\s*\[[^\]]*\])?"
    r"(?:\s*[*\u2020\u2021\u00a7]+)?)$")


def _zellen_von_rechts(text: str) -> tuple[str, list[str]]:
    """Zellen vom Zeilenende abtrennen, ohne Positionen zu raten."""
    cells: list[str] = []
    rest = text.strip()
    while True:
        m = RECHTS.search(rest)
        if not m:
            break
        cells.insert(0, m.group(1).strip())
        rest = rest[:m.start()].rstrip()
    return rest, cells


def _label_runs(z: dict) -> tuple[list[dict], list[dict]]:
    """Label = alles vor der abschliessenden Folge von Zahlenruns."""
    runs = [r for r in z["runs"] if not ist_note(r)]
    # Runs, die mehrere Zellen enthalten, rechtsbasiert auftrennen.
    auf: list[dict] = []
    for r in runs:
        rest, cells = _zellen_von_rechts(r["text"].strip())
        if len(cells) >= 2:
            if rest:
                auf.append({**r, "text": rest, "w": 0})
            pos = 0
            for c in cells:
                off = r["text"].find(c, pos)
                pos = off + len(c) if off >= 0 else pos
                auf.append({"text": c, "x": None, "y": r["y"],
                            "run_x": r["x"], "run_y": r["y"],
                            "offset": off, "size": r["size"], "w": 0,
                            "aus_run": True})
        else:
            auf.append(r)
    runs = auf
    # Vorzeichen als eigener Run an die folgende Zahl haengen.
    sauber: list[dict] = []
    i = 0
    while i < len(runs):
        r = runs[i]
        t = r["text"].strip()
        nah = (r["x"] is not None and i + 1 < len(runs)
               and runs[i + 1]["x"] is not None
               and runs[i + 1]["x"] - r["x"] < 12)
        if (t in {"-", "+", "\u2212"} and i + 1 < len(runs)
                and ist_zahlrun(runs[i + 1]) and (nah or r["x"] is None)):
            naechste = dict(runs[i + 1])
            naechste["text"] = t + naechste["text"].strip()
            naechste["x"] = r["x"]
            sauber.append(naechste)
            i += 2
            continue
        sauber.append(r)
        i += 1
    # Zellhälften wie "2.44" + "(0.82)" wieder zu einer M/SD-Zelle.
    gepaart: list[dict] = []
    for r in sauber:
        t = r["text"].strip()
        vor = gepaart[-1] if gepaart else None
        if (vor is not None and re.fullmatch(r"\([^)]*\)", t)
                and re.fullmatch(r"[-+]?\.?\d+(?:\.\d+)?", kern(vor["text"]))):
            neu = dict(vor)
            neu["text"] = vor["text"].strip() + " " + t
            gepaart[-1] = neu
            continue
        gepaart.append(r)

    # Suffix beginnt bei der letzten echten Zahl; abschliessende Gedanken-
    # striche sind Platzhalter, kein Datenanfang.
    letzte = None
    for idx, r in enumerate(gepaart):
        if NUM.match(kern(r["text"])):
            letzte = idx
    if letzte is None:
        return gepaart, []
    k = letzte
    while k > 0 and ist_zahlrun(gepaart[k - 1]):
        k -= 1
    return gepaart[:k], gepaart[k:]


def _ist_kopfzeile(z: dict) -> bool:
    t = z["text"]
    if "M (SD)" in t or "Partial \u03b7" in t:
        return not any(PAAR.match(r["text"].strip()) for r in z["runs"])
    return False


def _datenzeile(z: dict) -> bool:
    if _studien_marker(z) or _ist_kopfzeile(z):
        return False
    _, zahlen = _label_runs(z)
    return len(zahlen) >= 2


def _spalten_aus_daten(daten: list[dict]) -> list[dict]:
    xs: list[float] = []
    for z in daten:
        for r in _label_runs(z)[1]:
            if r["x"] is not None:
                xs.append(r["x"])
    if not xs:
        return []
    xs.sort()
    gruppen: list[list[float]] = [[xs[0]]]
    for x in xs[1:]:
        if x - gruppen[-1][-1] > COL_GAP:
            gruppen.append([x])
        else:
            gruppen[-1].append(x)
    return [{"index": k, "x": round(sorted(g)[len(g) // 2], 2),
             "x_min": round(min(g), 2), "x_max": round(max(g), 2),
             "quellen": sorted({round(v, 2) for v in g}),
             "texte": []} for k, g in enumerate(gruppen)]


def _kopf_tokens(z: dict) -> list[dict]:
    """Kopffragmente wie '(', 'SD', ')' an den vorigen Token haengen."""
    toks: list[dict] = []
    for r in z["runs"]:
        t = r["text"].strip()
        if not t:
            continue
        frag = (t in FRAGMENT or t.startswith("(") or t.startswith(")")
                or len(t) <= 2)
        if toks and frag:
            ende = toks[-1]["x"] + toks[-1]["w"]
            if r["x"] - ende <= KOPF_FRAGMENT:
                toks[-1]["text"] = toks[-1]["text"] + " " + t
                toks[-1]["w"] = r["x"] + r["w"] - toks[-1]["x"]
                continue
        toks.append({"x": r["x"], "w": r["w"], "text": t})
    return toks


def _kopf_zuordnen(kopf: list[dict], spalten: list[dict],
                   annotation: dict | None) -> None:
    for s in spalten:
        s["texte"] = []
    namen = (annotation or {}).get("faktoren") or []
    faktor_run = None
    for z in kopf:
        for r in z["runs"]:
            t = r["text"].strip()
            if len([n for n in namen if n.lower() in t.lower()]) >= 2:
                faktor_run = r
    for z in kopf:
        for tok in _kopf_tokens(z):
            if not spalten:
                continue
            i = min(range(len(spalten)), key=lambda k: abs(spalten[k]["x"] - tok["x"]))
            if abs(spalten[i]["x"] - tok["x"]) > KOPF_ABW:
                continue  # Labelspalte oder Gruppenueberschrift
            spalten[i]["texte"].append((z["y"], tok["x"], tok["text"]))

    for s in spalten:
        s["texte"].sort(key=lambda p: (-p[0], p[1]))
        s["text"] = header_norm(" ".join(p[2] for p in s["texte"]))
        s["faktor"] = None

    for s in spalten:
        s["arm"] = _arm(s["text"])
        s["typ"] = _typ(s["text"])

    if namen and faktor_run is not None:
        arm_idx = [s["index"] for s in spalten if s["arm"]]
        gruppen: list[list[int]] = []
        for i in arm_idx:
            if gruppen and i - gruppen[-1][-1] <= 1:
                gruppen[-1].append(i)
            else:
                gruppen.append([i])
        if len(gruppen) == len(namen):
            for name, gruppe in zip(namen, gruppen):
                for i in gruppe:
                    spalten[i]["faktor"] = name


# --------------------------------------------------------------------------
# Zeilen und Zellen
# --------------------------------------------------------------------------

def _naechste_zahlen_y(block: list[dict], i: int) -> float | None:
    for j in range(i + 1, len(block)):
        if _datenzeile(block[j]):
            return block[j]["y"]
    return None


def _zeilen_bauen(block: list[dict], daten_ab: int) -> list[dict]:
    """Zeilen mit Label oben/unten; Gruppenkopf nur bei x-Abstand.

    Eine Labelzeile oberhalb der Zahlenzeile ist nur dann Teil des Labels,
    wenn sie an derselben Labelkante steht. Steht sie deutlich anders
    (S004/T1: "Gender" 147,2 vs "Female" 235,2), ist sie ein Gruppenkopf
    und wird als eigene Zeile ohne Zahlen ausgewiesen.
    """
    zeilen: list[dict] = []
    pending: list[dict] = []
    i = daten_ab
    while i < len(block):
        z = block[i]
        if _studien_marker(z) or _ist_kopfzeile(z):
            i += 1
            continue
        label, zahlen = _label_runs(z)
        text = " ".join(r["text"].strip() for r in label).strip()
        if zahlen:
            lx = next((r["x"] for r in label if r["x"] is not None), z["x0"])
            gruppen, rest = [], []
            for p in pending:
                if (text and lx is not None and p["x0"] is not None
                        and abs(p["x0"] - lx) > GRUPPE_ABW):
                    gruppen.append(p)
                else:
                    rest.append(p)
            for g in gruppen:
                zeilen.append({"label": g["text"], "label_teile": [g["text"]],
                               "label_inline": "", "y": g["y"],
                               "y_oben": g["y"], "y_unten": g["y"],
                               "zahlen": [], "gruppe": True,
                               "rohzeile": g["text"]})
            pending = []
            teile = [p["text"] for p in rest] + ([text] if text else [])
            if not teile:
                i += 1
                continue
            zeilen.append({"label": " ".join(teile).strip(),
                           "label_teile": teile, "label_inline": text,
                           "y": z["y"], "y_oben": z["y"], "y_unten": z["y"],
                           "zahlen": zahlen, "gruppe": False,
                           "rohzeile": z["text"].strip()})
            # Label-Fortsetzung unter der Zahlenzeile
            j = i + 1
            while j < len(block):
                zz = block[j]
                if _studien_marker(zz) or _ist_kopfzeile(zz):
                    break
                _, zz_zahlen = _label_runs(zz)
                if zz_zahlen:
                    break
                t = zz["text"].strip()
                if not t or NOTE.match(t):
                    break
                naechste = _naechste_zahlen_y(block, j)
                d_prev = abs(zz["y"] - zeilen[-1]["y_unten"])
                d_next = abs(naechste - zz["y"]) if naechste is not None else 1e9
                if d_prev < d_next and d_prev <= 20.0:
                    zeilen[-1]["label"] += " " + t
                    zeilen[-1]["label_teile"].append(t)
                    zeilen[-1]["y_unten"] = zz["y"]
                    j += 1
                else:
                    break
            i = j
            continue
        if text:
            pending.append({"text": text, "x0": z["x0"], "y": z["y"]})
        i += 1
    return zeilen


def _zellen(zeile: dict, spalten: list[dict], seite: int,
            tol: float = SPALTEN_TOL) -> tuple[list[dict], list[str]]:
    fehler: list[str] = []
    zahlen = zeile["zahlen"]
    if len(zahlen) != len(spalten):
        fehler.append(f"zellenzahl {len(zahlen)} != spalten {len(spalten)}")
        return [], fehler
    zellen = []
    for r, s in zip(zahlen, spalten):
        # Entscheidend ist der Abstand zur ZUGEWIESENEN Spalte, nicht zur
        # naechstgelegenen: eine Verschiebung um eine Spalte hat zur falschen
        # Spalte 0 pt und muss trotzdem auffallen.
        d_zu = abs(r["x"] - s["x"]) if r["x"] is not None else None
        if d_zu is not None and d_zu > tol:
            fehler.append(f"spalte_unklar: x={r['x']} vs {s['x']}")
        roh = r["text"].strip()
        text = kern(roh)
        arm = s["arm"] or _arm(zeile["label"])
        # Nur das Zeilenlabel entscheidet ueber Control: "Diff. from Control"
        # im Kopf ist eine Vergleichsspalte, kein Control-Arm.
        rolle = ("control" if p_control(zeile["label"])
                 else "treatment" if arm else "unknown")
        zelle = {"seite": seite, "spalte": s["index"], "spaltentext": s["text"],
                 "faktor": s["faktor"], "arm": arm,
                 "arm_quelle": ("kopf" if s["arm"] else
                                ("zeile" if arm else None)),
                 "rolle": rolle, "typ": s["typ"],
                 "rohtext": roh, "x": r["x"], "y": r["y"],
                 "w": r.get("w", 0),
                 "x_rechts": (round(r["x"] + r["w"], 2)
                              if r.get("w") else None),
                 "run_x": r.get("run_x", r["x"]),
                 "offset": r.get("offset", 0),
                 "abw_zugewiesen": (round(d_zu, 2) if d_zu is not None else None),
                 "abw_rechts": None,
                 "spaltenpruefung": "geometrie" if r["x"] is not None
                 else "reihenfolge",
                 "M": None, "SD": None, "wert": None}
        if s["typ"] == "m_sd":
            pm = PAAR.match(text)
            if pm:
                zelle["M"] = float(pm.group(1))
                zelle["SD"] = float(pm.group(2))
            elif PROZENT.match(text):
                zelle["typ"] = "n_pct"
            elif text in FEHLT:
                pass
            else:
                fehler.append(f"m_sd nicht lesbar: {text!r}")
        else:
            zelle["wert"] = None if text in FEHLT else _zahl(text)
        zellen.append(zelle)
    return zellen, fehler


def _zahl(text: str):
    t = text.replace(",", ".").replace(" ", "")
    m = re.fullmatch(r"[-+]?\d+(?:\.\d+)?", t)
    return float(m.group(0)) if m else None


# --------------------------------------------------------------------------
# Tabelle zusammensetzen
# --------------------------------------------------------------------------

def _mehrdeutigkeiten(zeilen_out: list[dict]) -> None:
    """Doppelte Labels und doppelte (M,SD,Arm,Study) markieren, nie waehlen."""
    seen: dict[tuple, list[int]] = {}
    for k, z in enumerate(zeilen_out):
        seen.setdefault((z["study"], norm(z["label"])), []).append(k)
    for ks in seen.values():
        if len(ks) > 1:
            for k in ks:
                zeilen_out[k]["status"] = "mehrdeutig_zeile"
                if "mehrdeutig_zeile" not in zeilen_out[k]["fehler"]:
                    zeilen_out[k]["fehler"].append("mehrdeutig_zeile")

    werte: dict[tuple, list[tuple[int, int]]] = {}
    for k, z in enumerate(zeilen_out):
        for j, c in enumerate(z["zellen"]):
            if c["typ"] == "m_sd" and c["M"] is not None:
                werte.setdefault((c["M"], c["SD"], c["arm"], z["study"]),
                                 []).append((k, j))
    for orte in werte.values():
        if len(orte) > 1:
            for k, j in orte:
                zeilen_out[k]["zellen"][j]["duplikat"] = True
                if zeilen_out[k]["status"] not in ("gruppe", "mehrdeutig_zeile"):
                    zeilen_out[k]["status"] = "mehrdeutig_zelle"
                if "mehrdeutig_zelle" not in zeilen_out[k]["fehler"]:
                    zeilen_out[k]["fehler"].append("mehrdeutig_zelle")


def tabelle(pdf: str, seite: int, zeilen: list[dict], cap: dict,
            annotation: dict | None, tol: float = SPALTEN_TOL) -> dict:
    block = zeilen[cap["start"]:]
    ende = _block_ende(block, 0, 0)
    block = block[:ende]

    studien: list[tuple[int, str]] = [(i, s) for i, z in enumerate(block)
                                      if (s := _studien_marker(z))]
    daten_ab = next((i for i, z in enumerate(block) if _datenzeile(z)), len(block))
    kopf = [block[i] for i in range(daten_ab) if not _studien_marker(block[i])]
    daten = [z for z in block[daten_ab:] if _datenzeile(z)]
    spalten = _spalten_aus_daten(daten)
    if not daten:
        spalten = []
    elif spalten:
        _kopf_zuordnen(kopf, spalten, annotation)
    else:
        spalten = _kopf_spalten(kopf, annotation)

    m_sd_spalten = [s for s in spalten if s["typ"] == "m_sd"]
    zeilen_out: list[dict] = []
    for z in _zeilen_bauen(block, daten_ab):
        stud = None
        for i, s in studien:
            if block[i]["y"] >= z["y_oben"] - 0.01:
                stud = s
        if z.get("gruppe"):
            z.update({"study": stud, "seite": seite, "zellen": [], "fehler": [],
                      "status": "gruppe", "text_integritaet": True})
            z.pop("zahlen", None)
            zeilen_out.append(z)
            continue
        zellen, fehler = _zellen(z, spalten, seite, tol)
        hat_paar = any(c["typ"] == "m_sd" and c["M"] is not None for c in zellen)
        hat_npct = any(c["typ"] == "n_pct" for c in zellen)
        platzhalter = any(c["typ"] == "m_sd" and c["M"] is None
                          and c["rohtext"].strip() in FEHLT for c in zellen)
        if not m_sd_spalten:
            status = "ohne_m_sd"
        elif any(f.startswith("spalte") for f in fehler):
            status = "spalte_unklar"
        elif any(f.startswith("zellenzahl") for f in fehler):
            status = "unvollstaendig"
        elif hat_paar:
            status = "ok"
        elif hat_npct or platzhalter:
            status = "ohne_m_sd"
        else:
            status = "unvollstaendig"
            fehler.append("kein_m_sd_paar")
        teile = ([z["label_inline"]] if z["label_inline"] else []) \
            + [c["rohtext"] for c in zellen]
        z.update({"study": stud, "seite": seite, "zellen": zellen,
                  "fehler": fehler, "status": status,
                  "text_integritaet": norm(" ".join(teile)) == norm(z["rohzeile"])})
        z.pop("zahlen", None)
        zeilen_out.append(z)

    # Zweiter Geometriebeleg: rechte Zellkante. Nur Diagnose; die primäre
    # Entscheidung bleibt die 6-pt-Regel um die linke Spaltenmitte.
    kanten: dict[int, list[float]] = {}
    for z in zeilen_out:
        for c in z["zellen"]:
            if c.get("x_rechts") is not None:
                kanten.setdefault(c["spalte"], []).append(c["x_rechts"])
    for s in spalten:
        v = sorted(kanten.get(s["index"], []))
        s["x_rechts"] = round(v[len(v) // 2], 2) if v else None
    for z in zeilen_out:
        for c in z["zellen"]:
            s = next((x for x in spalten if x["index"] == c["spalte"]), None)
            if (s and s.get("x_rechts") is not None
                    and c.get("x_rechts") is not None):
                c["abw_rechts"] = round(abs(c["x_rechts"] - s["x_rechts"]), 2)

    _mehrdeutigkeiten(zeilen_out)

    vollstaendig = sum(1 for z in zeilen_out if z["status"] == "ok")
    ohne_msd = sum(1 for z in zeilen_out if z["status"] == "ohne_m_sd")
    gruppen = sum(1 for z in zeilen_out if z["status"] == "gruppe")
    hinweis = None
    if not zeilen_out:
        status = "unvollstaendig"
        hinweis = "keine_zahlenzeilen"
    elif not m_sd_spalten:
        status = "ohne_m_sd"
    elif (vollstaendig and all(z["status"] in ("ok", "gruppe", "ohne_m_sd")
                               for z in zeilen_out)):
        status = "ok"
    else:
        status = "unvollstaendig"
    return {
        "id": cap["id"], "pdf": pdf, "seite": seite,
        "caption": cap["caption"], "caption_zeile": cap["caption_zeile"],
        "studien": [s for _, s in studien],
        "spalten": [{k: s[k] for k in ("index", "x", "x_min", "x_max",
                                       "x_rechts", "text", "arm", "faktor",
                                       "typ") if k in s}
                    for s in spalten],
        "zeilen": zeilen_out,
        "status": status,
        "zahlen": {"zeilen": len(zeilen_out), "zellen":
                   sum(len(z["zellen"]) for z in zeilen_out),
                   "zeilen_ok": vollstaendig,
                   "zeilen_ohne_m_sd": ohne_msd,
                   "zeilen_gruppe": gruppen,
                   "zeilen_unvollstaendig": sum(
                       1 for z in zeilen_out
                       if z["status"] not in ("ok", "ohne_m_sd", "gruppe",
                                               "spalte_unklar")),
                   "zeilen_spalte_unklar": sum(
                       1 for z in zeilen_out if z["status"] == "spalte_unklar"),
                   "text_integritaet_ok": sum(
                       1 for z in zeilen_out if z["text_integritaet"]),
                   "m_sd_spalten": len(m_sd_spalten)},
        "kopfzeilen": [z["text"] for z in kopf],
        "block_ende": ende, "hinweis": hinweis,
        "min_y": min((z["y"] for z in zeilen_out), default=None),
    }


def _kopf_spalten(kopf: list[dict], annotation: dict | None) -> list[dict]:
    """Fallback ohne Datenspalten: Kopfzeile liefert die Spalten selbst."""
    toks = [t for z in kopf for t in _kopf_tokens(z)]
    if len(toks) < 2:
        return []
    spalten = [{"index": i, "x": t["x"], "x_min": t["x"],
                "x_max": t["x"], "texte": [(0, t["x"], t["text"])]}
               for i, t in enumerate(toks[1:])]
    for s in spalten:
        s["text"] = header_norm(" ".join(p[2] for p in s["texte"]))
        s["arm"] = _arm(s["text"])
        s["typ"] = _typ(s["text"])
        s["faktor"] = None
    return spalten


def n_zeilen(tab: dict) -> list[dict]:
    out = []
    if not any(s["typ"] == "n" for s in tab["spalten"]):
        return out
    for z in tab["zeilen"]:
        for c in z["zellen"]:
            if c["typ"] == "n" and c["wert"] is not None:
                out.append({"tabelle": tab["id"], "seite": tab["seite"],
                            "study": z["study"], "zeile": z["label"],
                            "arm_aus_label": _arm(z["label"]),
                            "spaltentext": c["spaltentext"],
                            "wert": int(c["wert"]), "rohtext": c["rohtext"],
                            "x": c["x"], "y": c["y"]})
    return out


def _ohne_caption_scan(seiten: dict, belegt_map: dict,
                       cont_seiten: set) -> list[dict]:
    """Zahlenbloecke ohne Unterschrift sammeln, statt sie zu verwerfen."""
    out: list[dict] = []
    for pdf in seiten:
        for nr, zeilen in seiten[pdf].items():
            belegt = belegt_map.get((pdf, nr), set())
            i = 0
            while i < len(zeilen):
                z = zeilen[i]
                if (i in belegt or len(z["text"]) >= 140 or z["x0"] <= 60
                        or not _datenzeile(z)
                        or len(_label_runs(z)[1]) < 3):
                    i += 1
                    continue
                j = i
                block: list[int] = []
                while (j < len(zeilen) and j not in belegt
                       and len(zeilen[j]["text"]) < 140
                       and _datenzeile(zeilen[j])
                       and len(_label_runs(zeilen[j])[1]) >= 3):
                    block.append(j)
                    j += 1
                if len(block) >= 2 and not (
                        (pdf, nr) in cont_seiten
                        and zeilen[block[0]]["y"] > 500):
                    out.append({
                        "id": f"{pdf}/OC{nr}_{i}", "pdf": pdf, "seite": nr,
                        "status": "ohne_caption", "y": zeilen[block[0]]["y"],
                        "erste_zeile": zeilen[block[0]]["text"].strip(),
                        "zeilen": len(block),
                        "hinweis": "zahlenblock ohne Unterschrift; nicht als "
                                   "Tabelle rekonstruiert"})
                i = j
    return out


def main() -> int:
    dump = "--dump" in sys.argv
    annotation = json.loads(ANNOTATION.read_text(encoding="utf-8")) \
        if ANNOTATION.exists() else {}
    out = {"phase": "24A", "status": "parser, kein netz, keine modellaufrufe",
           "toleranzen": {"y": Y_TOL, "sup": SUP_TOL, "col_gap": COL_GAP,
                          "spalten_tol": SPALTEN_TOL, "gruppe_abw": GRUPPE_ABW,
                          "kopf_abw": KOPF_ABW,
                          "kopf_fragment": KOPF_FRAGMENT},
           "pdfs": {}, "tabellen": [], "ohne_caption": [], "n_zeilen": []}
    seiten: dict[str, dict[int, list[dict]]] = {}
    belegt_map: dict[tuple[str, int], set[int]] = {}
    caps_map: dict[tuple[str, int], list] = {}
    for pdf, pfad in PDFS.items():
        reader = PdfReader(str(pfad))
        out["pdfs"][pdf] = {"pfad": str(pfad.relative_to(ROOT)),
                            "seiten": len(reader.pages)}
        seiten[pdf] = {}
        for nr, page in enumerate(reader.pages, start=1):
            zeilen = _zeilen(_seiten_runs(page))
            seiten[pdf][nr] = zeilen
            caps = [(i, c) for i, _ in enumerate(zeilen)
                    if (c := _caption(zeilen, i, nr, pdf))]
            caps_map[(pdf, nr)] = caps
            belegt: set[int] = set()
            for k, (i, cap) in enumerate(caps):
                ende = caps[k + 1][0] if k + 1 < len(caps) else len(zeilen)
                belegt.update(range(i, ende))
                tab = tabelle(pdf, nr, zeilen, cap, annotation.get(pdf))
                out["tabellen"].append(tab)
                out["n_zeilen"].extend(n_zeilen(tab))
                if dump:
                    print(f"\n### {tab['id']} S.{nr} status={tab['status']} "
                          f"studien={tab['studien']} spalten={len(tab['spalten'])}")
                    for s in tab["spalten"]:
                        print(f"   col{s['index']:2d} x={s['x']:7.2f} "
                              f"{s['typ']:<9} {s['arm'] or '-':<8} "
                              f"f={s['faktor'] or '-':<16} {s['text'][:60]}")
                    for zz in tab["zeilen"]:
                        print(f"   [{zz['study']}] {zz['label'][:42]:<42} "
                              f"{zz['status']:<15} {str(zz['fehler'])[:70]}")
            belegt_map[(pdf, nr)] = belegt
    # Fortsetzung auf der Folgeseite: Tabellenblock endet am Seitenfuss und
    # die naechste Seite beginnt mit Datenzeilen vor jeder neuen Unterschrift.
    for t in out["tabellen"]:
        if t.get("min_y") is None or t["min_y"] >= 80:
            continue
        nxt = seiten[t["pdf"]].get(t["seite"] + 1) or []
        cont = 0
        roh: list[str] = []
        for z in nxt:
            text = z["text"].strip()
            if CAPTION.match(text) or NOTE.match(text):
                break
            if _datenzeile(z):
                cont += 1
                roh.append(text)
        if cont:
            t["status"] = "seitenuebergreifend"
            t["fortsetzung"] = {"seite": t["seite"] + 1, "zeilen": cont,
                                "rohzeilen": roh,
                                "hinweis": "Fortsetzung im Textlayer verschoben; "
                                           "Zeilen nicht zugeordnet"}

    # Zahlenbloecke ohne Unterschrift: nicht stillschweigend verwerfen.
    cont_seiten = {(t["pdf"], t["fortsetzung"]["seite"])
                   for t in out["tabellen"] if t.get("fortsetzung")}
    out["ohne_caption"] = _ohne_caption_scan(seiten, belegt_map, cont_seiten)

    # Sensitivitaet: dieselben Tabellen mit 14 pt. Nur zur Diagnose; die
    # primaere Ausgabe bleibt bei den praeregistrierten 6 pt.
    sens_zeilen: list[dict] = []
    sens_tabellen: list[dict] = []
    for (pdf, nr), caps in caps_map.items():
        for _, cap in caps:
            t6 = next((t for t in out["tabellen"] if t["id"] == cap["id"]), None)
            if t6 is None:
                continue
            t14 = tabelle(pdf, nr, seiten[pdf][nr], cap, annotation.get(pdf),
                          tol=SPALTEN_TOL_SENS)
            sens_tabellen.append({"id": t14["id"], "status": t14["status"],
                                  "zahlen": t14["zahlen"],
                                  "spalten": t14["spalten"],
                                  "zeilen": t14["zeilen"]})
            for a, b in zip(t6["zeilen"], t14["zeilen"]):
                if (a["status"] == "spalte_unklar"
                        and b["status"] != "spalte_unklar"):
                    abw = [c["abw_zugewiesen"] for c in a["zellen"]
                           if c.get("abw_zugewiesen") is not None]
                    sens_zeilen.append({
                        "tabelle": t6["id"], "study": a["study"],
                        "label": a["label"], "status_6pt": a["status"],
                        "status_14pt": b["status"],
                        "max_abw": max(abw) if abw else None})
    out["sensitivity_14pt"] = {"toleranz": SPALTEN_TOL_SENS,
                               "zeilen": sens_zeilen,
                               "tabellen": sens_tabellen}

    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / "rekonstruktion.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTabellen: {len(out['tabellen'])}, n-Zeilen: {len(out['n_zeilen'])}")
    print(f"geschrieben: {ZIEL / 'rekonstruktion.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
