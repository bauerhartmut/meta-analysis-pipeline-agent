"""Schritt 71: Vollständige Auswertung des Yun-699 mit dem eingefrorenen V2-Lauf.

Warum dieser Lauf und nicht `69`? Das 88er-Protokoll ist tabellenbasiert; die
699er-Dokumente sind Abstracts ohne Tabellen. Der Lauf `69` ist vorbereitet und
vorregistriert, wurde aber vom Gateway auf <1 Aufruf/Minute gedrosselt und nach
28 von 645 Antworten gestoppt. Die vollständige 699er-Messung kommt deshalb aus
dem eingefrorenen V2-Volltextlauf (`glm_volltext699_v2_20261121`, 32k, 699
Records), der denselben Auftrag (Zahlen je Arm und Feld, exakter Zellvergleich)
auf demselben Gold misst.

Ausschlussregel wie in Schritt 68, aber auf den **Volltextdokumenten** des V2-
Laufs (dort sind 11 statt 23 Records ohne belegte Goldzahl):
`ohne_gold` + `ohne_beleg` sind nicht im Nenner. Einzelne nicht belegte
Goldzellen bleiben drin und werden als `gold_nicht_belegt` von Modell-FN
getrennt.

Der V2-Lauf trägt keine Belegzitate; ein Evidenz-Gatekeeper wie im 88er-Lauf
ist deshalb nicht anwendbar. Das ist der wesentliche Unterschied im Protokoll
und steht im Bericht.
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
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(REPO / "analysis" / "yun_phase2_evidenz_20261204"))

from extrahiere_evidenz import treffer  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "records" / "yun699_volltext_v2.jsonl"
LAUF = REPO / "public_benchmark" / "extended_benchmark" / "runs" / "glm_volltext699_v2_20261121"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S67 = _modul("yun67", "67_yun_auswertung.py")
A = S67.A
JE = S67.JE


def text_von(rec: dict, cache: dict[str, str]) -> str:
    pfad = str((rec.get("document") or {}).get("path") or "")
    if pfad not in cache:
        datei = REPO / pfad
        cache[pfad] = datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""
    return cache[pfad]


def zeile_md(name: str, s: dict, n: int) -> str:
    return (f"| {name} | {n} | {s['tp']} | {s['fp']} | {s['fn']} | "
            f"{s['precision']:.4f} | {s['recall']:.4f} | {s['f1']:.4f} |")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    args = parser.parse_args()

    if S67.selbsttest() != 0:
        print("ABBRUCH: Selbsttest des Scorers nicht bestanden", flush=True)
        return 2

    records = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    if len(records) != 699:
        print(f"ABBRUCH: {len(records)} statt 699 Records", flush=True)
        return 2
    vorhersagen: dict[str, dict] = {}
    for z in LAUF.joinpath("predictions.jsonl").read_text(encoding="utf-8").splitlines():
        if not z.strip():
            continue
        r = json.loads(z)
        if r.get("model") != "glm":
            continue
        cells = ((r.get("predicted") or {}).get("cells") or [])
        if cells:
            vorhersagen[r["record_id"]] = r

    nach_id = {r["record_id"]: r for r in records}
    cache: dict[str, str] = {}
    behalten: list[dict] = []
    ausgeschlossen: list[dict] = []
    je: dict[str, dict] = {}
    texte: dict[str, str] = {}
    for rec in records:
        rid = rec["record_id"]
        cells = (rec.get("gold") or {}).get("cells") or []
        text = text_von(rec, cache)
        texte[rid] = text
        belegt = sum(1 for c in cells if text and treffer(text, f"{float(c['value']):g}"))
        grund = ""
        if not cells:
            grund = "ohne_gold"
        elif not text.strip():
            grund = "ohne_text"
        elif belegt == 0:
            grund = "ohne_beleg"
        if grund:
            ausgeschlossen.append({"record_id": rid, "grund": grund,
                                   "gold_zellen": len(cells), "gold_belegt": belegt})
            continue
        rec2 = dict(rec)
        rec2["provenance"] = dict(rec.get("provenance") or {}, study_id=rid)
        ziel = JE.ziel_felder(rec2, "auftrag")
        roh = ((vorhersagen.get(rid) or {}).get("predicted") or {}).get("cells") or []
        gefiltert = JE.nur_ziel_felder(
            [{"field": c.get("field"), "arm": c.get("arm"), "value": c.get("value")}
             for c in roh if c.get("value") is not None], ziel)
        gold = [(c["field"], c.get("arm") or "intervention", float(c["value"])) for c in cells]
        zeile = {"predicted": {"cells": gefiltert}} if rid in vorhersagen else None
        res = A.analysiere(rec2, zeile, text, gold)
        res.setdefault("pred", gefiltert)
        je[rid] = res
        behalten.append({"record_id": rid, "ziel_felder": ziel, "gold_zellen": len(cells),
                         "gold_belegt": belegt, "hat_antwort": rid in vorhersagen})

    gesamt = A.summiere(je)
    nach_typ = {}
    for typ in ("binary", "continuous"):
        teil = {rid: je[rid] for rid in je
                if str((nach_id[rid].get("context") or {}).get("outcome_type")) == typ}
        if teil:
            nach_typ[typ] = {"summe": A.summiere(teil), "records": len(teil)}
    arme = S67.arme(je)
    fp_liste, fn_liste = S67.fehlerlisten(je)
    vertausch = S67.vertauschungen(je)

    for f in fn_liste:
        if f["klasse"] == "kein_aufruf":
            continue
        text = texte.get(f["record_id"], "")
        if not text or not treffer(text, f"{float(f['gold']):g}"):
            f["klasse"] = "gold_nicht_belegt"
    fn_klassen = Counter(f["klasse"] for f in fn_liste)
    fn_modell = [f for f in fn_liste if f["klasse"] not in ("gold_nicht_belegt", "kein_aufruf")]
    ohne_antwort = sorted(rid for rid in je if rid not in vorhersagen)
    modell_gold = sum(len(res["gold"]) for res in je.values()) - len(
        [f for f in fn_liste if f["klasse"] == "gold_nicht_belegt"]) - len(
        [f for f in fn_liste if f["klasse"] == "kein_aufruf"])
    modell_tp = sum(1 for res in je.values() for k in res["gold_klasse"] if k == "richtig")
    modell_recall = modell_tp / modell_gold if modell_gold else 0.0
    belegt = sum(1 for rid, res in je.items() for g in res["gold"]
                 if treffer(texte[rid], f"{g['value']:g}"))
    je_grund = Counter(a["grund"] for a in ausgeschlossen)

    bericht = {
        "stand": "2026-12-07",
        "lauf": "glm_volltext699_v2_20261121",
        "hinweis": "V2-Volltextlauf, 32k; kein Evidenz-Gatekeeper, weil die Antworten "
                   "keine Belegzitate tragen. Das 88er-Protokoll (Tabellen + "
                   "Belegpflicht) ist auf diesen Korpus nicht uebertragbar.",
        "menge": {
            "records": len(je), "goldzellen": sum(len(r["gold"]) for r in je.values()),
            "gold_belegt": belegt, "ausgeschlossen": len(ausgeschlossen),
            "je_grund": dict(je_grund), "ohne_antwort": len(ohne_antwort),
        },
        "gesamt": gesamt,
        "nach_typ": nach_typ,
        "arme": arme,
        "vertauschungen": vertausch,
        "fehler": {"fp": fp_liste, "fn": fn_liste},
        "fn_klassen": dict(fn_klassen),
        "modell_recall": round(modell_recall, 4),
        "modell_gold": modell_gold,
        "ausgeschlossen": ausgeschlossen,
        "ohne_antwort_ids": ohne_antwort,
    }
    (args.out_dir / "yun699_v2_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Yun-699 — vollständige Auswertung (V2-Volltextlauf)",
        "",
        f"Grundlage: `{LAUF.name}` (32k, 699 Records, Modell `glm`, 21.11.2026). "
        f"{len(je)} bewertbare Records; {len(ausgeschlossen)} ausgeschlossen "
        f"({je_grund.get('ohne_gold', 0)} ohne Gold, {je_grund.get('ohne_beleg', 0)} "
        f"ohne eine einzige belegte Goldzahl, {je_grund.get('ohne_text', 0)} ohne Text). "
        f"{bericht['menge']['goldzellen']} Goldzellen, davon {belegt} exakt im Volltext belegt.",
        "",
        "**Warum dieser Lauf?** Der neue 88er-Prompt (`69`) ist auf 645 Records "
        "vorbereitet und vorregistriert, aber das Gateway drosselt ihn: in der "
        "Stichprobe 43 von 71 Anfragen HTTP 429, unter einem Aufruf pro Minute. "
        "Nach 28 von 645 Antworten wurde er gestoppt (10+ Stunden Restlaufzeit). "
        "Die vollständige 699er-Messung kommt deshalb aus dem eingefrorenen "
        "V2-Volltextlauf, der denselben Auftrag und denselben exakten Zellvergleich "
        "auf demselben Gold misst.",
        "",
        "**Abgrenzung:** Das 88er-Protokoll ist tabellenbasiert und auf diesen Korpus "
        "(Abstracts bzw. V2-Volltext ohne Tabellen) nicht übertragbar. Hier gilt "
        "derselbe Auftrag, aber ohne Evidenz-Gatekeeper; die Antworten des V2-Laufs "
        "tragen keine Belegzitate. Die F1-Zahl ist nicht mit dem 88er-Lauf "
        "vergleichbar.",
        "",
        "## 1. Die Menge",
        "",
        f"- Records im Lauf: 699, bewertbar: {len(je)}, ausgeschlossen: {len(ausgeschlossen)}",
        f"- Ohne verwertbare Antwort (technischer Ausfall): **{len(ohne_antwort)}** Records "
        f"mit {fn_klassen.get('kein_aufruf', 0)} Goldzellen; sie zählen als FN und sind "
        "unten als `kein_aufruf` markiert.",
        "",
        "## 2. Gesamtmetriken",
        "",
        "| Menge | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile_md("**Gesamt**", gesamt, len(je)),
    ]
    for typ, teil in nach_typ.items():
        md.append(zeile_md(f"davon {typ}", teil["summe"], teil["records"]))
    md += [
        "",
        f"Modell-Recall ohne nicht belegbare Goldzellen und ohne technische Ausfälle: "
        f"**{modell_recall:.4f}** ({modell_tp} von {modell_gold}).",
        "",
        "### Je Feld",
        "",
        "| Feld | Gold | Treffer | Precision | Recall |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for feld, v in gesamt["per_field"].items():
        md.append(f"| `{feld}` | {v['gold']} | {v['tp']} | {v['precision']:.4f} | "
                  f"{v['recall']:.4f} |")
    md += [
        "",
        "## 3. Arm-Zuordnung",
        "",
        "| Arm | Gold | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        *[f"| {arm} | {v['gold']} | {v['tp']} | {v['fp']} | {v['fn']} | "
          f"{v['precision']:.4f} | {v['recall']:.4f} | {v['f1']:.4f} |"
          for arm, v in arme.items()],
        "",
        f"- Zellvertauschungen: **{vertausch['zellvertauschungen_anzahl']}** "
        f"(Paare {vertausch['paarvertauschungen_anzahl']}, einseitig "
        f"{vertausch['halbe_vertauschungen_anzahl']})",
        "",
        "## 4. Fehler",
        "",
        f"**{len(fp_liste)} FP** und **{len(fn_liste)} FN** (Zellen); davon "
        f"{len(fn_modell)} Modell-FN, {fn_klassen.get('gold_nicht_belegt', 0)} Goldzellen "
        f"ohne Textbeleg und {fn_klassen.get('kein_aufruf', 0)} Zellen ohne Antwort.",
        "",
        "### 4.1 False Positives (Auszug: haeufigste Klassen)",
        "",
        f"Klassen: {dict(Counter(f['klasse'] for f in fp_liste))}",
        "",
        "| Record | Feld | Arm | Modellwert | Gold (naechster) | Klasse |",
        "| --- | --- | --- | ---: | ---: | --- |",
        *[f"| `{e['record_id']}` | `{e['feld']}` | {e['arm']} | {e['modellwert']:g} | "
          f"{e['gold_naechster'] if e['gold_naechster'] is not None else '—'} | "
          f"`{e['klasse']}` |" for e in fp_liste],
        "",
        "### 4.2 False Negatives",
        "",
        f"Klassen: {dict(fn_klassen)}",
        "",
        "| Record | Feld | Arm | Goldwert | Modellwert | Klasse |",
        "| --- | --- | --- | ---: | ---: | --- |",
        *[f"| `{e['record_id']}` | `{e['feld']}` | {e['arm']} | {e['gold']:g} | "
          f"{e['modellwert'] if e['modellwert'] is not None else '—'} | "
          f"`{e['klasse']}` |" for e in fn_liste],
        "",
        "## 5. Ausgeschlossene Records",
        "",
        "| Grund | Records | Goldzellen | belegt |",
        "| --- | ---: | ---: | ---: |",
    ]
    for grund in ("ohne_gold", "ohne_text", "ohne_beleg"):
        teil = [a for a in ausgeschlossen if a["grund"] == grund]
        if teil:
            md.append(f"| `{grund}` | {len(teil)} | {sum(a['gold_zellen'] for a in teil)} | "
                      f"{sum(a['gold_belegt'] for a in teil)} |")
    md += [
        "",
        "## 6. Grenzen",
        "",
        f"- {len(ohne_antwort)} Records ohne verwertbare Antwort sind technische Ausfälle "
        "(V2: `length`/kaputtes JSON), keine Extraktionsfehler; sie sind als "
        "`kein_aufruf` ausgewiesen und im Recall enthalten.",
        "- Kein Evidenz-Gatekeeper: der V2-Lauf trägt keine Zitate; Zellen ohne "
        "belegten Goldwert werden getrennt gezählt.",
        "- Der Lauf ist vom 21.11.2026 und nutzt 32k Volltext; der neue 88er-Prompt "
        "wurde auf diesem Korpus nicht gemessen (Gateway-Drosselung, 28/645).",
        "",
    ]
    (args.out_dir / "yun699_v2_auswertung.md").write_text("\n".join(md) + "\n",
                                                          encoding="utf-8", newline="\n")

    print(f"{len(je)} Records | TP {gesamt['tp']} FP {gesamt['fp']} FN {gesamt['fn']} "
          f"P {gesamt['precision']:.4f} R {gesamt['recall']:.4f} F1 {gesamt['f1']:.4f}")
    for typ, teil in nach_typ.items():
        print(f"  {typ} {teil['records']}: F1 {teil['summe']['f1']:.4f}")
    print(f"  Arme: " + ", ".join(f"{k} {v['tp']}/{v['fp']}/{v['fn']}" for k, v in arme.items()))
    print(f"  FN: {len(fn_liste)} ({fn_klassen.get('gold_nicht_belegt', 0)} nicht belegt, "
          f"{fn_klassen.get('kein_aufruf', 0)} ohne Antwort) | FP: {len(fp_liste)} | "
          f"Modell-Recall {modell_recall:.4f}")
    print(f"  Vertauschungen: {vertausch['zellvertauschungen_anzahl']} Zellen, "
          f"{vertausch['paarvertauschungen_anzahl']} Paare | ausgeschlossen "
          f"{len(ausgeschlossen)} {dict(je_grund)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
