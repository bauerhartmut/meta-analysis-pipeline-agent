"""Transfer-Check: die sieben Studien ohne JATS-XML (`nur_pdf`).

Fragt offline, ob die Erfolgsarchitektur (`target_fields` im Prompt,
Belegpflicht, `reasoning_effort: low`) auf die PDF-Studien uebertragbar ist:

- wie die Volltexte dort vorliegen (Tabellen als Pipe-Zeilen, Captions),
- wie viele Records und Goldzellen betroffen sind,
- wie viele Goldzahlen im Text und in einer Tabellenzeile stehen,
- wie viele Modellaufrufe ein einmaliger Validierungslauf braucht.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import evidenz as EV  # noqa: E402
import jats_eingabe as JE  # noqa: E402
import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
VERFUEGBARKEIT = AUS / "xml_verfuegbarkeit.json"
PIPE = re.compile(r"^\s*\|.*\|")


def nur_pdf() -> tuple[dict[str, dict], int]:
    """PMCID -> Studiendetail, plus die Anzahl aller `nur_pdf`-Studien."""
    if not VERFUEGBARKEIT.is_file():
        return {}, 0
    daten = json.loads(VERFUEGBARKEIT.read_text(encoding="utf-8"))
    out = {}
    for s in daten.get("details") or []:
        if s.get("klasse") == "nur_pdf":
            out[s.get("pmcid")] = s
    return out, int((daten.get("klassen") or {}).get("nur_pdf") or len(out))


def tabellenblock_zeilen(text: str) -> set[int]:
    """Zeilennummern, die zu einem zusammenhaengenden Pipe-Block gehoeren."""
    zeilen = text.splitlines()
    drin: set[int] = set()
    i = 0
    while i < len(zeilen):
        if PIPE.match(zeilen[i]):
            j = i
            while j < len(zeilen) and PIPE.match(zeilen[j]):
                drin.add(j)
                j += 1
            i = j
        else:
            i += 1
    return drin


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    pdf, pdf_klassifiziert = nur_pdf()
    records = JE.lade_records()
    tabellen = JT.alle_tabellen()
    je_studie: Counter = Counter()
    zellen: Counter = Counter()
    zeilen: list[dict] = []
    gesamt = Counter()
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in pdf:
            continue
        pfad = REPO / ((rec.get("document") or {}).get("path") or "")
        text = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
        block = tabellenblock_zeilen(text)
        blocktext = "\n".join(z for i, z in enumerate(text.splitlines()) if i in block)
        gold = [c["value"] for c in rec["gold"]["cells"]]
        in_text = sum(1 for w in gold if EV.zahlen(text) and any(abs(abs(x) - abs(w)) <= 1e-9
                                                                for x in EV.zahlen(text)))
        in_tabelle = sum(1 for w in gold if any(abs(abs(x) - abs(w)) <= 1e-9
                                               for x in EV.zahlen(blocktext)))
        felder = JE.ziel_felder(rec, "auftrag")
        zeilen.append({
            "record_id": rec["record_id"], "pmcid": pmcid,
            "studie": rec["provenance"].get("study_id"),
            "outcome": (rec.get("context") or {}).get("outcome"),
            "outcome_type": (rec.get("context") or {}).get("outcome_type"),
            "zeichen": len(text), "pipe_zeilen": len(block),
            "captions": len(re.findall(r"\[table", text, re.IGNORECASE)),
            "goldzellen": len(gold), "gold_im_text": in_text, "gold_in_tabelle": in_tabelle,
            "ziel_felder": len(felder),
            "hat_jats_tabellen": bool(tabellen.get(pmcid)),
            "beleg_als_text": in_text,  # source_table_id="text" braucht nur eine Fundstelle
        })
        je_studie[pmcid] += 1
        zellen[pmcid] += len(gold)
        gesamt["gold"] += len(gold)
        gesamt["im_text"] += in_text
        gesamt["in_tabelle"] += in_tabelle
        gesamt["pipe_zeilen"] += len(block)

    aufrufe = len(zeilen)
    versuche = round(aufrufe * 60 / 57)  # Retry-Quote des 57er-Laufs (60 Versuche)
    bericht = {
        "studien_klassifiziert": pdf_klassifiziert,
        "studien": len(je_studie),
        "records": aufrufe,
        "goldzellen": gesamt["gold"],
        "gold_im_text": gesamt["im_text"],
        "gold_in_tabelle": gesamt["in_tabelle"],
        "pipe_zeilen": gesamt["pipe_zeilen"],
        "aufrufe_geschaetzt": aufrufe,
        "versuche_mit_retries": versuche,
        "je_studie": {pm: {"records": je_studie[pm], "goldzellen": zellen[pm]}
                      for pm in sorted(je_studie)},
        "je_record": zeilen,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "pdf_transfer_check.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    quote = (gesamt["im_text"] / gesamt["gold"]) if gesamt["gold"] else 0.0
    md = ["# Transfer-Check: die sieben Studien ohne JATS-XML", "",
          "Read-only erzeugt von `62_pdf_transfer_check.py`, ohne Netz und ohne "
          "Modellaufrufe. Grundlage sind die im Repo vorhandenen Volltexte der "
          "v8-Records und die Klassifikation aus `xml_verfuegbarkeit.json`.", "",
          f"- Studien `nur_pdf`: **{pdf_klassifiziert}** klassifiziert, davon "
          f"**{len(je_studie)}** mit v8-Records",
          f"- Records: **{aufrufe}**, Goldzellen: **{gesamt['gold']}**",
          f"- Goldzahlen im Volltext: **{gesamt['im_text']}** ({quote:.1%}); davon in "
          f"einer Pipe-Tabellenzeile: **{gesamt['in_tabelle']}**",
          f"- Modellaufrufe fuer einen einmaligen Validierungslauf: **{aufrufe}** "
          f"(mit der Retry-Quote des 57er-Laufs rund {versuche} Versuche)", "",
          "## Je Studie", "",
          "| PMCID | Records | Goldzellen |", "| --- | ---: | ---: |"]
    md += [f"| `{pm}` | {je_studie[pm]} | {zellen[pm]} |" for pm in sorted(je_studie)]
    md += ["", "## Je Record", "",
           "| Record | PMCID | Outcome | Zeichen | Pipe-Zeilen | Captions | Gold | im Text "
           "| in Tabelle | Ziel-Felder |", "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for z in zeilen:
        md.append(f"| `{z['record_id'][-8:]}` | {z['pmcid']} | {(z['outcome'] or '')[:34]} "
                  f"| {z['zeichen']} | {z['pipe_zeilen']} | {z['captions']} | {z['goldzellen']} "
                  f"| {z['gold_im_text']} | {z['gold_in_tabelle']} | {z['ziel_felder']} |")
    md += ["", "## Ist die Architektur uebertragbar?", "",
           "- **`target_fields` im Prompt: ja.** Die Felder kommen aus dem Auftrag "
           "(`gold.cells[].field`), nicht aus dem Dokument; die Records existieren bereits.",
           "- **Belegpflicht: ja, aber ohne Tabellen-IDs.** Die Volltexte haben keine "
           "`<table-wrap>`-IDs; Zellen muessen mit `source_table_id: \"text\"` und einem "
           "woertlichen Zitat belegt werden — dieser Pfad existiert im Gatekeeper "
           "(`evidenz.pruefe`) und akzeptiert Zahlen im Zitat.",
           "- **`reasoning_effort: low`: ja.** Das ist eine Lauf-Einstellung, unabhaengig "
           "vom Dokumentformat.",
           "- **Strukturierte Tabellen: nein.** Die Tabellen liegen als Pipe-Zeilen mit "
           "`[Table n]`-Caption vor, ohne Spaltenpfade und ohne Zeilenindizes; der "
           "Spaltenkopf ist die erste Pipe-Zeile. Genau die Struktur, die im JATS-Pfad "
           "den Unterschied machte, fehlt hier.", "",
           "## Grenzen", "",
           "- `gold_im_text` und `gold_in_tabelle` pruefen nur, ob die Zahl irgendwo "
           "vorkommt; bei kleinen Zahlen (4, 8, 57) ist das kaum trennscharf. Beide "
           "Werte sind Obergrenzen der Erreichbarkeit, keine Trefferquote.", "",
           "- `PMC10653654` ist als `nur_pdf` klassifiziert, hat aber keinen v8-Record; "
           "er zaehlt in der Klassifikation, nicht in der Record-Zahl.", "",
           "- Die Retry-Quote stammt aus einem Lauf mit 57 Records und ist eine "
           "Schaetzung fuer die Aufwandsplanung, keine Messung.", ""]
    (out / "pdf_transfer_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: bericht[k] for k in ("studien", "records", "goldzellen",
                                              "gold_im_text", "gold_in_tabelle",
                                              "aufrufe_geschaetzt", "versuche_mit_retries")},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
