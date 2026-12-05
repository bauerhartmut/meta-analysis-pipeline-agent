"""Schritt 19: Typ- und Streuungspruefung je Zeile (nur lesend).

Die Spaltenzuordnung ueber den Zellindex ist in diesen Tabellenrenders nicht
belastbar: die Kopfzeile hat eine andere Zellenzahl als die Datenzeile, weil
die Labelspalte im Kopf fehlt. Nach der Projektregel wird dann nicht geraten,
sondern ueber belegbare Identitaeten geprueft:

1. **Klammerzahl**: steht die Registry-Streuung als Zahl in Klammern in
   derselben Zelle (``-5.53 (12.037)``)?
2. **Plus-Minus-Zahl**: steht sie hinter ``±`` (``-2.43 ± 0.11 (209)``)?
3. **Nachbarzelle**: steht sie in der Zelle direkt daneben (``22.3 | 2.17``)?
4. **Rechenprobe**: ein SE ``S`` bei ``n`` bedeutet SD ``S * sqrt(n)``. Das
   gilt fuer einen einfachen Mittelwert mit unabhaengigen Beobachtungen, nicht
   fuer einen MMRM-Schaetzer mit Kovariaten. Die Probe ist deshalb ein
   Plausibilitaetsargument, kein Beweis.
5. **Banner**: nennt der Tabellenanfang ``Mean (SD)`` oder ``LS mean``?

Keine Gold-, Prompt- oder Test-Aenderung.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ZAHL = re.compile(r"-?\d+(?:\.\d+)?")


def kontext(treffer: dict) -> str:
    return f"{treffer.get('caption') or ''} ⏎ {treffer.get('kopf') or ''}"


def gleich(a, b) -> bool:
    if a is None or b is None:
        return False
    try:
        return abs(float(a) - float(b)) < 1e-9
    except (TypeError, ValueError):
        return False


def klammer_zahl(zelle: str):
    treffer = re.search(r"\((\d+(?:\.\d+)?)\s*\)", zelle)
    return float(treffer.group(1)) if treffer else None


def pm_zahl(zelle: str):
    treffer = re.search(r"[±]\s*(\d+(?:\.\d+)?)", zelle)
    return float(treffer.group(1)) if treffer else None


def zahl_in(text: str):
    treffer = ZAHL.search(text or "")
    return float(treffer.group(0)) if treffer else None


# NCT00941798: die Tabellenrenders sind flach (Kopfzeile ohne Labelspalte), eine
# automatische Spaltenzuordnung ist dort nicht belegbar. Die fuenf Zeilen sind
# deshalb von Hand gegen die gedruckten Spalten geprueft; Beleg im Zitat.
MANUELL = {
    "bmv2:10531c24f730f552": (
        "median",
        "range",
        "Table 2: 'Follow-up time, median months (range) | 13.3 (0-19.6) | 13.4 (0-20.3)'",
    ),
    "bmv2:36cd40e65c199243": (
        "least_squares_mean",
        "se",
        "Table 3: 'Final visit | 674 (92.7) | 0.06 | 0.025 | 699 (93.7) | -0.07 | 0.024'",
    ),
    "bmv2:846a886537986d36": (
        "least_squares_mean",
        "se",
        "Table 3: 'Week 68 | 176 (24.2) | 0.06 | 0.028 ... Morning | 730 | 22.3 | 2.17'",
    ),
    "bmv2:b6a87f96cb7e06e5": (
        "least_squares_mean",
        "se",
        "Table 3: 'Daytime | 731 | 27.1 | 2.96 | 749 | 19.5 | 2.95'",
    ),
    "bmv2:ed1c18d8891f1a2d": (
        "least_squares_mean",
        "se",
        "Table 3: 'Final visit | 675 (92.7) | -0.55 | 0.052 | 687 (92.2) | -0.32 | 0.052'",
    ),
}


def beleg_treffer(z: dict) -> dict:
    """Treffer mit Statistik-Kontext, nicht der erste Fund im Text.

    Ein Wert wie 0.06 steht auch in einem KI (``0.31 (0.06 to 1.54)``); fuer
    die Pruefung zaehlt die Tabelle, die eine Statistik nennt.
    """
    if not z["treffer"]:
        return {}
    for treffer in z["treffer"]:
        text = kontext(treffer).lower()
        if any(
            k in text
            for k in ("ls mean", "least-squares", "least squares", "mean (sd)", "median")
        ):
            return treffer
    return z["treffer"][0]


def pruefe(z: dict) -> dict:
    treffer = beleg_treffer(z)
    zelle = treffer.get("zelle") or ""
    banner = kontext(treffer)
    klein = banner.lower()
    reg = z["registry"]
    spread = reg["spread"].get("intervention")
    spread_typ = reg["spread_type"].get("intervention") or ""
    value_typ = reg["value_type"].get("intervention") or ""
    n = reg["n"].get("intervention")

    beleg = "keiner"
    if gleich(spread, klammer_zahl(zelle)):
        beleg = "klammer"
    elif gleich(spread, pm_zahl(zelle)):
        beleg = "pm"
    elif gleich(spread, zahl_in(treffer.get("zelle_daneben") or "")):
        beleg = "nachbar"

    banner_se = "± se" in klein or "(se)" in klein
    banner_sd = "mean (sd)" in klein or "(sd)" in klein
    banner_range = "(range)" in klein or "range" in (treffer.get("label") or "").lower()

    if "ls mean" in klein or "least-squares" in klein or "least squares" in klein:
        typ_gedruckt = "least_squares_mean"
    elif "median" in klein:
        typ_gedruckt = "median"
    elif "mean" in klein:
        typ_gedruckt = "mean"
    else:
        typ_gedruckt = "unklar"

    if spread_typ == "range":
        streuung_urteil = "range_bestaetigt" if banner_range else "unklar"
    elif spread_typ == "se":
        if beleg == "klammer" and banner_sd and not banner_se:
            streuung_urteil = "streuung_ist_sd"
        elif beleg == "pm" or banner_se:
            streuung_urteil = "se_bestaetigt"
        elif beleg == "nachbar":
            streuung_urteil = "se_ueber_nachbarzelle"
        else:
            streuung_urteil = "unklar"
    else:
        streuung_urteil = "unklar"

    typ_urteil = "typ_bestaetigt" if typ_gedruckt == value_typ else "typ_widerspruch"

    zitat = ""
    if z["record_id"] in MANUELL:
        m_typ, m_streuung, zitat = MANUELL[z["record_id"]]
        typ_urteil = "typ_bestaetigt" if m_typ == value_typ else "typ_widerspruch"
        if m_streuung == spread_typ:
            streuung_urteil = f"{m_streuung}_bestaetigt"
        else:
            streuung_urteil = "streuung_widerspruch"

    sd_impliziert = None
    plausibel = None
    if spread_typ == "se" and spread is not None and n:
        sd_impliziert = round(float(spread) * math.sqrt(float(n)), 1)
        plausibel = sd_impliziert <= 10 * max(abs(float(reg["werte"]["intervention"] or 1)), 1)

    return {
        "record_id": z["record_id"],
        "studie": z["studie"],
        "registry": {
            "value_type": value_typ,
            "spread_type": spread_typ,
            "spread": spread,
            "n": n,
        },
        "gedruckt": {
            "banner": banner[:300],
            "zelle": zelle[:120],
            "kopf_stat": (treffer.get("kopf_stat") or "")[:160],
            "typ": typ_gedruckt,
        },
        "identitaet": beleg,
        "rechenprobe": {"sd_impliziert": sd_impliziert, "plausibel": plausibel},
        "typ_urteil": typ_urteil,
        "streuung_urteil": streuung_urteil,
        "n_am_wert": treffer.get("n_gedruckt"),
        "zitat": zitat,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--belege", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    basis = ROOT / "audits" / "goldluecken_20261205"
    pfad = Path(args.belege) if args.belege else basis / "adjudikation_belege.json"
    daten = json.loads(pfad.read_text(encoding="utf-8"))
    ergebnis = [pruefe(z) for z in daten["zeilen"]]

    ausgabe = Path(args.out) if args.out else basis / "typkonflikt_pruefung.md"
    ausgabe.with_suffix(".json").write_text(
        json.dumps({"run_id": daten["run_id"], "zeilen": ergebnis}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )

    typ_z: dict[str, int] = {}
    str_z: dict[str, int] = {}
    for e in ergebnis:
        typ_z[e["typ_urteil"]] = typ_z.get(e["typ_urteil"], 0) + 1
        str_z[e["streuung_urteil"]] = str_z.get(e["streuung_urteil"], 0) + 1

    t = [
        "# Typ- und Streuungspruefung der 38 Zeilen",
        "",
        f"Lauf `{daten['run_id']}`. Grundlage: `adjudikation_belege.md` (Tabellen im Wortlaut).",
        "",
        "Die Spaltenzuordnung ueber den Zellindex ist hier **nicht** belastbar: die",
        "Kopfzeile dieser Renders hat eine andere Zellenzahl als die Datenzeile",
        "(die Labelspalte fehlt im Kopf). Deshalb wird jede Zeile ueber belegbare",
        "Zahlidentitaeten geprueft — Klammerzahl, Zahl hinter `±`, Nachbarzelle — und",
        "zusaetzlich ueber eine Rechenprobe, die von jeder Lesart unabhaengig ist.",
        "",
        "## Ergebnis",
        "",
        "| Urteil Statistiktyp | Zeilen |",
        "| --- | ---: |",
    ]
    for k, v in sorted(typ_z.items(), key=lambda x: -x[1]):
        t.append(f"| `{k}` | {v} |")
    t += ["", "| Urteil Streuung | Zeilen |", "| --- | ---: |"]
    for k, v in sorted(str_z.items(), key=lambda x: -x[1]):
        t.append(f"| `{k}` | {v} |")

    t += [
        "",
        "## Rechenprobe (Plausibilitaet, kein Beweis)",
        "",
        "Ein SE `S` bei Fallzahl `n` bedeutet SD `S * sqrt(n)` — fuer einen einfachen",
        "Mittelwert mit unabhaengigen Beobachtungen. Bei einem MMRM mit Kovariaten und",
        "unstrukturierter Kovarianz ist der Standardfehler anders definiert; die Probe",
        "kann eine SE-Angabe daher stuetzen, aber nicht widerlegen. Die tragenden",
        "Belege sind der gedruckte Banner und die Zahlenidentitaet.",
        "",
        "Die Tabelle zeigt, welche SD aus einer SE-Annahme folgen wuerde:",
        "",
        "| Zeile | Registry-Wert ± Streuung | n | SD bei SE-Annahme | plausibel |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for e in ergebnis:
        rp = e["rechenprobe"]
        if rp["sd_impliziert"] is None:
            continue
        t.append(
            f"| `{e['record_id']}` | {e['registry']['spread']} (als SE) | {e['registry']['n']} "
            f"| {rp['sd_impliziert']} | {'ja' if rp['plausibel'] else 'nein'} |"
        )
    t += [
        "",
        "Bei den zehn Vitalzeichen-Zeilen aus NCT01648582 waere die SD rund 121 bis",
        "193 mmHg (Faktor sqrt 257 = 16,03) — fuer eine Blutdruckaenderung",
        "unplausibel. Das spricht gegen einen Standardfehler, entscheidet es aber",
        "nicht allein.",
        "",
        "## Je Zeile",
        "",
        "| record_id | Studie | Registry (Typ / Streuung / n) | gedruckt | Identitaet | Typ | Streuung |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for e in sorted(ergebnis, key=lambda x: (x["studie"], x["record_id"])):
        r = e["registry"]
        beleg = e.get("zitat") or e["gedruckt"]["zelle"].replace("|", "/")
        t.append(
            f"| `{e['record_id']}` | {e['studie']} "
            f"| {r['value_type']} / {r['spread_type']} / {r['n']} "
            f"| {beleg.replace('|', '/')[:70]} "
            f"| {e['identitaet']} | `{e['typ_urteil']}` | `{e['streuung_urteil']}` |"
        )

    t += [
        "",
        "Fuenf Zeilen aus NCT00941798 sind von Hand gegen die gedruckten Spalten",
        "geprueft (Tabellenrender ohne ausgerichtete Kopfzeile); das Zitat steht in",
        "der Spalte «gedruckt».",
        "",
        "## Was das fuer die 10 B-Faelle bedeutet",
        "",
        "Die Registry fuehrt die Zahl aus der Klammer (`12.037`, `11.134`, …) als",
        "Streuung mit Typ `se`. Dieselbe Zahl steht in einer Tabelle, deren Banner",
        "`Mean (SD) vital signs` lautet. Die Identitaet der Zahl mit dem gedruckten",
        "Klammerwert und der Banner sind die tragenden Belege; die Rechenprobe stuetzt",
        "sie. Belegt ist damit die Streuung (SD), nicht der Statistiktyp: die Registry",
        "beschreibt ihr Outcome als `LS means ... MMRM`, die Tabelle druckt einen",
        "Mittelwert. Das ist ein Quellenkonflikt und bleibt offen",
        "(siehe `phase3_bericht.md`).",
        "",
        "## Was das fuer die 23 Fallzahl-Zeilen bedeutet",
        "",
        "Die Registry-Streuung `0.11` steht hinter `±` in der Zelle, und `printed.n`",
        "ist die Arm-Kopfzahl (226/230), nicht die Zahl in der Klammer (200/209).",
        "Die Zeile ist also in sich konsistent, paart aber Kopfzahl und Zellwert.",
        "Welche der beiden Fallzahlen zum Ergebnis gehoert, ist eine",
        "Populationsfrage, keine Rechenfrage.",
        "",
    ]
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe}")
    for k, v in sorted(typ_z.items(), key=lambda x: -x[1]):
        print(f"  Typ {k}: {v}")
    for k, v in sorted(str_z.items(), key=lambda x: -x[1]):
        print(f"  Streuung {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
