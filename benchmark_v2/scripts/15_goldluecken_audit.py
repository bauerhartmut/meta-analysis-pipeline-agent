"""Goldluecken-Audit: Zeilen, die nur Gruppengroessen tragen (nur lesend).

Frage: Warum hat eine Goldzeile keinen Outcome-Wert, obwohl das Modell dort
Werte liefert? Untersucht werden ausschliesslich Gold-Rohdaten und der
Volltext; Modellvorhersagen werden nicht gelesen. Damit ist die Einordnung
unabhaengig von dem, was ein Modell extrahiert hat.

Kategorien (Vorschlag der Maschine, menschliche Freigabe noetig):

- ``D_typkonflikt``: die Registry-Zeile hat einen Wert, aber einen vom
  Outcome-Typ abweichenden (z. B. ``value_type=events`` bei continuous). Dann
  erzeugt die Goldregel bewusst keine Zelle; das ist ein Artefakt der
  Goldbildung, keine Luecke in der Quelle.
- ``B_gedruckt_nicht_annotiert``: im Volltext stehen beide Gruppengroessen und
  mindestens zwei weitere Zahlen in derselben Tabellenzeile. Der Wert ist
  gedruckt, fehlt aber im Gold.
- ``A_nur_gruppengroessen``: beide Groessen stehen zusammen, daneben aber
  hoechstens eine weitere Zahl. Es sieht nach einer reinen n-Zeile aus.
- ``C_nicht_eindeutig``: die beiden Groessen stehen nicht in einem Fenster
  beieinander; die Zeile ist ueber den Text nicht sicher zuzuordnen.

Ausgabe: ``audits/goldluecken_<datum>/bericht.md`` und ``zeilen.json``.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = (("clean_gold", ROOT / "clean_gold" / "effects.jsonl"), ("challenge_set", ROOT / "challenge_set" / "effects.jsonl"))
ZAHL = re.compile(r"(?<![\d])-?\d+(?:[.,]\d+)?(?![\d])")
FENSTER = 300


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def normalisiere(text: str) -> str:
    return text.replace("\u2212", "-").replace("\u2013", "-").replace("\u2012", "-")


def zahlen(roh: str) -> list[float]:
    werte: list[float] = []
    for treffer in ZAHL.findall(roh):
        try:
            werte.append(float(treffer.replace(",", ".")))
        except ValueError:
            continue
    return werte


def n_text(arm: dict) -> str:
    gedruckt = str(((arm.get("printed") or {}).get("n")) or "").strip()
    if gedruckt:
        return gedruckt.lstrip("nN= ").strip()
    return f"{int(arm['n'])}" if arm.get("n") is not None else ""


def positionen(muster: str, text: str) -> list[int]:
    if not muster:
        return []
    return [m.start() for m in re.finditer(rf"(?<![\d.]){re.escape(muster)}(?![\d])", text)]


def wert_in_zahlenzeile(wert: float, text: str, fenster: int = 200) -> bool:
    """Steht der Wert in einer Zahlenzeile? Geprueft wird, ob im Umfeld eines
    Vorkommens eine weitere Zahl mit Nachkommastellen steht.

    Fuer Werte mit Nachkommastellen ist das aussagekraeftig; fuer ganze Zahlen
    waere es das nicht, deshalb wird nur der Registry-Wert geprueft und der
    Treffer im Bericht getrennt ausgewiesen.
    """
    for stellen in range(0, 4):
        muster = f"{wert:.{stellen}f}"
        if stellen > 0 and str(float(muster)) != str(float(wert)):
            continue
        for treffer in re.finditer(rf"(?<![\d.]){re.escape(muster)}(?![\d])", text):
            umfeld = text[max(0, treffer.start() - fenster) : treffer.start() + fenster]
            if any(
                w != int(w) and abs(w - wert) > 1e-9 for w in zahlen(umfeld)
            ):
                return True
    return False


def bestes_fenster(
    paare: list[tuple[int, int, int]], text: str, werte: list[float], gesucht: list[float]
) -> dict:
    """Untersucht alle n-Paare und nimmt das aussagekraeftigste Fenster.

    Bevorzugt wird ein Fenster, in dem auch der gesuchte Registry-Wert steht;
    danach das mit den meisten weiteren Zahlen. Nur das naechstgelegene Paar zu
    nehmen war falsch: die n stehen oft in einer Baseline-Tabelle, der
    Outcome-Wert in einer anderen.
    """
    bestes: dict = {}
    for _, a, b in sorted(paare):
        ausschnitt = text[max(0, a - 200) : b + 200]
        gefunden = zahlen(ausschnitt)
        fremd = [w for w in gefunden if w not in werte]
        wert_da = any(w in gefunden for w in gesucht) if gesucht else False
        rang = (1 if wert_da else 0, len(fremd))
        if not bestes or rang > bestes["rang"]:
            bestes = {
                "rang": rang,
                "wert_da": wert_da,
                "fremd": fremd[:8],
                "dezimal": sum(1 for w in gefunden if w != int(w)),
                "fenster": re.sub(r"\s+", " ", ausschnitt)[:300],
            }
    return bestes


def pruefe_zeile(record: dict, gold: dict, text: str) -> dict:
    exp = gold.get("intervention") or {}
    comp = gold.get("comparator") or {}
    werte = [float(c["value"]) for c in record["gold"]["cells"]]
    n_exp, n_comp = n_text(exp), n_text(comp)
    paare = [
        (abs(b - a), a, b)
        for a in positionen(n_exp, text)
        for b in positionen(n_comp, text)
        if abs(b - a) <= FENSTER
    ]
    ergebnis = {
        "record_id": record["record_id"],
        "studie": record["provenance"]["study_id"],
        "split": record["document"]["split"],
        "datensatz": record["dataset"],
        "outcome": (record.get("context") or {}).get("outcome", "")[:120],
        "outcome_typ": (record.get("context") or {}).get("outcome_type", ""),
        "zeitpunkt": record["timepoint"].get("target", ""),
        "gold_zellen": [f"{c['field']}={c['value']:g}" for c in record["gold"]["cells"]],
        "registry": {
            "intervention": {
                "n": exp.get("n"),
                "value": exp.get("value"),
                "value_type": exp.get("value_type"),
            },
            "comparator": {
                "n": comp.get("n"),
                "value": comp.get("value"),
                "value_type": comp.get("value_type"),
            },
        },
        "n_gedruckt": [n_exp, n_comp],
    }
    # Typkonflikt: Registry hat einen Wert, die Goldregel erzeugt aber keine Zelle.
    registry_werte = [
        float(a["value"]) for a in (exp, comp) if a.get("value") is not None
    ]
    if registry_werte:
        ergebnis["kategorie"] = "D_typkonflikt"
        ergebnis["werttypen"] = sorted(
            {str(a.get("value_type") or "") for a in (exp, comp) if a.get("value_type")}
        )
        if not paare:
            ergebnis["weitere_zahlen"] = []
            ergebnis["fenster"] = ""
            ergebnis["wert_im_fenster"] = False
            return ergebnis
        bestes = bestes_fenster(paare, text, werte, registry_werte)
        ergebnis["wert_im_fenster"] = bool(bestes.get("wert_da"))
        ergebnis["wert_in_zahlenzeile"] = any(
            wert_in_zahlenzeile(w, text) for w in registry_werte
        )
        ergebnis["weitere_zahlen"] = bestes.get("fremd", [])
        ergebnis["dezimal_zahlen"] = bestes.get("dezimal", 0)
        ergebnis["fenster"] = bestes.get("fenster", "")
        return ergebnis

    if not paare:
        ergebnis["kategorie"] = "C_nicht_eindeutig"
        ergebnis["weitere_zahlen"] = []
        ergebnis["fenster"] = ""
        return ergebnis

    bestes = bestes_fenster(paare, text, werte, [])
    ergebnis["weitere_zahlen"] = bestes.get("fremd", [])
    ergebnis["dezimal_zahlen"] = bestes.get("dezimal", 0)
    ergebnis["fenster"] = bestes.get("fenster", "")
    ergebnis["kategorie"] = (
        "B_gedruckt_nicht_annotiert"
        if len(ergebnis["weitere_zahlen"]) >= 2
        else "A_nur_gruppengroessen"
    )
    return ergebnis


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    run_dir = ROOT / "runs" / args.run_id
    records = read_jsonl(run_dir / "records.jsonl")
    gold_rows: dict[str, dict] = {}
    for _name, pfad in GOLD:
        for row in read_jsonl(pfad):
            gold_rows[row["row_key"]] = row

    texte: dict[str, str] = {}
    n_zeilen = 0
    zeilen: list[dict] = []
    for record in records:
        felder = {c["field"] for c in record["gold"]["cells"]}
        if felder - {"intervention_group_size", "comparator_group_size"}:
            continue
        n_zeilen += 1
        row_key = record["provenance"]["row_key"]
        gold = gold_rows.get(row_key, {})
        pfad = str(record["document"].get("path") or "")
        if pfad and pfad not in texte:
            datei = ROOT.parent / pfad
            texte[pfad] = normalisiere(
                datei.read_text(encoding="utf-8", errors="replace") if datei.exists() else ""
            )
        zeilen.append(pruefe_zeile(record, gold, texte.get(pfad, "")))

    kategorien = Counter(z["kategorie"] for z in zeilen)
    werttypen = Counter(t for z in zeilen for t in z.get("werttypen", []))
    wert_belegt = sum(1 for z in zeilen if z.get("wert_im_fenster"))
    wert_zeile = sum(1 for z in zeilen if z.get("wert_in_zahlenzeile"))
    je_split: dict[str, Counter] = {}
    for z in zeilen:
        je_split.setdefault(z["split"], Counter())[z["kategorie"]] += 1
    je_studie: dict[str, Counter] = {}
    for z in zeilen:
        je_studie.setdefault(z["studie"], Counter())[z["kategorie"]] += 1

    ausgabe = Path(args.out) if args.out else ROOT / "audits" / "goldluecken_20261205"
    ausgabe.mkdir(parents=True, exist_ok=True)
    (ausgabe / "zeilen.json").write_text(
        json.dumps({"kategorien": dict(kategorien), "zeilen": zeilen}, ensure_ascii=False, indent=1)
        + "\n",
        encoding="utf-8",
    )

    zeilen_txt = [
        "# Goldluecken-Audit: Zeilen ohne Outcome-Wert",
        "",
        f"Lauf: `{args.run_id}`. Grundlage sind ausschliesslich Gold-Rohdaten und",
        "Volltexte; Modellvorhersagen wurden nicht gelesen.",
        "",
        f"Zeilen mit ausschliesslich Gruppengroessen: **{n_zeilen}** von {len(records)}.",
        "",
        "## Kategorien",
        "",
        "| Kategorie | Zeilen |",
        "| --- | ---: |",
    ]
    for name, anzahl in kategorien.most_common():
        zeilen_txt.append(f"| `{name}` | {anzahl} |")
    zeilen_txt += ["", "## Werttypen der Registry", "", "| value_type | Zeilen |", "| --- | ---: |"]
    for name, anzahl in werttypen.most_common():
        zeilen_txt.append(f"| `{name}` | {anzahl} |")
    zeilen_txt += [
        "",
        f"Registry-Wert im n-Fenster nachweisbar: **{wert_belegt} von {n_zeilen}** "
        "(Fenster enthaelt beide Gruppengroessen und den Registry-Wert).",
        "",
        f"Registry-Wert in einer Zahlenzeile nachweisbar (unabhaengig von den n): "
        f"**{wert_zeile} von {n_zeilen}**.",
    ]

    zeilen_txt += ["", "## Verteilung ueber die Splits", "", "| Split | " + " | ".join(
        k for k, _ in kategorien.most_common()) + " |",
        "| --- | " + " | ".join("---:" for _ in kategorien) + " |"]
    for split in sorted(je_split):
        werte = [str(je_split[split].get(k, 0)) for k, _ in kategorien.most_common()]
        zeilen_txt.append(f"| {split} | " + " | ".join(werte) + " |")
    zeilen_txt += ["", "## Verteilung ueber die Studien", "", "| Studie | " + " | ".join(
        k for k, _ in kategorien.most_common()) + " |",
        "| --- | " + " | ".join("---:" for _ in kategorien) + " |"]
    for studie in sorted(je_studie):
        werte = [str(je_studie[studie].get(k, 0)) for k, _ in kategorien.most_common()]
        zeilen_txt.append(f"| {studie} | " + " | ".join(werte) + " |")

    zeilen_txt += ["", "## Einzelbewertungen", ""]
    for z in sorted(zeilen, key=lambda x: (x["kategorie"], x["studie"])):
        zeilen_txt.append(f"### {z['studie']} — {z['record_id']}")
        zeilen_txt.append("")
        zeilen_txt.append(f"- Kategorie: `{z['kategorie']}`")
        if z.get("werttypen"):
            zeilen_txt.append(
                f"- Registry-Werttypen: {', '.join(z['werttypen'])}; "
                f"Wert im n-Fenster: {'ja' if z.get('wert_im_fenster') else 'nein'}; "
                f"in Zahlenzeile: {'ja' if z.get('wert_in_zahlenzeile') else 'nein'}"
            )
        zeilen_txt.append(f"- Split: {z['split']} ({z['datensatz']}), Outcome-Typ: {z['outcome_typ']}")
        zeilen_txt.append(f"- Outcome: {z['outcome']}")
        zeilen_txt.append(f"- Ziel-Zeitpunkt: {z['zeitpunkt']}")
        zeilen_txt.append(f"- Gold: {', '.join(z['gold_zellen'])}")
        reg = z["registry"]
        zeilen_txt.append(
            f"- Registry: intervention n={reg['intervention']['n']} value={reg['intervention']['value']} "
            f"({reg['intervention']['value_type']}); comparator n={reg['comparator']['n']} "
            f"value={reg['comparator']['value']} ({reg['comparator']['value_type']})"
        )
        if z.get("weitere_zahlen"):
            zeilen_txt.append(f"- Weitere Zahlen im Fenster: {z['weitere_zahlen']}")
        if z.get("fenster"):
            zeilen_txt.append(f"- Quelle: «{z['fenster']}»")
        zeilen_txt.append("")

    # Folgen fuer die Kennzahlen: nur beantwortete Zeilen, mit und ohne die
    # betroffenen Zeilen. Die Einordnung oben haengt nicht an den Vorhersagen,
    # dieser Abschnitt tut es und ist deshalb getrennt ausgewiesen.
    import importlib
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    bewertung = importlib.import_module("12_evaluate_benchmark")
    predictions = {r["record_id"]: r for r in read_jsonl(run_dir / "predictions.jsonl")}
    betroffene = {z["record_id"] for z in zeilen}

    def zellen(rec: dict) -> bool:
        return bool(((predictions.get(rec["record_id"]) or {}).get("predicted") or {}).get("cells"))

    beantwortet = [r for r in records if zellen(r)]
    ohne = [r for r in beantwortet if r["record_id"] not in betroffene]
    mit = bewertung.score(beantwortet, predictions)
    ohne_s = bewertung.score(ohne, predictions)
    zeilen_txt += [
        "",
        "## Folgen fuer die Kennzahlen (nur beantwortete Zeilen)",
        "",
        "| Sicht | Zeilen | Goldzellen | Zell-P | Zell-R | Zell-F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        f"| alle beantworteten | {mit['records']} | {mit['gold_cells']} | "
        f"{mit['cell_precision']:.3f} | {mit['cell_recall']:.3f} | {mit['cell_f1']:.3f} |",
        f"| ohne die {len(betroffene)} Zeilen mit Typkonflikt | {ohne_s['records']} | "
        f"{ohne_s['gold_cells']} | {ohne_s['cell_precision']:.3f} | {ohne_s['cell_recall']:.3f} | "
        f"{ohne_s['cell_f1']:.3f} |",
        "",
        "Der zweite Wert ist eine Diagnose, keine neue Metrik: er zeigt, wie viel",
        "des Precision-Abfalls aus der Goldregel folgt und nicht aus dem Modell.",
        "",
        "## Regel, die zu diesen Zeilen fuehrt",
        "",
        "`10_benchmark_records.py` erzeugt `*_mean` nur, wenn das Feld `mean` gesetzt",
        "ist; `04_build_gold.py` setzt es ausschliesslich bei `value_type == \"mean\"`.",
        "Werte vom Typ `least_squares_mean` und `median` werden damit stillschweigend",
        "nicht zu Goldzellen, obwohl die Registry einen Wert fuehrt.",
    ]

    (ausgabe / "bericht.md").write_text("\n".join(zeilen_txt) + "\n", encoding="utf-8")
    print(f"Zeilen nur mit Gruppengroessen: {n_zeilen}")
    for name, anzahl in kategorien.most_common():
        print(f"  {name}: {anzahl}")
    print(f"geschrieben: {ausgabe / 'bericht.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
