"""Offline-Pruefung: stehen die Armzahlen in Tabellen? (0 Modellaufrufe)

Der Befund aus Teil B war: die Armzahlen der Rekonstruktionstabelle
(2600/1300, 2235/2276, 150/150, 504/504) kommen im Fliesstext nicht vor,
deshalb steht das Vererbungs-Gate still. Offen war, ob sie in den
**strukturierten Tabellen** stehen.

Geprueft wird in dieser Reihenfolge:

1. `extracted_tables` der Lauf-DB: gibt es fuer die Quelle ueberhaupt
   Tabellenbloecke, und druckt einer davon eine Zeile mit Armzahlen?
2. Tabellen im Volltext selbst: Bereiche hinter einer Zeile "Table A.n:"
   (PDF-Textlayer), inklusive Kopfzeile, "N"-Zeile und der ersten
   ganzzahligen Zeile. Alles woertlich, damit es pruefbar bleibt.
3. Die fuenf Referenzpaare: kommen sie als Fallzahl irgendwo vor?

Read-only auf einer Kopie der Lauf-DB, kein Modell, kein Netz.
Ergebnis: `berichte/06_armzahlen_tabellen.md` und
`berichte/armzahlen_tabellen.json`.
"""

from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from repro_e2e_2512_mehrfenster import (BERICHT as BERICHT_05,  # noqa: E402,F401
                                        DB, LAUF, PAARE, REFERENZ,
                                        aufraeumen, kopiere_db, steht_im_text,
                                        texte)

BERICHT = os.path.join(LAUF, "berichte", "06_armzahlen_tabellen.md")
JSON_PFAD = os.path.join(LAUF, "berichte", "armzahlen_tabellen.json")

# Quelle im Bestand -> Studienkuerzel des Nachbaus.
QUELLEN = {"S002": "arxiv:2505.00036",
           "S003": "pmc:PMC12367540",
           "S007": "pmc:PMC12215518"}

# Tabellenunterschrift im PDF-Textlayer: "Table A.2: Study 1 Balance Check".
TABELLE_KOPF = re.compile(r"^\s*(?:Table|Tabelle)\s+[A-Z]?\.?\s*\d+[a-z]?\s*[:.]",
                          re.M)

# Ganzzahlige Zelle wie im Textlayer gedruckt: "1272.00", "900", "1,272".
GANZZAHL = re.compile(r"(?<![\d.])(\d{1,3}(?:,\d{3})+|\d{2,5})(?:\.00)?(?![\d.%])")

# Eine Zeile, die mit "N" beginnt (Zeilenschild der Fallzahl).
N_ZEILE = re.compile(r"^\s*N\b")


def ganze_zahlen(zeile: str) -> list:
    """Alle ganzzahligen Zellwerte einer Zeile, in Leserichtung."""
    werte = []
    for treffer in GANZZAHL.finditer(zeile):
        roh = treffer.group(1).replace(",", "")
        if roh.isdigit():
            werte.append(int(roh))
    return werte


def tabellenbereiche(text: str) -> list:
    """Bereiche hinter einer Tabellenunterschrift (bis zur naechsten)."""
    koepfe = list(TABELLE_KOPF.finditer(text))
    bereiche = []
    for i, kopf in enumerate(koepfe):
        ende = koepfe[i + 1].start() if i + 1 < len(koepfe) else min(
            len(text), kopf.start() + 4000)
        bereiche.append({
            "caption": kopf.group(0).strip(),
            "start": kopf.start(),
            "text": text[kopf.start():ende],
        })
    return bereiche


def ist_armzeile(zeile: str, werte: list) -> bool:
    """Sieht die Zeile wie eine Zeile mit Fallzahlen je Gruppe aus?

    Drei Bedingungen, damit Median-/Prozent-Tabellen nicht mitzaehlen: eine
    Zeile, mindestens drei ganzzahlige Zellen im Bereich 100..20.000 (kleinere
    Zahlen sind Turns, Woerter, Prozent) und hoechstens zwei Worttokens.
    """
    if len(werte) < 3 or any(not 100 <= w <= 20000 for w in werte):
        return False
    woerter = [t for t in zeile.split() if re.search(r"[A-Za-z]{3,}", t)]
    return len(woerter) <= 2


