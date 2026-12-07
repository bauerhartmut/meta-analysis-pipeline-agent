"""Schritt 70: Auswertung des Yun-699-Laufs mit dem Scorer des 88er-Protokolls.

Bewertet wird genau die Menge aus `yun699_clean_set.json` (645 Records). Die
Nachbearbeitung ist dieselbe wie in `67_yun_auswertung.py`: Zellen lesen, auf die
Ziel-Felder filtern, Belege mit `evidenz.filtere` pruefen, dann mit
`40_v8_auswertung.analysiere` bewerten.

Zwei Ergaenzungen, die der 699er-Korpus verlangt:

- **`gold_nicht_belegt`**: eine FN, deren Goldwert in exakter numerischer Form
  nirgends im Dokument steht, ist kein Modellfehler. Sie wird als eigene Klasse
  ausgewiesen und aus der "Modell-Recall" herausgerechnet.
- **Ausschlussdokumentation**: die 31 Records ohne Gold und die 23 ohne eine
  einzige belegte Goldzahl stehen mit Grund im Bericht; sie sind nicht im
  Nenner.

Der Selbsttest von `67` laeuft zuerst; ohne die drei veroeffentlichten Staende
(334/84/30, 190/2/2, 279/5/7) kein Bericht.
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
MANIFEST = AUS / "yun699_clean_set.json"
RECORDS = REPO / "public_benchmark" / "extended_benchmark" / "yun_full" / "records" / "yun699.jsonl"
LAUF = ROOT / "experiments" / "v8" / "run_yun699"


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S67 = _modul("yun67", "67_yun_auswertung.py")
P = S67.P
A = S67.A


def text_von(record: dict, cache: dict[str, str]) -> str:
    pfad = str((record.get("document") or {}).get("path") or "")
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

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    alle = {r["record_id"]: r for r in
            (json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip())}
    ids = [z["record_id"] for z in manifest["records"]]
    antworten = {}
    datei = LAUF / "antworten.jsonl"
    if datei.is_file():
        for z in datei.read_text(encoding="utf-8").splitlines():
            if not z.strip():
                continue
            r = json.loads(z)
            if r.get("model") == "glm" and r.get("arm") == "Y":
                antworten[r["record_id"]] = r
    fehlend = [rid for rid in ids if rid not in antworten]
    lauf_bericht = (json.loads((LAUF / "lauf_bericht.json").read_text(encoding="utf-8"))
                    if (LAUF / "lauf_bericht.json").is_file() else {})

    cache: dict[str, str] = {}
    je: dict[str, dict] = {}
    texte: dict[str, str] = {}
    for rid in ids:
        rec = dict(alle[rid])
        prov = dict(rec.get("provenance") or {})
        prov["study_id"] = rid
        rec["provenance"] = prov
        text = text_von(rec, cache)
        texte[rid] = text
        tabellen = P.tabellen_aus_text(text)
        gold = [(c["field"], c.get("arm") or "intervention", float(c["value"]))
                for c in rec["gold"]["cells"]]
        res = S67.verarbeite(rec, antworten.get(rid), tabellen, text, gold)
        res.setdefault("pred", [])
        res.setdefault("abgelehnt", [])
        je[rid] = res

    gesamt = A.summiere(je)
    nach_typ = {}
    for typ in ("binary", "continuous"):
        teil = {rid: je[rid] for rid in je
                if str(alle[rid]["context"].get("outcome_type")) == typ}
        if teil:
            nach_typ[typ] = {"summe": A.summiere(teil), "records": len(teil)}
    arme = S67.arme(je)
    fp_liste, fn_liste = S67.fehlerlisten(je)
    zellen = S67.zellbilanz(je)
    vertausch = S67.vertauschungen(je)

    abgelehnt: list[dict] = []
    for rid, res in je.items():
        gold_map = {g["field"]: g["value"] for g in res["gold"]}
        for a in res.get("abgelehnt") or []:
            abgelehnt.append(dict(a, record_id=rid,
                                  gold_richtig=S67.ist_nah(a["value"],
                                                           gold_map.get(a["field"]))))

    # FN, deren Goldwert im Dokument nicht steht, sind keine Modellfehler.
    for f in fn_liste:
        text = texte.get(f["record_id"], "")
        if not text or not treffer(text, f"{float(f['gold']):g}"):
            f["klasse"] = "gold_nicht_belegt"
    fn_klassen = Counter(f["klasse"] for f in fn_liste)
    fn_modell = [f for f in fn_liste if f["klasse"] != "gold_nicht_belegt"]
    modell_tp = sum(1 for res in je.values() for k in res["gold_klasse"] if k == "richtig")
    modell_gold = sum(len(res["gold"]) for res in je.values()) - len(
        [f for f in fn_liste if f["klasse"] == "gold_nicht_belegt"])
    modell_recall = modell_tp / modell_gold if modell_gold else 0.0

    belegt = sum(1 for rid, res in je.items() for g in res["gold"]
                 if treffer(texte[rid], f"{g['value']:g}"))
    ausgeschlossen = manifest["ausgeschlossen"]
    je_grund = Counter(a["grund"] for a in ausgeschlossen)

    bericht = {
        "stand": manifest["stand"],
        "quelle": manifest["quelle"],
        "abgrenzung": manifest["abgrenzung"],
        "lauf": {
            "antworten": len(antworten), "erwartet": len(ids),
            "fehlend": len(fehlend),
            "auftraege": lauf_bericht.get("auftraege_gesamt"),
            "versuche": lauf_bericht.get("versuche"),
            "dauer_s": lauf_bericht.get("dauer_s"),
            "exit_code": lauf_bericht.get("exit_code"),
            "zaehler": lauf_bericht.get("zaehler"),
            "workers": lauf_bericht.get("workers"),
        },
        "menge": {
            "records": len(ids),
            "goldzellen": sum(len(je[r]["gold"]) for r in je),
            "gold_belegt": belegt,
            "ausgeschlossen": len(ausgeschlossen),
            "je_grund": dict(je_grund),
        },
        "gesamt": gesamt,
        "nach_typ": nach_typ,
        "arme": arme,
        "vertauschungen": vertausch,
        "zellen": zellen,
        "gatekeeper_abgelehnt": abgelehnt,
        "fehler": {"fp": fp_liste, "fn": fn_liste},
        "fn_klassen": dict(fn_klassen),
        "modell_recall": round(modell_recall, 4),
        "modell_gold": modell_gold,
        "ausgeschlossen": ausgeschlossen,
    }
    (args.out_dir / "yun699_auswertung.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Yun-699 mit dem 88er-Protokoll — Auswertung",
        "",
        f"Stand `{manifest['stand']}`. {len(ids)} bewertbare Records aus 699; "
        f"{len(ausgeschlossen)} ausgeschlossen ({je_grund.get('ohne_gold', 0)} ohne Gold, "
        f"{je_grund.get('ohne_beleg', 0)} ohne eine einzige belegte Goldzahl). "
        f"{bericht['menge']['goldzellen']} Goldzellen, davon {belegt} exakt im Dokument belegt.",
        "",
        "**Abgrenzung:** Der 699er-Korpus und das 95er-Set der bisherigen Pipeline haben "
        "null gemeinsame PMCIDs. Hier laeuft dasselbe Protokoll auf einem anderen Korpus; "
        "die Zahlen sind nicht mit 0,9548 zu vergleichen.",
        "",
        "## 1. Der Lauf",
        "",
        f"- Antworten: {len(antworten)} von {len(ids)} (fehlend {len(fehlend)})",
        f"- Auftraege / Versuche / Dauer: {lauf_bericht.get('auftraege_gesamt', '—')} / "
        f"{lauf_bericht.get('versuche', '—')} / {lauf_bericht.get('dauer_s', '—')} s, "
        f"Exit {lauf_bericht.get('exit_code', '—')}, {lauf_bericht.get('workers', '—')} Threads",
        f"- Zustaende: {lauf_bericht.get('zaehler', '—')}",
        f"- Zellen: {zellen.get('roh', 0)} gelesen, {zellen.get('nach_zielfilter', 0)} nach "
        f"dem Ziel-Filter, {zellen.get('behalten', 0)} vom Gatekeeper behalten",
        "",
        "## 2. Gesamtmetriken",
        "",
        "| Menge | Records | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        zeile_md("**Gesamt**", gesamt, len(ids)),
    ]
    for typ, teil in nach_typ.items():
        md.append(zeile_md(f"davon {typ}", teil["summe"], teil["records"]))
    md += [
        "",
        f"F1 ohne die nicht belegbaren Goldzellen (Modell-Recall auf belegtem Gold): "
        f"**{modell_recall:.4f}** ({modell_tp} von {modell_gold}). Die Differenz ist "
        "kein Modellfehler, sondern Gold, das die Quelle nicht hergibt.",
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
        f"(davon in Paarvertauschung {vertausch['zellvertauschungen_in_paarvertauschung']}; "
        f"Paare {vertausch['paarvertauschungen_anzahl']}, "
        f"einseitig {vertausch['halbe_vertauschungen_anzahl']})",
        "",
        "## 4. Fehler",
        "",
        f"Verbleibend: **{len(fp_liste)} FP** und **{len(fn_liste)} FN**, davon "
        f"{len(fn_modell)} Modell-FN und {fn_klassen.get('gold_nicht_belegt', 0)} FN, "
        "deren Goldwert nicht im Dokument steht.",
        "",
        "### 4.1 False Positives",
        "",
    ]
    if fp_liste:
        md += ["| Record | Feld | Arm | Modellwert | Gold (naechster) | Klasse |",
               "| --- | --- | --- | ---: | ---: | --- |",
               *[f"| `{e['record_id']}` | `{e['feld']}` | {e['arm']} | {e['modellwert']:g} | "
                 f"{e['gold_naechster'] if e['gold_naechster'] is not None else '—'} | "
                 f"`{e['klasse']}` |" for e in fp_liste]]
    else:
        md += ["Keine."]
    md += ["", "### 4.2 False Negatives", ""]
    if fn_liste:
        md += ["| Record | Feld | Arm | Goldwert | Modellwert | Klasse |",
               "| --- | --- | --- | ---: | ---: | --- |",
               *[f"| `{e['record_id']}` | `{e['feld']}` | {e['arm']} | {e['gold']:g} | "
                 f"{e['modellwert'] if e['modellwert'] is not None else '—'} | "
                 f"`{e['klasse']}` |" for e in fn_liste]]
    else:
        md += ["Keine."]
    md += [
        "",
        "## 5. Vom Gatekeeper verworfene Zellen",
        "",
        f"**{len(abgelehnt)}** Zellen nach dem Ziel-Filter verworfen, davon "
        f"**{sum(1 for a in abgelehnt if a['gold_richtig'])}** mit goldrichtigem Wert. "
        "Sie sind keine FP; der Wert fehlt als FN.",
        "",
    ]
    if abgelehnt:
        md += ["| Record | Feld | Arm | Wert | Gold richtig | Grund |",
               "| --- | --- | --- | ---: | --- | --- |",
               *[f"| `{a['record_id']}` | `{a['field']}` | {a['arm']} | {a['value']:g} | "
                 f"{'ja' if a['gold_richtig'] else 'nein'} | {a['grund']} |"
                 for a in abgelehnt]]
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
            md.append(f"| `{grund}` | {len(teil)} | "
                      f"{sum(a['gold_zellen'] for a in teil)} | "
                      f"{sum(a['gold_belegt'] for a in teil)} |")
    md += ["", "Die 23 `ohne_beleg`-Records sind mit dieser Quelle nicht loesbar: "
           "keine ihrer Goldzahlen steht in exakter Form im Dokument. Sie sind nicht "
           "im Nenner, nicht als FN.", ""]
    (args.out_dir / "yun699_auswertung.md").write_text("\n".join(md) + "\n",
                                                       encoding="utf-8", newline="\n")

    print(f"{len(ids)} Records | Gesamt TP {gesamt['tp']} FP {gesamt['fp']} "
          f"FN {gesamt['fn']} P {gesamt['precision']:.4f} R {gesamt['recall']:.4f} "
          f"F1 {gesamt['f1']:.4f}")
    for typ, teil in nach_typ.items():
        s = teil["summe"]
        print(f"  {typ} {teil['records']}: F1 {s['f1']:.4f}")
    print(f"  Arme: " + ", ".join(f"{k} {v['tp']}/{v['fp']}/{v['fn']}"
                                  for k, v in arme.items()))
    print(f"  FN: {len(fn_liste)} ({fn_klassen.get('gold_nicht_belegt', 0)} nicht belegt) | "
          f"FP: {len(fp_liste)} | Modell-Recall {modell_recall:.4f}")
    print(f"  Vertauschungen: {vertausch['zellvertauschungen_anzahl']} Zellen, "
          f"{vertausch['paarvertauschungen_anzahl']} Paare")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
