"""Schritt 76: Wo gehen die 124 vorhandenen Goldzellen verloren?

Read-only-Diagnose auf dem 662er-Set: fuer jede Goldzelle, die im Material
steht, aber nicht im 14k-Input, wird der Weg rekonstruiert:

- Tabelle: in einer Tabelle des Dokuments, aber nicht ausgewaehlt (Budget/Groesse)
- Absatz: im Fliesstext, aber nicht ausgewaehlt (kein Zielbegriff, 16er-Limit,
  Restbudget)
- sonst: im Material, aber in keiner der beiden Quellen exakt gefunden

Die Diagnose liest Goldwerte nur zum Zaehlen der Luecken; sie steuert keine
Auswahl. Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import jats_eingabe as E  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
SET = AUS / "yun662_volltext_set.json"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S73 = _modul("yun73", "73_yun662_volltext_set.py")


def in_text(text: str, wert: float) -> bool:
    return S73.treffer(text, f"{float(wert):g}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    args = parser.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    manifest = json.loads(SET.read_text(encoding="utf-8"))
    records = {r["record_id"]: r for r in S73.lade(S73.RECORDS)}
    voll = {r["record_id"]: r for r in S73.lade(S73.VOLL)}
    tabellen = {p.stem: JT.tabellen_aus_datei(p) for p in S73.XML.glob("*.xml")}
    cache: dict[str, str] = {}

    details: list[dict] = []
    gruende: Counter = Counter()
    for z in manifest["records"]:
        rid = z["record_id"]
        rec = dict(records[rid])
        rec["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        if z["route"] == "jats_xml":
            text = S73.S68.text_von(voll[rid], cache)
            tabs = tabellen.get(z["pmcid"], [])
        else:
            text = S73.S68.text_von(rec, cache)
            tabs = []
        eingabe = E.baue_eingabe(rec, tabs, text, budget=S73.BUDGET_INTERN,
                                 felder_quelle="auftrag")
        gewaehlt = set(eingabe["tabellen"])
        tab_texte = {i: JT.als_text(t) for i, t in enumerate(tabs)}
        tab_gewaehlt = "\n\n".join(tab_texte[i] for i in gewaehlt)
        kopf = E.kopfzeile(rec)
        rest = max(0, S73.BUDGET_INTERN - len(kopf) - len(tab_gewaehlt))
        begriffe = E.begriffe(rec)
        absaetze = E.absaetze_zerlegen(text)
        kandidaten = [(E.absatz_punkte(p, begriffe), i, p) for i, p in enumerate(absaetze)]
        kandidaten.sort(key=lambda k: (-k[0], k[1]))
        gewaehlte_absaetze = set()
        verbraucht = 0
        for punkte, i, p in kandidaten:
            if punkte <= 0 or len(gewaehlte_absaetze) >= 16:
                continue
            if verbraucht + len(p) > rest:
                continue
            gewaehlte_absaetze.add(i)
            verbraucht += len(p)

        for c in rec["gold"]["cells"]:
            wert = float(c["value"])
            if in_text(eingabe["text"], wert):
                continue
            grund: list[str] = []
            tab_indizes = [i for i, t in tab_texte.items() if in_text(t, wert)]
            if tab_indizes:
                if any(i in gewaehlt for i in tab_indizes):
                    grund.append("tabelle_gewaehlt_aber_fehlt")
                else:
                    for i in tab_indizes:
                        t = tabs[i]
                        block = tab_texte[i]
                        if len(block) > 2 * int(S73.BUDGET_INTERN * 0.75):
                            grund.append("tabelle_zu_gross")
                        else:
                            grund.append("tabelle_budget")
            abs_indizes = [i for i, p in enumerate(absaetze) if in_text(p, wert)]
            if abs_indizes:
                for i in abs_indizes:
                    p = absaetze[i]
                    punkte = E.absatz_punkte(p, begriffe)
                    if punkte <= 0:
                        grund.append("absatz_ohne_begriff")
                    elif i in gewaehlte_absaetze:
                        grund.append("absatz_gewaehlt_aber_fehlt")
                    elif len(p) > rest:
                        grund.append("absatz_budget")
                    else:
                        grund.append("absatz_limit_oder_rest")
            if not grund:
                grund.append("nicht_gefunden")
            for g in grund:
                gruende[g] += 1
            details.append({
                "record_id": rid, "pmcid": z["pmcid"], "field": c.get("field"),
                "wert": wert, "gruende": sorted(set(grund)),
                "tabellen_gesamt": len(tabs), "tabellen_gewaehlt": len(gewaehlt),
                "absaetze": len(absaetze), "absaetze_gewaehlt": len(gewaehlte_absaetze),
                "eingabe_zeichen": eingabe["zeichen"], "rest_text": rest,
            })

    bericht = {
        "records": len(manifest["records"]),
        "gold_input": sum(z["gold_input"] for z in manifest["records"]),
        "gold_material": sum(z["gold_material"] for z in manifest["records"]),
        "fehlend": len(details),
        "davon_nicht_im_material": sum(1 for d in details if "nicht_gefunden" in d["gruende"]),
        "davon_im_material": sum(1 for d in details if "nicht_gefunden" not in d["gruende"]),
        "zellen_absatz": sum(1 for d in details if "nicht_gefunden" not in d["gruende"] and any(g.startswith("absatz") for g in d["gruende"])),
        "zellen_tabelle": sum(1 for d in details if "nicht_gefunden" not in d["gruende"] and any(g.startswith("tabelle") for g in d["gruende"])),
        "zellen_beides": sum(1 for d in details if "nicht_gefunden" not in d["gruende"] and any(g.startswith("absatz") for g in d["gruende"]) and any(g.startswith("tabelle") for g in d["gruende"])),
        "zellen_nur_absatz": sum(1 for d in details if "nicht_gefunden" not in d["gruende"] and any(g.startswith("absatz") for g in d["gruende"]) and not any(g.startswith("tabelle") for g in d["gruende"])),
        "gruende": dict(gruende),
        "records_mit_luecke": len({d["record_id"] for d in details}),
        "details": details,
    }
    (args.out_dir / "yun662_luecken.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Yun-662: Luecken zwischen Material und 14k-Input",
        "",
        f"Von den 2.759 Goldzellen stehen {bericht['gold_material']} im Material "
        f"und {bericht['gold_input']} im Input; {bericht['fehlend']} fehlen im "
        f"Input, davon {bericht['davon_nicht_im_material']} in keinem Material. "
        f"Die Luecke betrifft {bericht['records_mit_luecke']} Records.",
        "",
        "## Gruende (Nennungen; Mehrfachzuordnung je Zelle moeglich)",
        "",
        "| Grund | Nennungen |",
        "| --- | ---: |",
    ]
    for g, n in gruende.most_common():
        md.append(f"| `{g}` | {n} |")
    md += ["", "## Eindeutige Zellzahlen", "",
           "| Kennzahl | Zellen |", "| --- | ---: |",
           f"| im Material, nicht im Input | {bericht['davon_im_material']} |",
           f"| davon mit Absatzgrund | {bericht['zellen_absatz']} |",
           f"| davon mit Tabellengrund | {bericht['zellen_tabelle']} |",
           f"| davon mit beiden Gruenden | {bericht['zellen_beides']} |",
           f"| davon nur Absatz | {bericht['zellen_nur_absatz']} |"]
    md += ["", "## Records mit Luecke", "",
           "| Record | PMCID | fehlend | Tabellen gewaehlt/gesamt | Absaetze gewaehlt/gesamt | Zeichen |",
           "| --- | --- | ---: | ---: | ---: | ---: |"]
    nach_record: dict[str, list[dict]] = {}
    for d in details:
        nach_record.setdefault(d["record_id"], []).append(d)
    for rid, ds in sorted(nach_record.items(), key=lambda kv: -len(kv[1])):
        d = ds[0]
        md.append(f"| `{rid}` | {d['pmcid']} | {len(ds)} | "
                  f"{d['tabellen_gewaehlt']}/{d['tabellen_gesamt']} | "
                  f"{d['absaetze_gewaehlt']}/{d['absaetze']} | {d['eingabe_zeichen']} |")
    md += ["", "## Grenzen", "",
           "- Die Zuordnung nutzt die exakte Zahlform (`:g`), wie die Abdeckung.",
           "- `absatz_limit_oder_rest` heisst: der Absatz haette gepasst, wurde aber",
           "  wegen der 16er-Grenze oder der Reihenfolge nicht gewaehlt.",
           "- Die Diagnose aendert keine Auswahl und ruft kein Modell.", ""]
    (args.out_dir / "yun662_luecken.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{bericht['fehlend']} fehlende Zellen in {bericht['records_mit_luecke']} Records")
    print("Gruende:", dict(gruende.most_common()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