def tabelle_lesen(bereich: dict) -> dict:
    """Kopfzeile, N-Zeile und Armzahlen-Zeilen eines Tabellenbereichs."""
    zeilen = [z for z in bereich["text"].splitlines() if z.strip()]
    kopf = ""
    n_zeile = ""
    arm_zeilen = []
    for zeile in zeilen[1:]:
        if not kopf and len(zeile.split()) >= 3 and not ganze_zahlen(zeile):
            kopf = zeile.strip()
        if not n_zeile and N_ZEILE.match(zeile):
            n_zeile = zeile.strip()
        werte = ganze_zahlen(zeile)
        if ist_armzeile(zeile, werte) and len(arm_zeilen) < 3:
            arm_zeilen.append({"zeile": zeile.strip()[:160], "werte": werte})
    return {
        "caption": bereich["caption"],
        "start": bereich["start"],
        "kopfzeile": kopf,
        "n_zeile": n_zeile,
        "arm_zeilen": arm_zeilen,
        # Der Textlayer haelt die Spaltenreihenfolge, verliert aber die
        # Zeilenschilder: die Zahlenzeile traegt kein "N", und die "N"-Zeile
        # traegt Zahlen, die zu einer anderen Zeile gehoeren.
        "label_verschoben": bool(arm_zeilen) and not N_ZEILE.match(
            arm_zeilen[0]["zeile"]),
    }


def tabellen_der_db(db, source_id: str) -> dict:
    """Was in `extracted_tables` fuer diese Quelle liegt."""
    with db._conn() as conn:
        conn.row_factory = None
        rows = conn.execute(
            "SELECT method, span_start, span_end, caption, body "
            "FROM extracted_tables WHERE source_id = ? ORDER BY span_start",
            (source_id,)).fetchall()
    bloecke = []
    for method, start, ende, caption, body in rows:
        treffer = []
        for zeile in (body or "").splitlines():
            werte = ganze_zahlen(zeile)
            if len(werte) >= 2:
                treffer.append({"zeile": zeile.strip()[:160], "werte": werte})
        bloecke.append({"method": method, "span": [start, ende],
                        "caption": (caption or "")[:120],
                        "ganzzahlige_zeilen": treffer[:3]})
    return {"anzahl": len(bloecke), "bloecke": bloecke}


def quellen_bericht(db, quelle: dict) -> dict:
    text = quelle["text"]
    sid = quelle["source_id"]
    db_tabellen = tabellen_der_db(db, sid)
    bereiche = [tabelle_lesen(b) for b in tabellenbereiche(text)]
    mit_zahlen = [b for b in bereiche if b["arm_zeilen"]]
    return {
        "source_id": sid,
        "titel": quelle["title"],
        "zeichen": len(text),
        "db_tabellen": db_tabellen,
        "tabellen_im_text": len(bereiche),
        "tabellen_mit_zahlenzeile": len(mit_zahlen),
        "beispiele": mit_zahlen[:4],
        # Verdikt: druckt irgendein Pfad eine Zeile mit >=3 Armzahlen?
        "armzahlen_gedruckt": bool(mit_zahlen),
        "arme_je_tabelle": [len(b["arm_zeilen"][0]["werte"])
                            for b in mit_zahlen][:4],
    }


def referenz_bericht(quellen: list) -> list:
    """Die Referenzpaare: im Volltext, in einer Tabellenzeile, nirgends."""
    with open(REFERENZ, "r", encoding="utf-8") as fh:
        tabelle = json.load(fh)
    texte_nach_s = {q["source_id"]: q["text"] for q in quellen}
    aus = []
    for eintrag in tabelle.get("effekte", []):
        paar = (eintrag.get("Study_ID"), eintrag.get("Report_ID"))
        if paar not in PAARE:
            continue
        sid = QUELLEN.get(paar[0], "")
        text = texte_nach_s.get(sid, "")
        n1, n2 = eintrag.get("n_treatment"), eintrag.get("n_control")
        aus.append({
            "effekt": "%s/%s" % paar, "source_id": sid,
            "n_treatment": n1, "n_control": n2,
            "im_text_treatment": steht_im_text(text, n1) if n1 else [],
            "im_text_control": steht_im_text(text, n2) if n2 else [],
        })
    return aus


