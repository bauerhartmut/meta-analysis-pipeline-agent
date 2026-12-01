#!/usr/bin/env python3
"""Phase 22: Testsatz mit bekannten Fehlerfaellen.

Jeder Fall ist ein kleiner Kandidatensatz zu einem festen Vertrag. Geprueft
wird, ob der Validator den Fehler mit dem erwarteten Code abweist - und ob
die Positivkontrolle durchgeht.
"""

from __future__ import annotations

import json
from pathlib import Path

from phase22_kern import (BASIS, STATISTIK, auswaehlen, kandidaten_bauen,
                          konstruiere, resolver, validator)

ZIEL = BASIS / "phase22_architektur"

VERTRAG = {
    "id": "TEST", "zielgroesse": "policy support", "zeitpunkt": "post",
    "treatment": "AI", "control": "Human", "kontrast": "AI vs. Human",
    "zeilenlabel_soll": "Policy Support", "tabelle_soll": "Table 2 (S. 7)",
    "methode": "mean_sd",
    "benoetigt": ["M_treatment", "SD_treatment", "n_treatment",
                  "M_control", "SD_control", "n_control"],
    "erlaubte_statistik": ["M", "SD", "n"],
    "zulaessige_herkunft": ["berichtet"],
    "vollstaendig": True, "fehlende_angaben": [],
}


def k(feld, wert, spalte, zeile="Policy Support", zeitpunkt="post",
      herkunft="berichtet", einheit="1-5"):
    return {"id": "TEST#", "effekt": "TEST", "feld": feld,
            "statistik": STATISTIK.get(feld, "unbekannt"),
            "wert": wert, "einheit": einheit, "tabelle": "Table 2",
            "zeile": zeile, "spalte": spalte, "zeitpunkt": zeitpunkt,
            "herkunft": herkunft}


def vollstaendig(**abweichung):
    """Kohaerentes Paar; Abweichungen werden je Feld ueberschrieben."""
    basis = {
        "M_treatment": k("M_treatment", 4.21, "AI M (SD)"),
        "SD_treatment": k("SD_treatment", 0.51, "AI M (SD)"),
        "n_treatment": k("n_treatment", 343, "AI M (SD)", einheit="n"),
        "M_control": k("M_control", 4.17, "Human M (SD)"),
        "SD_control": k("SD_control", 0.62, "Human M (SD)"),
        "n_control": k("n_control", 343, "Human M (SD)", einheit="n"),
    }
    basis.update(abweichung)
    return list(basis.values())


def prüfe(name, kandidaten, erwartet, muss_freigeben=False):
    res = resolver(kandidaten, VERTRAG)
    aus = auswaehlen(kandidaten, VERTRAG, res)
    urteil = validator(kandidaten, VERTRAG, res, aus)
    effekt = konstruiere(VERTRAG, urteil, aus)
    ok = (urteil["freigabe"] is True) if muss_freigeben else (
        urteil["freigabe"] is False and erwartet in urteil["codes"])
    return {"fall": name, "erwartet": "freigabe" if muss_freigeben else erwartet,
            "bestanden": ok, "freigabe": urteil["freigabe"],
            "codes": urteil["codes"], "effekt": effekt,
            "resolver": res["status"]}


def t10():
    """Kohaerentes Paar, aber aus einer anderen Tabelle."""
    basis = vollstaendig()
    for x in basis:
        x["tabelle"] = "Table 3"
    return prüfe("T10 kohaerentes Paar aus falscher Tabelle", basis,
                 "V16_tabelle_widerspruch")


def t12():
    """Der echte Vertragsbau fuer S002 muss den Kontrollarm sauber schneiden."""
    from phase22_kern import lade_schema, lade_v4, vertrag_bauen
    v4, sch = lade_v4(), lade_schema()
    v = vertrag_bauen("S002/R001", v4["effekte"]["S002/R001"], sch["S002/R001"])
    ok = v["treatment"] == "Chatbot" and v["control"] == "Human"
    return {"fall": "T12 vertrag_bauen: S002-Arm ohne Fliesstext",
            "erwartet": "Chatbot | Human", "bestanden": ok,
            "freigabe": None,
            "codes": [f"{v['treatment']} | {v['control']}"],
            "effekt": None, "resolver": None}


