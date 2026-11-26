"""V2.2-L 2): Merge der 14 Fallback-Zeilen aus dem Lauf 2 in die V2-Basis.

Basis: predictions_nachzug_20261122.jsonl (699 Zeilen). Ersetzt werden genau die
Zeilen mit fehlerklasse == "length_ohne_ergebnis" durch die Zeilen aus
runs/v22l_fallback/; die uebrigen 685 bleiben unveraendert (nur das Feld
`provenienz` kommt hinzu). Kein Modellaufruf.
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
NEU = REPO / "public_benchmark/extended_benchmark/runs/v22l_fallback/predictions.jsonl"
KLASSE = "length_ohne_ergebnis"
ZIEL = OUT / "predictions_hybrid_v22l.jsonl"


def lies(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def main() -> int:
    basis = lies(BASE)
    neu = {str(z.get("record_id") or ""): z for z in lies(NEU)}
    basis_ids = [str(r.get("record_id") or "") for r in basis]
    if len(basis_ids) != len(set(basis_ids)):
        print("FEHLER: Basis enthaelt doppelte IDs")
        return 1
    ziel_ids = [rid for rid, z in ((str(r.get("record_id") or ""), r) for r in basis)
                if z.get("fehlerklasse") == KLASSE]
    fehlend = sorted(set(ziel_ids) - set(neu))
    ueberzaehlig = sorted(set(neu) - set(ziel_ids))

    gemischt: list[dict] = []
    ersetzt: list[str] = []
    for zeile in basis:
        rid = str(zeile.get("record_id") or "")
        if zeile.get("fehlerklasse") != KLASSE:
            kopie = dict(zeile)
            kopie["provenienz"] = {"quelle": "v2_nachzug_20261122", "reasoning_effort": None}
            gemischt.append(kopie)
            continue
        quelle = neu[rid]
        kopie = dict(quelle)
        kopie["provenienz"] = {
            "quelle": "v22l_fallback",
            "reasoning_effort": (quelle.get("gateway_params") or {}).get("reasoning_effort"),
            "basis_zeile_ersetzt": True,
            "basis_fehlerklasse": zeile.get("fehlerklasse"),
        }
        gemischt.append(kopie)
        ersetzt.append(rid)

    ZIEL.write_text("\n".join(json.dumps(z, ensure_ascii=False) for z in gemischt) + "\n", encoding="utf-8")

    neu_ids = [str(r.get("record_id") or "") for r in gemischt]
    unveraendert = 0
    for alt, jetzt in zip(basis, gemischt):
        if alt.get("fehlerklasse") == KLASSE:
            continue
        ohne_prov = {k: v for k, v in jetzt.items() if k != "provenienz"}
        if json.dumps(ohne_prov, sort_keys=True, ensure_ascii=False) == json.dumps(
            alt, sort_keys=True, ensure_ascii=False
        ):
            unveraendert += 1
    pruefung = {
        "basis_zeilen": len(basis),
        "ausgabe_zeilen": len(gemischt),
        "ids_doppelt": len(neu_ids) - len(set(neu_ids)),
        "ziel_ids": len(ziel_ids),
        "ersetzt": len(ersetzt),
        "ersetzte_ids": sorted(ersetzt),
        "ziel_ids_ohne_neue_zeile": fehlend,
        "neue_ids_ohne_basiszeile": ueberzaehlig,
        "nicht_ersetzte_zeilen_unveraendert": unveraendert,
        "nicht_ersetzte_zeilen_erwartet": len(basis) - len(ziel_ids),
        "provenienz_je_quelle": {
            q: sum(1 for r in gemischt if (r.get("provenienz") or {}).get("quelle") == q)
            for q in ("v2_nachzug_20261122", "v22l_fallback")
        },
    }
    (OUT / "merge_check.json").write_text(json.dumps(pruefung, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(pruefung, ensure_ascii=False))
    ok = (not fehlend and not ueberzaehlig and pruefung["ids_doppelt"] == 0
          and len(ersetzt) == 14 and unveraendert == len(basis) - len(ziel_ids))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
