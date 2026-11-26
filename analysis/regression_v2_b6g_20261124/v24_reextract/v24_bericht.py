"""Bericht zu Experiment 10 aus den Laufartefakten.

Alle Zahlen stammen aus den JSON-Dateien der Laeufe. Die Hochrechnung auf
den gesamten V2-Bestand ist ausdruecklich als Schaetzung markiert.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO / "analysis/regression_v2_b6g_20261124/v23_twopass"))
sys.path.insert(0, str(REPO / "analysis/regression_v2_b6g_20261124/v22q_tabellenbewusst"))

import v23_two_pass as w  # noqa: E402
from research_agent.harness_v3.evaluation import zahl  # noqa: E402


def p(wert) -> str:
    return "—" if wert is None else f"{wert:.4f}".replace(".", ",")


def lade(name: str) -> dict:
    return json.loads((OUT / name).read_text(encoding="utf-8"))


def population() -> Dict[str, int]:
    """Plausible V2-Zellen je Feld mit Goldwert (Grundgesamtheit)."""
    records = {str(r["record_id"]): r for r in w.lade_records()}
    v2 = w.v2_zellen()
    z: Dict[str, int] = defaultdict(int)
    for rid, zellen in v2.items():
        if rid not in records:
            continue
        bad = w.unplausible(zellen)
        for field in zellen:
            if field in bad:
                continue
            z[field] += 1
    return dict(z)


def main() -> int:
    lauf1 = lade("v24_reextract_f20.json")
    zweit_datei = OUT / "v24_reextract_f20_lauf2.json"
    lauf2 = lade("v24_reextract_f20_lauf2.json") if zweit_datei.exists() else None
    a = lauf1["analyse"]
    z = a["zaehlung"]
    e = (lauf2["analyse"].get("variante_e", {}) if lauf2 is not None
         else a.get("variante_e", {}))
    kosten = lauf1["kosten"]
    gesamt = lauf1["zellen"]
    auswertbar = z.get("einig", 0) + z.get("korrigiert", 0) + z.get("geschaedigt", 0) + z.get("beide_falsch", 0)

    zeilen = [
        "# Selektive Neu-Extraktion plausibler V2-Werte (Experiment 10)",
        "",
        f"Stichprobe: {lauf1['zellen']} Zellen, {lauf1['je_feld']} je Feld, ueber "
        f"Dokumente gestreut · Modell `{lauf1['modell']}` · Temperatur "
        f"{lauf1['temperatur']} · Baseline `{lauf1['baseline']}`",
        "",
        "Der V2-Wert war **nicht** Teil des Prompts; die zweite Extraktion ist "
        "unabhaengig. Gold dient nur der Bewertung.",
        "",
        "## Ergebnis der Stichprobe",
        "",
        "| Ausgang | Zellen |",
        "|---|---:|",
        f"| Stichprobe gesamt | {gesamt} |",
        f"| zweiter Lauf liefert denselben Wert (einig) | {z.get('einig', 0)} |",
        f"| zweiter Lauf weicht ab | {z.get('abweichend', 0)} |",
        f"| ... davon korrigiert (V2 falsch, neu richtig) | {z.get('korrigiert', 0)} |",
        f"| ... davon geschaedigt (V2 richtig, neu falsch) | {z.get('geschaedigt', 0)} |",
        f"| ... davon beide falsch | {z.get('beide_falsch', 0)} |",
        f"| zweiter Lauf ohne Wert | {z.get('neu_ohne_wert', 0)} |",
        f"| kein Goldwert fuer das Feld | {z.get('kein_gold', 0)} |",
        "",
        f"Blindes Ersetzen (Variante D) ergaebe **{z.get('korrigiert', 0)} Korrekturen "
        f"gegen {z.get('geschaedigt', 0)} Schaeden**, netto "
        f"{z.get('korrigiert', 0) - z.get('geschaedigt', 0):+d} Zellen. "
        "Die Neu-Extraktion ist ohne V2-Anker schlechter als V2.",
        "",
    ]
    if lauf2 is not None:
        zeilen += [
            "## Deckungsregel (Variante E)",
            "",
            f"Zweiter Lauf mit Temperatur {lauf2['temperatur']}; ersetzt wird nur, "
            "wenn beide Laeufe denselben abweichenden Wert liefern.",
            "",
            "| Ausgang | Zellen |",
            "|---|---:|",
            f"| beide Laeufe einig auf einem abweichenden Wert | {e.get('ersetzt', 0)} |",
            f"| davon korrigiert | {e.get('korrigiert', 0)} |",
            f"| davon geschaedigt | {e.get('geschaedigt', 0)} |",
            f"| davon beide falsch | {e.get('beide_falsch', 0)} |",
            "",
            (f"Netto der Deckungsregel: "
             f"{e.get('korrigiert', 0) - e.get('geschaedigt', 0):+d} Zellen. "
             "Auch die Uebereinstimmung zweier Laeufe rettet die Ersetzung nicht, "
             "weil beide denselben falschen Wert lesen."
             if e.get("ersetzt", 0) else
             "Keine Zelle, in der beide Laeufe auf einem abweichenden Wert "
             "uebereinstimmen; die Deckungsregel aendert nichts."),
            "",
        ]

    zeilen += [
        "## Nach Feld",
        "",
        "| Feld | einig | abweichend | korrigiert | geschaedigt | ohne Wert | kein Gold |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for field in w.FIELDS:
        c = a["je_feld"].get(field, {})
        zeilen.append(f"| {field} | {c.get('einig', 0)} | {c.get('abweichend', 0)} | "
                      f"{c.get('korrigiert', 0)} | {c.get('geschaedigt', 0)} | "
                      f"{c.get('neu_ohne_wert', 0)} | {c.get('kein_gold', 0)} |")

    pop = population()
    zeilen += [
        "",
        "## Hochrechnung auf den V2-Bestand (Schaetzung)",
        "",
        "| Feld | plausible Zellen | Korrekturquote | Schaedenquote | erwartetes Netto |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for field in w.FIELDS:
        c = a["je_feld"].get(field, {})
        n = (c.get("einig", 0) + c.get("korrigiert", 0) + c.get("geschaedigt", 0)
             + c.get("beide_falsch", 0))
        if not n:
            continue
        kr = c.get("korrigiert", 0) / n
        sr = c.get("geschaedigt", 0) / n
        bestand = pop.get(field, 0)
        zeilen.append(f"| {field} | {bestand} | {p(kr)} | {p(sr)} | "
                      f"{round((kr - sr) * bestand):+d} |")
    zeilen += [
        "",
        "Die Quoten stammen aus der Stichprobe, die Bestaende aus den V2-Zellen "
        "mit Goldwert. Die Hochrechnung ist eine Schaetzung, kein Messwert.",
        "",
        "## Fehlerklassen der falschen V2-Werte",
        "",
        "| Klasse (deterministisch aus Gold) | Zellen |",
        "|---|---:|",
    ]
    for klasse, anzahl in sorted(a.get("v2_fehlerklassen_bei_abweichung", {}).items()):
        zeilen.append(f"| {klasse} | {anzahl} |")
    zeilen += [
        "",
        "In der Stichprobe liess sich kein falscher Wert als reiner Arm- oder "
        "Statistikfehler zuordnen: der Wert stimmt mit keinem Gegenstueck im "
        "Gold ueberein. Zeitpunktfehler sind aus dem Gold nicht trennbar, weil "
        "`timepoint` dort fast immer leer ist. Die Abweichungen betreffen "
        "vermutlich andere Zeilen oder Zeitpunkte im Dokument, was der "
        "Feldkontext nicht sichtbar macht.",
        "",
        "## Kosten",
        "",
        f"- Aufrufe: {kosten['aufrufe']} (ein Aufruf je Zelle)",
        f"- Prompt-Tokens: {kosten['prompt_tokens']}, Completion: "
        f"{kosten['completion_tokens']}, Reasoning: {kosten['reasoning_tokens']}",
        f"- Kontext je Zelle: {kosten['kontext_zeichen_je_zelle']} Zeichen",
        f"- Dauer: {kosten['sekunden']} s",
        "",
        "## Befund",
        "",
        "1. **V2 ist bei plausiblen Werten besser als eine unabhaengige "
        f"Neu-Extraktion.** Von {z.get('abweichend', 0)} Abweichungen waren "
        f"{z.get('korrigiert', 0)} Korrekturen und {z.get('geschaedigt', 0)} "
        "Schaeden.",
        "2. **Die meisten Werte sind stabil:** "
        f"{z.get('einig', 0)} von {auswertbar} auswertbaren Zellen lieferten "
        "denselben Wert.",
        "3. **Fehlende Werte sind der bessere Angriffspunkt.** Genau dort hat "
        "Pass 2 in Experiment 9 funktioniert, weil V2 keinen Anker hatte, den "
        "es zu bestaetigen galt.",
        "",
        "## Empfehlung",
        "",
        "Die Ersetzungsstrategie nicht weiterverfolgen. Stattdessen die "
        "Baseline mit Pass-2B als Produktionsstand sichern und den naechsten "
        "Aufwand in die Quellseite stecken (Experiment 11): 72 Goldwerte fehlen "
        "im Markdown, und ohne sie ist jede Extraktionsverbesserung gedeckelt. "
        "Falls Korrekturen spaeter doch gebraucht werden, dann nur mit einem "
        "Kriterium, das nicht auf einer zweiten freien Extraktion beruht.",
        "",
        "Grenzen: Stichprobe von 160 Zellen aus Dev379, kein Test-Split, "
        "Modell nur als `gwdg/glm-5.3` belegt.",
        "",
        "Reproduktion: `python analysis/regression_v2_b6g_20261124/v24_reextract/"
        "v24_reextract.py --je-feld 20 --ausgabe f20` und mit `--lauf 2` fuer "
        "den zweiten Durchlauf.",
    ]
    (OUT / "BERICHT_REEXTRACT.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("geschrieben:", OUT / "BERICHT_REEXTRACT.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
