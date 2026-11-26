"""V2.2-O, Teil b: Probelauf des Ableitungsmoduls auf der eingefrorenen Liste.

Vorgehen je Zelle:
  1. Tabellen des Dokuments einlesen (Markdown-Pipe-Tabellen; XML als Rueckfall).
  2. Anker: die Zelle, deren Zahl dem vorhandenen Gold-Mittel des gleichen Arms
     entspricht (Rundungstoleranz). Damit ist die Zeile bestimmt. Der Anker ist
     eine Obergrenze: ein echter Lauf muesste die Zeile ueber den Kontext waehlen;
     wie oft das ohne Gold-Anker gelingt, wird getrennt gezaehlt.
  3. Statistik-Label der Spalte (Kopfzeile, "Mean (SE)" / "Mean (SD)" /
     "Mean (95% CI)") bestimmt, welche Groesse die Klammerzahl ist.
  4. `leite_ab` aus extended_benchmark.derive rechnet; n kommt aus der Goldzeile
     des Records (dokumentiert als Annahme).
  5. Vergleich mit dem Goldwert im Rundungsintervall.

Ausgabe: v22o_b_berechenbarkeit.json (+ Kurzsummary auf der Konsole).
"""
from __future__ import annotations
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
sys.path.insert(0, str(REPO / "public_benchmark"))

from extended_benchmark.derive import (  # noqa: E402
    Fundstelle, Statistik, Zahl, halbbreite_aus_text, leite_ab,
)

ZAHL = re.compile(r"-?\d+(?:[.,]\d+)?")
PAAR = re.compile(r"(-?\d+(?:[.,]\d+)?)\s*[±(]\s*\(?\s*(-?\d+(?:[.,]\d+)?)")


def f(s: str) -> float:
    return float(s.replace(",", "."))


def zahlen(s: str) -> list[float]:
    return [f(x) for x in ZAHL.findall(s)]


def tabellen_md(text: str) -> list[dict]:
    """Pipe-Tabellen: Kopfzeilen (alle bis zur Trennzeile) + Datenzeilen."""
    zeilen = text.split("\n")
    tabellen, i = [], 0
    while i < len(zeilen):
        if zeilen[i].lstrip().startswith("|"):
            block = []
            while i < len(zeilen) and zeilen[i].lstrip().startswith("|"):
                block.append(zeilen[i])
                i += 1
            zellen = [[c.strip() for c in z.strip().strip("|").split("|")] for z in block]
            trenner = [k for k, cells in enumerate(zellen)
                       if cells and all(re.fullmatch(r":?-{2,}:?", c or "---") for c in cells)]
            if trenner:
                schnitt = trenner[0]
                kopf = zellen[:schnitt]
                daten = [c for c in zellen[schnitt + 1:] if any(x for x in c)]
                if daten:
                    tabellen.append({"kopf": kopf, "zeilen": daten})
        else:
            i += 1
    return tabellen


def weiterleiten(zellen: list[str]) -> list[str]:
    out, letzte = [], ""
    for c in zellen:
        if c.strip():
            letzte = c.strip()
        out.append(letzte)
    return out


def spalten_label(tab: dict, spalte: int, bis_zeile: int = 0) -> str:
    """Statistik-Label einer Spalte: naechste Kopfzeile oberhalb der Datenzeile.

    Tabellen haben oft zwei Kopfzeilen (Merkmal + Statistik) und einen Versatz
    durch die fuehrende Labelspalte; daher werden Versatz 0..2 und die Zeilen
    oberhalb der Datenzeile von unten nach oben geprueft.
    """
    kandidaten = list(reversed(tab["kopf"] + tab["zeilen"][:bis_zeile]))
    for reihe in kandidaten:
        gefuellt = weiterleiten(reihe)
        for versatz in (0, 1, 2):
            j = spalte - versatz
            if 0 <= j < len(gefuellt) and re.search(r"\b(SE|SD|CI)\b", gefuellt[j]):
                return gefuellt[j]
    return ""


