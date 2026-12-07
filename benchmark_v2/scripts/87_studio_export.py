"""Schritt 87: Extraktions-Studio als eine einzelne, offlinefaehige HTML-Datei.

Das Studio aus `82` holt Liste und Szenen ueber HTTP aus dem lokalen Server.
Dieser Export bettet beides als JSON in dieselbe Seite ein: Play-Modus,
Textmarkierung, Pipeline-Schritte und der Umschalter Extraktion <-> Beweis
bleiben unveraendert, es wird nur nicht mehr gefetcht. Ergebnis ist **eine**
Datei, die ohne Server, ohne Netz und ohne Schluessel laeuft
(`benchmark_v2/demo/extraktions_studio_demo.html`).

Kuratiert werden rund 40 Szenen aus zwei echten Laeufen:

- **88er-Kern** (`run_yun_clean`, eingefrorene Pipeline, 0,9548 F1): 38 Records,
  nach Route (JATS/PDF) und Outcome-Typ geschichtet, je Schicht abwechselnd
  richtig und falsch beantwortet.
- **Yun-662** (`run_yun662_volltext_variante`): die beiden markanten Beispiele
  `yun2024:3` und `yun2024:44`.

Jede Szene traegt ihren echten Prompt-Hash; der Export prueft, dass er sich aus
dem Quellcode neu bauen laesst. Kein Modellaufruf, kein Netz.

Aufruf: `.venv/bin/python benchmark_v2/scripts/87_studio_export.py`
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(SCRIPTS))

AUS = ROOT / "audits" / "goldluecken_20261205"
ZIEL = ROOT / "demo" / "extraktions_studio_demo.html"

K88_SET = AUS / "yun_benchmark_clean_set.json"
K88_AUSWERTUNG = AUS / "yun_benchmark_auswertung.json"
K88_LAUF = ROOT / "experiments" / "v8" / "run_yun_clean"
K88_RECORDS = ROOT / "experiments" / "v8" / "records_95.jsonl"

YUN_IDS = ("yun2024:3", "yun2024:44")
K88_ANZAHL = 38


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


S81 = _modul("demo81", "81_demo_szenen.py")
S82 = _modul("studio82", "82_demo_webui.py")
S66 = _modul("yun66", "66_yun_lauf.py")
P = S66.P


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def im_text(text: str, wert) -> bool:
    return bool(text) and bool(S81.S71.treffer(text, f"{float(wert):g}"))


class Kern88:
    """Derselbe Szenenvertrag wie `81.Umgebung`, aber fuer den 88er-Lauf."""

    def __init__(self) -> None:
        self.manifest = json.loads(K88_SET.read_text(encoding="utf-8"))
        self.config = json.loads((K88_LAUF / "run_config.json").read_text(encoding="utf-8"))
        self.records = {r["record_id"]: r for r in lade(K88_RECORDS)}
        self.antworten = {z["record_id"]: z for z in lade(K88_LAUF / "antworten.jsonl")}
        self.hashes = {z["record_id"]: z["sha"]
                       for z in lade(K88_LAUF / "prompt_hashes.jsonl")}
        self.reihenfolge = [z["record_id"] for z in self.manifest["records"]]
        self._xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
        self._alle = S66.JT.alle_tabellen()
        self.tabellen: dict[str, list[dict]] = {}
        self._texte: dict[str, str] = {}
        self._eingaben: dict[str, dict] = {}
        self._eintraege: dict[str, dict] = {}

    def _rec(self, rid: str) -> dict:
        rec = dict(self.records[rid])
        rec.setdefault("context", {})
        rec["provenance"] = dict(rec.get("provenance") or {},
                                 study_id=rec.get("provenance", {}).get("study_id")
                                 or rid.split(":")[-1])
        return rec

    def text(self, rid: str) -> str:
        if rid not in self._texte:
            self._texte[rid] = S66.AB.text_von(self._rec(rid), self._texte)
        return self._texte[rid]

    def _pmcid(self, rid: str) -> str:
        return str((self._rec(rid).get("document") or {}).get("id") or "")

    def material(self, rid: str) -> str:
        text = self.text(rid)
        tabs = self.tabellen.get(self._pmcid(rid), [])
        return text + ("\n\n" + "\n\n".join(S66.JT.als_text(t) for t in tabs) if tabs else "")

    def prompt(self, rid: str) -> tuple[str, dict]:
        route = S66.route(self._rec(rid), self._xml)
        pmcid = self._pmcid(rid)
        tabs = self._alle.get(pmcid, []) if route == "jats_xml" else []
        prompt, eingabe = S66.prompt_fuer(self._rec(rid), route, {pmcid: tabs}, self._texte)
        return prompt, eingabe

    def eintrag(self, rid: str) -> dict:
        if rid in self._eintraege:
            return self._eintraege[rid]
        rec = self._rec(rid)
        route = S66.route(rec, self._xml)
        text = self.text(rid)
        pmcid = self._pmcid(rid)
        tabs = (self._alle.get(pmcid, []) if route == "jats_xml"
                else P.tabellen_aus_text(text))
        self.tabellen[pmcid] = tabs
        prompt, eingabe = self.prompt(rid)
        gold = [float(c["value"]) for c in ((rec.get("gold") or {}).get("cells") or [])]
        eintrag = {
            "record_id": rid, "route": route, "pmcid": pmcid,
            "gold_zellen": len(gold),
            "gold_input": sum(1 for v in gold if im_text(eingabe["text"], v)),
            "gold_material": sum(1 for v in gold if im_text(self.material(rid), v)),
            "tabellen_ids": eingabe.get("tabellen_ids") or [t["index"] for t in tabs],
            "text_zeichen": len(text),
            "eingabe_zeichen": eingabe["zeichen"],
            "prompt_zeichen": len(prompt),
        }
        self._eintraege[rid] = eintrag
        return eintrag

    def szene(self, rid: str) -> dict:
        return S81.szene(self.antworten[rid], self)


def verteile(ids: list[str], info: dict[str, dict], fehler: dict[str, bool],
             anzahl: int) -> list[str]:
    """38 Records nach Route x Outcome-Typ schichten, je Schicht richtig/falsch."""
    schichten: dict[tuple, dict[str, list[str]]] = defaultdict(lambda: {"ja": [], "nein": []})
    for rid in sorted(ids):
        schluessel = (info[rid]["route"],
                      str((info[rid].get("outcome_type") or "unbekannt")))
        schichten[schluessel]["ja" if fehler.get(rid) else "nein"].append(rid)
    warteschlangen = {}
    for schluessel, gruppen in sorted(schichten.items()):
        reihe: list[str] = []
        ja, nein = list(gruppen["ja"]), list(gruppen["nein"])
        while ja or nein:
            if ja:
                reihe.append(ja.pop(0))
            if nein:
                reihe.append(nein.pop(0))
        warteschlangen[schluessel] = reihe
    gewaehlt: list[str] = []
    while len(gewaehlt) < anzahl and any(warteschlangen.values()):
        for schluessel in sorted(warteschlangen):
            if warteschlangen[schluessel] and len(gewaehlt) < anzahl:
                gewaehlt.append(warteschlangen[schluessel].pop(0))
    return gewaehlt


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ZIEL)
    parser.add_argument("--anzahl-kern", type=int, default=K88_ANZAHL)
    args = parser.parse_args()

    kern = Kern88()
    auswertung = json.loads(K88_AUSWERTUNG.read_text(encoding="utf-8"))
    fehler_ids = ({f["record_id"] for f in auswertung["fehler"]["fn"]}
                  | {f["record_id"] for f in auswertung["fehler"]["fp"]})
    info = {}
    for z in kern.manifest["records"]:
        rec = kern.records[z["record_id"]]
        info[z["record_id"]] = {
            "route": z["route"],
            "outcome_type": str((rec.get("context") or {}).get("outcome_type") or "unbekannt"),
        }
    kern_ids = verteile(kern.reihenfolge, info, {rid: rid in fehler_ids for rid in info},
                        args.anzahl_kern)

    kern73 = kern73_ids(kern)
    szenen: dict[str, dict] = {}
    reihenfolge: list[str] = []
    yun = S81.Umgebung()
    yun_antworten = S81.aktuelle_antworten()
    for rid in yun_ids():
        daten = S81.szene(yun_antworten[rid], yun)
        daten["id"] = f"demo:{rid}"
        daten["quelle"] = "yun"
        daten["quelle_label"] = "662er-Volltextlauf"
        key = f"demo:{rid}"
        daten["key"] = key
        szenen[key] = daten
        reihenfolge.append(key)
    for rid in kern_ids:
        daten = kern.szene(rid)
        daten["id"] = f"kern:{rid}"
        daten["quelle"] = "kern"
        daten["quelle_label"] = ("88er-Kern · adjudiziert" if rid in kern73
                                 else "88er-Kern")
        key = f"kern:{rid}"
        daten["key"] = key
        szenen[key] = daten
        reihenfolge.append(key)

    if len(reihenfolge) != len(set(reihenfolge)):
        print("ABBRUCH: doppelte Szenen", flush=True)
        return 2
    verifiziert = sum(1 for s in szenen.values() if s["prompt"].get("verifiziert"))
    mit_zellen = sum(1 for s in szenen.values() if s["zellen"])
    quotes = sum(s["bilanz"]["quotes_gefunden"] for s in szenen.values())
    quotes_gesamt = sum(s["bilanz"]["quotes_gesamt"] for s in szenen.values())
    treffer = sum(s["beweis"]["bilanz"]["tp"] for s in szenen.values())
    gold = sum(s["beweis"]["bilanz"]["gold"] for s in szenen.values())

    liste = {
        "stand": "2026-12-07",
        "offline": True,
        "lauf": {
            "modell": kern.config.get("modell_id") or kern.config.get("modell"),
            "effort": kern.config.get("reasoning_effort"),
            "gesamt": len(reihenfolge), "beantwortet": len(reihenfolge),
            "ordner": f"{len(kern_ids)} Kern + {len(yun_ids())} Yun, offline",
            "kennzahlen": kennzahlen(kern73),
        },
        "szenen": [],
        "dateien": [],
    }
    for key in reihenfolge:
        s = szenen[key]
        liste["szenen"].append({
            "key": key, "quelle": s["quelle"],
            "quelle_label": s.get("quelle_label"),
            "record_id": s["record_id"],
            "pmcid": s["studie"]["pmcid"], "route": s["route"],
            "outcome": s["kontext"]["outcome"], "outcome_type": s["kontext"]["outcome_type"],
            "intervention": s["kontext"]["intervention"],
            "gold_zellen": s["studie"]["gold_zellen"],
            "dauer_s": s["antwort"].get("dauer_s"),
            "tokens": s["antwort"].get("completion_tokens"),
            "finish_reason": s["antwort"].get("finish_reason"),
        })

    daten = json.dumps({"liste": liste, "szenen": szenen},
                       ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    seite = S82.SEITE.replace(
        "</div>\n<script>\nconst zustand",
        "</div>\n<script id=\"studio-daten\" type=\"application/json\">" + daten +
        "</script>\n<script>window.STUDIO_DATEN = JSON.parse("
        "document.getElementById(\"studio-daten\").textContent);</script>\n"
        "<script>\nconst zustand", 1)
    if "studio-daten" not in seite:
        print("ABBRUCH: Einbettungspunkt in 82_demo_webui.SEITE nicht gefunden", flush=True)
        return 2
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(seite, encoding="utf-8", newline="\n")

    schichten = Counter((szenen[k]["route"], szenen[k]["kontext"]["outcome_type"])
                        for k in reihenfolge)
    bericht = {
        "stand": liste["stand"], "datei": str(args.out),
        "bytes": args.out.stat().st_size, "szenen": len(reihenfolge),
        "kern88": len(kern_ids), "yun": len(yun_ids()),
        "prompt_hash_verifiziert": verifiziert,
        "mit_zellen": mit_zellen, "quotes_gefunden": quotes,
        "quotes_gesamt": quotes_gesamt, "gold_getroffen": treffer, "gold": gold,
        "schichten": {f"{r}/{t}": n for (r, t), n in sorted(schichten.items())},
        "sha256": hashlib.sha256(args.out.read_bytes()).hexdigest(),
        "quellen": [str(K88_LAUF.relative_to(REPO)).replace("\\", "/"),
                    "benchmark_v2/experiments/v8/run_yun662_volltext_variante"],
        "modellaufrufe": 0, "netz": False,
    }
    (args.out.parent / "extraktions_studio_demo.bericht.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(reihenfolge)} Szenen | Prompt-Hash verifiziert {verifiziert}/"
          f"{len(reihenfolge)} | mit Zellen {mit_zellen}/{len(reihenfolge)} | "
          f"Zitate im Text {quotes}/{quotes_gesamt} | "
          f"Gold {treffer}/{gold} getroffen", flush=True)
    print(f"Schichten: {dict(sorted(schichten.items()))}", flush=True)
    print(f"Datei: {args.out} ({args.out.stat().st_size / 1_048_576:.2f} MB)", flush=True)
    return 0


def yun_ids() -> list[str]:
    return list(YUN_IDS)


def kennzahlen(kern73: set[str]) -> list[dict]:
    """Publizierte Zahlen aus den Audit-Dateien, nicht aus dem Gedaechtnis."""
    g88 = json.loads(K88_AUSWERTUNG.read_text(encoding="utf-8"))["gesamt"]
    adv = json.loads((AUS / "abschlussbilanz_79.json")
                     .read_text(encoding="utf-8"))["staende"]["adv73"]
    g662 = json.loads((AUS / "yun662_variante_auswertung.json")
                      .read_text(encoding="utf-8"))["stufe1_gesamt"]["gesamt"]

    def f1(wert: float) -> str:
        return f"F1 {wert:.4f}".replace(".", ",")

    return [
        {"label": "88er-Kern (88 Records)",
         "wert": f"{f1(g88['f1'])} · {g88['tp']}/{g88['fp']}/{g88['fn']}"},
        {"label": f"Kern {len(kern73)} adjudiziert",
         "wert": f"{f1(adv['f1'])} · {adv['tp']}/{adv['fp']}/{adv['fn']}"},
        {"label": "662er-Volltext (662 Records)",
         "wert": f"{f1(g662['f1'])} · {g662['tp']}/{g662['fp']}/{g662['fn']}"},
    ]


def kern73_ids(kern: "Kern88") -> set[str]:
    """Die 73 adjudizierten Records: 51 gueltige XML plus 22 PDF."""
    adj = json.loads((AUS / "adjudikation_6_records.json").read_text(encoding="utf-8"))
    paar = json.loads((AUS / "paarweise_kern.json").read_text(encoding="utf-8"))["ids"]
    ids = set(adj.get("valid_kern_records") or [])
    ids |= {rid for rid in paar
            if str((kern.records[rid].get("document") or {}).get("id") or "") not in kern._xml}
    return ids


if __name__ == "__main__":
    raise SystemExit(main())
