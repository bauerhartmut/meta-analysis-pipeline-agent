"""Schritt 16: Semantische Verifikation der Registry-Typkonflikte (nur lesend).

Grundlage: die Zeilen, deren Goldzellen ausschliesslich Gruppengroessen sind,
weil der Registry-Wert einen anderen Typ als ``mean`` hat (``least_squares_mean``,
``median``). Untersucht werden nur Train und Dev. Die Test-Zeilen sind bereits
durch das Audit 15 beruehrt und werden hier nur als ``audit_exposed`` gefuehrt,
nicht inhaltlich weiter gepruefet.

Je Zeile werden acht Fragen beantwortet, so weit sie sich maschinell belegen
lassen:

1. Registry-Werttyp
2. Wert im Artikel auffindbar
3. Armzuordnung belegt (Armlabel oder Spaltenkopf im Fenster)
4. Outcome und Zeitpunkt im Fenster belegt
5. adjustiert oder unadjustiert (aus dem Werttyp)
6. statistische Groesse (Mittelwert, Median, LSM, SE, SD)
7. Streuungsmass vorhanden und benannt
8. Extraktion ohne Umrechnung moeglich

Klassifikation der Extraktionsklarheit:

- ``A_eindeutig``: Wert, beide Gruppengroessen und der Zeitpunkt stehen im
  selben Fenster, und der Wert stimmt mit dem Registry-Wert ueberein.
- ``B_mehrdeutig``: Wert steht im Text, aber Arm, Zeitpunkt oder Gruppengroesse
  fehlen im Fenster.
- ``C_nicht_belegt``: der Registry-Wert ist im Text nicht auffindbar.

Zusaetzlich wird der Scope getrennt ausgewiesen: LSM und Median sind keine
arithmetischen Mittelwerte und damit ausserhalb der bisherigen Goldregel, die
nur ``value_type == "mean"`` als ``*_mean``-Zelle kennt.
"""

from __future__ import annotations

import argparse
import importlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = (
    ("clean_gold", ROOT / "clean_gold" / "effects.jsonl"),
    ("challenge_set", ROOT / "challenge_set" / "effects.jsonl"),
)
ZAHL = re.compile(r"(?<![\d])-?\d+(?:[.,]\d+)?(?![\d])")
LABELS = {
    "lsm": re.compile(r"\bLS[- ]?means?\b|least[- ]squares", re.I),
    "se": re.compile(r"\bSE\b|standard error", re.I),
    "sd": re.compile(r"\bSD\b|standard deviation", re.I),
    "median": re.compile(r"\bmedian\b", re.I),
}


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def normalisiere(text: str) -> str:
    return text.replace("\u2212", "-").replace("\u2013", "-").replace("\u2012", "-")


def zahlen(roh: str) -> list[float]:
    werte = []
    for treffer in ZAHL.findall(roh):
        try:
            werte.append(float(treffer.replace(",", ".")))
        except ValueError:
            continue
    return werte


def n_muster(arm: dict) -> str:
    gedruckt = str(((arm.get("printed") or {}).get("n")) or "").strip()
    if gedruckt:
        return gedruckt.lstrip("nN= ").strip()
    return f"{int(arm['n'])}" if arm.get("n") is not None else ""


def positionen(muster: str, text: str) -> list[int]:
    if not muster:
        return []
    return [m.start() for m in re.finditer(rf"(?<![\d.]){re.escape(muster)}(?![\d])", text)]


def wert_positionen(wert: float, text: str) -> list[int]:
    stellen: list[int] = []
    for anzahl in range(0, 4):
        muster = f"{wert:.{anzahl}f}"
        if anzahl > 0 and str(float(muster)) != str(float(wert)):
            continue
        stellen += positionen(muster, text)
    return sorted(set(stellen))


def tabellen_label(text: str, position: int) -> str:
    """Caption der Tabelle, in der die Stelle liegt (letzter Marker davor)."""
    davor = text[:position]
    treffer = list(re.finditer(r"\[(Table[^\]]{0,40})\]", davor))
    return treffer[-1].group(0) if treffer else ""


def zeile_um(text: str, position: int) -> str:
    anfang = text.rfind("\n", 0, position)
    ende = text.find("\n", position)
    return text[anfang + 1 : ende if ende != -1 else position + 200].strip()