def main() -> int:
    liste = json.loads((OUT / "zellen_liste.json").read_text(encoding="utf-8"))
    recs = {r["record_id"]: r for r in (json.loads(z) for z in RECORDS.open(encoding="utf-8"))}

    ergebnisse = []
    for z in liste:
        rec = recs.get(z["record_id"], {})
        gold = {c["field"]: c["value"] for c in rec.get("gold", {}).get("cells", [])}
        arm = z["arm"]
        ziel = z["field"].replace(f"{arm}_", "")
        gold_wert = f(z["gold_value"]) if re.fullmatch(r"-?\d+(?:\.\d+)?", str(z["gold_value"])) else None
        doc_pfad = REPO / rec.get("document", {}).get("path", "")
        text = doc_pfad.read_text(encoding="utf-8") if doc_pfad.exists() else ""
        n_gold = gold.get(f"{arm}_group_size")
        mean_gold = gold.get(f"{arm}_mean")

        eintrag = {
            "record_id": z["record_id"], "split": z["split"], "dokument_id": z["dokument_id"],
            "field": z["field"], "arm": arm, "ziel": ziel, "gold_value": z["gold_value"],
            "n_aus_gold": n_gold, "status": "not_derivable", "formel_id": "",
            "wert": None, "intervall": None, "innerhalb_rundung": None, "begruendung": "",
            "fundstelle": "", "anker_mean_gefunden": False, "label": "",
        }

        if ziel == "standard_deviation":
            if n_gold is None:
                eintrag["begruendung"] = "kein n in der Goldzeile; SE->SD nicht moeglich"
                ergebnisse.append(eintrag)
                continue
            treffer = None
            for tab in tabellen_md(text):
                for zi, zeile in enumerate(tab["zeilen"]):
                    for j, zelle in enumerate(zeile):
                        m = PAAR.search(zelle)
                        if not m or mean_gold is None:
                            continue
                        if abs(f(m.group(1)) - float(mean_gold)) > 0.005:
                            continue
                        label = spalten_label(tab, j, zi)
                        if not re.search(r"\b(SE|SD)\b", label):
                            continue
                        treffer = (zelle, f(m.group(2)), label, j)
                        break
                    if treffer:
                        break
                if treffer:
                    break
            if not treffer:
                eintrag["begruendung"] = "keine Zelle mit Gold-Mittel und SE-Label gefunden"
                ergebnisse.append(eintrag)
                continue
            zelle, se, label, spalte = treffer
            fund = Fundstelle(z["dokument_id"], "markdown_tabelle",
                              f"Spalte {spalte}: {label[:80]}", zelle[:200])
            if re.search(r"\bSD\b", label) and not re.search(r"\bSE\b", label):
                # Die Zelle nennt selbst eine SD: keine Ableitung, nur Rundung.
                eintrag.update(
                    status="sd_woertlich_gerundet", wert=se, intervall=None, formel_id="",
                    begruendung="Spalte ist als SD ausgewiesen",
                    fundstelle=f"{label[:60]} | {zelle[:120]}", anker_mean_gefunden=True,
                    label=label[:120],
                )
                if gold_wert is not None:
                    eintrag["innerhalb_rundung"] = abs(se - gold_wert) <= halbbreite_aus_text(str(se))
                ergebnisse.append(eintrag)
                continue
            stat = Statistik(arm, {
                "se": Zahl(se, fund, halbbreite_aus_text(str(se))),
                "n": Zahl(float(n_gold), fund, 0.5),
            })
            ab = leite_ab("standard_deviation", stat)
            eintrag.update(
                status=ab.status, formel_id=ab.formel_id, wert=ab.wert, intervall=ab.intervall,
                begruendung=ab.begruendung, fundstelle=f"{label[:60]} | {zelle[:120]}",
                anker_mean_gefunden=True, label=label[:120],
            )
            if ab.status == "derived" and gold_wert is not None and ab.intervall:
                eintrag["innerhalb_rundung"] = ab.intervall[0] <= gold_wert <= ab.intervall[1]
            ergebnisse.append(eintrag)
            continue

        if ziel == "group_size":
            muster = re.compile(rf"(?<![\d.]){int(gold_wert) if gold_wert is not None else -1}(?![\d.])")
            im_text = bool(gold_wert is not None and muster.search(text))
            eintrag["status"] = "vorhanden_im_text" if im_text else "not_derivable"
            eintrag["begruendung"] = ("Zahl steht im Text (keine Ableitung noetig)" if im_text
                                      else "kein Total/keine Gruppenzahl auffindbar")
            ergebnisse.append(eintrag)
            continue

        eintrag["begruendung"] = "fuer dieses Feld keine Formel im Register (mean/events nicht abgedeckt)"
        ergebnisse.append(eintrag)

    zaehler = Counter((e["split"], e["ziel"], e["status"]) for e in ergebnisse)
    summary = {
        "zellen": len(ergebnisse),
        "status_gesamt": dict(Counter(e["status"] for e in ergebnisse)),
        "status_je_ziel": {f"{s}/{z}": c for (s, z), c in sorted(
            Counter((e["ziel"], e["status"]) for e in ergebnisse).items())},
        "derived_und_innerhalb": sum(1 for e in ergebnisse if e["innerhalb_rundung"] is True),
        "derived_und_ausserhalb": sum(1 for e in ergebnisse if e["innerhalb_rundung"] is False),
        "derived_ohne_gold": sum(1 for e in ergebnisse if e["status"] == "derived" and e["innerhalb_rundung"] is None),
        "je_split": dict(Counter(e["split"] for e in ergebnisse)),
    }
    (OUT / "v22o_b_berechenbarkeit.json").write_text(
        json.dumps({"summary": summary, "zeilen": ergebnisse}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
