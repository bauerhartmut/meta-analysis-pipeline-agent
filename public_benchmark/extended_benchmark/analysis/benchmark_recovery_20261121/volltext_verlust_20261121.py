"""Warum der Volltextlauf auf bereits bearbeiteten Records Zellen verliert.

Ausgangspunkt ist die Zerlegung aus ``zwischenstand_20261121.py``: auf den
Records, die **beide** Laeufe beantworten, fehlen dem Volltextlauf rund 50 TP
bei praktisch gleicher Precision. Dieses Skript sieht sich genau diese Zellen
an, statt eine Ursache zu vermuten.

Je verlorener Goldzelle (Baseline richtig, Volltextlauf nicht) wird
klassifiziert:

* ``keine_zelle``          - keine Vorhersagezelle zum Feld
* ``anderer_arm``          - Feld vorhanden, aber unter dem anderen Arm
* ``wert_abweichend``      - Feld und Arm stimmen, die Zahl nicht
* ``mehrfach``             - mehrere Vorhersagezellen zum Feld, keine trifft

Zusaetzlich wird fuer jede verlorene Zelle geprueft, ob der Goldwert im
Volltext-Markdown ueberhaupt vorkommt (und in welcher Sektion). Damit trennt
sich "Modell liest die falsche Stelle" von "der Wert steht gar nicht im
Volltext". Die Sichtung ist eine Zeichenkettenpruefung und damit eine
Untergrenze: ein anders formatierter Wert gilt als nicht gefunden.

Aufruf:
    ../../.venv/bin/python volltext_verlust_20261121.py
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from metriken_20261121 import TOLERANZ, gold_zellen, schluessel, vorhersage_zellen, zahl

HIER = Path(__file__).resolve().parent
BASIS = HIER.parents[2]
LAUF = HIER.parents[1] / "runs" / "glm_volltext699_20261121"
BASELINE = HIER.parents[1] / "runs" / "glm_auswertung_20261117"
RECORDS = HIER.parents[1] / "records" / "yun699_volltext.jsonl"
AUSGABE = HIER / "volltext_verlust_20261121.json"

ABSCHNITT = re.compile(r"^#{1,6}\s+(.*)$", re.MULTILINE)


def lade(pfad: Path) -> list[dict]:
    return [json.loads(z) for z in pfad.read_text(encoding="utf-8").splitlines() if z.strip()]


def index(zeilen: list[dict]) -> dict[str, dict]:
    return {str(z["record_id"]): z for z in zeilen}


def treffer(vor: list[tuple[tuple[str, ...], float]], key: tuple[str, ...], soll: float) -> int | None:
    for i, (vor_key, wert) in enumerate(vor):
        if vor_key == key and abs(wert - soll) <= TOLERANZ:
            return i
    return None


def vorbereiten(zeile: dict | None) -> list[tuple[tuple[str, ...], float]]:
    aus = []
    for zelle in vorhersage_zellen(zeile):
        wert = zahl(zelle.get("value"))
        if wert is None:
            continue
        aus.append((schluessel(zelle, "feld_arm"), wert))
    return aus


def zahl_muster(wert: float) -> re.Pattern[str]:
    """Sucht die Zahl so, wie sie in Text steht (Punkt oder Komma)."""
    text = f"{wert:g}"
    varianten = {text, text.replace(".", ",")}
    if wert == int(wert):
        varianten.add(f"{int(wert)}")
    innen = "|".join(re.escape(v) for v in sorted(varianten, key=len, reverse=True))
    return re.compile(rf"(?<![\d.,])(?:{innen})(?![\d])")


def fundstelle(text: str, wert: float) -> dict | None:
    treffer_m = zahl_muster(wert).search(text)
    if not treffer_m:
        return None
    kopf = text[: treffer_m.start()]
    abschnitte = ABSCHNITT.findall(kopf)
    return {
        "abschnitt": abschnitte[-1].strip() if abschnitte else "",
        "position": treffer_m.start(),
        "im_gekuerzten_text": treffer_m.start() < 45000,
    }


def klassifiziere(record: dict, neu: dict, alt: dict, volltext: str) -> list[dict]:
    rid = str(record["record_id"])
    gold = [z for z in gold_zellen(record) if zahl(z.get("value")) is not None]
    vor_neu = vorbereiten(neu[rid])
    vor_alt = vorbereiten(alt.get(rid))
    frei_alt = [False] * len(vor_alt)
    frei_neu = [False] * len(vor_neu)
    befunde = []
    for zelle in gold:
        soll = zahl(zelle["value"])
        key = schluessel(zelle, "feld_arm")
        i_alt = None
        for i, (k, wert) in enumerate(vor_alt):
            if not frei_alt[i] and k == key and abs(wert - soll) <= TOLERANZ:
                i_alt = i
                break
        if i_alt is None:
            continue
        frei_alt[i_alt] = True
        i_neu = treffer(vor_neu, key, soll)
        if i_neu is not None:
            frei_neu[i_neu] = True
            continue  # nicht verloren

        gleiches_feld = [(k, wert) for k, wert in vor_neu if k[0] == key[0]]
        if not gleiches_feld:
            art = "keine_zelle"
        elif any(k == key for k, _ in gleiches_feld):
            art = "wert_abweichend" if len(gleiches_feld) == 1 else "mehrfach"
        else:
            art = "anderer_arm"

        goldwerte = [zahl(z["value"]) for z in gold]
        neuwerte = [wert for k, wert in gleiches_feld]
        befunde.append(
            {
                "record_id": rid,
                "feld": key[0],
                "arm": key[1],
                "gold": soll,
                "baseline_wert": vor_alt[i_alt][1],
                "volltext_werte": neuwerte,
                "art": art,
                "wert_in_anderer_goldzelle": any(
                    abs(w - soll) > TOLERANZ and any(abs(w - g) <= TOLERANZ for g in goldwerte)
                    for w in neuwerte
                ),
                "gold_im_volltext": fundstelle(volltext, soll),
                "vorhersage_im_volltext": [fundstelle(volltext, w) for w in neuwerte],
            }
        )
    return befunde


def kennzahlen(zeilen: dict[str, dict], records: list[dict]) -> dict:
    zellen = 0
    mit_zeitpunkt = 0
    tokens = 0
    zeichen = 0
    n = 0
    for record in records:
        rid = str(record["record_id"])
        z = zeilen.get(rid)
        if not z:
            continue
        n += 1
        zs = vorhersage_zellen(z)
        zellen += len(zs)
        mit_zeitpunkt += sum(1 for c in zs if str(c.get("timepoint") or "").strip())
        tokens += (z.get("completion_tokens") or 0) + (z.get("repair_tokens") or 0)
        zeichen += z.get("content_chars") or 0
    return {
        "records": n,
        "zellen": zellen,
        "zellen_je_record": round(zellen / n, 2) if n else None,
        "anteil_mit_zeitpunkt": round(mit_zeitpunkt / zellen, 3) if zellen else None,
        "tokens_je_record": round(tokens / n, 1) if n else None,
        "zeichen_je_record": round(zeichen / n, 1) if n else None,
    }


def main() -> None:
    records = lade(RECORDS)
    neu = index(lade(LAUF / "predictions.jsonl"))
    alt = index(lade(BASELINE / "predictions.jsonl"))

    beide = [
        r
        for r in records
        if str(r["record_id"]) in neu
        and vorhersage_zellen(neu[str(r["record_id"])])
        and vorhersage_zellen(alt.get(str(r["record_id"])))
    ]

    befunde: list[dict] = []
    for record in beide:
        pfad = BASIS / str(record["document"]["path"])
        volltext = pfad.read_text(encoding="utf-8") if pfad.exists() else ""
        befunde.extend(klassifiziere(record, neu, alt, volltext))

    arten = Counter(b["art"] for b in befunde)
    im_volltext = Counter(
        "gefunden" if b["gold_im_volltext"] else "nicht_gefunden" for b in befunde
    )
    abschnitte = Counter(
        b["gold_im_volltext"]["abschnitt"] or "(ohne Abschnitt)"
        for b in befunde
        if b["gold_im_volltext"]
    )
    hinter_kappung = sum(
        1 for b in befunde if b["gold_im_volltext"] and not b["gold_im_volltext"]["im_gekuerzten_text"]
    )

    bericht = {
        "lauf": "glm_volltext699_20261121",
        "records_beide_antworten": len(beide),
        "verlorene_zellen": len(befunde),
        "arten": dict(arten),
        "goldwert_im_volltext": dict(im_volltext),
        "goldwert_hinter_45000_zeichen": hinter_kappung,
        "abschnitte_der_gefundenen_werte": dict(abschnitte.most_common(12)),
        "wert_aus_anderer_goldzelle": sum(1 for b in befunde if b["wert_in_anderer_goldzelle"]),
        "vorhersagewert_im_volltext": sum(
            1 for b in befunde if any(f for f in b["vorhersage_im_volltext"])
        ),
        "zellprofil": {
            "volltext": kennzahlen(neu, beide),
            "baseline": kennzahlen(alt, beide),
        },
        "beispiele": befunde[:12],
    }
    AUSGABE.write_text(json.dumps(bericht, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Records mit Antwort in beiden Laeufen: {len(beide)}")
    print(f"verlorene Goldzellen: {len(befunde)}")
    print(f"Arten: {dict(arten)}")
    print(f"Goldwert im Volltext: {dict(im_volltext)}; davon hinter 45.000 Zeichen: {hinter_kappung}")
    print(f"Sektionen: {dict(abschnitte.most_common(8))}")
    print(f"verlierer-Wert ist eine andere Goldzahl desselben Records: {bericht['wert_aus_anderer_goldzelle']}")
    print(f"Vorhersagewert steht irgendwo im Volltext: {bericht['vorhersagewert_im_volltext']}")
    print(f"Zellprofil Volltext: {bericht['zellprofil']['volltext']}")
    print(f"Zellprofil Baseline: {bericht['zellprofil']['baseline']}")
    print("\nBeispiele:")
    for b in befunde[:8]:
        print(
            f"  {b['record_id']} {b['feld']}/{b['arm']}: gold {b['gold']} "
            f"(Baseline {b['baseline_wert']}) -> {b['volltext_werte']} [{b['art']}] "
            f"Gold im Text: {b['gold_im_volltext']}"
        )
    print(f"\ngespeichert: {AUSGABE}")


if __name__ == "__main__":
    main()