def pruefe(record: dict, gold: dict, text: str) -> dict:
    exp = gold.get("intervention") or {}
    comp = gold.get("comparator") or {}
    werte = [float(c["value"]) for c in record["gold"]["cells"]]
    ziel = str(record["timepoint"].get("target") or "")

    kandidaten = []  # (Abstand, start, ende, fenster)
    for a in positionen(n_muster(exp), text):
        for b in positionen(n_muster(comp), text):
            if abs(b - a) <= 300:
                unten, oben = min(a, b), max(a, b)
                kandidaten.append((abs(b - a), unten, oben, text[max(0, unten - 250) : oben + 250]))
    kandidaten.sort()

    def beste(mit_wert: bool) -> tuple[str, str, int]:
        for _, unten, _, fenster in kandidaten:
            enthaelt = any(w in zahlen(fenster) for w in werte)
            if not mit_wert or enthaelt:
                return fenster, tabellen_label(text, unten), unten
        return "", "", 0

    fenster, tabelle, position = beste(mit_wert=True)
    wert_da = bool(fenster)
    if not fenster:
        fenster, tabelle, position = beste(mit_wert=False)
    if not fenster:
        # Kein gemeinsames n-Fenster: pruefe nur den Wert selbst.
        stellen = wert_positionen(float(exp.get("value") or 0), text) if exp.get("value") is not None else []
        if stellen:
            position = stellen[0]
            fenster = text[max(0, position - 250) : position + 250]
            tabelle = tabellen_label(text, position)

    # Strenger: steht der Wert in derselben Zeile wie beide Gruppengroessen?
    # Das Fenster von 250 Zeichen kann Nachbarzeilen enthalten und hat in einem
    # Test genau das getan (Wert aus "Morning" statt "Daytime").
    zeile_n = ""
    if kandidaten:
        _, unten, oben, _f = kandidaten[0]
        kandidat_zeile = zeile_um(text, unten)
        if all(m in kandidat_zeile for m in (n_muster(exp), n_muster(comp)) if m):
            zeile_n = kandidat_zeile
    # Die Belegzeile wird ueber den Registry-Wert bestimmt, nicht ueber die
    # Fallzahlen: in NCT01855919 steht der Wert in der MMRM-Zeile, waehrend
    # 230/226 als Baseline-Zahlen in derselben Zeile vorkommen.
    pruef_werte = [
        float(a["value"]) for a in (exp, comp) if a.get("value") is not None
    ] or werte
    gold_n = [m for m in (n_muster(exp), n_muster(comp)) if m]
    wert_zeile = ""
    wert_zeile_mit_n = False
    for wert in pruef_werte:
        for anzahl in range(0, 4):
            muster = f"{wert:.{anzahl}f}"
            if anzahl > 0 and str(float(muster)) != str(float(wert)):
                continue
            for treffer in re.finditer(rf"(?<![\d.]){re.escape(muster)}(?![\d])", text):
                zeile_treffer = zeile_um(text, treffer.start())
                if not wert_zeile:
                    wert_zeile = zeile_treffer
                if all(n in zeile_treffer for n in gold_n):
                    wert_zeile = zeile_treffer
                    wert_zeile_mit_n = True
                    break
            if wert_zeile_mit_n:
                break
        if wert_zeile_mit_n:
            break
    n_am_wert: list[int] = []
    for treffer in re.finditer(r"\(\s*(\d{1,5})\s*\)", wert_zeile):
        n_am_wert.append(int(treffer.group(1)))
    wert_in_n_zeile = wert_zeile_mit_n
    n_passt = (
        set(n_am_wert) <= {int(g) for g in gold_n} if n_am_wert else None
    )
    klein = normalisiere(fenster)
    ziel_tokens = [t for t in re.split(r"[^A-Za-z0-9]+", ziel) if len(t) >= 3]
    zeitpunkt_da = any(t.lower() in klein.lower() for t in ziel_tokens if not t.isdigit()) and bool(ziel_tokens)
    arm_da = any(
        str(a.get("arm_label") or "").strip()
        and str(a.get("arm_label")).strip().lower()[:12] in klein.lower()
        for a in (exp, comp)
    )
    werttypen = sorted({str(a.get("value_type") or "") for a in (exp, comp) if a.get("value_type")})
    streuung = {
        "spread_type_intervention": exp.get("spread_type"),
        "spread_type_comparator": comp.get("spread_type"),
        "spread_intervention": exp.get("spread"),
        "spread_comparator": comp.get("spread"),
    }

    # Klassifikation an der Zeile, nicht am Fenster: ein Wert, der nur in einer
    # Nachbarzeile steht, ist kein Beleg fuer diese Goldzeile.
    if wert_zeile_mit_n and n_passt is not False:
        kategorie = "A_eindeutig"
    elif wert_zeile:
        kategorie = "B_mehrdeutig"
    else:
        kategorie = "C_nicht_belegt"

    return {
        "record_id": record["record_id"],
        "studie": record["provenance"]["study_id"],
        "split": record["document"]["split"],
        "outcome": (record.get("context") or {}).get("outcome", "")[:140],
        "outcome_typ": (record.get("context") or {}).get("outcome_type", ""),
        "zeitpunkt": ziel,
        "werttypen": werttypen,
        "adjustiert": "least_squares_mean" in werttypen,
        "registry_werte": {
            "intervention": exp.get("value"),
            "comparator": comp.get("value"),
            "n_intervention": exp.get("n"),
            "n_comparator": comp.get("n"),
        },
        "streuung": streuung,
        "wert_im_fenster": wert_da,
        "wert_zeile": wert_zeile,
        "wert_in_n_zeile": wert_in_n_zeile,
        "n_am_wert": n_am_wert,
        "n_am_wert_passt": n_passt,
        "n_beide_in_zeile": bool(zeile_n),
        "zeitpunkt_im_fenster": zeitpunkt_da,
        "arm_im_fenster": arm_da,
        "tabelle": tabelle,
        "zeile": zeile_um(text, position) if fenster else "",
        "fenster": re.sub(r"\s+", " ", fenster)[:320],
        "semantik_labels": {k: bool(v.search(klein)) for k, v in LABELS.items()},
        "kategorie": kategorie,
        "ausserhalb_scope": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    run_dir = ROOT / "runs" / args.run_id
    records = read_jsonl(run_dir / "records.jsonl")
    gold_rows: dict[str, dict] = {}
    for _name, pfad in GOLD:
        for row in read_jsonl(pfad):
            gold_rows[row["row_key"]] = row

    texte: dict[str, str] = {}
    geprueft: list[dict] = []
    exposed: list[dict] = []
    for record in records:
        felder = {c["field"] for c in record["gold"]["cells"]}
        if felder - {"intervention_group_size", "comparator_group_size"}:
            continue
        gold = gold_rows.get(record["provenance"]["row_key"], {})
        eintrag = {
            "record_id": record["record_id"],
            "studie": record["provenance"]["study_id"],
            "split": record["document"]["split"],
            "werttypen": sorted(
                {
                    str((gold.get(a) or {}).get("value_type") or "")
                    for a in ("intervention", "comparator")
                    if (gold.get(a) or {}).get("value_type")
                }
            ),
        }
        if record["document"]["split"] == "test":
            eintrag["status"] = "audit_exposed"
            exposed.append(eintrag)
            continue
        pfad = str(record["document"].get("path") or "")
        if pfad and pfad not in texte:
            datei = ROOT.parent / pfad
            texte[pfad] = normalisiere(
                datei.read_text(encoding="utf-8", errors="replace") if datei.exists() else ""
            )
        geprueft.append(pruefe(record, gold, texte.get(pfad, "")))

    kategorien = Counter(z["kategorie"] for z in geprueft)
    typen = Counter(t for z in geprueft for t in z["werttypen"])
    labels = Counter(
        name for z in geprueft for name, da in z["semantik_labels"].items() if da
    )
    ausgabe = Path(args.out) if args.out else ROOT / "audits" / "goldluecken_20261205"
    ausgabe.mkdir(parents=True, exist_ok=True)
    (ausgabe / "semantik_zeilen.json").write_text(
        json.dumps(
            {
                "kategorien": dict(kategorien),
                "werttypen": dict(typen),
                "semantik_labels": dict(labels),
                "audit_exposed": exposed,
                "zeilen": geprueft,
            },
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )

    t = [
        "# Semantische Verifikation der Registry-Typkonflikte",
        "",
        f"Lauf `{args.run_id}`. Geprueft: **{len(geprueft)} Zeilen** aus Train und Dev.",
        f"Nicht weiter gepruefet: {len(exposed)} Test-Zeilen, als `audit_exposed` markiert.",
        "Keine Modellvorhersagen gelesen, kein Gold geaendert.",
        "",
        "> **Warnung:** die Zuordnung A/B/C ist ein Maschinenhinweis und **nicht**",
        "> belastbar. Drei Fehler in der Heuristik wurden nacheinander gefunden und",
        "> behoben (Zeichenfenster statt Zeile, Fallzahl am Wert, Suchwerte waren die",
        "> Goldzellen), und die letzte Fassung kann immer noch einen Abstract-Satz",
        "> statt der Tabellenzeile als Beleg nehmen. Belastbar sind: Werttypen,",
        "> Fallzahlen, Streuungstypen und die ausgeschriebenen Belegzeilen. Die",
        "> Kategorie dient nur der Sortierung fuer die manuelle Durchsicht.",
        "",
        "## Kategorien (vorlaeufig, manuell zu pruefen)",
        "",
        "| Kategorie | Zeilen |",
        "| --- | ---: |",
    ]
    for name, anzahl in kategorien.most_common():
        t.append(f"| `{name}` | {anzahl} |")
    t += ["", "## Werttypen", "", "| value_type | Zeilen |", "| --- | ---: |"]
    for name, anzahl in typen.most_common():
        t.append(f"| `{name}` | {anzahl} |")
    t += [
        "",
        "## Semantische Labels im Belegfenster",
        "",
        "Zaehlt Zeilen, in deren Belegfenster das jeweilige Kuerzel steht. Wichtig fuer",
        "die Verwechslungsgefahr: steht neben dem Registry-Wert ein `SE`, ist die",
        "Streuung kein SD.",
        "",
        "| Label | Zeilen |",
        "| --- | ---: |",
    ]
    for name, anzahl in labels.most_common():
        t.append(f"| `{name}` | {anzahl} |")
    t += ["", "## Audit-exponierte Test-Zeilen", ""]
    if exposed:
        t += ["| Studie | record_id | Werttyp | Status |", "| --- | --- | --- | --- |"]
        for e in exposed:
            t.append(
                f"| {e['studie']} | {e['record_id']} | {', '.join(e['werttypen'])} | {e['status']} |"
            )
    else:
        t.append("keine")
    t += ["", "## Einzelbelege", ""]
    for z in sorted(geprueft, key=lambda x: (x["kategorie"], x["studie"], x["record_id"])):
        t += [
            f"### {z['studie']} — {z['record_id']}",
            "",
            f"- Kategorie: `{z['kategorie']}`; Werttyp: {', '.join(z['werttypen'])}; "
            f"adjustiert: {'ja' if z['adjustiert'] else 'nein'}",
            f"- Outcome ({z['outcome_typ']}): {z['outcome']}",
            f"- Ziel-Zeitpunkt: {z['zeitpunkt']}",
            f"- Registry: intervention n={z['registry_werte']['n_intervention']} "
            f"value={z['registry_werte']['intervention']}; comparator "
            f"n={z['registry_werte']['n_comparator']} value={z['registry_werte']['comparator']}",
            f"- Streuung: {z['streuung']}",
            f"- Fallzahl direkt am Wert: {z.get('n_am_wert') or 'keine'} "
            f"(passt zu Gold-n: {z.get('n_am_wert_passt')})",
            f"- Belege: Wert in der n-Zeile {'ja' if z['wert_in_n_zeile'] else 'nein'}, "
            f"im weiteren Fenster {'ja' if z['wert_im_fenster'] else 'nein'}, "
            f"beide n in einer Zeile {'ja' if z['n_beide_in_zeile'] else 'nein'}, "
            f"Zeitpunkt-Stichwort {'ja' if z['zeitpunkt_im_fenster'] else 'nein'}, "
            f"Armlabel {'ja' if z['arm_im_fenster'] else 'nein'}",
            f"- Tabelle: {z['tabelle'] or 'nicht bestimmt'}",
            f"- Belegzeile (Wert): «{z['wert_zeile'][:240]}»"
            if z.get("wert_zeile")
            else "- Belegzeile (Wert): nicht gefunden",
            "",
        ]
    (ausgabe / "semantik_bericht.md").write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geprueft: {len(geprueft)} (Train/Dev), audit_exposed: {len(exposed)}")
    for name, anzahl in kategorien.most_common():
        print(f"  {name}: {anzahl}")
    print(f"  Werttypen: {dict(typen)}")
    print(f"  Labels: {dict(labels)}")
    print(f"geschrieben: {ausgabe / 'semantik_bericht.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
