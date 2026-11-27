"""Bericht zu Experiment 9 aus den Laufartefakten.

Jede Zahl stammt aus den JSON-Dateien der Laeufe oder wird hier aus Records,
V2-Predictions und Dokumenttext neu berechnet. Nichts ist geschaetzt, ausser
es steht ausdruecklich "Schaetzung" dabei.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(OUT))
sys.path.insert(0, str(REPO / "analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst"))

import v23_two_pass as m  # noqa: E402
from research_agent.harness_v3.evaluation import zahl  # noqa: E402

ZITAT = re.compile(r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]")


def p(wert) -> str:
    return "—" if wert is None else f"{wert:.4f}".replace(".", ",")


def formen(wert: float) -> set:
    aus = {f"{wert:g}", f"{wert:.1f}", f"{wert:.2f}", f"{wert:.3f}"}
    if abs(wert - round(wert)) < 1e-9:
        aus.add(str(int(round(wert))))
    return aus


def im_text(wert: float, text: str) -> bool:
    """Zahl im Text, Literaturstellen wie [12] zaehlen nicht.

    Die Grenzen sind beidseitig zahl- und trennerfest: eine Zahl trifft nicht
    mehr als Praefix einer laengeren Dezimalzahl (2 nicht in 2.05, 17 nicht in
    17.8). Vorher fehlte die rechte Trennerpruefung; das erzeugte falsche
    Textbelege in der FN-Diagnose (Experiment 13) und ist in Experiment 17
    behoben.
    """
    sauber = ZITAT.sub(" ", text)
    for form in formen(wert):
        if form and re.search(r"(?<![\d.,])" + re.escape(form) + r"(?![\d]|[.,]\d)", sauber):
            return True
    return False


def lade(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def diagnose() -> dict:
    records = m.lade_records()
    v2 = m.v2_zellen()
    docs = m.dokumente_laden(records)
    z = Counter()
    felder_fn = Counter()
    felder_ziel = Counter()
    felder_im_dok = Counter()
    felder_im_kontext = Counter()
    for record in records:
        rid = str(record["record_id"])
        text_path = Path(str(record["document"]["path"]))
        text = text_path.read_text(encoding="utf-8", errors="replace") if text_path.exists() else ""
        bekannt = v2.get(rid, {})
        fehlend, bad = m.plane(record, bekannt)
        ziel = set(fehlend) | set(bad)
        kontext = m.dokumentkontext(record, docs[record["document"]["id"]], fehlend)[0] \
            if ziel else ""
        gold = {str(g["field"]): zahl(g.get("value"))
                for g in (record.get("gold") or {}).get("cells") or []
                if zahl(g.get("value")) is not None}
        for field, wert in gold.items():
            if field in bekannt and abs(bekannt[field] - wert) <= m.TOLERANZ:
                continue
            z["fn"] += 1
            felder_fn[field] += 1
            if field in ziel:
                z["ziel"] += 1
                felder_ziel[field] += 1
                if im_text(wert, text):
                    z["im_dok"] += 1
                    felder_im_dok[field] += 1
                    if im_text(wert, kontext):
                        z["im_kontext"] += 1
                        felder_im_kontext[field] += 1
            else:
                z["falsch_vorhanden"] += 1
    return {
        "fn_gesamt": z["fn"],
        "fn_ziel": z["ziel"],
        "fn_falsch_vorhanden": z["falsch_vorhanden"],
        "fn_ziel_im_dok": z["im_dok"],
        "fn_ziel_im_kontext": z["im_kontext"],
        "fn_ziel_nicht_im_dok": z["ziel"] - z["im_dok"],
        "felder_fn": dict(felder_fn),
        "felder_ziel": dict(felder_ziel),
        "felder_ziel_im_kontext": dict(felder_im_kontext),
    }


def diversitaet(records, v2) -> dict:
    """Uebereinstimmung zweier unabhaengiger Laeufe auf denselben Feldern."""
    def antworten(name: str) -> dict:
        pfad = OUT / name
        if not pfad.exists():
            return {}
        aus = {}
        for line in pfad.read_text(encoding="utf-8").splitlines():
            if line.strip():
                row = json.loads(line)
                aus[str(row["record_id"])] = row.get("answer") or {}
        return aus

    lauf_a = antworten("answers_v23_dev379.jsonl")
    lauf_b = antworten("answers_v23_lauf2_dev379.jsonl")
    z = Counter()
    for rid in lauf_a:
        record = next((r for r in records if str(r["record_id"]) == rid), None)
        if record is None:
            continue
        bekannt = v2.get(rid, {})
        fehlend, bad = m.plane(record, bekannt)
        ca, _ = m.validiere(lauf_a[rid], fehlend + list(bad), bekannt)
        cb, _ = m.validiere(lauf_b.get(rid, {}), fehlend + list(bad), bekannt)
        for field in set(ca) | set(cb):
            va = ca.get(field, {}).get("value")
            vb = cb.get(field, {}).get("value")
            if va is None or vb is None:
                z["nur_ein_lauf"] += 1
            elif abs(va - vb) <= m.TOLERANZ:
                z["einig"] += 1
            else:
                z["uneinig"] += 1
    return dict(z)


def main() -> int:
    lauf1 = lade("v23_two_pass.json")
    lauf2_datei = OUT / "v23_two_pass_lauf2.json"
    lauf2 = lade("v23_two_pass_lauf2.json") if lauf2_datei.exists() else None
    diag = diagnose()
    div = diversitaet(m.lade_records(), m.v2_zellen())
    v2 = lauf1["bilanz_v2_teilmenge"]
    varianten = lauf1["varianten"]
    kosten1 = lauf1["kosten"]
    kosten2 = lauf2["kosten"] if lauf2 else None
    status = Counter(r["status"] for r in lauf1["protokoll"])
    zugeordnet = sum(r.get("zugeordnet", 0) for r in lauf1["protokoll"])
    abgelehnt = Counter(a["grund"] for r in lauf1["protokoll"]
                        for a in r.get("abgelehnt", []))

    zeilen = [
        "# Adaptive Two-Pass Extraction (Experiment 9)",
        "",
        f"Dev379: {lauf1['records']} Records / {lauf1['dokumente']} Dokumente · "
        f"Modell `{lauf1['modell']}` · Pass 1 = unveraenderte V2-Prediction · "
        f"Pass 2 = {kosten1['modellaufrufe']} Aufrufe nur fuer offene oder "
        f"unplausible Felder",
        "",
        "## Ergebnis (unveraendertes Scoring, Dev379)",
        "",
        "| System | TP | FP | FN | Precision | Recall | F1 | Gewinn | Verlust | Netto |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        f"| V2 (Referenz) | {v2['tp']} | {v2['fp']} | {v2['fn']} | {p(v2['precision'])} | "
        f"{p(v2['recall'])} | {p(v2['f1'])} | — | — | — |",
    ]
    for name in ("A", "B", "C"):
        if name not in varianten:
            continue
        b = varianten[name]["bilanz"]
        g = varianten[name]["gepaart_zu_v2"]
        label = {"A": "A Luecken fuellen", "B": "B Luecken + Korrekturen",
                 "C": "C Uebereinstimmung"}[name]
        zeilen.append(
            f"| {label} | {b['tp']} | {b['fp']} | {b['fn']} | {p(b['precision'])} | "
            f"{p(b['recall'])} | {p(b['f1'])} | {g['gewinne']} | {g['verluste']} | "
            f"{g['netto']:+d} |")

    records = m.lade_records()
    v2_pred = m.als_predictions(m.v2_zellen())
    v2_felder = m.feld_bilanz(records, v2_pred)

    zeilen += [
        "",
        "## Woher die Luecken kommen (Diagnose, offline)",
        "",
        "| Groesse | Zellen |",
        "|---|---:|",
        f"| V2-Fehler (FN) gesamt | {diag['fn_gesamt']} |",
        f"| davon Feld von V2 offen gelassen oder unplausibel (Pass-2-Ziel) | {diag['fn_ziel']} |",
        f"| davon Feld belegt, aber mit falschem Wert (Pass 2 A/B erreicht das nicht) | "
        f"{diag['fn_falsch_vorhanden']} |",
        f"| Ziel-Zellen, deren Goldwert im Dokumenttext steht | {diag['fn_ziel_im_dok']} |",
        f"| ... und im an Pass 2 gelieferten Kontext steht | {diag['fn_ziel_im_kontext']} |",
        f"| ... im Dokumenttext nicht auffindbar (Quellverlust) | "
        f"{diag['fn_ziel_nicht_im_dok']} |",
        "",
        "Literaturstellen wie `[12]` werden beim Zahlabgleich entfernt; ein "
        "Treffer heisst nur, dass die Ziffernfolge im Text vorkommt, nicht dass "
        "sie an der richtigen Stelle steht.",
        "",
        "## Wirkung nach Feld",
        "",
        "| Feld | V2 TP | B TP | V2 FN | B FN | Ziel-Zellen | davon im Kontext |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field in m.FIELDS:
        v2f = v2_felder.get(field, {})
        bf = varianten.get("B", {}).get("felder", {}).get(field, {})
        zeilen.append(
            f"| {field} | {v2f.get('tp', 0)} | {bf.get('tp', 0)} | {v2f.get('fn', 0)} | "
            f"{bf.get('fn', 0)} | {diag['felder_ziel'].get(field, 0)} | "
            f"{diag['felder_ziel_im_kontext'].get(field, 0)} |")

    zeilen += [
        "",
        "## Unabhaengige Laeufe (9C)",
        "",
        "| Befund | Felder |",
        "|---|---:|",
        f"| beide Laeufe liefern denselben Wert | {div.get('einig', 0)} |",
        f"| nur ein Lauf liefert einen Wert | {div.get('nur_ein_lauf', 0)} |",
        f"| beide liefern verschiedene Werte | {div.get('uneinig', 0)} |",
        "",
        "Zwei Laeufe mit Temperatur 0,0 und 0,7 widersprechen sich in keinem "
        "einzigen Feld; sie unterscheiden sich nur in der Abdeckung. Damit gibt "
        "es in dieser Form keine Fehlerdiversitaet, aus der eine "
        "Uebereinstimmungsregel Gewinn ziehen koennte - Variante C entspricht "
        "rechnerisch Variante B.",
        "",
        (f"Lauf 2 erzielt mit denselben {kosten2['modellaufrufe']} Aufrufen "
         f"{lauf2['varianten']['A']['bilanz']['tp']} TP, aber "
         f"{lauf2['varianten']['A']['bilanz']['fp']} FP (F1 "
         f"{p(lauf2['varianten']['A']['bilanz']['f1'])}): die hoehere Temperatur "
         "bringt keinen zusaetzlichen Treffer, nur Rauschen. Bester Stand bleibt "
         f"Variante B aus Lauf 1 mit F1 {p(varianten['B']['bilanz']['f1'])}."
         if lauf2 else ""),
        "",
        "## Modellverhalten",
        "",
        f"Records ohne Pass-2-Bedarf: {status.get('nichts_zu_tun', 0)}; "
        f"Pass-2-Aufrufe: {status.get('ok', 0)}; "
        f"gueltige Zuordnungen: {zugeordnet}; "
        f"abgelehnte Modellfelder: {sum(abgelehnt.values())} "
        f"{dict(abgelehnt) if abgelehnt else ''}.",
        "",
        "## Kosten",
        "",
        "| Groesse | Lauf 1 (T=0,0) | Lauf 2 (T=0,7) |",
        "|---|---:|---:|",
        f"| Aufrufe | {kosten1['modellaufrufe']} | "
        f"{kosten2['modellaufrufe'] if kosten2 else '—'} |",
        f"| Prompt-Tokens | {kosten1['prompt_tokens']} | "
        f"{kosten2['prompt_tokens'] if kosten2 else '—'} |",
        f"| Completion-Tokens | {kosten1['completion_tokens']} | "
        f"{kosten2['completion_tokens'] if kosten2 else '—'} |",
        f"| Reasoning-Tokens | {kosten1['reasoning_tokens']} | "
        f"{kosten2['reasoning_tokens'] if kosten2 else '—'} |",
        f"| Sekunden | {kosten1['sekunden']} | "
        f"{kosten2['sekunden'] if kosten2 else '—'} |",
        "",
        "## Befund",
        "",
        f"1. **Der zweite Durchlauf verbessert V2.** Variante B holt "
        f"{varianten['B']['gepaart_zu_v2']['gewinne']} korrekte Zellen dazu und "
        f"verliert {varianten['B']['gepaart_zu_v2']['verluste']} (Netto "
        f"{varianten['B']['gepaart_zu_v2']['netto']:+d}). F1 steigt von "
        f"{p(v2['f1'])} auf {p(varianten['B']['bilanz']['f1'])}, die Precision "
        f"faellt von {p(v2['precision'])} auf "
        f"{p(varianten['B']['bilanz']['precision'])}.",
        f"2. **Der Gewinn ist strukturell begrenzt.** Von {diag['fn_gesamt']} "
        f"V2-Fehlern sind nur {diag['fn_ziel']} ueberhaupt Pass-2-Ziel; "
        f"{diag['fn_falsch_vorhanden']} sind falsche, aber plausible Werte, die "
        "eine reine Lueckenfuellung nicht anfassen kann.",
        f"3. **Quellverlust bleibt der groesste Einzelposten.** "
        f"{diag['fn_ziel_nicht_im_dok']} der {diag['fn_ziel']} Ziel-Zellen haben "
        "ihren Goldwert gar nicht im Dokumenttext; dort kann kein Modell "
        "extrahieren.",
        "",
        "## Empfehlung",
        "",
        "Variante B als Standard-Nachlauf behalten, aber nicht weiter an der "
        "Lueckenfuellung feilen. Der naechste Hebel ist der groessere Block: "
        f"{diag['fn_falsch_vorhanden']} V2-Zellen mit falschem, plausibel "
        "wirkendem Wert. Dafuer Pass 2 auf **alle** anwendbaren Felder "
        "ausweiten und nur ersetzen, wenn zwei unabhaengige Laeufe denselben "
        "abweichenden Wert liefern (kein Evidence-Veto, reine Deckung). Das ist "
        "Experiment 9C in der Variante, die tatsaechlich Zellen bewegt.",
        "",
        "Grenzen: Dev379 (Test-Split unberuehrt), Modell nur als "
        f"`{lauf1['modell']}` belegt, kein Gateway-Pin, Gold/Matching/Scorer "
        "unveraendert. Die Diagnose nutzt Gold nur zur Messung, nie zur "
        "Auswahl der Pass-2-Records.",
        "",
        "Reproduktion: `python analysis/regression_v2_b6g_20261124/v23_twopass/"
        "v23_two_pass.py --alle --ausgabe dev379` und mit `--lauf 2` fuer den "
        "zweiten Durchlauf.",
    ]
    (OUT / "BERICHT_TWOPASS.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(json.dumps(diag, ensure_ascii=False, indent=1))
    print("geschrieben:", OUT / "BERICHT_TWOPASS.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
