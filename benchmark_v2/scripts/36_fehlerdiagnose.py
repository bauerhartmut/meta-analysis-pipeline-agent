"""Schritt 36: mechanische Fehlerdiagnose auf dem kanonischen Snapshot.

Klassifiziert die FP und FN des Snapshots nach pruefbaren Merkmalen, nicht nach
Vermutungen:

FP (vorhergesagt, kein Goldtreffer)
    rundung_oder_format     Wert weicht nur geringfuegig vom Gold ab (< 1 %)
    arm_vertauscht          Wert ist der Goldwert desselben Feldes im anderen Arm
    feld_vertauscht         Wert ist ein Goldwert desselben Arms in einem anderen Feld
    falsche_zeile           Wert ist Goldwert derselben Studie in einer anderen Zeile
    wert_im_text            Zahl steht im Publikationstext, aber nicht als Goldwert
    wert_nicht_im_text      Zahl steht nirgends im Text (Halluzination oder Zahlendreher)

FN (Goldzelle ohne Treffer)
    kein_aufruf             Record hat keine Zeile in predictions.jsonl
    keine_zellen            Zeile existiert, aber ohne Zelle (Abstention oder Fehler)
    in_antwort_nicht_zelle  Goldzahl steht in der Rohantwort, wurde nicht zur Zelle
    nicht_extrahiert        Zahl fehlt auch in der Rohantwort

Grenze: „steht im Text“ belegt keine korrekte Extraktion, es trennt nur
Halluzination von Verortungsfehlern. Read-only, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6
ZAHL = re.compile(r"-?\d[\d.,\u00a0]*\d|-?\d")


def read_jsonl(pfad: Path) -> list[dict]:
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def _normalisiere(roh: str) -> float | None:
    """Tausendertrennzeichen und Komma-Dezimalen vereinheitlichen.

    `1,172` -> 1172, `0,52` -> 0.52, `1.234,5` -> 1234.5. Heuristik, dokumentiert
    in `fehlerdiagnose.md`: mehrdeutige Faelle wie `1.234` bleiben wie gedruckt.
    """
    s = roh.replace("\u00a0", "").replace(" ", "").replace("\u2212", "-").replace("\u2013", "-")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        if re.fullmatch(r"-?\d{1,3}(?:,\d{3})+", s):
            s = s.replace(",", "")
        else:
            s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def zahlen(text: str) -> list[float]:
    werte = (_normalisiere(m) for m in ZAHL.findall(text or ""))
    return [w for w in werte if w is not None]


def trifft(wert: float, kandidaten: list[float], tol: float = 1e-9) -> bool:
    return any(abs(k - wert) <= tol for k in kandidaten)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--snapshot-id", default="2026-12-05_2134")
    parser.add_argument("--model", default="glm")
    args = parser.parse_args()

    run = ROOT / "runs" / args.run_id
    snap = ROOT / "snapshots" / args.snapshot_id
    records = read_jsonl(snap / "records.jsonl")
    latest: dict[str, dict] = {}
    for row in read_jsonl(snap / "predictions.jsonl"):
        if row.get("model") == args.model:
            latest[row["record_id"]] = row

    # Gold je Studie, um Zeilenverwechslungen zu erkennen
    gold_je_studie: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for rec in records:
        for c in rec["gold"]["cells"]:
            arm = c.get("arm") or ("intervention" if c["field"].startswith("intervention") else "comparator")
            gold_je_studie[rec["provenance"]["study_id"]].append((c["field"], arm, float(c["value"])))

    fp_klassen: dict[str, Counter] = defaultdict(Counter)
    fn_klassen: dict[str, Counter] = defaultdict(Counter)
    beispiele: list[dict] = []
    fehlend_text = 0

    for rec in records:
        rid = rec["record_id"]
        studie = rec["provenance"]["study_id"]
        row = latest.get(rid)
        gold = []
        for c in rec["gold"]["cells"]:
            arm = c.get("arm") or ("intervention" if c["field"].startswith("intervention") else "comparator")
            gold.append({"field": c["field"], "arm": arm, "value": float(c["value"])})
        pred = [
            {"field": c["field"], "arm": c.get("arm") or "", "value": float(c["value"]),
             "timepoint": c.get("timepoint") or ""}
            for c in ((row or {}).get("predicted") or {}).get("cells", [])
            if c.get("field") and c.get("value") is not None
        ]

        # document.path ist relativ zum Repo-Root, nicht zu benchmark_v2
        relativ = rec.get("document", {}).get("path") or ""
        text_pfad = (ROOT / relativ) if (ROOT / relativ).exists() else (ROOT.parent / relativ)
        text = text_pfad.read_text(encoding="utf-8", errors="ignore") if text_pfad.exists() else ""
        if not text:
            fehlend_text += 1
        text_zahlen = zahlen(text)

        # Matching wie im Scorer
        used: set[int] = set()
        for g in gold:
            cand = [(abs(p["value"] - g["value"]), i) for i, p in enumerate(pred)
                    if i not in used and p["field"] == g["field"]]
            if cand:
                d, i = min(cand)
                if d <= TOL:
                    used.add(i)
                    g["tp"] = i
                    pred[i]["tp"] = True

        # FN
        for g in gold:
            if "tp" in g:
                continue
            if row is None:
                fn_klassen[g["field"]]["kein_aufruf"] += 1
                continue
            if not pred:
                fn_klassen[g["field"]]["keine_zellen"] += 1
                continue
            roh = zahlen(row.get("content") or "")
            klasse = "in_antwort_nicht_zelle" if trifft(g["value"], roh) else "nicht_extrahiert"
            fn_klassen[g["field"]][klasse] += 1
            if klasse == "in_antwort_nicht_zelle" and len(beispiele) < 25:
                beispiele.append({"art": "FN", "record_id": rid, "feld": g["field"],
                                  "gold": g["value"], "klasse": klasse})

        # FP
        for i, p in enumerate(pred):
            if p.get("tp"):
                continue
            v = p["value"]
            gleiches_feld_anderer_arm = [
                g for g in gold if g["field"] == p["field"] and g["arm"] != p["arm"]
                and abs(g["value"] - v) <= TOL
            ]
            anderes_feld_gleicher_arm = [
                g for g in gold if g["field"] != p["field"] and g["arm"] == p["arm"]
                and abs(g["value"] - v) <= TOL
            ]
            andere_zeile = [
                (f, a, gv) for (f, a, gv) in gold_je_studie[studie]
                if f == p["field"] and abs(gv - v) <= TOL
            ]
            nah = [g for g in gold if g["field"] == p["field"] and g["arm"] == p["arm"]
                   and 0 < abs(g["value"] - v) <= max(1e-9, 0.01 * abs(v))]
            if nah:
                klasse = "rundung_oder_format"
            elif gleiches_feld_anderer_arm:
                klasse = "arm_vertauscht"
            elif anderes_feld_gleicher_arm:
                klasse = "feld_vertauscht"
            elif andere_zeile:
                klasse = "falsche_zeile"
            elif trifft(v, text_zahlen):
                klasse = "wert_im_text"
            elif trifft(abs(v), text_zahlen):
                klasse = "vorzeichen_abweichend"
            else:
                klasse = "wert_nicht_im_text"
            fp_klassen[p["field"]][klasse] += 1
            if len(beispiele) < 25:
                beispiele.append({"art": "FP", "record_id": rid, "feld": p["field"], "arm": p["arm"],
                                  "wert": v, "klasse": klasse})

    fp_gesamt = Counter()
    fn_gesamt = Counter()
    for c in fp_klassen.values():
        fp_gesamt.update(c)
    for c in fn_klassen.values():
        fn_gesamt.update(c)

    felder = sorted(set(fp_klassen) | set(fn_klassen))
    out = ROOT / "audits" / "goldluecken_20261205"
    bericht = {
        "snapshot_id": args.snapshot_id,
        "fp_gesamt": sum(fp_gesamt.values()),
        "fn_gesamt": sum(fn_gesamt.values()),
        "fp_nach_klasse": dict(fp_gesamt),
        "fn_nach_klasse": dict(fn_gesamt),
        "fp_nach_feld": {f: dict(fp_klassen[f]) for f in felder},
        "fn_nach_feld": {f: dict(fn_klassen[f]) for f in felder},
        "records_ohne_text": fehlend_text,
        "beispiele": beispiele,
    }
    (out / "fehlerdiagnose.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    fp_sort = sorted(fp_gesamt.items(), key=lambda x: -x[1])
    fn_sort = sorted(fn_gesamt.items(), key=lambda x: -x[1])
    md = [
        "# Fehlerdiagnose — wo der Agent scheitert",
        "",
        f"Snapshot `{args.snapshot_id}`: {bericht['fp_gesamt']} FP, {bericht['fn_gesamt']} FN.",
        "Klassifikation nach pruefbaren Merkmalen (Wertvergleich gegen Gold, gegen",
        "andere Zeilen der Studie und gegen die Zahlen im Publikationstext).",
        "",
        "## FP — vorhergesagt, aber falsch",
        "",
        "| Klasse | Anzahl | Bedeutung |",
        "| --- | ---: | --- |",
    ]
    bedeutung_fp = {
        "rundung_oder_format": "weicht nur geringfuegig vom Gold ab",
        "arm_vertauscht": "richtige Zahl, falscher Arm",
        "feld_vertauscht": "richtige Zahl, falsches Feld (z. B. Mittelwert als Streuung)",
        "falsche_zeile": "Goldwert derselben Studie aus anderer Zeile",
        "wert_im_text": "Zahl steht im Text, aber nicht als dieser Goldwert",
        "vorzeichen_abweichend": "Betrag steht im Text, Vorzeichen nicht",
        "wert_nicht_im_text": "Zahl steht nirgends im Text",
    }
    md += [f"| `{k}` | {v} | {bedeutung_fp.get(k, '')} |" for k, v in fp_sort]
    md += ["", "## FN — Goldwert nicht geliefert", "", "| Klasse | Anzahl | Bedeutung |", "| --- | ---: | --- |"]
    bedeutung_fn = {
        "kein_aufruf": "Record wurde nie aufgerufen",
        "keine_zellen": "Antwort ohne Zelle (Abstention oder Fehler)",
        "in_antwort_nicht_zelle": "Zahl steht in der Rohantwort, wurde nicht zur Zelle",
        "nicht_extrahiert": "Zahl fehlt auch in der Rohantwort",
    }
    md += [f"| `{k}` | {v} | {bedeutung_fn.get(k, '')} |" for k, v in fn_sort]

    md += ["", "## Je Feld", "", "| Feld | FP | davon im Text | davon Arm/Feld/Zeile | FN | davon in Rohantwort |",
           "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for f in felder:
        fp = fp_klassen[f]
        fn = fn_klassen[f]
        md.append(
            f"| `{f}` | {sum(fp.values())} | {fp.get('wert_im_text', 0) + fp.get('wert_nicht_im_text', 0)} "
            f"| {fp.get('arm_vertauscht', 0) + fp.get('feld_vertauscht', 0) + fp.get('falsche_zeile', 0) + fp.get('rundung_oder_format', 0)} "
            f"| {sum(fn.values())} | {fn.get('in_antwort_nicht_zelle', 0)} |"
        )

    md += [
        "",
        "## Was das heisst",
        "",
        "- FP mit `wert_im_text` sind **keine Halluzinationen**: die Zahl steht in der",
        "  Publikation, wird aber dem falschen Feld, Arm, Zeitpunkt oder Outcome",
        "  zugeordnet. Das ist ein Verortungsproblem, kein Erfindungsproblem.",
        "- `wert_nicht_im_text` ist der harte Kern: Zahlen, die so nicht gedruckt sind.",
        "- FN mit `in_antwort_nicht_zelle` sind **Parseverluste**: das Modell hatte die",
        "  Zahl, die Extraktion hat sie nicht als Zelle uebernommen.",
        "- FN mit `kein_aufruf` und `keine_zellen` sind keine Modellfehler.",
        "",
        "## Grenzen",
        "",
        "- „Zahl im Text“ belegt nicht, dass die Extraktion semantisch richtig ist. Es",
        "  trennt nur Erfindung von Verortung.",
        "- Zahlenvergleich ist tokenbasiert und normalisiert: Tausendertrennzeichen",
        "  (`1,172`), Komma-Dezimalen (`0,52`) und Unicode-Minus werden vereinheitlicht;",
        "  mehrdeutige `1.234` bleiben wie gedruckt. Ein Treffer irgendwo im Dokument",
        "  zaehlt — das macht `wert_im_text` grosszuegig, nicht streng.",
        "- Die Klassifikation ist mechanisch, keine semantische Pruefung: eine Zahl im",
        "  Text kann trotzdem aus der falschen Tabelle stammen.",
        "- Keine Aussage ueber Goldfehler; dafuer braucht es die Adjudikation.",
        "",
    ]
    (out / "fehlerdiagnose.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"FP {bericht['fp_gesamt']} | FN {bericht['fn_gesamt']} | Records ohne Text {fehlend_text}")
    print("FP:", fp_sort)
    print("FN:", fn_sort)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
