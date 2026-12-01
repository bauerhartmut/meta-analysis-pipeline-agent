#!/usr/bin/env python3
"""Phase 22: statistischer Interpretationsagent als deterministische Schicht.

Architekturregel: Das Modell darf Kandidaten vorschlagen. Einen Effekt
erzeugen darf nur ein vollstaendiger Vertrag, dessen AUSWAHL alle
Kohaerenzpruefungen besteht. Validator und Konstruktion lesen ausschliesslich
dieselbe Auswahl - kein zweiter Eigentuemer fuer "der gewaehlte Wert".
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau"
P21 = BASIS / "phase21_gold_v4"
P19 = BASIS / "phase19_vision_struktur"
P14 = BASIS / "phase14_referenzvalidierung"

PFLICHT = {"mean_sd": ["M_treatment", "SD_treatment", "n_treatment",
                       "M_control", "SD_control", "n_control"],
           "md_se": ["M_diff", "SE_diff"],
           "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
           "f": ["F_value", "df"]}

STATISTIK = {"M_treatment": "M", "SD_treatment": "SD", "n_treatment": "n",
             "M_control": "M", "SD_control": "SD", "n_control": "n",
             "M_diff": "diff", "SE_diff": "SE", "odds_ratio": "OR",
             "CI_lower_or": "CI", "CI_upper_or": "CI", "F_value": "F", "df": "df"}

ERLAUBT = {"mean_sd": {"M", "SD", "n"},
           "md_se": {"diff", "SE"},
           "or": {"OR", "CI"},
           "f": {"F", "df"}}

FREMDE_ARME = {"placebo", "no treatment", "baseline", "control group", "waitlist"}
PLATZHALTER = {"outcome_var", "outcome", "variable", "row", "zeile", "label", ""}


def norm(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def zahl(s) -> float | None:
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


def tabellen_id(s) -> str | None:
    """'Table A.10: ...' -> 'a.10', 'Table 2 (S. 7)' -> '2'."""
    m = re.search(r"table\s*([a-z]?\.?\s*\d+)", norm(s))
    return m.group(1).replace(" ", "") if m else None


def arm_name(text: str | None) -> str | None:
    """'Human (control), dritte Kontrastspalte' -> 'Human'."""
    if not text:
        return None
    t = re.split(r",", text)[0]
    t = re.sub(r"\(.*?\)", "", t)
    t = re.sub(r"\bdritte\b.*$", "", t, flags=re.I)
    t = t.strip(" .;-")
    return t or None


# --- 1. Interpretationsvertrag ----------------------------------------------
def vertrag_bauen(ident: str, effekt: dict, methode: str | None) -> dict:
    k = effekt["komponenten"]

    def wert(name):
        return k[name]["wert"] if k[name]["status"] == "belegt" else None

    kontrast, zeile = wert("kontrast"), wert("zeile")
    endpunkt, zeitpunkt = wert("endpunkt"), wert("zeitpunkt")

    arme = {"treatment": None, "control": None}
    if kontrast:
        m = re.split(r"\s+vs\.?\s+|\s+gegen\s+", kontrast, maxsplit=1, flags=re.I)
        if len(m) == 2:
            arme["treatment"], arme["control"] = arm_name(m[0]), arm_name(m[1])

    benoetigt = PFLICHT.get(methode or "", [])
    fehlt = [n for n, v in (("zeile", zeile), ("kontrast", kontrast),
                            ("endpunkt", endpunkt), ("zeitpunkt", zeitpunkt),
                            ("methode", methode), ("treatment", arme["treatment"]),
                            ("control", arme["control"])) if not v]
    return {
        "id": ident, "zielgroesse": endpunkt, "zeitpunkt": zeitpunkt,
        "treatment": arme["treatment"], "control": arme["control"],
        "kontrast": kontrast, "zeilenlabel_soll": zeile,
        "tabelle_soll": wert("tabelle"),
        "methode": methode, "benoetigt": benoetigt,
        "erlaubte_statistik": sorted(ERLAUBT.get(methode or "", [])),
        "zulaessige_herkunft": ["berichtet"],
        "vollstaendig": not fehlt, "fehlende_angaben": fehlt,
    }


# --- 2. Einheitliches Kandidatenschema --------------------------------------
def kandidaten_bauen(effekt_id: str, zeilen: list) -> list:
    """Kandidaten aus Rohzeilen - identische Zellen nur einmal.

    Zwei Prompts (Struktur, Werte) nennen dieselben Zellen. Ohne Dedupe
    saehe die Auswahl jede Zelle doppelt und meldete V14 fuer einen
    perfekten Satz.
    """
    out, gesehen = [], set()
    for i, z in enumerate(zeilen, 1):
        schluessel = (norm(z.get("feld")), norm(z.get("spalte")),
                      norm(z.get("zeile")), zahl(z.get("wert")),
                      norm(z.get("herkunft")))
        if schluessel in gesehen:
            continue
        gesehen.add(schluessel)
        out.append({
            "id": f"{effekt_id}#{i}", "effekt": effekt_id,
            "feld": z.get("feld"), "statistik": STATISTIK.get(z.get("feld"), "unbekannt"),
            "wert": zahl(z.get("wert")), "einheit": z.get("einheit") or None,
            "tabelle": z.get("tabelle"), "zeile": z.get("zeile"),
            "spalte": z.get("spalte"), "zeitpunkt": z.get("zeitpunkt"),
            "herkunft": norm(z.get("herkunft")),
        })
    return out


# --- 3. Kontrast-Resolver ---------------------------------------------------
def resolver(kandidaten: list, vertrag: dict) -> dict:
    """Ordnet Spalten dem Vertrag zu - aus Text, nicht aus Reihenfolge.

    Eine Spalte traegt einen Arm ('Claude M (SD)') oder einen Kontrast
    ('Chatbot vs. Human'). Kontrastspalten werden als Paar geprueft; sonst
    wuerde 'Human vs. Placebo' ueber das Wort 'Human' als Kontrollarm gelten.
    """
    t, c = norm(vertrag.get("treatment")), norm(vertrag.get("control"))
    spalten = sorted({norm(k["spalte"]) for k in kandidaten if k.get("spalte")})
    zuordnung, fremd, passend = {}, [], []
    for s in spalten:
        if re.search(r"\bvs\.?\b", s):
            arme = {norm(p) for p in re.split(r"\s+vs\.?\s+", s) if p.strip()}
            if t and c and t in arme and c in arme:
                zuordnung[s] = "kontrast_passend"
                passend.append(s)
            elif arme & FREMDE_ARME:
                zuordnung[s] = "fremder_kontrast"
                fremd.append(s)
            else:
                zuordnung[s] = "fremd"
        elif t and t in s:
            zuordnung[s] = "treatment"
        elif c and c in s:
            zuordnung[s] = "control"
        elif any(w in s for w in FREMDE_ARME):
            zuordnung[s] = "fremder_kontrast"
            fremd.append(s)
        else:
            zuordnung[s] = "fremd"

    tr = [s for s, v in zuordnung.items() if v == "treatment"]
    co = [s for s, v in zuordnung.items() if v == "control"]
    if len(passend) == 1 and not tr and not co:
        status = "aufgeloest"
    elif len(tr) == 1 and len(co) == 1 and tr != co and not passend:
        status = "aufgeloest"
    elif fremd and not passend and not tr and not co:
        status = "widerspruch"
    elif not tr and not co and not passend:
        status = "unbestimmt"
    else:
        status = "mehrdeutig"
    return {"status": status, "zuordnung": zuordnung, "fremde_kontraste": fremd,
            "passende_kontrastspalten": passend,
            "treatment_spalten": tr, "control_spalten": co}


# --- 3b. Auswahlstufe -------------------------------------------------------
def auswaehlen(kandidaten: list, vertrag: dict, resolution: dict) -> dict:
    """Waehlt je Pflichtfeld genau einen Kandidaten aus passenden Spalten.

    Alles, was nicht ausgewaehlt ist, existiert fuer Validator und
    Konstruktion nicht. Mehrere Treffer fuer dasselbe Feld sind ein Fehler,
    keine Auswahl nach Reihenfolge.
    """
    passende = set(resolution["treatment_spalten"]) | set(resolution["control_spalten"]) \
        | set(resolution["passende_kontrastspalten"])
    soll_zeile = norm(vertrag.get("zeilenlabel_soll"))
    felder, mehrdeutig, arm_fehlt, zeile_fehlt = {}, [], [], {}
    for f in vertrag["benoetigt"]:
        # Der Feldname traegt den Arm. M_treatment darf nur aus einer
        # Treatment-Spalte kommen, sonst tauscht ein vertauschtes Paar
        # stillschweigend die Arme und der Effekt bekommt das falsche
        # Vorzeichen.
        if f.endswith("_treatment"):
            erlaubt = set(resolution["treatment_spalten"])
        elif f.endswith("_control"):
            erlaubt = set(resolution["control_spalten"])
        else:
            erlaubt = set(resolution["passende_kontrastspalten"])
        if not erlaubt:
            arm_fehlt.append(f)
            continue
        kand = [k for k in kandidaten
                if k["feld"] == f and norm(k["spalte"]) in erlaubt]
        if len(kand) == 1:
            felder[f] = kand[0]
        elif len(kand) > 1:
            # Mehrere Zellen in derselben Spalte: die Vertragszeile
            # entscheidet. Ohne eindeutigen Zeilentreffer wird nicht geraten.
            treffer = [k for k in kand if soll_zeile and norm(k.get("zeile")) == soll_zeile]
            if len(treffer) == 1:
                felder[f] = treffer[0]
            elif len(treffer) > 1:
                mehrdeutig.append(f)
            else:
                zeile_fehlt[f] = sorted({str(k.get("zeile")) for k in kand})
        else:
            arm_fehlt.append(f)
    return {"felder": felder, "mehrdeutig": mehrdeutig, "arm_fehlt": arm_fehlt,
            "zeile_fehlt": zeile_fehlt, "passende_spalten": sorted(passende)}


# --- 4. Kohaerenzvalidator --------------------------------------------------
def validator(kandidaten: list, vertrag: dict, resolution: dict,
              auswahl: dict) -> dict:
    verstoesse = []

    def v(code, detail):
        verstoesse.append({"code": code, "detail": detail})

    if not vertrag["vollstaendig"]:
        v("V1_vertrag_unvollstaendig",
          "fehlende Angaben: " + ", ".join(vertrag["fehlende_angaben"]))
        return {"freigabe": False, "verstoesse": verstoesse,
                "tabelle_pruefbar": False,
                "codes": ["V1_vertrag_unvollstaendig"]}

    gewaehlt = auswahl["felder"]

    # V14 mehrere Kandidaten fuer dasselbe Pflichtfeld
    for f in auswahl["mehrdeutig"]:
        v("V14_mehrdeutig", f"{f}: mehrere Kandidaten in passenden Spalten")

    # V18 Feld nicht aus der Spalte seines eigenen Arms
    for f in auswahl["arm_fehlt"]:
        v("V18_armspalte_fehlt", f"{f}: keine Kandidatenspalte fuer diesen Arm")

    # V4b mehrere Zellen in der Spalte, aber keine traegt die Vertragszeile
    for f, zeilen in auswahl["zeile_fehlt"].items():
        v("V4_endpunkt_widerspruch",
          f"{f}: Zeilen {zeilen} statt '{vertrag['zeilenlabel_soll']}'")

    # V2 Pflichtfelder vorhanden (in der Auswahl)
    for f in vertrag["benoetigt"]:
        if f not in gewaehlt:
            v("V2_feld_fehlt", f)
            # V15 unterscheidet "nicht geliefert" von "in falscher Spalte":
            # ein Wert im df-Feld ist kein n, auch wenn er dort steht.
            im_pool = [k for k in kandidaten if k["feld"] == f]
            if im_pool:
                v("V15_feld_in_falscher_spalte",
                  f"{f}: Spalten " + ", ".join(sorted({str(k['spalte']) for k in im_pool})))

    # V7 kein einziger gelieferter Statistikktyp passt zur Methode
    if not gewaehlt and kandidaten and all(
            k["statistik"] not in vertrag["erlaubte_statistik"] for k in kandidaten):
        v("V7_statistiktyp_falsch",
          "geliefert: " + ", ".join(sorted({k["statistik"] for k in kandidaten})))

    # Ab hier nur die Auswahl - der Pool darf Stoerwerte enthalten.
    for f, k in gewaehlt.items():
        if k["herkunft"] not in vertrag["zulaessige_herkunft"]:
            v("V3_herkunft_nicht_berichtet", f"{f}: {k['herkunft']}")
        if k["statistik"] not in vertrag["erlaubte_statistik"]:
            v("V7_statistiktyp_falsch", f"{f} = {k['statistik']}")
        if norm(k.get("zeile")) in PLATZHALTER:
            v("V11_platzhalter_label", f"{f}: Zeile '{k.get('zeile')}'")
        soll = norm(vertrag["zeilenlabel_soll"])
        ist = norm(k.get("zeile"))
        if ist and soll and ist != soll:
            v("V4_endpunkt_widerspruch", f"{f}: '{ist}' statt '{soll}'")
        # 'unbestimmt' ist keine Aussage gegen den Vertrag, sondern eine
        # fehlende Angabe. Nur ein bestimmter, abweichender Wert widerspricht.
        zp = norm(k.get("zeitpunkt"))
        if zp and zp not in ("unbestimmt", "unklar", "nicht_verfuegbar") \
                and zp != norm(vertrag["zeitpunkt"]):
            v("V5_zeitpunkt_widerspruch", f"{f}: {k['zeitpunkt']}")
        if k["wert"] is None:
            v("V17_wert_unlesbar", f"{f}: Wert nicht als Zahl lesbar")
        soll_tab = tabellen_id(vertrag.get("tabelle_soll"))
        ist_tab = tabellen_id(k.get("tabelle"))
        if soll_tab and ist_tab and soll_tab != ist_tab:
            v("V16_tabelle_widerspruch", f"{f}: Table {ist_tab} statt {soll_tab}")

    if resolution["status"] != "aufgeloest":
        v("V6_arm_widerspruch",
          f"Resolver: {resolution['status']}, passend: "
          f"{resolution['passende_kontrastspalten']}, fremd: "
          f"{resolution['fremde_kontraste']}")

    zeilen = {norm(k.get("zeile")) for k in gewaehlt.values() if k.get("zeile")}
    if len(zeilen) > 1:
        v("V8_zeilen_inkohaerent", ", ".join(sorted(zeilen)))

    tabellen = {norm(k.get("tabelle")) for k in gewaehlt.values() if k.get("tabelle")}
    if len(tabellen) > 1:
        v("V9_tabellen_inkohaerent", ", ".join(sorted(tabellen)))

    for arm in ("treatment", "control"):
        m, sd = gewaehlt.get(f"M_{arm}"), gewaehlt.get(f"SD_{arm}")
        if m and sd and m["einheit"] and sd["einheit"] \
                and norm(m["einheit"]) != norm(sd["einheit"]):
            v("V10_einheit_inkohaerent",
              f"{arm}: M {m['einheit']} vs SD {sd['einheit']}")
        if sd and sd["wert"] is not None and sd["wert"] <= 0:
            v("V12_wert_unplausibel", f"SD_{arm} <= 0")
        n = gewaehlt.get(f"n_{arm}")
        if n and n["wert"] is not None and n["wert"] < 2:
            v("V12_wert_unplausibel", f"n_{arm} < 2")

    # Sichtbar machen, wo die Tabellenbindung nicht pruefbar ist: ohne
    # Tabellen-ID im Kandidaten laesst sich V16 nicht entscheiden.
    tabellen_pruefbar = bool(gewaehlt) and all(
        tabellen_id(k.get("tabelle")) for k in gewaehlt.values())
    return {"freigabe": not verstoesse, "verstoesse": verstoesse,
            "tabelle_pruefbar": tabellen_pruefbar,
            "codes": sorted({x["code"] for x in verstoesse})}


# --- 5. Effektkonstruktion --------------------------------------------------
def konstruiere(vertrag: dict, urteil: dict, auswahl: dict) -> dict | None:
    """Baut den Effekt ausschliesslich aus der geprueften Auswahl."""
    if not urteil["freigabe"]:
        return None
    f = auswahl["felder"]
    if any(v["wert"] is None for v in f.values()):
        return None
    if vertrag["methode"] == "mean_sd":
        mt, mc = f["M_treatment"]["wert"], f["M_control"]["wert"]
        sdt, sdc = f["SD_treatment"]["wert"], f["SD_control"]["wert"]
        nt, nc = f["n_treatment"]["wert"], f["n_control"]["wert"]
        se = math.sqrt(sdt ** 2 / nt + sdc ** 2 / nc)
        return {"typ": "mean_diff", "wert": round(mt - mc, 6), "se": round(se, 6),
                "eingaben": {k: v["wert"] for k, v in f.items()}}
    if vertrag["methode"] == "md_se":
        return {"typ": "mean_diff", "wert": f["M_diff"]["wert"],
                "se": f["SE_diff"]["wert"],
                "eingaben": {k: v["wert"] for k, v in f.items()}}
    return {"typ": vertrag["methode"], "eingaben": {k: v["wert"] for k, v in f.items()}}


# --- Korpusdaten ------------------------------------------------------------
def lade_v4() -> dict:
    return json.loads((P21 / "referenz_v4.json").read_text(encoding="utf-8"))


def lade_schema() -> dict:
    d = json.loads((P14 / "referenz_schema_v1.json").read_text(encoding="utf-8"))
    return {e["id"]: e["calculation_method"] for e in d["effekte"]}


def lade_lauf() -> dict:
    return {e["id"]: e for e in
            json.loads((P19 / "lauf.json").read_text(encoding="utf-8"))}
