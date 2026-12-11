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
    if sorted(aus.get(a["zelle"]) or "" for a in arme) != ["i", "k"]:
        # Lose Namen fuellen nur leere Rollen und werden nur uebernommen,
        # wenn danach genau ein Interventions- und ein Kontrollarm stehen.
        ergaenzt = {a["zelle"]: aus.get(a["zelle"]) or _rolle_lose(a["name"], pico)
                    for a in arme}
        if sorted(ergaenzt.values()) == ["i", "k"]:
            aus.update(ergaenzt)
    return aus


def _woerter(name: str) -> List[str]:
    """`PlaceboGroup` -> placebo, group; `DEX Group` -> dex, group."""
    getrennt = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name or "")
    return [w.lower() for w in re.findall(r"[A-Za-z]{3,}", getrennt)]


def _rolle_lose(name: str, pico: dict) -> str:
    """Rolle aus zusammengeschriebenen oder abgekuerzten Armnamen.

    Ein Wort passt, wenn es ein PICO-Wort ist oder dessen Anfang mit
    mindestens drei Buchstaben (`DEX` -> Dexmedetomidine). Allgemeinwoerter
    wie `group` zaehlen nicht."""
    allgemein = {"group", "groups", "arm", "the", "and", "with", "patients"}
    def passt(feld):
        ziel = [w.lower() for w in re.split(r"\W+", str((pico or {}).get(feld) or ""))
                if len(w) >= 4]
        return any(w not in allgemein and any(z == w or z.startswith(w) for z in ziel)
                   for w in _woerter(name))
    i, k = passt("intervention"), passt("comparison")
    if i and not k:
        return "i"
    if k and not i:
        return "k"
    return ""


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
    """Befunde plus Klartext: Herkunft je Feld und was jetzt zu tun ist."""
    aus = _pruefe_zeile_roh(text, start, werte, pico, quote)
    aus["felder"] = feld_herkunft(aus, werte)
    aus["was_tun"] = was_tun(aus, pico or {})
    return aus


def _pruefe_zeile_roh(text: str, start: int, werte: Dict[str, object],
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
            "Zeile '%s' zählt Patienten ohne Ereignis - für die 2x2-Tafel "
            "gilt die Ereigniszeile" % label[:60]))
    if _UEBERSICHT_LABEL.search(label) or (
            kopf["kopf_zellen"] and _UEBERSICHT_KOPF.match(kopf["kopf_zellen"][0])):
        befunde.append(_befund(
            FEHLER, "uebersicht",
            "Zeile stammt aus einer Studien-Übersicht (%s) - keine "
            "Primärdaten dieser Quelle" % label[:60]))
    arme = kopf["arme"]
    if not arme:
        befunde.append(_befund(
            WARNUNG, "kopf_ohne_arme",
            "Tabellenkopf nennt keine zwei Arme - Armnamen von Hand prüfen"))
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
            "p_text": (("%%.%df" % zelle["stellen"]) % zelle["p"]).replace(".", ",")
                      if zelle and zelle["p"] is not None else "",
            # Was eine Rueckrechnung aus dem Prozentwert ergaebe - damit die
            # Oberflaeche "gerechnet statt gedruckt" erkennen kann.
            "n_aus_prozent": (int(round(zelle["e"] / (zelle["p"] / 100.0)))
                              if zelle and zelle["p"] else None),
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
                "Hand prüfen" % (namen, vergleich)))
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
            "von Hand prüfen" % pico.get("comparison")))


def _zahl(wert) -> Optional[int]:
    try:
        return int(wert)
    except (TypeError, ValueError):
        return None


def _de(wert: Optional[float]) -> str:
    return ("%g" % wert).replace(".", ",") if wert is not None else "?"


