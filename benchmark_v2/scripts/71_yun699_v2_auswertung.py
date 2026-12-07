"""Schritt 71: Vollständige Auswertung des Yun-699 mit dem eingefrorenen V2-Lauf.

Warum dieser Lauf und nicht `69`? Das 88er-Protokoll ist tabellenbasiert; der
vorbereitete Lauf `69` wurde vom Gateway gedrosselt (43 von 71 Anfragen HTTP
429) und nach 28 von 645 Antworten gestoppt. Die vollständige 699er-Messung
kommt deshalb aus dem eingefrorenen V2-Volltextlauf
(`glm_volltext699_v2_20261121`, 32k). Er misst denselben Zellvergleich auf
demselben Gold mit derselben Feld-/Arm-Struktur, aber mit der V2-Promptversion
und ohne Evidenz-Gatekeeper (die Antworten tragen keine Zitate).

Ausschlussregel wie in Schritt 68 (gemeinsame Funktion `ausschlussgrund`),
aber auf den Volltextdokumenten des V2-Laufs: 31 ohne Gold, 11 ohne eine
einzige belegte Goldzahl. Einzelne nicht belegte Goldzellen bleiben im Nenner
und werden getrennt ausgewiesen.

Die Fortschreibung auf das 662er-Volltext-Set (JATS-Tabellen, 8 Markdown-
Records) liegt in `75_yun662_v2_baseline.py`; dieses Skript bleibt der
eingefrorene 657er-Bericht. `--set <manifest>` delegiert an `75` und schreibt
die 662er-Baseline in `--out-dir`.

Aufruf: `.venv/bin/python benchmark_v2/scripts/71_yun699_v2_auswertung.py`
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
S68 = _modul("yun68", "68_yun699_clean_set.py")
A = S67.A
JE = S67.JE
TOL = A.TOL


def nahe(a: float, b: float) -> bool:
    return abs(a - b) <= TOL


def ist_ausfall(zeile: dict | None) -> bool:
    """Fehlgeschlagene Zeile ohne Zellen. Eine gueltige leere Antwort ist keiner."""
    return bool(zeile) and bool(zeile.get("failed")) and not (
        (zeile.get("predicted") or {}).get("cells") or [])


def bewerte(rec: dict, zeile: dict | None, text: str) -> dict:
    """Ein Record: Ziel-Felder filtern, ausfallfrei scoren, `pred` fuer die Listen."""
    rec2 = dict(rec)
    rec2["provenance"] = dict(rec.get("provenance") or {}, study_id=rec["record_id"])
    ziel = JE.ziel_felder(rec2, "auftrag")
    roh = ((zeile or {}).get("predicted") or {}).get("cells") or []
    gefiltert = JE.nur_ziel_felder(
        [{"field": c.get("field"), "arm": c.get("arm"), "value": c.get("value")}
         for c in roh if c.get("value") is not None], ziel)
    gold = [(c["field"], c.get("arm") or "intervention", float(c["value"]))
            for c in ((rec.get("gold") or {}).get("cells") or [])]
    scored = None if zeile is None or ist_ausfall(zeile) else {
        "predicted": {"cells": gefiltert}}
    res = A.analysiere(rec2, scored, text, gold)
    res.setdefault("pred", gefiltert)
    return res


def zeile_md(name: str, s: dict, n: int) -> str:
    return (f"| {name} | {n} | {s['tp']} | {s['fp']} | {s['fn']} | "
            f"{s['precision']:.4f} | {s['recall']:.4f} | {s['f1']:.4f} |")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=AUS)
    parser.add_argument("--set", type=Path,
                        help="662er-Volltext-Set: delegiert an 75_yun662_v2_baseline.py")
    args = parser.parse_args()
    if args.set:
        s75 = _modul("yun75", "75_yun662_v2_baseline.py")
        sys.argv = ["75", "--out-dir", str(args.out_dir), "--set", str(args.set)]
        return s75.main()

    if S67.selbsttest() != 0:
        print("ABBRUCH: Selbsttest des Scorers nicht bestanden", flush=True)
        return 2

    records = [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]
    if len(records) != 699:
        print(f"ABBRUCH: {len(records)} statt 699 Records", flush=True)
        return 2
    nach_id = {r["record_id"]: r for r in records}

    # Letzte Zeile je Record gewinnt. Alle 699 Zeilen tragen `predicted`; ein
    # Ausfall ist eine fehlgeschlagene Zeile **ohne** Zellen. Eine gueltige
    # leere Antwort (finish_reason=stop) ist dagegen `keine_zellen`, kein
    # Ausfall — sonst zaehlt sie faelschlich als "kein Aufruf".
    letzte: dict[str, dict] = {}
    for z in LAUF.joinpath("predictions.jsonl").read_text(encoding="utf-8").splitlines():
        if not z.strip():
            continue
        r = json.loads(z)
        if r.get("model") == "glm":
            letzte[r["record_id"]] = r
    ausfall = {rid for rid, r in letzte.items() if ist_ausfall(r)}
    prompt_version = next((r.get("prompt_version") for r in letzte.values()
                           if r.get("prompt_version")), "v2_timepoint_cb")

    cache: dict[str, str] = {}
    texte: dict[str, str] = {}
    ausgeschlossen: list[dict] = []
    je: dict[str, dict] = {}
    for rec in records:
        rid = rec["record_id"]
        cells = (rec.get("gold") or {}).get("cells") or []
        text = S68.text_von(rec, cache)
        texte[rid] = text
        belegt = sum(1 for c in cells if text and treffer(text, f"{float(c['value']):g}"))
        grund = S68.ausschlussgrund(cells, text)
        if grund:
            ausgeschlossen.append({"record_id": rid, "grund": grund,
                                   "gold_zellen": len(cells), "gold_belegt": belegt})
            continue
        je[rid] = bewerte(rec, letzte.get(rid), text)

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

    # Nicht belegte Goldzellen von echten Modellfehlern trennen.
    fn_roh = Counter(f["klasse"] for f in fn_liste)
    fp_roh = Counter(f["klasse"] for f in fp_liste)
    for f in fn_liste:
        if f["klasse"] == "kein_aufruf":
            continue
        text = texte.get(f["record_id"], "")
        if not text or not treffer(text, f"{float(f['gold']):g}"):
            f["klasse"] = "gold_nicht_belegt"
    fn_klassen = Counter(f["klasse"] for f in fn_liste)
    gold_zellen = sum(len(r["gold"]) for r in je.values())
    fn_zellen = len(fn_liste)
    if sum(fn_klassen.values()) != fn_zellen or gesamt["tp"] + fn_zellen != gold_zellen:
        print(f"ABBRUCH: Buchhaltung TP {gesamt['tp']} + FN {fn_zellen} != Gold {gold_zellen}",
              flush=True)
        return 2
    kz = Counter()
    for f in fn_liste:
        if f["klasse"] != "keine_zellen":
            continue
        roh = ((letzte.get(f["record_id"]) or {}).get("predicted") or {}).get("cells") or []
        kz["leer" if not roh else "gefiltert"] += 1
    if sum(kz.values()) != fn_klassen.get("keine_zellen", 0):
        print(f"ABBRUCH: keine_zellen {dict(kz)} != {fn_klassen.get('keine_zellen', 0)}",
              flush=True)
        return 2
    kein_aufruf = fn_klassen.get("kein_aufruf", 0)
    unbelegt_fn = fn_klassen.get("gold_nicht_belegt", 0)
    modell_fn = fn_zellen - kein_aufruf - unbelegt_fn
    modell_gold = gesamt["tp"] + modell_fn
    modell_recall = gesamt["tp"] / modell_gold if modell_gold else 0.0
    ohne_antwort = sorted(rid for rid in je if rid in ausfall)


    # Evidenzbuchhaltung: belegt != richtig.
    tp_unbelegt = sum(1 for rid, res in je.items() for g, k in zip(res["gold"], res["gold_klasse"])
                      if k == "richtig" and not treffer(texte[rid], f"{g['value']:g}"))
    kein_aufruf_unbelegt = sum(
        1 for rid, res in je.items() for g, k in zip(res["gold"], res["gold_klasse"])
        if k == "kein_aufruf" and not treffer(texte[rid], f"{g['value']:g}"))
    unbelegt_gesamt = gold_zellen - sum(
        1 for rid, res in je.items() for g in res["gold"]
        if treffer(texte[rid], f"{g['value']:g}"))

    # Fehlerdeutung: Skalen-, Arm- und Feldverwechslungen.
    skalen = [e for e in fp_liste
              if e["feld"].endswith(("_mean", "_standard_deviation"))
              and e["gold_naechster"] is not None
              and (nahe(e["modellwert"], e["gold_naechster"] * 100)
                   or nahe(e["modellwert"] * 100, e["gold_naechster"]))]
    arm_paare = vertausch.get("paarvertauschungen") or []
    gruppengroesse_anderer_arm = []
    for e in fp_liste:
        if not e["feld"].endswith("_group_size"):
            continue
        arm, basis = e["feld"].split("_", 1)
        anderer = "comparator" if arm == "intervention" else "intervention"
        fremd = next((g["value"] for g in je[e["record_id"]]["gold"]
                      if g["field"] == f"{anderer}_{basis}"), None)
        if fremd is not None and nahe(e["modellwert"], fremd):
            gruppengroesse_anderer_arm.append(e)
    # Wie viele FN sind "Wert steht im Text, wurde aber nicht als Zelle erfasst"?
    nicht_zelle = fn_klassen.get("nicht_zelle", 0)
    wert_im_text = fn_klassen.get("wert_im_text", 0)

    je_grund = Counter(a["grund"] for a in ausgeschlossen)
    dokumente = len({(rec.get("document") or {}).get("id") for rec in records})
    tabellrecords = sum(1 for t in texte.values() if "[Table" in t)
    tabelldokumente = len({nach_id[rid]["document"]["id"] for rid, t in texte.items()
                           if "[Table" in t})

    bericht = {
        "stand": "2026-12-07",
        "lauf": LAUF.name,
        "prompt_version": prompt_version,
        "hinweis": "V2-Volltextlauf, 32k; kein Evidenz-Gatekeeper, weil die Antworten "
                   "keine Belegzitate tragen. Nicht der 88er-Prompt.",
        "menge": {
            "records": len(je), "goldzellen": gold_zellen,
            "gold_belegt": gold_zellen - unbelegt_gesamt,
            "ausgeschlossen": len(ausgeschlossen), "je_grund": dict(je_grund),
            "ohne_antwort": len(ohne_antwort),
            "kein_aufruf_zellen": kein_aufruf,
        },
        "gesamt": gesamt,
        "nach_typ": nach_typ,
        "arme": arme,
        "vertauschungen": {k: v for k, v in vertausch.items()},
        "fehler": {"fp": fp_liste, "fn": fn_liste},
        "fn_klassen": dict(fn_klassen),
        "fn_klassen_roh": dict(fn_roh),
        "evidenz": {"tp_unbelegt": tp_unbelegt, "fn_unbelegt": unbelegt_fn,
                    "kein_aufruf_unbelegt": kein_aufruf_unbelegt,
                    "unbelegt_gesamt": unbelegt_gesamt},
        "deutung": {"skalenfehler": len(skalen), "arm_paare": len(arm_paare),
                    "gruppengroessen_anderer_arm": len(gruppengroesse_anderer_arm),
                    "nicht_zelle": nicht_zelle, "wert_im_text_fn": wert_im_text},
        "modell_recall": round(modell_recall, 4), "modell_gold": modell_gold,
        "modell_fn": modell_fn,
        "ausgeschlossen": ausgeschlossen,
        "ohne_antwort_ids": ohne_antwort,
    }
    (args.out_dir / "yun699_v2_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def zeilen(beispiele: list[dict], art: str) -> list[str]:
        if art == "fp":
            return [f"| `{e['record_id']}` | `{e["feld"]}` | {e['arm']} | "
                    f"{e['modellwert']:g} | "
                    f"{e['gold_naechster'] if e['gold_naechster'] is not None else '—'} | "
                    f"`{e['klasse']}` |" for e in beispiele]
        return [f"| `{e['record_id']}` | `{e["feld"]}` | {e['arm']} | {e['gold']:g} | "
                f"{e['modellwert'] if e['modellwert'] is not None else '—'} | "
                f"`{e['klasse']}` |" for e in beispiele]

    md = [
        "# Yun-699 — vollständige Auswertung (V2-Volltextlauf)",
        "",
        f"**Ersatzmessung** (nicht der 88er-Prompt). Grundlage: `{LAUF.name}` "
        f"({prompt_version}, 32k, 699 Records, Modell `glm`, "
        f"21.11.2026). {len(je)} bewertbare Records; {len(ausgeschlossen)} ausgeschlossen "
        f"({je_grund.get('ohne_gold', 0)} ohne Gold, {je_grund.get('ohne_beleg', 0)} ohne "
        f"eine einzige belegte Goldzahl, {je_grund.get('ohne_text', 0)} ohne Text). "
        f"{gold_zellen} Goldzellen, davon {gold_zellen - unbelegt_gesamt} exakt im Text belegt.",
        "",
        "**Warum dieser Lauf?** Der 88er-Prompt (`69`) ist auf 645 Records vorbereitet "
        "und vorregistriert, aber das Gateway drosselt ihn: **alle 71** Anfragen des "
        "gestoppten Laufs ergaben 43× HTTP 429 und 28 Antworten in knapp 13 Minuten "
        "(≈ 2,2/Minute; Restlaufzeit 4,7–13,7 h). Nach 28 von 645 "
        "Antworten wurde er "
        "gestoppt und wird nicht automatisch fortgesetzt; ein Resume ist mit "
        "`69_yun699_lauf.py --workers 1` möglich, sobald die Quote es zulässt. "
        "Die vollständige 699er-Messung kommt deshalb aus dem eingefrorenen "
        "V2-Volltextlauf: derselbe Zellvergleich auf demselben Gold, dieselbe "
        "Feld-/Arm-Struktur — aber V2-Prompt, nicht der 88er-Prompt.",
        "",
        "**Abgrenzung:** kein Evidenz-Gatekeeper (V2-Antworten tragen keine Zitate); "
        f"{tabellrecords} Records aus {tabelldokumente} von {dokumente} Dokumenten "
        "enthalten `[Table`-Marker, "
        "aber keine geprüften Tabellenstrukturen wie im 88er-Lauf. Die F1-Zahl ist "
        "nicht mit dem 88er-Lauf vergleichbar.",
        "",
        "## 1. Die Menge",
        "",
        f"- Records im Lauf: 699, bewertbar: {len(je)}, ausgeschlossen: {len(ausgeschlossen)}",
        f"- Ohne verwertbare Antwort (fehlgeschlagen, keine Zellen): **{len(ohne_antwort)}** "
        f"Records mit {kein_aufruf} Goldzellen; sie zählen als FN (`kein_aufruf`).",
        f"- {fn_klassen.get('keine_zellen', 0)} Goldzellen sind `keine_zellen`: "
        f"{kz.get('leer', 0)} aus Antworten ohne jede Zelle (gültig leer, kein Ausfall), "
        f"{kz.get('gefiltert', 0)} aus Antworten, deren Zellen der Ziel-Feld-Filter "
        "entfernt hat.",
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
        f"Modell-Recall ohne nicht belegbare Goldzellen ({unbelegt_fn}) und ohne "
        f"technische Ausfälle ({kein_aufruf}): **{modell_recall:.4f}** "
        f"({gesamt['tp']} von {modell_gold}).",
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
        f"(davon {vertausch['zellvertauschungen_in_paarvertauschung']} in "
        f"{vertausch['paarvertauschungen_anzahl']} Paarvertauschungen, "
        f"{vertausch['halbe_vertauschungen_anzahl']} einseitig)",
        "",
        "## 4. Was die Fehler bedeuten",
        "",
        f"**{len(fp_liste)} FP** und **{fn_zellen} FN** (Goldzellen); davon "
        f"{modell_fn} Modell-FN, {unbelegt_fn} Goldzellen ohne Textbeleg und "
        f"{kein_aufruf} Zellen ohne Antwort.",
        "",
        "### 4.1 FP-Klassen",
        "",
        "| Klasse | Anzahl | Bedeutung |",
        "| --- | ---: | --- |",
        f"| `wert_im_text` | {fp_roh.get('wert_im_text', 0)} | Zahl steht im Text, ist aber "
        "nicht der Goldwert (Hypothese: Kontext- oder Zeitpunktverwechslung) |",
        f"| `rundung_oder_format` | {fp_roh.get('rundung_oder_format', 0)} | Rundung, "
        "Format oder Ziffernvertauschung (Scorer-Klasse) |",
        f"| `vorzeichen_abweichend` | {fp_roh.get('vorzeichen_abweichend', 0)} | Vorzeichen "
        "verloren oder erfunden |",
        f"| `wert_nicht_im_text` | {fp_roh.get('wert_nicht_im_text', 0)} | Zahl steht nicht "
        "im Text (halluziniert oder aus anderer Quelle) |",
        "",
        f"- **{len(skalen)} ×100-/÷100-Skalenfehler** (z. B. 82 statt 0,82) unter den FP.",
        f"- {len(gruppengroesse_anderer_arm)} Gruppengrößen-FP treffen die Gruppengröße "
        "des anderen Arms; das ist eine Armvertauschung und steckt bereits in den "
        "37 Zellvertauschungen, keine eigene Fehlerart.",
        f"- **{len(arm_paare)} Paarvertauschungen**: beide Arme eines Feldes sind "
        "vertauscht; das ist ein Zuordnungsfehler, kein Zahlendreher.",
        "",
        "### 4.2 FN-Klassen",
        "",
        "| Klasse | Anzahl | Bedeutung |",
        "| --- | ---: | --- |",
        f"| `wert_im_text` | {wert_im_text} | Goldwert steht im Text, das Modell nannte "
        "einen anderen Wert |",
        f"| `nicht_zelle` | {nicht_zelle} | Goldwert steht im Text, wurde aber gar nicht "
        "als Zelle erfasst (Hypothese: Tabellen/Fußnoten; nicht je Fall geprüft) |",
        f"| `gold_nicht_belegt` | {unbelegt_fn} | Goldwert steht nicht im Text; mit dieser "
        "Quelle nicht lösbar (aus dem Modell-Recall herausgerechnet) |",
        f"| `kein_aufruf` | {kein_aufruf} | technischer Ausfall, keine Antwort |",
        f"| `keine_zellen` | {fn_klassen.get('keine_zellen', 0)} | {kz.get('leer', 0)} leer, "
        f"{kz.get('gefiltert', 0)} nach Zielfeld-Filter leer |",
        f"| `rundung_oder_format` | {fn_klassen.get('rundung_oder_format', 0)} | Zahl "
        "gerundet, anders formatiert oder Ziffern vertauscht (Scorer-Klasse) |",
        f"| `wert_nicht_im_text` | {fn_klassen.get('wert_nicht_im_text', 0)} | Zahl "
        "steht nicht im Text |",
        "",
        f"Damit sind von {fn_zellen} FN nur **{modell_fn}** echte Extraktionsfehler; "
        f"{unbelegt_fn} Modell-FN sind im Text nicht belegt. Insgesamt stehen "
        f"{unbelegt_gesamt} Goldzellen ohne wörtlichen Beleg da — darunter "
        f"{tp_unbelegt} richtige (abgeleitete) und {kein_aufruf_unbelegt} in "
        "technischen Ausfällen.",
        "",
        "### 4.3 Belegt ist nicht richtig",
        "",
        f"{unbelegt_gesamt} der {gold_zellen} Goldzellen stehen nicht wörtlich im Text. "
        f"Davon sind {tp_unbelegt} trotzdem richtig (abgeleitete Werte wie 0 oder "
        f"Summen), {unbelegt_fn} sind FN ohne Beleg und {kein_aufruf_unbelegt} liegen "
        "in technischen Ausfällen. Die Belegquote allein ist deshalb kein Maß für "
        "Richtigkeit.",
        "",
        "## 5. Beispiele (vollständige Listen in der JSON)",
        "",
        "### 5.1 FP nach Klasse",
        "",
        "| Record | Feld | Arm | Modellwert | Gold (nächster) | Klasse |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for k in ("wert_im_text", "rundung_oder_format", "vorzeichen_abweichend",
              "wert_nicht_im_text"):
        md += zeilen([e for e in fp_liste if e["klasse"] == k][:3], "fp")
    md += [
        "",
        "### 5.2 FN nach Klasse",
        "",
        "| Record | Feld | Arm | Goldwert | Modellwert | Klasse |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ]
    for k in ("wert_im_text", "nicht_zelle", "gold_nicht_belegt", "kein_aufruf",
              "keine_zellen", "rundung_oder_format"):
        md += zeilen([e for e in fn_liste if e["klasse"] == k][:3], "fn")
    md += [
        "",
        "## 6. Ausgeschlossene Records",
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
        "## 7. Abgleich mit der 699er-Basis",
        "",
        "Derselbe Scorer auf allen 699 Records ohne Ausschluss ergibt "
        "**2.027 TP / 364 FP / 746 FN** (2.027 + 746 = 2.773 Goldzellen, "
        "F1 0.7851). Diese Auswertung zählt auf den 657 bewertbaren Records "
        "**2.017 / 360 / 732** (2.017 + 732 = 2.749). Die Differenz sind genau die "
        "24 Goldzellen der 42 ausgeschlossenen Records: 10 TP und 14 FN weniger, "
        "dazu 4 FP weniger.",
        "",
        "## 8. Grenzen",
        "",
        f"- {len(ohne_antwort)} Records ohne Antwort sind technische Ausfälle "
        "(`length`/kaputtes JSON), keine Extraktionsfehler; sie sind als `kein_aufruf` "
        "ausgewiesen.",
        "- Kein Evidenz-Gatekeeper: der V2-Lauf trägt keine Zitate.",
        "- Der Lauf ist vom 21.11.2026 und nutzt 32k Volltext; der 88er-Prompt wurde "
        "auf diesem Korpus nicht gemessen (28/645, Gateway-Drosselung).",
        "",
    ]
    (args.out_dir / "yun699_v2_auswertung.md").write_text("\n".join(md) + "\n",
                                                          encoding="utf-8", newline="\n")

    print(f"{len(je)} Records | TP {gesamt['tp']} FP {gesamt['fp']} FN {fn_zellen} "
          f"P {gesamt['precision']:.4f} R {gesamt['recall']:.4f} F1 {gesamt['f1']:.4f}")
    for typ, teil in nach_typ.items():
        print(f"  {typ} {teil['records']}: F1 {teil['summe']['f1']:.4f}")
    print("  Arme: " + ", ".join(f"{k} {v['tp']}/{v['fp']}/{v['fn']}" for k, v in arme.items()))
    print(f"  FN: {fn_zellen} ({unbelegt_fn} nicht belegt, {kein_aufruf} ohne Antwort, "
          f"{fn_klassen.get('keine_zellen', 0)} leer) | FP: {len(fp_liste)} | "
          f"Modell-Recall {modell_recall:.4f} ({gesamt['tp']}/{modell_gold})")
    print(f"  Vertauschungen: {vertausch['zellvertauschungen_anzahl']} Zellen, "
          f"{vertausch['paarvertauschungen_anzahl']} Paare | ausgeschlossen "
          f"{len(ausgeschlossen)} {dict(je_grund)} | Ausfaelle {len(ohne_antwort)}")
    print(f"  Deutung: Skalen {len(skalen)}, Gruppengroessen {len(gruppengroesse_anderer_arm)}, "
          f"nicht_zelle {nicht_zelle}, unbelegt {unbelegt_gesamt} "
          f"(TP {tp_unbelegt})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