def t14():
    """M_diff aus dem richtigen Kontrast, SE_diff aus der Placebo-Spalte."""
    v = dict(VERTRAG, treatment="Chatbot", control="Human", methode="md_se",
             benoetigt=["M_diff", "SE_diff"], erlaubte_statistik=["diff", "SE"],
             zeilenlabel_soll="Scale DVs")
    ks = [dict(k("M_diff", 0.014, "Chatbot vs. Human"), statistik="diff",
               zeile="Scale DVs"),
          dict(k("SE_diff", 0.020, "Chatbot vs. Placebo"), statistik="SE",
               zeile="Scale DVs")]
    res = resolver(ks, v)
    aus = auswaehlen(ks, v, res)
    urteil = validator(ks, v, res, aus)
    effekt = konstruiere(v, urteil, aus)
    return {"fall": "T14 M_diff und SE_diff aus verschiedenen Spalten",
            "erwartet": "V2_feld_fehlt", "bestanden": not urteil["freigabe"]
            and "V2_feld_fehlt" in urteil["codes"],
            "freigabe": urteil["freigabe"], "codes": urteil["codes"],
            "effekt": effekt, "resolver": res["status"]}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    faelle = [
        prüfe("T0 Positivkontrolle: kohaerentes Paar", vollstaendig(), "", True),

        prüfe("T1 richtige Zahl, falscher Endpunkt",
              vollstaendig(M_treatment=k("M_treatment", 4.21, "AI M (SD)",
                                         zeile="Transportation"),
                           SD_treatment=k("SD_treatment", 0.51, "AI M (SD)",
                                          zeile="Transportation")),
              "V4_endpunkt_widerspruch"),

        prüfe("T2 richtige Zahl, falscher Arm",
              vollstaendig(M_treatment=k("M_treatment", 4.21, "Human M (SD)"),
                           SD_treatment=k("SD_treatment", 0.51, "Human M (SD)"),
                           n_treatment=k("n_treatment", 343, "Human M (SD)", einheit="n")),
              "V6_arm_widerspruch"),

        prüfe("T3 richtige Tabelle, falscher Kontrast",
              vollstaendig(M_treatment=k("M_treatment", 4.21, "Chatbot vs. Placebo"),
                           SD_treatment=k("SD_treatment", 0.51, "Chatbot vs. Placebo"),
                           n_treatment=k("n_treatment", 343, "Chatbot vs. Placebo",
                                         einheit="n")),
              "V6_arm_widerspruch"),

        prüfe("T4 richtiger Statistiktyp, falscher Zeitpunkt",
              vollstaendig(M_treatment=k("M_treatment", 4.21, "AI M (SD)", zeitpunkt="pre")),
              "V5_zeitpunkt_widerspruch"),

        prüfe("T5 richtige Mittelwerte, SD aus anderer Zeile",
              vollstaendig(SD_treatment=k("SD_treatment", 0.51, "AI M (SD)",
                                          zeile="Transportation")),
              "V8_zeilen_inkohaerent"),

        prüfe("T6 F-Wert vorhanden, obwohl mean_sd noetig",
              [k("F_value", 13.42, "Message Source", zeile="Counterarguing", einheit=None),
               k("df", "1,343", "Message Source", zeile="Counterarguing", einheit=None)],
              "V7_statistiktyp_falsch"),

        prüfe("T7 SE abgeleitet, obwohl nur berichtet zulaessig",
              vollstaendig(SD_treatment=k("SD_treatment", 0.51, "AI M (SD)",
                                          herkunft="abgeleitet")),
              "V3_herkunft_nicht_berichtet"),

        # T9 ist der Bypass-Test: ein zweiter M_treatment-Wert in derselben
        # Spalte darf nicht stillschweigend den ersten ersetzen.
        prüfe("T9 doppelter Wert fuer dasselbe Pflichtfeld",
              vollstaendig() + [k("M_treatment", 9.99, "AI M (SD)")],
              "V14_mehrdeutig"),

        t10(),

        prüfe("T11 Wert nicht lesbar statt Absturz",
              vollstaendig(M_treatment=k("M_treatment", None, "AI M (SD)")),
              "V17_wert_unlesbar"),

        # T13/T14 sind die Sonden aus dem dritten Audit: Armtausch und
        # Cross-Arm-Paar erzeugten vorher einen Effekt mit falschem Vorzeichen.
        prüfe("T13 Arme vertauscht",
              vollstaendig(M_treatment=k("M_treatment", 4.21, "Human M (SD)"),
                           M_control=k("M_control", 4.17, "AI M (SD)")),
              "V18_armspalte_fehlt"),
    ]

    # T8 prueft den Resolver selbst, nicht den Validator: die drei echten
    # Spaltenkoepfe aus S002 Tabelle A.10 (S002.txt:1025-1026).
    s002_vertrag = dict(VERTRAG, treatment="Chatbot", control="Human",
                        kontrast="Chatbot vs. Human", methode="md_se",
                        benoetigt=["M_diff", "SE_diff"],
                        erlaubte_statistik=["diff", "SE"],
                        zeilenlabel_soll="Scale DVs")
    kopfzeilen = [{"spalte": s} for s in
                  ("Chatbot vs. Placebo", "Human vs. Placebo", "Chatbot vs. Human")]
    r = resolver(kopfzeilen, s002_vertrag)
    t8 = {"fall": "T8 Resolver: Kontrastspalte statt Placebo",
          "erwartet": "aufgeloest + Chatbot vs. Human",
          "bestanden": (r["status"] == "aufgeloest"
                        and r["passende_kontrastspalten"] == ["chatbot vs. human"]
                        and "chatbot vs. placebo" in r["fremde_kontraste"]),
          "freigabe": None, "codes": [r["status"]], "effekt": None,
          "resolver": r["status"],
          "zuordnung": r["zuordnung"], "fremde_kontraste": r["fremde_kontraste"],
          "passende_kontrastspalten": r["passende_kontrastspalten"]}
    faelle.append(t8)
    faelle.append(t12())
    faelle.append(t14())

    # T15: derselbe Kandidatensatz einmal und doppelt muss gleich entscheiden.
    # Zwei Prompts (Struktur, Werte) nennen dieselben Zellen; ohne Dedupe
    # kippt ein perfekter Satz in V14.
    roh = [
        {"feld": "M_treatment", "wert": "4.21", "spalte": "AI", "zeile": "Policy Support",
         "einheit": "Skala", "tabelle": "Table 2", "zeitpunkt": "post", "herkunft": "berichtet"},
        {"feld": "SD_treatment", "wert": "0.51", "spalte": "AI", "zeile": "Policy Support",
         "einheit": "Skala", "tabelle": "Table 2", "zeitpunkt": "post", "herkunft": "berichtet"},
        {"feld": "n_treatment", "wert": "343", "spalte": "AI", "zeile": "Policy Support",
         "einheit": "n", "tabelle": "Table 2", "zeitpunkt": "post", "herkunft": "berichtet"},
        {"feld": "M_control", "wert": "4.17", "spalte": "Human", "zeile": "Policy Support",
         "einheit": "Skala", "tabelle": "Table 2", "zeitpunkt": "post", "herkunft": "berichtet"},
        {"feld": "SD_control", "wert": "0.62", "spalte": "Human", "zeile": "Policy Support",
         "einheit": "Skala", "tabelle": "Table 2", "zeitpunkt": "post", "herkunft": "berichtet"},
        {"feld": "n_control", "wert": "343", "spalte": "Human", "zeile": "Policy Support",
         "einheit": "n", "tabelle": "Table 2", "zeitpunkt": "post", "herkunft": "berichtet"},
    ]
    einzeln = kandidaten_bauen("T15", roh)
    doppelt = kandidaten_bauen("T15", roh + roh)
    u1 = validator(einzeln, VERTRAG, resolver(einzeln, VERTRAG),
                   auswaehlen(einzeln, VERTRAG, resolver(einzeln, VERTRAG)))
    u2 = validator(doppelt, VERTRAG, resolver(doppelt, VERTRAG),
                   auswaehlen(doppelt, VERTRAG, resolver(doppelt, VERTRAG)))
    faelle.append({"fall": "T15 Duplikate: einmal und doppelt gleich",
                   "erwartet": "6 Kandidaten, beide freigabe",
                   "bestanden": (len(einzeln) == 6 and len(doppelt) == 6
                                 and u1["freigabe"] and u2["freigabe"]),
                   "freigabe": u2["freigabe"], "codes": u2["codes"], "effekt": None})

    bestanden = sum(1 for f in faelle if f["bestanden"])
    ergebnis = {"phase": 22, "tests": len(faelle), "bestanden": bestanden,
                "fehlgeschlagen": len(faelle) - bestanden, "faelle": faelle}
    (ZIEL / "tests.json").write_text(json.dumps(ergebnis, ensure_ascii=False, indent=2),
                                     encoding="utf-8")

    for f in faelle:
        print(f"{'OK ' if f['bestanden'] else 'FEHL'} {f['fall']:<52} "
              f"erwartet={f['erwartet']:<30} codes={','.join(f['codes']) or '-'}")
    print(f"\n{bestanden}/{len(faelle)} bestanden")
    return 0 if bestanden == len(faelle) else 1


if __name__ == "__main__":
    raise SystemExit(main())
