#!/usr/bin/env python3
"""Phase 22: statistischer Interpretationsagent als deterministische Schicht.

Architekturregel: Das Modell darf Kandidaten vorschlagen. Einen Effekt
erzeugen darf nur, was einen vollstaendigen Vertrag erfuellt und alle
Kohaerenzpruefungen besteht. Kein Modellaufruf in diesem Modul.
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

# Feldname -> Statistikktyp
STATISTIK = {"M_treatment": "M", "SD_treatment": "SD", "n_treatment": "n",
             "M_control": "M", "SD_control": "SD", "n_control": "n",
             "M_diff": "diff", "SE_diff": "SE", "odds_ratio": "OR",
             "CI_lower_or": "CI", "CI_upper_or": "CI", "F_value": "F", "df": "df"}

# Welche Statistikktypen darf eine Methode enthalten?
ERLAUBT = {"mean_sd": {"M", "SD", "n"},
           "md_se": {"diff", "SE"},
           "or": {"OR", "CI"},
           "f": {"F", "df"}}

PLATZHALTER = {"outcome_var", "outcome", "variable", "row", "zeile", "label", ""}


def norm(s) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def zahl(s) -> float | None:
    try:
        return float(str(s).replace(",", "."))
    except (TypeError, ValueError):
        return None


# --- 1. Interpretationsvertrag ----------------------------------------------
def vertrag_bauen(ident: str, effekt: dict, methode: str | None) -> dict:
    """Aus der v4-Definition einen pruefbaren Auftrag machen."""
    k = effekt["komponenten"]
    zeile = k["zeile"]["wert"] if k["zeile"]["status"] == "belegt" else None
    spalte = k["spalte"]["wert"] if k["spalte"]["status"] == "belegt" else None
    kontrast = k["kontrast"]["wert"] if k["kontrast"]["status"] == "belegt" else None
    endpunkt = k["endpunkt"]["wert"] if k["endpunkt"]["status"] == "belegt" else None
    zeitpunkt = k["zeitpunkt"]["wert"] if k["zeitpunkt"]["status"] == "belegt" else None

    arme = {"treatment": None, "control": None}
    if kontrast:
        m = re.split(r"\s+vs\.?\s+|\s+gegen\s+", kontrast, maxsplit=1, flags=re.I)
        if len(m) == 2:
            arme["treatment"] = re.sub(r"\(.*?\)", "", m[0]).strip()
            arme["control"] = re.sub(r"\(.*?\)", "", m[1]).strip()

    benoetigt = PFLICHT.get(methode or "", [])
    fehlt = [n for n, v in (("zeile", zeile), ("spalte", spalte), ("kontrast", kontrast),
                            ("endpunkt", endpunkt), ("zeitpunkt", zeitpunkt),
                            ("methode", methode), ("treatment", arme["treatment"]),
                            ("control", arme["control"])) if not v]
    return {
        "id": ident,
        "zielgroesse": endpunkt,
        "zeitpunkt": zeitpunkt,
        "treatment": arme["treatment"],
        "control": arme["control"],
        "kontrast": kontrast,
        "zeilenlabel_soll": zeile,
        "spalten_soll": spalte,
        "methode": methode,
        "benoetigt": benoetigt,
        "erlaubte_statistik": sorted(ERLAUBT.get(methode or "", [])),
        "zulaessige_herkunft": ["berichtet"],
        "vollstaendig": not fehlt,
        "fehlende_angaben": fehlt,
    }


# --- 2. Einheitliches Kandidatenschema --------------------------------------
def kandidaten_bauen(effekt_id: str, zeilen: list) -> list:
    out = []
    for i, z in enumerate(zeilen, 1):
        out.append({
            "id": f"{effekt_id}#{i}",
            "effekt": effekt_id,
            "feld": z.get("feld"),
            "statistik": STATISTIK.get(z.get("feld"), "unbekannt"),
            "wert": zahl(z.get("wert")),
            "einheit": z.get("einheit") or None,
            "tabelle": z.get("tabelle"),
            "zeile": z.get("zeile"),
            "spalte": z.get("spalte"),
            "zeitpunkt": z.get("zeitpunkt"),
            "herkunft": norm(z.get("herkunft")),
        })
    return out


# --- 3. Kontrast-Resolver ---------------------------------------------------
FREMDE_ARME = {"placebo", "no treatment", "baseline", "control group", "waitlist"}


def resolver(kandidaten: list, vertrag: dict) -> dict:
    """Ordnet Spalten dem Vertrag zu - aus Text, nicht aus Reihenfolge.

    Eine Spalte kann einen Arm tragen ('Claude M (SD)') oder einen Kontrast
    ('Chatbot vs. Human'). Kontrastspalten werden als Paar geprueft; sonst
    wuerde 'Human vs. Placebo' ueber das Wort 'Human' faelschlich als
    Kontrollarm gelten.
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
    # Eine Tabelle enthaelt regulaer alle Kontrastspalten; fremde Spalten
    # blockieren nur, wenn keine passende gefunden wurde.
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


