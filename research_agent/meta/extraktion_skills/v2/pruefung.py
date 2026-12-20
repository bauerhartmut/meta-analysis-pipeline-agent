"""Codepruefung der Version 2: ohne Modell, ohne Netz, ohne Freigabe.

Neu gegenueber Version 1:
- Harmlose Schreibunterschiede (Anfuehrungszeichen, Striche, Leerzeichen,
  Auslassungspunkte am Rand) zaehlen nicht mehr als anderes Zitat.
- "Das Zitat steht im Dokument" und "das Zitat traegt die Aussage" sind
  getrennte Befunde (Feld `ebene`). Ein Zitat allein bestaetigt nie etwas.
- Ein nicht gefundenes Zitat belegt nichts, widerlegt aber auch nichts. Es
  bleibt offen und steht in `zitatfehler`. Widerspruch heisst jetzt immer:
  Im Dokument steht etwas anderes.
- Fehlende Pflichtangaben und begruendete Enthaltungen werden getrennt gezaehlt.
Zellen, Werte und Vorzeichen werden so streng geprueft wie vorher.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from research_agent.meta.extraktion_skills import pruefung as v1
from research_agent.meta.extraktion_skills.dokument import WERT, Dokument, Tabelle, lade
from research_agent.meta.extraktion_skills.pruefung import ARTEN, JA, NEIN, OFFEN, RICHTUNGEN, UMKEHR, UMPOLUNG, gesamt, koeffizient

STATUS = ("found", "not_reported", "unclear")
ZEICHEN = str.maketrans({**dict.fromkeys("‘’‚‛′`´", "'"), **dict.fromkeys("“”„‟″«»", '"'), **dict.fromkeys("‐‑‒–—―−", "-"),
                         **dict.fromkeys("\u00a0\u2002\u2003\u2007\u2009\u200a\u202f|", " "), **dict.fromkeys("\u00ad\u200b\u200c\u200d\ufeff", None),
                         "ﬁ": "fi", "ﬂ": "fl", "…": "..."})


def befund(pruefung: str, ergebnis: str, grund: str, stelle: str = "", ebene: str = "inhalt", **gelesen) -> Dict:
    return {**v1.befund(pruefung, ergebnis, grund, stelle, **gelesen), "ebene": ebene}


def schrift(text) -> str:
    """Vereinheitlicht nur Satz: Anfuehrungszeichen, Striche, Leerzeichen. Buchstaben, Ziffern und Vorzeichen bleiben."""
    t = re.sub(r"\s+", " ", str(text or "").translate(ZEICHEN)).strip()
    return re.sub(r"(?<!\w) | (?!\w)", "", t)


def enthaelt(quelle: str, zitat: str) -> bool:
    """Steht das Zitat zusammenhaengend in der Quelle? Zahlen am Rand muessen vollstaendig sein, samt Minuszeichen."""
    z = re.sub(r"^(?:\.\.\.)+|(?:\.\.\.)+$", "", schrift(zitat))
    if len(z) < 4:
        return False
    vorn = r"(?<![\d.\-])" if z[0].isdigit() or z[0] == "." else r"(?<!\w)" if z[0].isalnum() else ""
    hinten = r"(?!\.?\d)" if z[-1].isdigit() else r"(?!\w)" if z[-1].isalnum() else ""
    return re.search(vorn + re.escape(z) + hinten, schrift(quelle)) is not None


def _dict(x) -> Dict:
    return x if isinstance(x, dict) else {}


def _liste(x) -> List:
    return x if isinstance(x, list) else []


def _quelle(d: Dokument, b: Dict) -> Optional[str]:
    p, t = str(b.get("paragraph") or ""), d.tabellen.get(str(b.get("table") or ""))
    if p in d.absaetze:
        return d.absaetze[p][1]
    return " ".join([t.label, t.titel, t.fuss] + [" ".join(z) for z in t.gitter]) if t else None


def beleg(d: Dokument, b, name: str) -> Tuple[Dict, str]:
    """(Befund zum Zitat, Zitat). Das Zitat ist leer, wenn es nicht an der genannten Stelle steht."""
    b = _dict(b)
    zitat, wo = str(b.get("quote") or ""), str(b.get("paragraph") or b.get("table") or "")

    def zeile(ergebnis, grund):
        return befund(name, ergebnis, grund, wo, "zitat")
    if not zitat.strip() or not wo:
        return zeile(OFFEN, "Fundstelle oder Zitat fehlt"), ""
    quelle = _quelle(d, b)
    if quelle is None:
        return zeile(OFFEN, f"die Stelle {wo} gibt es nicht"), ""
    if enthaelt(quelle, zitat):
        return zeile(JA, "Zitat steht an der genannten Stelle"), zitat
    sonst = [k for k, (_, t) in d.absaetze.items() if enthaelt(t, zitat)]
    return zeile(OFFEN, "Zitat steht woanders: " + ", ".join(sonst) if sonst else "Zitat steht so nicht im Dokument"), ""


# --- Tabellen -----------------------------------------------------------------

def zeilenname(t: Tabelle, zeile: int) -> List[str]:
    """Wie in Version 1, aber `12.Smartphone addiction` nach leerer erster Spalte ist ein Name und kein Wert."""
    name = t.zeilenkopf(zeile)
    if name or not t.kopfzeilen < zeile <= len(t.gitter):
        return name
    for c in t.gitter[zeile - 1]:
        if c:
            return [c] if re.search(r"[A-Za-z]{3}", c) or not WERT.match(c) else []
    return []


def _ohne_marke(t: Tabelle, texte: List[str]) -> List[str]:
    """Fussnotenziffer am Namen entfernen, aber nur, wenn alle Zeilen der Tabelle dieselbe tragen."""
    namen = [n[0] for n in (zeilenname(t, i) for i in t.datenzeilen()) if n]
    marken = {m.group(1) if (m := re.search(r"[A-Za-z)] ?(\d)$", n)) else "" for n in namen}
    if len(set(namen)) < 3 or len(marken) != 1 or not (marke := marken.pop()):
        return texte
    return [re.sub(rf"(?<=[A-Za-z)]) ?{marke}$", "", x) for x in texte]


def spaltenname(t: Tabelle, spalte: int) -> Tuple[List[str], str]:
    """(Kopfebenen, Fehler). Nummern werden nur ueber eine gleich nummerierte Zeile aufgeloest, nie ueber die Reihenfolge."""
    kopf = t.spaltenkopf(spalte)
    m = re.fullmatch(r"\(?(\d{1,2})\)?\.?", kopf[-1]) if kopf else None
    if not m:
        return kopf, "" if kopf else "Spalte hat keinen Kopf"
    ziele = [k for k in (zeilenname(t, r) for r in t.datenzeilen()) if any(re.match(rf"\(?{m.group(1)}\)?(?:[.):\s]|$|(?=[A-Za-z]))", x) for x in k)]
    return (kopf + ziele[0], "") if len(ziele) == 1 else (kopf, f"Spaltennummer {m.group(1)} gehört zu {len(ziele)} Zeilen")


def _spiegel(t: Tabelle, z: int, s: int, r) -> bool:
    """Steht der Wert in der gespiegelten Zelle? Nur ein Hinweis, nie eine Korrektur."""
    versatz = len(t.gitter[0]) - len(t.gitter)
    zelle = t.zelle(s - versatz, z + versatz)
    return bool(zelle) and koeffizient(zelle) == r


def _tabellenwert(d: Dokument, t: Tabelle, ort: Dict, r, a: str, b: str) -> List[Dict]:
    z, s = v1.ganzzahl(ort.get("row")), v1.ganzzahl(ort.get("column"))
    wo = f"{t.kennung} R{z} C{s}"
    if not z or not s:
        return [befund("wert", OFFEN, "Zeile oder Spalte fehlt", t.kennung)]
    zelle = t.zelle(z, s)
    if zelle is None or z <= t.kopfzeilen:
        return [befund("wert", NEIN, "diese Zelle gibt es nicht" if zelle is None else "die Stelle ist eine Kopfzeile", wo)]
    echt = koeffizient(zelle)
    if echt is None:
        hinweis = "; in der gespiegelten Zelle steht der Wert" if not zelle and _spiegel(t, z, s, r) else ""
        wert = befund("wert", NEIN, "in der Zelle steht keine Zahl" + hinweis, wo, zelle=zelle)
    elif echt != r:
        wert = befund("wert", NEIN, "Vorzeichen weicht ab" if echt == -r else "in der Zelle steht ein anderer Wert", wo, zelle=zelle)
    elif "±" in zelle or re.match(r"\s*\d+\s*\(", zelle):
        wert = befund("wert", OFFEN, "Zelle sieht nach Mittelwert oder Häufigkeit aus", wo, zelle=zelle)
    else:
        wert = befund("wert", JA, "Zelle enthält genau diesen Wert", wo, zelle=zelle)

    zk, (sk, fehler) = zeilenname(t, z), spaltenname(t, s)
    gelesen = {"zeile": zk, "spalte": sk}
    gz = v1._beschriftung_gleich(str(ort.get("row_label") or ""), zk + _ohne_marke(t, zk[:1]))
    gs = v1._beschriftung_gleich(str(ort.get("column_label") or ""), sk + _ohne_marke(t, sk[-1:]))
    if gs is False and fehler:
        gs = None                                   # der Kopf ist nur eine Nummer ohne Entsprechung: nicht vergleichbar
    if gz is False or gs is False:
        name = befund("beschriftung", NEIN, f"{'Zeile' if gz is False else 'Spalte'} heißt in der Tabelle anders", wo, **gelesen)
    elif fehler or gz is None or gs is None:
        name = befund("beschriftung", OFFEN, fehler or "Zeilen- oder Spaltenname nicht genannt", wo, **gelesen)
    else:
        name = befund("beschriftung", JA, "Zeile und Spalte heißen wie behauptet", wo, **gelesen)
    return [wert, name, _paar(d, t, a, b, z, s, zk, sk, wo)]


def _paar(d: Dokument, t: Tabelle, a: str, b: str, z: int, s: int, zk: List[str], sk: List[str], wo: str) -> Dict:
    passt = v1.passt
    zt, st = " ".join(zk), " ".join(sk)
    gerade, quer = passt(a, zt, d) and passt(b, st, d), passt(b, zt, d) and passt(a, st, d)
    if gerade == quer:
        return befund("variablenpaar", OFFEN, "beide Variablen passen zu beiden Beschriftungen" if gerade else
                      "Beschriftungen lassen sich den Variablen nicht eindeutig zuordnen", wo, zeile=zk, spalte=sk)
    vz, vs = (a, b) if gerade else (b, a)
    andere = [f"R{i}" for i in t.datenzeilen() if i != z and passt(vz, " ".join(zeilenname(t, i)), d) and koeffizient(t.zelle(i, s)) is not None]
    andere += [f"C{j}" for j in range(1, len(t.gitter[z - 1]) + 1) if j != s and passt(vs, " ".join(spaltenname(t, j)[0]), d) and koeffizient(t.zelle(z, j)) is not None]
    return befund("variablenpaar", OFFEN if andere else JA, "weitere Zeilen oder Spalten passen ebenso: " + ", ".join(andere) if andere else
                  "nur diese Zeile und Spalte passen zum gefragten Paar", wo, zeile=zk, spalte=sk)


# --- Aufgabe A und B: Korrelation und Messzeitpunkt -----------------------------

def pruefe_korrelation(d: Dokument, k: Dict, zeit: Dict, a: str, b: str, welle: str = "") -> List[Dict]:
    if k.get("status") != "found":
        return []                                   # Enthaltung oder fehlende Angabe: zaehlt `pruefe`
    zahlen = re.findall(r"\d*[.,]\d+|\d+", str(k.get("coefficient") or ""))
    if len(zahlen) != 1:
        return [befund("wert", OFFEN, "mehrere Werte in einem Feld" if zahlen else "Koeffizient fehlt")]
    r = koeffizient(k["coefficient"])
    if r is None or abs(r) > 1:
        return [befund("wert", OFFEN if r is None else NEIN, "kein lesbarer Koeffizient" if r is None else f"{r} liegt außerhalb von -1 bis 1")]
    ort = _dict(k.get("location"))
    t = d.tabellen.get(str(ort.get("table") or ""))
    if ort.get("table") and t is None:
        return [befund("wert", NEIN, f"Tabelle {ort['table']} gibt es nicht")]
    if t:
        aus = _tabellenwert(d, t, ort, r, a, b)
        z, s = v1.ganzzahl(ort.get("row")) or 0, v1.ganzzahl(ort.get("column")) or 0
        aus.append(_zeit(d, zeit, zeilenname(t, z), spaltenname(t, s)[0] if s else [], t, welle))
    elif ort.get("paragraph"):
        zitatbefund, satz = beleg(d, ort, "wert")
        aus = [zitatbefund] + (_satzwert(d, satz, r, a, b, str(ort["paragraph"])) if satz else [])
        aus.append(_zeit(d, zeit, [satz], [satz], None, welle))
    else:
        return [befund("wert", OFFEN, "keine Fundstelle genannt")]
    return aus + _art(d, k, t)


def _satzwert(d: Dokument, satz: str, r, a: str, b: str, wo: str) -> List[Dict]:
    glatt = re.sub("[−–]", "-", satz)
    glatt = re.sub(r"(?i)\bp\s*(?:-?\s*values?)?\s*[<>=≤≥]\s*\d*\.?\d+|\d+(?:\.\d+)?\s?%\s*(?:CI[^)]*)?", " ", glatt)
    werte = [w for w in (koeffizient(x) for x in re.findall(r"(?<![\d.])-?\s?(?:0|1)?[.,]\d+", glatt)) if w is not None]
    gelesen = {"werte": [str(w) for w in werte]}
    if r not in werte:
        return [befund("wert", NEIN, "Vorzeichen weicht ab" if -r in werte else "der Wert steht nicht im Zitat", wo, **gelesen)]
    if len(set(werte)) > 1 or re.search(r"(?i)respectively", satz):
        paar = befund("variablenpaar", OFFEN, "der Satz nennt mehrere Werte; die Zuordnung ist nicht maschinell entscheidbar", wo)
    else:
        beide = v1.passt(a, satz, d) and v1.passt(b, satz, d)
        paar = befund("variablenpaar", JA if beide else OFFEN, "der Satz nennt beide Variablen und nur einen Wert" if beide else "der Satz nennt nicht beide Variablen erkennbar", wo)
    return [befund("wert", JA, "der Wert steht im Zitat", wo, **gelesen), paar]


def _zeit(d: Dokument, zeit: Dict, zk: List[str], sk: List[str], t: Optional[Tabelle], welle: str) -> Dict:
    """Zeile und Spalte muessen aus derselben Messung stammen, und zwar aus der genannten."""
    zw, sw = v1._wellen(zk), v1._wellen(sk)
    gedruckt, genannt, auftrag = zw | sw, v1._wellen([str(zeit.get("label") or "")]), v1._wellen([welle])
    kopf = [d.titel] + [s for o, x in d.absaetze.values() if o == "Abstract" for s in re.split(r"(?<=[.!?])\s+", x)]
    mehrfach = any(re.search(r"(?i)\b(?:two|three|four|five|six|\d)[- ]wave|longitudinal|cross-lagged|follow-up", s)
                   and not re.search(r"(?i)\b(?:future|further|should|needed|recommend\w*|warranted)\b", s) for s in kopf)

    def b(ergebnis, grund):
        return befund("messzeitpunkt", ergebnis, grund, t.kennung if t else "", gedruckt=sorted(gedruckt))
    if t and re.search(r"(?i)\bpilot|pre-?test", t.titel):
        return b(OFFEN, "Tabelle gehört laut Titel zu einer Vorstudie")
    if zw and sw and not zw & sw:
        return b(NEIN, "Zeile und Spalte stammen aus verschiedenen Messungen")
    if gedruckt and genannt and not gedruckt & genannt:
        return b(NEIN, "gedruckt ist eine andere Messung als behauptet")
    if auftrag and gedruckt and not auftrag & gedruckt:
        return b(NEIN, "gedruckt ist eine andere Messung als im Auftrag")
    if auftrag and not gedruckt:
        return b(OFFEN, "an der Stelle steht kein Messzeitpunkt, der Auftrag verlangt einen")
    if zeit.get("status") == "single" and gedruckt:
        return b(OFFEN, "Modell meldet eine einzige Messung, an der Stelle stehen Messzeitpunkte")
    if zeit.get("status") == "single" and mehrfach:
        return b(OFFEN, "laut Titel oder Zusammenfassung gab es mehrere Messungen")
    if zeit.get("status") == "single":
        return b(JA, "keine weiteren Messungen erkennbar")
    if not auftrag and gedruckt and (min(gedruckt) != "1" or re.search(r"\bT0\b", d.text)):
        return b(OFFEN, "ohne Vorgabe gilt die erste Messung; gedruckt ist eine spätere")
    if zeit.get("status") == "found" and len(gedruckt) == 1 and zw == sw and genannt == gedruckt:
        return b(JA, "Messzeitpunkt stimmt überein")
    return b(OFFEN, "Messzeitpunkt nicht eindeutig")


def _art(d: Dokument, k: Dict, t: Optional[Tabelle]) -> List[Dict]:
    def arten(text):
        return {x for x in ARTEN if re.search(rf"\b{x}", text, re.I)}
    art, im_text = k.get("type"), arten(d.text)
    an_tabelle = arten(" ".join([t.titel, t.fuss] + [" ".join(z) for z in t.gitter])) if t else set()
    if art not in ARTEN:
        return [befund("korrelationsart", OFFEN, "nicht angegeben; im Dokument steht: " + (", ".join(sorted(im_text)) or "keine Art"))]
    if an_tabelle and art not in an_tabelle or art not in im_text | an_tabelle:
        return [befund("korrelationsart", NEIN, "im Dokument steht: " + (", ".join(sorted(an_tabelle or im_text)) or "keine Art"))]
    zitatbefund, zitat = beleg(d, k.get("type_evidence"), "korrelationsart")
    if len(an_tabelle) > 1 or len(im_text) > 1 and an_tabelle != {art}:
        return [zitatbefund, befund("korrelationsart", OFFEN, "mehrere Korrelationsarten im Dokument: " + ", ".join(sorted(im_text)))]
    if not zitat:
        return [zitatbefund]
    traegt = art in arten(zitat)
    return [zitatbefund, befund("korrelationsart", JA if traegt else OFFEN, "einzige Art, im Zitat genannt" if traegt else f"das Zitat nennt {art} nicht")]


# --- Aufgabe C: Fallzahl --------------------------------------------------------

ENDGUELTIG = (r"(?i)\b(?:final|effective|analytic(?:al)?)\s(?:\w+\s)?(?:sample|total)(?:\ssize)?\s"
              r"(?:of|was|is|comprised|consisted of|included)\s(\d{1,3}(?:,\d{3})+|\d{2,})(?!\.?\d|\s?%)")


def _endgueltige_n(d: Dokument) -> set:
    """Zahlen, die der Text selbst als endgueltige Stichprobe bezeichnet."""
    return {int(x.replace(",", "")) for _, text in d.absaetze.values() for x in re.findall(ENDGUELTIG, text)}


PERSONEN = r"(?i)\bn\s?=\s?(\d{1,3}(?:,\d{3})+|\d{2,})(?!\.?\d|\s?%)|(?<![\d.,])(\d{1,3}(?:,\d{3})+|\d{2,})\s(?:\w+\s){0,3}?(?:students|participants|respondents|questionnaires|subjects|adolescents|undergraduates)\b"


def _nicht_berichtet(d: Dokument, an: Dict, kennung: str) -> List[Dict]:
    """Stimmt "nicht berichtet"? Geprueft gegen Tabelle, endgueltige Stichprobe und jede genannte Personenzahl."""
    if an:
        return [befund("fallzahl", NEIN, "Modell meldet „nicht berichtet“, an der Tabelle steht eine Fallzahl", kennung, zahlen=sorted(an))]
    if _endgueltige_n(d):
        return [befund("fallzahl", NEIN, "Modell meldet „nicht berichtet“, der Text nennt eine endgültige Stichprobe", zahlen=sorted(_endgueltige_n(d)))]
    stellen = [p for p, (_, text) in d.absaetze.items() if re.search(PERSONEN, text)]
    return [befund("fallzahl", OFFEN, "Modell meldet „nicht berichtet“, der Text nennt aber Personenzahlen", ", ".join(stellen[:8]))] if stellen else []


def pruefe_fallzahl(d: Dokument, g: Dict, k: Dict) -> List[Dict]:
    ort = _dict(k.get("location"))
    t, zeile = d.tabellen.get(str(ort.get("table") or "")), v1.ganzzahl(ort.get("row"))
    an = v1.tabellen_n(t, zeile if zeile and zeile <= len(t.gitter) else None) if t and k.get("status") == "found" else {}
    gelesen = {"an_der_tabelle": {str(n): wo for n, wo in an.items()}}
    if g.get("status") != "found":
        return _nicht_berichtet(d, an, t.kennung if t else "") if g.get("status") == "not_reported" else []
    n = v1.ganzzahl(g.get("value"))
    if n is None:
        return [befund("fallzahl", OFFEN, "als gefunden gemeldet, aber ohne ganze Zahl")]
    zitatbefund, zitat = beleg(d, g.get("evidence"), "fallzahl")
    aus, im_zitat = [zitatbefund], v1._zahlen_n(zitat)
    if zitat and n not in im_zitat:
        aus.append(befund("fallzahl", NEIN if im_zitat else OFFEN, f"{n} steht nicht im Zitat" + ("; dort stehen andere Zahlen" if im_zitat else ""), zitatbefund["stelle"], zahlen=im_zitat))
    if len(an) > 1:
        aus.append(befund("n_fuer_ergebnis", OFFEN, "an der Tabelle stehen mehrere Fallzahlen", t.kennung, **gelesen))
    elif an:
        aus.append(befund("n_fuer_ergebnis", JA if n in an else NEIN, f"an der Tabelle steht n = {next(iter(an))}", t.kennung, **gelesen))
    elif g.get("basis") == "this_result" and ort.get("paragraph") and _dict(g.get("evidence")).get("paragraph") == ort["paragraph"] and n in im_zitat:
        aus.append(befund("n_fuer_ergebnis", JA, "Fallzahl steht im selben Absatz wie der Wert", str(ort["paragraph"])))
    else:
        aus.append(befund("n_fuer_ergebnis", OFFEN, "für genau dieses Ergebnis ist keine Fallzahl maschinell nachweisbar" +
                          ("; genannt ist die Gesamtstichprobe" if g.get("basis") == "whole_sample" else "")))
    weitere = [_dict(x) for x in _liste(g.get("other_numbers"))]
    for x in weitere:
        m = v1.ganzzahl(x.get("value"))
        if x.get("role") == "contradicting" and m != n:
            zb, zt = beleg(d, x.get("evidence"), "n_widerspruch")
            belegt = bool(zt) and m in v1._zahlen_n(zt)
            aus.append(befund("n_widerspruch", NEIN if belegt else OFFEN, f"im Dokument steht auch {m}" if belegt else "gemeldeter Widerspruch ist nicht belegt", zb["stelle"]))
    uebersehen = sorted(_endgueltige_n(d) - {n} - {v1.ganzzahl(x.get("value")) for x in weitere})
    if uebersehen:
        aus.append(befund("n_widerspruch", OFFEN, "der Text nennt eine andere Zahl als endgültige Stichprobe: " + ", ".join(map(str, uebersehen))))
    return aus


# --- Aufgabe D: Skalen ------------------------------------------------------------

def _skala_richtung(d: Dokument, name: str, r: Dict, saetze: List[Tuple[str, str]]) -> Tuple[List[Dict], Optional[str]]:
    """(Befunde, bestaetigte urspruengliche Richtung)."""
    if r.get("status") == "not_reported" and name:
        treffer = [(p, w) for p, s in saetze if (w := v1.richtung(s)) and v1.nennt(name, s, d)]
        if len({w for _, w in treffer}) == 1:
            return [befund("richtung", NEIN, "Modell meldet „nicht berichtet“, im Text steht eine Richtung für dieses Instrument", ", ".join(p for p, _ in treffer), gelesen=treffer[0][1])], None
    if r.get("status") != "found":
        return [], None
    wert, (zb, zitat) = r.get("value"), beleg(d, r.get("evidence"), "richtung")
    if not zitat:
        return [zb], None
    gelesen = v1.richtung(zitat)
    if wert not in RICHTUNGEN or gelesen is None:
        e, grund = OFFEN, "nur ein Grenzwert belegt" if re.search(v1.GRENZE, zitat) else "der Code erkennt im Zitat keine eindeutige Richtung"
    elif {gelesen, wert} == {"higher_is_worse", "higher_is_more"}:
        e, grund = OFFEN, "Zitat und Behauptung meinen nicht erkennbar dasselbe"
    elif gelesen != wert:
        e, grund = NEIN, "das Zitat druckt die andere Richtung"
    elif not name or not v1.nennt(name, _quelle(d, _dict(r.get("evidence"))) or "", d):
        e, grund = OFFEN, "der Absatz nennt das Instrument nicht"
    else:
        e, grund = JA, "das Zitat druckt diese Richtung"
    return [zb, befund("richtung", e, grund, zb["stelle"], gelesen=gelesen)], wert if e == JA else None


def _skala_umpolung(d: Dokument, name: str, u: Dict, saetze: List[Tuple[str, str]]) -> Tuple[List[Dict], Optional[bool]]:
    """(Befunde, umgepolt ja/nein/unbekannt). Das Vorzeichen der Korrelation kommt hier nicht vor."""
    def ganz(s):
        return not re.search(r"(?i)\bitems?\b|questions?\b", s) and bool(name) and v1.nennt(name, s, d)
    stellen = [(p, s) for p, s in saetze if re.search(UMPOLUNG, s) and re.search(r"(?i)scor|scale|index|item|cod", s)]
    eigene = [p for p, s in stellen if ganz(s)]
    if u.get("status") == "found":
        zb, zitat = beleg(d, u.get("evidence"), "umpolung")
        if not stellen:
            return [zb, befund("umpolung", NEIN, "im ganzen Text steht keine Umpolung")], None
        if not zitat:
            return [zb], None
        klar = bool(re.search(UMPOLUNG, zitat)) and ganz(zitat)
        return [zb, befund("umpolung", JA if klar else OFFEN, "Autoren beschreiben die Umpolung dieser Skala" if klar else
                           "das Zitat belegt keine Umpolung des Gesamtwerts dieser Skala", zb["stelle"])], True if klar else None
    if u.get("status") != "not_reported":
        return [], None
    if eigene:
        return [befund("umpolung", NEIN, "der Text beschreibt eine Umpolung dieser Skala", ", ".join(eigene))], None
    if stellen:
        return [befund("umpolung", OFFEN, "der Text beschreibt eine Umpolung; ob sie diese Skala betrifft, ist offen", ", ".join(p for p, _ in stellen))], None
    return [befund("umpolung", JA, "im Text steht keine Umpolung")], False


def pruefe_skala(d: Dokument, x: Dict) -> Tuple[List[Dict], Optional[str]]:
    """(Befunde, Richtung im Ergebnis). Die zweite Angabe leitet der Code nur aus zwei bestaetigten Angaben ab."""
    name, aus = str(x.get("instrument") or ""), []
    if name:
        zb, zitat = beleg(d, x.get("instrument_evidence"), "instrument")
        aus.append(zb)
        if zitat:
            klar = v1.nennt(name, zitat, d)
            aus.append(befund("instrument", JA if klar else OFFEN, "Instrument steht im Zitat" if klar else "das Zitat nennt das Instrument nicht", zb["stelle"]))
    saetze = [(p, s) for p, (_, t) in d.absaetze.items() for s in re.split(r"(?<=[.!?])\s+", t)]
    b1, sicher = _skala_richtung(d, name, _dict(x.get("original_direction")), saetze)
    b2, umgepolt = _skala_umpolung(d, name, _dict(x.get("reversal")), saetze)
    return aus + b1 + b2, None if sicher is None or umgepolt is None else UMKEHR.get(sicher) if umgepolt else sicher


# --- Einstieg ---------------------------------------------------------------------

def _aufgaben(x: Dict) -> Dict[str, Tuple[Dict, Tuple[str, ...]]]:
    """Alle Pflichtaufgaben mit den erlaubten Antworten."""
    aus = {"correlation": (_dict(x.get("correlation")), STATUS), "measurement_time": (_dict(x.get("measurement_time")), ("single", "found", "unclear")),
           "sample_size": (_dict(x.get("sample_size")), STATUS)}
    for v in ("variable_a", "variable_b"):
        s = _dict(_dict(x.get("scales")).get(v))
        for feld in ("original_direction", "reversal"):
            aus[f"scales.{v}.{feld}"] = (_dict(s.get(feld)), STATUS + ("not_applicable",))
    return aus


def lies(antwort: str) -> Optional[Dict]:
    try:
        x = json.loads(antwort[antwort.index("{"):antwort.rindex("}") + 1])
    except ValueError:
        return None
    return x if isinstance(x, dict) else None


def pruefe(d: Dokument, antwort: str, variable_a: str, variable_b: str, welle: str = "") -> Dict:
    """Prueft eine rohe Antwort der Version 2. Aendert sie nie und gibt nichts frei."""
    x = lies(antwort)
    if x is None:
        return {"ergebnis": OFFEN, "fehlend": ["antwort"], "enthaltungen": [], "zitatfehler": [], "teile": {}, "befunde": {},
                "richtung_im_ergebnis": {}, "freigabe": "offen"}
    aufgaben = _aufgaben(x)
    fehlend = [n for n, (a, erlaubt) in aufgaben.items() if a.get("status") not in erlaubt]
    # "Keine Umpolung berichtet" ist der Normalfall und eine pruefbare Aussage, keine Enthaltung.
    still = [n for n, (a, _) in aufgaben.items() if n not in fehlend and a["status"] in ("not_reported", "unclear", "not_applicable")
             and not (n.endswith(".reversal") and a["status"] == "not_reported")]
    k, g = aufgaben["correlation"][0], aufgaben["sample_size"][0]
    teile = {"correlation": pruefe_korrelation(d, k, aufgaben["measurement_time"][0], variable_a, variable_b, welle), "sample_size": pruefe_fallzahl(d, g, k)}
    richtungen = {}
    for v in ("variable_a", "variable_b"):
        teile[f"scales.{v}"], richtungen[v] = pruefe_skala(d, _dict(_dict(x.get("scales")).get(v)))
    teile["document"] = [{**b, "ebene": "inhalt"} for b in v1.pruefe_mittelwerte(d, [variable_a, variable_b])]
    for n, feld in (("correlation", "coefficient"), ("sample_size", "value")):
        if aufgaben[n][0].get("status") == "not_reported" and aufgaben[n][0].get(feld) not in (None, ""):
            teile[n].append(befund("antwort", NEIN, "Modell meldet „nicht berichtet“ und nennt trotzdem einen Wert"))

    def urteil(name, befunde):
        """Ohne vollstaendige Antwort auf alle Aufgaben eines Teils gibt es keine Bestaetigung."""
        unvollstaendig = any(a.startswith(name) or a == "measurement_time" and name == "correlation" for a in fehlend + still)
        return OFFEN if unvollstaendig and gesamt(befunde) == JA else gesamt(befunde)
    urteile = {n: urteil(n, b) for n, b in teile.items() if b or n != "document"}
    return {"ergebnis": gesamt([{"ergebnis": u} for u in urteile.values()]), "fehlend": fehlend, "enthaltungen": still,
            "zitatfehler": [b["pruefung"] for t in teile.values() for b in t if b["ebene"] == "zitat" and b["ergebnis"] != JA],
            "teile": urteile, "befunde": teile, "richtung_im_ergebnis": richtungen, "freigabe": "offen"}


def ablegen(ordner: Path, original: bytes, nachrichten: Sequence[Dict], antwort: str, variable_a: str, variable_b: str, welle: str = "") -> Dict:
    """Original, Prompt, Antwort und Pruefung in getrennte Dateien; ein vorhandener Ordner wird nie ueberschrieben."""
    ordner, ergebnis = Path(ordner), pruefe(lade(original.decode("utf-8")), antwort, variable_a, variable_b, welle)
    ordner.mkdir(parents=True, exist_ok=False)
    dateien = {"original.xml": original, "modellantwort.txt": antwort.encode("utf-8"),
               "prompt.json": json.dumps(list(nachrichten), ensure_ascii=False, indent=1).encode("utf-8"),
               "codepruefung.json": json.dumps(ergebnis, ensure_ascii=False, indent=1).encode("utf-8")}
    for name, inhalt in dateien.items():
        (ordner / name).write_bytes(inhalt)
    nachweis = {"version": "2", "variablen": [variable_a, variable_b], "welle": welle, "sha256": {n: hashlib.sha256(i).hexdigest() for n, i in dateien.items()}}
    (ordner / "nachweis.json").write_text(json.dumps(nachweis, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return ergebnis
