"""Auftrag P1, Auswertung: Kandidaten gegen die eingefrorene Zellenliste.

GETRENNTES SCORING. Dieses Skript liest die Referenzwerte aus
`v22o_ableitbarkeit/v22o_b_berechenbarkeit.json` (196 Zellen) und vergleicht
sie mit den Kandidaten aus `v22p_01_kandidaten.py`. Die Extraktion selbst
(`xmlkandidaten/`) kennt keine Referenzwerte - das prueft ein Test.

Gemessen wird nur Struktur: steht die Zahl ueberhaupt als Kandidat im Dokument,
und traegt der Kandidat eine Header-Kette mit Statistik-Label? Keine
Arm-/Outcome-Zuordnung.
"""
from __future__ import annotations
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
ZELLEN = REPO / "analysis/regression_v2_b6g_20261124/v22o_ableitbarkeit/v22o_b_berechenbarkeit.json"
VOLL = REPO / "public_benchmark/extended_benchmark/runs/v22p_01_kandidaten.jsonl"


def nahe(a: float, b: float) -> bool:
    return abs(a - b) <= 1e-9 * max(1.0, abs(b))


def main() -> int:
    index: dict[str, list[dict]] = defaultdict(list)
    with VOLL.open(encoding="utf-8") as fh:
        for zeile in fh:
            k = json.loads(zeile)
            index[k["dokument"]].append(k)

    zellen = json.loads(ZELLEN.read_text(encoding="utf-8"))["zeilen"]

    def pruefe(zelle: dict) -> dict:
        wert = zelle["gold_value"]
        try:
            wert = float(wert)
        except (TypeError, ValueError):
            return {"gefunden": None}
        treffer = [k for k in index.get(zelle["dokument_id"], []) if nahe(k["zahl"], wert)]
        return {
            "gefunden": bool(treffer),
            "mit_headerkette": any(k["header_kette"] for k in treffer),
            "mit_statistik_label": any(k["hat_statistik_label"] for k in treffer),
            "anzahl_treffer": len(treffer),
            "beispiel": {
                "tabelle": treffer[0]["tabelle_id"], "zeile": treffer[0]["zeile"],
                "spalte": treffer[0]["spalte"], "header_kette": treffer[0]["header_kette"],
                "zelltext": treffer[0]["zelltext"][:120],
            } if treffer else None,
        }

    def quote(auswahl: list[dict]) -> dict:
        ergebnis = [pruefe(z) for z in auswahl]
        messbar = [e for e in ergebnis if e["gefunden"] is not None]
        gefunden = sum(1 for e in messbar if e["gefunden"])
        return {
            "zellen": len(auswahl),
            "messbar": len(messbar),
            "im_xml_als_kandidat": gefunden,
            "recall": round(gefunden / len(messbar), 4) if messbar else 0.0,
            "davon_mit_headerkette": sum(1 for e in messbar if e["gefunden"] and e["mit_headerkette"]),
            "davon_mit_statistik_label": sum(1 for e in messbar if e["gefunden"] and e["mit_statistik_label"]),
            "dokumente": len({z["dokument_id"] for z in auswahl}),
        }

    pruefset = [z for z in zellen if z["status"] == "vorhanden_im_text"]
    abgeleitet = [z for z in zellen if z["status"] == "derived"]
    rest = [z for z in zellen if z["status"] not in ("vorhanden_im_text", "derived")]

    # P0-Eingaben: steht der SE-Wert der 20 Ableitungen als Kandidat mit SE-Label?
    paar = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)")
    p0_eingaben = []
    for z in abgeleitet:
        zelltext = z["fundstelle"].split(" | ")[-1]
        m = paar.search(zelltext)
        if not m:
            p0_eingaben.append({"record_id": z["record_id"], "se": None, "gefunden": False})
            continue
        se = float(m.group(2).replace(",", "."))
        treffer = [k for k in index.get(z["dokument_id"], [])
                   if nahe(k["zahl"], se) and any("SE" in teil.upper() and "SD" not in teil.upper()
                                                   for teil in k["header_kette"])]
        p0_eingaben.append({
            "record_id": z["record_id"], "se": se, "gefunden": bool(treffer),
            "kandidat": {"tabelle": treffer[0]["tabelle_id"], "zeile": treffer[0]["zeile"],
                         "spalte": treffer[0]["spalte"], "header_kette": treffer[0]["header_kette"]}
            if treffer else None,
        })

    ergebnis = {
        "zweck": "P1-Strukturmetriken; liest Referenzwerte nur hier, nie in der Extraktion",
        "kandidaten_gesamt": sum(len(v) for v in index.values()),
        "dokumente_mit_kandidaten": len(index),
        "pruefset_46": quote(pruefset),
        "p0_anker_20": quote(abgeleitet),
        "uebrige_130": quote(rest),
        "alle_196": quote(zellen),
        "je_feld": {
            feld: quote([z for z in zellen if z["field"] == feld])
            for feld in sorted({z["field"] for z in zellen})
        },
        "p0_eingaben_se": {
            "zellen": len(p0_eingaben),
            "als_kandidat_mit_se_label": sum(1 for e in p0_eingaben if e["gefunden"]),
            "zeilen": p0_eingaben,
        },
        "beispiele_pruefset": [
            dict(zelle_id=f"{z['record_id']}/{z['field']}", gold=z["gold_value"], **pruefe(z))
            for z in pruefset[:6]
        ],
    }
    (OUT / "v22p_01_pruefset.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    for name in ("pruefset_46", "p0_anker_20", "uebrige_130", "alle_196"):
        print(name, ergebnis[name])
    print("p0_eingaben_se", {k: v for k, v in ergebnis["p0_eingaben_se"].items() if k != "zeilen"})
    print("\nje Feld:")
    for feld, q in ergebnis["je_feld"].items():
        print(f"  {feld:32} {q}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
