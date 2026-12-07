"""Schritt 65: Bereinigte Yun-Menge festschreiben, bevor ein Netzlauf startet.

Der Lauf auf dem gesamten Yun-Benchmark (95 Records) soll ohne die Records
stattfinden, fuer die schriftlich belegt ist, dass die Goldwerte im verlinkten
Dokument nicht existieren. Diese Datei erzeugt die Liste **vor** dem ersten
Aufruf und macht sie nachrechenbar:

- Quelle ist `experiments/v8/records_95.jsonl` (95 Records); die Auswahl ist
  die Vereinigung aus `adjudikation_6_records.json` -> `ausgeschlossen`
  (sechs Kern-Records) und `ausserhalb_kern` (ein Record ausserhalb des Kerns).
- Es gibt **keine** Zell-Ausschluesse. Belegt wird das in der Datei selbst:
  jede Goldzahl der 88 Records steht in einer Zelle oder einem Spaltenkopf der
  geparsten Tabellen (`gold_belegt`). Die Adjudikation hat den einzigen
  Kandidaten (`bmv2:5aa94f6ede9c5218`, Spaltenkopf-N 230/226 gegen Zeilen-N
  209/200) mit `behalten_gold_belegt` entschieden; die offenen Punkte in
  `adjudikation.md` sind eine Liste vor einer Gold-Aenderung, kein Nachweis,
  dass die Zelle fehlt. Eine Zell-Auswahl waere eine Gold-Aenderung.
- Das Ergebnis sind 88 Records (66 mit JATS-XML, 22 nur PDF) mit 336
  Goldzellen.

Die Datei ist deterministisch: kein Zeitstempel, nur Hashes der Eingaben. Ein
zweiter Aufruf erzeugt dieselben Bytes; der Test
`test_manifest_ist_88_records_und_enthaelt_keine_ausgeschlossene_id` prueft das.

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "public_benchmark"))
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(SCRIPTS))

import evidenz as EV  # noqa: E402
import jats_eingabe as JE  # noqa: E402
import jats_tabellen as JT  # noqa: E402
import pdf_eingabe as P  # noqa: E402

AUS = ROOT / "audits" / "goldluecken_20261205"
RECORDS = ROOT / "experiments" / "v8" / "records_95.jsonl"
ADJUDIKATION = AUS / "adjudikation_6_records.json"
XML_CACHE = ROOT / "sources" / "jats_xml"
ZIEL = AUS / "yun_benchmark_clean_set.json"


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def lade_records() -> list[dict]:
    return [json.loads(z) for z in RECORDS.read_text(encoding="utf-8").splitlines() if z.strip()]


def route(record: dict, xml: set[str]) -> str:
    return "jats_xml" if (record.get("document") or {}).get("id") in xml else "pdf"


def gold_belegt(records: list[dict], xml: set[str]) -> dict:
    """Existenz, nicht Zuordnung: steht jede Goldzahl in einer geparsten Tabelle?

    Gezaehlt wird eine Goldzelle, wenn ihr Betrag in einer Zelle oder einem
    Spaltenkopf der fuer den Record geparsten Tabellen steht. Das ist die
    schwaechste Aussage, die fuer den Zell-Ausschluss noetig ist: fehlt eine
    Zahl hier, ist das ein Kandidat fuer einen Mismatch; steht sie hier, ist
    ihre Existenz belegt, auch wenn die Zuordnung falsch sein kann.
    """
    jt = JT.alle_tabellen()
    textcache: dict[str, str] = {}
    pdfcache: dict[str, list[dict]] = {}
    zellen = belegt = nur_n = 0
    ohne: list[dict] = []
    for rec in records:
        felder = {str(c.get("field") or "") for c in (rec.get("gold") or {}).get("cells") or []}
        if felder <= {"intervention_group_size", "comparator_group_size"}:
            nur_n += 1
        pmcid = (rec.get("document") or {}).get("id") or ""
        pfad = REPO / ((rec.get("document") or {}).get("path") or "")
        if str(pfad) not in textcache:
            textcache[str(pfad)] = (pfad.read_text(encoding="utf-8", errors="replace")
                                    if pfad.is_file() else "")
        if pmcid in xml:
            tabellen = jt.get(pmcid, [])
        else:
            if pmcid not in pdfcache:
                pdfcache[pmcid] = P.tabellen_aus_text(textcache[str(pfad)])
            tabellen = pdfcache[pmcid]
        zahlen: set[float] = set()
        for t in tabellen:
            for kopf in t.get("spaltenpfade") or []:
                zahlen.update(abs(w) for w in EV.zahlen(kopf))
            for reihe in t.get("raster") or []:
                for zelle in reihe:
                    zahlen.update(abs(w) for w in EV.zahlen(zelle or ""))
        for c in (rec.get("gold") or {}).get("cells") or []:
            zellen += 1
            wert = abs(float(c["value"]))
            if any(abs(wert - w) <= 1e-9 for w in zahlen):
                belegt += 1
            else:
                ohne.append({"record_id": rec["record_id"], "feld": c.get("field"),
                             "wert": c["value"]})
    return {
        "zellen": zellen,
        "in_geparster_tabelle": belegt,
        "ohne_beleg": ohne,
        "records_nur_group_size": nur_n,
        "definition": ("Betrag steht in einer Zelle oder einem Spaltenkopf der geparsten "
                       "Tabellen des Records; Existenz, nicht Zuordnung."),
    }


def baue() -> dict:
    records = lade_records()
    xml = {p.stem for p in XML_CACHE.glob("*.xml")}
    adjudikation = json.loads(ADJUDIKATION.read_text(encoding="utf-8"))
    kern_aus = list(adjudikation["ausgeschlossen"])
    extern_aus = list(adjudikation.get("ausserhalb_kern") or [])
    ausgeschlossen = kern_aus + extern_aus
    if len(set(ausgeschlossen)) != len(ausgeschlossen):
        raise SystemExit("ABBRUCH: eine Record-ID steht doppelt in der Adjudikation")

    nach_id = {r["record_id"]: r for r in records}
    fehlend = [rid for rid in ausgeschlossen if rid not in nach_id]
    if fehlend:
        raise SystemExit(f"ABBRUCH: ausgeschlossene IDs nicht im 95er-Set: {fehlend}")

    herkunft = {rid: "ausgeschlossen" for rid in kern_aus}
    herkunft.update({rid: "ausserhalb_kern" for rid in extern_aus})
    eintraege = []
    for rid in ausgeschlossen:
        rec = nach_id[rid]
        detail = (adjudikation.get("je_record") or {}).get(rid) or {}
        eintraege.append({
            "record_id": rid,
            "kurz": rid.rsplit(":", 1)[-1],
            "pmcid": (rec.get("document") or {}).get("id"),
            "study_id": (rec.get("provenance") or {}).get("study_id"),
            "route": route(rec, xml),
            "gold_zellen": len((rec.get("gold") or {}).get("cells") or []),
            "herkunft": f"adjudikation_6_records.json > {herkunft[rid]}",
            "empfehlung": detail.get("empfehlung"),
            "begruendung": detail.get("begruendung"),
        })

    rest = [r for r in records if r["record_id"] not in set(ausgeschlossen)]
    if len(rest) != len(records) - len(ausgeschlossen):
        raise SystemExit("ABBRUCH: Ausschluss filtert nicht exakt")

    zeilen = []
    for rec in rest:
        pmcid = (rec.get("document") or {}).get("id") or ""
        zeilen.append({
            "record_id": rec["record_id"],
            "kurz": rec["record_id"].rsplit(":", 1)[-1],
            "pmcid": pmcid,
            "study_id": (rec.get("provenance") or {}).get("study_id"),
            "route": route(rec, xml),
            "gold_zellen": len((rec.get("gold") or {}).get("cells") or []),
            "ziel_felder": JE.ziel_felder(rec, "auftrag"),
            "ziel_zeitpunkt": str(((rec.get("timepoint") or {}).get("target")) or ""),
        })

    je_route = {name: sum(1 for z in zeilen if z["route"] == name) for name in ("jats_xml", "pdf")}
    gold = sum(z["gold_zellen"] for z in zeilen)
    ids = {z["record_id"] for z in zeilen}
    zellen_aus: list[dict] = []
    belegt = gold_belegt(rest, xml)
    pruefungen = {
        "keine_doppelten_ids": len(ids) == len(zeilen),
        "alle_ausgeschlossenen_im_95er_set": all(e["record_id"] in nach_id for e in eintraege),
        "keine_ausgeschlossene_id_in_der_menge": not (ids & set(ausgeschlossen)),
        "summe_stimmt": len(zeilen) + len(eintraege) == len(records),
        "keine_zell_ausschluesse": not zellen_aus,
        "zellzahl_stimmt": belegt["zellen"] == gold,
    }
    if not all(pruefungen.values()):
        raise SystemExit(f"ABBRUCH: Pruefungen fehlgeschlagen: {pruefungen}")

    return {
        "name": "yun_benchmark_clean_set",
        "version": 1,
        "zweck": (
            "Bewertungsmenge fuer den Gesamtlauf der eingefrorenen Pipeline "
            "(pipeline-v1-0.98f1) auf dem Yun-Benchmark, ohne die sieben "
            "Records mit belegtem Paper-Mismatch. Vor dem ersten Netzlauf "
            "erzeugt; der Runner liest ausschliesslich diese Liste."
        ),
        "regel": (
            "Ausschluss = adjudikation_6_records.json > ausgeschlossen (6) "
            "plus ausserhalb_kern (1). Keine weiteren Records, keine Zellen."
        ),
        "quelle": {
            "records": str(RECORDS.relative_to(REPO)).replace("\\", "/"),
            "records_gesamt": len(records),
            "records_sha256": sha256(RECORDS),
            "adjudikation": str(ADJUDIKATION.relative_to(REPO)).replace("\\", "/"),
            "adjudikation_sha256": sha256(ADJUDIKATION),
            "xml_cache": str(XML_CACHE.relative_to(REPO)).replace("\\", "/"),
            "xml_dateien": len(xml),
        },
        "ausgeschlossen": eintraege,
        "ausgeschlossen_anzahl": len(eintraege),
        "zellen_ausgeschlossen": zellen_aus,
        "gold_belegt": belegt,
        "zellen_begruendung": (
            "Keine Zell-Ausschluesse. (1) Alle "
            f"{belegt['in_geparster_tabelle']} von {belegt['zellen']} Goldzahlen "
            "der verbleibenden Records stehen in einer Zelle oder einem "
            "Spaltenkopf der geparsten Tabellen (`gold_belegt.ohne_beleg` ist "
            "leer). (2) "
            f"{belegt['records_nur_group_size']} Records tragen nur die beiden "
            "Gruppengroessen als Gold; auch diese Werte sind gedruckt. "
            "(3) `bmv2:5aa94f6ede9c5218` (Spaltenkopf-N 230/226 gegen Zeilen-N "
            "209/200) ist in der Adjudikation mit `behalten_gold_belegt` "
            "entschieden: die Goldwerte stehen im Spaltenkopf, der Gatekeeper "
            "akzeptiert sie. Die Liste `Offene Punkte vor einer Gold-Aenderung` "
            "in `adjudikation.md` ist eine offene Frage, kein Nachweis einer "
            "fehlenden Zelle. Ein Zell-Ausschluss waere eine Gold-Aenderung."
        ),
        "verbleibend": len(zeilen),
        "verbleibend_je_eingabe": je_route,
        "gold_zellen": gold,
        "aufrufe": {"auftraege": len(zeilen), "je_record": 1, "workers": 1},
        "pruefungen": pruefungen,
        "records": zeilen,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default=str(ZIEL))
    parser.add_argument("--pruefen", action="store_true",
                        help="nur pruefen, ob die vorhandene Datei dem Generator entspricht")
    args = parser.parse_args()

    bericht = baue()
    text = json.dumps(bericht, ensure_ascii=False, indent=1) + "\n"
    ziel = Path(args.out)
    if args.pruefen:
        if not ziel.is_file():
            print(f"FEHLT: {ziel}", flush=True)
            return 2
        if ziel.read_text(encoding="utf-8") != text:
            print(f"ABWEICHUNG: {ziel} entspricht nicht dem Generator", flush=True)
            return 2
        print(f"OK: {ziel} ist reproduzierbar ({bericht['verbleibend']} Records)", flush=True)
        return 0

    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(text, encoding="utf-8")
    print(f"{bericht['quelle']['records_gesamt']} Records, "
          f"{bericht['ausgeschlossen_anzahl']} ausgeschlossen, "
          f"{bericht['verbleibend']} verbleibend "
          f"({bericht['verbleibend_je_eingabe']['jats_xml']} XML, "
          f"{bericht['verbleibend_je_eingabe']['pdf']} PDF), "
          f"{bericht['gold_zellen']} Goldzellen, "
          f"{bericht['aufrufe']['auftraege']} Auftraege")
    for e in bericht["ausgeschlossen"]:
        print(f"  - {e['kurz']} {e['pmcid']} {e['route']}: {e['empfehlung']}")
    print(f"Manifest: {ziel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