def feld_herkunft(pruefung: dict, werte: Dict[str, object]) -> Dict[str, dict]:
    """Je Feld (e1, n1, e2, n2): woher die Zahl stammt - in Klartext.

    `status`: `gedruckt` (steht so in der Tabelle), `gerechnet` (entspricht
    nur einer Rückrechnung aus dem Prozentwert), `abweichend` (steht so
    nirgends), `unbekannt` (keine Tabelle zum Abgleich, etwa Fließtext).
    `soll`: der gedruckte Wert, wenn er eindeutig ist.
    """
    arme = pruefung.get("arme") or []
    aus: Dict[str, dict] = {}
    for e_feld, n_feld in (("e1", "n1"), ("e2", "n2")):
        e, n = _zahl(werte.get(e_feld)), _zahl(werte.get(n_feld))
        passende = [a for a in arme if a.get("e") is not None and a["e"] == e]
        arm = passende[0] if len(passende) == 1 else None
        if not arme:
            aus[e_feld] = {"status": "unbekannt",
                           "text": "kein Tabellenkopf zum Abgleich"}
            aus[n_feld] = dict(aus[e_feld])
            continue
        if arm is not None:
            aus[e_feld] = {"status": "gedruckt", "arm": arm["name"],
                           "text": "gedruckt in der Spalte %s" % arm["name"]}
        elif len(passende) > 1:
            aus[e_feld] = {"status": "gedruckt",
                           "text": "gedruckt (beide Arme haben %s)" % e}
        else:
            aus[e_feld] = {"status": "abweichend",
                           "text": "steht in keiner Armspalte dieser Zeile"}
        gedruckt = [a for a in arme if a.get("n") is not None]
        if arm is not None and arm.get("n") is not None:
            if n == arm["n"]:
                aus[n_feld] = {"status": "gedruckt", "arm": arm["name"],
                               "text": "gedruckt im Kopf: %s n=%d"
                               % (arm["name"], arm["n"])}
            elif n is not None and n == arm.get("n_aus_prozent"):
                aus[n_feld] = {
                    "status": "gerechnet", "soll": arm["n"], "arm": arm["name"],
                    "text": "zurückgerechnet aus %s / %s %% = %s - nicht "
                            "gedruckt; im Kopf steht %s n=%d"
                            % (arm["e"], arm.get("p_text") or _de(arm["p"]), n,
                               arm["name"], arm["n"])}
            else:
                aus[n_feld] = {"status": "abweichend", "soll": arm["n"],
                               "arm": arm["name"],
                               "text": "weicht ab; im Kopf steht %s n=%d"
                               % (arm["name"], arm["n"])}
        elif n is not None and any(a["n"] == n for a in gedruckt):
            aus[n_feld] = {"status": "gedruckt", "text": "gedruckt im Kopf"}
        elif gedruckt:
            aus[n_feld] = {"status": "abweichend",
                           "text": "steht nicht im Kopf (gedruckt: %s)" % ", ".join(
                               "%s n=%d" % (a["name"], a["n"]) for a in gedruckt)}
        else:
            aus[n_feld] = {"status": "unbekannt",
                           "text": "Kopf druckt keine Fallzahl"}
    return aus


# Was ein Befund fuer den Menschen heißt - und fuer die Verbesserung der
# Extraktion. `aktion` steuert den Knopf in der Oberfläche.
BEFUND_TEXTE = {
    "uebersicht": {
        "aktion": "ablehnen", "grund": "keine_primaerdaten",
        "kurz": "Die Zahlen stammen aus einer Übersichtstabelle einer anderen Arbeit.",
        "verbessern": "Zeilen mit 'et al.' oder Autor/Jahr-Kopf nicht als "
                      "Primärdaten vorschlagen (Review-Artikel erkennen)."},
    "komparator": {
        "aktion": "ablehnen", "grund": "falscher_vergleich",
        "kurz": "Kein Arm ist als Vergleich '{vergleich}' belegt - die Studie "
                "beantwortet eine andere Frage oder die Legende fehlt.",
        "verbessern": "Vorschläge nur bei aufgelösten Armrollen; aktive "
                      "Komparatoren im Screening ausschließen."},
    "intervention": {
        "aktion": "ablehnen", "grund": "falsche_intervention",
        "kurz": "Kein Arm nennt die Intervention '{intervention}'.",
        "verbessern": "Kombinationen und fremde Interventionen im Screening "
                      "markieren."},
    "nicht_ereignis": {
        "aktion": "andere_zeile", "grund": "falsche_zeile",
        "kurz": "Die Zeile zählt Patienten OHNE Ereignis. Gebraucht wird die "
                "Zeile mit den Ereignissen.",
        "verbessern": "Negierte Labels ('No ...', 'non-', '-free') nie als "
                      "Ereigniszeile vorschlagen."},
    "arme_vertauscht": {
        "aktion": "kopfwerte", "grund": "arme_vertauscht",
        "kurz": "Interventions- und Kontrollarm sind vertauscht.",
        "verbessern": "Armzuordnung aus Kopf/Legende lesen, nie 'Spalte 1 = "
                      "Intervention' annehmen."},
    "n_abweichung": {
        "aktion": "kopfwerte", "grund": "n_falsch",
        "kurz": "Die Fallzahlen stehen so nicht im Tabellenkopf.",
        "verbessern": "Gedrucktes n aus dem Tabellenkopf bevorzugen; Rückrechnung "
                      "aus Prozent nur ohne Kopf und als Vorschlag."},
    "e_abweichung": {
        "aktion": "kopfwerte", "grund": "e_falsch",
        "kurz": "Die Ereigniszahlen passen nicht zu den Spalten.",
        "verbessern": "Zellen über den Kopf zuordnen, nicht über die Reihenfolge."},
    "spalten_widerspruch": {
        "aktion": "prüfen", "grund": "spalten_unklar",
        "kurz": "Spaltenposition und Prozentwerte widersprechen sich.",
        "verbessern": "Tabellenlayout prüfen (verschobene Zellen)."},
}


