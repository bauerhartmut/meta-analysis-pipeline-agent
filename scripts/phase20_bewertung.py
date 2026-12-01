#!/usr/bin/env python3
"""Phase 20: Neubewertung der gespeicherten Phase-19-Antworten.

Die Antworten werden nicht veraendert. Bewertet wird gegen die operativen
Definitionen (definitionen.json), komponentenweise und einheitenbewusst.
Die alte Auswertung (auswertung_v1) bleibt unangetastet und wird auf
Reproduzierbarkeit geprueft.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P19 = ROOT / "data" / "meta_nachbau" / "phase19_vision_struktur"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase20_definition"

ERWARTETE_SPALTE = {
    "S001/R001": {"M_treatment": 0, "SD_treatment": 0, "n_treatment": 0,
                  "M_control": 1, "SD_control": 1, "n_control": 1},
    "S002/R001": {"M_diff": 0, "SE_diff": 1},
    "S002/R002": {"M_diff": 0, "SE_diff": 1},
    "S004/R001": {"M_treatment": 1, "SD_treatment": 1, "n_treatment": 1,
                  "M_control": 0, "SD_control": 0, "n_control": 0},
    "S004/R002": {"M_treatment": 1, "SD_treatment": 1, "n_treatment": 1,
                  "M_control": 0, "SD_control": 0, "n_control": 0},
}
EINHEIT = {"S001/R001": {"%", "percent", "prozent"},
           "S002/R001": {"coefficient", "points", "percentage points"},
           "S002/R002": {"coefficient", "points", "percentage points"},
           "S004/R001": {"scale", "points", "1-5"},
           "S004/R002": {"scale", "points", "1-5"}}
SPALTENNAME = {
    "S001/R001": {"M_treatment": "claude", "SD_treatment": "claude", "n_treatment": "claude",
                  "M_control": "human", "SD_control": "human", "n_control": "human"},
    "S002/R001": {"M_diff": "chatbot vs. human", "SE_diff": "chatbot vs. human"},
    "S002/R002": {"M_diff": "coefficient", "SE_diff": "se"},
    "S004/R001": {"M_treatment": "ai", "SD_treatment": "ai", "n_treatment": "ai",
                  "M_control": "human", "SD_control": "human", "n_control": "human"},
    "S004/R002": {"M_treatment": "ai", "SD_treatment": "ai", "n_treatment": "ai",
                  "M_control": "human", "SD_control": "human", "n_control": "human"},
}


def norm(s) -> str:
    return re.sub(r"\s+", " ", str(s).replace("\u2212", "-").replace("*", "")).strip()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def v1_reproduzierbar() -> dict:
    """Alte Auswertung neu rechnen und mit dem committeten Stand vergleichen.
    Die Datei wird gesichert und danach zurueckgeschrieben, damit die Pruefung
    das Phase-19-Artefakt nicht ersetzen kann."""
    p = P19 / "auswertung.json"
    sicherung = p.read_bytes()
    vorher = sha(p)
    try:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "phase19_metriken.py")],
                       capture_output=True, check=True)
        nachher = sha(p)
    finally:
        p.write_bytes(sicherung)
    return {"hash_vorher": vorher, "hash_nachher": nachher,
            "identisch": vorher == nachher, "datei_zurueckgesetzt": True}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    defs = json.loads((ZIEL / "definitionen.json").read_text(encoding="utf-8"))["definitionen"]
    lauf = json.loads((P19 / "lauf.json").read_text(encoding="utf-8"))
    zellen = {t["id"]: t for t in json.loads(
        (ROOT / "data/meta_nachbau/phase9_zellvergleich/soll_zellen.json")
        .read_text(encoding="utf-8"))["tabellen"]}

    details = []
    identitaet_vollstaendig = 0
    komponenten_bilanz: dict[str, dict[str, int]] = {
        k: {"richtig": 0, "falsch": 0, "unbestimmt": 0} for k in
        ("studie", "tabelle", "endpunkt", "zeitpunkt", "kontrast", "zeile", "spalte")}
    treu = treu_n = treu_un = 0
    derived_als_present = 0
    einheit_geprueft = 0
    gruende: dict[str, int] = {}

    for e in lauf:
        ident = e["id"]
        dfn = defs[ident]
        kopf = e["stufe_a"]["zeilen"][0] if e["stufe_a"]["zeilen"] else {}
        modell = {
            "studie": ident.split("/")[0],
            "tabelle": norm(kopf.get("tabelle") or ""),
            "zeile": norm(kopf.get("zeile") or ""),
            "kontrast": norm(kopf.get("beleg") or ""),
            "endpunkt": "", "zeitpunkt": "",
            "spalte": " | ".join(norm(z.get("spalte") or "").lower()
                                  for z in e["stufe_b"]["zeilen"]),
        }
        zustand = {}
        for k in ("studie", "tabelle", "endpunkt", "zeitpunkt", "kontrast", "zeile", "spalte"):
            soll = dfn[k]
            if soll["status"] == "unbestimmt":
                zustand[k] = "unbestimmt"
                komponenten_bilanz[k]["unbestimmt"] += 1
                continue
            if k == "tabelle":
                ok = norm(soll["wert"]).split(" (")[0].lower() in modell["tabelle"].lower()
            elif k == "kontrast":
                # Kontrast aus der TATSAECHLICH extrahierten Spalte, nicht aus der
                # Begruendung in Stufe A: dort stand bei S002 "Chatbot vs. Human",
                # gelesen wurde aber die Placebo-Spalte.
                spalten = " | ".join(norm(z.get("spalte") or "").lower()
                                     for z in e["stufe_b"]["zeilen"])
                if ident.startswith("S001"):
                    ok = "claude" in spalten and "human" in spalten
                elif ident.startswith("S002"):
                    ok = "chatbot vs. human" in spalten
                else:
                    ok = ("ai" in spalten or "message source" in spalten) and "human" in spalten
                modell["kontrast"] = spalten
            elif k == "zeile":
                ok = modell["zeile"].lower() == norm(soll["wert"]).lower()
            elif k == "studie":
                ok = modell["studie"] == soll["wert"]
            elif k == "spalte":
                sp = modell["spalte"]
                ok = ("claude" in sp and "human" in sp) if ident.startswith("S001") else \
                     ("coefficient" in sp or "se" in sp) if ident.startswith("S002") else \
                     (("ai" in sp or "message source" in sp) and "human" in sp)
            else:
                ok = None                      # Endpunkt/Zeitpunkt nicht im Antwortformat
            if ok is None:
                zustand[k] = "unbestimmt"
                komponenten_bilanz[k]["unbestimmt"] += 1
            else:
                zustand[k] = "richtig" if ok else "falsch"
                komponenten_bilanz[k]["richtig" if ok else "falsch"] += 1

        # Vollstaendig nur, wenn die Definition selbst alle Komponenten belegt
        # UND die belegten Komponenten richtig sind.
        definition_voll = all(dfn[k]["status"] == "belegt" for k in
                              ("studie", "tabelle", "endpunkt", "zeitpunkt",
                               "kontrast", "zeile", "spalte"))
        belegt = [k for k in ("tabelle", "kontrast", "zeile") if zustand[k] != "unbestimmt"]
        voll = definition_voll and bool(belegt) and all(zustand[k] == "richtig" for k in belegt)
        identitaet_vollstaendig += voll

        t = zellen.get({"S001/R001": "S001_T1", "S002/R001": "S002_A10",
                        "S002/R002": "S002_A11", "S004/R001": "S004_T2",
                        "S004/R002": "S004_T2"}[ident])
        # Regel 3: Pflichtfelder, die NUR durch Ableitung gefuellt sind.
        pflicht = {"mean_sd": ["M_treatment", "SD_treatment", "n_treatment",
                              "M_control", "SD_control", "n_control"],
                   "md_se": ["M_diff", "SE_diff"],
                   "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
                   "f": ["F_value", "df"]}.get(defs[ident]["struktur"], [])
        for feld in pflicht:
            zeilen_feld = [z for z in e["stufe_b"]["zeilen"] if z.get("feld") == feld]
            if zeilen_feld and all((z.get("herkunft") or "").lower() == "abgeleitet"
                                   for z in zeilen_feld):
                derived_als_present += 1

        for z in e["stufe_b"]["zeilen"]:
            hk = (z.get("herkunft") or "").lower()
            if hk != "berichtet":
                continue
            feld = z.get("feld")
            erwartet = ERWARTETE_SPALTE[ident].get(feld)
            soll_spalte = SPALTENNAME[ident].get(feld, "")
            genannt = norm(z.get("spalte") or "").lower()
            if t is None or erwartet is None:
                treu_un += 1
                continue
            if soll_spalte and soll_spalte not in genannt:
                treu_n += 1                     # falscher Kontrast/Arm
                continue
            reihe = None
            if dfn["zeile"]["status"] == "belegt":
                reihe = next((r for r in t["zeilen"]
                              if norm(r["r"]).lower() == norm(dfn["zeile"]["wert"]).lower()), None)
            if reihe is None:
                treu_un += 1
                continue
            treu_n += 1
            einheit = norm(z.get("einheit") or "").lower()
            einheit_geprueft += 1
            if einheit not in EINHEIT.get(ident, set()):
                gruende["einheit_falsch"] = gruende.get("einheit_falsch", 0) + 1
            w = norm(z.get("wert") or "")
            if w and w in norm(reihe["v"][erwartet]):
                treu += 1
            else:
                # einheitenbewusst: Prozent gegen Anteil
                try:
                    zahl = float(w.replace("%", ""))
                except Exception:
                    zahl = None
                if zahl is not None and any(
                        abs(k - zahl) / max(abs(k), 1e-9) <= 0.005
                        for k in (zahl / 100, zahl * 100)):
                    treu += 1

        details.append({"id": ident, "identitaet": zustand, "vollstaendig_korrekt": voll})

    repro = v1_reproduzierbar()
    ergebnis = {
        "quelle": "phase19_vision_struktur/lauf.json (unveraendert)",
        "identitaet_vollstaendig_korrekt": identitaet_vollstaendig,
        "identitaet_details": details,
        "komponenten_bilanz": komponenten_bilanz,
        "werttreue_v2": treu / treu_n if treu_n else None,
        "werttreu": treu, "pruefbar": treu_n, "unscorable": treu_un,
        "derived_als_present": derived_als_present,
        "werttreue_gruende": gruende,
        "einheit_geprueft": einheit_geprueft,
        "v1_reproduzierbar": repro,
    }
    (ZIEL / "bewertung_v2.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Quellenidentitaet je Effekt:")
    for d_ in details:
        print(f"  {d_['id']:<12} {d_['identitaet']} -> "
              f"{'VOLLSTAENDIG' if d_['vollstaendig_korrekt'] else 'nicht vollstaendig'}")
    print("\nKomponenten:", {k: v for k, v in komponenten_bilanz.items()})
    print(f"Identitaet vollstaendig korrekt: {identitaet_vollstaendig}/{len(lauf)}")
    print(f"Werttreue v2: {treu}/{treu_n} (UNSCORABLE {treu_un})")
    print(f"abgeleitet als present: {derived_als_present}")
    print(f"v1 reproduzierbar: {repro['identisch']} ({repro['hash_nachher'][:16]}…)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
