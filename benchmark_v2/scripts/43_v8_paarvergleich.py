"""Schritt 43: v7 gegen v8 paarweise, nur auf Records mit Antwort in beiden Armen.

Der 190er-Lauf hat je Arm Auftraege endgueltig verloren (Timeout, leere
Antwort). Schritt 40 vergleicht alle Record-IDs, die in `antworten.jsonl`
stehen; eine leere Antwort zaehlt dort als `keine_zellen` und damit als
Fehler des betroffenen Arms. Ein Vergleich ueber alle Records mischt also
Modellqualitaet mit Datenverlust.

Dieses Skript trennt beides:

1. Verfuegbarkeit je Record (beide Arme / nur v7 / nur v8 / keiner);
2. Kennzahlen auf allen Records (wie Schritt 40) **und** auf dem paarweisen
   Kern, in dem beide Arme geantwortet haben;
3. Fehleruebergangsmatrix, exakter McNemar und Record-Bootstrap fuer den
   paarweisen Kern;
4. wie viele Zellen der Matrix `richtig -> keine_zellen` aus verlorenen
   Auftraegen stammen.

Keine Modellaufrufe, keine Aenderung an Gold, Scorer oder Lauf.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent

_spec = importlib.util.spec_from_file_location("auswertung40", ROOT / "scripts" / "40_v8_auswertung.py")
assert _spec and _spec.loader
A = importlib.util.module_from_spec(_spec)
sys.modules["auswertung40"] = A
_spec.loader.exec_module(A)

SNAPSHOT = "2026-12-05_2134"


def lade():
    snap = ROOT / "snapshots" / SNAPSHOT
    records = A.read_jsonl(snap / "records.jsonl")
    alle = A.read_jsonl(ROOT / "experiments" / "v8" / "run_190" / "antworten.jsonl")
    return records, alle


def ist_antwort(zeile: dict | None) -> bool:
    return bool(zeile) and bool((zeile.get("content") or "").strip())


def main() -> int:
    records, alle = lade()
    basis = {r["record_id"]: r for r in alle if r.get("arm") == "v7"}
    variante = {r["record_id"]: r for r in alle if r.get("arm") == "v8"}

    ids_alle = sorted(set(basis) & set(variante))
    ids_paar = [rid for rid in ids_alle if ist_antwort(basis.get(rid)) and ist_antwort(variante.get(rid))]
    ids_paar_set = set(ids_paar)

    verfuegbarkeit = Counter()
    fehlend = []
    for rid in ids_alle:
        a_ok, b_ok = ist_antwort(basis.get(rid)), ist_antwort(variante.get(rid))
        if a_ok and b_ok:
            verfuegbarkeit["beide"] += 1
        elif a_ok:
            verfuegbarkeit["nur_v7"] += 1
            fehlend.append({"record_id": rid, "hat": "v7", "fehlt": "v8"})
        elif b_ok:
            verfuegbarkeit["nur_v8"] += 1
            fehlend.append({"record_id": rid, "hat": "v8", "fehlt": "v7"})
        else:
            verfuegbarkeit["keiner"] += 1
            fehlend.append({"record_id": rid, "hat": "-", "fehlt": "v7+v8"})

    rec_map = {r["record_id"]: r for r in records}
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for g in A.gold_zellen(rec):
            gold_je_studie[rec["provenance"]["study_id"]].append((g["field"], g["arm"], g["value"]))

    cache: dict[str, str] = {}

    def auswerte(ids: list[str]) -> dict:
        je = {"v7": {}, "v8": {}}
        klassen_nach_status = defaultdict(Counter)
        for rid in ids:
            rec = rec_map[rid]
            pfad = REPO / (rec.get("document", {}).get("path") or "")
            if pfad.is_file() and rid not in cache:
                cache[rid] = pfad.read_text(encoding="utf-8", errors="ignore")
            text = cache.get(rid, "")
            gj = gold_je_studie[rec["provenance"]["study_id"]]
            zeile_v7, zeile_v8 = basis.get(rid), variante.get(rid)
            je["v7"][rid] = A.analysiere(rec, zeile_v7, text, gj)
            je["v8"][rid] = A.analysiere(rec, zeile_v8, text, gj)
            for arm, zeile in (("v7", zeile_v7), ("v8", zeile_v8)):
                status = "antwort" if ist_antwort(zeile) else "verloren"
                klassen_nach_status[status][arm] += 1

        b = A.summiere(je["v7"])
        v = A.summiere(je["v8"])

        uebergaenge = Counter()
        matrix = defaultdict(Counter)
        gewinn_records, verlust_records = Counter(), Counter()
        for rid in ids:
            ka_liste, kb_liste = je["v7"][rid]["gold_klasse"], je["v8"][rid]["gold_klasse"]
            for ka, kb in zip(ka_liste, kb_liste):
                matrix[ka][kb] += 1
                if ka != "richtig" and kb == "richtig":
                    uebergaenge["gewinn"] += 1
                    gewinn_records[rid] += 1
                elif ka == "richtig" and kb != "richtig":
                    uebergaenge["regression"] += 1
                    verlust_records[rid] += 1
                elif ka != "richtig" and kb != "richtig" and ka != kb:
                    uebergaenge["verlagerung"] += 1
                elif ka != "richtig" and ka == kb:
                    uebergaenge["gleich_falsch"] += 1
                else:
                    uebergaenge["stabil_richtig"] += 1

        paare = []
        for rid in ids:
            for ka, kb in zip(je["v7"][rid]["gold_klasse"], je["v8"][rid]["gold_klasse"]):
                paare.append((ka == "richtig", kb == "richtig"))

        fp_klassen: dict[str, Counter] = {"v7": Counter(), "v8": Counter()}
        for rid in ids:
            for arm in ("v7", "v8"):
                for p in je[arm][rid]["fp_liste"]:
                    fp_klassen[arm][p["klasse"]] += 1

        regressionen = []
        for rid in ids:
            a, b_ = je["v7"][rid], je["v8"][rid]
            for g, ka, kb in zip(a["gold"], a["gold_klasse"], b_["gold_klasse"]):
                if ka == "richtig" and kb != "richtig":
                    regressionen.append({"record_id": rid, "feld": g["field"], "gold": g["value"], "v8": kb})

        return {
            "records": len(ids),
            "v7": {k: b[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1", "per_field")},
            "v8": {k: v[k] for k in ("tp", "fp", "fn", "precision", "recall", "f1", "per_field")},
            "delta_f1": round(v["f1"] - b["f1"], 4),
            "fp_klassen": {k: dict(c) for k, c in fp_klassen.items()},
            "regressionen": regressionen,
            "uebergaenge": dict(uebergaenge),
            "matrix": {k: dict(c) for k, c in matrix.items()},
            "bootstrap": A.bootstrap_delta(je["v7"], je["v8"], ids),
            "mcnemar": A.mcnemar(paare),
            "records_mit_gewinn": dict(gewinn_records),
            "records_mit_verlust": dict(verlust_records),
            "je": je,
        }

    alle_res = auswerte(ids_alle)
    paar_res = auswerte(ids_paar)

    # Wie viele "richtig -> keine_zellen"-Zellen stammen aus verlorenen Auftraegen?
    verloren_zellen = 0
    for rid in ids_alle:
        if rid in ids_paar_set:
            continue
        for ka, kb in zip(alle_res["je"]["v7"][rid]["gold_klasse"], alle_res["je"]["v8"][rid]["gold_klasse"]):
            if ka == "richtig" and kb == "keine_zellen":
                verloren_zellen += 1

    ergebnis = {
        "snapshot": SNAPSHOT,
        "verfuegbarkeit": dict(verfuegbarkeit),
        "fehlende_antworten": fehlend,
        "alle_records": {k: alle_res[k] for k in ("records", "v7", "v8", "delta_f1", "uebergaenge", "bootstrap", "mcnemar")},
        "paarweise": {k: paar_res[k] for k in ("records", "v7", "v8", "delta_f1", "fp_klassen", "regressionen",
                                               "uebergaenge", "matrix", "bootstrap", "mcnemar",
                                               "records_mit_gewinn", "records_mit_verlust")},
        "richtig_zu_keine_zellen_aus_verlust": verloren_zellen,
    }

    out = ROOT / "audits" / "goldluecken_20261205"
    (out / "v8_paarvergleich.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    def tab(k: dict, name: str) -> str:
        return f"| {name} | {k['tp']} | {k['fp']} | {k['fn']} | {k['precision']} | {k['recall']} | {k['f1']} |"

    z = []
    z.append("# v7 gegen v8: paarweiser Vergleich\n")
    z.append("Quelle `run_190/antworten.jsonl`. Schritt 40 vergleicht alle Record-IDs;")
    z.append("eine leere Antwort zaehlt dort als `keine_zellen`. Hier wird zusaetzlich")
    z.append("nur auf Records gerechnet, in denen **beide** Arme geantwortet haben.\n")
    z.append("## Verfuegbarkeit je Record\n")
    z.append("| Antworten | Records |")
    z.append("| --- | ---: |")
    for k in ("beide", "nur_v7", "nur_v8", "keiner"):
        z.append(f"| {k} | {verfuegbarkeit.get(k, 0)} |")
    z.append(f"| **Summe** | **{sum(verfuegbarkeit.values())}** |\n")
    if fehlend:
        z.append("Records ohne Antwort:")
        for f in fehlend:
            z.append(f"- `{f['record_id']}`: hat {f['hat']}, fehlt {f['fehlt']}")
        z.append("")

    z.append("## Kennzahlen\n")
    z.append("| Kennzahl | v7 | v8 | Delta |")
    z.append("| --- | ---: | ---: | ---: |")
    for feld in ("tp", "fp", "fn", "precision", "recall", "f1"):
        a, b = alle_res["v7"][feld], alle_res["v8"][feld]
        z.append(f"| {feld} (alle {alle_res['records']}) | {a} | {b} | {round(b - a, 4)} |")
    for feld in ("tp", "fp", "fn", "precision", "recall", "f1"):
        a, b = paar_res["v7"][feld], paar_res["v8"][feld]
        z.append(f"| {feld} (paarweise {paar_res['records']}) | {a} | {b} | {round(b - a, 4)} |")
    z.append("")

    z.append("## Fehleruebergang (paarweise)\n")
    z.append("| Ergebnis | Zellen |")
    z.append("| --- | ---: |")
    for k in ("gewinn", "regression", "verlagerung", "gleich_falsch", "stabil_richtig"):
        z.append(f"| {k} | {paar_res['uebergaenge'].get(k, 0)} |")
    z.append("")
    z.append(f"Zellen der Matrix `richtig -> keine_zellen`, die aus einem verlorenen")
    z.append(f"Auftrag stammen: **{verloren_zellen}**.\n")
    z.append("| v7 \\ v8 | richtig | keine_zellen | nicht_zelle | falsche_zeile | wert_im_text |")
    z.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for ka, c in paar_res["matrix"].items():
        z.append(f"| {ka} | " + " | ".join(str(c.get(k, 0)) for k in
                                          ("richtig", "keine_zellen", "nicht_zelle", "falsche_zeile", "wert_im_text")) + " |")
    z.append("")

    z.append("## FP-Klassen (paarweise)\n")
    klassen = sorted(set(paar_res["fp_klassen"]["v7"]) | set(paar_res["fp_klassen"]["v8"]))
    z.append("| Klasse | v7 | v8 |")
    z.append("| --- | ---: | ---: |")
    for k in klassen:
        z.append(f"| {k} | {paar_res['fp_klassen']['v7'].get(k, 0)} | {paar_res['fp_klassen']['v8'].get(k, 0)} |")
    z.append("")

    z.append("## Je Feld (paarweise)\n")
    z.append("| Feld | Gold | v7 P | v8 P | v7 R | v8 R |")
    z.append("| --- | ---: | ---: | ---: | ---: | ---: |")
    for f in sorted(paar_res["v7"]["per_field"]):
        a, b_ = paar_res["v7"]["per_field"][f], paar_res["v8"]["per_field"].get(f, {})
        z.append(f"| `{f}` | {a['gold']} | {a['precision']} | {b_.get('precision', 0.0)} | {a['recall']} | {b_.get('recall', 0.0)} |")
    z.append("")

    if paar_res["regressionen"]:
        z.append("## Regressionen im paarweisen Kern\n")
        for r in paar_res["regressionen"]:
            z.append(f"- `{r['record_id']}` {r['feld']} Gold {r['gold']}: v7 richtig, v8 {r['v8']}")
        z.append("")

    z.append("## Statistik (paarweise)\n")
    bs, mc = paar_res["bootstrap"], paar_res["mcnemar"]
    z.append(f"- Bootstrap ({bs['n_resamples']} Ziehungen, Seed {bs['seed']}, {bs['records']} Records):")
    z.append(f"  Delta F1 Mittel {bs['delta_mittel']}, 95 %-Intervall {bs['ci95']}, Anteil positiver Ziehungen {bs['anteil_positiv']}.")
    z.append(f"- McNemar: nur v8 richtig {mc['nur_variante_richtig']}, nur v7 richtig {mc['nur_basis_richtig']}, "
             f"{mc['paare_diskordant']} diskordante Paare, exakter p-Wert {mc['p_exakt']}.")
    gw, vl = paar_res["records_mit_gewinn"], paar_res["records_mit_verlust"]
    z.append(f"- Records mit mindestens einem Gewinn: {len(gw)}; mit mindestens einer Regression: {len(vl)}.")
    z.append("")
    z.append("## Grenzen\n")
    if verfuegbarkeit.get("nur_v7") or verfuegbarkeit.get("nur_v8") or verfuegbarkeit.get("keiner"):
        z.append("- Der paarweise Kern ist keine Zufallsstichprobe: ausgefallen sind lange")
        z.append("  oder langsame Dokumente. Die Quote gewinnt dadurch an Sauberkeit, aber die")
        z.append(f"  Ausfaelle selbst sind ein Befund ({verloren_zellen} Zellen `richtig -> keine_zellen`).")
        z.append("- Fehlende Antwort heisst nicht zwingend Modellversagen: die Journaleintraege")
        z.append("  zeigen `TimeoutError` (300 s) und HTTP 200 mit leerem Inhalt.")
    else:
        z.append("- Alle Records haben in beiden Armen geantwortet; es gibt keine Ausfall-Auswahl")
        z.append("  und keine Zelle, die nur wegen eines fehlenden Auftrags als falsch zaehlt.")
    z.append("- Keine Aussage ueber Goldqualitaet; dafuer braucht es die Adjudikation.")
    z.append("")
    (out / "v8_paarvergleich.md").write_text("\n".join(z), encoding="utf-8")

    print(json.dumps({
        "verfuegbarkeit": dict(verfuegbarkeit),
        "alle": {"records": alle_res["records"], "v7_f1": alle_res["v7"]["f1"], "v8_f1": alle_res["v8"]["f1"]},
        "paarweise": {"records": paar_res["records"], "v7": paar_res["v7"], "v8": paar_res["v8"],
                      "delta_f1": paar_res["delta_f1"], "uebergaenge": paar_res["uebergaenge"],
                      "bootstrap": paar_res["bootstrap"], "mcnemar": paar_res["mcnemar"]},
        "richtig_zu_keine_zellen_aus_verlust": verloren_zellen,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
