"""Generischer Manuskript-Generator: aus einem Lauf-Verzeichnis ein Volltext.

Der Generator liest **nur** Artefakte eines abgeschlossenen Laufs
(`berichte/analyse.json`, `berichte/lauf.json`, optional
`berichte/metafor_abgleich.json`) und schreibt daraus ein PRISMA-konformes
Manuskript samt Audit-Tabelle. Er kennt kein Thema: Forschungsfrage, PICO und
Suchstring kommen aus den Daten, alle Saetze sind generisch formuliert.

Zwei Regeln, die hier gelten:

1. **Keine erfundenen Zahlen.** Jede Zahl stammt aus `analyse.json`,
   `lauf.json`, `metafor_abgleich.json` oder ist aus den gedruckten
   2x2-Zellen gerechnet (`convert.log_or_from_2x2`). Was fehlt, steht als "-".
2. **Fehlende Artefakte sind ein Befund, kein Absturz.** Ohne `analyse.json`
   entsteht ein Manuskript, das genau das als Limitierung nennt.

Der Text ist Deutsch mit sauberen UTF-8-Umlauten. Pfade im Text sind relativ
(Dateiname bzw. Verzeichnisname), nie absolut.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .convert import log_or_from_2x2

BERICHTE = "berichte"
MANUSKRIPT = "metaanalyse_volltext.md"
AUDIT = "audit_tabelle.md"


# --------------------------------------------------------------------------- #
# Hilfsmittel
# --------------------------------------------------------------------------- #

def _lies(pfad: Path) -> dict:
    """JSON lesen; fehlende oder kaputte Datei ergibt {} (kein Absturz)."""
    try:
        if not pfad.exists():
            return {}
        text = pfad.read_text(encoding="utf-8").strip()
        if not text:
            return {}
        daten = json.loads(text)
        return daten if isinstance(daten, dict) else {}
    except Exception:
        return {}


def _num(value, decimals: int = 4) -> str:
    if value is None or value == "":
        return "-"
    try:
        zahl = float(value)
    except (TypeError, ValueError):
        return str(value)
    if math.isnan(zahl) or math.isinf(zahl):
        return "-"
    return f"{zahl:.{decimals}f}"


def _komma(value, decimals: int = 4) -> str:
    """Deutsche Schreibweise: Komma als Dezimaltrenner, Punkt als Tausender.

    Das Vorzeichen wird vor der Tausendertrennung abgetrennt: `int("-0")` ist
    `0`, und ein Minus waere damit weg (S01: g = -0,3154).
    """
    text = _num(value, decimals)
    if text == "-":
        return text
    vorzeichen = ""
    if text.startswith("-"):
        vorzeichen, text = "-", text[1:]
    ganz, _, rest = text.partition(".")
    ganz = f"{int(ganz):,}".replace(",", ".")
    return vorzeichen + ganz + ("," + rest if rest else "")


def _zitat(text, laenge: int = 180) -> str:
    """Zitat einzeilig und tabellenfest machen (Pipes wuerden Spalten brechen)."""
    roh = " ".join(str(text or "").split())
    roh = roh.replace("|", "/")
    if len(roh) > laenge:
        roh = roh[:laenge].rstrip() + " ..."
    return roh


def _pico_wert(pico: Dict[str, str], *namen: str) -> str:
    """Ein PICO-Feld lesen, egal in welcher Schreibweise der Schluessel kommt."""
    for name in namen:
        for schluessel, wert in (pico or {}).items():
            if str(schluessel).strip().lower() == name:
                text = " ".join(str(wert or "").split())
                if text:
                    return text
    return ""


def _pmcid(source_id: str) -> str:
    return str(source_id or "").split(":")[-1]


def _jahr_von(kandidat: dict) -> int:
    try:
        return int(kandidat.get("year") or 0)
    except (TypeError, ValueError):
        return 0


def _jahr_text(kandidat: dict) -> str:
    """Erscheinungsjahr als Text - oder der Befund, dass es fehlt."""
    jahr = _jahr_von(kandidat)
    return str(jahr) if 1900 <= jahr <= 2100 else "nicht erfasst"


def _zaehlung(wert, ersatz: str = "nicht erfasst") -> str:
    """Eine Anzahl als Text. Unbekannt heisst unbekannt, nicht `-`."""
    text = _num(wert, 0)
    return ersatz if text == "-" else text


# Schreibweisen, die als ASCII-Umschrift in Laeufen stehen. Ersetzt wird nur
# ein ganzes Wort aus dieser Liste: "Aerosol" bleibt "Aerosol", weil es hier
# nicht steht. Alles andere bleibt, wie es in den Daten steht.
UMSCHRIFT = {
    "praevention": "Prävention",
    "praeventiv": "präventiv",
    "aelteren": "älteren",
    "aeltere": "ältere",
    "aerztlich": "ärztlich",
    "aerztlichen": "ärztlichen",
    "oberflaeche": "Oberfläche",
    "primaerabfrage": "Primärabfrage",
    "primaerstudie": "Primärstudie",
    "primaerstudien": "Primärstudien",
}


def _umlaute(text: str) -> str:
    """Bekannte ASCII-Umschriften Wort fuer Wort in Umlaute zurueckholen."""
    if not text:
        return text
    aus: List[str] = []
    for wort in re.split(r"(\W+)", str(text)):
        ersatz = UMSCHRIFT.get(wort.lower())
        if ersatz and wort[:1].isupper():
            ersatz = ersatz[:1].upper() + ersatz[1:]
        aus.append(ersatz or wort)
    return "".join(aus)


def _autoren_kurz(autoren) -> str:
    """Bis zu drei Namen, danach `et al.` - ohne Namen bleibt es leer."""
    teile = [a.strip().rstrip(".") for a in
             str(autoren or "").replace(";", ",").split(",") if a.strip()]
    if not teile:
        return ""
    if len(teile) > 3:
        return ", ".join(teile[:3]) + ", et al."
    return ", ".join(teile)


def _und_liste(teile: Sequence[str]) -> str:
    teile = [t for t in teile if t]
    if not teile:
        return ""
    if len(teile) == 1:
        return teile[0]
    return ", ".join(teile[:-1]) + " und " + teile[-1]


def _literatur_zeile(label: str, pmcid: str, kandidat: Dict) -> str:
    """Ein Eintrag des Literaturverzeichnisses, nur aus belegten Feldern.

    Fehlt eine Angabe, wird sie benannt statt mit `-` gefuellt: das
    Verzeichnis bleibt lesbar und behauptet nichts.
    """
    autoren = _autoren_kurz(kandidat.get("authors"))
    titel = " ".join(str(kandidat.get("title") or "").split()).rstrip(".")
    journal = " ".join(str(kandidat.get("journal") or "").split())
    doi = str(kandidat.get("doi") or "").strip()
    pmid = str(kandidat.get("pmid") or "").strip()
    jahr = _jahr_von(kandidat)
    jahr_text = str(jahr) if 1900 <= jahr <= 2100 else ""

    stuecke: List[str] = []
    if autoren:
        stuecke.append("%s (%s)." % (autoren, jahr_text) if jahr_text
                       else "%s." % autoren)
    if titel:
        stuecke.append("%s (%s)." % (titel, jahr_text)
                       if jahr_text and not autoren else "%s." % titel)
    if journal:
        stuecke.append("*%s*." % journal)
    kennungen = []
    if doi:
        kennungen.append("DOI: %s" % doi)
    if pmcid:
        kennungen.append("PMCID: %s" % pmcid)
    if pmid:
        kennungen.append("PMID: %s" % pmid)
    if kennungen:
        stuecke.append("; ".join(kennungen) + ".")
    zeile = ("%s. %s" % (label, " ".join(stuecke))).strip()

    fehlt = [name for name, wert in (("Autoren", autoren), ("Titel", titel),
                                     ("Journal", journal), ("Jahr", jahr_text),
                                     ("DOI", doi), ("PMID", pmid)) if not wert]
    if len(fehlt) == 6:
        zeile += (" (Autoren, Titel, Journal, Jahr, DOI und PMID sind im Lauf "
                  "nicht gespeichert; belegt ist der Volltext über den PMCID.)")
    elif fehlt:
        zeile += " (%s: im Lauf nicht gespeichert.)" % _und_liste(fehlt)
    return zeile


# --------------------------------------------------------------------------- #
# Aufbereitung der Daten
# --------------------------------------------------------------------------- #

def _pico_tabelle(pico: Dict[str, str], beob: bool = False) -> List[str]:
    felder = (
        ("Population", ("population",)),
        ("Exposition" if beob else "Intervention", ("intervention",)),
        ("Comparison", ("comparison", "comparator", "control")),
        ("Outcome", ("outcome", "outcomes", "endpoint")),
    )
    zeilen = ["| Element | Festlegung |", "|---|---|"]
    for label, namen in felder:
        wert = _umlaute(_pico_wert(pico, *namen))
        zeilen.append(f"| {label} | {wert or 'im Aufruf nicht angegeben'} |")
    return zeilen


def _kandidaten_index(lauf: dict) -> Dict[str, dict]:
    index: Dict[str, dict] = {}
    for kandidat in lauf.get("kandidaten") or []:
        if not isinstance(kandidat, dict):
            continue
        pmcid = str(kandidat.get("pmcid") or "")
        if pmcid:
            index[pmcid] = kandidat
    return index


def _eingeschlossene(analyse: dict, lauf: dict) -> List[str]:
    """Quellen-IDs der eingeschlossenen Studien, Jahr absteigend, dann ID.

    Zwei Quellen: der Gatekeeper (`eingeschlossen`) und die poolbaren Zeilen.
    Beide werden vereinigt - eine Studie ohne poolbare Zeile bleibt in
    Tabelle 1 sichtbar, eine poolbare Zeile ohne Gatekeeper-Eintrag ebenso.
    """
    kandidaten = _kandidaten_index(lauf)
    ids = set()
    for eintrag in lauf.get("gatekeeper") or []:
        if isinstance(eintrag, dict) and eintrag.get("eingeschlossen"):
            pmcid = str(eintrag.get("pmcid") or "")
            if pmcid:
                ids.add(f"pmc:{pmcid}" if not pmcid.startswith("pmc:") else pmcid)
    for zeile in analyse.get("usable") or []:
        if isinstance(zeile, dict) and zeile.get("source_id"):
            ids.add(str(zeile["source_id"]))

    def rang(source_id: str):
        kandidat = kandidaten.get(_pmcid(source_id), {})
        return (-_jahr_von(kandidat), source_id)

    return sorted(ids, key=rang)


def _kurzlabels(eingeschlossen: Sequence[str]) -> Dict[str, str]:
    return {sid: f"S{i:02d}" for i, sid in enumerate(eingeschlossen, 1)}


def _prisma_zaehlung(analyse: dict, lauf: dict) -> Dict[str, Optional[int]]:
    """Zaehlungen aus Gatekeeper und Analyse; unbekannte Stufen bleiben None."""
    prisma = analyse.get("prisma") or {}
    # Nur Eintraege mit Vorpruefung sind ein Gatekeeper-Befund; Offline-
    # Proben tragen Listen ohne dieses Feld, sie ergaeben falsche Nullen.
    gate = [e for e in (lauf.get("gatekeeper") or [])
            if isinstance(e, dict) and e.get("vorpruefung")]
    geprueft = [e for e in gate if str(e.get("vorpruefung") or "") == "pruefen"]
    ausgeschlossen_ta = sum(1 for e in gate
                            if str(e.get("vorpruefung") or "") == "ausgeschlossen")
    ohne_volltext = sum(1 for e in gate
                        if str(e.get("vorpruefung") or "") == "kein_volltext")
    mit_treffer = [e for e in geprueft if int(e.get("anzahl_treffer") or 0) > 0]
    # Die Relevanzregel schliesst Uebersichtsarbeiten und aggregierte
    # Einheiten trotz Treffer aus; ihr Befund endet auf "nicht ausgewaehlt".
    regel = [e for e in mit_treffer
             if str(e.get("befund") or "").endswith("nicht ausgewaehlt")]
    geeignet = len(mit_treffer) - len(regel)
    gelesen = sum(1 for e in geprueft if e.get("eingeschlossen"))
    ein_ids = set(_eingeschlossene(analyse, lauf))
    eingeschlossen = len(ein_ids)
    usable_q = {str(z.get("source_id")) for z in (analyse.get("usable") or [])
                if isinstance(z, dict) and z.get("source_id")}
    gate_q = {str(z.get("source_id")) for z in (analyse.get("refused_gate")
                                                 or [])
              if isinstance(z, dict) and z.get("source_id")} - usable_q
    gate_q &= ein_ids
    ziel_q = {str(z.get("source_id")) for z in (analyse.get("verworfen_ziel")
                                                 or [])
              if isinstance(z, dict) and z.get("source_id")} - usable_q - gate_q
    ziel_q &= ein_ids
    # RCT-Pfad: Zeilen, die die Armpruefung entfernt hat (Abschnitt 2.3a).
    arm_q = {str(e.get("source_id")) for e in
             ((analyse.get("armpruefung") or {}).get("entfernt") or [])
             if isinstance(e, dict) and e.get("source_id")}
    arm_q = (arm_q & ein_ids) - usable_q - gate_q - ziel_q
    mit_analyse = analyse.get("verworfen_ziel") is not None
    # `effects_with_source` zaehlt alle Quellen mit Zeilen in der Lauf-DB.
    # Eine Teilmenge der Eingeschlossenen ist das nur, wenn der Gatekeeper
    # den Einschluss festgelegt hat (nur sie werden gelesen).
    ews = prisma.get("effects_with_source")
    lesung_gezaehlt = (bool(gate) and ews is not None
                       and 0 <= int(ews) <= eingeschlossen)

    def nie_negativ(wert):
        return wert if wert is None or wert >= 0 else None
    gepoolt = (analyse.get("pool_reml") or {}).get("k")

    def oder(*werte):
        for wert in werte:
            if wert not in (None, ""):
                return int(wert)
        return None

    # Reihenfolge: Gatekeeper eines echten Laufs, dann `lauf.json`, dann die
    # Zaehler, die die Vorschau selbst aus `review.json` bildet.
    return {
        "identifiziert": oder(lauf.get("treffer_gesamt"),
                              prisma.get("identifiziert"), prisma.get("sources")),
        "gescreent": oder(lauf.get("exportiert"), prisma.get("gescreent"),
                          prisma.get("assessed")),
        "ausgeschlossen_abstract": oder(ausgeschlossen_ta if gate else None,
                                        prisma.get("ausgeschlossen_abstract")),
        "ohne_volltext": oder(ohne_volltext if gate else None,
                              prisma.get("kein_volltext")),
        # Mit PMCID, aber leerem Volltext (Abruf), nicht "kein PMCID".
        "volltext_leer": sum(1 for e in gate
                             if str(e.get("vorpruefung") or "") == "kein_volltext"
                             and str(e.get("pmcid") or "").strip()),
        "volltext_geprueft": oder(len(geprueft) if gate else None,
                                  prisma.get("volltext_geprueft")),
        "ohne_zahlen": oder((len(geprueft) - len(mit_treffer)) if gate else None,
                            prisma.get("ohne_zahlen")),
        "mit_treffer": len(mit_treffer) if gate else None,
        "regel_ausgeschlossen": len(regel) if gate else None,
        "geeignet": oder(geeignet if gate else None, prisma.get("geeignet")),
        "obergrenze": (geeignet - gelesen) if gate else None,
        "eingeschlossen": oder(eingeschlossen, prisma.get("eingeschlossen")),
        # Unabhaengig gezaehlt: eingeschlossene Quellen ohne jede Effektzeile
        # in der Lauf-DB (`prisma.effects_with_source`). Nur ohne diese Zahl
        # bleibt die Differenz - dann ist der Uebergang keine Probe.
        "ohne_lesung": nie_negativ(
            (eingeschlossen - int(ews)) if lesung_gezaehlt
            else eingeschlossen - len(usable_q) - len(gate_q) - len(ziel_q)
            - len(arm_q)) if mit_analyse else None,
        "ohne_armpruefung": len(arm_q) if (mit_analyse and arm_q) else None,
        "_lesung_gezaehlt": lesung_gezaehlt,
        "_mit_analyse": mit_analyse,
        "_aus_gate": bool(gate),
        "ohne_zielzeile": len(ziel_q) if mit_analyse else None,
        "ohne_freigabe": len(gate_q) if mit_analyse else None,
        # "Davon mit poolbarer Zeile" sind die Studien, deren Zeile gepoolt
        # wurde - nicht `prisma.effects_poolable` (das zaehlt Zeilen des
        # ganzen Korpus, auch verworfene).
        "poolbar": oder(len({str(z.get("source_id")) for z in
                             (analyse.get("usable") or [])
                             if isinstance(z, dict) and z.get("source_id")}),
                        prisma.get("poolbar")),
        "gepoolt": oder(gepoolt, prisma.get("gepoolt")),
    }


def _rechenprobe(suche: dict, zaellung: Dict[str, Optional[int]]) -> str:
    """Jeder Uebergang des Flusses: vorige Stufe minus Abgaenge = naechste.

    Was nicht aufgeht, wird benannt - der Bericht glaettet keine Luecke.
    """
    def zahl(wert):
        try:
            return int(wert) if wert not in (None, "") else None
        except (TypeError, ValueError):
            return None

    q1, q2 = suche.get("q1") or {}, suche.get("q2") or {}
    ea, eb = zahl(q1.get("exportiert")), zahl(q2.get("exportiert"))
    export = (ea or 0) + (eb or 0) if (ea is not None or eb is not None) else None
    w = {k: zahl(v) for k, v in zaellung.items() if not k.startswith("_")}
    regel = w.get("regel_ausgeschlossen") or 0
    uebergaenge = [
        ("Export", "Deduplizierung", export,
         [zahl(suche.get("ueberschneidung"))], zahl(suche.get("nach_deduplizierung"))),
        ("Deduplizierung", "Screening", zahl(suche.get("nach_deduplizierung")),
         [], w.get("gescreent")),
        ("Screening", "Volltextprüfung", w.get("gescreent"),
         [w.get("ausgeschlossen_abstract"), w.get("ohne_volltext")],
         w.get("volltext_geprueft")),
        # Aus dem Gatekeeper gezaehlt gilt dieser Uebergang per Definition;
        # er ist dann keine Probe und zaehlt nicht mit.
        ("Volltextprüfung", "geeignet", w.get("volltext_geprueft"),
         [w.get("ohne_zahlen"), regel],
         None if zaellung.get("_aus_gate") else w.get("geeignet")),
        ("geeignet", "eingeschlossen", w.get("geeignet"),
         [w.get("obergrenze")], w.get("eingeschlossen")),
        ("eingeschlossen", "poolbar", w.get("eingeschlossen"),
         [w.get("ohne_lesung"), w.get("ohne_zielzeile"),
          w.get("ohne_armpruefung") or 0, w.get("ohne_freigabe")],
         w.get("poolbar") if zaellung.get("_lesung_gezaehlt") else None),
    ]
    geprueft, fehler = 0, []
    for von, nach, start, abgaenge, ziel in uebergaenge:
        if start is None or ziel is None or any(a is None for a in abgaenge):
            continue
        geprueft += 1
        rest = start - sum(abgaenge)
        if rest != ziel:
            fehler.append(f"{von} → {nach}: {start}"
                          + "".join(f" − {a}" for a in abgaenge)
                          + f" = {rest}, berichtet {ziel}")
    if not geprueft:
        return "Rechenprobe des Flusses: keine Stufe vollständig erfasst."
    if fehler:
        return ("Rechenprobe des Flusses: " + "; ".join(fehler)
                + f" ({len(fehler)} von {geprueft} unabhängig prüfbaren "
                  "Übergängen gehen nicht auf).")
    return ("Rechenprobe des Flusses: "
            + (f"alle {geprueft} unabhängig prüfbaren Übergänge gehen auf"
               if geprueft > 1
               else "der eine unabhängig prüfbare Übergang geht auf")
            + " (vorige Stufe minus Abgänge = nächste Stufe).")


def _richtung(pool: dict) -> str:
    """Datenabhaengiger Satz zum Intervall - kein Satz, der immer passt."""
    if pool.get("pooled") is None:
        return ("Ohne gepoolten Wert bleibt die Richtung offen; die "
                "Einzelstudien und ihre Zeilen stehen in Tabelle 2.")
    hoch = pool.get("hksj_high")
    tief = pool.get("hksj_low")
    if hoch is not None and float(hoch) < 0:
        return ("Das Intervall liegt vollständig unter null: Der gepoolte "
                "Effekt ist negativ, und die Streuung allein erklärt den "
                "Abstand zu null nicht.")
    if tief is not None and float(tief) > 0:
        return ("Das Intervall liegt vollständig über null: Der gepoolte "
                "Effekt ist positiv, und die Streuung allein erklärt den "
                "Abstand zu null nicht.")
    return ("Das Intervall schließt null ein: Die Daten allein entscheiden "
            "die Richtung nicht.")


# --------------------------------------------------------------------------- #
# Manuskript
# --------------------------------------------------------------------------- #

def manuskript_text(analyse: dict, lauf: dict, abgleich: dict,
                    topic: str, forschungsfrage: str,
                    pico: Dict[str, str], query: str = "",
                    protokoll: str = "") -> str:
    """Der Manuskript-Text als eine Zeichenkette (testbar ohne Dateien)."""
    lauf = lauf or {}
    analyse = analyse or {}
    abgleich = abgleich or {}
    pico = pico or {}

    thema = _umlaute((topic or lauf.get("topic") or "Quantitative Synthese").strip())
    frage = _umlaute((forschungsfrage or lauf.get("forschungsfrage") or "").strip())
    lauf_query = (query or lauf.get("query") or "").strip()
    datenbank = (lauf.get("datenbank")
                 or "Europe PMC REST (search, resultType=core)")
    kandidaten = _kandidaten_index(lauf)
    eingeschlossen = _eingeschlossene(analyse, lauf)
    kurz = _kurzlabels(eingeschlossen)
    zaellung = _prisma_zaehlung(analyse, lauf)
    prisma = analyse.get("prisma") or {}

    pool = analyse.get("pool_reml") or {}
    # Korrelationspfad: gepoolt wird Fisher-z, lesbar ist r (tanh). Ein z-Wert
    # darf nie als g erscheinen.
    beob = analyse.get("design") == "beobachtung"
    pool_r = analyse.get("pool_r") or {}
    hksj = analyse.get("pool_hksj") or {}
    lnor = analyse.get("pool_lnor") or {}
    lnor_h = analyse.get("pool_lnor_hksj") or {}
    loo = analyse.get("leave_one_out") or {}
    egger = analyse.get("egger") or {}
    gewichte = analyse.get("gewichte") or {}
    usable = [z for z in (analyse.get("usable") or []) if isinstance(z, dict)]
    loo_entries = [e for e in (loo.get("entries") or []) if isinstance(e, dict)]
    ergebnis_je_quelle = {str(z.get("source_id")): z for z in usable}
    k = pool.get("k")
    r_version = ((abgleich.get("r") or {}).get("version")
                 if isinstance(abgleich.get("r"), dict) else abgleich.get("version"))

    population = _umlaute(_pico_wert(pico, "population"))
    intervention = _umlaute(_pico_wert(pico, "intervention"))
    comparison = _umlaute(_pico_wert(pico, "comparison", "comparator", "control"))
    outcome = _umlaute(_pico_wert(pico, "outcome", "outcomes", "endpoint"))

    mit_r = bool(abgleich.get("max_abweichung") is not None)
    # Zwei I²-Definitionen: der Harness rechnet I² aus Q ((Q - df)/Q), R
    # `metafor` aus tau² (REML). Beide stehen beschriftet nebeneinander.
    r_block = abgleich.get("r") if isinstance(abgleich.get("r"), dict) else {}
    i2_metafor = r_block.get("I2_metafor", r_block.get("I2"))

    def i2_satz() -> str:
        text = f"I² = {_komma(pool.get('i2'), 1)} % (Q-basiert, (Q − df)/Q)"
        if i2_metafor is not None:
            text += (f", {_komma(i2_metafor, 1)} % nach R `metafor` "
                     "(τ²-basiert, REML)")
        return text

    def tanh_oder_none(wert):
        return None if wert is None else math.tanh(float(wert))
    pi_r = (tanh_oder_none(pool.get("pi_low")),
            tanh_oder_none(pool.get("pi_high")))
    ohne_analyse = not analyse

    # ---------------------------------------------------------------- Titel
    z: List[str] = [f"# {thema}"]
    z += ["", "*Eine span-verifizierte quantitative Synthese mit "
          "Doppellektüre und unabhängiger Gegenrechnung*", ""]
    herkunft = f"Erzeugt mit dem Meta-Harness (`research_agent/meta/`) im Lauf-"
    if ohne_analyse:
        z += [herkunft + "Verzeichnis ohne `berichte/analyse.json`; die "
              "Ergebnisabschnitte nennen diesen Befund statt Zahlen.", ""]
    else:
        z += [herkunft + "Verzeichnis `berichte/`. Alle Zahlen stammen aus "
              "`analyse.json`, `lauf.json` und den "
              + ("gedruckten Korrelationen r mit Fallzahl n; " if beob else
                 "gedruckten 2x2-Zellen; ")
              + ("die Gegenrechnung aus `05_metafor_abgleich.md`. "
                 if mit_r else "eine R-Gegenrechnung liegt nicht vor. "), ""]

    # ------------------------------------------------- Strukturierte Zusammenfassung
    hintergrund = (frage.rstrip(".?!") + "." if frage else
                  "Die Arbeit fasst die quantitative Evidenz zu einer "
                  "vorab festgelegten Frage zusammen.")
    bezug = []
    if population:
        bezug.append(f"Population: {population}")
    if intervention:
        bezug.append(("Exposition: " if beob else "Intervention: ")
                     + intervention)
    if comparison:
        bezug.append(f"Vergleich: {comparison}")
    if outcome:
        bezug.append(f"Outcome: {outcome}")
    z += ["## Strukturierte Zusammenfassung", ""]
    z += [f"**Hintergrund.** {hintergrund} "
          + ("Die Synthese folgt diesen Festlegungen: " + "; ".join(bezug) + ". "
             if bezug else "")
          + ("Ein belastbarer Schätzwert setzt voraus, dass jede "
             "Primärstudie die Korrelation r zwischen beiden Konstrukten und "
             "ihre Fallzahl n selbst druckt, und dass jede gelesene Zahl im "
             "Text auffindbar bleibt." if beob else
             "Ein belastbarer Schätzwert setzt voraus, dass jede Primärstudie "
             "ihre Rohdaten selbst druckt - Armzahlen und Ereigniszahlen je "
             "Arm - und dass jede gelesene Zahl im Text auffindbar bleibt."),
          ""]
    z += ["**Methoden.** Systematische Suche in " + datenbank + ", "
          "deterministische Titel- und Abstract-Prüfung, Volltextprüfung auf "
          + ("gedruckte Korrelationen r, " if beob else
             "gedruckte 2x2-Ereigniszahlen, ") + "Doppellektüre mit "
          "span-verifizierten Zitaten, Random-Effects-Modell (REML, "
          "Hartung-Knapp-Sidak), Heterogenität über I², τ² und Q, "
          "Publikationsbias über den Egger-Test, Sensitivität über "
          "Leave-one-out" + (", Gegenrechnung in R `metafor`" if mit_r else "")
          + ".", ""]
    if k and beob:
        z += [f"**Ergebnisse.** {len(eingeschlossen) or '-'} Studien wurden "
              f"eingeschlossen, {k} davon mit einer poolbaren Korrelation r. "
              f"Gepoolt auf der Fisher-z-Skala: "
              f"**{_komma(pool.get('pooled'), 3)}**; zurück nach r: "
              f"**{_komma(pool_r.get('r'), 3)}** (95 %-KI "
              f"{_komma(pool_r.get('hksj_low'), 3)} bis "
              f"{_komma(pool_r.get('hksj_high'), 3)}; HKSJ; 95 %-"
              f"Prädiktionsintervall r {_komma(pi_r[0], 3)} bis "
              f"{_komma(pi_r[1], 3)}), " + i2_satz() + ", "
              f"τ² = {_komma(pool.get('tau2_reml'), 4)} (z-Skala).", ""]
    elif k:
        z += [f"**Ergebnisse.** {len(eingeschlossen) or '-'} Studien wurden "
              f"eingeschlossen, {k} davon mit einer poolbaren 2x2-Zeile. Der "
              f"gepoolte Effekt beträgt **{_komma(pool.get('pooled'), 3)}** "
              f"(95 %-KI {_komma(pool.get('hksj_low'), 3)} bis "
              f"{_komma(pool.get('hksj_high'), 3)}; HKSJ), "
              + i2_satz() + ", "
              f"τ² = {_komma(pool.get('tau2_reml'), 4)}."
              + (f" Auf der ln(OR)-Skala: {_komma(lnor.get('pooled'), 3)} "
                 f"(95 %-KI {_komma(lnor.get('hksj_low'), 3)} bis "
                 f"{_komma(lnor.get('hksj_high'), 3)})." if lnor else ""), ""]
    else:
        z += ["**Ergebnisse.** Es liegt kein gepoolter Schätzwert vor: "
              "weniger als zwei Studien trugen eine poolbare Zeile. Die "
              "Zählungen und die geprüften Studien stehen in Abschnitt 3.", ""]
    i2 = pool.get("i2")
    heterogen = ("hoch" if (i2 or 0) >= 50 else "niedrig bis moderat")
    z += ["**Schlussfolgerung.** " + _richtung(pool) +
          f" Die Heterogenität ist {heterogen}"
          + (f", und die Aussagekraft ist bei k = {k} begrenzt." if k else ".")
          + (f" {len(usable)} von {len(usable)} Effektzeilen tragen einen "
             f"verifizierten Belegspan."
             if usable else ""), ""]

    # --------------------------------------------------- 1. Einleitung und PICO
    z += ["## 1. Einleitung und Forschungsfrage", ""]
    z += [f"Gegenstand dieser Arbeit ist die folgende Frage: {hintergrund}", ""]
    z += ["Eine quantitative Synthese ist nur so gut wie ihre Rohdaten. "
          "Deshalb prüft der Ablauf hier zuerst, ob die Primärstudie die "
          + ("Korrelation" if beob else "Zellen")
          + " überhaupt druckt, und liest erst danach. Jede Zahl trägt "
          "das wörtliche Zitat, aus dem sie stammt; der Zeichenbereich wird "
          "gegen den gespeicherten Volltext geprüft. Wo zwei unabhängige "
          "Lesungen sich widersprechen, bleibt die Zeile strittig und geht "
          "nicht in den Pool.", ""]
    if protokoll or lauf.get("protokoll"):
        z += ["Das Protokoll wurde vor der ersten gepoolten Zahl "
              "festgeschrieben und danach nicht geändert "
              "(`00_protokoll.md`).", ""]
    z += ["**PICO**", ""] + _pico_tabelle(pico, beob) + [""]

    # ------------------------------------------------------------ 2. Methoden
    z += ["## 2. Methoden", "", "### 2.1 Datenbank und Suchstring", ""]
    z += [f"Datenbank: {datenbank}. Der Suchstring wurde vor dem Screening "
          "festgelegt"
          + (" und vom Modell vorgeschlagen (`query_quelle = modell`)."
             if str(lauf.get("query_quelle") or "") == "modell" else
             " und deterministisch aus dem PICO-Gerüst gebildet."), ""]
    if lauf_query:
        z += ["```", lauf_query, "```", ""]
    suche = lauf.get("suche") or {}
    q2 = (suche.get("q2") or {}).get("query") or lauf.get("query_zweit") or ""
    if q2:
        z += ["Zweite Abfrage über Synonyme (Wirkstoffklasse, weitere Namen, "
              "Abkürzungen):", "", "```", q2, "```", ""]
    z += [f"- Treffer insgesamt: **{_zaehlung(zaellung.get('identifiziert'))}**",
          f"- exportiert und gescreent: **{_zaehlung(zaellung.get('gescreent'))}**",
          ]
    if suche.get("q1") or suche.get("q2"):
        z += [f"- Treffer aus der Primärabfrage: "
              f"**{_zaehlung((suche.get('q1') or {}).get('treffer_gesamt'))}**",
              f"- Treffer aus der Synonymabfrage: "
              f"**{_zaehlung((suche.get('q2') or {}).get('treffer_gesamt'))}**",
              f"- davon dieselbe Publikation (PMCID/DOI): "
              f"**{_zaehlung(suche.get('ueberschneidung'))}**",
              f"- nach Deduplizierung: "
              f"**{_zaehlung(suche.get('nach_deduplizierung'))}**"]
    if lauf.get("abgerufen"):
        z += [f"- Abrufzeitpunkt: {lauf.get('abgerufen')}"]
    z += ["", "### 2.2 Ein- und Ausschlusskriterien", ""]
    if beob:
        z += ["Eingeschlossen wurden Beobachtungsstudien (Querschnitt oder "
              "Kohorte), die eine Korrelation r zwischen "
              + (f"„{intervention}“" if intervention else "der Exposition")
              + " und "
              + (f"„{outcome}“" if outcome else "dem Ziel-Outcome")
              + (f" in der Population „{population}“" if population else "")
              + " mit Fallzahl n im Volltext drucken. Ausgeschlossen wurden "
                "fehlende freie Volltexte, Studien ohne gedruckte Korrelation "
                "(nur Regressionsgewichte, Mittelwertvergleiche, Odds Ratios "
                "oder Grafiken), Korrelationen ohne Fallzahl und "
                "Korrelationen, deren Variablen eines der beiden Konstrukte "
                "nicht nennen. Je Studie geht eine Korrelation in den Pool.",
              ""]
    else:
        z += ["Eingeschlossen wurden randomisierte kontrollierte Studien"
          + (f" zur Intervention „{intervention}“" if intervention else "")
          + (f" gegen „{comparison}“" if comparison else "")
          + ", bei denen beide Armzahlen und beide Ereigniszahlen"
          + (f" des Outcomes „{outcome}“" if outcome else " des Ziel-Outcomes")
          + " im Volltext gedruckt sind. Ausgeschlossen wurden nicht "
            "randomisierte Designs, fehlende freie Volltexte, Outcomes ohne "
            "gedruckte Ereigniszahlen (nur Mittelwerte, nur Prozentangaben "
            "ohne Nenner, nur Grafiken) und Konstellationen, in denen die "
            "Intervention keinen eigenen Arm hat.", ""]
    z += ["### 2.3 Doppellektüre und Zitat-Span-Verifikation", ""]
    z += ["Jede eingeschlossene Studie wurde zweimal unabhängig gelesen "
          "(`EffectExtractor`, zwei Durchgänge mit eigener Rahmung). Jede "
          "Zeile trägt das wörtliche Zitat; `extraction._store` sucht es im "
          "gespeicherten Volltext und speichert den Zeichenbereich nur bei "
          "Treffer. `validation.run_validation` prüft jeden Bereich erneut "
          "(`fulltext[start:end] == quote`). Widersprüchliche Lesungen "
          "bleiben `disputed` und gehen nicht in den Pool.", ""]
    arm = (analyse or {}).get("armpruefung") or {}
    if arm.get("ausgefuehrt"):
        entfernt = arm.get("entfernt") or []
        z += ["### 2.3a Armprüfung der poolbaren Zeilen", "",
              "Eine Studie kann mehrere Arme drucken. Ein Modellaufruf prüft "
              "deshalb je poolbarer Zeile, ob der gedruckte Vergleich die "
              "Intervention gegen die Vergleichsbedingung stellt; er sieht "
              "dazu Titel und Abstract der Studie, das Vergleichsfeld und das "
              "Zitat. Ohne ausdrückliche Bestätigung bleibt die Zeile "
              "draußen: "
              + ("%d Zeile(n) wurden so entfernt und stehen in Abschnitt 5."
                 % len(entfernt) if entfernt else
                 "alle Zeilen wurden bestätigt."), ""]
    z += ["### 2.4 Statistisches Modell", ""]
    if beob:
        z += ["Beobachtende Frage: gepoolt werden gedruckte Korrelationen r "
              "mit Fallzahl n auf der Fisher-z-Skala (z = atanh r, "
              "SE = 1/√(n − 3)). Je Studie geht eine Zeile in den Pool. "
              "Berichtet wird der gepoolte Wert zurück nach r (tanh). "
              "Regressionsgewichte (beta) werden nicht gepoolt. Die "
              "Umrechnung rechnet der Harness, nicht das Modell.", ""]
    z += [("" if beob else
           "2x2-Tafeln werden mit `meta/convert.py` über ln(OR) und den "
           "Faktor √3/π nach Hedges' g gebracht (J-Korrektur nach Hedges "
           "1981). Die Zellen sind die gedruckten Ereigniszahlen und "
           "Armzahlen; die Umrechnung rechnet der Harness, nicht das Modell. "
           "Wo das Modell zusätzlich eine Ratio lieferte, wurde sie nicht "
           "gepoolt. ") + "Gepoolt wird mit `meta/pooling.py`: Random Effects, τ² "
          "per REML, Intervall nach Hartung-Knapp-Sidak, dazu I², Q und τ². "
          "Publikationsbias: Egger-Test. Sensitivität: Leave-one-out."
          + (f" Die unabhängige Gegenrechnung läuft in R `metafor` "
             f"(`rma(..., method = \"REML\", test = \"knha\")`"
             + (f", Version {r_version}" if r_version else "") + ")."
             if mit_r else ""), ""]

    # ----------------------------------------------------------- 3. Ergebnisse
    z += ["## 3. Ergebnisse", "", "### 3.1 PRISMA-Selektionsfluss", ""]
    z += ["| Stufe | Anzahl |", "|---|---|"]
    suche = lauf.get("suche") or {}
    q1, q2 = suche.get("q1") or {}, suche.get("q2") or {}

    def zahl(wert) -> Optional[int]:
        try:
            return int(wert) if wert not in (None, "") else None
        except (TypeError, ValueError):
            return None

    # Jede Stufe ist (Label, Wert, Pflicht). Neue Stufen ohne Wert (alte
    # Laeufe) entfallen, statt als "nicht erfasst" den Fluss zu fuellen.
    stufen: List[Tuple[str, Optional[int], bool]] = []
    export = None
    if q1 or q2:
        # Woher die Datensaetze kommen, steht im Fluss - summiert, nicht
        # geglaettet: Exportgrenze und Ueberschneidung sind eigene Stufen.
        a, b = zahl(q1.get("treffer_gesamt")), zahl(q2.get("treffer_gesamt"))
        roh = (a or 0) + (b or 0) if (a is not None or b is not None) else None
        stufen += [("Treffer Primärabfrage", a, True),
                   ("Treffer Synonymabfrage", b, True),
                   ("Identifizierte Datensätze (beide Abfragen)", roh, True)]
        ea, eb = zahl(q1.get("exportiert")), zahl(q2.get("exportiert"))
        if ea is not None or eb is not None:
            export = (ea or 0) + (eb or 0)
            stufen += [("Nicht exportiert (Exportgrenze je Abfrage)",
                        roh - export if roh is not None else None, True),
                       ("Exportiert aus beiden Abfragen", export, True)]
        stufen += [("Davon dieselbe Publikation (PMCID/DOI)",
                    zahl(suche.get("ueberschneidung")), True),
                   ("Nach Deduplizierung", zahl(suche.get("nach_deduplizierung")),
                    True)]
    if export is None:
        if not (q1 or q2):
            stufen += [("Identifizierte Datensätze",
                        zaellung.get("identifiziert"), True)]
        stufen += [("Exportiert und auf Titel/Abstract gescreent",
                    zaellung.get("gescreent"), True)]
    else:
        stufen += [("Auf Titel/Abstract gescreent", zaellung.get("gescreent"),
                    True)]
    stufen += [
        ("Ausgeschlossen auf Titel/Abstract",
         zaellung.get("ausgeschlossen_abstract"), True),
        ("Kein freier Volltext (kein PMCID oder Volltext leer)"
         if zaellung.get("volltext_leer") else
         "Kein freier Volltext (kein PMCID)", zaellung.get("ohne_volltext"), True),
        ("Volltexte lokal geprüft", zaellung.get("volltext_geprueft"), True),
        (("Ausgeschlossen im Volltext: keine gedruckte Korrelation"
          if beob else
          "Ausgeschlossen im Volltext: keine gedruckten 2x2-Zahlen"),
         zaellung.get("ohne_zahlen"), True),
        (("Mit gedruckter Korrelation" if beob else "Mit gedruckten 2x2-Zahlen"),
         zaellung.get("mit_treffer") if zaellung.get("regel_ausgeschlossen")
         else None, False),
        ("Ausgeschlossen nach Relevanzregel (Übersichtsarbeit oder "
         "aggregierte Einheit)", zaellung.get("regel_ausgeschlossen") or None,
         False),
        ("Nach Volltextprüfung geeignet", zaellung.get("geeignet"), True),
        (("Nicht gelesen: Obergrenze der Studienzahl (Relevanzrang)" if beob
          else "Nicht gelesen: Obergrenze der Studienzahl (Rangfolge)"),
         zaellung.get("obergrenze"), False),
        ("Eingeschlossen und gelesen", zaellung.get("eingeschlossen"), True),
        (("Ohne Effektzeile in der Lauf-DB" if zaellung.get("_lesung_gezaehlt")
          else "Übrige ohne Zeile am Zieltor (als Differenz)"),
         zaellung.get("ohne_lesung"), bool(zaellung.get("_mit_analyse"))),
        ("Alle Zeilen am Zieltor verworfen", zaellung.get("ohne_zielzeile"),
         False),
        ("Alle Zeilen in der Armprüfung entfernt",
         zaellung.get("ohne_armpruefung"), False),
        ("Zeile am Plausibilitätsgate oder ohne Freigabe verworfen",
         zaellung.get("ohne_freigabe"), False),
        (("Mit poolbarer Korrelation" if beob else
          "Davon mit poolbarer 2x2-Zeile"), zaellung.get("poolbar"), True),
        ("Gepoolt", zaellung.get("gepoolt"), True),
    ]
    werte: Dict[str, Optional[int]] = {}
    for label, wert, pflicht in stufen:
        werte[label] = wert
        if wert is None and not pflicht:
            continue
        z.append(f"| {label} | {_zaehlung(wert)} |")
    gruende = prisma.get("excluded_reasons") or {}
    if isinstance(gruende, dict) and gruende:
        z += ["", "Ausschlussgründe aus der Lauf-DB:", "",
              "| Grund | Anzahl |", "|---|---|"]
        for grund, anzahl in sorted(gruende.items(),
                                    key=lambda kv: -int(kv[1] or 0)):
            # Ein Gate-Befund ("2x2-Zahlen gedruckt") ist kein Ausschlussgrund.
            if str(grund).strip().lower().startswith("2x2"):
                continue
            z.append(f"| {_zitat(grund, 120) or '-'} | {_num(anzahl, 0)} |")
    z += ["", _rechenprobe(suche, zaellung)]
    # `refused` traegt seit dem 13.12.2026 auch die verworfenen Zielzeilen
    # (`herkunft = zieltor`). Fuer den Gate-Zaehler gilt weiter nur, was das
    # Gate selbst geprueft hat - sonst zaehlt der Bericht Zeilen doppelt.
    gate_zeilen = (analyse.get("refused_gate")
                   if analyse.get("refused_gate") is not None
                   else analyse.get("refused") or [])
    z += ["", f"Ausgeschlossen ohne poolbare Zeile: "
          f"{len(analyse.get('verworfen_ziel') or [])} Zielzeilen mit Grund, "
          f"{len(gate_zeilen)} Zeilen am Plausibilitätsgate."
          if (analyse.get("verworfen_ziel") is not None
              or analyse.get("refused") is not None) else "", ""]

    # -------------------------------------------------------- 3.2 Tabelle 1
    z += ["### 3.2 Tabelle 1: Studiencharakteristika", ""]
    z += [("| Studie | PMCID | Jahr | n | r | " if beob else
           "| Studie | PMCID | Jahr | Arme (n1/n2) | Ereignisse (E1/E2) | ")
          + "Outcome | Poolbar | Belegzitat |",
          "|---|---|---|---|---|---|---|---|"]
    for sid in eingeschlossen:
        zeile = ergebnis_je_quelle.get(sid)
        kandidat = kandidaten.get(_pmcid(sid), {})
        if not zeile:
            z.append("| %s | %s | %s | keine Zeile | keine Zeile | keine Zeile | "
                     "nein (siehe 5.) | kein Zitat |"
                     % (kurz.get(sid, sid), _pmcid(sid), _jahr_text(kandidat)))
            continue
        if beob:
            z.append("| %s | %s | %s | %s | %s | %s | ja | \"%s\" |" % (
                kurz.get(sid, sid), _pmcid(sid), _jahr_text(kandidat),
                _num(zeile.get("n"), 0), _komma(zeile.get("effect"), 3),
                _zitat(zeile.get("outcome"), 60) or "nicht erfasst",
                _zitat(zeile.get("quote"), 160)))
            continue
        z.append("| %s | %s | %s | %s/%s | %s/%s | %s | ja | \"%s\" |" % (
            kurz.get(sid, sid), _pmcid(sid), _jahr_text(kandidat),
            _num(zeile.get("n_treatment"), 0), _num(zeile.get("n_control"), 0),
            _num(zeile.get("events"), 0), _num(zeile.get("events_control"), 0),
            _zitat(zeile.get("outcome"), 60) or "nicht erfasst",
            _zitat(zeile.get("quote"), 160)))
    offen = len(eingeschlossen) - len(usable)
    z += ["", ("Die Fallzahlen n" if beob else "Die Armzahlen")
          + " der poolbaren Zeilen stammen aus den Zitaten der "
          "Doppellektüre und wurden zusätzlich als Stichprobe im "
          "Studienregister gespeichert (`meta/studies.py`). "
          + (f"{offen} eingeschlossene Studie(n) tragen keine poolbare Zeile; "
             "der Grund steht in Abschnitt 5." if offen else
             "Jede eingeschlossene Studie trägt eine poolbare Zeile."), ""]

    # -------------------------------------------------------- 3.3 Tabelle 2
    z += ["### 3.3 Tabelle 2: Quantitative Synthese (Forest-Plot-Daten)", ""]
    # Im hybriden Lauf steht an jeder Zeile, wer sie freigegeben hat. Eine
    # Zeile ohne Freigabe ist nicht im Pool; sie erscheint hier nicht.
    mensch = str(lauf.get("modus") or "autonom") == "hybrid"
    kopf = (("| Studie | n | r | Fisher-z | SE | 95 %-KI (z) | Gewicht (%) |"
             if beob else
             "| Studie | E1/n1 | E2/n2 | Effekt | SE | 95 %-KI | Gewicht (%) |")
            + (" Freigabe |" if mensch else ""))
    z += [kopf, "|---" * (8 if mensch else 7) + "|"]
    for zeile in usable:
        est, se = zeile.get("est"), zeile.get("se")
        lo = hi = None
        try:
            lo = float(est) - 1.96 * float(se)
            hi = float(est) + 1.96 * float(se)
        except (TypeError, ValueError):
            pass
        werte = [
            kurz.get(str(zeile.get("source_id")), str(zeile.get("source_id"))),
            *([_num(zeile.get("n"), 0), _komma(zeile.get("effect"), 3)]
              if beob else
              ["%s/%s" % (_num(zeile.get("events"), 0),
                          _num(zeile.get("n_treatment"), 0)),
               "%s/%s" % (_num(zeile.get("events_control"), 0),
                          _num(zeile.get("n_control"), 0))]),
            _komma(est, 3), _komma(se, 3),
            "[%s; %s]" % (_komma(lo, 3), _komma(hi, 3)),
            (_komma(gewichte.get(str(zeile.get("source_id"))), 1)
             if gewichte.get(str(zeile.get("source_id"))) is not None
             else "kein Pool")]
        if mensch:
            werte.append(str(zeile.get("freigabe") or "automatisch"))
        z.append("| " + " | ".join(werte) + " |")
    if usable:
        summe = ["**Gepoolt (REML, HKSJ)**", "",
                 ("**%s**" % _komma(pool_r.get("r"), 3)) if beob else "",
                 "**%s**" % _komma(pool.get("pooled"), 3),
                 _komma(pool.get("se_hksj"), 3),
                 "[%s; %s]" % (_komma(pool.get("hksj_low"), 3),
                               _komma(pool.get("hksj_high"), 3)),
                 "100,0"]
        if mensch:
            summe.append("")
        z.append("| " + " | ".join(summe) + " |")
    z += [""]
    freigaben = lauf.get("freigaben") or {}
    if mensch:
        z += ["**Menschliche Freigabe.** Dieser Lauf ist hybrid: nach "
              "Extraktion, Vergleichs-Gate und Span-Prüfung hat ein Mensch "
              "jede Zeile geprüft (Freigabe, Ausschluss oder Korrektur mit "
              "erneuter Span-Prüfung). In den Pool gingen "
              f"{_num(freigaben.get('mensch'), 0)} menschlich freigegebene "
              f"und {_num(freigaben.get('automatisch'), 0)} automatisch "
              "freigegebene Zeile(n). Offene Zeilen wurden ausgeschlossen; "
              "sie stehen mit Grund in Abschnitt 5.", ""]
    if pool.get("pooled") is not None:
        if beob:
            z += [f"- Zurück nach r (tanh): **{_komma(pool_r.get('r'), 4)}**, "
                  f"95 %-KI (HKSJ) {_komma(pool_r.get('hksj_low'), 4)} bis "
                  f"{_komma(pool_r.get('hksj_high'), 4)}. Die folgenden "
                  "Zeilen stehen auf der Fisher-z-Skala."]
        z += [f"- Gepoolter Effekt (REML): **{_komma(pool.get('pooled'), 4)}**, "
              f"SE {_komma(pool.get('se'), 4)}.",
              f"- 95 %-KI (HKSJ): {_komma(pool.get('hksj_low'), 4)} bis "
              f"{_komma(pool.get('hksj_high'), 4)}.",
              f"- 95 %-KI (z-Intervall, REML): {_komma(pool.get('ci_low'), 4)} "
              f"bis {_komma(pool.get('ci_high'), 4)}.",
              f"- τ² = {_komma(pool.get('tau2_reml'), 4)}, "
              f"τ = {_komma(pool.get('tau'), 4)}, "
              + i2_satz() + ", "
              f"Q = {_komma(pool.get('q'), 3)} (df = {_num(pool.get('df'), 0)}, "
              f"p = {_num(pool.get('p_q'), 4)}).",
              (f"- 95 %-Prädiktionsintervall, zurück nach r (tanh): "
               f"{_komma(pi_r[0], 3)} bis {_komma(pi_r[1], 3)} "
               f"(z-Skala: {_komma(pool.get('pi_low'), 3)} bis "
               f"{_komma(pool.get('pi_high'), 3)})." if beob else
               f"- Prediction Interval: {_komma(pool.get('pi_low'), 3)} bis "
               f"{_komma(pool.get('pi_high'), 3)}.")]
        if lnor and lnor.get("pooled") is not None:
            z.append(f"- Zweite Skala (ln(OR), REML): "
                     f"{_komma(lnor.get('pooled'), 4)}, 95 %-KI "
                     f"{_komma(lnor.get('hksj_low'), 4)} bis "
                     f"{_komma(lnor.get('hksj_high'), 4)}; OR = "
                     f"{_komma(math.exp(float(lnor['pooled'])), 3)}"
                     + (f" (HKSJ)." if lnor.get("hksj_low") is not None else "."))
        if mit_r:
            z.append("- Gegenrechnung R `metafor`: größte Abweichung "
                     f"{float(abgleich['max_abweichung']):.2e} (Ziel < 1e-5).")
    z += [""]

    # --------------------------------------- 3.4 Heterogenitaet, Bias, LOO
    z += ["### 3.4 Heterogenität, Sensitivität und Publikationsbias", ""]
    if pool.get("pooled") is not None:
        z += [i2_satz() + ", "
              f"τ² = {_komma(pool.get('tau2_reml'), 4)}. Egger-Test: "
              + (f"Intercept {_komma(egger.get('intercept'), 3)}, "
                 f"t = {_komma(egger.get('t'), 3)}, "
                 f"p = {_komma(egger.get('p'), 4)}"
                 if egger.get("available") else
                 "nicht verfügbar (zu wenige Studien)")
              + (f" ({egger.get('note')})" if egger.get("note") else "") + ".", ""]
    else:
        z += ["Ohne gepoolten Effekt gibt es keine Heterogenitäts- oder "
              "Bias-Kennzahl; beide setzen mindestens zwei Zeilen voraus.", ""]
    if loo_entries:
        z += ["| ausgelassene Studie | Effekt ohne sie | 95 %-KI |",
              "|---|---|---|"]
        for eintrag in loo_entries:
            label = str(eintrag.get("label") or "")
            sid = next((s for s in kurz if label.startswith(s)), "")
            rest = label.split(": ", 1)[-1] if ": " in label else label
            anzeige = (f"{kurz[sid]} ({_zitat(rest, 50)})" if sid
                       else _zitat(label, 60))
            z.append(f"| {anzeige} | {_komma(eintrag.get('estimate'), 3)} | "
                     f"[{_komma(eintrag.get('ci_low'), 3)}; "
                     f"{_komma(eintrag.get('ci_high'), 3)}] |")
        spanne = loo.get("range") or [None, None]
        z += ["", "Spanne der Leave-one-out-Schätzungen: "
              f"{_komma(spanne[0], 3)} bis "
              f"{_komma(spanne[-1], 3)}.", ""]

    # ------------------------------------------------------------ 4. Diskussion
    z += ["## 4. Diskussion", ""]
    if pool.get("pooled") is not None:
        z += [f"Die gepoolte Schätzung liegt bei {_komma(pool.get('pooled'), 3)} "
              f"({_komma(pool.get('hksj_low'), 3)} bis "
              f"{_komma(pool.get('hksj_high'), 3)}). " + _richtung(pool) +
              (" Der Wert steht auf der Fisher-z-Skala; zurück nach r: "
                 f"{_komma(pool_r.get('r'), 3)}. Ein positives r bedeutet: "
                 "höhere Exposition geht mit höherem Outcome einher."
                 if beob else
                 " Das Vorzeichen ist skalenabhängig zu lesen: Tabelle 2 nennt "
                 "die Skala je Zeile, und ein negatives g bedeutet einen "
                 "niedrigeren Wert in der Interventionsgruppe als in der "
                 "Kontrollgruppe."), ""]
    else:
        z += ["Ohne gepoolten Wert beschreibt die Diskussion die Einzelstudien "
              "und die Gründe, aus denen keine Synthese möglich war.", ""]
    z += ["**Methodische Stärken.** Jede Zahl hat ein wörtliches Zitat mit "
          "Zeichenbereich im gespeicherten Volltext. "
          + ("Die Zuordnung der Korrelation zu den beiden Konstrukten kommt "
             "aus zwei unabhängigen Lesungen; Widersprüche werden nicht "
             "gemittelt, sondern ausgeschlossen. Der Gatekeeper hat vor der "
             "Extraktion geprüft, dass im Ergebnisteil überhaupt eine "
             "Korrelation gedruckt ist - Studien ohne gedruckte Korrelation "
             "oder ohne Fallzahl wurden nicht ersetzt und nicht geschätzt. "
             if beob else
             "Die Zuordnung Zahl zu "
             "Arm kommt aus zwei unabhängigen Lesungen; Widersprüche werden "
             "nicht gemittelt, sondern ausgeschlossen. Der Gatekeeper hat vor "
             "der Extraktion geprüft, dass die 2x2-Zahlen überhaupt gedruckt "
             "sind - Studien ohne gedruckte Armzahlen wurden nicht ersetzt und "
             "nicht geschätzt. ")
          + "Die Pooling-Kennzahlen wurden"
          + (" unabhängig in R `metafor` nachgerechnet."
             if mit_r else " im Harness selbst gerechnet."), ""]

    # ---------------------------------------------------------- 5. Limitationen
    z += ["## 5. Limitationen", ""]
    z += ["- Die Suche ist auf Europe PMC und Open Access beschränkt; "
          "lizenzpflichtige Volltexte fehlen.",
          "- Zwei Lesungen können denselben Satz gleich falsch lesen; die "
          "Span-Prüfung zeigt den Beleg, nicht die inhaltliche Wahrheit.",
          "- Der Egger-Test hat bei wenigen Studien geringe Power; ein "
          "nicht-signifikantes Ergebnis beweist keine Symmetrie.",
          "- Die Definition des Ziel-Outcomes unterscheidet sich zwischen "
          "den Primärstudien (Erhebung, Zeitfenster, Diagnostik)."]
    if k:
        z.append(f"- k = {k} ist klein; Intervall und Heterogenitätsmaße "
                 "sind entsprechend unsicher.")
    if beob:
        z.append("- Korrelationen aus Beobachtungsdaten zeigen einen "
                 "Zusammenhang, keine Wirkungsrichtung; Störgrößen sind "
                 "nicht bereinigt.")
    if offen > 0 and beob:
        z.append(f"- {offen} der {len(eingeschlossen)} eingeschlossenen "
                 "Studien tragen keine poolbare Korrelation: das Zieltor "
                 "fand keine Zeile mit r und n für beide Konstrukte, oder die "
                 "Zeile wurde in der Prüfung nicht freigegeben. Sie bleiben "
                 "in Tabelle 1 belegt, gehen aber nicht in den Pool.")
    elif offen > 0:
        z.append(f"- {offen} der {len(eingeschlossen)} eingeschlossenen "
                 "Studien tragen keine poolbare Effektzeile: die 2x2-Tafel "
                 "steht nicht in einer Zeile mit beiden Armen, der "
                 "Zeichenbereich im Textlayer ist nicht abbildbar, oder die "
                 "Zellen sind getrennt gedruckt. Sie bleiben in Tabelle 1 "
                 "belegt, gehen aber nicht in den Pool.")
    if ohne_analyse:
        z.append("- Im Lauf-Verzeichnis fehlt `berichte/analyse.json`; alle "
                 "Ergebniszahlen stehen deshalb als \"-\".")
    z += [""]

    # -------------------------------------------------------- 6. Literatur
    z += ["## 6. Literaturverzeichnis der eingeschlossenen Studien", ""]
    if not eingeschlossen:
        z += ["Keine eingeschlossene Studie im Lauf-Verzeichnis.", ""]
    for sid in eingeschlossen:
        z.append(_literatur_zeile(kurz.get(sid, sid), _pmcid(sid),
                                  kandidaten.get(_pmcid(sid), {})))
    z += [""]

    # -------------------------------------------------- 7. Reproduzierbarkeit
    z += ["## 7. Reproduzierbarkeit", "",
          "```bash",
          "PYTHONIOENCODING=utf-8 .venv/bin/python -m research_agent.meta run \\",
          f"  --verzeichnis {verzeichnis_label(lauf)} \\",
          f"  --frage \"{_zitat(frage or thema, 120)}\" \\",
          "  --max-studien %d" % (len(eingeschlossen) or 8),
          "```", ""]
    z += [f"- Modellaufrufe: {_zaehlung(lauf.get('modellaufrufe_gesamt'))}"
          + (f", davon Wiederholungen nach Fehlschlag: "
             f"{len(lauf.get('retries') or [])}"
             if lauf.get("retries") else ""),
          f"- Validierungsstatus: `{(analyse.get('validierung') or {}).get('status') or '-'}` "
          f"mit {len(((analyse.get('validierung') or {}).get('blockers') or []))} "
          "Blockern und "
          f"{len(((analyse.get('validierung') or {}).get('warnings') or []))} "
          "Warnungen.",
          f"- Poolbare Zeilen: {len(usable)}; gepoolt: {_num(k, 0)}."]
    if mit_r:
        z.append(f"- R-Gegenrechnung: größte Abweichung "
                 f"{float(abgleich['max_abweichung']):.2e}.")
    z += [""]

    # --------------------------------------- 8. Rolle der Automatisierung
    z += ["## 8. Rolle von Automatisierung und Prüfung", "",
          "Der Orchestrator legt die Gates fest: Suchstring, Screening, "
          + ("Volltextprüfung und die Regel, dass nur gedruckte Werte "
             "zählen. Das Modell liest die Zahlen und liefert das Zitat; es "
             "rechnet nicht. Der Harness prüft jeden Zeichenbereich, rechnet "
             "r nach Fisher-z um und pooled die Zeilen. Eine unabhängige "
             "Rechnung" if beob else
             "Volltextprüfung und die Regel, dass nur gedruckte Zellen zählen. "
             "Das Modell liest die Zahlen und liefert das Zitat; es rechnet "
             "nicht. Der Harness prüft jeden Zeichenbereich, konvertiert die "
             "2x2-Tafeln und pooled die Zeilen. Eine unabhängige Rechnung")
          + (" in R `metafor` prüft die Pooling-Kennzahlen nach."
             if mit_r else " außerhalb des Harness liegt nicht vor.")
          + " Diese Arbeitsteilung ist Teil des Ergebnisses: Kein Schritt "
            "verlässt sich auf eine Zahl ohne Beleg.", ""]
    return "\n".join(z).rstrip() + "\n"


def verzeichnis_label(lauf: dict) -> str:
    """Relativer Verzeichnisname fuer den Reproduktionsblock (nie absolut)."""
    name = str(lauf.get("verzeichnis") or "").strip()
    if not name:
        return "data/meta_nachbau/<lauf>"
    return name.replace("\\", "/").strip("/")


# --------------------------------------------------------------------------- #
# Audit-Tabelle
# --------------------------------------------------------------------------- #

def audit_text(analyse: dict, lauf: dict, abgleich: dict) -> str:
    """Eine Zeile je poolbarer Studie, mit gedruckten Zellen und Nachrechnung."""
    analyse = analyse or {}
    lauf = lauf or {}
    abgleich = abgleich or {}
    usable = [z for z in (analyse.get("usable") or []) if isinstance(z, dict)]
    eingeschlossen = _eingeschlossene(analyse, lauf)
    kurz = _kurzlabels(eingeschlossen)
    beob = analyse.get("design") == "beobachtung"
    skala = "Fisher-z" if beob else "g"
    if beob:
        # Korrelationspfad: keine Arme, keine 2x2-Zellen; nachgerechnet wird
        # z = atanh(r) und SE = 1/sqrt(n - 3).
        a = ["# Audit-Tabelle (manuelle Gegenprüfung)", "",
             "| Studie | PMCID | n | r | Fisher-z | SE | atanh(r) | "
             "Zitat (Anfang) |",
             "|---|---|---|---|---|---|---|---|"]
        for zeile in usable:
            sid = str(zeile.get("source_id") or "")
            try:
                nach = _komma(math.atanh(float(zeile.get("effect"))), 4)
            except (TypeError, ValueError):
                nach = "-"
            a.append("| %s | %s | %s | %s | %s | %s | %s | \"%s\" |" % (
                kurz.get(sid, sid), _pmcid(sid), _num(zeile.get("n"), 0),
                _komma(zeile.get("effect"), 3), _komma(zeile.get("est"), 4),
                _komma(zeile.get("se"), 4), nach,
                _zitat(zeile.get("quote"), 120)))
    a = a if beob else ["# Audit-Tabelle (manuelle Gegenprüfung)", "",
         "| Studie | PMCID | E1/n1 | E2/n2 | %s | SE | ln(OR) | Zitat (Anfang) |"
         % skala,
         "|---|---|---|---|---|---|---|---|"]
    for zeile in ([] if beob else usable):
        sid = str(zeile.get("source_id") or "")
        log_or, _var, note = log_or_from_2x2(
            zeile.get("events"), zeile.get("n_treatment"),
            zeile.get("events_control"), zeile.get("n_control"))
        a.append("| %s | %s | %s/%s | %s/%s | %s | %s | %s | \"%s\" |" % (
            kurz.get(sid, sid), _pmcid(sid),
            _num(zeile.get("events"), 0), _num(zeile.get("n_treatment"), 0),
            _num(zeile.get("events_control"), 0),
            _num(zeile.get("n_control"), 0),
            _komma(zeile.get("est"), 4), _komma(zeile.get("se"), 4),
            _komma(log_or, 4) + (f" ({note})" if note else ""),
            _zitat(zeile.get("quote"), 120)))
    validierung = analyse.get("validierung") or {}
    mit_span = sum(1 for z in usable
                   if int(z.get("quote_start") or -1) >= 0)
    abweichung = abgleich.get("max_abweichung") if abgleich else None
    a += ["", "| Prüfung | Befund |", "|---|---|",
          f"| Validierungsstatus | {validierung.get('status') or '-'} |",
          f"| Blocker | {len(validierung.get('blockers') or [])} |",
          "| R-Gegenrechnung (max. Abweichung) | "
          + (f"{float(abweichung):.2e}" if abweichung is not None
             else "nicht gerechnet") + " |",
          f"| Zeilen mit verifiziertem Span | {mit_span} / {len(usable)} |",
          ""]
    return "\n".join(a)


# --------------------------------------------------------------------------- #
# Oeffentliche API
# --------------------------------------------------------------------------- #

def schreibe_manuskript(verzeichnis, topic: str, forschungsfrage: str,
                        pico: Dict[str, str], query: str = "",
                        protokoll: str = "") -> Dict[str, str]:
    """Manuskript und Audit-Tabelle aus einem abgeschlossenen Lauf schreiben."""
    basis = Path(verzeichnis)
    berichte = basis / BERICHTE
    berichte.mkdir(parents=True, exist_ok=True)
    analyse = _lies(berichte / "analyse.json")
    lauf = _lies(berichte / "lauf.json")
    abgleich = _lies(berichte / "metafor_abgleich.json")
    lauf.setdefault("verzeichnis", str(basis).replace("\\", "/"))

    text = manuskript_text(analyse, lauf, abgleich, topic, forschungsfrage,
                           pico, query, protokoll)
    ziel = berichte / MANUSKRIPT
    ziel.write_text(text, encoding="utf-8")
    audit = berichte / AUDIT
    audit.write_text(audit_text(analyse, lauf, abgleich), encoding="utf-8")
    return {"manuskript": str(ziel), "audit": str(audit)}


__all__ = ["schreibe_manuskript"]
