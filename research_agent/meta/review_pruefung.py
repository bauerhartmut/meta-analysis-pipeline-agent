"""Plausibilitaetspruefung einer 2x2-Zeile gegen ihren gedruckten Tabellenkopf.

Anlass (UI-Demo 2026-12-10): Die Prozent-Rueckrechnung hat Armzahlen aus
`E (p%)` geschaetzt und Spalte 1 als Interventionsarm angenommen, obwohl der
Tabellenkopf Armnamen und Fallzahlen druckt. Drei von fuenf freigegebenen
Zeilen waren dadurch falsch (Arme vertauscht, n gerundet, aktiver Komparator
statt Placebo).

Diese Pruefung ist deterministisch und liest nur gedruckten Text:

* Tabellenkopf: die naechste Zeile ueber der Wertzeile im selben Tabellenblock
  mit zwei `n =`-Zellen, sonst die erste Blockzeile (Armnamen ohne n).
* Spaltenzuordnung Arm -> Ereigniszelle nur mit Nachweis: gleiche Zellzahl in
  Kopf und Zeile (Position) oder eine eindeutige Prozentprobe
  (`E / n` passt zum gedruckten Prozentwert nur in einer Belegung). Sonst
  bleibt die Zuordnung offen - nie aus der Reihenfolge.
* Rolle eines Arms (Intervention/Kontrolle) aus Kopfname oder Legende,
  gemessen an der PICO des Laufs.

Ergebnis sind Befunde der Stufen `fehler` (sperrt die Freigabe ohne
Begruendung), `warnung` und `hinweis`, plus - wenn Zuordnung und Rollen
belegt sind - eine Korrektur aus den gedruckten Kopfwerten.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Sequence, Tuple

FEHLER = "fehler"
WARNUNG = "warnung"
HINWEIS = "hinweis"

_N_IM_KOPF = re.compile(r"\b[nN]\s*=\s*(\d{1,5})")
_EREIGNIS_ZELLE = re.compile(
    r"^\s*(\d{1,5})\s*(?:\(\s*(\d{1,3}(?:[.,](\d+))?)\s*%?\s*\))?\s*$")
_GESAMT_ZELLE = re.compile(r"^\s*(total|overall|all\b|gesamt)", re.I)
_STAT_ZELLE = re.compile(
    r"\b(p[\s-]*value|^p$|effect|estimate|difference|ci\b|rr\b|or\b|smd|"
    r"statistic|findings|odds|risk|ratio|mean diff)", re.I)
# Zeilen, die Nicht-Ereignisse zaehlen ("No Delirium", "Delirium-free").
_NICHT_EREIGNIS = re.compile(
    r"^\s*(no|non|not|without|free\s+of|absence\s+of|kein\w*)\b"
    r"|\bnon[- ]\w+|\b\w+[- ]free\b", re.I)
# Zeilen aus Studien-Uebersichten (Reviews): "Ye et al., 2024".
_UEBERSICHT_LABEL = re.compile(r"\bet\s+al\b", re.I)
_UEBERSICHT_KOPF = re.compile(r"^\s*(author|study|trial|reference)\b", re.I)
_KONTROLLE_ERSATZ = re.compile(
    r"\bplacebo\b|\bcontrol\b|\bsham\b|\bsaline\b|\bvehicle\b|usual care|"
    r"standard care|no treatment|no intervention", re.I)


def _zellen(zeile: str) -> List[str]:
    roh = str(zeile or "").strip()
    if not roh.startswith("|"):
        return []
    return [z.strip() for z in roh.strip("|").split("|")]


def _zeilen_offsets(text: str) -> List[Tuple[str, int]]:
    aus: List[Tuple[str, int]] = []
    pos = 0
    for zeile in (text or "").splitlines(keepends=True):
        aus.append((zeile.rstrip("\n\r"), pos))
        pos += len(zeile)
    return aus


def _befund(stufe: str, code: str, text: str) -> Dict[str, str]:
    return {"stufe": stufe, "code": code, "text": text}


def _armname(zelle: str) -> str:
    name = re.split(r"\(|\[|\b[nN]\s*=", zelle, maxsplit=1)[0]
    return name.strip(" ,;:") or zelle.strip()


def _ist_name(name: str) -> bool:
    return bool(re.match(r"^[^\d\s]", name or "")) and bool(re.search(r"[A-Za-z]", name))


def tabellen_kopf(text: str, start: int) -> Optional[dict]:
    """Kopf, Caption und Arme der Tabelle, in der `start` liegt - oder None.

    Die Suche bleibt im zusammenhaengenden Tabellenblock (Zeilen mit `|`);
    eine Kopfzeile aus einer anderen Tabelle wird nie herangezogen.
    """
    if not text or start is None or int(start) < 0:
        return None
    zeilen = _zeilen_offsets(text)
    idx = None
    for i, (zeile, offset) in enumerate(zeilen):
        if offset <= int(start) < offset + len(zeile) + 1:
            idx = i
            break
    if idx is None or not _zellen(zeilen[idx][0]):
        return None
    block_start = idx
    while block_start > 0 and _zellen(zeilen[block_start - 1][0]):
        block_start -= 1
    caption = ""
    for j in range(block_start - 1, max(-1, block_start - 4), -1):
        kandidat = zeilen[j][0].strip()
        if kandidat:
            caption = kandidat + ("\n" + caption if caption else "")
            if re.match(r"^(table|tabelle)\b", kandidat, re.I):
                break
    kopf_index = None
    for j in range(idx - 1, block_start - 1, -1):
        zellen = _zellen(zeilen[j][0])
        # Eine Kopfzelle beginnt mit einem Armnamen; `20 (22.0) (n = 91)`
        # ist eine Datenzelle mit eigener Fallzahl, kein Kopf.
        mit_n = [z for z in zellen if _N_IM_KOPF.search(z)
                 and not _GESAMT_ZELLE.match(z) and _ist_name(_armname(z))]
        if len(mit_n) >= 2:
            kopf_index = j
            break
    if kopf_index is None and block_start < idx:
        kopf_index = block_start
    if kopf_index is None:
        return None
    kopf_zeile, kopf_start = zeilen[kopf_index]
    kopf_zellen = _zellen(kopf_zeile)
    arme: List[dict] = []
    for h, zelle in enumerate(kopf_zellen):
        if h == 0 or not zelle or _GESAMT_ZELLE.match(zelle) \
                or not _ist_name(_armname(zelle)):
            continue
        treffer = _N_IM_KOPF.search(zelle)
        if treffer:
            arme.append({"index": h, "zelle": zelle, "name": _armname(zelle),
                         "n": int(treffer.group(1))})
    if not arme:
        # Kopf ohne Fallzahlen: Armnamen sind die Zellen, die keine
        # Statistikspalte sind. Nur bei genau zwei bleibt das eine Aussage.
        for h, zelle in enumerate(kopf_zellen):
            if h == 0 or not zelle or _STAT_ZELLE.search(zelle) \
                    or _GESAMT_ZELLE.match(zelle) or not _ist_name(_armname(zelle)):
                continue
            arme.append({"index": h, "zelle": zelle, "name": _armname(zelle),
                         "n": None})
    if len(arme) != 2:
        arme = []
    return {"kopf": kopf_zeile.strip(), "kopf_start": kopf_start,
            "kopf_zellen": kopf_zellen, "caption": caption,
            "arme": arme, "zeile": zeilen[idx][0], "zeile_start": zeilen[idx][1]}


def _ereignis_zellen(zellen: Sequence[str]) -> List[dict]:
    aus = []
    for h, zelle in enumerate(zellen):
        if h == 0:
            continue
        m = _EREIGNIS_ZELLE.match(zelle or "")
        if not m:
            continue
        prozent = float(m.group(2).replace(",", ".")) if m.group(2) else None
        stellen = len(m.group(3)) if m.group(3) else 0
        aus.append({"index": h, "e": int(m.group(1)), "p": prozent,
                    "stellen": stellen})
    return aus


def _prozent_passt(e: int, n: Optional[int], p: Optional[float],
                   stellen: int) -> Optional[bool]:
    """True/False, wenn E/n gegen den gedruckten Prozentwert pruefbar ist."""
    if p is None or not n:
        return None
    toleranz = 0.5 * 10 ** (-stellen) + 1e-9
    return abs(e / n * 100.0 - p) <= toleranz


def _intervention_muster(pico: dict) -> Optional[re.Pattern]:
    woerter = [w for w in re.split(r"\W+", str((pico or {}).get(
        "intervention") or "")) if len(w) >= 4]
    if not woerter:
        return None
    return re.compile("|".join(r"\b" + re.escape(w) for w in woerter), re.I)


def _rolle_aus_klammer(name: str, text: str, pico: dict) -> str:
    """Legende in Klammerform: `placebo (Group C)`, `Group D (dexmedetomidine)`.

    Gezaehlt werden alle Fundstellen; nur wenn sie einheitlich auf
    Intervention oder Kontrolle zeigen, gilt die Rolle. Widerspruch oder kein
    Treffer: ''.
    """
    if not name or len(name) < 3 or not text:
        return ""
    intervention = _intervention_muster(pico)
    name_re = r"\s*".join(re.escape(teil) for teil in name.split())
    erklaerungen = [m.group(1) for m in re.finditer(
        name_re + r"\s*\(([^()]{2,60})\)", text)]
    erklaerungen += [m.group(1) for m in re.finditer(
        r"([A-Za-z][\w-]*(?:\s+[\w-]+){0,2})\s*\(\s*" + name_re + r"\s*\)", text)]
    marken = set()
    for erklaerung in erklaerungen:
        if _N_IM_KOPF.search(erklaerung):
            continue
        ist_i = bool(intervention and intervention.search(erklaerung))
        ist_k = bool(_KONTROLLE_ERSATZ.search(erklaerung))
        if ist_i != ist_k:
            marken.add("i" if ist_i else "k")
    return marken.pop() if len(marken) == 1 else ""


def _rollen(arme: List[dict], text: str, pico: dict) -> Dict[str, str]:
    """Kopfzelle -> 'i' / 'k' / '': Reviewer-Logik, dann Klammer-Legende."""
    zellen = [a["zelle"] for a in arme]
    try:
        from .literature import pico_begriffe
        from .reviewer import _arm_ordnung

        aus = dict(_arm_ordnung(zellen, text, pico_begriffe(pico or {})))
    except Exception:
        aus = _rollen_ersatz(zellen, pico)
    for arm in arme:
        if not aus.get(arm["zelle"]):
            aus[arm["zelle"]] = _rolle_aus_klammer(arm["name"], text, pico)
    return aus


def _rollen_ersatz(zellen: List[str], pico: dict) -> Dict[str, str]:
    intervention = [w for w in re.split(r"\W+", str((pico or {}).get(
        "intervention") or "")) if len(w) >= 4]
    aus = {}
    for zelle in zellen:
        if any(re.search(r"\b" + re.escape(w), zelle, re.I) for w in intervention):
            aus[zelle] = "i"
        elif _KONTROLLE_ERSATZ.search(zelle):
            aus[zelle] = "k"
        else:
            aus[zelle] = ""
    return aus


def _zuordnung(kopf: dict, zellen: List[str], ereignisse: List[dict]
               ) -> Tuple[Optional[Dict[int, dict]], str, List[dict]]:
    """Arm-Index -> Ereigniszelle, mit Nachweisart und Befunden."""
    arme = kopf["arme"]
    befunde: List[dict] = []
    positionell = None
    if len(zellen) == len(kopf["kopf_zellen"]):
        nach_index = {z["index"]: z for z in ereignisse}
        if all(a["index"] in nach_index for a in arme):
            positionell = {a["index"]: nach_index[a["index"]] for a in arme}
    prozent = None
    if len(ereignisse) == 2 and all(a["n"] for a in arme):
        belegungen = []
        for reihenfolge in ((0, 1), (1, 0)):
            passt = [_prozent_passt(ereignisse[r]["e"], arme[k]["n"],
                                    ereignisse[r]["p"], ereignisse[r]["stellen"])
                     for k, r in enumerate(reihenfolge)]
            if all(p is True for p in passt):
                belegungen.append(reihenfolge)
        if len(belegungen) == 1:
            prozent = {arme[k]["index"]: ereignisse[r]
                       for k, r in enumerate(belegungen[0])}
    if positionell is not None:
        if prozent is not None and any(
                positionell[i]["index"] != prozent[i]["index"] for i in positionell):
            befunde.append(_befund(
                FEHLER, "spalten_widerspruch",
                "Spaltenposition und Prozentprobe ordnen die Ereigniszellen "
                "unterschiedlich zu - Zuordnung offen"))
            return None, "", befunde
        return positionell, "Spaltenposition (gleiche Zellzahl in Kopf und Zeile)", befunde
    if prozent is not None:
        return prozent, ("Prozentprobe (E/n passt nur in einer Belegung zum "
                         "gedruckten Prozentwert)"), befunde
    befunde.append(_befund(
        WARNUNG, "spalten_offen",
        "Kopf und Wertzeile haben unterschiedlich viele Zellen und die "
        "Prozentprobe ist nicht eindeutig - Armzuordnung nicht belegbar"))
    return None, "", befunde


def pruefe_zeile(text: str, start: int, werte: Dict[str, object],
                 pico: Optional[dict] = None, quote: str = "") -> dict:
    """Befunde fuer eine 2x2-Zeile; `werte` mit e1, n1, e2, n2.

    Rueckgabe: `befunde`, `kopf`, `caption`, `arme` (Name, n, gelesenes E,
    Rolle), `zuordnung` (Nachweisart) und `korrektur` (nur mit Nachweis).
    """
    pico = pico or {}
    try:
        e1, n1, e2, n2 = (int(werte[k]) for k in ("e1", "n1", "e2", "n2"))
    except (KeyError, TypeError, ValueError):
        return {"befunde": [], "arme": [], "kopf": "", "caption": "",
                "zuordnung": "", "korrektur": None}
    aus = {"befunde": [], "arme": [], "kopf": "", "kopf_start": -1,
           "caption": "", "zuordnung": "", "korrektur": None}
    befunde: List[dict] = aus["befunde"]
    kopf = tabellen_kopf(text, start) if text and start is not None \
        and int(start) >= 0 else None
    if kopf is None:
        _pruefe_prosa(text, start, quote, pico, befunde)
        return aus
    aus.update({"kopf": kopf["kopf"], "kopf_start": kopf["kopf_start"],
                "caption": kopf["caption"]})
    zellen = _zellen(kopf["zeile"])
    label = zellen[0] if zellen else ""
    if _NICHT_EREIGNIS.search(label):
        befunde.append(_befund(
            FEHLER, "nicht_ereignis",
            "Zeile '%s' zaehlt Patienten ohne Ereignis - fuer die 2x2-Tafel "
            "gilt die Ereigniszeile" % label[:60]))
    if _UEBERSICHT_LABEL.search(label) or (
            kopf["kopf_zellen"] and _UEBERSICHT_KOPF.match(kopf["kopf_zellen"][0])):
        befunde.append(_befund(
            FEHLER, "uebersicht",
            "Zeile stammt aus einer Studien-Uebersicht (%s) - keine "
            "Primaerdaten dieser Quelle" % label[:60]))
    arme = kopf["arme"]
    if not arme:
        befunde.append(_befund(
            WARNUNG, "kopf_ohne_arme",
            "Tabellenkopf nennt keine zwei Arme - Armnamen von Hand pruefen"))
        return aus
    gedruckt_n = sorted(a["n"] for a in arme if a["n"])
    if len(gedruckt_n) == 2 and sorted((n1, n2)) != gedruckt_n:
        befunde.append(_befund(
            FEHLER, "n_abweichung",
            "Eingetragene Fallzahlen %d/%d stehen so nicht im Kopf; gedruckt "
            "ist %s" % (n1, n2, " / ".join(
                "%s n=%d" % (a["name"], a["n"]) for a in arme))))
    ereignisse = _ereignis_zellen(zellen)
    zuordnung, art, zusatz = _zuordnung(kopf, zellen, ereignisse)
    befunde.extend(zusatz)
    rollen = _rollen(arme, text, pico)
    for arm in arme:
        zelle = (zuordnung or {}).get(arm["index"])
        aus["arme"].append({
            "name": arm["name"], "n": arm["n"],
            "e": zelle["e"] if zelle else None,
            "p": zelle["p"] if zelle else None,
            "rolle": rollen.get(arm["zelle"], "")})
    aus["zuordnung"] = art
    arm_i = [a for a in aus["arme"] if a["rolle"] == "i"]
    arm_k = [a for a in aus["arme"] if a["rolle"] == "k"]
    vergleich = str(pico.get("comparison") or "").strip()
    if len(arm_i) == 1 and len(arm_k) == 1:
        if zuordnung is not None:
            i, k = arm_i[0], arm_k[0]
            if (e1, e2) == (k["e"], i["e"]) and (e1, n1) != (i["e"], i["n"]):
                befunde.append(_befund(
                    FEHLER, "arme_vertauscht",
                    "Arme vertauscht: laut Kopf hat %s %s Ereignisse, %s %s"
                    % (i["name"], i["e"], k["name"], k["e"])))
            elif e1 != i["e"] or e2 != k["e"]:
                befunde.append(_befund(
                    FEHLER, "e_abweichung",
                    "Ereigniszahlen passen nicht zur Spaltenzuordnung: %s %s, "
                    "%s %s" % (i["name"], i["e"], k["name"], k["e"])))
            if i["e"] is not None and k["e"] is not None:
                aus["korrektur"] = {"e1": i["e"], "n1": i["n"] or n1,
                                    "e2": k["e"], "n2": k["n"] or n2,
                                    "arm_i": i["name"], "arm_k": k["name"]}
    else:
        namen = ", ".join("'%s'" % a["name"] for a in aus["arme"])
        if not arm_k:
            befunde.append(_befund(
                FEHLER, "komparator",
                "Kein Arm im Kopf (%s) ist als PICO-Vergleich '%s' belegt "
                "(Kopf oder Legende) - aktiver Komparator oder Legende von "
                "Hand pruefen" % (namen, vergleich)))
        if not arm_i:
            befunde.append(_befund(
                FEHLER, "intervention",
                "Kein Arm im Kopf (%s) nennt die PICO-Intervention '%s'"
                % (namen, pico.get("intervention") or "")))
    # Prozentprobe der eingetragenen Werte, soweit die Zellen sie tragen.
    for e, n, rolle in ((e1, n1, "Intervention"), (e2, n2, "Kontrolle")):
        zelle = next((z for z in ereignisse if z["e"] == e and z["p"] is not None), None)
        if zelle is None:
            continue
        if _prozent_passt(e, n, zelle["p"], zelle["stellen"]) is False:
            befunde.append(_befund(
                WARNUNG, "prozent",
                "%s: %d/%d = %.2f %% passt nicht zum gedruckten Wert %s %%"
                % (rolle, e, n, e / n * 100.0, zelle["p"])))
    if any(b["code"] in ("nicht_ereignis", "uebersicht") for b in befunde):
        aus["korrektur"] = None          # falsche Zeile: Kopfwerte helfen nicht
    return aus


def _pruefe_prosa(text: str, start, quote: str, pico: dict,
                  befunde: List[dict]) -> None:
    """Fliesstext-Beleg: nennt das Umfeld den PICO-Vergleich ueberhaupt?"""
    umfeld = str(quote or "")
    if text and start is not None and int(start) >= 0:
        umfeld = text[max(0, int(start) - 200):int(start) + len(umfeld) + 200]
    vergleich = [w for w in re.split(r"\W+", str(pico.get("comparison") or ""))
                 if len(w) >= 4]
    if not umfeld or not vergleich:
        return
    if not any(re.search(r"\b" + re.escape(w), umfeld, re.I) for w in vergleich) \
            and not _KONTROLLE_ERSATZ.search(umfeld):
        befunde.append(_befund(
            WARNUNG, "komparator_prosa",
            "Der Beleg nennt den PICO-Vergleich '%s' nicht - Komparator "
            "von Hand pruefen" % pico.get("comparison")))


def hat_fehler(pruefung: Optional[dict]) -> bool:
    return any(b.get("stufe") == FEHLER for b in (pruefung or {}).get("befunde") or [])


__all__ = ["FEHLER", "WARNUNG", "HINWEIS", "tabellen_kopf", "pruefe_zeile",
           "hat_fehler"]
