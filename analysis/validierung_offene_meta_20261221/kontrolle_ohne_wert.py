"""Kontrolle der O-Studien: Steht doch ein Korrelationswert in einer Tabelle, die das Wort Korrelation nirgends nennt?

Vor dem Lauf festgelegt: Eine O-Studie wird strittig (zaehlt weiter im Hauptmass, das Ergebnis ohne sie steht daneben), wenn in irgendeiner Tabelle, gleich
welchen Titels, a) ein zum Paar passendes Feld den Betrag der Datendatei nennt oder b) Variable A sowohl Zeile als auch Spalte beschriftet (Form einer Matrix).
Die Gruppe wird nicht gewechselt. Ausgegeben wird nur ja oder nein, nie ein Wert.
"""
import re
import sys

import auswerten_offen as a

sys.dont_write_bytecode = True


def kontrolle(regeln, d, mass: str, betrag: str) -> tuple:
    alt = regeln.korrelationstabellen
    regeln.korrelationstabellen = lambda d: list(d.tabellen.values())
    try:
        felder = regeln.paarfelder(d, mass)
    finally:
        regeln.korrelationstabellen = alt
    wert = any(regeln.basis.gleich(betrag.lstrip("-"), w.lstrip("-")) for (t, _, _), treffer in felder.items() for (_, z, s), _ in treffer for w in regeln.basis.zahlen(d.tabellen[t].zelle(z, s)))
    matrix = any(any(re.search(regeln.EINSAM, regeln.zeilenname(t, z)) for z in t.datenzeilen())
                 and any(re.search(regeln.EINSAM, regeln.spaltenname(t, s)) for s in range(1, max(map(len, t.gitter)) + 1)) for t in d.tabellen.values())
    return bool(felder), wert, matrix


if __name__ == "__main__":
    import auswahl_erweitert as w
    satz, werte, texte = a.echte_daten()
    for z in satz:
        if z["gruppe"] == "O":
            s = w.SAETZE.get(z["datensatz"], {"muster": w.regeln.EINSAM, "teil": w.regeln.TEILMASS})
            with w.suchwoerter(s):
                feld, wert, matrix = kontrolle(w.regeln, w.regeln.dokument.lade(texte[z["pmcid"]]), z["variable_b"], w.regeln.basis.koeffizient(werte[z["effect_id"]][0]))
            print(z["pmcid"], "| passendes Feld:", "ja" if feld else "nein", "| Betrag der Datei:", "ja" if wert else "nein", "| Matrix:", "ja" if matrix else "nein", "| strittig" if wert or matrix else "")