def was_tun(pruefung: dict, pico: dict) -> dict:
    """Eine Empfehlung in Klartext: Überschrift, Erklärung, Aktion."""
    codes = [b.get("code") for b in pruefung.get("befunde") or []
             if b.get("stufe") == FEHLER]
    felder = pruefung.get("felder") or {}
    platz = {"vergleich": pico.get("comparison") or "?",
             "intervention": pico.get("intervention") or "?"}
    if not codes:
        warnungen = [b for b in pruefung.get("befunde") or []
                     if b.get("stufe") == WARNUNG]
        if warnungen:
            return {"stufe": WARNUNG, "aktion": "prüfen", "grund": "",
                    "titel": "Bitte von Hand prüfen",
                    "saetze": [b["text"] for b in warnungen], "verbessern": []}
        return {"stufe": "ok", "aktion": "freigeben", "grund": "",
                "titel": "Die Zahlen passen zum gedruckten Text",
                "saetze": ["Kopf, Arme und Fallzahlen stimmen überein."
                           if pruefung.get("arme") else
                           "Kein Widerspruch gefunden (Fließtext-Beleg)."],
                "verbessern": []}
    reihenfolge = ["uebersicht", "komparator", "intervention", "nicht_ereignis",
                   "arme_vertauscht", "n_abweichung", "e_abweichung",
                   "spalten_widerspruch"]
    haupt = next((c for c in reihenfolge if c in codes), codes[0])
    text = BEFUND_TEXTE.get(haupt, {"aktion": "prüfen", "grund": haupt,
                                    "kurz": "", "verbessern": ""})
    aktion = text["aktion"]
    if aktion == "kopfwerte" and not pruefung.get("korrektur"):
        aktion = "prüfen"
    saetze = [text["kurz"].format(**platz)] if text["kurz"] else []
    for name in ("n1", "n2"):
        feld = felder.get(name) or {}
        if feld.get("status") in ("gerechnet", "abweichend"):
            saetze.append("%s: %s" % (name, feld["text"]))
    titel = {"ablehnen": "Diese Zeile gehört nicht in den Pool",
             "kopfwerte": "Zahlen korrigieren - die Tabelle druckt andere Werte",
             "andere_zeile": "Falsche Tabellenzeile gewählt",
             "prüfen": "Bitte von Hand prüfen"}[aktion]
    return {"stufe": FEHLER, "aktion": aktion, "grund": text["grund"],
            "titel": titel, "saetze": saetze,
            "verbessern": [BEFUND_TEXTE[c]["verbessern"] for c in codes
                           if c in BEFUND_TEXTE]}


def hat_fehler(pruefung: Optional[dict]) -> bool:
    return any(b.get("stufe") == FEHLER for b in (pruefung or {}).get("befunde") or [])


__all__ = ["FEHLER", "WARNUNG", "HINWEIS", "BEFUND_TEXTE", "tabellen_kopf",
           "pruefe_zeile", "feld_herkunft", "was_tun", "hat_fehler"]
