"""Prueft Modellbehauptungen gegen das XML. Deterministisch, ohne Modell, ohne Netz.

Grundsaetze:
- Der Code liest jede genannte Stelle selbst. Von der Modellantwort nimmt er
  nur die Behauptung und die Koordinaten, nie die Begruendung.
- Er sucht sich keine andere Korrelation aus. Findet er weitere moegliche
  Stellen, meldet er Mehrdeutigkeit.
- Drei Ergebnisse: bestaetigt, widerspruechlich, nicht pruefbar. Alles
  Fehlende oder Unklare ist "nicht pruefbar" und nie eine Bestaetigung.
- `bestaetigt` heisst: Behauptung passt zum Dokument. Es ist keine Freigabe.
"""
from __future__ import annotations

import json
import math
import re
from decimal import Decimal, InvalidOperation
from typing import Dict, List, Optional, Tuple

from research_agent.meta.extraktion_skills.dokument import Dokument, Tabelle, normal

JA, NEIN, OFFEN = "bestätigt", "widersprüchlich", "nicht automatisiert prüfbar"
ARTEN = ("Pearson", "Spearman", "Kendall")
RICHTUNGEN = ("higher_is_worse", "higher_is_better", "higher_is_more")
UMKEHR = {"higher_is_worse": "higher_is_better", "higher_is_better": "higher_is_worse"}
WELLE = re.compile(r"(?i)\b(?:T|P|W|wave|time|phase)\s?-?([1-9])\b|(?<=[A-Za-z])[TPW]([1-9])\b")
MSD = re.compile(r"(-?\d+(?:\.\d+)?)\s*(?:±|\+/-|\+/−|\()\s*(\d+(?:\.\d+)?)\)?")


def befund(pruefung: str, ergebnis: str, grund: str, stelle: str = "", **gelesen) -> Dict:
    return {"pruefung": pruefung, "ergebnis": ergebnis, "grund": grund, "stelle": stelle, "vom_code_gelesen": gelesen}


def gesamt(befunde: List[Dict]) -> str:
    """Ein Widerspruch schlaegt alles; bestaetigt nur, wenn jede Pruefung bestaetigt ist."""
    e = [b["ergebnis"] for b in befunde]
    return NEIN if NEIN in e else JA if e and all(x == JA for x in e) else OFFEN


def koeffizient(text) -> Optional[Decimal]:
    """Erste Zahl, Minuszeichen vereinheitlicht. `.157**` -> 0.157, `0.250a` -> 0.250."""
    m = re.match(r"\s*(-?)\s*(\d*[.,]\d+|\d+)", re.sub("[−–]", "-", str(text if text is not None else "")))
    try:
        return Decimal(m.group(1) + m.group(2).replace(",", ".")) if m else None
    except InvalidOperation:
        return None


def ganzzahl(wert) -> Optional[int]:
    return wert if isinstance(wert, int) and not isinstance(wert, bool) and wert > 0 else None


