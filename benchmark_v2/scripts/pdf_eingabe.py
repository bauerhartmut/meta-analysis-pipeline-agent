"""Strukturierte Eingabe fuer die sieben Studien ohne JATS-XML (`nur_pdf`).

Der Schritt 62 hat gezeigt, woran ein Netzlauf auf den 22 PDF-Records scheitern
wuerde: die Tabellen liegen nur als Textzeilen vor. Der dort benutzte Zaehler
(`^\\s*\\|.*\\|`) war allerdings zu streng — er traf nur Zeilen, die **mit**
einem Pipe beginnen. In den Volltexten tragen aber nur die Kopfzeilen ein
fuehrendes Pipe; die Koerperzeilen trennen ihre Zellen mit `" | "` ohne
fuehrendes Zeichen. Genau deshalb standen dort 30/94 Goldzellen „in einer
Tabellenzeile", obwohl die Zeilen gedruckt vorliegen.

Dieses Modul liest die PDF-Tabellen dort, wo sie stehen, und baut exakt die
Struktur von `jats_tabellen.py`:

    [Table n] <Caption>
    <Kopfzeile mit | als Trenner>
    <Koerperzeilen, optional Sektionszeilen ohne |>

wird zu `id`, `label`, `caption`, `spaltenpfade`, `zeilen` (mit `label` und
`label_quelle`), `raster`, `zellen`, `markdown`. Der Spaltenkopf ist die erste
Pipe-Zeile, das Zeilenlabel die erste Zelle, Sektionszeilen (`Laboratory`,
`Body Size`) werden zu eigenen Zeilen mit `label_quelle: "sektion"`.

Danach laeuft dieselbe Absatzauswahl wie im JATS-Pfad
(`jats_eingabe.baue_eingabe`), nur mit maskierten Tabellenzeilen: sonst
wuerden lange Tabellenzeilen als „Absaetze" ein zweites Mal Budget kosten.

Bewusst konservativ: keine Spaltenbedeutung wird geraten. Fehlt eine
Kopfzeile, heisst die Spalte im Markdown `Spalte n` — wie bei JATS. Eine
zweite Kopfzeile wird nur angenommen, wenn sie dieselbe Zellenzahl hat und
keine Zahl traegt; die im PDF verlorenen `colspan`-Gruppen (PMC3606881,
Table 2: `Placebo` ueber sechs Spalten) werden **nicht** rekonstruiert.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import importlib.util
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

import jats_eingabe as JE  # noqa: E402
import jats_tabellen as JT  # noqa: E402
import evidenz as EV  # noqa: E402
from common import number_tokens  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"

# `[Table 1]`, `[Table 1.]`, `[Table 2:]`, `[TABLE 1.]` — die Volltexte
# schreiben das Label in vier Schreibweisen.
KOPF = re.compile(r"^\s*\[\s*(?:table|tab|tbl)\s*\.?\s*([0-9]+[A-Za-z]?)\s*[.:]?\s*\]\s*(.*)$",
                  re.IGNORECASE)
# Der alte Zaehler aus Schritt 62 — nur zur Gegenprobe, nicht zum Parsen.
PIPE_ALT = re.compile(r"^\s*\|.*\|")
ZAHL_ZELLE = re.compile(r"\(\s*[Nn]?\s*[=<>]?\s*\d")


def zellen_zerlegen(zeile: str) -> list[str]:
    """Zellen einer Pipe-Zeile; ein abschliessendes Pipe ist kein Datenfeld."""
    roh = zeile.split("|")
    if zeile.rstrip().endswith("|"):
        roh = roh[:-1]
    return [re.sub(r"\s+", " ", z).strip() for z in roh]


def ist_sektionszeile(zeile: str) -> bool:
    """Kurze Zeile ohne Zelltrenner und ohne Satzende: Gruppenlabel im Raster."""
    text = (zeile or "").strip()
    if not text or len(text) > 70:
        return False
    return not text.endswith((".", ":", "?", "!", ";"))


def ist_kopf_fortsetzung(kopf: list[str], zweite: list[str]) -> bool:
    """Zweite Kopfzeile nur bei gleicher Zellenzahl und ohne Zahlen.

    PMC3606881, Table 2 druckt `'' | Placebo | Epoetin Alfa | p` und darunter
    `n | Baseline | n | Change at 3 months | ...`: dort fehlt die
    `colspan`-Gruppierung, die Zellenzahlen (4 vs 12) passen nicht zusammen.
    Diese Zeile wird deshalb **Koerperzeile**, nicht Spaltenpfad.
    """
    if len(zweite) != len(kopf) or len(zweite) < 2:
        return False
    for wert in zweite:
        if not wert:
            continue
        if len(wert) > 30 or ZAHL_ZELLE.search(wert):
            return False
        if re.fullmatch(r"[\d.,\u2212\u2013\u00b1\s%]+", wert):
            return False
    return True


def zeilen_mit_label(tabelle: dict) -> list[dict]:
    """Zeilenlabels im PDF-Pfad; Format wie `jats_tabellen.zeilen_mit_label`.

    Die JATS-Regel verlangt in der Zeile eine Zelle, die **nur** eine Zahl ist.
    Die PDF-Typografie druckt Werte aber als `36±11`, `10.5 (6)` oder
    `-4.8 (25)` — dort ist nie eine Zelle eine reine Zahl, und jede Zeile bliebe
    ohne Label. Deshalb gilt hier: die erste Zelle traegt Text und irgendeine
    folgende Zelle traegt eine Ziffer. Bleibt nur eine gefuellte Zelle uebrig,
    ist es ein Gruppenkopf (`Laboratory`, `Body Size`, `Race - no. (%)`).
    """
    zeilen = []
    for i in range(tabelle["koerper_start"], len(tabelle["raster"])):
        werte = tabelle["raster"][i]
        label, quelle = "", ""
        kopf = werte[0] if werte else ""
        # Mindestens zwei Buchstaben: die Kopfzeile `n | Baseline | n | ...`
        # (PMC3606881, Table 2) wuerde sonst das Label `n` bekommen.
        if len(re.findall(r"[A-Za-z]", kopf)) >= 2 and any(
                re.search(r"\d", w) for w in werte[1:] if w):
            label, quelle = kopf, "spalte1"
        elif len([w for w in werte if w]) == 1:
            label, quelle = kopf, "sektion"
        zeilen.append({"index": i, "label": label, "label_quelle": quelle,
                       "werte": werte, "label_spalten": 0})
    return zeilen


def tabelle_bauen(index: int, treffer: re.Match, block: list[str],
                  zeilen_bereich: tuple[int, int]) -> dict:
    """Eine Pipe-Tabelle als Raster mit Spaltenpfaden und Zeilenlabels."""
    nummer = treffer.group(1)
    caption = re.sub(r"\s+", " ", treffer.group(2) or "").strip()
    zerlegt = [zellen_zerlegen(z) for z in block]
    spalten = max(len(z) for z in zerlegt)
    # Die Kopfpruefung vergleicht die **ungerasteten** Zellenzahlen: nach dem
    # Auffuellen auf `spalten` hat jede Zeile gleich viele Zellen, und jede
    # zweite Zeile saehe wie eine Kopfzeile aus.
    kopf_zeilen = (2 if len(zerlegt) > 1 and ist_kopf_fortsetzung(zerlegt[0], zerlegt[1])
                   else 1)
    raster = [z + [""] * (spalten - len(z)) for z in zerlegt]

    spaltenpfade = []
    for c in range(spalten):
        pfad: list[str] = []
        for r in range(kopf_zeilen):
            wert = raster[r][c]
            if wert and (not pfad or pfad[-1] != wert):
                pfad.append(wert)
        spaltenpfade.append(" > ".join(pfad))

    zellen = []
    for r, werte in enumerate(raster):
        for c, wert in enumerate(werte):
            if not wert:
                continue
            zellen.append({"zeile": r, "spalte": c, "text": wert, "rowspan": 1,
                           "colspan": 1, "kopf": r < kopf_zeilen, "art": "td"})

    tabelle = {
        "index": index,
        "id": f"Table {nummer}",
        "label": f"Table {nummer}",
        "label_gedruckt": treffer.group(0).strip()[:60],
        "caption": caption,
        "fussnoten": [],
        "kopf_zeilen": kopf_zeilen,
        "spalten": spalten,
        "raster": raster,
        "zellen": zellen,
        "spaltenpfade": spaltenpfade,
        "koerper_start": kopf_zeilen,
        "zeilen_bereich": zeilen_bereich,
    }
    tabelle["zeilen"] = zeilen_mit_label(tabelle)
    tabelle["markdown"] = JT.als_markdown(tabelle)
    tabelle["zellzahlen"] = sum(len(number_tokens(t)) for zeile in raster for t in zeile)
    return tabelle


def tabellen_aus_text(text: str) -> list[dict]:
    """Alle `[Table n]`-Bloecke eines PDF-Volltexts, in Dokumentreihenfolge."""
    zeilen = (text or "").splitlines()
    kopfzeilen = [i for i, z in enumerate(zeilen) if KOPF.match(z)]
    tabellen: list[dict] = []
    for n, start in enumerate(kopfzeilen):
        grenze = kopfzeilen[n + 1] if n + 1 < len(kopfzeilen) else len(zeilen)
        block: list[str] = []
        j = start + 1
        while j < grenze:
            zeile = zeilen[j]
            if not zeile.strip():
                j += 1
                continue
            if "|" in zeile:
                block.append(zeile)
            elif (block and ist_sektionszeile(zeile)
                  and j + 1 < grenze and "|" in zeilen[j + 1]):
                block.append(zeile)
            else:
                break
            j += 1
        if len(block) < 2:  # Kopfzeile und mindestens eine Datenzeile
            continue
        tabellen.append(tabelle_bauen(len(tabellen), KOPF.match(zeilen[start]), block,
                                      (start, start + len(block))))
    return tabellen


def maskiere(text: str, tabellen: list[dict]) -> str:
    """Tabellenzeilen leeren, damit sie nicht als Absatz ein zweites Mal zaehlen."""
    zeilen = (text or "").splitlines()
    drin: set[int] = set()
    for t in tabellen:
        a, b = t["zeilen_bereich"]
        drin.update(range(a, b + 1))
    return "\n".join("" if i in drin else z for i, z in enumerate(zeilen))


# Die beiden Blocktitel, die `jats_eingabe.baue_eingabe` in den Text setzt,
# aber nicht ins Budget rechnet. Der Test `test_reserve_kennt_die_blocktitel`
# prueft, dass sie noch wortgleich in jenem Modul stehen.
TITEL_TABELLEN = "TABELLEN (strukturiert, mit Label, Caption, Fussnoten):\n\n"
TITEL_ABSAETZE = "RELEVANTE ABSAETZE:\n\n"


def reserve(max_absaetze: int) -> int:
    """Zeichen, die ausserhalb des Budgets von `baue_eingabe` entstehen.

    Zwei Blocktitel, die Trenner zwischen den drei Bloecken und die Trenner
    zwischen den Absaetzen. Ohne diesen Abzug liegt jede Eingabe rund 80
    Zeichen ueber dem Budget.
    """
    return (len(TITEL_TABELLEN) + len(TITEL_ABSAETZE) + 2 * max_absaetze + 8)


def baue_eingabe(record: dict, text: str, budget: int = 14000,
                 max_absaetze: int = 16, felder_quelle: str = "auftrag") -> dict:
    """Wie `jats_eingabe.baue_eingabe`, nur mit geparsten PDF-Tabellen."""
    tabellen = tabellen_aus_text(text)
    maskiert = maskiere(text, tabellen)
    eingabe = JE.baue_eingabe(record, tabellen, maskiert,
                              budget=max(1000, budget - reserve(max_absaetze)),
                              max_absaetze=max_absaetze, felder_quelle=felder_quelle)
    eingabe["tabellen_geparst"] = len(tabellen)
    eingabe["tabellen_ids"] = [t["id"] for t in tabellen]
    return eingabe


def alt_blocktext(text: str) -> str:
    """Der Zaehler aus Schritt 62 (nur Zeilen, die mit `|` beginnen)."""
    zeilen = (text or "").splitlines()
    drin: set[int] = set()
    i = 0
    while i < len(zeilen):
        if PIPE_ALT.match(zeilen[i]):
            j = i
            while j < len(zeilen) and PIPE_ALT.match(zeilen[j]):
                drin.add(j)
                j += 1
            i = j
        else:
            i += 1
    return "\n".join(z for i, z in enumerate(zeilen) if i in drin)


def trifft(wert: float, kandidaten: list[float], tol: float = 1e-9) -> bool:
    """Betragsvergleich mit Toleranz — dieselbe Regel wie im Transfer-Check."""
    return any(abs(k - abs(wert)) <= tol for k in kandidaten)


def strukturzahlen(tabellen: list[dict]) -> list[dict]:
    """Jede Zahl einer geparsten Tabelle mit ihrem Ort (Spaltenpfad, Zeile)."""
    out: list[dict] = []
    for t in tabellen:
        for spalte, pfad in enumerate(t["spaltenpfade"]):
            for wert in EV.zahlen(pfad, mit_vorzeichen=False):
                out.append({"tabelle": t["label"], "wert": wert, "spalte": pfad[:60],
                            "zeile": ""})
        for zeile in t["zeilen"]:
            for spalte, text in enumerate(zeile["werte"]):
                for wert in EV.zahlen(text, mit_vorzeichen=False):
                    out.append({"tabelle": t["label"], "wert": wert,
                                "spalte": (t["spaltenpfade"][spalte][:60]
                                           if spalte < len(t["spaltenpfade"]) else ""),
                                "zeile": (zeile["label"] or "")[:80]})
    return out


def gatekeeper_probe(record: dict, tabellen: list[dict]) -> dict:
    """Ideale Antwort je Goldzelle: gedruckte Tabellen-ID, Zellzitat, Wert.

    Die Abdeckungszahlen oben sagen nur, dass ein Wert irgendwo steht. Diese
    Probe beantwortet die zweite Frage: wuerde `evidenz.pruefe` eine **richtige**
    Antwort auf den geparsten Tabellen auch behalten? Sie belegt mit der
    gedruckten ID (`Table 2`) und dem Zelltext als Zitat — also genau der Form,
    die der Prompt verlangt.
    """
    orte = []
    for t in tabellen:
        for zeile in t["zeilen"]:
            for spalte, text in enumerate(zeile["werte"]):
                if not text:
                    continue
                for wert in EV.zahlen(text, mit_vorzeichen=False):
                    orte.append((wert, t["id"], zeile["label"],
                                 t["spaltenpfade"][spalte]
                                 if spalte < len(t["spaltenpfade"]) else "", text))
    zaehler = Counter()
    for zelle in record["gold"]["cells"]:
        wert = abs(float(zelle["value"]))
        treffer = [o for o in orte if abs(o[0] - wert) <= 1e-9]
        zaehler["gold"] += 1
        if not treffer:
            zaehler["ohne_ort"] += 1
            continue
        _z, tabelle_id, zeilenlabel, spaltenpfad, zelltext = treffer[0]
        antwort = {"field": zelle["field"], "arm": zelle["arm"],
                   "value": float(zelle["value"]), "timepoint": "",
                   "source_table_id": tabelle_id, "row_label": zeilenlabel,
                   "col_label": spaltenpfad, "verbatim_quote": zelltext}
        ok, grund, _wert = EV.pruefe(antwort, tabellen)
        if ok:
            zaehler["behalten"] += 1
        else:
            zaehler["abgelehnt"] += 1
            zaehler[f"grund:{grund}"] += 1
    return dict(zaehler)


def nur_pdf() -> dict[str, dict]:
    """PMCID -> Studiendetail fuer die Klasse `nur_pdf` (aus Schritt 42)."""
    spez = importlib.util.spec_from_file_location("pdf62", SCRIPTS / "62_pdf_transfer_check.py")
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul.nur_pdf()[0]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--budget", type=int, default=14000)
    parser.add_argument("--max-absaetze", type=int, default=16)
    parser.add_argument("--beispiel", help="record_id, dessen Eingabe ausgegeben wird")
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    pdf = nur_pdf()
    records = JE.lade_records()
    textcache: dict[str, str] = {}
    details: list[dict] = []
    zaehler: Counter = Counter()
    eingaben: dict[str, str] = {}
    sektionen: list[str] = []
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in pdf:
            continue
        text = JE.text_von(rec, textcache)
        tabellen = tabellen_aus_text(text)
        eingabe = baue_eingabe(rec, text, args.budget, args.max_absaetze)
        eingaben[rec["record_id"]] = eingabe["text"]
        struktur = strukturzahlen(tabellen)
        alt = EV.zahlen(alt_blocktext(text), mit_vorzeichen=False)
        gesamt = EV.zahlen(eingabe["text"], mit_vorzeichen=False)
        # Trennschaerfe: ein Wert, der in genau einer Zelle steht, ist ein
        # echter Fund; ein Wert wie 0 oder 4 steht ueberall und traegt nichts.
        orte = Counter(round(abs(s["wert"]), 9) for s in struktur)
        for t in tabellen:
            for z in t["zeilen"]:
                if z["label_quelle"] == "sektion":
                    zaehler["sektion"] += 1
                    if len(z["label"].split()) > 6:
                        sektionen.append(z["label"][:100])
        gold = [(c["field"], c["arm"], float(c["value"])) for c in rec["gold"]["cells"]]
        drin_struktur = [g for g in gold if trifft(g[2], [s["wert"] for s in struktur])]
        drin_alt = [g for g in gold if trifft(g[2], alt)]
        drin_eingabe = [g for g in gold if trifft(g[2], gesamt)]
        details.append({
            "record_id": rec["record_id"], "pmcid": pmcid,
            "studie": rec["provenance"].get("study_id"),
            "outcome": (rec.get("context") or {}).get("outcome"),
            "goldzellen": len(gold),
            "gold_in_pipe_alt": len(drin_alt),
            "gold_in_struktur": len(drin_struktur),
            "gold_in_eingabe": len(drin_eingabe),
            "zeichen": eingabe["zeichen"],
            "tabellen_geparst": eingabe["tabellen_geparst"],
            "tabellen_gewaehlt": len(eingabe["tabellen"]),
            "tabellen_ausgelassen": len(eingabe["tabellen_ausgelassen"]),
            "absaetze": eingabe["absaetze"],
            "ziel_felder": len(eingabe["ziel_felder"]),
            "fehlend_struktur": [f"{f}/{a}={v:g}" for f, a, v in gold
                                 if not trifft(v, [s["wert"] for s in struktur])],
            "fehlend_eingabe": [f"{f}/{a}={v:g}" for f, a, v in gold
                                if not trifft(v, gesamt)],
        })
        probe = gatekeeper_probe(rec, tabellen)
        for schluessel, wert in probe.items():
            zaehler[f"gate:{schluessel}"] += wert
        zaehler["gold"] += len(gold)
        for f, a, v in gold:
            if orte.get(round(abs(v), 9), 0) == 1:
                zaehler["eindeutig"] += 1
                if trifft(v, gesamt):
                    zaehler["eindeutig_eingabe"] += 1
        zaehler["struktur"] += len(drin_struktur)
        zaehler["alt"] += len(drin_alt)
        zaehler["eingabe"] += len(drin_eingabe)
        zaehler["tabellen"] += len(tabellen)
        zaehler["tabellen_gewaehlt"] += len(eingabe["tabellen"])
        zaehler["tabellen_aus"] += len(eingabe["tabellen_ausgelassen"])
        if args.beispiel and rec["record_id"] == args.beispiel:
            print(eingabe["text"])
            print("\n--- Zeichen:", eingabe["zeichen"], "| Tabellen:",
                  eingabe["tabellen_geparst"])
    if not details:
        print("kein `nur_pdf`-Record mit Volltext")
        return 3

    groessen = sorted(d["zeichen"] for d in details)
    quote = zaehler["eingabe"] / zaehler["gold"] if zaehler["gold"] else 0.0
    # Die Abdeckung der strukturierten Tabelle ist die Zahl, die der Parser
    # traegt; die Abdeckung der Eingabe ist die Zahl, die vor einem Netzlauf
    # zaehlt (was nicht im Text steht, kann das Modell nicht finden).
    bericht = {
        "records": len(details),
        "studien": len({d["pmcid"] for d in details}),
        "aufrufe": len(details),
        "budget": args.budget,
        "goldzellen": zaehler["gold"],
        "gold_in_pipe_alt": zaehler["alt"],
        "gold_in_struktur": zaehler["struktur"],
        "gold_in_eingabe": zaehler["eingabe"],
        "goldanteil_eingabe": round(quote, 4),
        "gold_eindeutig": zaehler["eindeutig"],
        "gold_eindeutig_eingabe": zaehler["eindeutig_eingabe"],
        "gatekeeper_behalten": zaehler["gate:behalten"],
        "gatekeeper_abgelehnt": zaehler["gate:abgelehnt"],
        "gatekeeper_ohne_ort": zaehler["gate:ohne_ort"],
        "gatekeeper_gruende": {k.split(":", 1)[1]: v for k, v in zaehler.items()
                               if k.startswith("gate:grund:")},
        "sektionszeilen": zaehler["sektion"],
        "sektionen_lang": sorted(set(sektionen)),
        "tabellen_geparst": zaehler["tabellen"],
        "tabellen_gewaehlt": zaehler["tabellen_gewaehlt"],
        "tabellen_ausgelassen": zaehler["tabellen_aus"],
        "zeichen_min": groessen[0],
        "zeichen_median": groessen[len(groessen) // 2],
        "zeichen_max": groessen[-1],
        "ueber_budget": sum(1 for g in groessen if g > args.budget),
        "details": details,
    }

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "pdf_eingabe.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    md = [
        "# Stufe 5 — strukturierte Eingabe fuer die sieben PDF-Studien",
        "",
        "Read-only erzeugt von `pdf_eingabe.py`, ohne Netz und ohne Modellaufrufe.",
        "Geparst werden die `[Table n]`-Bloecke der `nur_pdf`-Volltexte: erste",
        "Pipe-Zeile als Spaltenkopf, erste Spalte als Zeilenlabel, Sektionszeilen",
        "als eigene Rasterzeile. Format und Absatzauswahl sind identisch mit dem",
        "JATS-Pfad (`jats_tabellen.als_markdown`, `jats_eingabe.baue_eingabe`).",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Studien / Records | {bericht['studien']} / {bericht['records']} |",
        f"| Goldzellen | {bericht['goldzellen']} |",
        f"| in einer Pipe-Zeile, Zaehler aus Schritt 62 (`^\\|`) | {bericht['gold_in_pipe_alt']} |",
        f"| in einer **geparsten** Tabellenzelle oder im Spaltenkopf | {bericht['gold_in_struktur']} |",
        f"| im fertigen Eingabetext | {bericht['gold_in_eingabe']} ({quote:.1%}) |",
        f"| davon mit **eindeutigem** Wert (steht in genau einer Zelle) | "
        f"{bericht['gold_eindeutig']} |",
        f"| eindeutig **und** im Eingabetext | {bericht['gold_eindeutig_eingabe']} |",
        f"| Sektionszeilen (Gruppenkoepfe) | {bericht['sektionszeilen']} |",
        f"| Gatekeeper: ideale Antwort behalten / abgelehnt | "
        f"{bericht['gatekeeper_behalten']} / {bericht['gatekeeper_abgelehnt']} |",
        f"| Tabellen geparst / gewaehlt / ausgelassen | {bericht['tabellen_geparst']} / "
        f"{bericht['tabellen_gewaehlt']} / {bericht['tabellen_ausgelassen']} |",
        f"| Zeichen min / median / max | {bericht['zeichen_min']} / "
        f"{bericht['zeichen_median']} / {bericht['zeichen_max']} |",
        f"| Records ueber Budget | {bericht['ueber_budget']} |",
        f"| Modellaufrufe fuer einen einmaligen Lauf | {bericht['aufrufe']} |",
        "",
        "## Je Record",
        "",
        "| Record | PMCID | Gold | alt (Pipe) | strukturiert | in Eingabe | Zeichen "
        "| Tabellen (geparst/gewaehlt/aus) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for d in details:
        md.append(f"| `{d['record_id'][-8:]}` | {d['pmcid']} | {d['goldzellen']} | "
                  f"{d['gold_in_pipe_alt']} | {d['gold_in_struktur']} | "
                  f"{d['gold_in_eingabe']} | {d['zeichen']} | "
                  f"{d['tabellen_geparst']}/{d['tabellen_gewaehlt']}/{d['tabellen_ausgelassen']} |")
    md += ["", "## Was der Schritt klaert", "",
           f"- Der alte Wert **{bericht['gold_in_pipe_alt']}/{bericht['goldzellen']}** war "
           "kein Befund ueber die Tabellen, sondern ein Fehler des Zaehlers: "
           "`^\\s*\\|.*\\|` trifft nur Kopfzeilen, weil die Koerperzeilen ihre Zellen "
           "mit `\" | \"` ohne fuehrendes Pipe trennen.",
           f"- Nach dem Parsen stehen **{bericht['gold_in_struktur']}/{bericht['goldzellen']}** "
           "Goldzahlen in einer Tabellenzelle oder einem Spaltenpfad.",
           f"- Im fertigen Eingabetext stehen **{bericht['gold_in_eingabe']}/"
           f"{bericht['goldzellen']}** ({quote:.1%}).",
           f"- Von den {bericht['goldzellen']} Goldzellen haben "
           f"**{bericht['gold_eindeutig']}** einen Wert, der in genau einer Zelle "
           "steht (Trennschaerfe); alle anderen sind Zahlen wie 0, 4 oder 28, die "
           "in fast jeder Tabelle vorkommen. Der Zuwachs von "
           f"{bericht['gold_in_pipe_alt']} auf {bericht['gold_in_struktur']} ist damit "
           "vor allem ein Nachweis, dass die Zeilen **gedruckt vorliegen und "
           "gelesen werden** — nicht, dass die Zelle richtig zugeordnet wird.",
           f"- Gatekeeper-Gegenprobe: eine **richtige** Antwort je Goldzelle "
           f"(gedruckte ID `Table n`, Zelltext als Zitat) wird "
           f"**{bericht['gatekeeper_behalten']}/{bericht['goldzellen']}** Mal behalten, "
           f"{bericht['gatekeeper_abgelehnt']} Mal abgelehnt. Die `[Table n]`-IDs "
           "sind also belegfaehig; `source_table_id: \"text\"` bleibt der "
           "Rueckfallpfad fuer Zellen aus dem Fliesstext.", "",
           "## Grenzen", "",
           "- Zellenzahl und Zahlenwert werden geprueft, nicht die Zeilen- und",
           "  Spaltenzuordnung. Eine Zahl an der falschen Stelle gilt hier als",
           "  „vorhanden\"; die Zuordnung ist die Frage des Netzlaufs.",
           "- Die im PDF-Text verlorenen `colspan`-Gruppen werden nicht",
           "  rekonstruiert: PMC3606881, Table 2 druckt den Kopf `Placebo` ueber",
           "  sechs Spalten, im Text steht er einmal. Diese Spalten heissen im",
           "  Markdown `Spalte n`, bis eine sichere Regel existiert.",
           "- Fussnoten der Tabellen fehlen: die Volltexte setzen Marker (`†`)",
           "  inline, aber drucken keinen Fussnotenblock.",
           "- Der Text ist gebaut und gemessen, nicht im Modell erprobt.",
           ""]
    (out / "pdf_eingabe.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"{bericht['records']} PDF-Records: Gold {bericht['gold_in_struktur']}/"
          f"{bericht['goldzellen']} in strukturierten Tabellen (alt {bericht['gold_in_pipe_alt']}), "
          f"{bericht['gold_in_eingabe']}/{bericht['goldzellen']} ({quote:.1%}) im Eingabetext, "
          f"Tabellen {bericht['tabellen_geparst']} geparst / "
          f"{bericht['tabellen_gewaehlt']} gewaehlt / {bericht['tabellen_ausgelassen']} aus")
    print(f"  eindeutig (Wert nur an einer Stelle): {bericht['gold_eindeutig']}/"
          f"{bericht['goldzellen']}, davon im Eingabetext "
          f"{bericht['gold_eindeutig_eingabe']}; Sektionszeilen {bericht['sektionszeilen']}")
    if sektionen:
        print(f"  lange Sektionszeilen (Sichtpruefung, {len(set(sektionen))} verschiedene): "
              f"{sorted(set(sektionen))[:6]}")
    for d in details:
        if d["fehlend_eingabe"]:
            print(f"  fehlt in Eingabe {d['record_id'][-8:]} ({d['pmcid']}): "
                  f"{d['fehlend_eingabe']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
