"""Vergleicht die Urteile von Pruefer A und B, erst wenn beide fertig sind.

Keine Mehrheitsentscheidung, keine Freigabe, keine Berechnung von Effekten.
Aufruf: python vergleichen.py <pruefer_A_fertig.json> <pruefer_B_fertig.json> [Zielordner]
"""
import csv
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).parent
sys.path.insert(0, str(HIER))
from festlegung import GRUPPE, PRUEFFRAGEN

FRAGEN = [k for k, _, _ in PRUEFFRAGEN]
LISTE = Path("analysis/smartphone_pruefliste_20261220/daten.json")
soll = {z["pmcid"]: z for z in json.loads(LISTE.read_text(encoding="utf-8"))["pruefliste_22_vorgemerkt.csv"] if z["pmcid"] not in GRUPPE}


def zahl(text):
    """Zahl, oder None bei 'nicht gefunden'. Alles andere ist ein Fehler."""
    text = str(text).strip()
    return None if text == "nicht gefunden" else float(re.sub("[−–]", "-", text).replace(",", "."))


def lies(pfad, pruefer):
    d = json.loads(Path(pfad).read_text(encoding="utf-8"))
    mangel = []
    if d.get("pruefer") != pruefer:
        mangel.append("Datei gehört zu einem anderen Prüfer")
    if not (d.get("fertig") and d.get("mensch") and d.get("name", "").strip() and d.get("datum")):
        mangel.append("nicht abgeschlossen, oder Name, Datum oder Bestätigung fehlt")
    for p in soll:
        x = d.get("urteile", {}).get(p, {})
        if any(x.get(f) not in ("ja", "nein", "unklar") for f in FRAGEN) or not all(x.get(f) for f in ("eigenes_r", "eigenes_n", "eigene_art", "fundstelle", "ki_gesehen")):
            mangel.append(f"{p} unvollständig")
            continue
        if any(x[f] != "ja" for f in FRAGEN) and not x.get("kommentar", "").strip():
            mangel.append(f"{p} ohne Begründung")
        try:
            zahl(x["eigenes_r"]), zahl(x["eigenes_n"])
        except ValueError:
            mangel.append(f"{p}: r oder n ist keine Zahl")
    return d, [f"Prüfer {pruefer}: {m}" for m in mangel]


def urteil(p, a, b):
    """(Status, Unterschiede, Grund). Jede Abweichung und jedes 'unklar' bleibt ungeklaert."""
    diff = [f"{f}: A {a[f]}, B {b[f]}" for f in (*FRAGEN, "eigene_art") if a[f] != b[f]]
    diff += [f"{f}: A {a[f]}, B {b[f]}" for f in ("eigenes_r", "eigenes_n") if zahl(a[f]) != zahl(b[f])]
    if diff:
        return "ungeklärt", diff, "Prüfer weichen voneinander ab"
    if any(a[f] == "unklar" for f in FRAGEN):
        return "ungeklärt", diff, "beide Prüfer sind unsicher"
    z = soll[p]
    if zahl(a["eigenes_r"]) != zahl(z["r_gedruckt"]) or zahl(a["eigenes_n"]) != z["n"] or a["eigene_art"] != z["korrelationsart"]:
        return "ungeklärt", diff, f"beide lesen etwas anderes als die Prüfliste (r {z['r_gedruckt']}, n {z['n']}, {z['korrelationsart']})"
    if a["haupt"] == "nein":
        return "übereinstimmend nicht geeignet", diff, ""
    if any(a[f] != "ja" for f in FRAGEN):
        return "ungeklärt", diff, "als geeignet bewertet, obwohl eine Einzelfrage mit nein beantwortet ist"
    return "übereinstimmend geeignet", diff, ""


def main(pa, pb, ziel):
    (a, ma), (b, mb) = lies(pa, "A"), lies(pb, "B")
    if not ma + mb and a["name"].strip().lower() == b["name"].strip().lower():
        ma.append("A und B haben denselben Namen")
    if ma + mb:
        raise SystemExit("Kein Vergleich. Erst müssen beide Prüfungen fertig sein:\n" + "\n".join(ma + mb))
    if ziel.exists():
        raise SystemExit(f"{ziel} gibt es schon; nichts überschrieben.")
    ziel.mkdir(parents=True)
    reihen = []
    for p in soll:
        x, y = a["urteile"][p], b["urteile"][p]
        status, diff, grund = urteil(p, x, y)
        inhaltlich = status == "ungeklärt" and (grund.startswith("beide lesen") or any(v[f] != "ja" for v in (x, y) for f in ("wert", "art", "n", "richtung")))
        r = {"pmcid": p, "status": status, "grund": grund, "unterschiede": " | ".join(diff)}
        for f in (*FRAGEN, "eigenes_r", "eigenes_n", "eigene_art", "fundstelle", "kommentar", "ki_gesehen"):
            r[f + "_A"], r[f + "_B"] = x.get(f, ""), y.get(f, "")
        r["autorenkontakt"] = "empfohlen, wenn das Original es nicht klärt" if inhaltlich else ""
        reihen.append({**r, "nachpruefung_original": "", "klaerung": "", "geklaert_von": "", "geklaert_am": ""})
    with (ziel / "vergleich.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(reihen[0]), delimiter=";", lineterminator="\n")
        w.writeheader()
        w.writerows(reihen)
    text = ["# Vergleich der beiden Prüfungen", "", "Keine Mehrheitsentscheidung, keine automatische Freigabe. Jede Abweichung bleibt ungeklärt, bis sie am Original geprüft ist.", "",
            "| Studie | Status | Grund |", "|---|---|---|", *(f"| {r['pmcid']} | {r['status']} | {r['grund']} |" for r in reihen), "", "## Ungeklärte Studien", ""]
    for r in reihen:
        if r["status"] == "ungeklärt":
            z = soll[r["pmcid"]]
            text += [f"### {r['pmcid']}", "", f"- Grund: {r['grund']}", f"- Unterschiede: {r['unterschiede'] or 'keine'}",
                     f"- Begründung A: {r['kommentar_A'] or 'keine'}", f"- Begründung B: {r['kommentar_B'] or 'keine'}",
                     f"- Am Original erneut prüfen: {z['fundstelle']}, {z['link']}", f"- Autorenkontakt: {r['autorenkontakt'] or 'zunächst nicht nötig'}",
                     "- Ergebnis der Nachprüfung:", "- Geklärt von, am:", ""]
    (ziel / "vergleich.md").write_text("\n".join(text).rstrip() + "\n", encoding="utf-8", newline="\n")
    for s in ("übereinstimmend geeignet", "übereinstimmend nicht geeignet", "ungeklärt"):
        print(f"{s}: {sum(r['status'] == s for r in reihen)}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]) if len(sys.argv) > 3 else HIER / "vergleich")
