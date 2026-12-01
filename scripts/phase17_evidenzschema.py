#!/usr/bin/env python3
"""Phase 17: Typisiertes Evidenzschema und Vollstaendigkeitsvalidator.

Kein Modellaufruf. Referenz v3 und die Phase-16-Metriken bleiben unveraendert.
Regel: `not_applicable` ist keine fehlende Extraktion; Einheiten werden nie
aus der Groessenordnung abgeleitet; Armzuordnung nie aus Kontrastnamen.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase17_evidenzschema"

# Pflichtfelder je Effektstruktur (Phase 17, Abschnitt 1)
PFLICHT = {
    "mean_sd": ["M_treatment", "SD_treatment", "M_control", "SD_control",
                "n_treatment", "n_control"],
    "md_se": ["M_diff", "SE_diff"],
    "or": ["odds_ratio", "CI_lower_or", "CI_upper_or"],
    "f": ["F_value", "df"],
}
# Felder ohne Einheit (Zaehlwerte)
OHNE_EINHEIT = {"n_treatment", "n_control", "df"}
STATUS = {"present", "missing", "not_applicable", "unresolved", "unverified"}
ARM_WERTE = {"intervention", "comparator", "placebo", "anderer_arm",
             "kontrast_ohne_arm", "not_applicable", "unresolved"}


def struktur_aus_referenz() -> dict[str, str]:
    """Struktur kommt aus der Referenz, nicht aus der Spaltenprioritaet.

    Eine Prioritaetsheuristik ueber gefuellte Spalten stuft S004 (ANOVA-Tabelle
    mit F-Werten plus Gruppenmitteln) als `f` und S005 (mit M_diff) als `md_se`
    ein. Beides widerspricht dem Gold, das die Effekte aus M/SD rechnet.
    """
    schema = json.loads((ROOT / "data/meta_nachbau/phase14_referenzvalidierung" /
                         "referenz_schema_v1.json").read_text(encoding="utf-8"))
    return {e["id"]: e["calculation_method"] for e in schema["effekte"]}


def validiere(effekt: dict) -> list[str]:
    """Deterministischer Vollstaendigkeitsvalidator."""
    fehler = []
    struktur = effekt["struktur"]
    felder = effekt["felder"]
    if struktur not in PFLICHT:
        return [f"unbekannte Effektstruktur: {struktur}"]

    for feld in PFLICHT[struktur]:
        f = felder.get(feld)
        if f is None or f.get("status") in (None, "missing"):
            fehler.append(f"Pflichtfeld fehlt: {feld}")

    for name, f in felder.items():
        st = f.get("status")
        if st not in STATUS:
            fehler.append(f"{name}: unzulaessiger Status {st!r}")
        if st == "present":
            if f.get("value") in (None, ""):
                fehler.append(f"{name}: Status present ohne Wert")
            if name not in OHNE_EINHEIT and not f.get("unit"):
                fehler.append(f"{name}: numerisches Feld ohne Einheit")
            if not f.get("source"):
                fehler.append(f"{name}: keine Quelle")
            if not f.get("location"):
                fehler.append(f"{name}: keine Fundstelle")
        if st == "not_applicable" and name in PFLICHT[struktur]:
            fehler.append(f"{name}: Pflichtfeld darf nicht not_applicable sein")
        if st == "unverified" and not f.get("source"):
            fehler.append(f"{name}: unverified ohne Quellenangabe")

    # Einheitenkoerrenz innerhalb der Effektstruktur
    einheiten = {f.get("unit") for n, f in felder.items()
                 if f.get("status") == "present" and n not in OHNE_EINHEIT and f.get("unit")}
    if struktur == "mean_sd" and len(einheiten) > 1:
        fehler.append(f"widerspruechliche Einheiten in mean_sd: {sorted(einheiten)}")

    arm = effekt.get("arm")
    if arm not in ARM_WERTE:
        fehler.append(f"unzulaessige Armzuordnung: {arm!r}")
    if struktur == "mean_sd" and arm in ("kontrast_ohne_arm", "not_applicable"):
        fehler.append("mean_sd braucht eine Armzuordnung, hat aber keine")
    if struktur in ("md_se", "or", "f") and arm in ("intervention", "comparator"):
        fehler.append(f"{struktur} ist ein Kontrast und darf keinen Arm tragen")

    return fehler


def feld(wert, einheit, quelle, fundstelle, zitat, status) -> dict:
    return {"value": wert, "unit": einheit, "source": quelle,
            "location": fundstelle, "quote": zitat, "status": status}


def echtdaten() -> list[dict]:
    struktur_ref = struktur_aus_referenz()
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        zeilen = [r for r in csv.DictReader(f, delimiter=";") if r.get("Study_ID")]
    einheiten = {
        "S001/R001": {"unit": "proportion", "sd_c": "percent"},
        "S005/R001": {"unit": "percent", "sd_c": "percent"},
        "S006/R002": {"unit": "scale_5", "sd_c": "scale_5"},
    }
    nicht_belegt = {"S005/R001", "S006/R001", "S006/R002"}
    ergebnis = []
    for z in zeilen:
        ident = f"{z['Study_ID']}/{z['Report_ID']}"
        st = struktur_ref.get(ident, "unbekannt")
        u = einheiten.get(ident, {"unit": "scale_5", "sd_c": "scale_5"})
        felder = {}
        for name in PFLICHT[st]:
            roh = (z.get(name) or "").strip().replace(",", ".")
            if roh == "":
                felder[name] = feld(None, None, None, None, None, "missing")
                continue
            if ident in nicht_belegt:
                status = "unverified"
            else:
                status = "present"
            einheit = None if name in OHNE_EINHEIT else (
                u["sd_c"] if name == "SD_control" else u["unit"])
            if st == "or":
                einheit = "odds_ratio" if name == "odds_ratio" else "dimensionslos"
            if st == "f":
                einheit = "dimensionslos" if name == "F_value" else None
            if st == "md_se":
                einheit = u["unit"]
            felder[name] = feld(float(roh), einheit, "effects_raw.csv",
                                f"Zeile {ident}", z.get(name), status)
        if ident == "S006/R001":
            felder["df"]["status"] = "unresolved"
            felder["df"]["quote"] = "CSV 820; Goldwert mit df=802 reproduzierbar"
        arm = "not_applicable" if st in ("md_se", "or", "f") else "intervention"
        if st == "mean_sd" and ident in ("S005/R001", "S006/R002"):
            arm = "intervention"
        ergebnis.append({"id": ident, "struktur": st, "arm": arm, "felder": felder})
    return ergebnis


def tests() -> list[dict]:
    def gueltig(eff):
        return validiere(eff) == []

    basis = {"id": "T", "struktur": "mean_sd", "arm": "intervention", "felder": {
        "M_treatment": feld(4.17, "scale_5", "paper", "Tab.2", "4.17", "present"),
        "SD_treatment": feld(0.62, "scale_5", "paper", "Tab.2", "0.62", "present"),
        "M_control": feld(4.21, "scale_5", "paper", "Tab.2", "4.21", "present"),
        "SD_control": feld(0.51, "scale_5", "paper", "Tab.2", "0.51", "present"),
        "n_treatment": feld(100, None, "paper", "Tab.2", "100", "present"),
        "n_control": feld(100, None, "paper", "Tab.2", "100", "present")}}
    import copy
    faelle = []
    faelle.append(("1 vollstaendiger gruppenbasierter Effekt", gueltig(basis), True))
    kontrast = {"id": "T2", "struktur": "md_se", "arm": "not_applicable", "felder": {
        "M_diff": feld(0.014, "scale", "paper", "A.11", "0.014", "present"),
        "SE_diff": feld(0.017, "scale", "paper", "A.11", "0.017", "present")}}
    faelle.append(("2 Kontrast ohne Armzuordnung", gueltig(kontrast), True))
    o = copy.deepcopy(basis)
    o["felder"]["M_treatment"]["unit"] = None
    faelle.append(("3 fehlende Einheit", not gueltig(o), True))
    o = copy.deepcopy(basis)
    o["felder"]["SD_control"]["status"] = "not_applicable"
    faelle.append(("4 Pflichtfeld nicht anwendbar", not gueltig(o), True))
    o = copy.deepcopy(basis)
    o["arm"] = "unresolved"
    faelle.append(("5 ungeklaerte Armzuordnung", gueltig(o), True))
    o = copy.deepcopy(basis)
    o["felder"]["M_treatment"]["source"] = None
    faelle.append(("6 fehlende Quelle", not gueltig(o), True))
    o = copy.deepcopy(basis)
    o["felder"]["SD_control"]["unit"] = "percent"
    faelle.append(("7 widersprechende Einheiten", not gueltig(o), True))
    o = copy.deepcopy(basis)
    o["struktur"] = "md_se"
    o["arm"] = "not_applicable"
    faelle.append(("8 falsche Effektstruktur", not gueltig(o), True))
    return [{"name": n, "ok": ist == soll} for n, ist, soll in faelle]


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    effekte = echtdaten()
    bericht = []
    for e in effekte:
        fehler = validiere(e)
        zaehl = {}
        for f in e["felder"].values():
            zaehl[f["status"]] = zaehl.get(f["status"], 0) + 1
        bericht.append({"id": e["id"], "struktur": e["struktur"], "arm": e["arm"],
                        "pflichtfelder": len(PFLICHT[e["struktur"]]),
                        "status_zaehlung": zaehl, "fehler": fehler})
        print(f"{e['id']:<12} {e['struktur']:<8} arm={e['arm']:<14} "
              f"pflicht={len(PFLICHT[e['struktur']])} {zaehl} "
              f"{'OK' if not fehler else 'FEHLER: ' + '; '.join(fehler)}")

    t = tests()
    print(f"\nSynthetische Tests: {sum(1 for x in t if x['ok'])}/8")
    for x in t:
        print(f"  {'OK  ' if x['ok'] else 'FAIL'} {x['name']}")

    gesamt = {}
    for e in effekte:
        for f in e["felder"].values():
            gesamt[f["status"]] = gesamt.get(f["status"], 0) + 1
    ergebnis = {"pflichtfelder": PFLICHT, "effekte": bericht,
                "status_gesamt": gesamt, "tests": t}
    (ZIEL / "schema.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nStatus gesamt:", gesamt)
    print("geschrieben:", ZIEL / "schema.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
