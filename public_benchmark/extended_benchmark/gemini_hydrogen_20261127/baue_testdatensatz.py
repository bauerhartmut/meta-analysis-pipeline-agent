#!/usr/bin/env python3
"""Friert den Testdatensatz ein, auf dem GLM 5.3 komplett daneben lag.

Auswahlregel (deterministisch, aus dem vorhandenen Vergleich gerechnet, nicht
von Hand gesetzt):

* Record stammt aus ``yun_full/records/yun699.jsonl``.
* Im P5-Lauf ``yun699_p5_24000_20261118`` hat GLM 5.3 Zellen geliefert
  (``p5.zellen > 0``) — der Record ist also beantwortet, nicht abgebrochen.
* **Kein einziger Treffer**: ``p5.tp == 0``.
* Auch der 8k-Referenzlauf ``yun699_8000_alle_20261117`` hat 0 TP.
* Mindestens eine Goldzelle (``yun2024:653`` hat keine und ist nicht bewertbar).

Records ohne Antwort (``length_ohne_ergebnis``, 33 Stueck im P5-Lauf) sind
bewusst **nicht** enthalten: dort ist die Fehlmenge Verfuegbarkeit, nicht eine
falsche Aussage. Der Datensatz misst "GLM liest die Tabelle und bindet jede
Zahl falsch", nicht "GLM kommt nicht zum Antworten".

Ergebnis: ``testset_glm_null.jsonl`` (Records unveraendert, Gold inklusive)
und ``testset_meta.json`` (Auswahlregel, GLM-Zahlen je Record, Hashes).
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
REPO = BENCH.parents[1]

RECORDS = BENCH / "yun_full" / "records" / "yun699.jsonl"
VERGLEICH = BENCH / "analysis" / "glm53_p5_vergleich_20261120" / "vergleich_20261120.json"
OUT_RECORDS = HERE / "testset_glm_null.jsonl"
OUT_META = HERE / "testset_meta.json"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    vergleich = json.loads(VERGLEICH.read_text(encoding="utf-8"))
    auswahl = {
        record_id: row
        for record_id, row in vergleich["records"].items()
        if row.get("goldzellen", 0) > 0
        and (row.get("p5") or {}).get("zellen", 0) > 0
        and (row.get("p5") or {}).get("tp", 0) == 0
        and (row.get("glm") or {}).get("tp", 0) == 0
    }

    records = [
        json.loads(line)
        for line in RECORDS.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    by_id = {record["record_id"]: record for record in records}
    fehlend = sorted(set(auswahl) - set(by_id))
    if fehlend:
        print(f"FEHLER: im Vergleich, aber nicht in {RECORDS.name}: {fehlend}")
        return 2

    chosen = [by_id[record_id] for record_id in sorted(auswahl)]
    OUT_RECORDS.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in chosen),
        encoding="utf-8",
    )

    goldzellen = sum(len(record["gold"]["cells"]) for record in chosen)
    meta = {
        "erstellt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "zweck": (
            "Kleiner Testdatensatz aus Records, auf denen GLM 5.3 im P5-Lauf "
            "Zellen geliefert und keinen einzigen Goldwert getroffen hat."
        ),
        "auswahlregel": "p5.zellen > 0 AND p5.tp == 0 AND glm.tp == 0",
        "quellen": {
            "records": str(RECORDS.relative_to(REPO)),
            "records_sha256": sha256(RECORDS),
            "vergleich": str(VERGLEICH.relative_to(REPO)),
            "vergleich_sha256": sha256(VERGLEICH),
        },
        "testset": {
            "datei": OUT_RECORDS.name,
            "sha256": sha256(OUT_RECORDS),
            "records": len(chosen),
            "goldzellen": goldzellen,
            "dokumente": sorted({record["document"]["id"] for record in chosen}),
        },
        "glm_referenz": {
            "modell": "gwdg/glm-5.3",
            "lauf_8000": "runs/yun699_8000_alle_20261117",
            "lauf_p5_24000": "runs/yun699_p5_24000_20261118",
            "tp": 0,
            "fp": sum(row["p5"]["fp"] for row in auswahl.values()),
            "fn": sum(row["p5"]["fn"] for row in auswahl.values()),
            "zellen": sum(row["p5"]["zellen"] for row in auswahl.values()),
            "records_ohne_antwort_ausgeschlossen": sum(
                1
                for row in vergleich["records"].values()
                if (row.get("p5") or {}).get("fehlerklasse") == "length_ohne_ergebnis"
            ),
        },
        "records": {
            record_id: {
                "goldzellen": row["goldzellen"],
                "outcome": by_id[record_id]["context"].get("outcome"),
                "dokument": by_id[record_id]["document"]["id"],
                "glm_8000_fehlerklasse": row["glm"]["fehlerklasse"],
                "glm_8000_zellen": row["glm"]["zellen"],
                "glm_p5_zellen": row["p5"]["zellen"],
                "glm_p5_tp": row["p5"]["tp"],
                "glm_p5_fp": row["p5"]["fp"],
                "glm_p5_fn": row["p5"]["fn"],
                "glm_p5_klassen": row["p5"]["klassen"],
            }
            for record_id, row in sorted(auswahl.items())
        },
    }
    OUT_META.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"{len(chosen)} Records, {goldzellen} Goldzellen, "
        f"{len(meta['testset']['dokumente'])} Dokumente -> {OUT_RECORDS.name}"
    )
    print(f"sha256(testset) = {meta['testset']['sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
