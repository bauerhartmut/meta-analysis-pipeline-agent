"""V2.2-D a) Hybrid-Merge: 14 length-Zeilen durch Pilotzeilen ersetzen.

Basis: predictions_nachzug_20261122.jsonl (V2). Ersetzt werden genau die Zeilen
mit fehlerklasse == "length_ohne_ergebnis"; die Pilotzeilen kommen aus
runs/v22c_pilot/ und runs/v22c_canary2/ (yun2024:130). Jede Zeile bekommt eine
Provenienz (Quelle, reasoning_effort). Nur lesend ausser den Ausgabedateien
dieses Verzeichnisses. Kein Modellaufruf.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = Path(__file__).resolve().parent
BASE = REPO / "public_benchmark/extended_benchmark/analysis/benchmark_recovery_20261121/predictions_nachzug_20261122.jsonl"
PILOT_FILES = [
    REPO / "public_benchmark/extended_benchmark/runs/v22c_canary2/predictions.jsonl",
    REPO / "public_benchmark/extended_benchmark/runs/v22c_pilot/predictions.jsonl",
]
KLASSE = "length_ohne_ergebnis"
ZIEL = OUT / "predictions_hybrid_v22d.jsonl"


def lies(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    basis = lies(BASE)
    pilot: dict[str, dict] = {}
    herkunft: dict[str, str] = {}
    for pfad in PILOT_FILES:
        for zeile in lies(pfad):
            rid = str(zeile.get("record_id") or "")
            if not rid:
                continue
            if rid in pilot:
                print(f"FEHLER: ID doppelt in Pilotdateien: {rid}")
                return 1
            pilot[rid] = zeile
            herkunft[rid] = pfad.parent.name

    basis_ids = [str(r.get("record_id") or "") for r in basis]
    if len(basis_ids) != len(set(basis_ids)):
        print("FEHLER: Basis enthaelt doppelte IDs")
        return 1

    ziel_ids = [rid for rid, zeile in ((str(r.get("record_id") or ""), r) for r in basis) if zeile.get("fehlerklasse") == KLASSE]
    fehlend = sorted(set(ziel_ids) - set(pilot))
    ueberzaehlig = sorted(set(pilot) - set(ziel_ids))

    gemischt: list[dict] = []
    ersetzt: list[dict] = []
    for zeile in basis:
        rid = str(zeile.get("record_id") or "")
        if zeile.get("fehlerklasse") != KLASSE:
            neu = dict(zeile)
            neu["provenienz"] = {"quelle": "v2_nachzug_20261122", "reasoning_effort": None}
            gemischt.append(neu)
            continue
        quelle = pilot[rid]
        neu = dict(quelle)
        neu["provenienz"] = {
            "quelle": herkunft[rid],
            "reasoning_effort": (quelle.get("gateway_params") or {}).get("reasoning_effort"),
            "basis_zeile_ersetzt": True,
            "basis_fehlerklasse": zeile.get("fehlerklasse"),
        }
        gemischt.append(neu)
        ersetzt.append(rid)

    ZIEL.write_text("\n".join(json.dumps(z, ensure_ascii=False) for z in gemischt) + "\n", encoding="utf-8")

    # Pruefung: alle nicht ersetzten Zeilen byte-gleich (ohne Provenienz-Feld),
    # keine ID doppelt, genau 14 ersetzt.
    neu_ids = [str(r.get("record_id") or "") for r in gemischt]
    unveraendert = 0
    for alt, neu in zip(basis, gemischt):
        if alt.get("fehlerklasse") == KLASSE:
            continue
        ohne_prov = {k: v for k, v in neu.items() if k != "provenienz"}
        if json.dumps(ohne_prov, sort_keys=True, ensure_ascii=False) == json.dumps(alt, sort_keys=True, ensure_ascii=False):
            unveraendert += 1
    pruefung = {
        "basis_zeilen": len(basis),
        "ausgabe_zeilen": len(gemischt),
        "ids_doppelt": len(neu_ids) - len(set(neu_ids)),
        "ziel_ids": len(ziel_ids),
        "ersetzt": len(ersetzt),
        "ersetzte_ids": sorted(ersetzt),
        "pilot_ids_ohne_basiszeile": ueberzaehlig,
        "ziel_ids_ohne_pilotzeile": fehlend,
        "nicht_ersetzte_zeilen_unveraendert": unveraendert,
        "nicht_ersetzte_zeilen_erwartet": len(basis) - len(ziel_ids),
        "provenienz_je_quelle": {q: sum(1 for r in gemischt if (r.get("provenienz") or {}).get("quelle") == q)
                                 for q in ("v2_nachzug_20261122", "v22c_canary2", "v22c_pilot")},
    }
    (OUT / "merge_check.json").write_text(json.dumps(pruefung, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(pruefung, ensure_ascii=False))
    ok = (not fehlend and not ueberzaehlig and pruefung["ids_doppelt"] == 0
          and len(ersetzt) == 14 and unveraendert == len(basis) - len(ziel_ids))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
