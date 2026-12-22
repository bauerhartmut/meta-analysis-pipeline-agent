"""Baut den Entwicklungssatz aus den 43 schon gesehenen Studien: fragen.csv, volltexte/ (nur lokal) und referenz.json. Ohne Netz, ohne Modell.

22 Studien Smartphone und Schlaf (Referenz von einer KI gelesen, nicht von einem Menschen bestaetigt) und 21 Studien des Satzes vom 2026-12-21
(Betrag aus der Datei der Metaanalyse, Vorzeichen aus der Zelle). Beide Saetze sind verbraucht: Dieser Lauf zeigt nur, ob der Skill wirkt, und belegt nichts."""
import csv
import json
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
ANALYSE = HIER.parent
WURZEL = ANALYSE.parent
OFFEN = ANALYSE / "validierung_offene_meta_20261221"
sys.path[:0] = [str(WURZEL), str(OFFEN), str(ANALYSE / "skill_benchmark_20261220")]
from gold import GOLD                                            # noqa: E402

SMARTPHONE = WURZEL / "data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2/fulltext"


def main():
    import auswerten_offen as ao
    satz, werte, texte = ao.echte_daten()
    ref21 = ao.referenz(satz, werte, {p: ao.basis.dokument.lade(t) for p, t in texte.items()})
    with open(OFFEN / "fragen.csv", encoding="utf-8", newline="") as f:
        fragen21 = {z["pmcid"]: z for z in csv.DictReader(f, delimiter=";")}
    (HIER / "volltexte").mkdir(exist_ok=True)
    zeilen, referenz = [], {}
    for p, g in sorted(GOLD.items()):
        shutil.copyfile(SMARTPHONE / f"{p}.xml", HIER / "volltexte" / f"{p}.xml")
        zeilen.append({"pmcid": p, "variable_a": g["a"], "variable_b": g["b"], "welle": ""})
        referenz[p] = {"satz": "smartphone", "gruppe": "K1" if g["r"] else "O", "r": g["r"], "offen_ok": g["offen_ok"], "quelle": "KI, nicht von einem Menschen bestätigt"}
    for p, r in sorted(ref21.items()):
        (HIER / "volltexte" / f"{p}.xml").write_text(texte[p], encoding="utf-8")
        zeilen.append({"pmcid": p, "variable_a": fragen21[p]["variable_a"], "variable_b": fragen21[p]["variable_b"], "welle": ""})
        referenz[p] = {"satz": "offen_20261221", "gruppe": "K1" if r["gruppe"] == "K" else "O", "r": r["r"], "strittig": r["strittig"], "quelle": "Betrag aus der Datei der Metaanalyse, Vorzeichen aus der Zelle"}
    assert len(zeilen) == len(referenz) == 43
    with open(HIER / "fragen.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, ["pmcid", "variable_a", "variable_b", "welle"], delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(zeilen)
    (HIER / "referenz.json").write_text(json.dumps(referenz, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(zeilen), "Fragen;", sum(r["gruppe"] == "K1" for r in referenz.values()), "mit gedrucktem Wert,", sum(r["gruppe"] == "O" for r in referenz.values()), "ohne")


if __name__ == "__main__":
    main()