# --- 4. Kohaerenzvalidator --------------------------------------------------
def validator(kandidaten: list, vertrag: dict, resolution: dict) -> dict:
    verstoesse = []

    def v(code, detail):
        verstoesse.append({"code": code, "detail": detail})

    if not vertrag["vollstaendig"]:
        v("V1_vertrag_unvollstaendig",
          "fehlende Angaben: " + ", ".join(vertrag["fehlende_angaben"]))
        return {"freigabe": False, "verstoesse": verstoesse,
                "codes": ["V1_vertrag_unvollstaendig"]}

    nach_feld = {}
    for k in kandidaten:
        nach_feld.setdefault(k["feld"], []).append(k)

    # V2 Pflichtfelder vorhanden
    for f in vertrag["benoetigt"]:
        if f not in nach_feld:
            v("V2_feld_fehlt", f)

    # V3 nur berichtete Werte
    for f in vertrag["benoetigt"]:
        for k in nach_feld.get(f, []):
            if k["herkunft"] not in vertrag["zulaessige_herkunft"]:
                v("V3_herkunft_nicht_berichtet", f"{f}: {k['herkunft']}")

    # V7 Statistikktyp passt zur Methode
    for k in kandidaten:
        if k["statistik"] not in vertrag["erlaubte_statistik"]:
            v("V7_statistiktyp_falsch",
              f"{k['feld']} = {k['statistik']}, Methode {vertrag['methode']}")

    # V11 Platzhalter als Zeilenlabel
    for k in kandidaten:
        if norm(k.get("zeile")) in PLATZHALTER:
            v("V11_platzhalter_label", f"{k['feld']}: Zeile '{k.get('zeile')}'")

    # V4 Zeilenlabel = Zielzeile
    soll = norm(vertrag["zeilenlabel_soll"])
    for k in kandidaten:
        ist = norm(k.get("zeile"))
        if ist and soll and ist != soll:
            v("V4_endpunkt_widerspruch", f"{k['feld']}: '{ist}' statt '{soll}'")

    # V5 Zeitpunkt
    for k in kandidaten:
        if k.get("zeitpunkt") is None:
            v("V5_zeitpunkt_nicht_belegt", k["feld"])
        elif norm(k["zeitpunkt"]) != norm(vertrag["zeitpunkt"]):
            v("V5_zeitpunkt_widerspruch", f"{k['feld']}: {k['zeitpunkt']}")

    # V6 Arme
    if resolution["status"] != "aufgeloest":
        v("V6_arm_widerspruch",
          f"Resolver: {resolution['status']}, passend: "
          f"{resolution['passende_kontrastspalten']}, fremd: "
          f"{resolution['fremde_kontraste']}")

    # V8 Zeilenkohaerenz: Pflichtfelder muessen aus derselben Zeile stammen
    zeilen = {norm(nach_feld[f][0].get("zeile")) for f in vertrag["benoetigt"]
              if f in nach_feld}
    if len(zeilen) > 1:
        v("V8_zeilen_inkohaerent", ", ".join(sorted(zeilen)))

    # V9 Tabellenkohaerenz
    tabellen = {norm(nach_feld[f][0].get("tabelle")) for f in vertrag["benoetigt"]
                if f in nach_feld}
    if len(tabellen) > 1:
        v("V9_tabellen_inkohaerent", ", ".join(sorted(tabellen)))

    # V10 Einheiten: M und SD desselben Arms teilen die Einheit
    for arm in ("treatment", "control"):
        m, sd = nach_feld.get(f"M_{arm}"), nach_feld.get(f"SD_{arm}")
        if m and sd and m[0]["einheit"] and sd[0]["einheit"]:
            if norm(m[0]["einheit"]) != norm(sd[0]["einheit"]):
                v("V10_einheit_inkohaerent",
                  f"{arm}: M {m[0]['einheit']} vs SD {sd[0]['einheit']}")

    # V12 Wertebereiche
    for arm in ("treatment", "control"):
        sd = nach_feld.get(f"SD_{arm}")
        n = nach_feld.get(f"n_{arm}")
        if sd and sd[0]["wert"] is not None and sd[0]["wert"] <= 0:
            v("V12_wert_unplausibel", f"SD_{arm} <= 0")
        if n and n[0]["wert"] is not None and n[0]["wert"] < 2:
            v("V12_wert_unplausibel", f"n_{arm} < 2")

    return {"freigabe": not verstoesse, "verstoesse": verstoesse,
            "codes": sorted({x["code"] for x in verstoesse})}


# --- 5. Effektkonstruktion --------------------------------------------------
def konstruiere(kandidaten: list, vertrag: dict, urteil: dict) -> dict | None:
    """Baut den Effekt nur aus freigegebenen, kohaerenten Eingaben."""
    if not urteil["freigabe"]:
        return None
    f = {k["feld"]: k for k in kandidaten}
    if vertrag["methode"] == "mean_sd":
        mt, mc = f["M_treatment"]["wert"], f["M_control"]["wert"]
        sdt, sdc = f["SD_treatment"]["wert"], f["SD_control"]["wert"]
        nt, nc = f["n_treatment"]["wert"], f["n_control"]["wert"]
        se = math.sqrt(sdt ** 2 / nt + sdc ** 2 / nc)
        return {"typ": "mean_diff", "wert": round(mt - mc, 6), "se": round(se, 6),
                "eingaben": {k: f[k]["wert"] for k in vertrag["benoetigt"]}}
    if vertrag["methode"] == "md_se":
        return {"typ": "mean_diff", "wert": f["M_diff"]["wert"],
                "se": f["SE_diff"]["wert"],
                "eingaben": {k: f[k]["wert"] for k in vertrag["benoetigt"]}}
    return {"typ": vertrag["methode"],
            "eingaben": {k: f[k]["wert"] for k in vertrag["benoetigt"]}}


# --- Korpuslauf -------------------------------------------------------------
def lade_v4() -> dict:
    return json.loads((P21 / "referenz_v4.json").read_text(encoding="utf-8"))


def lade_schema() -> dict:
    d = json.loads((P14 / "referenz_schema_v1.json").read_text(encoding="utf-8"))
    return {e["id"]: e["calculation_method"] for e in d["effekte"]}


def lade_lauf() -> dict:
    return {e["id"]: e for e in
            json.loads((P19 / "lauf.json").read_text(encoding="utf-8"))}
