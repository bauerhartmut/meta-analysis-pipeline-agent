"""Demo-Schritt: die Vorschlaege der UI-Demo als Zeilen anlegen und freigeben.

Das ist der menschliche Teil der Demo - hier spielt das Skript den Reviewer:
es nimmt fuenf Vorschlaege an, legt sie ueber `/api/zeile` als Zeilen an
(dort wird der Beleg zeichengleich gegen den Volltext geprueft) und gibt sie
als `human_edited` frei. Nur was die API akzeptiert, landet im Pool.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

BASIS = "http://127.0.0.1:8765"
# Nur Zeilen, deren Zitat die Ereignisse des Review-Outcomes nennt:
# PMC12922267 druckt "No Delirium", PMC12495960 "emergence delirium",
# PMC13777149 eine Zeile aus einer Metaanalyse - alle drei bleiben liegen.
ANNEHMEN = ("PMC13641108", "PMC13450604", "PMC13496124", "PMC13439613",
            "PMC12574253")


def _post(pfad: str, koerper: dict) -> tuple:
    daten = json.dumps(koerper).encode("utf-8")
    anfrage = urllib.request.Request(
        BASIS + pfad, data=daten, method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=30) as antwort:
            return antwort.status, json.loads(antwort.read().decode("utf-8"))
    except urllib.error.HTTPError as fehler:
        return fehler.code, json.loads(fehler.read().decode("utf-8"))


def _get(pfad: str):
    with urllib.request.urlopen(BASIS + pfad, timeout=60) as antwort:
        return json.loads(antwort.read().decode("utf-8"))


def main() -> int:
    review = json.loads(open(
        "data/meta_nachbau/ui_demo_20261210/berichte/review.json",
        encoding="utf-8").read())
    pico = review.get("pico") or {}
    fertig = 0
    for eintrag in review.get("abstinenz") or []:
        v = eintrag.get("vorschlag")
        if not v or eintrag.get("pmcid") not in ANNEHMEN:
            continue
        koerper = {
            "source_id": eintrag["source_id"], "text_id": eintrag["text_id"],
            "pmcid": eintrag.get("pmcid") or eintrag["source_id"],
            "titel": eintrag.get("titel") or "",
            "outcome": pico.get("outcome") or "",
            "comparison": pico.get("comparison") or "",
            "events": v["e1"], "n_treatment": v["n1"],
            "events_control": v["e2"], "n_control": v["n2"],
            "quote": v["quote"],
        }
        status, ergebnis = _post("/api/zeile", koerper)
        print(eintrag["pmcid"], "zeile", status, ergebnis.get("row_id"),
              ergebnis.get("fehler") or "")
        if status != 200 or not ergebnis.get("row_id"):
            continue
        status, antwort = _post("/api/entscheidung", {
            "row_id": ergebnis["row_id"], "entscheidung": "human_edited",
            "events": v["e1"], "n_treatment": v["n1"],
            "events_control": v["e2"], "n_control": v["n2"],
            "quote": v["quote"]})
        print("   entscheidung", status, antwort.get("status") or
              antwort.get("fehler") or "")
        if status == 200:
            fertig += 1
    print("freigegeben:", fertig)
    vorschau = _get("/api/preview")
    print("Vorschau: k =", vorschau.get("k"), "|", vorschau.get("hinweis", ""))
    return 0 if fertig else 1


if __name__ == "__main__":
    raise SystemExit(main())
