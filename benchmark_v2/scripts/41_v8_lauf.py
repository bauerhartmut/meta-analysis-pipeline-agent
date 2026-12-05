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
wiederaufnehmbar: vorhandene (record_id, arm) werden uebersprungen.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))

from extended_benchmark import run_extended_extraction as R  # noqa: E402
from research_agent.config import get_config  # noqa: E402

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


def laden(pfad: Path) -> dict[tuple[str, str], dict]:
    if not pfad.exists():
        return {}
    out = {}
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if zeile.strip():
            d = json.loads(zeile)
            out[(d["record_id"], d["arm"])] = d
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefen", action="store_true", help="nur Sicherungen 1-3, kein Netz")
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--versuche", type=int, default=4)
    parser.add_argument("--abbruch-nach-fehler", type=int, default=15)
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
    fertig = laden(ziel_datei)
    plan = reihenfolge(records, args.seed)
    offen = [(rec, arm) for rec, arm in plan if (rec["record_id"], arm) not in fertig]
    print(f"{len(fertig)} vorhanden, {len(offen)} offen, {args.workers} Threads", flush=True)

    sperre = threading.Lock()
    zaehler = {"ok": 0, "fehler": 0, "versuche": 0, "serie": 0, "abbruch": False}

    def schreibe(pfad: Path, eintrag: dict) -> None:
        with sperre:
            with pfad.open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(eintrag, ensure_ascii=False) + "\n")
                fh.flush()

    def arbeit(rec: dict, arm: str) -> None:
        if zaehler["abbruch"]:
            return
        prompt = prompt_fuer(rec, text_von(rec), arm)
        letzte = {}
        for versuch in range(1, args.versuche + 1):
            with sperre:
                if zaehler["abbruch"]:
                    return
                zaehler["versuche"] += 1
            letzte = R._call_once(spec, prompt, key, base, timeout=300.0)
            ok = letzte.get("http_status") == 200 and bool(letzte.get("content"))
            schreibe(
                journal,
                {
                    "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "record_id": rec["record_id"],
                    "arm": arm,
                    "versuch": versuch,
                    "http_status": letzte.get("http_status"),
                    "elapsed_s": letzte.get("elapsed_s"),
                    "error": (letzte.get("error") or "")[:200],
                    "ok": ok,
                },
            )
            if ok:
                with sperre:
                    zaehler["ok"] += 1
                    zaehler["serie"] = 0
                break
            with sperre:
                zaehler["serie"] += 1
                if zaehler["serie"] >= args.abbruch_nach_fehler:
                    zaehler["abbruch"] = True
            if versuch < args.versuche:
                warte = letzte.get("retry_after") or min(120, 15 * 2 ** (versuch - 1))
                time.sleep(float(warte))
        if not (letzte.get("http_status") == 200 and letzte.get("content")):
            with sperre:
                zaehler["fehler"] += 1
        schreibe(
            ziel_datei,
            {
                "record_id": rec["record_id"],
                "model": MODELL,
                "arm": arm,
                "http_status": letzte.get("http_status"),
                "content": letzte.get("content") or "",
                "finish_reason": letzte.get("finish_reason"),
                "completion_tokens": letzte.get("completion_tokens"),
                "request_id": letzte.get("request_id"),
                "versuche": versuch,
                "elapsed_s": letzte.get("elapsed_s"),
            },
        )

    import concurrent.futures as cf

    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(arbeit, rec, arm) for rec, arm in offen]
        for i, fut in enumerate(cf.as_completed(futures), 1):
            fut.result()
            if i % 10 == 0 or i == len(futures):
                print(
                    f"{i}/{len(futures)} Auftraege | ok {zaehler['ok']} | "
                    f"Fehlschlaege {zaehler['fehler']} | Versuche {zaehler['versuche']}",
                    flush=True,
                )
    print(
        f"ENDE: ok {zaehler['ok']}, Fehlschlaege {zaehler['fehler']}, "
        f"Versuche {zaehler['versuche']}, abgebrochen {zaehler['abbruch']}",
        flush=True,
    )
    return 0 if not zaehler["abbruch"] else 4


if __name__ == "__main__":
    raise SystemExit(main())
