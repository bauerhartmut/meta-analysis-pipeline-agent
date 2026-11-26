"""Erzeugt die Tabellen des V2.2-J-Berichts aus den Rohdaten (keine Handabschrift)."""
from __future__ import annotations
import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RUN = REPO / "public_benchmark/extended_benchmark/runs/v22j_diag/predictions.jsonl"

KATEGORIE = {
    # Zahl steht nicht im gelieferten Text (Prosa ohne Zahlen, nur p-Wert, Figur,
    # fehlende Tabelle, nicht pro Arm getrennt).
    "yun2024:8": "K1", "yun2024:9": "K1", "yun2024:137": "K1", "yun2024:167": "K1",
    "yun2024:168": "K1", "yun2024:268": "K1", "yun2024:269": "K1", "yun2024:321": "K1",
    "yun2024:322": "K1", "yun2024:323": "K1", "yun2024:387": "K1", "yun2024:388": "K1",
    "yun2024:392": "K1", "yun2024:393": "K1", "yun2024:394": "K1", "yun2024:395": "K1",
    "yun2024:402": "K1", "yun2024:407": "K1", "yun2024:473": "K1", "yun2024:688": "K1",
    # Nur aus anderen Zahlen berechenbar; der Prompt verbietet Rechnen.
    "yun2024:216": "K2", "yun2024:270": "K2", "yun2024:271": "K2", "yun2024:273": "K2",
    # Berichtete Statistik passt nicht auf das Zellschema (Koeffizienten, F, p).
    "yun2024:319": "K3", "yun2024:320": "K3", "yun2024:324": "K3",
}
SATZ = {
    "K1": "Die Zelle steht so nicht im Text; das Modell omittet regelkonform.",
    "K2": "Die Zahl ist nur aus anderen Angaben berechenbar; der Prompt verbietet das Rechnen.",
    "K3": "Berichtet sind Koeffizienten bzw. Teststatistiken, fuer die es kein Feld gibt.",
}


def kurz(t: str, n: int = 300) -> str:
    t = re.sub(r"\s+", " ", t or "").strip()
    t = t.replace("|", "/")
    return t[-n:]


def main() -> int:
    faelle = json.loads((OUT / "v22j_auswertung.json").read_text(encoding="utf-8"))["faelle"]
    rows = {json.loads(l)["record_id"]: json.loads(l)
            for l in RUN.read_text(encoding="utf-8").splitlines() if l.strip()}
    zeilen = []
    for f in faelle:
        if not f["leer_geblieben"]:
            continue
        kat = KATEGORIE[f["record_id"]]
        zeilen.append(
            f"| {f['record_id'].replace('yun2024:', '')} | {f['split'][:4]} | {f['goldzellen']} | "
            f"{f['reasoning_chars']} | {kat}: {SATZ[kat]} | \"{kurz(rows[f['record_id']].get('reasoning_text'))}\" |"
        )
    (OUT / "tab_phase1.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("\n".join(zeilen))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
