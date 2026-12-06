"""Schritt 44: Probelauf zu den leeren HTTP-200-Antworten (klein, ohne Retry).

Anlass: im 190er-Lauf endeten 20 von 190 Auftraegen mit HTTP 200 ohne Inhalt —
viermal hintereinander, der letzte Versuch nach 0,11-0,16 s. In dieser Zeit kann
das Modell nicht gerechnet haben; die Hypothese "Reasoning-Tokens fressen
`max_tokens`" ist fuer diese 20 Faelle widerlegt, und `--leer-retry-effort low`
wird sie voraussichtlich nicht beheben. Offen sind vier andere Ursachen:
Gateway-Cache, Eingabegrenze oder Filter, ein Antwortfeld, das der Parser nicht
liest (`reasoning_content`, `tool_calls`), oder ein Transportproblem.

Was dieses Skript tut — jeder Aufruf genau **einmal**, keine Wiederholung:

1. **Roh sichern.** Je Aufruf vollstaendiger Antwortkoerper und alle Header
   (Request-ID, Cache-Hinweise) nach `probe_leer/roh/`, dazu die Payload-Felder
   ohne Prompttext. Das entscheidet als Erstes, ob der Inhalt in einem Feld
   steckt, das `parse_cells` nicht liest.
2. **Kontrollgruppe.** 8 betroffene (Record, Arm)-Paare plus 4 Paare, die im
   Lauf Inhalt lieferten. Trennt "Muster haengt am Record" von "Muster haengt
   am Zeitpunkt". Beide Gruppen werden ueber die Arme ausgeglichen (4 + 4 bzw.
   2 + 2), sonst waere der Vergleich mit dem 740-Zeichen-Unterschied zwischen
   den Armen konfundiert. Die Promptlaenge beider Gruppen steht im Plan — sie
   unterscheidet Eingabegrenze (laengenabhaengig) von Filter (recordunabhaengig).
3. **Vier Varianten je Paar, je eine Aenderung gegenueber dem Lauf:**
   `basis`  identischer Request (Kontrolle der Reproduzierbarkeit),
   `user`   plus `user`-Nonce im Payload (aendert den Cache-Schluessel, nicht
            den Prompt),
   `stream` plus `stream: true` (der Lauf war ohne Streaming),
   `low`    plus `reasoning_effort: low`.

Entscheidungsregel, **vor dem Lauf festgelegt** (als Code in `deute`):

| Befund | Deutung | Folge fuer den Lauf |
| --- | --- | --- |
| `basis` liefert Inhalt | nicht reproduzierbar | kein Eingriff; die 20 Faelle waren ein Zeitfenster |
| `user` liefert Inhalt | Gateway-Cache | `user`-Nonce je Aufruf in **beide** Arme; Arme bleiben vergleichbar |
| nur `stream` liefert Inhalt | Transport des Gateways | Streaming als Transport, Prompt unveraendert |
| nur `low` liefert Inhalt | Reasoning-Budget | Aufwand je Arm ausweisen; Armvergleichbarkeit gefaehrdet |
| alle vier leer | Eingabegrenze oder Filter | Promptlaenge Betroffene gegen Kontrolle; bei Grenze kuerzen, bei Filter Gateway/Modell wechseln |
| ein Kontrollpaar leer | Muster nicht recordgebunden | Ursache liegt im Zeitpunkt oder im Gateway-Zustand |

Der Probelauf schreibt **nicht** in `run_190/antworten.jsonl`; die 190er
Ergebnisse bleiben unberuehrt. Ohne `--trocken` kostet er
`(n_betroffen + n_kontrolle) * 4` Aufrufe, standardmaessig 48.

Keine Aenderung an Gold, Scorer, Prompt oder Schema.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))

from extended_benchmark import run_extended_extraction as R  # noqa: E402

AUS = ROOT / "experiments" / "v8" / "probe_leer"
LAUF = ROOT / "experiments" / "v8" / "run_190"
VARIANTEN = ("basis", "user", "stream", "low")
MODELL = "glm"

EMPFEHLUNG = {
    "nicht_reproduzierbar": "kein Eingriff; die 20 Faelle waren ein Zeitfenster, kein Recordmuster",
    "gateway_cache": "`user`-Nonce je Aufruf in beide Arme; Prompt, Temperatur und Tokenlimit bleiben gleich, die Arme bleiben vergleichbar",
    "transport_streaming": "Streaming als Transport einsetzen; Prompt und Arme unveraendert",
    "reasoning_budget": "Reasoning-Aufwand senken, aber je Arm ausweisen: das gefaehrdet die Armvergleichbarkeit",
    "eingabegrenze_oder_filter": "Promptlaenge der betroffenen gegen die Kontrollpaare stellen; bei Grenze kuerzen, bei Filter Gateway oder Modell wechseln",
}


def lade_lauf41():
    """Schritt 41 als Modul, damit Prompt und Dokumenttext identisch sind."""
    spez = importlib.util.spec_from_file_location("lauf41", Path(__file__).with_name("41_v8_lauf.py"))
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def lade_paare(pfad: Path) -> tuple[list[tuple[str, str]], list[tuple[str, str]]]:
    """(record_id, arm) mit leerem bzw. mit Inhalt; die letzte Zeile je Paar gilt."""
    letzte: dict[tuple[str, str], str] = {}
    if not pfad.exists():
        return [], []
    for zeile in pfad.read_text(encoding="utf-8").splitlines():
        if not zeile.strip():
            continue
        d = json.loads(zeile)
        letzte[(str(d.get("record_id")), str(d.get("arm")))] = str(d.get("content") or "")
    betroffen = sorted(k for k, v in letzte.items() if not v.strip())
    mit_inhalt = sorted(k for k, v in letzte.items() if v.strip())
    return betroffen, mit_inhalt


def verteile(paare: list[tuple[str, str]], n: int) -> list[tuple[str, str]]:
    """Deterministisch ueber die sortierte Liste verteilte Auswahl."""
    eindeutig = sorted(set(paare))
    if n >= len(eindeutig):
        return eindeutig
    if n <= 1:
        return eindeutig[:max(0, n)]
    schritt = (len(eindeutig) - 1) / (n - 1)
    return [eindeutig[int(round(i * schritt))] for i in range(n)]


def verteile_je_arm(paare: list[tuple[str, str]], n: int) -> list[tuple[str, str]]:
    """Je Arm die Haelfte der Auswahl.

    Sonst zieht die sortierte Liste alle Kontrollpaare aus dem alphabetisch
    ersten Arm, und der Vergleich betroffene gegen durchgelaufene Paare waere
    mit dem Arm konfundiert — ausgerechnet mit dem 740-Zeichen-Unterschied, den
    v8 einfuehrt.
    """
    je_arm: dict[str, list[tuple[str, str]]] = {}
    for record_id, arm in sorted(set(paare)):
        je_arm.setdefault(arm, []).append((record_id, arm))
    if not je_arm:
        return []
    basis, rest = divmod(n, len(je_arm))
    auswahl: list[tuple[str, str]] = []
    for i, arm in enumerate(sorted(je_arm)):
        auswahl.extend(verteile(je_arm[arm], basis + (1 if i < rest else 0)))
    return auswahl


def verteilte_kontrolle(paare: list[tuple[str, str]], n: int) -> list[tuple[str, str]]:
    """Records verteilt auswaehlen, Arme abwechselnd zuweisen.

    Jeder Record hoechstens einmal, die Arme trotzdem ausgeglichen: sonst
    bestuende die Kontrolle nur aus dem alphabetisch ersten Arm.
    """
    je_record: dict[str, list[str]] = {}
    for record_id, arm in sorted(set(paare)):
        je_record.setdefault(record_id, []).append(arm)
    records = sorted(je_record)
    if n >= len(records):
        ziel = records
    elif n <= 1:
        ziel = records[:max(0, n)]
    else:
        schritt = (len(records) - 1) / (n - 1)
        ziel = [records[int(round(i * schritt))] for i in range(n)]
    auswahl = []
    for i, record_id in enumerate(ziel):
        vorhanden = je_record[record_id]
        wunsch = "v7" if i % 2 == 0 else "v8"
        auswahl.append((record_id, wunsch if wunsch in vorhanden else vorhanden[0]))
    return auswahl


def payload_fuer(prompt: str, variante: str, spec: dict) -> dict:
    """Identischer Payload wie im Lauf, plus genau eine Aenderung."""
    payload = R.baue_payload(spec, prompt, "low" if variante == "low" else None)
    if variante == "user":
        payload["user"] = f"probe-{uuid.uuid4().hex[:12]}"
    if variante == "stream":
        payload["stream"] = True
    return payload


def _lese_json(roh: str) -> tuple[str, str, dict | None, list[str]]:
    """Inhalt, finish_reason, usage und die Feldnamen der Nachricht."""
    try:
        daten = json.loads(roh)
    except json.JSONDecodeError:
        return "", "", None, []
    wahl = (daten.get("choices") or [{}])[0]
    nachricht = wahl.get("message") or {}
    return (
        str(nachricht.get("content") or ""),
        str(wahl.get("finish_reason") or ""),
        daten.get("usage"),
        sorted(nachricht),
    )


def _lese_stream(antwort) -> tuple[str, str, str, dict | None, list[str]]:
    """SSE lesen: Rohzeilen, Inhalt aus den Deltas, finish_reason, usage, Felder."""
    roh_zeilen: list[str] = []
    teile: list[str] = []
    finish = ""
    usage: dict | None = None
    felder: list[str] = []
    for zeile in antwort:
        text = zeile.decode("utf-8", errors="replace").strip()
        if not text:
            continue
        roh_zeilen.append(text)
        if not text.startswith("data:"):
            continue
        daten_text = text[len("data:"):].strip()
        if daten_text == "[DONE]":
            continue
        try:
            daten = json.loads(daten_text)
        except json.JSONDecodeError:
            continue
        if daten.get("usage"):
            usage = daten["usage"]
        for wahl in daten.get("choices") or []:
            delta = wahl.get("delta") or {}
            felder = sorted(set(felder) | set(delta))
            teile.append(str(delta.get("content") or ""))
            finish = str(wahl.get("finish_reason") or finish)
    return "\n".join(roh_zeilen), "".join(teile), finish, usage, felder


def sende(payload: dict, key: str, base: str, timeout: float = 300.0) -> dict:
    """Ein Aufruf ohne Wiederholung; Rohkoerper und alle Header bleiben erhalten."""
    request = urllib.request.Request(
        f"{base.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        method="POST",
    )
    start = time.monotonic()

    def ergebnis(status: int, header: dict, roh: str, content: str, finish: str,
                 usage: dict | None, felder: list[str]) -> dict:
        return {
            "http_status": status,
            "elapsed_s": round(time.monotonic() - start, 2),
            "header": header,
            "request_id": header.get("x-request-id") or header.get("x-litellm-request-id") or "",
            "cache_header": {k: v for k, v in header.items()
                             if "cache" in k.lower() or k.lower() in ("age", "via", "server")},
            "roh_body": roh[:20000],
            "roh_zeichen": len(roh),
            "content": content,
            "content_zeichen": len(content.strip()),
            "finish_reason": finish,
            "usage": usage,
            "message_felder": felder,
        }

    try:
        with urllib.request.urlopen(request, timeout=timeout) as antwort:
            status = antwort.status
            header = {k: v for k, v in antwort.headers.items()}
            if payload.get("stream"):
                roh, content, finish, usage, felder = _lese_stream(antwort)
            else:
                roh = antwort.read().decode("utf-8", errors="replace")
                content, finish, usage, felder = _lese_json(roh)
    except urllib.error.HTTPError as exc:
        roh = exc.read().decode("utf-8", errors="replace")
        return ergebnis(exc.code, dict(exc.headers.items()) if exc.headers else {}, roh, "", "", None, [])
    except Exception as exc:  # noqa: BLE001 - der Probelauf soll weiterlaufen
        return ergebnis(0, {}, f"{type(exc).__name__}: {exc}", "", "", None, [])
    return ergebnis(status, header, roh, content, finish, usage, felder)


def schreibe_roh(kennung: str, variante: str, payload: dict, ergebnis: dict) -> Path:
    """Rohkoerper, Header und Payload-Felder ablegen — ohne Prompttext."""
    pfad = AUS / "roh" / f"{kennung.replace('|', '__')}__{variante}.json"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    ohne_prompt = {k: v for k, v in payload.items() if k != "messages"}
    ohne_prompt["messages"] = [
        {"role": m.get("role"), "zeichen": len(m.get("content") or "")}
        for m in payload.get("messages", [])
    ]
    inhalt = {"kennung": kennung, "variante": variante, "payload_ohne_prompt": ohne_prompt}
    inhalt.update(ergebnis)
    pfad.write_text(json.dumps(inhalt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return pfad


def deute(zeilen: list[dict]) -> dict:
    """Entscheidungsregel von oben als Code; `zeilen` sind Messungen ohne Netz.

    Je Zeile: `kennung`, `gruppe` (betroffen|kontrolle), `variante`, `inhalt`.
    """
    je_paar: dict[str, dict] = {}
    for z in zeilen:
        eintrag = je_paar.setdefault(str(z["kennung"]), {"gruppe": str(z.get("gruppe") or "")})
        eintrag[str(z["variante"])] = bool(z.get("inhalt"))
    for eintrag in je_paar.values():
        if eintrag.get("basis"):
            eintrag["urteil"] = "nicht_reproduzierbar"
        elif eintrag.get("user"):
            eintrag["urteil"] = "gateway_cache"
        elif eintrag.get("stream"):
            eintrag["urteil"] = "transport_streaming"
        elif eintrag.get("low"):
            eintrag["urteil"] = "reasoning_budget"
        else:
            eintrag["urteil"] = "eingabegrenze_oder_filter"
    betroffen = Counter(e["urteil"] for e in je_paar.values() if e["gruppe"] == "betroffen")
    kontrolle_leer = sorted(k for k, e in je_paar.items()
                            if e["gruppe"] == "kontrolle" and not e.get("basis"))
    return {
        "paare": je_paar,
        "betroffen": dict(betroffen),
        "kontrolle_leer": kontrolle_leer,
        "warnungen": (
            [f"Kontrollpaar ohne Inhalt: {k} — das Muster haengt nicht am Record, "
             "sondern am Zeitpunkt oder am Gateway-Zustand" for k in kontrolle_leer]
        ),
        "empfehlungen": [EMPFEHLUNG[u] for u, _ in betroffen.most_common()],
    }


def plane(betroffen: list[tuple[str, str]], mit_inhalt: list[tuple[str, str]],
          n_betroffen: int, n_kontrolle: int) -> list[dict]:
    """Je Paar: Gruppe, Prompt, Laengen und die vier Payloads."""
    lauf41 = lade_lauf41()
    records = {rec["record_id"]: rec for rec in lauf41.lade_records()}
    spec = dict(R.MODELS[MODELL])
    plan = []
    for gruppe, paare, anzahl in (("betroffen", betroffen, n_betroffen),
                                  ("kontrolle", mit_inhalt, n_kontrolle)):
        auswahl = verteilte_kontrolle(paare, anzahl) if gruppe == "kontrolle" else verteile_je_arm(paare, anzahl)
        for record_id, arm in auswahl:
            rec = records.get(record_id)
            if rec is None:
                continue
            text = lauf41.text_von(rec)
            prompt = lauf41.prompt_fuer(rec, text, arm)
            plan.append({
                "kennung": f"{record_id}|{arm}",
                "gruppe": gruppe,
                "text_zeichen": len(text),
                "prompt_zeichen": len(prompt),
                "payloads": {v: payload_fuer(prompt, v, spec) for v in VARIANTEN},
            })
    return plan


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--trocken", action="store_true", help="nur Plan und Promptlaengen, kein Netz")
    parser.add_argument("--n-betroffen", type=int, default=8)
    parser.add_argument("--n-kontrolle", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=300.0)
    parser.add_argument("--pause", type=float, default=1.0,
                        help="Sekunden zwischen zwei Aufrufen")
    args = parser.parse_args()

    betroffen, mit_inhalt = lade_paare(LAUF / "antworten.jsonl")
    if not betroffen:
        print(f"FEHLER: keine leeren Antworten in {LAUF / 'antworten.jsonl'}", flush=True)
        return 3
    print(f"{len(betroffen)} betroffene Paare, {len(mit_inhalt)} mit Inhalt", flush=True)

    plan = plane(betroffen, mit_inhalt, args.n_betroffen, args.n_kontrolle)
    aufrufe = sum(len(p["payloads"]) for p in plan)
    print(f"{len(plan)} Paare x {len(VARIANTEN)} Varianten = {aufrufe} Aufrufe", flush=True)
    for p in plan:
        print(f"  {p['kennung']:<34} {p['gruppe']:<10} prompt {p['prompt_zeichen']:>6} Zeichen, "
              f"Text {p['text_zeichen']:>6}", flush=True)
    if args.trocken:
        print("TROCKENLAUF: keine Anfrage gesendet", flush=True)
        return 0

    from research_agent.config import get_config  # noqa: E402 - erst beim echten Lauf laden

    konfig = get_config()
    key, base = konfig.tudagpt_api_key, konfig.tudagpt_api_base
    if not key:
        print("FEHLER: kein API-Schluessel in der Konfiguration", flush=True)
        return 3

    AUS.mkdir(parents=True, exist_ok=True)
    messungen: list[dict] = []
    for p in plan:
        for variante in VARIANTEN:
            ergebnis = sende(p["payloads"][variante], key, base, timeout=args.timeout)
            schreibe_roh(p["kennung"], variante, p["payloads"][variante], ergebnis)
            zeile = {
                "kennung": p["kennung"],
                "gruppe": p["gruppe"],
                "variante": variante,
                "inhalt": bool(ergebnis["content_zeichen"]),
                "http_status": ergebnis["http_status"],
                "content_zeichen": ergebnis["content_zeichen"],
                "elapsed_s": ergebnis["elapsed_s"],
                "finish_reason": ergebnis["finish_reason"],
                "request_id": ergebnis["request_id"],
                "message_felder": ergebnis["message_felder"],
                "prompt_zeichen": p["prompt_zeichen"],
            }
            messungen.append(zeile)
            with (AUS / "probe.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(zeile, ensure_ascii=False) + "\n")
            print(f"  {p['kennung']:<34} {variante:<7} HTTP {zeile['http_status']:<4} "
                  f"Inhalt {zeile['content_zeichen']:>6} Zeichen  {zeile['elapsed_s']:>6.2f} s  "
                  f"{zeile['finish_reason']}", flush=True)
            if args.pause > 0:
                time.sleep(args.pause)

    befund = deute(messungen)
    (AUS / "probe_bericht.json").write_text(
        json.dumps(befund, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(f"BEFUND betroffen: {befund['betroffen']}", flush=True)
    for w in befund["warnungen"]:
        print(f"  WARNUNG: {w}", flush=True)
    for e in befund["empfehlungen"]:
        print(f"  -> {e}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
