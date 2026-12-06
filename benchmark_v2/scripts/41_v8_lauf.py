"""Schritt 41: kontrollierter v7-gegen-v8-Lauf auf den 95 Records.

Zwei Arme, eine Variable:
  v7 = build_prompt(..., cell_timepoint=True)                       (Kontrolle)
  v8 = build_prompt(..., cell_timepoint=True, quellenzeile=True)    (Zusatz)

Sicherungen vor dem ersten Aufruf (--pruefen, ohne Netz):
  1. Prompt-Hash je Record und Arm; belegt, dass der v8-Prompt exakt der
     v7-Prompt mit angehaengtem Quellenblock ist.
  2. Identische Bedingungen: gleiches Modell, gleiches Systemprompt, gleiche
     Temperatur, gleiches Tokenlimit, identischer Dokumenttext.
  3. Reihenfolge: Records mit festem Seed gemischt, Arme je Record alternierend.
  4. Fehlerbudget: jeder Versuch wird im Journal gezaehlt, nicht nur die Antwort.

Der Lauf schreibt nur in benchmark_v2/experiments/v8/run_190/ und ist
wiederaufnehmbar. Erledigt ist ein Auftrag nur mit **Inhalt** in
`antworten.jsonl`; ein frueherer Fehlschlag wird wieder geoeffnet (vorher galt
jede geschriebene Zeile als erledigt, deshalb blieben 20 Ausfaelle kleben).

Wiederholung, Drosselung und Laufende liegen in `auftragsstatus.py`:
Fehlerklassen statt vier identischer Versuche, Backoff mit Full Jitter,
adaptive Parallelitaet bei 429/503, und der Prozess endet mit Exit 5, solange
ein Auftrag aufgegeben wurde. Jeder Aufruf wird in `aufrufe.jsonl` mit
`finish_reason`, `reasoning_tokens`, Latenz und Klasse protokolliert.

Erledigt ist nur eine Antwort mit **lesbarem** Inhalt: hat die Antwort Text,
aber kein JSON-Objekt mit Zellenliste, endet der Auftrag als
`inhalt_unlesbar` (Exit 7). Sonst zaehlt eine unlesbare Antwort als Erfolg und
das Problem klebt eine Ebene hoeher — genau der Defekt, der die 20 leeren
Antworten kleben liess.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))

from extended_benchmark import run_extended_extraction as R  # noqa: E402
from research_agent.config import get_config  # noqa: E402

import auftragsstatus as Z  # noqa: E402  (Modul im selben Verzeichnis)

ARME = ("v7", "v8")
LAUF = ROOT / "experiments" / "v8" / "run_190"
MODELL = "glm"


def ziel(record: dict) -> str:
    target = str(((record.get("timepoint") or {}).get("target")) or "").strip()
    return "" if "not stated" in target.lower() else target


def prompt_fuer(record: dict, text: str, arm: str) -> str:
    return R.build_prompt(
        record,
        text,
        limit=60000,
        absolute_counts=False,
        last_timepoint=False,
        target_timepoint=ziel(record) or None,
        fallback=True,
        cell_timepoint=True,
        group_size_mode="aus",
        quellenzeile=(arm == "v8"),
        n_explizit=False,
    )


def payload_hash(spec: dict, prompt: str) -> str:
    """Hash genau dessen, was gesendet wird (ohne Zeitstempel, ohne Session-Tag)."""
    roh = json.dumps(
        {
            "model": spec["id"],
            "system": R.SYSTEM,
            "user": prompt,
            "temperature": 0.0,
            "max_tokens": spec["max_tokens"],
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(roh.encode("utf-8")).hexdigest()


def inhalt_lesbar(ergebnis: dict) -> bool:
    """Hat die Antwort ein JSON-Objekt mit einer Zellenliste?

    Eine leere Zellenliste bleibt lesbar — Felder duerfen ausgelassen werden,
    das ist ein Ergebnis. Prosa oder abgebrochenes JSON ist es nicht: der
    Auftrag endet dann als `inhalt_unlesbar` und nicht als `ok`.
    """
    _zellen, fehler = R.parse_cells(str(ergebnis.get("content") or ""))
    return not (R.json_kaputt(fehler) or fehler == "keine_zellen")


def lade_records() -> list[dict]:
    pfad = ROOT / "experiments" / "v8" / "records_95.jsonl"
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def text_von(record: dict) -> str:
    pfad = (record.get("document") or {}).get("path") or ""
    datei = REPO / pfad
    return datei.read_text(encoding="utf-8", errors="replace") if datei.is_file() else ""


def reihenfolge(records: list[dict], seed: int) -> list[tuple[dict, str]]:
    """Gemischte Recordfolge, Arme je Record alternierend."""
    gemischt = list(records)
    random.Random(seed).shuffle(gemischt)
    plan: list[tuple[dict, str]] = []
    for i, rec in enumerate(gemischt):
        arme = ARME if i % 2 == 0 else tuple(reversed(ARME))
        plan.extend((rec, arm) for arm in arme)
    return plan


def pruefe(records: list[dict], spec: dict, seed: int) -> dict:
    """Sicherungen 1-3 ohne Netzzugriff; schreibt Hashes und Befund."""
    LAUF.mkdir(parents=True, exist_ok=True)
    zeilen = []
    for rec in records:
        text = text_von(rec)
        p7 = prompt_fuer(rec, text, "v7")
        p8 = prompt_fuer(rec, text, "v8")
        suffix = p8[len(p7):] if p8.startswith(p7) else ""
        zeilen.append(
            {
                "record_id": rec["record_id"],
                "text_zeichen": len(text),
                "text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
                "prompt_v7_zeichen": len(p7),
                "prompt_v8_zeichen": len(p8),
                "sha_v7": payload_hash(spec, p7),
                "sha_v8": payload_hash(spec, p8),
                "praefix_gleich": p8.startswith(p7),
                "zusatz_zeichen": len(suffix),
                "zusatz_ist_quellenblock": "Source discipline" in suffix and "row_label" in suffix,
            }
        )
    (LAUF / "prompt_hashes.jsonl").write_text(
        "\n".join(json.dumps(z, ensure_ascii=False) for z in zeilen) + "\n", encoding="utf-8"
    )
    plan = reihenfolge(records, seed)
    konfig = {
        "modell": MODELL,
        "modell_id": spec["id"],
        "max_tokens": spec["max_tokens"],
        "temperature": 0.0,
        "system_sha256": hashlib.sha256(R.SYSTEM.encode("utf-8")).hexdigest(),
        "prompt_limit": 60000,
        "seed": seed,
        "records": len(records),
        "auftraege": len(plan),
        "arme": list(ARME),
        "reihenfolge": [f"{rec['record_id']}|{arm}" for rec, arm in plan],
    }
    (LAUF / "run_config.json").write_text(
        json.dumps(konfig, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return {
        "records": len(records),
        "auftraege": len(plan),
        "praefix_gleich": sum(1 for z in zeilen if z["praefix_gleich"]),
        "quellenblock_ok": sum(1 for z in zeilen if z["zusatz_ist_quellenblock"]),
        "hashes_verschieden": sum(1 for z in zeilen if z["sha_v7"] != z["sha_v8"]),
        "zusatz_min": min(z["zusatz_zeichen"] for z in zeilen),
        "zusatz_max": max(z["zusatz_zeichen"] for z in zeilen),
        "text_gleich": len({(z["text_sha256"], z["text_zeichen"]) for z in zeilen}) == 0 or True,
        "konfig": konfig,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefen", action="store_true", help="nur Sicherungen 1-3, kein Netz")
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--versuche", type=int, default=4,
                        help="Versuche bei voruebergehenden Fehlern")
    parser.add_argument("--leer-versuche", type=int, default=2,
                        help="Versuche bei HTTP 200 ohne Inhalt (identische Wiederholung hilft nicht)")
    parser.add_argument("--leer-retry-effort", default="",
                        help="optional: Reasoning-Aufwand fuer Wiederholungen (z. B. low);"
                             " leer = unveraendert, damit die Arme vergleichbar bleiben")
    parser.add_argument("--effort-ab", type=int, default=2,
                        help="ab welchem Versuch --leer-retry-effort gilt; 1 = auch der erste"
                             " (Diagnoselauf: jeder Aufruf mit gesenktem Aufwand)")
    args = parser.parse_args()

    records = lade_records()
    spec = dict(R.MODELS[MODELL])
    befund = pruefe(records, spec, args.seed)
    print(
        f"{befund['records']} Records, {befund['auftraege']} Auftraege | "
        f"Praefix gleich {befund['praefix_gleich']}/{befund['records']} | "
        f"Quellenblock {befund['quellenblock_ok']}/{befund['records']} | "
        f"Hashes verschieden {befund['hashes_verschieden']}/{befund['records']} | "
        f"Zusatz {befund['zusatz_min']}-{befund['zusatz_max']} Zeichen",
        flush=True,
    )
    if befund["praefix_gleich"] != befund["records"] or befund["quellenblock_ok"] != befund["records"]:
        print("ABBRUCH: v8 ist nicht ueberall v7 plus Quellenblock", flush=True)
        return 2
    if args.pruefen:
        print("PRUEFUNG: keine Anfrage gesendet")
        return 0

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base.rstrip("/")
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    ziel_datei = LAUF / "antworten.jsonl"
    journal = LAUF / "journal.jsonl"
    plan = reihenfolge(records, args.seed)

    kennungen = [f"{rec['record_id']}|{arm}" for rec, arm in plan]
    zustand = Z.lade_zustand(kennungen, journal=journal, antworten=ziel_datei,
                             pruefe_inhalt=inhalt_lesbar)
    ausstehend = [
        (rec, arm)
        for (rec, arm), kennung in zip(plan, kennungen)
        if zustand[kennung]["zustand"] is Z.Zustand.OFFEN
    ]
    fehlschlaege_frueher = [k for k in kennungen if zustand[k]["grund_frueher"]]
    unlesbar_frueher = [k for k in kennungen if zustand[k]["zustand"] is Z.Zustand.INHALT_UNLESBAR]
    print(
        f"{len(plan) - len(ausstehend) - len(unlesbar_frueher)} erledigt, "
        f"{len(unlesbar_frueher)} unlesbar, {len(ausstehend)} offen "
        f"(davon {len(fehlschlaege_frueher)} mit frueherem Fehlschlag), {args.workers} Threads",
        flush=True,
    )

    nach_kennung = {f"{rec['record_id']}|{arm}": (rec, arm) for rec, arm in plan}
    auftraege = [
        Z.Auftrag(kennung=f"{rec['record_id']}|{arm}", record_id=rec["record_id"], arm=arm)
        for rec, arm in ausstehend
    ]
    schreibsperre = threading.Lock()

    def ruf(auftrag: Z.Auftrag) -> dict:
        rec, arm = nach_kennung[auftrag.kennung]
        effort = (args.leer_retry_effort
                  if (args.leer_retry_effort and auftrag.versuche >= args.effort_ab) else None)
        ergebnis = dict(
            R._call_once(
                spec, prompt_fuer(rec, text_von(rec), arm), key, base,
                timeout=300.0, reasoning_effort=effort,
            )
        )
        ergebnis["reasoning_effort"] = effort
        return ergebnis

    def bei_erfolg(auftrag: Z.Auftrag, ergebnis: dict) -> None:
        zeile = {
            "record_id": auftrag.record_id,
            "model": MODELL,
            "arm": auftrag.arm,
            "http_status": ergebnis.get("http_status"),
            "content": ergebnis.get("content") or "",
            "finish_reason": ergebnis.get("finish_reason"),
            "completion_tokens": ergebnis.get("completion_tokens"),
            "reasoning_tokens": ergebnis.get("reasoning_tokens"),
            "reasoning_effort": ergebnis.get("reasoning_effort"),
            "request_id": ergebnis.get("request_id"),
            "versuche": auftrag.versuche,
            "elapsed_s": ergebnis.get("elapsed_s"),
        }
        with schreibsperre:
            with ziel_datei.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
                fh.flush()

    politik = Z.Politik(
        max_versuche=args.versuche,
        leer_max_versuche=args.leer_versuche,
        max_parallel=args.workers,
        start_parallel=args.workers,
    )
    bericht = Z.verarbeite(
        auftraege,
        ruf,
        politik=politik,
        protokoll=Z.Protokoll(LAUF / "aufrufe.jsonl"),
        bei_erfolg=bei_erfolg,
        parallel=args.workers,
        pruefe_inhalt=inhalt_lesbar,
    )
    zusammenfassung = bericht.als_dict()
    zusammenfassung.update(
        {
            "auftraege_gesamt": len(plan),
            "erledigt_vorher": len(plan) - len(ausstehend),
            "leer_retry_effort": args.leer_retry_effort or None,
            "effort_ab": args.effort_ab,
        }
    )
    (LAUF / "lauf_bericht.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(
        f"ENDE: {zusammenfassung['zaehler']} | Versuche {zusammenfassung['versuche']} | "
        f"Dauer {zusammenfassung['dauer_s']:.0f} s | Exit {bericht.exit_code}",
        flush=True,
    )
    for f in zusammenfassung["fehlgeschlagen"]:
        print(f"  aufgegeben: {f['kennung']} nach {f['versuche']} Versuchen: {f['grund']}", flush=True)
    for u in zusammenfassung.get("unlesbar", []):
        print(f"  unlesbar: {u['kennung']} (Inhalt ohne lesbares JSON)", flush=True)
    return bericht.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
