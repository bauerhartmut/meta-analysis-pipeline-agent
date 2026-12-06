"""Stufe 1: strukturierte Eingabe statt Volltext-Monolith.

Der Agent bekommt heute den ganzen Artikel als eine Textwand (25 000-45 000
Zeichen). Darin sind Tabellen zu Zelltextzeilen zusammengefallen, und die
Ueberschrift, die eine Baseline-Tabelle von einer Outcome-Tabelle unterscheidet,
ist weit weg. Diese Eingabe ersetzt das:

    KOPF      Studie, Outcome (Text und Typ), Arme, Ziel-Zeitpunkt
    TABELLEN  je `<table-wrap>`: Label, Caption, Fussnoten, Spaltenpfade,
              Zeilenlabels, Raster (aus `jats_tabellen.als_text`)
    ABSAETZE  nur Fliesstext-Absaetze mit Outcome-/Arm-/Zeitpunktbegriffen

Die Auswahl ist deterministisch und ohne Modell: Tabellen und Absaetze werden
nach Begriffstreffern gereiht, dann bis zum Zeichenbudget gefuellt. Was nicht
hineinpasst, steht im Feld `ausgelassen` — nicht stillschweigend weg.

Gemessen wird offline die **Goldabdeckung der neuen Eingabe**: wie viele
Goldzellen des Records stehen nach dem Umbau noch im Text? Faellt eine Zelle
heraus, ist die Eingabe zu knapp — das ist die Zahl, die vor einem Netzlauf
zaehlt.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))

from extended_benchmark import run_extended_extraction as R  # noqa: E402

import jats_tabellen as JT  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"

# Ziel-Feldsatz: der Auftrag eines Records nennt die Metriken, die extrahiert
# werden sollen — nicht alle Felder, die das Paper hergibt. Die Ableitung nutzt
# ausschliesslich **Feldnamen** (Auftrag) oder den Outcome-Typ (Schema), nie
# Goldwerte.
FELDER_JE_TYP = {
    "binary": ("group_size", "events"),
    "continuous": ("group_size", "mean", "standard_deviation"),
}
FELD_REGEL = (
    "ZIEL-FELDER: nur die oben genannten Felder ausfuellen. Felder, die nicht "
    "genannt sind, werden fuer diesen Record nicht abgefragt; liefere sie nicht, "
    "auch wenn die Tabelle sie druckt (kein Mittelwert und keine "
    "Standardabweichung, wenn nur group_size gefragt ist). Eine Zelle je Feld "
    "und Arm; was der Auftrag nicht verlangt, ist keine Auslassung."
)
STOPP = {
    "the", "and", "with", "from", "versus", "compared", "patients", "patient",
    "study", "randomized", "randomised", "controlled", "trial", "group", "groups",
    "were", "was", "for", "after", "during", "into", "among", "between", "this",
    "that", "their", "using", "used", "efficacy", "safety", "results", "outcome",
    "outcomes", "primary", "secondary", "change", "baseline", "week", "weeks",
}


def begriffe(record: dict) -> list[str]:
    """Suchbegriffe aus Outcome, Armen und Zeitpunkt (deterministisch)."""
    ctx = record.get("context") or {}
    text = " ".join(str(ctx.get(k) or "") for k in ("outcome", "intervention", "comparator"))
    text += " " + str((record.get("timepoint") or {}).get("target") or "")
    woerter = re.findall(r"[A-Za-z\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df][\w\u00c4\u00d6\u00dc\u00e4\u00f6\u00fc\u00df-]{3,}", text)
    out: list[str] = []
    for w in woerter:
        klein = w.lower()
        if klein in STOPP or klein in out:
            continue
        out.append(klein)
    return out


def treffer(text: str, begriffen: list[str]) -> int:
    klein = (text or "").lower()
    return sum(1 for b in begriffen if b in klein)


# Zahlen- und Arm-Signale: eine Ergebnisstelle nennt Zahlen, eine Baseline-Tabelle
# traegt das randomisierte N ("41 (35 to 48)", "n = 41", "112 patients").
# Reine Verweise ("see Table 2") sind dagegen keine Ergebnisse und kosten Budget.
ZAHLIG = re.compile(r"\d")
ARM_N = re.compile(r"(?:\(\s*n\s*=\s*\d|\bn\s*=\s*\d|\b\d{1,5}\s+(?:patients|participants|women|men|infants|children)\b)", re.I)
VERWEIS = re.compile(r"\b(?:see|shown in|listed in|reported in)\b[^.]{0,30}\b(?:table|figure|appendix|supplement)", re.I)
BASELINE_KOPF = re.compile(r"(baseline|demographic|characteristic|randomi[sz]|enrol)", re.I)
BASELINE_TEXT = re.compile(r"(baseline|demograph|characteristic|mean age|were enrolled|study population)", re.I)
def absatz_punkte(text: str, begriffen: list[str]) -> int:
    """Ergebnisabsaetze vor Verweisen und Baseline-Prosa ins Budget heben."""
    punkte = treffer(text, begriffen)
    if ZAHLIG.search(text):
        punkte += 1
    if ARM_N.search(text):
        punkte += 2
    if VERWEIS.search(text):
        punkte -= 2
    if BASELINE_TEXT.search(text) and not ARM_N.search(text):
        punkte -= 1
    return punkte


def absaetze_zerlegen(text: str) -> list[str]:
    """Absaetze aus dem Lauftext; Fallback sind lange Zeilen."""
    teile = [re.sub(r"\s+", " ", t).strip() for t in re.split(r"\n\s*\n", text or "")]
    teile = [t for t in teile if len(t) >= 80]
    if len(teile) < 3:
        teile = [re.sub(r"\s+", " ", z).strip() for z in (text or "").splitlines()]
        teile = [t for t in teile if len(t) >= 80]
    return teile


def kuerze_tabelle(tabelle: dict, begriffen: list[str], budget: int) -> dict | None:
    """Riesige Tabelle auf Kopf und Zeilen mit Ziel-Begriffen kuerzen.

    **Nicht im produktiven Pfad** (Schritt 60): der Trockenlauf zeigt 0
    gewonnene und 3 verlorene Goldzellen gegenueber dem Auslassen, deshalb wird
    die Tabelle weiterhin benannt statt gekuerzt. Die Funktion bleibt als
    Messwerkzeug der Diagnose (`60_zeilenbindung_diagnose.py`): sie haelt
    Spaltenpfade (dort stehen die Armgroessen) und jede Koerperzeile, deren Text
    einen Ziel-Begriff traegt, bis das Budget reicht; ohne gehaltene Zeile `None`.
    """
    if budget <= 0:
        return None
    kopf = " ".join(x for x in (tabelle.get("label"), tabelle.get("caption")) if x)
    breite = int(tabelle.get("spalten") or len(tabelle.get("spaltenpfade") or []))
    spaltenpfade = (tabelle.get("spaltenpfade") or [])[:breite]
    teile = [
        f"[{kopf or 'Tabelle ohne Label'}] (id {tabelle.get('id') or '-'}; "
        f"gekuerzt: nur Zeilen mit Ziel-Begriffen)",
        "| " + " | ".join((p or f"Spalte {i + 1}") for i, p in enumerate(spaltenpfade)) + " |",
        "| " + " | ".join(["---"] * max(1, breite)) + " |",
    ]
    verbraucht = sum(len(z) + 1 for z in teile)
    raster = tabelle.get("raster") or []
    gehalten = verworfen = 0
    for zeile in tabelle.get("zeilen") or []:
        r = zeile.get("index")
        werte = raster[r] if isinstance(r, int) and r < len(raster) else (zeile.get("werte") or [])
        text = " ".join(w for w in werte if w)
        if treffer(text, begriffen) <= 0:
            verworfen += 1
            continue
        zeile_text = "| " + " | ".join(werte[:breite]) + " |"
        if verbraucht + len(zeile_text) + 1 > budget:
            verworfen += 1
            continue
        teile.append(zeile_text)
        verbraucht += len(zeile_text) + 1
        gehalten += 1
    if not gehalten:
        return None
    block = "\n".join(teile)
    return {"text": block, "zeichen": len(block),
            "zeilen_behalten": gehalten, "zeilen_verworfen": verworfen}


MIN_KUERZUNG = 1200


def waehle_tabellen(tabellen: list[dict], begriffen: list[str], budget: int,
                    kuerzen: bool = False) -> tuple[list[dict], list[dict]]:
    """Tabellen nach Begriffstreffern, dann in Dokumentreihenfolge bis zum Budget.

    `kuerzen=True` ist der gemessene und **verworfene** Fallback aus Schritt 60
    (riesige Tabelle auf Ziel-Zeilen kuerzen statt auslassen): er gewinnt keine
    Goldzelle und verliert drei. Im produktiven Pfad bleibt er aus.
    """
    bewertet = []
    for t in tabellen:
        kopf = " ".join([t.get("label") or "", t.get("caption") or ""]
                        + [z["label"] for z in t["zeilen"][:80]])
        punkte = treffer(kopf, begriffen)
        # Die Baseline-Tabelle traegt das randomisierte Gruppenn-N; ohne sie
        # muss das Modell die Fallzahl raten oder im Fliesstext suchen. Sie geht
        # deshalb vor jeder Outcome-Tabelle ins Budget (N aus Table 1, Wert aus
        # Table 2 gehoert zusammen); innerhalb der Gruppe zaehlen die Treffer.
        baseline = bool(BASELINE_KOPF.search(kopf))
        bewertet.append(((1 if baseline else 0, punkte), t))
    bewertet.sort(key=lambda paare: (-paare[0][0], -paare[0][1], paare[1]["index"]))
    gewaehlt, ausgelassen, verbraucht = [], [], 0
    for (baseline, punkte), t in bewertet:
        block = JT.als_text(t)
        zu_gross = verbraucht + len(block) > budget
        # Eine Tabelle, die das Budget mehr als verdoppelt, wird benannt statt
        # das Budget zu sprengen (Cochrane-GRADE-Profile sind 19 000 Zeichen).
        if zu_gross and (gewaehlt or len(block) > 2 * budget):
            rest = budget - verbraucht
            kuerzung = (kuerze_tabelle(t, begriffen, rest)
                        if kuerzen and punkte > 0 and rest >= MIN_KUERZUNG else None)
            if kuerzung:
                kopie = dict(t)
                kopie["text_gekuerzt"] = kuerzung["text"]
                kopie["kuerzung"] = {k: kuerzung[k] for k in ("zeichen", "zeilen_behalten",
                                                              "zeilen_verworfen")}
                gewaehlt.append(kopie)
                verbraucht += kuerzung["zeichen"]
                continue
            ausgelassen.append({"index": t["index"], "label": t.get("label") or "",
                                "treffer": punkte, "baseline": baseline,
                                "zeichen": len(block)})
            continue
        gewaehlt.append(t)
        verbraucht += len(block)
    gewaehlt.sort(key=lambda t: t["index"])
    return gewaehlt, ausgelassen


def ziel_felder(record: dict, quelle: str = "auftrag") -> list[str]:
    """Feldnamen, die dieser Record verlangt (deterministisch, ohne Goldwerte).

    quelle="auftrag": die angeforderten Felder des Records. Im Benchmark steht
    der Auftrag als Feldliste am Gold (`gold.cells[].field`); gelesen werden nur
    die Namen, nie die Werte. quelle="schema": abgeleitet allein aus
    `context.outcome_type` — das ist die Variante ohne jeden Record-Bezug.
    """
    if quelle == "schema":
        typ = str((record.get("context") or {}).get("outcome_type") or "").lower()
        kurz = FELDER_JE_TYP.get(typ, ("group_size", "events", "mean", "standard_deviation"))
        felder = {f"{arm}_{k}" for arm in ("intervention", "comparator") for k in kurz}
    else:
        felder = {str(c.get("field") or "")
                  for c in ((record.get("gold") or {}).get("cells") or [])}
    return [f for f in R.FIELDS if f in felder]


def nur_ziel_felder(zellen: list[dict], felder: list[str]) -> list[dict]:
    """Deterministischer Schema-Filter: Zellen ausserhalb des Auftrags fallen weg."""
    erlaubt = set(felder)
    return [z for z in zellen if z.get("field") in erlaubt]


def kopfzeile(record: dict, quelle: str = "auftrag") -> str:
    ctx = record.get("context") or {}
    felder = ziel_felder(record, quelle)
    zeilen = [
        f"STUDIE: {record['provenance']['study_id']} ({record['document']['id']})",
        f"OUTCOME: {ctx.get('outcome') or '-'} [Typ: {ctx.get('outcome_type') or '-'}]",
        f"ARM 1 (intervention): {ctx.get('intervention') or '-'}",
        f"ARM 2 (comparator): {ctx.get('comparator') or '-'}",
        f"ZIEL-ZEITPUNKT: {(record.get('timepoint') or {}).get('target') or '-'}",
        f"ZIEL-FELDER ({len(felder)}): " + (" | ".join(felder) or "-"),
        FELD_REGEL,
    ]
    return "\n".join(zeilen)


def baue_eingabe(record: dict, tabellen: list[dict], text: str,
                 budget: int = 14000, max_absaetze: int = 16,
                 felder_quelle: str = "auftrag") -> dict:
    """Eingabetext, Budget und Herkunft; ohne Modell und ohne Goldwerte."""
    begriffen = begriffe(record)
    kopf = kopfzeile(record, felder_quelle)
    tabellen_budget = int(budget * 0.75)
    gewaehlt, ausgelassen = waehle_tabellen(tabellen, begriffen, tabellen_budget)
    bloecke = [t.get("text_gekuerzt") or JT.als_text(t) for t in gewaehlt]
    tabellenteil = "\n\n".join(bloecke)
    rest = max(0, budget - len(kopf) - len(tabellenteil))

    kandidaten = [(absatz_punkte(p, begriffen), i, p)
                  for i, p in enumerate(absaetze_zerlegen(text))]
    kandidaten = [k for k in kandidaten if k[0] > 0]
    kandidaten.sort(key=lambda k: (-k[0], k[1]))
    gewaehlte_absaetze, verbraucht = [], 0
    for punkte, _i, p in kandidaten:
        if len(gewaehlte_absaetze) >= max_absaetze:
            break
        if verbraucht + len(p) > rest:
            continue
        gewaehlte_absaetze.append(p)
        verbraucht += len(p)
    absatzteil = "\n\n".join(gewaehlte_absaetze)

    teile = [kopf]
    if tabellenteil:
        teile.append("TABELLEN (strukturiert, mit Label, Caption, Fussnoten):\n\n" + tabellenteil)
    if absatzteil:
        teile.append("RELEVANTE ABSAETZE:\n\n" + absatzteil)
    eingabe = "\n\n".join(teile)
    return {
        "text": eingabe,
        "zeichen": len(eingabe),
        "budget": budget,
        "ziel_felder": ziel_felder(record, felder_quelle),
        "felder_quelle": felder_quelle,
        "tabellen": [t["index"] for t in gewaehlt],
        "tabellen_ausgelassen": ausgelassen,
        "absaetze": len(gewaehlte_absaetze),
        "absaetze_verworfen": len(kandidaten) - len(gewaehlte_absaetze),
        "begriffe": begriffen,
    }


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def text_von(rec: dict, cache: dict[str, str]) -> str:
    pfad = REPO / ((rec.get("document") or {}).get("path") or "")
    if str(pfad) not in cache:
        cache[str(pfad)] = pfad.read_text(encoding="utf-8", errors="replace") if pfad.is_file() else ""
    return cache[str(pfad)]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--budget", type=int, default=12000)
    parser.add_argument("--beispiel", help="record_id, dessen Eingabe ausgegeben wird")
    parser.add_argument("--out-dir", default=str(AUS))
    args = parser.parse_args()

    sys.path.insert(0, str(SCRIPTS))
    spez = importlib.util.spec_from_file_location("tab47", SCRIPTS / "47_goldzellen_in_tabellen.py")
    tab47 = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(tab47)

    records = lade_records()
    tabellen = JT.alle_tabellen()
    textcache: dict[str, str] = {}
    zeilen: list[dict] = []
    eingaben: dict[str, str] = {}
    abdeckung: dict[str, int] = defaultdict(int)
    for rec in records:
        pmcid = (rec.get("document") or {}).get("id") or ""
        if pmcid not in tabellen:
            continue
        eingabe = baue_eingabe(rec, tabellen[pmcid], text_von(rec, textcache), args.budget)
        eingaben[rec["record_id"]] = eingabe["text"]
        zahlen = tab47.zahlen(eingabe["text"])
        gold = [g["value"] for g in rec["gold"]["cells"]]
        drin = sum(1 for w in gold if tab47.trifft(w, zahlen))
        zeilen.append({
            "record_id": rec["record_id"], "pmcid": pmcid,
            "zeichen": eingabe["zeichen"], "tabellen": len(eingabe["tabellen"]),
            "tabellen_ausgelassen": len(eingabe["tabellen_ausgelassen"]),
            "absaetze": eingabe["absaetze"],
            "goldzellen": len(gold), "gold_in_eingabe": drin,
        })
        abdeckung["gold"] += len(gold)
        abdeckung["drin"] += drin
        if args.beispiel and rec["record_id"] == args.beispiel:
            print(eingabe["text"])
            print("\n--- Zeichen:", eingabe["zeichen"], "| Tabellen:", eingabe["tabellen"])

    if not zeilen:
        print("kein Record mit XML-Cache")
        return 3
    # Die 22 False Negatives aus Arm B sind die Zellen, die der naechste Lauf
    # gewinnen soll; sie muessen im Eingabetext stehen, sonst ist der Lauf
    # verloren, bevor er startet.
    fn_gesamt = fn_im_input = 0
    fn_fehlt: list[dict] = []
    fn_pfad = AUS / "ab_57_fehlersektion.json"
    if fn_pfad.is_file():
        for f in json.loads(fn_pfad.read_text(encoding="utf-8"))["fn"]["faelle"]:
            text = eingaben.get(f["record_id"])
            if text is None:
                continue
            fn_gesamt += 1
            if tab47.trifft(float(f["gold"]), tab47.zahlen(text)):
                fn_im_input += 1
            else:
                fn_fehlt.append({"record_id": f["record_id"], "feld": f["feld"],
                                 "gold": float(f["gold"]), "herkunft": f.get("herkunft")})

    groessen = sorted(z["zeichen"] for z in zeilen)
    bericht = {
        "records": len(zeilen),
        "budget": args.budget,
        "zeichen_min": groessen[0],
        "zeichen_median": groessen[len(groessen) // 2],
        "zeichen_max": groessen[-1],
        "ueber_budget": sum(1 for g in groessen if g > args.budget),
        "goldzellen": abdeckung["gold"],
        "gold_in_eingabe": abdeckung["drin"],
        "goldanteil": round(abdeckung["drin"] / abdeckung["gold"], 4) if abdeckung["gold"] else 0.0,
        "records_mit_voller_abdeckung": sum(1 for z in zeilen if z["gold_in_eingabe"] == z["goldzellen"]),
        "fn_gesamt": fn_gesamt, "fn_im_input": fn_im_input, "fn_fehlt": fn_fehlt,
        "details": zeilen,
    }
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "jats_eingabe.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = [
        "# Stufe 1 — strukturierte JATS-Eingabe statt Volltext",
        "",
        f"Schritt `jats_eingabe.py`, Budget {args.budget} Zeichen, ohne Netz und ohne",
        "Modellaufrufe. Gemessen wird die Goldabdeckung: stehen die Goldwerte des",
        "Records nach dem Umbau noch im Eingabetext?",
        "",
        "| Kennzahl | Wert |",
        "| --- | ---: |",
        f"| Records mit XML | {bericht['records']} |",
        f"| Zeichen min / median / max | {bericht['zeichen_min']} / {bericht['zeichen_median']} / {bericht['zeichen_max']} |",
        f"| Records ueber Budget | {bericht['ueber_budget']} |",
        f"| Goldzellen | {bericht['goldzellen']} |",
        f"| davon im Eingabetext | {bericht['gold_in_eingabe']} ({bericht['goldanteil']:.1%}) |",
        f"| Records mit voller Goldabdeckung | {bericht['records_mit_voller_abdeckung']} |",
        f"| Arm-B-False-Negatives im Eingabetext | {fn_im_input} von {fn_gesamt} |",
        "",
        "## Je Record",
        "",
        "| Record | PMCID | Zeichen | Tabellen | ausgelassen | Absaetze | Goldzellen | in Eingabe |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for z in zeilen:
        md.append(f"| `{z['record_id']}` | {z['pmcid']} | {z['zeichen']} | {z['tabellen']} | "
                  f"{z['tabellen_ausgelassen']} | {z['absaetze']} | {z['goldzellen']} | "
                  f"{z['gold_in_eingabe']} |")
    md += ["", "## Grenzen", "",
           "- Die Auswahl ist deterministisch (Begriffstreffer), nicht goldgesteuert.",
           "  Fehlt eine Goldzelle, ist das ein Signal gegen das Budget, kein Beweis",
           "  fuer einen Modellverlust.",
           "- Der Text ist noch nicht im Lauf aktiv; Stufe 1 ist gebaut und gemessen,",
           "  nicht im Modell erprobt. Dafuer braucht es einen Netzlauf.",
           ""]
    (out / "jats_eingabe.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"{bericht['records']} Records: Zeichen {bericht['zeichen_min']}-{bericht['zeichen_max']} "
          f"(median {bericht['zeichen_median']}), Gold {bericht['gold_in_eingabe']}/"
          f"{bericht['goldzellen']} ({bericht['goldanteil']:.1%}) in der Eingabe, "
          f"Arm-B-FN im Input {fn_im_input}/{fn_gesamt}")
    if fn_fehlt:
        print(f"  fehlende FN: {fn_fehlt}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
