#!/usr/bin/env python
"""Evidenzstellen fuer die vorregistrierte Phase-2-Stichprobe.

Liest die 50 gezogenen Zellen, holt Gold- und Modellwert aus der Phase-1-CSV,
sucht beide Werte im Volltext des jeweiligen Records und schreibt je Fall
Fundstellen mit Zeile, Abschnitt, Tabellenzeile und Kontext.

Keine Klassifikation, keine Modellaufrufe, keine Netzverbindung. Die
Klassifikation erfolgt nach Sichtung der hier erzeugten Belege.
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ZELLEN = REPO / "analysis/yun_phase1_diagnose_20261201/phase1_zellen.csv"
RECORDS = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
STICHPROBE = HERE / "stichprobe.csv"
OUT_JSONL = HERE / "evidenz.jsonl"
OUT_MD = HERE / "evidenz.md"


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def zahl_formen(roh: str) -> list[str]:
    """Schreibweisen desselben gedruckten Werts, ohne Rundung.

    Die Goldzahl 2,63 darf nicht auf ein gedrucktes 2,6 passen; nur
    nachgestellte Nullen und Tausendertrenner sind aequivalent.
    """
    text = str(roh).strip().replace(",", ".")
    if not text:
        return []
    ganz, _, dez = text.partition(".")
    dez = dez.rstrip("0")
    formen: set[str] = set()
    for stellen in range(len(dez), 4):
        form = ganz + ("." + dez.ljust(stellen, "0") if stellen else "")
        formen.add(form)
        formen.add(form.replace(".", ","))
    wert = float(text)
    if abs(wert) >= 1000:
        gruppiert = f"{int(ganz):,}"
        if dez:
            for tausend, punkt in ((",", "."), (".", ",")):
                formen.add(gruppiert.replace(",", tausend) + punkt + dez)
        else:
            for trenner in (".", ",", ""):
                formen.add(gruppiert.replace(",", trenner))
    return sorted(formen, key=len, reverse=True)


def selbsttest() -> None:
    """Sichert die Fallen ab, die die Evidenzsuche verzerren wuerden."""
    assert "1.210,9" in zahl_formen("1210.9")
    assert "1,210.9" in zahl_formen("1210.9")
    assert "1.211" not in zahl_formen("1210.9"), "keine gerundeten Tausender"
    assert "2.63" in zahl_formen("2.63")
    assert "2.6" not in zahl_formen("2.63"), "keine gerundete Form"
    assert "6.953" in zahl_formen("6953")
    assert "6,953" in zahl_formen("6953")


def treffer(text: str, roh: str) -> list[dict]:
    """Alle Fundstellen eines Werts mit Zeile, Tabelle und Kontext."""
    gefunden: list[dict] = []
    belegt: set[int] = set()
    for form in zahl_formen(roh):
        muster = re.compile(re.escape(form))
        for match in muster.finditer(text):
            start, ende = match.span()
            davor = text[start - 1] if start else ""
            danach = text[ende:ende + 2]
            if davor and (davor.isdigit() or davor in ".," or davor in "-−–"):
                continue
            if danach[:1].isdigit():
                continue
            if len(danach) == 2 and danach[0] in ".," and danach[1].isdigit():
                continue
            if any(abs(start - pos) < 2 for pos in belegt):
                continue
            belegt.add(start)
            zeile_start = text.rfind("\n", 0, start) + 1
            zeile_ende = text.find("\n", ende)
            zeile_ende = len(text) if zeile_ende == -1 else zeile_ende
            zeile = text[zeile_start:zeile_ende].strip()
            gefunden.append({
                "form": form,
                "position": start,
                "zeile_nr": text.count("\n", 0, start) + 1,
                "zeile": zeile[:400],
                "ausschnitt": text[max(0, start - 90):min(len(text), ende + 90)].replace("\n", " "),
                "tabelle": "|" in zeile,
                "abschnitt": abschnitt(text, start),
                "kontext": text[max(0, start - 200):min(len(text), ende + 200)].replace("\n", " ")[:420],
                "tabellen_block": tabellen_block(text, zeile_start) if "|" in zeile else [],
                "tabellen_titel": tabellen_titel(text, zeile_start) if "|" in zeile else "",
            })
    return gefunden


def abschnitt(text: str, position: int) -> str:
    kopf = ""
    for zeile in text[:position].splitlines():
        if zeile.lstrip().startswith("#"):
            kopf = zeile.strip("# ").strip()
    return kopf


def tabellen_titel(text: str, zeile_start: int) -> str:
    """Tabellentitel direkt ueber dem Block, falls vorhanden."""
    zeilen = text.splitlines()
    index = text.count("\n", 0, zeile_start)
    while index > 0 and "|" in zeilen[index - 1]:
        index -= 1
    i = index - 1
    while i >= 0 and not zeilen[i].strip():
        i -= 1
    teile: list[str] = []
    while i >= 0 and len(teile) < 2 and zeilen[i].strip() and "|" not in zeilen[i]:
        teile.insert(0, zeilen[i].strip()[:200])
        i -= 1
    titel = " ".join(teile)
    return titel if "table" in titel.lower() else ""


def tabellen_block(text: str, zeile_start: int) -> list[str]:
    """Zusammenhaengender Tabellenblock um die Zeile, auf 12 Zeilen begrenzt."""
    zeilen = text.splitlines()
    index = text.count("\n", 0, zeile_start)
    unten = index
    while unten > 0 and "|" in zeilen[unten - 1]:
        unten -= 1
    oben = index
    while oben + 1 < len(zeilen) and "|" in zeilen[oben + 1]:
        oben += 1
    block = [zeile.strip()[:300] for zeile in zeilen[unten:oben + 1]]
    return block[:12]


def main() -> int:
    selbsttest()
    with STICHPROBE.open(encoding="utf-8", newline="") as handle:
        stichprobe = list(csv.DictReader(handle, delimiter=";"))

    zellen: dict[tuple[str, str], dict] = {}
    with ZELLEN.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle, delimiter=";"):
            if row["lauf"] == "V2 (32k, Volltext)":
                zellen[(row["record_id"], row["field"])] = row

    records = {rec["record_id"]: rec for rec in load_jsonl(RECORDS)}
    faelle: list[dict] = []
    for fall in stichprobe:
        key = (fall["record_id"], fall["field"])
        zelle = zellen[key]
        record = records[fall["record_id"]]
        pfad = REPO / str((record.get("document") or {}).get("path") or "")
        text = pfad.read_text(encoding="utf-8", errors="replace") if pfad.exists() else ""
        gold = float(zelle["gold_wert"])
        modell = zelle["modell_wert"]
        fall.update({
            "gold": gold,
            "modell": float(modell) if modell not in ("", None) else None,
            "dokument": str(pfad.relative_to(REPO)) if pfad.exists() else "",
            "text_chars": len(text),
            "gold_treffer": treffer(text, zelle["gold_wert"]) if text else [],
            "modell_treffer": treffer(text, modell) if (text and modell not in ("", None)) else [],
        })
        faelle.append(fall)

    OUT_JSONL.write_text(
        "\n".join(json.dumps(fall, ensure_ascii=False) for fall in faelle) + "\n",
        encoding="utf-8",
    )

    zeilen = ["# Phase 2: Evidenzstellen der 50 Fälle", ""]
    for fall in faelle:
        zeilen.append(f"## {fall['gruppe']} · {fall['record_id']} · {fall['field']}")
        zeilen.append(f"- Gold: **{fall['gold']}** · Modell: **{fall['modell']}** · "
                      f"Outcome-Typ: {fall['outcome_typ']} · Text: {fall['text_chars']} Zeichen")
        for name, schluessel in (("Gold", "gold_treffer"), ("Modell", "modell_treffer")):
            treffer_liste = fall[schluessel]
            if not treffer_liste:
                zeilen.append(f"- {name}: keine Fundstelle")
                continue
            for t in treffer_liste[:3]:
                ort = "Tabelle" if t["tabelle"] else "Fließtext"
                zeilen.append(f"- {name}: Zeile {t['zeile_nr']}, {ort}, Abschnitt „{t['abschnitt']}“")
                zeilen.append(f"  - `{t['zeile']}`")
                if t["tabellen_block"]:
                    zeilen.append("  - Block: " + " / ".join(t["tabellen_block"][:4]))
        zeilen.append("")
    OUT_MD.write_text("\n".join(zeilen) + "\n", encoding="utf-8")

    kompakt = ["# Phase 2: Evidenz kompakt", ""]
    for fall in faelle:
        kompakt.append(f"## {fall['gruppe']} · {fall['record_id']} · {fall['field']} · "
                       f"Gold {fall['gold']} · Modell {fall['modell']}")
        for name, schluessel in (("G", "gold_treffer"), ("M", "modell_treffer")):
            liste = fall[schluessel]
            if not liste:
                kompakt.append(f"- {name}: —")
                continue
            for t in liste[:2]:
                ort = "Tabelle" if t["tabelle"] else "Text"
                kopf = t["tabellen_block"][0][:160] if t["tabellen_block"] else ""
                kompakt.append(f"- {name} Z{t['zeile_nr']} {ort} [{t['abschnitt'][:40]}]: "
                               f"{t['ausschnitt'][:260]}")
                if t["tabellen_titel"]:
                    kompakt.append(f"  Titel: {t['tabellen_titel'][:160]}")
                if kopf and kopf != t["zeile"][:len(kopf)]:
                    kompakt.append(f"  Kopf: {kopf}")
        kompakt.append("")
    (HERE / "evidenz_kompakt.md").write_text("\n".join(kompakt) + "\n", encoding="utf-8")

    ohne_text = sum(1 for fall in faelle if not fall["dokument"])
    print(f"Fälle: {len(faelle)} · ohne Dokument: {ohne_text}")
    print(f"geschrieben: {OUT_JSONL.name}, {OUT_MD.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
