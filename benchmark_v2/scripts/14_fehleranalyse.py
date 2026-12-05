"""Schritt 14: Fehleranalyse eines Benchmark-v2-Laufs (nur lesend).

Klassifiziert jede nicht getroffene Zelle in eine Ursache. Die Zellpaarung ist
bewusst identisch zu `12_evaluate_benchmark.py`: je Goldzelle wird die
unbenutzte Vorhersage mit demselben Feld und dem kleinsten Werteabstand
genommen; ein Treffer verlangt |Delta| <= 1e-6. Damit stimmen die Summen
dieses Berichts mit den Kennzahlen der Auswertung ueberein.

Der Test-Split ist standardmaessig ausgeschlossen. Er wird erst in der finalen
Auswertung benutzt und darf nicht Grundlage von Fehlerentscheidungen werden.

Kategorien der ueberzaehligen Vorhersagen (Zaehler > Gold):

- ``doppelte_zelle``: dieselbe (Feld, Wert)-Kombination wurde zweimal
  vorhergesagt; die zweite Instanz ist ueberzaehlig.
- ``wert_aus_anderem_feld``: Wert entspricht einer Goldzelle desselben Records,
  aber an einem anderen Feld (z. B. n statt Events).
- ``arm_vertauscht``: Wert entspricht dem Goldwert des anderen Arms beim
  gleichen Metrik-Typ.
- ``wert_aus_anderer_zeile``: Wert entspricht einer Goldzelle desselben Feldes
  in einer anderen Zeile derselben Studie (falscher Zeitpunkt oder falsche
  Population).
- ``wert_skaliert``: Wert weicht um Faktor 10, 100 oder 1000 ab.
- ``wert_sonstig``: Feld existiert im Gold, der Wert passt zu keiner der
  obigen Erklaerungen.
- ``feld_ohne_goldwert``: Feldart kommt in der Goldzeile vor, aber ohne Wert
  (Gold hat z. B. nur n, das Modell liefert zusaetzlich Events).
- ``feld_typ_falsch``: Feld passt nicht zum Outcome-Typ (z. B. mean/sd bei
  binary, events bei continuous).

Kategorien der fehlenden Goldzellen:

- ``zeile_ohne_vorhersage``: fuer den Record existiert keine Antwort.
- ``feld_nicht_vorhergesagt``: das Feld fehlt in der Vorhersage ganz.
- ``wert_falsch``: das Feld wurde vorhergesagt, aber nicht exakt getroffen.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOL = 1e-6
SKALEN = (10.0, 100.0, 1000.0, 0.1, 0.01, 0.001)


def normalisiere(text: str) -> str:
    """Unicode-Minus und Gedankenstrich auf ASCII-Minus: sonst findet die
    Textsuche gedruckte negative Werte nicht."""
    return text.replace("\u2212", "-").replace("\u2013", "-").replace("\u2012", "-")


def zahl_im_text(wert: float, text: str) -> bool:
    """Steht der Wert als Zahl im Text? Geprueft werden 0 bis 3 Nachkommastellen."""
    for stellen in range(0, 4):
        muster = f"{wert:.{stellen}f}"
        if str(float(muster)) != str(float(wert)) and stellen > 0:
            continue
        treffer = re.search(
            rf"(?<![\d.]){re.escape(muster)}(?![\d])", text
        )
        if treffer:
            return True
    return False


def nachbar_im_text(werte: list[float], text: str, fenster: int = 200) -> bool:
    """Stehen mindestens zwei der Werte innerhalb eines Fensters von 200 Zeichen?

    Das ist der strengere Test: eine einzelne Zahl kann zufaellig irgendwo im
    Volltext stehen, zwei zusammen in einer Tabellenzeile nicht.
    """
    stellen: list[int] = []
    for wert in werte:
        for stellen_anzahl in range(0, 4):
            muster = f"{wert:.{stellen_anzahl}f}"
            if stellen_anzahl > 0 and str(float(muster)) != str(float(wert)):
                continue
            for treffer in re.finditer(rf"(?<![\d.]){re.escape(muster)}(?![\d])", text):
                stellen.append(treffer.start())
    stellen.sort()
    return any(b - a <= fenster for a, b in zip(stellen, stellen[1:]))


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def gleich(a: float, b: float) -> bool:
    return abs(a - b) <= TOL


def skaliert(a: float, b: float) -> bool:
    if b == 0:
        return False
    faktor = a / b
    return any(abs(faktor - s) <= TOL * s for s in SKALEN)


def arm_von(feld: str) -> str:
    return "intervention" if feld.startswith("intervention_") else "comparator"


def metrik_von(feld: str) -> str:
    """Metrik ohne Arm: group_size, events, mean, standard_deviation."""
    return feld.split("_", 1)[1] if "_" in feld else feld


def gegenarm(feld: str) -> str:
    art = "comparator" if feld.startswith("intervention_") else "intervention"
    return f"{art}_{metrik_von(feld)}"


def typ_von(metrik: str) -> str:
    return "binary" if metrik in ("events", "group_size") else "continuous"


def klassifiziere_extra(
    zelle: dict,
    gold: list[dict],
    achse: dict[tuple[str, float], list[str]],
    record_id: str,
    schon_da: set[tuple[str, float]],
    outcome_typ: str,
) -> str:
    feld = str(zelle.get("field") or "")
    wert = float(zelle["value"])
    schluessel = (feld, round(wert, 6))
    if schluessel in schon_da:
        return "doppelte_zelle"
    for g in gold:
        if g["field"] == feld:
            # Wert passt nicht; erklaeren, woher er sonst kommen koennte.
            for anderer in gold:
                if anderer["field"] != feld and gleich(float(anderer["value"]), wert):
                    return "wert_aus_anderem_feld"
            for anderer in gold:
                if anderer["field"] == gegenarm(feld) and gleich(float(anderer["value"]), wert):
                    return "arm_vertauscht"
            fremd = [
                rid
                for rid in achse.get((feld, wert), [])
                if rid != record_id
            ]
            if fremd:
                return "wert_aus_anderer_zeile"
            goldwerte = [float(g["value"]) for g in gold if g["field"] == feld]
            if any(skaliert(wert, g) for g in goldwerte):
                return "wert_skaliert"
            return "wert_sonstig"
    # Feld fehlt in dieser Goldzeile. Steht der Wert im Gold einer anderen
    # Zeile derselben Studie, ist das ein Hinweis auf eine Goldluecke und
    # nicht auf eine Erfindung des Modells.
    fremd = [rid for rid in achse.get((feld, wert), []) if rid != record_id]
    if fremd:
        return "wert_aus_anderer_zeile"
    if typ_von(metrik_von(feld)) != outcome_typ:
        return "feld_typ_falsch"
    return "feld_ohne_goldwert"


def analysiere(records: list[dict], predictions: dict[str, dict]) -> dict:
    # (Feld, Wert) -> Records derselben Studie: fuer Zeilen-Verwechslungen.
    achse: dict[tuple[str, float], list[str]] = defaultdict(list)
    for record in records:
        for zelle in record["gold"]["cells"]:
            achse[(zelle["field"], float(zelle["value"]))].append(record["record_id"])

    extra_arten: Counter = Counter()
    fehl_arten: Counter = Counter()
    je_feld: dict[str, Counter] = defaultdict(Counter)
    je_studie: dict[str, Counter] = defaultdict(Counter)
    zeitpunkt: Counter = Counter()
    beispiele: list[dict] = []
    gesamt = Counter()
    gold_bauform: Counter = Counter()
    texte: dict[str, str] = {}
    im_text: Counter = Counter()
    nachbar_geprueft: dict[tuple[str, str], bool] = {}

    for record in records:
        gold_bauform[",".join(sorted(z["field"] for z in record["gold"]["cells"]))] += 1
        gold = [
            {"field": z["field"], "value": float(z["value"])} for z in record["gold"]["cells"]
        ]
        zeile = predictions.get(record["record_id"])
        roh = ((zeile or {}).get("predicted") or {}).get("cells", [])
        pred = [
            {
                "field": str(z.get("field") or ""),
                "value": float(z["value"]),
                "timepoint": str(z.get("timepoint") or ""),
            }
            for z in roh
            if z.get("field") and z.get("value") is not None
        ]
        studie = record["provenance"]["study_id"]
        ziel = str(record["timepoint"].get("target") or "")
        gewaehlt = str(((zeile or {}).get("predicted") or {}).get("timepoint") or "")
        if gewaehlt:
            zeitpunkt["zeitpunkt_gleich" if gewaehlt.strip().lower() == ziel.strip().lower() else "zeitpunkt_abweichend"] += 1

        gesamt["zeilen"] += 1
        gesamt["gold_zellen"] += len(gold)
        gesamt["vorhergesagt"] += len(pred)
        if not pred:
            fehl_arten["zeile_ohne_vorhersage"] += len(gold)
            je_studie[studie]["zeile_ohne_vorhersage"] += 1
            continue

        # Paarung identisch zu 12_evaluate_benchmark.py.
        benutzt: set[int] = set()
        for g in gold:
            kandidaten = [
                (abs(p["value"] - g["value"]), i)
                for i, p in enumerate(pred)
                if i not in benutzt and p["field"] == g["field"]
            ]
            if not kandidaten:
                fehl_arten["feld_nicht_vorhergesagt"] += 1
                je_feld[g["field"]]["fehl_feld_nicht_vorhergesagt"] += 1
                continue
            delta, i = min(kandidaten)
            if delta <= TOL:
                benutzt.add(i)
                gesamt["getroffen"] += 1
                je_feld[g["field"]]["getroffen"] += 1
            else:
                fehl_arten["wert_falsch"] += 1
                je_feld[g["field"]]["fehl_wert_falsch"] += 1

        schon_da: set[tuple[str, float]] = set()
        for i, p in enumerate(pred):
            if i in benutzt:
                schon_da.add((p["field"], round(p["value"], 6)))
                continue
            outcome_typ = str((record.get("context") or {}).get("outcome_type") or "binary")
            art = klassifiziere_extra(
                p, gold, achse, record["record_id"], schon_da, outcome_typ
            )
            schon_da.add((p["field"], round(p["value"], 6)))
            extra_arten[art] += 1
            je_feld[p["field"]][f"extra_{art}"] += 1
            je_studie[studie][f"extra_{art}"] += 1
            pfad = str(record["document"].get("path") or "")
            if pfad and pfad not in texte:
                datei = ROOT.parent / pfad
                texte[pfad] = (
                    normalisiere(datei.read_text(encoding="utf-8", errors="replace"))
                    if datei.exists()
                    else ""
                )
            if pfad and zahl_im_text(p["value"], texte.get(pfad, "")):
                im_text[f"extra_{art}"] += 1
                im_text["extra_gesamt"] += 1
            if pfad:
                kennung = (record["record_id"], pfad)
                if kennung not in nachbar_geprueft:
                    nachbar_geprueft[kennung] = True
                    if nachbar_im_text([q["value"] for q in pred], texte.get(pfad, "")):
                        im_text["rekorde_mit_nachbar"] += 1
                im_text["rekorde_mit_extra"] = len(
                    {k[0] for k in nachbar_geprueft}
                )
            if len(beispiele) < 400:
                beispiele.append(
                    {
                        "record_id": record["record_id"],
                        "studie": studie,
                        "feld": p["field"],
                        "kategorie": art,
                        "wert": p["value"],
                        "gold": [
                            {"feld": g["field"], "wert": g["value"]} for g in gold
                        ],
                        "zeitpunkt_vorhersage": p["timepoint"],
                        "zeitpunkt_ziel": ziel,
                    }
                )

    gesamt["extra"] = sum(extra_arten.values())
    gesamt["gold_bauformen"] = dict(gold_bauform.most_common(8))
    gesamt["extra_im_text"] = im_text.get("extra_gesamt", 0)
    ergebnis_text = dict(im_text)
    gesamt["fehlend"] = sum(fehl_arten.values())
    return {
        "gesamt": dict(gesamt),
        "extra_arten": dict(extra_arten.most_common()),
        "fehl_arten": dict(fehl_arten.most_common()),
        "je_feld": {k: dict(v) for k, v in sorted(je_feld.items())},
        "je_studie": {k: dict(v) for k, v in sorted(je_studie.items())},
        "zeitpunkt": dict(zeitpunkt),
        "extra_im_text_je_art": ergebnis_text,
        "beispiele": beispiele,
    }


def bericht(ergebnis: dict, splits: str, run_id: str, zellen: int) -> str:
    g = ergebnis["gesamt"]
    zeilen = [
        f"# Fehleranalyse {run_id}",
        "",
        f"- Splits: `{splits}` (Test ausgeschlossen)",
        f"- Goldzeilen mit Antwort: {zellen}",
        f"- Goldzellen {g.get('gold_zellen', 0)}, Vorhersagen {g.get('vorhergesagt', 0)}, "
        f"Treffer {g.get('getroffen', 0)}",
        f"- ueberzaehlige Vorhersagen: {g.get('extra', 0)}, fehlende Goldzellen: {g.get('fehlend', 0)}",
        "",
        "## Ueberzaehlige Vorhersagen nach Ursache",
        "",
        "| Ursache | Zellen |",
        "| --- | ---: |",
    ]
    for art, n in ergebnis["extra_arten"].items():
        zeilen.append(f"| `{art}` | {n} |")
    zeilen += ["", "## Fehlende Goldzellen nach Ursache", "", "| Ursache | Zellen |", "| --- | ---: |"]
    for art, n in ergebnis["fehl_arten"].items():
        zeilen.append(f"| `{art}` | {n} |")

    # Nur beantwortete Zeilen: bereinigte Sicht auf die Extraktionsfehler.
    nb = ergebnis["nur_beantwortet"]
    gnb = nb["gesamt"]
    zeilen += [
        "",
        "## Nur beantwortete Zeilen (Extraktionsfehler ohne Ausfaelle)",
        "",
        f"Zeilen {gnb.get('zeilen', 0)}, Goldzellen {gnb.get('gold_zellen', 0)}, "
        f"Treffer {gnb.get('getroffen', 0)}, extra {gnb.get('extra', 0)}, "
        f"fehlend {gnb.get('fehlend', 0)}",
        "",
        "| Ursache | Zellen |",
        "| --- | ---: |",
    ]
    for art, n in nb["extra_arten"].items():
        zeilen.append(f"| extra `{art}` | {n} |")
    for art, n in nb["fehl_arten"].items():
        zeilen.append(f"| fehlt `{art}` | {n} |")

    zeilen += ["", "## Je Split (nur beantwortete Zeilen)", "", "| Split | Zeilen | Goldzellen | Treffer | extra | fehlend |", "| --- | ---: | ---: | ---: | ---: | ---: |"]
    for split, teil in ergebnis["nach_split"].items():
        t = teil["gesamt"]
        zeilen.append(
            f"| {split} | {t.get('zeilen', 0)} | {t.get('gold_zellen', 0)} | "
            f"{t.get('getroffen', 0)} | {t.get('extra', 0)} | {t.get('fehlend', 0)} |"
        )

    zeilen += [
        "",
        "## Steht der vorhergesagte Wert im Volltext?",
        "",
        f"Von {g.get('extra', 0)} ueberzaehligen Zellen stehen "
        f"{g.get('extra_im_text', 0)} woertlich im Volltext der Studie "
        "(Zahlensuche, 0 bis 3 Nachkommastellen). Das trennt eine Goldluecke "
        "von einer erfundenen Zahl; es belegt nicht, dass Arm und Population "
        "stimmen.",
        "",
        "| Ursache | Zellen | davon im Text |",
        "| --- | ---: | ---: |",
    ]
    for art, n in ergebnis["extra_arten"].items():
        zeilen.append(f"| `{art}` | {n} | {ergebnis['extra_im_text_je_art'].get(f'extra_{art}', 0)} |")

    rekorde = ergebnis["extra_im_text_je_art"].get("rekorde_mit_extra", 0)
    mit_nachbar = ergebnis["extra_im_text_je_art"].get("rekorde_mit_nachbar", 0)
    zeilen += [
        "",
        f"Strengerer Test: in {mit_nachbar} von {rekorde} Records mit "
        "ueberzaehligen Zellen stehen mindestens zwei vorhergesagte Werte "
        "innerhalb von 200 Zeichen beieinander, also in derselben Tabellenzeile.",
        "",
    ]

    zeilen += ["", "## Zusammensetzung des Goldes", "", "| Goldfelder der Zeile | Zeilen |", "| --- | ---: |"]
    for bauform, n in (g.get("gold_bauformen") or {}).items():
        zeilen.append(f"| `{bauform or 'leer'}` | {n} |")

    zeilen += ["", "## Je Feld (alle Zeilen)", "", "| Feld | getroffen | fehlt (Feld) | fehlt (Wert) | extra: Wert | extra: Feld | extra: Arm | extra: Zeile | extra: Skala | extra: doppelt |",
               "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for feld, z in ergebnis["je_feld"].items():
        zeilen.append(
            f"| `{feld}` | {z.get('getroffen', 0)} | {z.get('fehl_feld_nicht_vorhergesagt', 0)} | "
            f"{z.get('fehl_wert_falsch', 0)} | {z.get('extra_wert_sonstig', 0)} | "
            f"{z.get('extra_feld_ohne_goldwert', 0) + z.get('extra_feld_typ_falsch', 0)} | "
            f"{z.get('extra_arm_vertauscht', 0)} | {z.get('extra_wert_aus_anderer_zeile', 0)} | "
            f"{z.get('extra_wert_skaliert', 0)} | {z.get('extra_doppelte_zelle', 0)} |"
            f" {z.get('extra_feld_typ_falsch', 0)} |"
        )

    zeilen += ["", "## Je Studie (Top 10 nach Fehlern)", ""]
    rang = sorted(
        ergebnis["je_studie"].items(),
        key=lambda item: -(sum(v for k, v in item[1].items() if k.startswith("extra_"))),
    )
    zeilen += ["| Studie | extra | doppelt | Arm | Zeile | Skala | Feld |", "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for studie, z in rang[:10]:
        extra = sum(v for k, v in z.items() if k.startswith("extra_"))
        zeilen.append(
            f"| {studie} | {extra} | {z.get('extra_doppelte_zelle', 0)} | "
            f"{z.get('extra_arm_vertauscht', 0)} | {z.get('extra_wert_aus_anderer_zeile', 0)} | "
            f"{z.get('extra_wert_skaliert', 0)} | "
            f"{z.get('extra_feld_ohne_goldwert', 0) + z.get('extra_feld_typ_falsch', 0)} |"
        )

    zt = ergebnis["zeitpunkt"]
    zeilen += [
        "",
        "## Zeitpunkt",
        "",
        f"- Vorhersage-Zeitpunkt gleich Ziel: {zt.get('zeitpunkt_gleich', 0)}",
        f"- abweichend: {zt.get('zeitpunkt_abweichend', 0)}",
        "",
        "## Beispiele (erste 20)",
        "",
    ]
    for b in ergebnis["beispiele"][:20]:
        gold = ", ".join(f"{x['feld']}={x['wert']:g}" for x in b["gold"])
        zeilen.append(
            f"- `{b['studie']}` {b['record_id']}: {b['feld']}={b['wert']:g} "
            f"({b['kategorie']}); Gold: {gold}"
        )
    zeilen += [
        "",
        "Die Paarung entspricht `12_evaluate_benchmark.py`; damit sind die Summen",
        "mit den Kennzahlen der Auswertung vergleichbar. Bei mehrdeutigen Lagen",
        "(mehrere Erklaerungen gleichzeitig) gilt die Reihenfolge der Kategorien",
        "im Modulkopf, also doppelt vor Feld vor Arm vor Zeile vor Skala.",
    ]
    return "\n".join(zeilen) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument(
        "--splits",
        default="train,dev",
        help="Komma-getrennte Splits; test nur bewusst und dokumentiert",
    )
    args = parser.parse_args()

    run_dir = ROOT / "runs" / args.run_id
    records = read_jsonl(run_dir / "records.jsonl")
    rows = read_jsonl(run_dir / "predictions.jsonl")
    letzte: dict[str, dict] = {}
    for row in rows:
        letzte[row["record_id"]] = row

    splits = [s.strip() for s in args.splits.split(",") if s.strip()]
    auswahl = [r for r in records if r["document"]["split"] in splits]

    def beantwortet(records_teil: list[dict]) -> list[dict]:
        return [
            r
            for r in records_teil
            if ((letzte.get(r["record_id"]) or {}).get("predicted") or {}).get("cells")
        ]

    mit_antwort = len(beantwortet(auswahl))
    ergebnis = analysiere(auswahl, letzte)
    # Zwei Sichten: alle Zeilen (Abdeckung dominiert) und nur beantwortete
    # Zeilen (dort sind die Fehler wirklich Extraktion und nicht Ausfall).
    ergebnis["nur_beantwortet"] = analysiere(beantwortet(auswahl), letzte)
    ergebnis["nach_split"] = {
        s: analysiere(beantwortet([r for r in auswahl if r["document"]["split"] == s]), letzte)
        for s in splits
    }
    ergebnis["splits"] = splits
    (run_dir / "fehleranalyse.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    text = bericht(ergebnis, ",".join(splits), args.run_id, mit_antwort)
    (run_dir / "fehleranalyse.md").write_text(text, encoding="utf-8")
    g = ergebnis["gesamt"]
    print(
        f"{args.run_id}: {g['zeilen']} Zeilen, {g['gold_zellen']} Goldzellen, "
        f"{g['getroffen']} getroffen, {g['extra']} extra, {g['fehlend']} fehlend"
    )
    for art, n in ergebnis["extra_arten"].items():
        print(f"  extra {art}: {n}")
    for art, n in ergebnis["fehl_arten"].items():
        print(f"  fehlt {art}: {n}")
    print(f"geschrieben: {run_dir / 'fehleranalyse.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
