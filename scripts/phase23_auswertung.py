#!/usr/bin/env python3
"""Phase 23C: Fehler nicht nur als Ablehnung zaehlen.

Fuenf Klassen je Effekt:
  1 korrekte Freigabe
  2 korrekte Enthaltung: Die Quelle traegt den Vertrag nicht.
  3 falsche Freigabe
  4 unnoetige Ablehnung: Die Quelle traegt den Vertrag, freigegeben wurde nicht.
  5 nicht entscheidbar: Vertrag unvollstaendig oder Quelle fehlt.

Die entscheidende Praezisierung gegenueber der ersten Fassung: "moeglich"
bedeutet "aus der Quelle belegbar", nicht "in der Modellantwort enthalten".
Sonst wuerde ein Validator, der alles ablehnt, als perfekte korrekte
Enthaltung zaehlen - und eine verfehlte Extraktion als Erfolg.

Klasse 1 prueft die tatsaechlich ausgewaehlten Werte, nicht irgendeinen
Treffer im Kandidatenpool. Ein korrekter Wert in einer falschen Spalte darf
keine korrekte Freigabe erzeugen.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from pathlib import Path

from phase22_kern import (BASIS, auswaehlen, kandidaten_bauen, konstruiere,
                          lade_lauf, lade_schema, lade_v4, norm, resolver,
                          validator, vertrag_bauen, zahl)

ZIEL = BASIS / "phase23_vergleich"
QUELLEN = BASIS / "arxiv_2512.01431" / "primaerstudien"
KLASSEN = {
    1: "freigegeben und vollstaendig korrekt",
    2: "abgelehnt, obwohl die Quelle den Vertrag nicht traegt",
    3: "freigegeben, aber Wert oder Quellenzuordnung falsch",
    4: "abgelehnt, obwohl die Quelle eine korrekte Konstruktion traegt",
    5: "nicht entscheidbar: Vertrag unvollstaendig oder Quelle fehlt",
}

# S001, Table 1 druckt keinen Zeitpunkt; dort ist `unbestimmt` keine Luecke.
# S004 druckt `post`; ein fehlender Zeitpunkt ist dort eine falsche Zuordnung.
ZEITPUNKT_STILL = {"S001/R001"}


def zeitpunkt_pflicht(ident: str) -> bool:
    return ident not in ZEITPUNKT_STILL


def einheitenbewusst(geliefert: float, gold: float) -> float:
    """Toleriert den bekannten Prozent-/Proportionswechsel, nicht Beliebiges."""
    if abs(gold) <= 1.5 and abs(geliefert) > 1.5:
        return geliefert / 100
    if abs(gold) > 1.5 and abs(geliefert) <= 1.5 and abs(geliefert) > 0:
        return geliefert * 100
    return geliefert


def lade_gold() -> dict:
    """Die Zielwerte - nur fuer die Bewertung, nie fuer den Vertrag."""
    with (BASIS / "arxiv_2512.01431" / "daten" / "effects_raw.csv").open(
            encoding="utf-8", newline="") as f:
        return {f"{z['Study_ID']}/{z['Report_ID']}": z
                for z in csv.DictReader(f, delimiter=";") if z.get("Study_ID")}


def pdf_vorhanden(ident: str) -> bool:
    """Der Vision-Lauf braucht ein PDF, nicht nur ein Textlayer."""
    return (QUELLEN / f"{ident.split('/')[0]}.pdf").exists()


def quelle_belegbar(vertrag: dict, gold: dict) -> bool:
    """Traegt die Quelle die Pflichtfelder?

    Nachweis ist die Goldzeile: Fehlt dort ein Pflichtfeld, ist die
    Belegbarkeit fuer diesen Lauf nicht nachgewiesen. Das ist bewusst
    konservativ und keine Aussage darueber, ob das Feld irgendwo im Paper
    steht - nur darueber, ob der Referenzdatensatz es traegt.
    """
    if not vertrag.get("vollstaendig"):
        return False
    return all(zahl(gold.get(f)) is not None for f in vertrag["benoetigt"])


def tabellen_id_exakt(text: str | None) -> str | None:
    """'Table 2.1' -> '2.1', 'Table A.10' -> 'a.10', 'Table 2' -> '2'.

    `phase22_kern.tabellen_id` liest nur die Hauptnummer und wuerde `2.1`
    als `2` akzeptieren. Fuer die Quellenzuordnung muss die Untertabelle
    erhalten bleiben.
    """
    m = re.search(r"table\s*([a-z]?\.?\s*\d+(?:\.\d+)?)", norm(text))
    return m.group(1).replace(" ", "") if m else None


def caption_ist_tabellenreferenz(caption: str | None) -> bool:
    """Sieht der Text wie eine Tabellen-Caption aus?

    Ein beliebiger Satz aus dem Paper ist keine Caption. Nach `Table`/
    `Tabelle` muss eine Nummer, ein Satzzeichen oder ein grossgeschriebener
    Caption-Anfang stehen; `Table shows...` ist keine Caption.
    """
    t = norm(caption)
    m = re.match(r"^(table|tabelle)\b(.*)$", t)
    if not m or len(t) < 25:
        return False
    rest = m.group(2).strip()
    return bool(rest) and (rest[0] in ".:;(-–—" or rest[0].isupper()
                               or rest[0].isdigit())


def tabellen_caption_form(text: str | None) -> bool:
    """Ist die Tabellenangabe eine Caption, kein Satz ueber die Tabelle?

    `Table 2` und `Table 2. Means...` sind Captions; `Table 2 shows...` ist
    ein Satz. Die Nummer allein reicht fuer die Quellenzuordnung nicht.
    """
    t = norm(text)
    m = re.match(r"^(table|tabelle)\s*([a-z]?\.?\s*\d+(?:\.\d+)?)\s*(.*)$", t)
    if not m:
        return False
    rest = m.group(3).strip()
    return not rest or rest[0] in ".:;(-–—" or rest[0].isupper()


def tabellenzeile_belegt(pdf: str, caption: str | None) -> bool:
    """Traegt die Caption ohne Tabellennummer den Vertrag trotzdem?

    Regel (abweichung_02.md): Nennt der Kandidat keine Tabellennummer, gilt
    die Tabelle als belegt, wenn seine Caption wortgleich im Quelltext des
    Papers steht. Dann ist es eine echte, gedruckte Caption dieses Papers -
    nur ohne Nummer. Sonst bleibt die Tabellenpruefung offen.
    """
    if not caption_ist_tabellenreferenz(caption):
        return False
    txt = QUELLEN / pdf.replace(".pdf", ".txt")
    if not txt.exists():
        return False
    for kod in ("utf-8", "cp1252", "latin-1"):
        try:
            quelle = norm(txt.read_text(encoding=kod))
            break
        except UnicodeDecodeError:
            continue
    else:
        return False
    flach = lambda s: re.sub(r"\s+", "", norm(s))  # noqa: E731
    return flach(caption)[:40] in flach(quelle)


def pool_ist_korrekt(ident, ks, vertrag, gold) -> tuple[bool, list[str]]:
    """Diagnose: Haette der Kandidatenpool ohne Validator einen korrekten
    Effekt hergegeben? Diese Frage ist bewusst pool-basiert; sie entscheidet
    NICHT ueber Klasse 1. Klasse 1 prueft die Auswahl.
    """
    gruende = []
    soll = norm(vertrag["zeilenlabel_soll"])
    zeile_ks = [k for k in ks if norm(k.get("zeile")) == soll]
    for f in vertrag["benoetigt"]:
        kand = [k for k in zeile_ks if k["feld"] == f and k["herkunft"] == "berichtet"]
        if not kand:
            gruende.append(f"{f} fehlt")
            continue
        g = zahl(gold.get(f))
        werte = [k["wert"] for k in kand if k["wert"] is not None]
        if g is None or not werte:
            gruende.append(f"{f} unlesbar")
        elif not any(abs(einheitenbewusst(v, g) - g) <= max(5e-4, abs(g) * 1e-6)
                     for v in werte):
            gruende.append(f"{f} {werte[0]} statt {g}")
    if not zeile_ks:
        gruende.append(f"keine Zeile '{vertrag['zeilenlabel_soll']}'")
    return (not gruende), sorted(set(gruende))


def auswahl_ist_korrekt(auswahl: dict, vertrag: dict, gold: dict,
                        tabelle_belegt: bool = False,
                        zeitpunkt_erforderlich: bool = True) -> tuple[bool, list[str]]:
    """Prueft genau die Werte, aus denen der Effekt gebaut wird.

    Wert, Zeile, Herkunft, Tabelle und Zeitpunkt. Die Armspalte ist bereits
    durch Resolver und Validator gebunden; hier wird sie nicht neu erfunden.
    Die Tabelle muss zum **ausgewaehlten** Kandidaten gehoeren. Ein Beleg an
    einem nicht ausgewaehlten Poolkandidaten zaehlt nicht.
    """
    gruende = []
    felder = auswahl.get("felder") or {}
    for f in vertrag["benoetigt"]:
        k = felder.get(f)
        if not k:
            gruende.append(f"{f} nicht ausgewaehlt")
            continue
        g = zahl(gold.get(f))
        if g is None:
            gruende.append(f"{f} kein Goldwert")
        elif k.get("wert") is None or abs(einheitenbewusst(k["wert"], g) - g) \
                > max(5e-4, abs(g) * 1e-6):
            gruende.append(f"{f} {k.get('wert')} statt {g}")
        if norm(k.get("zeile")) != norm(vertrag["zeilenlabel_soll"]):
            gruende.append(f"{f} Zeile {k.get('zeile')!r}")
        if norm(k.get("herkunft")) != "berichtet":
            gruende.append(f"{f} Herkunft {k.get('herkunft')!r}")
        soll_tab = tabellen_id_exakt(vertrag.get("tabelle_soll"))
        ist_tab = tabellen_id_exakt(k.get("tabelle"))
        if soll_tab:
            if ist_tab:
                if ist_tab != soll_tab:
                    gruende.append(f"{f} Tabelle {ist_tab} statt {soll_tab}")
                elif not tabellen_caption_form(k.get("tabelle")):
                    gruende.append(f"{f} Tabelle keine Caption-Form")
            elif not (tabelle_belegt and caption_ist_tabellenreferenz(k.get("tabelle"))):
                gruende.append(f"{f} Tabelle fehlt oder ist nicht belegt")
        zp = norm(k.get("zeitpunkt"))
        if zeitpunkt_erforderlich:
            if zp not in ("pre", "post") or zp != norm(vertrag["zeitpunkt"]):
                gruende.append(f"{f} Zeitpunkt {k.get('zeitpunkt')!r}")
        elif zp and zp not in ("unbestimmt", "unklar", "nicht_verfuegbar") \
                and zp != norm(vertrag["zeitpunkt"]):
            gruende.append(f"{f} Zeitpunkt {k.get('zeitpunkt')!r}")
    return (not gruende), sorted(set(gruende))


def klassifiziere(vertrag: dict, urteil: dict, auswahl_korrekt: bool,
                  quelle_traegt: bool, hat_pdf: bool,
                  tabelle_belegt: bool) -> int:
    """Die fuenf Klassen - eine Funktion fuer Runner und Rueckvergleich."""
    if not vertrag.get("vollstaendig") or not hat_pdf:
        return 5
    if urteil.get("freigabe"):
        if auswahl_korrekt and (urteil.get("tabelle_pruefbar") or tabelle_belegt):
            return 1
        return 3
    return 4 if quelle_traegt else 2


def kandidaten_hash(ks: list[dict]) -> str:
    return hashlib.sha256(
        json.dumps(ks, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def bewerte(ident: str, ks: list[dict], vertrag: dict, pdf: str,
            gold: dict) -> dict:
    """Der einzige Bewertungspfad fuer Runner und Rueckvergleich.

    Die Tabelle wird nur aus den **ausgewaehlten** Kandidaten belegt. Ein
    nicht ausgewaehlter Kandidat mit einer Paper-Zeile als `tabelle` darf
    keine fehlende Tabellenzuordnung verdecken.
    """
    res = resolver(ks, vertrag)
    aus = auswaehlen(ks, vertrag, res)
    urteil = validator(ks, vertrag, res, aus)
    ausgewaehlt = list(aus["felder"].values())
    belegt = any(tabellenzeile_belegt(pdf, k.get("tabelle")) for k in ausgewaehlt)
    pool_ok, pool_gruende = pool_ist_korrekt(ident, ks, vertrag, gold)
    auswahl_ok, auswahl_gruende = auswahl_ist_korrekt(
        aus, vertrag, gold, tabelle_belegt=belegt,
        zeitpunkt_erforderlich=zeitpunkt_pflicht(ident))
    traegt = quelle_belegbar(vertrag, gold)
    hat_pdf = pdf_vorhanden(ident)
    klasse = klassifiziere(vertrag, urteil, auswahl_ok, traegt, hat_pdf, belegt)
    return {
        "resolver": res["status"],
        "auswahl": {f: {"id": k["id"], "wert": k["wert"], "einheit": k.get("einheit"),
                         "tabelle": k.get("tabelle"), "zeile": k.get("zeile"),
                         "spalte": k.get("spalte"), "zeitpunkt": k.get("zeitpunkt"),
                         "herkunft": k.get("herkunft")}
                    for f, k in aus["felder"].items()},
        "freigabe": urteil["freigabe"], "codes": urteil["codes"],
        "tabelle_pruefbar": urteil.get("tabelle_pruefbar"),
        "tabelle_durch_caption_belegt": belegt,
        "quelle_belegbar": traegt, "pdf_vorhanden": hat_pdf,
        "pool_korrekt": pool_ok, "pool_gruende": pool_gruende,
        "auswahl_korrekt": auswahl_ok, "auswahl_gruende": auswahl_gruende,
        "klasse": klasse,
        "effekt": konstruiere(vertrag, urteil, aus),
        "kandidaten": ks,
        "kandidaten_sha256": kandidaten_hash(ks),
    }


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    v4, schema, lauf = lade_v4(), lade_schema(), lade_lauf()
    gold = lade_gold()

    klassen = {str(i): [] for i in range(1, 6)}
    details = {}
    for ident, effekt in v4["effekte"].items():
        vertrag = vertrag_bauen(ident, effekt, schema.get(ident))
        if ident not in lauf:
            details[ident] = {"klasse": None, "grund": "keine Antwort vorhanden"}
            continue
        if not vertrag["vollstaendig"] or effekt["status"] in (
                "unresolvable_reference", "quelle_fehlt"):
            grund = ("Vertrag unvollstaendig: " + ", ".join(vertrag["fehlende_angaben"])
                     if not vertrag["vollstaendig"] else f"Referenzstatus {effekt['status']}")
            klassen["5"].append(ident)
            details[ident] = {"klasse": 5, "grund": grund}
            continue

        ks = kandidaten_bauen(ident, (lauf[ident].get("stufe_b") or {}).get("zeilen") or [])
        erg = bewerte(ident, ks, vertrag, f"{ident.split('/')[0]}.pdf", gold[ident])
        k = erg["klasse"]

        klassen[str(k)].append(ident)
        details[ident] = {
            "klasse": k, "freigabe": erg["freigabe"],
            "codes": erg["codes"], "effekt": erg["effekt"],
            "quelle_belegbar": erg["quelle_belegbar"],
            "pdf_vorhanden": erg["pdf_vorhanden"],
            "tabelle_durch_caption_belegt": erg["tabelle_durch_caption_belegt"],
            "tabelle_pruefbar": erg["tabelle_pruefbar"],
            "pool_korrekt": erg["pool_korrekt"],
            "pool_gruende": erg["pool_gruende"],
            "auswahl_korrekt": erg["auswahl_korrekt"],
            "auswahl_gruende": erg["auswahl_gruende"],
            "kandidaten_anzahl": len(ks),
            "kandidaten_sha256": erg["kandidaten_sha256"],
        }

    freigaben = len(klassen["1"]) + len(klassen["3"])
    bewertbar = sum(len(klassen[str(i)]) for i in (1, 2, 3, 4))
    kennzahlen = {
        "praezedenz": round(len(klassen["1"]) / freigaben, 3) if freigaben else None,
        "abdeckung": round(freigaben / bewertbar, 3) if bewertbar else None,
        "korrekte_enthaltung": round(len(klassen["2"]) / (len(klassen["2"]) + len(klassen["4"])), 3)
        if (len(klassen["2"]) + len(klassen["4"])) else None,
        "fehlfreigaberate": round(len(klassen["3"]) / freigaben, 3) if freigaben else None,
    }

    vertragsfaehig = [i for i, v in v4["effekte"].items()
                      if vertrag_bauen(i, v, schema.get(i))["vollstaendig"]]
    out = {"phase": "23C",
           "definition": {str(i): t for i, t in KLASSEN.items()},
           "hinweis": "Klasse 2/4 entscheidet die Quelle, nicht die Antwort. "
                      "pool_korrekt ist nur eine Diagnose; Klasse 1 prueft die Auswahl.",
           "klassen": {k: {"effekte": v, "anzahl": len(v)} for k, v in klassen.items()},
           "kennzahlen": kennzahlen,
           "details": details,
           "abdeckung_der_stichprobe": {
               "vertragsfaehig": len(vertragsfaehig),
               "mit_phase19_antwort": len([i for i in vertragsfaehig if i in lauf]),
               "ohne_antwort": [i for i in vertragsfaehig if i not in lauf],
               "mit_pdf": [i for i in vertragsfaehig if pdf_vorhanden(i)]}}
    (ZIEL / "fehlerklassen.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    for k in "12345":
        print(f"Klasse {k}: {len(klassen[k])}  {klassen[k]}")
    print("Kennzahlen:", kennzahlen)
    print("Stichprobe:", out["abdeckung_der_stichprobe"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