def entwurf(d: dict) -> list:
    """Der Schreibblock: getrennte Herkunft der Fallzahl je Arm."""
    offen = [q["source_id"] for q in d["quellen"] if not q["armzahlen_gedruckt"]]
    gedruckt = ["%s (%d Spalten)" % (q["source_id"], q["arme_je_tabelle"][0])
                for q in d["quellen"] if q["arme_je_tabelle"]]
    return [
        "## 4. Entwurf: Herkunft der Armzahl als eigenes Feld",
        "",
        "Befund: " + ("; ".join(gedruckt) if gedruckt else "keine Tabelle") +
        ("; ohne gedruckte Armzahl: " + ", ".join(offen) if offen else ""),
        "",
        "Die Fallzahl je Arm bekommt dieselbe Behandlung wie `se_source`: die",
        "Herkunft steht im Datensatz, nicht im Kopf des Lesers.",
        "",
        "| `n_source` | Bedingung | Pooling |",
        "|---|---|---|",
        "| `reported` | Armzahl im Fliesstext, Zitat aus `fulltext[start:end]` | Hauptlauf |",
        "| `table_reported` | Armzahl in einer Tabellenzeile, Kopfzeile als Zitat | Hauptlauf |",
        "| `derived_equal_split` | nur Gesamt-N und Gruppenzahl k gedruckt, Arme als N/k angenommen | **nur Sensitivitaet** |",
        "| `''` | nichts gedruckt | Zeile bleibt auf der Rohskala |",
        "",
        "Regeln, die dazu gehoeren:",
        "",
        "1. `n_source` wird beim Lesen gesetzt, nie nachtraeglich ueberschrieben.",
        "2. `derived_equal_split` verlangt drei belegte Groessen: gedrucktes N,",
        "   gedrucktes k und eine Zeile, die nicht widerspricht. Fehlt eine,",
        "   bleibt die Zeile ohne Armzahl.",
        "3. `set_study_sample` wirft `ValueError`, wenn `derived_equal_split`",
        "   ohne `n_total` oder `k` kommt - wie heute schon bei Armzahlen ohne",
        "   Zitat.",
        "4. Das Pooling nimmt die abgeleiteten Arme nur, wenn der Lauf",
        "   `sensitivitaet=True` traegt, und schreibt die Herkunft in den",
        "   Effektzeilen-Datensatz. Kein stiller Hauptlauf.",
        "5. Tests: Roundtrip `n_source` durch `meta_studies`; Ableitung",
        "   `N=5198, k=4 -> 1299.5` (kein stilles Runden auf 1300); Ablehnung",
        "   ohne k; Gate verweigert `derived_equal_split` im Hauptlauf;",
        "   `table_reported` nur mit Kopfzeile als Zitat.",
    ]


def schreibe_md(d: dict) -> None:
    z = ["# Stehen die Armzahlen in den Tabellen?", "",
         "Offline auf einer Kopie von `lauf.db`, kein Modell, kein Netz. Jede",
         "Zeile ist woertlich aus `extracted_tables` oder dem gespeicherten",
         "Volltext uebernommen.", "",
         "## 1. Strukturierte Tabellen (`extracted_tables`)", "",
         "| Quelle | Bloecke | Methoden | Zeilen mit >=2 Zahlen |",
         "|---|---|---|---|"]
    for q in d["quellen"]:
        t = q["db_tabellen"]
        methoden = ", ".join(sorted({b["method"] for b in t["bloecke"]})) or "-"
        zeilen = sum(len(b["ganzzahlige_zeilen"]) for b in t["bloecke"])
        z.append("| {} | {} | {} | {} |".format(
            q["source_id"], t["anzahl"], methoden, zeilen))
    z += ["", "## 2. Tabellen im Volltext", "",
          "| Quelle | Tabellen | mit Zahlenzeile | Spalten |", "|---|---|---|---|"]
    for q in d["quellen"]:
        z.append("| {} | {} | {} | {} |".format(
            q["source_id"], q["tabellen_im_text"],
            q["tabellen_mit_zahlenzeile"],
            ", ".join(str(n) for n in q["arme_je_tabelle"]) or "-"))
    for q in d["quellen"]:
        if not q["beispiele"]:
            z += ["", "### %s: keine Tabelle mit Armzahlen" % q["source_id"], ""]
            continue
        z += ["", "### %s" % q["source_id"], ""]
        for b in q["beispiele"]:
            z += ["* `%s`" % b["caption"],
                  "  * Kopfzeile: `%s`" % (b["kopfzeile"] or "-"),
                  "  * N-Zeile: `%s`" % (b["n_zeile"] or "-")]
            for zeile in b["arm_zeilen"]:
                z += ["  * Armzahlen-Zeile: `%s`" % zeile["zeile"],
                      "    * Werte: %s" % zeile["werte"]]
            z += ["  * Zeilenschild verschoben: %s" % (
                "ja" if b["label_verschoben"] else "nein")]
    z += ["", "## 3. Die fuenf Referenzpaare", "",
          "| Effekt | n1/n2 (Rekonstruktion) | als Fallzahl im Text |",
          "|---|---|---|"]
    for r in d["referenz"]:
        z.append("| {} | {}/{} | {} |".format(
            r["effekt"], r["n_treatment"], r["n_control"],
            ", ".join(r["im_text_treatment"] + r["im_text_control"]) or
            "**keine Schreibweise**"))
    z += [""] + entwurf(d)
    with open(BERICHT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(z) + "\n")


def main() -> int:
    db = kopiere_db()
    try:
        quellen = [q for q in texte(db) if q["source_id"] in QUELLEN.values()]
        d = {"quellen": [quellen_bericht(db, q) for q in quellen],
             "referenz": referenz_bericht(quellen)}
    finally:
        aufraeumen()
    with open(JSON_PFAD, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=2)
    schreibe_md(d)
    print("geschrieben:", BERICHT)
    for q in d["quellen"]:
        print("%s tabellen=%d mit_zahlen=%d arme=%s" % (
            q["source_id"], q["tabellen_im_text"],
            q["tabellen_mit_zahlenzeile"], q["arme_je_tabelle"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