def _glatt(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def _zahlen_n(text: str) -> List[int]:
    """Ganze Zahlen ab 10, Tausendertrennzeichen aufgeloest, Dezimalzahlen und Prozente nicht."""
    return [int(re.sub(r"[, \u2009\u202f]", "", z)) for z in re.findall(r"(?<![\d.,])\d{1,3}(?:[, \u2009\u202f]\d{3})+(?![\d.]\d|\d)|(?<![\d.,])\d{2,}(?!\.?\d|,\d|\s?%)", text or "")]


def _dict(x) -> Dict:
    return x if isinstance(x, dict) else {}


def beleg(d: Dokument, b, name: str) -> Tuple[Optional[Dict], str]:
    """(Befund bei Mangel, Belegtext). Das Zitat muss an der genannten Stelle stehen."""
    b = _dict(b)
    zitat, p, t = _glatt(str(b.get("quote") or "")), b.get("paragraph"), b.get("table")
    if not zitat or not (p or t):
        return befund(name, OFFEN, "Fundstelle oder Zitat fehlt"), ""
    if p:
        if p not in d.absaetze:
            return befund(name, NEIN, f"Absatz {p} gibt es nicht", str(p)), ""
        quelle = d.absaetze[p][1]
    else:
        if t not in d.tabellen:
            return befund(name, NEIN, f"Tabelle {t} gibt es nicht", str(t)), ""
        tab = d.tabellen[t]
        quelle = " ".join([tab.label, tab.titel, tab.fuss] + [" ".join(z) for z in tab.gitter])
    if len(zitat) < 4:
        return befund(name, OFFEN, "Zitat zu kurz", str(p or t)), ""
    if zitat not in _glatt(quelle):
        sonst = [k for k, (_, x) in d.absaetze.items() if zitat in x]
        return befund(name, NEIN, f"Zitat steht nicht an der genannten Stelle{', sondern in ' + ', '.join(sonst) if sonst else ' und nirgends im Text'}", str(p or t)), ""
    return None, zitat


# --- Variablen und Beschriftungen ---------------------------------------------

def _woerter(text: str) -> set:
    ohne = {"scale", "score", "scores", "total", "index", "short", "version", "global", "with", "variable"}
    return {w for w in re.sub(r"\b\d+(?=[a-z])", "", normal(text)).split() if len(w) >= 4 and w not in ohne}


def _langform(kurz: str, davor: str) -> str:
    """Langform direkt vor `(KURZ)`: Buchstaben von hinten abgleichen, der erste am Wortanfang."""
    i, j = len(davor) - 1, len(kurz) - 1
    while j >= 0:
        c = kurz[j].lower()
        if not c.isalnum():
            j -= 1
            continue
        while i >= 0 and (davor[i].lower() != c or j == 0 and i > 0 and davor[i - 1].isalnum()):
            i -= 1
        if i < 0:
            return ""
        i, j = i - 1, j - 1
    return davor[i + 1:].strip()


def langformen(d: Dokument, kurz: str) -> List[str]:
    """Was das Dokument selbst als Langform eines Kuerzels druckt: `lang (KURZ)` oder `KURZ, lang` / `KURZ: lang` / `KURZ = lang`."""
    if kurz in d.kuerzel:
        return d.kuerzel[kurz]
    k = re.escape(kurz)
    aus = [_langform(kurz, re.split(r"[().;:]", d.text[max(0, m.start() - 120):m.start()])[-1]) for m in re.finditer(rf"\(\s*{k}\b", d.text) if kurz]
    aus += [m.group(1) for m in re.finditer(rf"(?<![\w-]){k}\s*[,:=]+\s*([A-Za-z][A-Za-z\s–-]{{3,60}})", d.text) if m.group(1)[0].lower() == kurz[0].lower()]
    d.kuerzel[kurz] = sorted({x for x in aus if x})
    return d.kuerzel[kurz]


def passt(variable: str, beschriftung: str, d: Dokument) -> bool:
    """Traegt die Beschriftung die Variable? Woertlich oder ueber ein im Dokument erklaertes Kuerzel."""
    ziel = _woerter(variable)
    if not ziel:
        return False
    if ziel <= _woerter(beschriftung):
        return True
    ohne_welle = re.sub(r"(?<=[A-Z])[TPW]\d\b", "", beschriftung)
    kuerzel = re.findall(r"(?<![A-Za-z])[A-Z][A-Za-z]*[A-Z][A-Za-z]*(?:-[A-Z]+)*(?![A-Za-z])", ohne_welle)
    return any(ziel <= _woerter(lang) for k in kuerzel for lang in langformen(d, k))


def nennt(name: str, satz: str, d: Dokument) -> bool:
    """Nennt der Satz das Instrument, mit Namen oder einem im Dokument erklaerten Kuerzel?"""
    if normal(name) and f" {normal(name)} " in f" {normal(satz)} ":
        return True
    kurz = re.findall(r"(?<![A-Za-z])[A-Z][A-Za-z]*[A-Z](?:-[A-Z]+)*(?![A-Za-z])", satz)
    return any(normal(name) == normal(lang) for k in kurz for lang in langformen(d, k)) or any(normal(lang) in normal(satz) for lang in langformen(d, name) if len(name) > 1)


def _ohne_nummer(text: str) -> str:
    return normal(re.sub(r"^\s*\d+\s*[.):]?\s*", "", text or ""))


def spaltenname(t: Tabelle, spalte: int) -> Tuple[List[str], str]:
    """(Kopfebenen, Fehler). Eine Nummer im Kopf wird ueber die so nummerierte Zeile aufgeloest."""
    kopf = t.spaltenkopf(spalte)
    if not kopf:
        return [], "Spalte hat keinen Kopf"
    m = re.fullmatch(r"\(?(\d{1,2})\)?\.?", kopf[-1])
    if not m:
        return kopf, ""
    ziele = [k for k in (t.zeilenkopf(r) for r in t.datenzeilen()) if k and any(re.match(rf"\(?{m.group(1)}\)?(?:[.):\s]|$|(?=[A-Za-z]))", x) for x in k)]
    if len(ziele) != 1:
        return kopf, f"Spaltennummer {m.group(1)} gehört zu {len(ziele)} Zeilen"
    return kopf + ziele[0], ""


def _beschriftung_gleich(behauptet: str, echt: List[str]) -> Optional[bool]:
    if not normal(behauptet):
        return None
    formen = {f(x) for x in echt + [" ".join(echt)] + [" ".join(echt[-2:])] for f in (normal, _ohne_nummer)} - {""}
    return bool({normal(behauptet), _ohne_nummer(behauptet)} - {""} & formen)


def _wellen(texte: List[str]) -> set:
    return {a or b for t in texte for a, b in WELLE.findall(t)}


# --- Korrelation --------------------------------------------------------------

def pruefe_korrelation(d: Dokument, a) -> List[Dict]:
    a = _dict(a)
    if a.get("status") != "found":
        grund = {"not_reported": "Modell meldet: nicht berichtet", "unclear": "Modell meldet: unklar"}.get(a.get("status"), "keine Korrelationsangabe")
        return [befund("korrelation", OFFEN, grund)]
    r = koeffizient(a.get("coefficient"))
    if r is None:
        return [befund("wert", OFFEN, "Koeffizient fehlt oder ist keine Zahl")]
    if abs(r) > 1:
        return [befund("wert", NEIN, f"{r} liegt außerhalb von -1 bis 1")]
    ort = _dict(a.get("location"))
    if ort.get("table"):
        aus, tab = _tabellenwert(d, a, r, ort)
    elif ort.get("paragraph"):
        aus, tab = _textwert(d, a, r, ort), None
    else:
        aus, tab = [befund("wert", OFFEN, "keine Fundstelle genannt")], None
    return aus + [_art(d, a, tab)]


def _tabellenwert(d: Dokument, a: Dict, r: Decimal, ort: Dict) -> Tuple[List[Dict], Optional[Tabelle]]:
    t = d.tabellen.get(ort["table"])
    if t is None:
        return [befund("wert", NEIN, f"Tabelle {ort['table']} gibt es nicht", str(ort["table"]))], None
    z, s = ganzzahl(ort.get("row")), ganzzahl(ort.get("column"))
    wo = f"{t.kennung} R{z} C{s}"
    if not z or not s:
        return [befund("wert", OFFEN, "Zeile oder Spalte fehlt", t.kennung)], t
    zelle = t.zelle(z, s)
    if zelle is None:
        return [befund("wert", NEIN, "diese Zelle gibt es in der Tabelle nicht", wo)], t
    if z <= t.kopfzeilen:
        return [befund("wert", NEIN, "die Stelle ist eine Kopfzeile", wo, zelle=zelle)], t
    aus, echt = [], koeffizient(zelle)
    if echt is None:
        aus.append(befund("wert", NEIN, "in der Zelle steht keine Zahl", wo, zelle=zelle))
    elif echt != r:
        aus.append(befund("wert", NEIN, "Vorzeichen weicht ab" if echt == -r else "in der Zelle steht ein anderer Wert", wo, zelle=zelle))
    elif MSD.search(zelle) and "±" in zelle or re.match(r"\s*\d+\s*\(", zelle):
        aus.append(befund("wert", OFFEN, "Zelle sieht nach Mittelwert oder Häufigkeit aus", wo, zelle=zelle))
    else:
        aus.append(befund("wert", JA, "Zelle enthält genau diesen Wert", wo, zelle=zelle))

    zk, (sk, fehler) = t.zeilenkopf(z), spaltenname(t, s)
    gelesen = {"zeile": zk, "spalte": sk}
    gleich_z, gleich_s = _beschriftung_gleich(ort.get("row_label"), zk), _beschriftung_gleich(ort.get("column_label"), sk)
    if gleich_z is False or gleich_s is False:
        aus.append(befund("beschriftung", NEIN, f"{'Zeile' if gleich_z is False else 'Spalte'} heißt in der Tabelle anders", wo, **gelesen))
    elif fehler or gleich_z is None or gleich_s is None:
        aus.append(befund("beschriftung", OFFEN, fehler or "Zeilen- oder Spaltenname nicht genannt", wo, **gelesen))
    else:
        aus.append(befund("beschriftung", JA, "Zeile und Spalte heißen wie behauptet", wo, **gelesen))

    aus.append(_paar(d, t, a, z, s, zk, sk, wo))
    aus.append(_welle(a, zk, sk, t, wo))
    return aus, t


def _paar(d, t, a, z, s, zk, sk, wo) -> Dict:
    """Gehoeren Zeile und Spalte zu den beiden gefragten Variablen, und nur sie?"""
    va, vb = str(a.get("variable_a") or ""), str(a.get("variable_b") or "")
    zt, st = " ".join(zk), " ".join(sk)
    gerade, quer = (passt(va, zt, d), passt(vb, st, d)), (passt(vb, zt, d), passt(va, st, d))
    if not (all(gerade) or all(quer)):
        return befund("variablenpaar", OFFEN, "Beschriftungen lassen sich den Variablen nicht eindeutig zuordnen", wo, zeile=zk, spalte=sk)
    if all(gerade) and all(quer):
        return befund("variablenpaar", OFFEN, "beide Variablen passen zu beiden Beschriftungen", wo, zeile=zk, spalte=sk)
    vz, vs = (va, vb) if all(gerade) else (vb, va)
    andere = [f"R{i}" for i in t.datenzeilen() if i != z and passt(vz, " ".join(t.zeilenkopf(i)), d) and koeffizient(t.zelle(i, s)) is not None]
    breite = len(t.gitter[z - 1])
    andere += [f"C{j}" for j in range(1, breite + 1) if j != s and passt(vs, " ".join(spaltenname(t, j)[0]), d) and koeffizient(t.zelle(z, j)) is not None]
    if andere:
        return befund("variablenpaar", OFFEN, "weitere Zeilen oder Spalten passen ebenso: " + ", ".join(andere), wo, zeile=zk, spalte=sk)
    return befund("variablenpaar", JA, "nur diese Zeile und Spalte passen zum gefragten Paar", wo, zeile=zk, spalte=sk)


def _welle(a, zk, sk, t, wo) -> Dict:
    zw, sw = _wellen(zk), _wellen(sk)
    genannt = _wellen([str(a.get("wave") or "")]) or set(re.findall(r"^\s*(\d)\s*$", str(a.get("wave") or "")))
    if re.search(r"(?i)\bpilot|pre-?test", t.titel):
        return befund("messzeitpunkt", OFFEN, "Tabelle gehört laut Titel zu einer Vorstudie", wo)
    if len(zw) > 1 or len(sw) > 1:
        return befund("messzeitpunkt", OFFEN, "mehrere Messzeitpunkte in einer Beschriftung", wo)
    if zw and sw and zw != sw:
        return befund("messzeitpunkt", NEIN, f"Zeile ist Messung {min(zw)}, Spalte Messung {min(sw)}", wo)
    gedruckt = zw | sw
    if gedruckt and genannt and gedruckt != genannt:
        return befund("messzeitpunkt", NEIN, f"gedruckt ist Messung {min(gedruckt)}, behauptet {min(genannt)}", wo)
    if bool(gedruckt) != bool(genannt) or bool(zw) != bool(sw):
        return befund("messzeitpunkt", OFFEN, "Messzeitpunkt nur teilweise angegeben", wo)
    return befund("messzeitpunkt", JA, "Messzeitpunkt stimmt überein" if gedruckt else "keine Messzeitpunkte gedruckt oder behauptet", wo)


def _textwert(d: Dokument, a: Dict, r: Decimal, ort: Dict) -> List[Dict]:
    mangel, satz = beleg(d, ort, "wert")
    if mangel:
        return [mangel]
    ohne_p = re.sub(r"(?i)\bp\s*(?:-?values?)?\s*[<>=≤≥]\s*\.?\d*\.?\d+|\d+(?:\.\d+)?\s?%\s*(?:CI[^)]*)?", " ", re.sub("[−–]", "-", satz))
    werte = [w for w in (koeffizient(x) for x in re.findall(r"(?<![\d.])-?\s?(?:0|1)?[.,]\d+", ohne_p)) if w is not None]
    if r not in werte:
        return [befund("wert", NEIN, "Vorzeichen weicht ab" if -r in werte else "der Wert steht nicht im Zitat", ort["paragraph"], werte=[str(w) for w in werte])]
    aus = [befund("wert", JA, "der Wert steht im Zitat", ort["paragraph"], werte=[str(w) for w in werte])]
    va, vb = str(a.get("variable_a") or ""), str(a.get("variable_b") or "")
    if len(set(werte)) > 1 or re.search(r"(?i)respectively", satz):
        aus.append(befund("variablenpaar", OFFEN, "der Satz nennt mehrere Werte; die Zuordnung ist nicht maschinell entscheidbar", ort["paragraph"]))
    elif passt(va, satz, d) and passt(vb, satz, d):
        aus.append(befund("variablenpaar", JA, "der Satz nennt beide Variablen und nur einen Wert", ort["paragraph"]))
    else:
        aus.append(befund("variablenpaar", OFFEN, "der Satz nennt nicht beide Variablen erkennbar", ort["paragraph"]))
    im_satz, genannt = _wellen([satz]), _wellen([str(a.get("wave") or "")])
    gleich = im_satz == genannt and len(im_satz) < 2
    aus.append(befund("messzeitpunkt", JA if gleich else OFFEN, "Messzeitpunkt stimmt überein" if gleich else "Messzeitpunkt im Satz und in der Behauptung nicht gleich klar", ort["paragraph"]))
    return aus


def _art(d: Dokument, a: Dict, t: Optional[Tabelle]) -> Dict:
    """Eigene Suche im Dokument; die Tabelle selbst geht vor."""
    def genannt(text):
        return {x for x in ARTEN if re.search(rf"\b{x}", text, re.I)}
    art, im_text = a.get("type"), genannt(d.text)
    an_tabelle = genannt(" ".join([t.titel, t.fuss] + [" ".join(z) for z in t.gitter])) if t else set()
    if art not in ARTEN:
        if im_text:
            return befund("korrelationsart", OFFEN, "Modell meldet keine Art, im Dokument steht: " + ", ".join(sorted(im_text)))
        return befund("korrelationsart", OFFEN, "keine Korrelationsart im Dokument gefunden")
    if an_tabelle and art not in an_tabelle:
        return befund("korrelationsart", NEIN, f"an der Tabelle steht {', '.join(sorted(an_tabelle))}", t.kennung)
    if not im_text:
        return befund("korrelationsart", NEIN, f"{art} kommt im Dokument nicht vor")
    if art not in im_text:
        return befund("korrelationsart", NEIN, f"im Dokument steht nur {', '.join(sorted(im_text))}")
    if len(an_tabelle) > 1 or len(im_text) > 1 and an_tabelle != {art}:
        return befund("korrelationsart", OFFEN, "mehrere Korrelationsarten im Dokument: " + ", ".join(sorted(im_text)))
    mangel, zitat = beleg(d, a.get("type_evidence"), "korrelationsart")
    if mangel:
        return mangel
    if art not in genannt(zitat):
        return befund("korrelationsart", OFFEN, f"das Zitat nennt {art} nicht")
    return befund("korrelationsart", JA, "einzige Art im Dokument, mit Zitat belegt" if not an_tabelle else "steht an der Tabelle")


# --- Fallzahl -----------------------------------------------------------------

ROLLEN = {"recruited": r"distribut\w*|invit\w*|approach\w*|recruit\w*|enrol\w*|sent\b|issued",
          "completed": r"complet\w*|return\w*|collect\w*|respond\w*|received|submitted",
          "analysed": r"valid\b|final\b|analy[sz]\w*|includ\w*|retain\w*|remain\w*|eligible|usable"}


def _rolle_am_naechsten(satz: str, n: int) -> set:
    """Rollenwoerter mit dem kleinsten Abstand zur Zahl."""
    roh = re.sub(r"(?<=\d)[, \u2009\u202f](?=\d{3}\b)", "", satz)
    abstand = {}
    for z in re.finditer(rf"(?<!\d){n}(?!\d)", roh):
        for rolle, muster in ROLLEN.items():
            for w in re.finditer(rf"(?i)\b(?:{muster})", roh):
                x = max(w.start() - z.end(), z.start() - w.end())
                abstand[rolle] = min(x, abstand.get(rolle, 10 ** 6))
    nah = min(abstand.values(), default=None)
    return {r for r, x in abstand.items() if x == nah}


def tabellen_n(t: Tabelle, zeile: Optional[int]) -> Dict[int, str]:
    """Fallzahlen, die an der Tabelle selbst stehen: Titel, Fussnote, Kopf oder N-Spalte der Zeile."""
    aus = {}
    for ort, text in (("Titel", t.titel), ("Fußnote", t.fuss), ("Tabellenkopf", " ".join(c for z in t.gitter[:t.kopfzeilen] for c in z))):
        for m in re.finditer(r"(?i)\bN\s*=\s*(\d{1,3}(?:[, \u2009\u202f]\d{3})+|\d+)", text):
            aus.setdefault(int(re.sub(r"\D", "", m.group(1))), ort)
    if zeile:
        for j in range(1, len(t.gitter[zeile - 1]) + 1):
            if t.spaltenkopf(j)[-1:] and normal(t.spaltenkopf(j)[-1]) == "n":
                roh = re.sub(r"[, \u2009\u202f]", "", t.zelle(zeile, j))
                if roh.isdigit():
                    aus.setdefault(int(roh), f"N-Spalte C{j}")
    return aus


def pruefe_fallzahl(d: Dokument, a, korrelation=None) -> List[Dict]:
    a, aus, werte = _dict(a), [], {}
    if not a:
        return [befund("fallzahl", OFFEN, "keine Fallzahlangabe")]
    for rolle in ("recruited", "completed", "analysed", "for_result"):
        x = _dict(a.get(rolle))
        if not x:
            continue
        n, name = ganzzahl(x.get("value")), f"n_{rolle}"
        if n is None:
            aus.append(befund(name, OFFEN, "keine ganze Zahl"))
            continue
        mangel, zitat = beleg(d, x, name)
        if mangel:
            aus.append(mangel)
            continue
        wo = str(x.get("paragraph") or x.get("table"))
        if n not in _zahlen_n(zitat):
            aus.append(befund(name, NEIN, f"{n} steht nicht im Zitat", wo, zahlen=_zahlen_n(zitat)))
            continue
        werte[rolle] = n
        if rolle != "for_result":
            nah = _rolle_am_naechsten(zitat, n)
            klar = nah == {rolle}
            aus.append(befund(name, JA if klar else OFFEN, "Zahl und Bedeutung stehen im Zitat" if klar else
                              f"die Zahl steht näher bei: {', '.join(sorted(nah)) or 'keinem eindeutigen Wort'}", wo))
    folge = [werte[k] for k in ("recruited", "completed", "analysed", "for_result") if k in werte]
    if folge != sorted(folge, reverse=True):
        aus.append(befund("n_reihenfolge", NEIN, f"Fallzahlen müssten abnehmen: {folge}"))

    ort = _dict(_dict(korrelation).get("location"))
    t, zeile = d.tabellen.get(ort.get("table")), ganzzahl(ort.get("row"))
    an = tabellen_n(t, zeile if zeile and zeile <= len(t.gitter) else None) if t else {}
    n, analysiert = werte.get("for_result"), werte.get("analysed")
    if len(an) > 1:
        aus.append(befund("n_fuer_ergebnis", OFFEN, "an der Tabelle stehen mehrere Fallzahlen", t.kennung, fallzahlen={str(k): v for k, v in an.items()}))
    elif an:
        echt, wo = next(iter(an.items()))
        if n is None:
            aus.append(befund("n_fuer_ergebnis", OFFEN, f"an der Tabelle steht n = {echt}, das Modell nennt keine Fallzahl zum Ergebnis", t.kennung, fallzahlen={str(k): v for k, v in an.items()}))
        else:
            aus.append(befund("n_fuer_ergebnis", JA if echt == n else NEIN, f"{wo}: n = {echt}", t.kennung, fallzahlen={str(k): v for k, v in an.items()}))
        if analysiert and analysiert != echt:
            aus.append(befund("n_widerspruch", NEIN, f"ausgewertet laut Text {analysiert}, an der Tabelle {echt}", t.kennung))
    elif n is not None and ort.get("paragraph") and _dict(a.get("for_result")).get("paragraph") == ort["paragraph"]:
        aus.append(befund("n_fuer_ergebnis", JA, "Fallzahl steht im selben Absatz wie der Wert", ort["paragraph"]))
    else:
        aus.append(befund("n_fuer_ergebnis", OFFEN, "für genau dieses Ergebnis ist keine Fallzahl gedruckt; die ausgewertete Stichprobe ist nur ein Anhaltspunkt", n_ausgewertet=analysiert))
    for k in a.get("conflicts") or []:
        mangel, zitat = beleg(d, k, "n_widerspruch")
        wert = ganzzahl(_dict(k).get("value"))
        if not mangel and wert in _zahlen_n(zitat):
            aus.append(befund("n_widerspruch", NEIN, f"im Dokument steht auch {wert}", str(k.get("paragraph") or k.get("table"))))
        else:
            aus.append(mangel or befund("n_widerspruch", OFFEN, "gemeldeter Widerspruch ist nicht belegt"))
    return aus


# --- Skalen -------------------------------------------------------------------

SCHLECHT = r"poor\w*|worse\w*|bad(?!ge)\w*|lower (?:sleep )?quality|more severe|greater severity|more (?:sleep )?(?:problems|disturb\w*)|disturbed"
GUT = r"better|good\b|higher (?:sleep )?quality|superior|healthier"
MEHR = r"(?:more|greater|higher|stronger|increased|severer?|elevated)\s(?:\w+\s){0,4}?(?:addict\w*|dependen\w*|risk|severity|tendency|level\w*|degree|usage|use|problem\w*|symptom\w*|inclination)"
GRENZE = r"(?i)cut-?\s?off|(?:scores?|PSQI|total)\s*(?:of\s*)?(?:[<>≤≥]|above|below|over|exceeding|greater than|higher than|more than|less than)\s*\d|\d+ or (?:higher|more|above|less|lower)"
UMPOLUNG = r"(?i)\b(?:reversed|reverse[- ]?(?:scor|cod|key)\w*|invert\w*|recod\w+)\b"


def richtung(satz: str) -> Optional[str]:
    """Richtung, die ein Satz ausdruecklich druckt. Grenzwerte zaehlen nicht, Unklares ergibt None."""
    s = re.sub(r"(?i)(?=\b(?:higher|lower)\s(?:[\w-]+\s){0,3}(?:scores?|values?)\b)", "; ", re.sub(GRENZE, " # ", satz))
    funde = set()
    for m in re.finditer(r"(?i)\b(higher|lower|larger|greater|increas\w+|smaller)\b(?:\s(?:the|total|global|overall|sum|its|a|\w+-?\w*)){0,4}?\s*(?:scores?|values?|points?|totals?|is|are|,|the score)?[^.;#]{0,40}?\b(indicat\w*|reflect\w*|signif\w*|represent\w*|denot\w*|mean\w*|suggest\w*|correspond\w*|point\w*|the|is)\b([^.;#]{0,90})", s):
        hoch, rest = not re.match(r"(?i)lower|smaller", m.group(1)), m.group(3)
        fund = [(x.start(), k) for k, mu in (("higher_is_worse", SCHLECHT), ("higher_is_better", GUT), ("higher_is_more", MEHR)) for x in [re.search(rf"(?i)\b(?:{mu})", rest)] if x]
        if fund:
            k = min(fund)[1]
            funde.add(k if hoch or k == "higher_is_more" and re.match(r"(?i)\s*(?:a |the )?(?:lower|less)", rest) else UMKEHR.get(k, ""))
    if re.search(r"(?i)scores?[^.;]{0,60}increase[^.;]{0,40}quality decreases", s):
        funde.add("higher_is_worse")
    return funde.pop() if len(funde) == 1 and "" not in funde else None


def kennwerte(mittel: float, sd: Optional[float], unten: float, oben: float, n: Optional[int] = None) -> Tuple[str, str]:
    """Passen Mittelwert und Streuung in den moeglichen Bereich einer Skala?"""
    if mittel > oben:
        return NEIN, f"Mittelwert {mittel} liegt über dem Höchstwert {oben}"
    if mittel < unten:
        return OFFEN, f"Mittelwert {mittel} liegt unter dem Mindestwert {unten}; möglich wäre ein Mittelwert je Frage"
    if sd is not None:
        grenze = math.sqrt((mittel - unten) * (oben - mittel)) * (math.sqrt(n / (n - 1)) if n and n > 1 else 1)
        if sd > grenze + 0.05:
            return NEIN, f"Streuung {sd} ist größer als rechnerisch möglich ({grenze:.2f})"
    return JA, "Mittelwert und Streuung liegen im möglichen Bereich"


def _mittel_sd(t: Tabelle, zeile: int) -> Tuple[Optional[float], Optional[float], str]:
    """Mittelwert und Streuung der Zeile, nur aus klar benannten Spalten."""
    m = s = None
    for j in range(1, len(t.gitter[zeile - 1]) + 1):
        kopf, zelle = re.sub(r"\s", "", " ".join(t.spaltenkopf(j)[-1:])).lower(), re.sub("[−–]", "-", t.zelle(zeile, j))
        if re.fullmatch(r"(m|mean)[,(]?(±|\+/-)?\(?sd\)?", kopf):
            f = MSD.search(zelle)
            if f:
                return float(f.group(1)), float(f.group(2)), f"C{j}"
        elif kopf in ("m", "mean", "sd") and re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", zelle):
            if kopf == "sd":
                s = float(zelle)
            else:
                m = float(zelle)
    return m, s, "M- und SD-Spalte"


def pruefe_skalen(d: Dokument, a, korrelation=None) -> List[Dict]:
    if not isinstance(a, list) or not a:
        return [befund("skala", OFFEN, "keine Skalenangabe")]
    aus, k = [], _dict(korrelation)
    for roh in a:
        x = _dict(roh)
        var = x.get("variable")
        aus += [{**b, "pruefung": f"{b['pruefung']}:{var}"} for b in _skala(d, x, k)]
    fehlt = {"variable_a", "variable_b"} - {_dict(x).get("variable") for x in a}
    if k and fehlt:
        aus.append(befund("skala", OFFEN, "keine Angabe für " + ", ".join(sorted(fehlt))))
    return aus


def _skala(d: Dokument, x: Dict, k: Dict) -> List[Dict]:
    aus, name = [], str(x.get("instrument") or "")
    mangel, zitat = beleg(d, x.get("instrument_evidence"), "instrument")
    if mangel:
        aus.append(mangel)
    else:
        klar = nennt(name, zitat, d)
        aus.append(befund("instrument", JA if klar else OFFEN, "Instrument steht im Zitat" if klar else "Zitat nennt das Instrument nicht"))
    teil = normal(str(x.get("subscale") or ""))
    if teil in ("", "not reported"):
        aus.append(befund("teilskala", OFFEN, "Gesamtwert oder Teilskala nicht angegeben"))
    elif teil != "total":
        aus.append(befund("teilskala", OFFEN, f"Ergebnis nutzt laut Modell die Teilskala {x.get('subscale')}"))

    gedruckt, sichere_richtung = x.get("printed_direction"), None
    if gedruckt not in RICHTUNGEN:
        aus.append(befund("richtung", OFFEN, "nur ein Grenzwert gedruckt" if gedruckt == "cutoff_only" else "Richtung nicht angegeben"))
    else:
        mangel, zitat = beleg(d, x.get("direction_evidence"), "richtung")
        if mangel:
            aus.append(mangel)
        else:
            gelesen, absatz = richtung(zitat), d.absaetze.get(str(_dict(x.get("direction_evidence")).get("paragraph")), ("", ""))[1]
            if gelesen is None:
                aus.append(befund("richtung", OFFEN, "nur ein Grenzwert belegt" if re.search(GRENZE, zitat) else "der Code erkennt im Zitat keine eindeutige Richtung"))
            elif gelesen != gedruckt and {gelesen, gedruckt} != {"higher_is_worse", "higher_is_more"}:
                aus.append(befund("richtung", NEIN, "das Zitat druckt die andere Richtung", gelesen=gelesen))
            elif gelesen != gedruckt:
                aus.append(befund("richtung", OFFEN, "Zitat und Behauptung meinen nicht erkennbar dasselbe", gelesen=gelesen))
            elif not nennt(name, absatz, d):
                aus.append(befund("richtung", OFFEN, "der Absatz nennt das Instrument nicht; die Richtung könnte zu einer anderen Skala gehören", gelesen=gelesen))
            else:
                sichere_richtung = gedruckt
                aus.append(befund("richtung", JA, "das Zitat druckt diese Richtung", gelesen=gelesen))
    aus.append(_umpolung(d, x, name))

    genutzt, polung = x.get("used_direction"), x.get("reversal")
    if genutzt in RICHTUNGEN and sichere_richtung and polung in ("by_authors", "none_reported"):
        soll = UMKEHR.get(sichere_richtung) if polung == "by_authors" else sichere_richtung
        ok = soll == genutzt
        aus.append(befund("verwendete_richtung", JA if ok else OFFEN if soll is None else NEIN, "passt zu gedruckter Richtung und Umpolung" if ok else "passt nicht zu gedruckter Richtung und Umpolung"))
    else:
        aus.append(befund("verwendete_richtung", OFFEN, "nicht ableitbar, solange Richtung oder Umpolung offen ist"))
    aus += _bereich(d, x, k)
    return aus


def _umpolung(d: Dokument, x: Dict, name: str) -> Dict:
    """Eigene Suche nach Umpolung im ganzen Text. Das Vorzeichen von r spielt keine Rolle."""
    def je_frage(s):
        return re.search(r"(?i)\bitems?\b|questions?\b", s)
    stellen = [(p, s) for p, (_, t) in d.absaetze.items() for s in re.split(r"(?<=[.!?])\s+", t)
               if re.search(UMPOLUNG, s) and re.search(r"(?i)scor|scale|index|item|cod", s)]
    ganze = [(p, s) for p, s in stellen if not je_frage(s)]
    if x.get("reversal") == "by_authors":
        if not stellen:
            return befund("umpolung", NEIN, "im ganzen Text steht keine Umpolung")
        mangel, zitat = beleg(d, x.get("reversal_evidence"), "umpolung")
        if mangel:
            return befund("umpolung", mangel["ergebnis"], "Umpolung ohne gültigen Beleg wird nicht übernommen: " + mangel["grund"], mangel["stelle"])
        if not re.search(UMPOLUNG, zitat):
            return befund("umpolung", NEIN, "das Zitat beschreibt keine Umpolung")
        if je_frage(zitat):
            return befund("umpolung", OFFEN, "das Zitat betrifft einzelne Fragen, nicht den Gesamtwert")
        klar = nennt(name, zitat, d)
        return befund("umpolung", JA if klar else OFFEN, "Autoren beschreiben die Umpolung dieser Skala" if klar else "das Zitat nennt die Skala nicht")
    if x.get("reversal") == "none_reported":
        if ganze:
            eigene = any(nennt(name, s, d) for _, s in ganze)
            return befund("umpolung", NEIN if eigene else OFFEN, "der Text beschreibt eine Umpolung dieser Skala, das Modell meldet keine" if eigene else "der Text beschreibt eine Umpolung; ob sie diese Skala betrifft, ist offen", ", ".join(p for p, _ in ganze), saetze=[s for _, s in ganze][:3])
        if stellen:
            return befund("umpolung", OFFEN, "einzelne Fragen wurden umgepolt; ob es den Gesamtwert betrifft, ist offen", ", ".join(p for p, _ in stellen))
        return befund("umpolung", JA, "im Text steht keine Umpolung")
    return befund("umpolung", OFFEN, "Umpolung laut Modell unklar")


def _bereich(d: Dokument, x: Dict, k: Dict) -> List[Dict]:
    b = _dict(x.get("range"))
    if not b:
        return []
    mangel, zitat = beleg(d, b, "wertebereich")
    if mangel:
        return [mangel]
    try:
        unten, oben = float(b.get("min")), float(b.get("max"))
    except (TypeError, ValueError):
        return [befund("wertebereich", OFFEN, "Grenzen fehlen")]
    zahlen = [float(z) for z in re.findall(r"\d+(?:\.\d+)?", zitat)]
    if not unten < oben or unten not in zahlen or oben not in zahlen:
        return [befund("wertebereich", NEIN, "die Grenzen stehen so nicht im Zitat")]
    aus = [befund("wertebereich", JA, "Grenzen stehen im Zitat")]
    t, var = d.tabellen.get(_dict(k.get("location")).get("table")), str(k.get(str(x.get("variable"))) or "")
    if t:
        zeilen = [i for i in t.datenzeilen() if passt(var, " ".join(t.zeilenkopf(i)), d)]
        if len(zeilen) == 1:
            m, sd, wo = _mittel_sd(t, zeilen[0])
            if m is not None:
                e, grund = kennwerte(m, sd, unten, oben)
                aus.append(befund("kennwerte", e, grund, f"{t.kennung} R{zeilen[0]} {wo}", mittel=m, sd=sd))
    return aus


# --- Widersprueche zwischen Tabellen --------------------------------------------

def _abweichend(w, v) -> bool:
    """Unterscheiden sich Mittelwert oder Streuung um mehr als eine Rundungsstelle?"""
    return any(abs(float(a) - float(b)) > 1.01 * 10.0 ** -min(len(a.partition(".")[2]), len(b.partition(".")[2])) for a, b in zip(v, w))


def pruefe_mittelwerte(d: Dokument, variablen: List[str]) -> List[Dict]:
    """Gesamtmittel ausserhalb der Gruppen; dieselbe Gruppe mit verschiedenen Werten in zwei Tabellen.

    Ein Widerspruch ist es nur, wenn die gedruckten Fallzahlen dieselben
    Personen belegen. Sonst kann eine andere Stichprobe dahinterstehen.
    """
    aus, gesehen = [], {}
    for t in d.tabellen.values():
        for i in t.datenzeilen():
            zk = " ".join(t.zeilenkopf(i))
            if not any(passt(v, zk, d) for v in variablen):
                continue
            werte = {}                                     # Gruppe -> (M, SD, n im Spaltenkopf)
            for j in range(2, len(t.gitter[i - 1]) + 1):
                f, kopf = re.fullmatch(rf"\s*{MSD.pattern}\W*", re.sub("[−–]", "-", t.zelle(i, j))), " ".join(t.spaltenkopf(j)[:1])
                streuung = "±" in t.zelle(i, j) or re.search(r"(?i)\bsd\b", zk + " " + kopf)
                if f and streuung and "%" not in zk + kopf + t.zelle(i, j) and kopf:
                    n = re.findall(r"(?i)\bn\s*=\s*([\d, ]*\d)", kopf)
                    werte[normal(re.sub(r"\(.*?\)", "", kopf))] = (f.group(1), f.group(2), int(re.sub(r"\D", "", n[0])) if len(n) == 1 else None)
            ges = [g for g in werte if re.search(r"\b(total|overall|all)\b", g)]
            rest = [w for g, w in werte.items() if g not in ges]
            if len(ges) == 1 and len(rest) >= 2:
                g, zahlen = werte[ges[0]], [float(w[0]) for w in rest]
                stufe = 10.0 ** -len(g[0].partition(".")[2])
                if not min(zahlen) - stufe <= float(g[0]) <= max(zahlen) + stufe:
                    gleich = g[2] and all(w[2] for w in rest) and sum(w[2] for w in rest) == g[2]
                    aus.append(befund("mittelwerte", NEIN if gleich else OFFEN, f"Gesamtmittel {g[0]} liegt außerhalb der Gruppen {zahlen}" + ("" if gleich else "; die Fallzahlen belegen nicht, dass die Gruppen zusammen die Gesamtheit sind"), f"{t.kennung} R{i}", zeile=zk))
            zeile = normal(re.sub(r"(?i)\(.*?\)|mean|\bsd\b|±|,", " ", zk))
            for g, w in werte.items():
                wo, i2, v = gesehen.setdefault((zeile, g), (t.kennung, i, w))
                if wo != t.kennung and _abweichend(w[:2], v[:2]):
                    gleich = w[2] and w[2] == v[2]
                    aus.append(befund("mittelwerte", NEIN if gleich else OFFEN, f"{g}: {v[0]} ± {v[1]} und {w[0]} ± {w[1]}" + (f" bei gleicher Fallzahl {w[2]}" if gleich else "; gleiche Stichprobe nicht belegt"), f"{wo} R{i2}, {t.kennung} R{i}", zeile=zk))
    return aus


# --- Einstieg -----------------------------------------------------------------

def pruefe(d: Dokument, antwort: str, variable_a: str, variable_b: str) -> Dict:
    """Prueft eine rohe Modellantwort. Aendert sie nie und gibt nichts frei.

    Die gesuchten Variablen kommen aus dem Auftrag. Sonst koennte das Modell
    sie passend zu seiner Fundstelle umbenennen und sich selbst bestaetigen.
    """
    try:
        roh = json.loads(antwort[antwort.index("{"):antwort.rindex("}") + 1])
        assert isinstance(roh, dict)
    except (ValueError, AssertionError):
        return {"ergebnis": OFFEN, "teile": {}, "befunde": {"antwort": [befund("antwort", OFFEN, "kein lesbares JSON-Objekt")]}, "freigabe": "offen"}
    k = _dict(roh.get("correlation"))
    auftrag = {"variable_a": variable_a, "variable_b": variable_b}
    fremd = [n for n, v in auftrag.items() if k and normal(str(k.get(n) or "")) != normal(v)]
    k = {**k, **auftrag} if k else k
    umbenannt = [befund("auftrag", NEIN, "Modell nennt andere Variablen als der Auftrag: " + ", ".join(fremd))] if fremd else []
    teile = {"correlation": umbenannt + pruefe_korrelation(d, k), "sample_size": pruefe_fallzahl(d, roh.get("sample_size"), k), "scales": pruefe_skalen(d, roh.get("scales"), k)}
    stat = pruefe_mittelwerte(d, [v for v in (variable_a, variable_b) if v])
    if stat:
        teile["document"] = stat
    return {"ergebnis": gesamt([b for t in teile.values() for b in t]), "teile": {n: gesamt(t) for n, t in teile.items()}, "befunde": teile, "freigabe": "offen"}
