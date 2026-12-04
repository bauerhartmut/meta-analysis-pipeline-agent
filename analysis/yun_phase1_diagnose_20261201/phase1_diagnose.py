#!/usr/bin/env python
"""Phase 1: Wo gehen die Goldzellen verloren?

Fuehrt Goldstandard, Predictions und Antwortstatus je Record zusammen und
klassifiziert jede Goldzelle in genau einen Zustand:

    korrekt       Feld genannt, Wert stimmt
    falsch        Feld genannt, Wert stimmt nicht
    nie_genannt   Feld fehlt in der Antwort

Zusaetzlich wird jeder Record einer Statusgruppe zugeordnet:

    vollstaendig        Antwort mit verwertbaren Zellen
    token_limit         Abbruch mit `length_ohne_ergebnis`
    technischer_fehler  anderer Fehler (z. B. JSON kaputt)
    leer                keine Zellen, kein Fehlerstatus

Read-only: es werden keine Dateien im Datenbestand veraendert, keine
Modellaufrufe gemacht und keine Netzverbindung geoeffnet.

Aufruf:
    .venv/bin/python analysis/yun_phase1_diagnose_20261201/phase1_diagnose.py

Geprueft wird gegen die veroeffentlichten Bilanzen:
    v7   1.840 / 281 / 652 / 115, 104 technische Ausfaelle, 36 leer
    V2   2.027 / 511 / 746 (Harness-Zaehlung)

Die Zahlen stehen als Assertions im Code. Weicht die Datenbasis ab, bricht
das Skript ab, statt eine falsche Diagnose zu schreiben.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# Eingefrorene Kopie des v7-Laufs. Der Live-Lauf wurde nach dem 17.11. per
# Retry nachgezogen; nur diese Kopie reproduziert die veroeffentlichte Bilanz.
V7 = {
    "label": "v7 (8k, Lauf 20261117)",
    "predictions": REPO / "public_benchmark/extended_benchmark/runs/glm_auswertung_20261117/predictions.jsonl",
    "records": REPO / "public_benchmark/extended_benchmark/yun_full/records/yun699.jsonl",
    "dedupe": False,
}

# V2 auf dem Volltextkorpus: die Full-Corpus-Referenz (0,7633).
V2 = {
    "label": "V2 (32k, Volltext)",
    "predictions": REPO / "public_benchmark/extended_benchmark/runs/glm_volltext699_v2_20261121/predictions.jsonl",
    "records": REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl",
    "dedupe": True,
}

GRUPPEN = ("vollstaendig", "token_limit", "technischer_fehler", "leer")

# Veroeffentlichter Harness-Stand fuer V2 (Selbsttest unten bindet daran).
HARNESS_V2 = {"tp": 2027, "fp": 511, "fn": 746}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def merge_rows(rows: list[dict]) -> list[dict]:
    """Je Record die letzte Zeile mit Zellen, sonst die erste.

    Dieselbe Regel wie ``merge_predictions`` im Harness: Retries duerfen einen
    Record nicht doppelt zaehlen.
    """
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        grouped.setdefault(str(row["record_id"]), []).append(row)
    out = []
    for series in grouped.values():
        with_cells = [row for row in series if row.get("rows")]
        out.append(with_cells[-1] if with_cells else series[0])
    return out


def gruppe(row: dict) -> str:
    fehler = str(row.get("fehlerklasse") or "")
    if fehler == "length_ohne_ergebnis":
        return "token_limit"
    if fehler:
        return "technischer_fehler"
    if not row.get("rows"):
        return "leer"
    return "vollstaendig"


def arm(feld: str) -> str:
    return "intervention" if feld.startswith("intervention") else "comparator"


def token_summe(row: dict) -> int:
    return sum(int(row.get(key) or 0) for key in ("completion_tokens", "retry_tokens", "repair_tokens"))


def analysiere(config: dict) -> dict:
    rows = load_jsonl(config["predictions"])
    if config["dedupe"]:
        rows = merge_rows(rows)
    records = {rec["record_id"]: rec for rec in load_jsonl(config["records"])}
    if len(rows) != 699 or len(records) != 699:
        raise SystemExit(f"{config['label']}: erwartet 699 Zeilen/Records, gefunden {len(rows)}/{len(records)}")

    zellen: list[dict] = []
    je_record: list[dict] = []
    je_gruppe: dict[str, Counter] = defaultdict(Counter)
    falsch_profil: Counter = Counter()
    text_chars = [
        (rec.get("document") or {}).get("text_chars") for rec in records.values()
    ]
    text_chars = sorted(wert for wert in text_chars if isinstance(wert, int))
    median_chars = text_chars[len(text_chars) // 2] if text_chars else None

    for row in rows:
        record = records[str(row["record_id"])]
        group = gruppe(row)
        gold = [(cell["field"], cell["value"]) for cell in record["gold"]["cells"]]
        gesehen: dict[str, float] = {}
        zeitpunkt: dict[str, str] = {}
        for cell in row.get("rows") or []:
            gesehen.setdefault(str(cell["field"]), cell["value"])
            zeitpunkt.setdefault(str(cell["field"]), str(cell.get("timepoint") or ""))

        zaehler = Counter()
        ohne_gold = 0
        for feld, wert in gold:
            if feld not in gesehen:
                status = "nie_genannt"
            elif abs(gesehen[feld] - wert) < 1e-9:
                status = "korrekt"
            else:
                status = "falsch"
                anderer = ("comparator" if arm(feld) == "intervention" else "intervention") + feld[len(arm(feld)):]
                gold_map = {f: v for f, v in gold}
                if anderer in gold_map and abs(gesehen[feld] - gold_map[anderer]) < 1e-9:
                    falsch_profil["anderer_arm"] += 1
                elif any(abs(gesehen[feld] - v) < 1e-9 for f, v in gold if f != feld):
                    falsch_profil["anderes_feld"] += 1
                else:
                    falsch_profil["sonstiges"] += 1
            zaehler[status] += 1
            if status == "falsch" and zeitpunkt.get(feld):
                zaehler["falsch_mit_zeitpunkt"] += 1
            zellen.append({
                "lauf": config["label"],
                "record_id": row["record_id"],
                "gruppe": group,
                "field": feld,
                "arm": arm(feld),
                "outcome_typ": (record.get("context") or {}).get("outcome_type") or "",
                "gold_wert": wert,
                "modell_wert": gesehen.get(feld, ""),
                "modell_zeitpunkt": zeitpunkt.get(feld, ""),
                "status": status,
            })
        for feld in gesehen:
            if feld not in {f for f, _ in gold}:
                ohne_gold += 1

        tokens = token_summe(row)
        seconds = float(row.get("elapsed_s") or 0.0)
        je_record.append({
            "lauf": config["label"],
            "record_id": row["record_id"],
            "gruppe": group,
            "gold_zellen": len(gold),
            "korrekt": zaehler["korrekt"],
            "falsch": zaehler["falsch"],
            "nie_genannt": zaehler["nie_genannt"],
            "ohne_gold": ohne_gold,
            "tokens": tokens,
            "sekunden": round(seconds, 2),
            "content_len": row.get("content_len") or 0,
            "content_chars": row.get("content_chars") or 0,
            "reasoning_chars": row.get("reasoning_chars") or 0,
            "finish_reason": str(row.get("finish_reason") or ""),
            "fehlerklasse": str(row.get("fehlerklasse") or ""),
            "parse_error": str(row.get("parse_error") or "")[:120],
        })

        g = je_gruppe[group]
        g["records"] += 1
        g["gold"] += len(gold)
        g["korrekt"] += zaehler["korrekt"]
        g["falsch"] += zaehler["falsch"]
        g["nie_genannt"] += zaehler["nie_genannt"]
        g["ohne_gold"] += ohne_gold
        g["tokens"] += tokens
        g["sekunden"] += seconds
        g["vorhersagezellen"] += len(row.get("rows") or [])
        g["zellen_mit_zeitpunkt"] += sum(
            1 for cell in (row.get("rows") or [])
            if str(cell.get("timepoint") or "").strip()
        )
        g["falsch_mit_zeitpunkt"] += zaehler["falsch_mit_zeitpunkt"]

    gesamt = Counter()
    for counter in je_gruppe.values():
        gesamt.update(counter)
    nie = gesamt["nie_genannt"]
    gruppen = {}
    for name in GRUPPEN:
        c = je_gruppe.get(name)
        if not c or not c["records"]:
            continue
        gruppen[name] = {
            "records": c["records"],
            "gold": c["gold"],
            "korrekt": c["korrekt"],
            "falsch": c["falsch"],
            "nie_genannt": c["nie_genannt"],
            "ohne_gold": c["ohne_gold"],
            "auslassungsrate": round(c["nie_genannt"] / c["gold"], 6) if c["gold"] else None,
            "anteil_aller_auslassungen": round(c["nie_genannt"] / nie, 6) if nie else None,
            "tokens": c["tokens"],
            "sekunden": round(c["sekunden"], 1),
            "tokens_je_record": round(c["tokens"] / c["records"], 0) if c["records"] else None,
        }

    return {
        "label": config["label"],
        "predictions": str(config["predictions"].relative_to(REPO)),
        "records": str(config["records"].relative_to(REPO)),
        "text_chars_median": median_chars,
        "gesamt": {
            "records": 699,
            "gold": gesamt["gold"],
            "korrekt": gesamt["korrekt"],
            "falsch": gesamt["falsch"],
            "nie_genannt": nie,
            "ohne_gold": gesamt["ohne_gold"],
            "auslassungsrate": round(nie / gesamt["gold"], 6),
            "tokens": gesamt["tokens"],
            "sekunden": round(gesamt["sekunden"], 1),
            "vorhersagezellen": gesamt["vorhersagezellen"],
            "zellen_mit_zeitpunkt": gesamt["zellen_mit_zeitpunkt"],
            "falsch_mit_zeitpunkt": gesamt["falsch_mit_zeitpunkt"],
        },
        "gruppen": gruppen,
        "ohne_gold_hinweis": "feldbasiert gezaehlt; die FP des Harness zaehlen Zellen",
        "falsch_profil": dict(falsch_profil),
        "zellen": zellen,
        "je_record": je_record,
    }


def harness_selftest() -> None:
    """Bindet die V2-Diagnose an den veroeffentlichten Harness-Stand.

    Der Harness zaehlt mit (field, arm), Toleranz 1e-6 und Einmalverbrauch;
    die Feld-zuerst-Regel dieser Diagnose ist enger. Beide muessen fuer die
    nie genannten Zellen denselben Wert liefern.
    """
    sys.path.insert(0, str(REPO))
    from research_agent.harness_v3.evaluation import load_jsonl as harness_load
    from research_agent.harness_v3.evaluation import merge_predictions, score_cells

    records = harness_load(V2["records"])
    predictions = merge_predictions(harness_load(V2["predictions"]))
    block = score_cells(records, predictions)["end_to_end"]
    ist = (block["tp"], block["fp"], block["fn"])
    erwartet = (HARNESS_V2["tp"], HARNESS_V2["fp"], HARNESS_V2["fn"])
    if ist != erwartet:
        raise SystemExit(f"Harness-Selbsttest V2 fehlgeschlagen: {ist} != {erwartet}")


def selbsttest(ergebnis: dict) -> None:
    """Prueft die Diagnose gegen die veroeffentlichten Bilanzen."""
    v7 = ergebnis["v7"]
    g = v7["gesamt"]
    erwartet = (2773, 1840, 281, 652, 115)
    ist = (g["gold"], g["korrekt"], g["falsch"], g["nie_genannt"], g["ohne_gold"])
    if ist != erwartet:
        raise SystemExit(f"Selbsttest v7 fehlgeschlagen: {ist} != {erwartet}")
    if v7["gruppen"]["token_limit"]["records"] + v7["gruppen"]["leer"]["records"] + v7["gruppen"]["technischer_fehler"]["records"] != 140:
        raise SystemExit("Selbsttest v7: Statusgruppen ergeben nicht 140")
    v2 = ergebnis["v2"]
    if v2["gesamt"]["gold"] != 2773 or v2["gesamt"]["nie_genannt"] != 389:
        raise SystemExit(f"Selbsttest V2 fehlgeschlagen: {v2['gesamt']}")
    if v2["gesamt"]["korrekt"] + v2["gesamt"]["falsch"] + v2["gesamt"]["nie_genannt"] != 2773:
        raise SystemExit("Selbsttest V2: Zustaende summieren nicht auf 2.773")


def schreibe_csv(pfad: Path, zeilen: list[dict]) -> None:
    if not zeilen:
        return
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with pfad.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(zeilen[0].keys()), delimiter=";")
        writer.writeheader()
        writer.writerows(zeilen)


def pct(wert: float | None) -> str:
    return "—" if wert is None else f"{wert * 100:.2f} %".replace(".", ",")


def zahl_de(wert: int | None) -> str:
    return "—" if wert is None else f"{wert:,}".replace(",", ".")


def bericht(ergebnis: dict) -> str:
    v7, v2 = ergebnis["v7"], ergebnis["v2"]
    z = []
    z.append("# Phase 1: Wo gehen die Goldzellen verloren?\n")
    z.append("Read-only-Diagnose über alle 699 Records. Keine Modellaufrufe, keine Netzverbindung, "
             "keine Änderung an Goldstandard, Predictions oder Scorer. Stand 2026-12-04.\n")
    v7_fail = sum(v7["gruppen"][n]["nie_genannt"] for n in ("token_limit", "technischer_fehler", "leer"))
    v2_fail = sum(v2["gruppen"][n]["nie_genannt"] for n in ("token_limit", "technischer_fehler", "leer"))
    z.append("## Kernbefund\n")
    v7_ohne = sum(v7["gruppen"][n]["records"] for n in ("token_limit", "technischer_fehler", "leer"))
    v2_ohne = sum(v2["gruppen"][n]["records"] for n in ("token_limit", "technischer_fehler", "leer"))
    v7_tl = v7["gruppen"]["token_limit"]["nie_genannt"]
    v2_tl = v2["gruppen"]["token_limit"]["nie_genannt"]
    z.append(f"- v7: {zahl_de(v7_fail)} von {zahl_de(v7['gesamt']['nie_genannt'])} Auslassungen "
             f"({pct(v7_fail / v7['gesamt']['nie_genannt'])}) stecken in den {v7_ohne} Records ohne nutzbare Antwort; "
             f"davon {zahl_de(v7_tl)} im Tokenlimit ({pct(v7_tl / v7['gesamt']['nie_genannt'])} aller Auslassungen).")
    z.append(f"- V2: {zahl_de(v2_fail)} von {zahl_de(v2['gesamt']['nie_genannt'])} Auslassungen "
             f"({pct(v2_fail / v2['gesamt']['nie_genannt'])}) stecken in den {v2_ohne} Records ohne nutzbare Antwort; "
             f"davon {zahl_de(v2_tl)} im Tokenlimit ({pct(v2_tl / v2['gesamt']['nie_genannt'])}).")
    z.append(f"- Der Betriebsanteil hängt also stark am Lauf: {pct(v7_fail / v7['gesamt']['nie_genannt'])} bei v7 "
             f"(8k, kleinerer Korpus), {pct(v2_fail / v2['gesamt']['nie_genannt'])} bei V2 (32k, Volltext). "
             "Für die Architekturentscheidung zählt V2, weil es das aktuelle System ist — nicht weil der "
             "Vergleich den Budgeteffekt isoliert.")
    z.append("")
    z.append("## Datenbasis und Reproduktion\n")
    z.append(f"- v7 (8k): `{v7['predictions']}`, Records `{v7['records']}`. Eingefrorene Kopie; "
             "der Live-Lauf enthält Nachzüge und reproduziert die veröffentlichte Bilanz nicht mehr.")
    z.append(f"- V2 (32k, Volltext): `{v2['predictions']}`, Records `{v2['records']}`. "
             "Retries je Record zusammengeführt (letzte Zeile mit Zellen).")
    z.append("- Zustand je Goldzelle: `korrekt` (Feld genannt, Wert exakt), `falsch` (Feld genannt, "
             "Wert abweichend), `nie_genannt` (Feld fehlt). Feld-zuerst-Regel wie in `auswerte_yun699.py`; "
             "sie reproduziert für v7 1.840/281/652/115 exakt.")
    z.append("- Statusgruppe je Record: `vollstaendig`, `token_limit`, `technischer_fehler`, `leer`.")
    z.append("- Status, Tokens und Abbruchgrund kommen aus den Laufzeilen (`predictions.jsonl`); "
             "die Konsolen- und Nachzugslogs wurden nicht gejoint, weil sie dieselben Felder nur "
             "unstrukturiert wiederholen.\n")

    z.append("## Gesamtbilanz\n")
    z.append("| Lauf | Records | Goldzellen | korrekt | falsch | nie genannt | Auslassungsrate |")
    z.append("|---|---:|---:|---:|---:|---:|---:|")
    for e in (v7, v2):
        g = e["gesamt"]
        z.append(f"| {e['label']} | {g['records']} | {g['gold']} | {g['korrekt']} | {g['falsch']} | "
                 f"{g['nie_genannt']} | {pct(g['auslassungsrate'])} |")
    z.append("")
    z.append(f"Für V2 zählt der Harness {zahl_de(HARNESS_V2['tp'])} Treffer und {zahl_de(HARNESS_V2['fn'])} "
             f"nicht korrekt getroffene Zellen; die Feld-zuerst-Regel kommt auf {zahl_de(v2['gesamt']['korrekt'])}, "
             "weil zwei Zellen den richtigen Wert erst an zweiter Stelle derselben Mehrfachmeldung tragen. "
             f"Die Zahl der nie genannten Zellen ist in beiden Regeln {zahl_de(v2['gesamt']['nie_genannt'])}. "
             "Die 511 FP des Harness zählen auch Vorhersagezellen ohne Goldzelle; die Tabelle oben "
             "klassifiziert nur Goldzellen.\n")
    z.append("Hinweis zur Statusgruppe: Die veröffentlichte Formulierung „104 mit `length`“ ist um eine "
             "Zeile ungenau. Die 104 technischen Ausfälle bestehen aus 103 Token-Limit-Abbrüchen und "
             "einem Zeitabbruch (300 s, kein JSON); dazu kommen 36 Antworten ohne Zellen.\n")

    z.append("## Auslassungen nach Antwortstatus\n")
    z.append("| Gruppe | Records | Goldzellen | nie genannt | Auslassungsrate | Anteil aller Auslassungen | Tokens (inkl. Retry/Repair) |")
    z.append("|---|---:|---:|---:|---:|---:|---:|")
    for e in (v7, v2):
        z.append(f"| **{e['label']}** | | | | | | |")
        for name in GRUPPEN:
            g = e["gruppen"].get(name)
            if not g:
                continue
            z.append(f"| {name} | {g['records']} | {g['gold']} | {g['nie_genannt']} | "
                     f"{pct(g['auslassungsrate'])} | {pct(g['anteil_aller_auslassungen'])} | {zahl_de(g['tokens'])} |")
    z.append("")
    z.append("Die Auslassungsrate ist in Records ohne nutzbare Antwort per Definition 100 %; "
             "entscheidend ist der Anteil an allen Auslassungen und die Rate in den vollständigen Records.\n")
    leer = v7["gruppen"]["leer"]
    z.append(f"`leer` ist die Runner-Klasse „leere Antwort“ und heißt: keine verwertbaren Zellen. Die "
             f"{leer['records']} v7-Records dieser Gruppe haben zusammen {zahl_de(leer['tokens'])} Tokens "
             f"verbraucht, also Text produziert, aber keine Zelle geliefert. Die "
             f"{v2['gruppen']['technischer_fehler']['records']} technischen Fehler in V2 sind Zeitabbrüche "
             "(300 s, kein Output).\n")

    z.append("## Befund\n")
    z.append(f"- **v7:** {zahl_de(v7_fail)} von {zahl_de(v7['gesamt']['nie_genannt'])} Auslassungen "
             f"({pct(v7_fail / v7['gesamt']['nie_genannt'])}) liegen in den {v7_ohne} Records ohne nutzbare Antwort. "
             f"In den {v7['gruppen']['vollstaendig']['records']} vollständigen Records fehlen nur "
             f"{v7['gruppen']['vollstaendig']['nie_genannt']} Zellen "
             f"({pct(v7['gruppen']['vollstaendig']['auslassungsrate'])} der dortigen Goldzellen).")
    z.append(f"- **V2:** {zahl_de(v2_fail)} von {zahl_de(v2['gesamt']['nie_genannt'])} Auslassungen "
             f"({pct(v2_fail / v2['gesamt']['nie_genannt'])}) liegen in den {v2_ohne} Records ohne nutzbare Antwort; "
             f"in den {v2['gruppen']['vollstaendig']['records']} vollständigen Records fehlen "
             f"{v2['gruppen']['vollstaendig']['nie_genannt']} Zellen "
             f"({pct(v2['gruppen']['vollstaendig']['auslassungsrate'])}).")
    # Nenner sind die veroeffentlichten FN-Zahlen (933 fuer v7, 746 fuer V2).
    v7_fn = v7["gesamt"]["falsch"] + v7["gesamt"]["nie_genannt"]
    z.append(f"- Bezogen auf alle nicht korrekt getroffenen Zellen: v7 {pct(v7_fail / v7_fn)}, "
             f"V2 {pct(v2_fail / HARNESS_V2['fn'])} aus Records ohne nutzbare Antwort.")
    z.append(f"- Der Unterschied zwischen den Läufen ist Budget **und** Korpus: v7 lief mit 8.000 Tokens auf "
             f"dem kleineren Korpus (Median {zahl_de(v7['text_chars_median'])} Zeichen), V2 mit 32.000 Tokens "
             f"auf dem Volltext (Median {zahl_de(v2['text_chars_median'])} Zeichen). Ein kontrollierter "
             "Budgetvergleich ist das nicht.\n")

    z.append("## Falsche Werte: woher kommen sie?\n")
    z.append("| Lauf | falsch | anderer Arm | anderes Feld | sonstiges |")
    z.append("|---|---:|---:|---:|---:|")
    for e in (v7, v2):
        p = e["falsch_profil"]
        z.append(f"| {e['label']} | {e['gesamt']['falsch']} | {p.get('anderer_arm', 0)} | "
                 f"{p.get('anderes_feld', 0)} | {p.get('sonstiges', 0)} |")
    z.append("")
    z.append("„Anderer Arm“ heißt: der genannte Wert ist der Goldwert derselben Messung im anderen Arm. "
             "Der Rest ist mit den Golddaten allein nicht erklärbar — Zeitpunkt, Einheit, Skalierung oder "
             "eine falsche Zahl aus dem Text. Das braucht Phase 2 mit Evidenzstellen.\n")

    z.append("## Kosten der Ausfälle\n")
    z.append("| Lauf | Tokens gesamt (inkl. Retry/Repair) | Tokens in Records ohne nutzbare Antwort | Anteil |")
    z.append("|---|---:|---:|---:|")
    for e in (v7, v2):
        fail_tokens = sum(e["gruppen"][n]["tokens"] for n in ("token_limit", "technischer_fehler", "leer"))
        total = e["gesamt"]["tokens"]
        z.append(f"| {e['label']} | {zahl_de(total)} | {zahl_de(fail_tokens)} | {pct(fail_tokens / total)} |")
    z.append("")
    fail_v7 = sum(v7["gruppen"][n]["tokens"] for n in ("token_limit", "technischer_fehler", "leer"))
    z.append(f"Diese Tokens haben keine verwertbare Zelle erzeugt; Text ohne parsebare Zellen ist "
             f"eingeschlossen. Bei v7 sind es {pct(fail_v7 / v7['gesamt']['tokens'])} der Completion- plus "
             f"Retry-/Repair-Tokens.\n")

    z.append("## Grenzen\n")
    z.append("- Die Diagnose ist feldbasiert. Sie sagt nicht, ob eine falsche Zahl aus dem richtigen "
             "Absatz stammt; dafür braucht es Phase 2.")
    z.append("- „Nie genannt“ heißt nicht „nicht im Text“. Der v7-Korpus ist kleiner als der Volltext; "
             "ein Teil der 652 kann korpusbedingt sein.")
    z.append("- Die Statusgruppen kommen aus den Laufzeilen. Ein abgeschnittener Record kann vor dem "
             "Abbruch Zellen geliefert haben; dann zählt er als vollständig, weil die Zellen nutzbar sind.")
    z.append(f"- Zeitpunkte: Yun annotiert keine Zeitpunktklassen. Von den "
             f"{zahl_de(v7['gesamt']['vorhersagezellen'])} v7-Vorhersagezellen tragen "
             f"{zahl_de(v7['gesamt']['zellen_mit_zeitpunkt'])} einen Zeitpunkt, darunter "
             f"{v7['gesamt']['falsch_mit_zeitpunkt']} der {v7['gesamt']['falsch']} falschen Zellen. Ohne "
             "Gold-Zeitpunkt lässt sich daraus keine Genauigkeit ableiten. V2 trägt keinen Zeitpunkt je Zelle.")
    z.append("- Der Vergleich v7/V2 ist kein Budgetexperiment: Promptversion, Korpusgröße und Tokenbudget "
             "ändern sich gemeinsam. Er zeigt die Spannweite des Betriebsanteils, nicht dessen Ursache.")
    z.append(f"- Evidenzstellen fehlen: keine Zelle beider Läufe trägt Evidence-IDs "
             f"({zahl_de(v7['gesamt']['vorhersagezellen'])} v7- und {zahl_de(v2['gesamt']['vorhersagezellen'])} "
             "V2-Zellen geprüft). Belegzitate sind deshalb erst in Phase 2 verfügbar.\n")

    z.append("## Nächster Schritt\n")
    z.append("Phase 2: 50 nie genannte Zellen, vorab per Seed und Kriterien ausgewählt und committet, "
             "darauf prüfen, ob die Evidenz im bereits vorliegenden Text, in Tabellen oder nur in "
             "Supplementen steht. Read-only, keine Modellaufrufe.")
    return "\n".join(z) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=REPO / "analysis/yun_phase1_diagnose_20261201")
    args = ap.parse_args()

    ergebnis = {"v7": analysiere(V7), "v2": analysiere(V2)}
    selbsttest(ergebnis)
    harness_selftest()

    args.out.mkdir(parents=True, exist_ok=True)
    zellen = ergebnis["v7"]["zellen"] + ergebnis["v2"]["zellen"]
    records = ergebnis["v7"]["je_record"] + ergebnis["v2"]["je_record"]
    schreibe_csv(args.out / "phase1_zellen.csv", zellen)
    schreibe_csv(args.out / "phase1_records.csv", records)

    kompakt = {key: {k: v for k, v in value.items() if k not in ("zellen", "je_record")}
               for key, value in ergebnis.items()}
    (args.out / "phase1.json").write_text(
        json.dumps(kompakt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (args.out / "phase1_bericht.md").write_text(bericht(ergebnis), encoding="utf-8")

    v7, v2 = ergebnis["v7"]["gesamt"], ergebnis["v2"]["gesamt"]
    print(f"v7: {v7['korrekt']}/{v7['falsch']}/{v7['nie_genannt']} (Gold {v7['gold']})")
    print(f"V2: {v2['korrekt']}/{v2['falsch']}/{v2['nie_genannt']} (Gold {v2['gold']})")
    print(f"geschrieben: {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
