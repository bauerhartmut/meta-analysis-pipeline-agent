"""Schritt 17: Belegsammlung fuer die Gold-Adjudikation (nur lesend).

Die Heuristik aus Schritt 16 war nicht belastbar, weil sie eine einzelne
Textzeile ueber einen Suchwert ansteuerte. Hier wird stattdessen auf
Tabellenebene gearbeitet:

1. Der Text wird in Tabellenbloecke zerlegt (``[TABLE n]``-Caption bis zur
   naechsten Caption).
2. Fuer jeden Registry-Wert wird die Zelle gesucht, in der er steht.
3. Aus derselben Zelle werden die gedruckte Fallzahl ``(n)`` und das
   Streuungsmass hinter ``±`` gelesen.
4. Der Spaltenkopf und das Zeilenlabel werden mitgeschrieben, damit Arm und
   Analyse-Methode nachvollziehbar sind.

Das Skript trifft **keine** Entscheidung ueber richtig/falsch. Es schreibt die
Belege als Markdown-Arbeitsblatt und als JSON, damit die Adjudikation von Hand
und nachvollziehbar erfolgen kann. Test-Zeilen werden nicht bearbeitet, sie
bleiben ``audit_exposed``.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = (
    ("clean_gold", ROOT / "clean_gold" / "effects.jsonl"),
    ("challenge_set", ROOT / "challenge_set" / "effects.jsonl"),
)
CAPTION = re.compile(r"^\[TABLE\s+(\d+)\]\s*(.*)$", re.I)
ZAHL = re.compile(r"(?<![\d])-?\d+(?:[.,]\d+)?(?![\d])")


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def normalisiere(text: str) -> str:
    return text.replace("\u2212", "-").replace("\u2013", "-").replace("\u2012", "-")


def wert_muster(wert: float) -> list[str]:
    """Suchmuster fuer einen Wert. Ganzzahlige Muster nur bei ganzen Zahlen:
    ``-1`` darf nicht in ``-1.96`` treffen."""
    muster: list[str] = []
    for anzahl in range(0, 4):
        text = f"{wert:.{anzahl}f}"
        if anzahl == 0 and not float(wert).is_integer():
            continue
        if anzahl > 0 and str(float(text)) != str(float(wert)):
            continue
        muster.append(text)
    return muster


def wert_in_zelle(zelle: str, wert: float) -> bool:
    for muster in wert_muster(wert):
        if re.search(rf"(?<![\d.]){re.escape(muster)}(?![\d.])", zelle):
            return True
    return False


def tabellen(text: str) -> list[dict]:
    """Zerlegt den Text in Tabellenbloecke mit Caption, Kopf- und Datenzeilen."""
    bloecke: list[dict] = []
    aktuell: dict | None = None
    for nummer, zeile in enumerate(text.splitlines(), start=1):
        caption = CAPTION.match(zeile.strip())
        if caption:
            aktuell = {
                "tabelle": caption.group(1),
                "caption": caption.group(2).strip(),
                "start": nummer,
                "zeilen": [],
            }
            bloecke.append(aktuell)
            continue
        if aktuell is None:
            continue
        if "|" in zeile:
            aktuell["zeilen"].append((nummer, zeile.strip()))
        elif aktuell["zeilen"] and not zeile.strip():
            aktuell = None
    return bloecke


def kopf_und_label(block: dict, ziel_nummer: int) -> tuple[str, str]:
    """Spaltenkopf und Zeilenlabel fuer eine Datenzeile bestimmen.

    Der Kopf ist der **gesamte** Tabellenanfang oberhalb der Datenzeile: die
    Statistik steht mal in der ersten Kopfzeile (``Mean (SD) vital signs``),
    mal in einer Zwischenzeile (``Variable | n (%) | LS mean | SE``). Die
    unmittelbar vorangehenden Zeilen sind dagegen Geschwisterzeilen und
    enthalten die Statistik nicht.
    """
    kopf_zeilen: list[str] = []
    label = ""
    for nummer, zeile in block["zeilen"]:
        if nummer > ziel_nummer:
            break
        if nummer == ziel_nummer:
            label = zeile.split("|")[0].strip()
            break
        kopf_zeilen.append(zeile)
    return " ⏎ ".join(kopf_zeilen)[:4000], label


def spalten_kopf(block: dict, ziel_nummer: int, index: int, n_zellen: int) -> tuple[str, str]:
    """Kopfzellen der Spalte, in der der Wert steht (und der Spalte daneben).

    Zugeordnet wird ueber den Zellindex, nicht ueber Textsuche: in einer
    Tabelle stehen mehrere Statistikbegriffe (``LS mean``, ``SE``, ``95% CI``),
    und nur die Spalte der Zelle entscheidet, welcher gilt. Gesucht wird die
    naechste Kopfzeile mit gleicher Zellenzahl.
    """
    muster = re.compile(r"mean|median|\bLS\b|\bSE\b|\bSD\b|\bCI\b", re.I)
    for nummer, zeile in reversed(block["zeilen"]):
        if nummer >= ziel_nummer:
            continue
        zellen = [z.strip() for z in zeile.split("|")]
        if len(zellen) != n_zellen:
            continue
        spalte = zellen[index] if index < len(zellen) else ""
        # Geschwisterzeilen haben in derselben Spalte Zahlen, keine
        # Statistikwoerter; nur echte Kopfzeilen werden akzeptiert.
        if not muster.search(spalte):
            continue
        daneben = zellen[index + 1] if index + 1 < len(zellen) else ""
        return spalte, daneben
    return "", ""


def beleg(record: dict, gold: dict, text: str) -> dict:
    exp = gold.get("intervention") or {}
    comp = gold.get("comparator") or {}
    werte = {
        "intervention": exp.get("value"),
        "comparator": comp.get("value"),
    }
    bloecke = tabellen(text)
    treffer: list[dict] = []
    for arm, wert in werte.items():
        if wert is None:
            continue
        for block in bloecke:
            for nummer, zeile in block["zeilen"]:
                zellen = [z.strip() for z in zeile.split("|")]
                for index, zelle in enumerate(zellen):
                    if not wert_in_zelle(zelle, float(wert)):
                        continue
                    kopf, label = kopf_und_label(block, nummer)
                    # Naechste Kopfzeile oberhalb, die eine Statistik nennt.
                    kopf_stat = ""
                    for _n, _z in block["zeilen"]:
                        if _n >= nummer:
                            break
                        if re.search(r"mean|median|\bLS\b|\bSE\b|\bSD\b", _z, re.I):
                            kopf_stat = _z
                    kopf_spalte, kopf_daneben = spalten_kopf(
                        block, nummer, index, len(zellen)
                    )
                    zelle_daneben = (
                        zellen[index + 1] if index + 1 < len(zellen) else ""
                    )
                    klammer = re.search(r"\(\s*(\d{1,5})\s*\)", zelle)
                    streuung = re.search(
                        r"±\s*(-?\d+(?:[.,]\d+)?)", zelle
                    )
                    treffer.append(
                        {
                            "arm": arm,
                            "tabelle": block["tabelle"],
                            "caption": block["caption"][:160],
                            "zeile": nummer,
                            "spaltenindex": index,
                            "zellen": zellen,
                            "zelle": zelle[:120],
                            "label": label,
                            "kopf": kopf[:4000],
                            "kopf_stat": kopf_stat[:160],
                            "kopf_spalte": kopf_spalte[:120],
                            "kopf_daneben": kopf_daneben[:120],
                            "zelle_daneben": zelle_daneben[:60],
                            "n_gedruckt": int(klammer.group(1)) if klammer else None,
                            "streuung_gedruckt": streuung.group(1) if streuung else "",
                        }
                    )
    return {
        "record_id": record["record_id"],
        "studie": record["provenance"]["study_id"],
        "split": record["document"]["split"],
        "outcome": record.get("outcome", {}).get("target", ""),
        "zeitpunkt": record.get("timepoint", {}).get("target", ""),
        "registry": {
            "werte": werte,
            "value_type": {
                a: (gold.get(a) or {}).get("value_type") for a in ("intervention", "comparator")
            },
            "spread_type": {
                a: (gold.get(a) or {}).get("spread_type") for a in ("intervention", "comparator")
            },
            "n": {a: (gold.get(a) or {}).get("n") for a in ("intervention", "comparator")},
            "printed_n": {
                a: ((gold.get(a) or {}).get("printed") or {}).get("n")
                for a in ("intervention", "comparator")
            },
            "spread": {
                a: (gold.get(a) or {}).get("spread") for a in ("intervention", "comparator")
            },
        },
        "gold_zellen": [c["field"] for c in record["gold"]["cells"]],
        "treffer": treffer,
    }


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
    geprueft: list[dict] = []
    exposed: list[dict] = []
    for record in records:
        felder = {c["field"] for c in record["gold"]["cells"]}
        if felder - {"intervention_group_size", "comparator_group_size"}:
            continue
        gold = gold_rows.get(record["provenance"]["row_key"], {})
        if record["document"]["split"] == "test":
            exposed.append(
                {
                    "record_id": record["record_id"],
                    "studie": record["provenance"]["study_id"],
                    "status": "audit_exposed",
                }
            )
            continue
        pfad = str(record["document"].get("path") or "")
        if pfad and pfad not in texte:
            datei = Path(pfad)
            texte[pfad] = normalisiere(
                datei.read_text(encoding="utf-8", errors="replace") if datei.exists() else ""
            )
        geprueft.append(beleg(record, gold, texte.get(pfad, "")))

    ausgabe = Path(args.out) if args.out else ROOT / "audits" / "goldluecken_20261205"
    ausgabe.mkdir(parents=True, exist_ok=True)
    (ausgabe / "adjudikation_belege.json").write_text(
        json.dumps(
            {"run_id": args.run_id, "audit_exposed": exposed, "zeilen": geprueft},
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )

    # Arbeitsblatt: pro Studie die betroffenen Tabellen einmal vollstaendig,
    # danach je Zeile die Zelle mit Wert, Fallzahl, Kopf und Label.
    t = [
        "# Adjudikation: Belege aus den Publikationen",
        "",
        f"Lauf `{args.run_id}`. Zeilen: **{len(geprueft)}** (Train/Dev).",
        f"Test-Zeilen (nur `audit_exposed`, nicht bearbeitet): {len(exposed)}.",
        "",
        "Keine Entscheidung in diesem Blatt. Es enthaelt nur, was in der Tabelle",
        "steht: Wert, gedruckte Fallzahl in derselben Zelle, Streuung hinter `±`,",
        "Spaltenkopf und Zeilenlabel.",
        "",
    ]
    studien: dict[str, list[dict]] = {}
    for z in geprueft:
        studien.setdefault(z["studie"], []).append(z)

    for studie in sorted(studien):
        zeilen = studien[studie]
        t += [f"## {studie}", ""]
        tabellen_nummern = sorted({tr["tabelle"] for z in zeilen for tr in z["treffer"]})
        for nummer in tabellen_nummern:
            kandidat = next(
                tr for z in zeilen for tr in z["treffer"] if tr["tabelle"] == nummer
            )
            t += [
                f"### Tabelle {nummer}: {kandidat['caption']}",
                "",
                "```",
            ]
            pfad = next(
                str(r["document"]["path"])
                for r in records
                if r["provenance"]["study_id"] == studie
            )
            block = next(b for b in tabellen(texte[pfad]) if b["tabelle"] == nummer)
            for _nummer, block_zeile in block["zeilen"]:
                t.append(block_zeile[:300])
            t += ["```", ""]
        t += [
            "### Zeilen",
            "",
            "| record_id | Registry-Wert | Typ | Zelle | n gedruckt | Gold-n | Label |",
            "| --- | --- | --- | --- | ---: | ---: | --- |",
        ]
        for z in sorted(zeilen, key=lambda x: x["record_id"]):
            exp = z["treffer"][0] if z["treffer"] else {}
            werte = z["registry"]["werte"]
            typ = z["registry"]["value_type"]["intervention"] or ""
            n_gedruckt = exp.get("n_gedruckt")
            n_gold = z["registry"]["n"]["intervention"]
            t.append(
                f"| `{z['record_id']}` | {werte['intervention']} / {werte['comparator']} "
                f"| {typ} | {str(exp.get('zelle') or 'nicht gefunden')[:80]} "
                f"| {n_gedruckt if n_gedruckt is not None else '—'} "
                f"| {n_gold if n_gold is not None else '—'} | {exp.get('label') or ''} |"
            )
        t.append("")
    (ausgabe / "adjudikation_belege.md").write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"Zeilen: {len(geprueft)} | audit_exposed: {len(exposed)}")
    print(f"ohne Treffer: {sum(1 for z in geprueft if not z['treffer'])}")
    print(f"mit n-Abweichung: "
          f"{sum(1 for z in geprueft if any(tr['n_gedruckt'] not in (None, z['registry']['n'].get('intervention')) for tr in z['treffer']))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
