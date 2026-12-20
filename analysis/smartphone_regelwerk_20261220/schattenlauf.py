"""Schattenlauf: Regelwerk auf allen 109 Volltexten, nur lesend.

Ausgabe: <ziel>/audit.jsonl (ein Eintrag je Studie und Regel),
<ziel>/entscheidungen.csv, <ziel>/ueberschneidungen.json.
Aufruf: python schattenlauf.py <ziel>
"""
import csv
import glob
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, ".")
from research_agent.meta import regelwerk as rw

HIER = Path(__file__).parent
LAUF = Path(glob.glob("data/projekte/smartphone-sucht-und-schlafqualitaet/laeufe/20261219_231601")[0])
ziel = HIER / sys.argv[1]
ziel.mkdir(exist_ok=True)
pubmed = json.loads((HIER / "status_pubmed.json").read_text(encoding="utf-8"))
review = json.loads((LAUF / "berichte/review.json").read_text(encoding="utf-8"))
alt = {z["pmcid"]: z for z in review["zeilen"] if z["entscheidung"] != "human_rejected"}
gelesen = {g["pmcid"] for g in json.loads((LAUF / "berichte/lauf.json").read_text(encoding="utf-8"))["gatekeeper"] if g["eingeschlossen"]}
code = hashlib.sha256(Path(rw.__file__).read_bytes()).hexdigest()[:16]
zeit = datetime.now(timezone.utc).isoformat(timespec="seconds")

ergebnis = {}
with (ziel / "audit.jsonl").open("w", encoding="utf-8", newline="\n") as f:
    for p in sorted((LAUF / "fulltext").glob("PMC*.txt")):
        xml = p.with_suffix(".xml").read_text(encoding="utf-8")
        e = ergebnis[p.stem] = rw.beurteile(xml, pubmed[p.stem])
        for b in e["befunde"]:
            f.write(json.dumps({"zeit": zeit, "regelwerk": rw.VERSION, "code_sha": code, "pmcid": p.stem,
                                "text_sha": hashlib.sha256(xml.encode()).hexdigest()[:16],
                                **{k: v for k, v in b.items() if k != "funde"}}, ensure_ascii=False) + "\n")
        f.write(json.dumps({"zeit": zeit, "regelwerk": rw.VERSION, "code_sha": code, "pmcid": p.stem, "regel": "gesamt",
                            "urteil": e["urteil"], "grund": "; ".join(e["gruende"]), "menschliche_freigabe": "nötig"}, ensure_ascii=False) + "\n")


def vorher(p):
    if p in alt:
        return f"gepoolt r={alt[p]['effect']} n={alt[p]['n']}"
    return "gelesen, nicht gepoolt" if p in gelesen else "nicht gelesen"


def aenderung(p, e):
    if p in alt:
        if e["urteil"] == rw.AUSSCHLUSS:
            return "würde ausgeschlossen"
        if e["urteil"] == rw.UNSICHER:
            return "würde zurückgestellt"
        teile = []
        if abs(float(e["r"][0]) - alt[p]["effect"]) > 0.005:
            teile.append("r geändert")
        if e["n"] != alt[p]["n"]:
            teile.append("n geändert")
        if e["urteil"] == rw.SPEARMAN:
            teile.append("getrennt (Spearman)")
        return ", ".join(teile) or "unverändert"
    return {"kandidat": "neuer Kandidat", rw.UNSICHER: "neu, ungeklärt"}.get(e["urteil"].split("_")[0] if e["urteil"].startswith("kandidat") else e["urteil"], "bleibt draußen")


with (ziel / "entscheidungen.csv").open("w", encoding="utf-8", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("pmcid vorher urteil aenderung status population r korrelationsart n hoher_wert gruende menschliche_freigabe".split())
    for p, e in ergebnis.items():
        w.writerow([p, vorher(p), e["urteil"], aenderung(p, e), e["status"], e["population"], "; ".join(e["r"]), e["art"], e["n"] or "",
                    e["hoch"], " | ".join(e["gruende"]), e["menschliche_freigabe"]])
kreis = {p: {**e["merkmale"], "n": e["n"]} for p, e in ergebnis.items() if e["r"] and e["urteil"] != rw.AUSSCHLUSS}
paare = rw.ueberschneidungen(kreis)
(ziel / "ueberschneidungen.json").write_text(json.dumps(paare, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    from collections import Counter
    print(len(ergebnis), "Volltexte", Counter(e["urteil"] for e in ergebnis.values()))
    print(Counter(aenderung(p, e) for p, e in ergebnis.items()))
    print("Überschneidungen gemeldet:", len(paare))
