"""Offline-Verifikation Teil B: Mehrfenster-Lesung und Fallzahl-Vererbung.

Read-only auf einer Kopie der Lauf-DB (die Volltexte liegen neben ihr, deshalb
liegt die Kopie im selben Verzeichnis). Kein Modell, kein Netz.

Geprueft wird, was der Text tatsaechlich druckt:

1. Fenster: welche Abschnitte liegen im Lesebereich, was wird abgeschnitten.
2. Stichproben: jede Fallzahl mit verifiziertem Zitat; Abstinenz mit Grund.
3. Referenzzahlen: stehen die Armzahlen der Rekonstruktionstabelle im Text?
4. Gate: vererbt wird nur bei belegter, eindeutiger Zuordnung.
5. S005: liegt der Ergebnisabschnitt im Fenster (alt vs. neu)?

Ergebnis: berichte/05_mehrfenster.md und berichte/mehrfenster.json.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from research_agent.database import Database                      # noqa: E402
from research_agent.meta import reading                          # noqa: E402
from research_agent.meta.pooling import standardize              # noqa: E402
from research_agent.meta.studies import (ensure_study_schema,     # noqa: E402
                                        link_publication_to_study,
                                        register_publication,
                                        register_study, set_study_sample)
from research_agent.meta.reading import inherit_arm_counts        # noqa: E402
from research_agent.research.fulltext import select_text_for_effects  # noqa: E402

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
KOPIE = os.path.join(LAUF, "lauf_mehrfenster.db")
BERICHT = os.path.join(LAUF, "berichte", "05_mehrfenster.md")
JSON = os.path.join(LAUF, "berichte", "mehrfenster.json")
REFERENZ = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten",
                        "effect_size_reconstruction.json")

# Die fuenf Referenzpaare der Rekonstruktionstabelle (nicht der Text).
PAARE = (("S002", "R001"), ("S002", "R002"), ("S003", "R001"),
         ("S007", "R001"), ("S007", "R002"))


def kopiere_db() -> Database:
    """Arbeitskopie neben der Lauf-DB (Volltexte liegen im `fulltext/`)."""
    for endung in ("", "-wal", "-shm"):
        ziel = KOPIE + endung
        if os.path.exists(ziel):
            os.remove(ziel)
    shutil.copyfile(DB, KOPIE)
    return Database(KOPIE)


def aufraeumen() -> None:
    for endung in ("", "-wal", "-shm"):
        ziel = KOPIE + endung
        if os.path.exists(ziel):
            os.remove(ziel)


def texte(db: Database) -> list:
    """(source_id, titel, text, sections) je gespeichertem Volltext."""
    aus = []
    for zeile in db.get_source_texts() if hasattr(db, "get_source_texts") else []:
        aus.append(zeile)
    if aus:
        return aus
    with db._conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT t.source_id, t.path, t.sections, s.title FROM source_texts t "
            "LEFT JOIN sources s ON s.id = t.source_id ORDER BY t.source_id"
        ).fetchall()
    ergebnis = []
    for r in rows:
        pfad = os.path.join(os.path.dirname(KOPIE), r["path"])
        if not os.path.isfile(pfad):
            continue
        with open(pfad, "r", encoding="utf-8", errors="replace") as fh:
            body = fh.read()
        ergebnis.append({"source_id": r["source_id"],
                         "title": r["title"] or "",
                         "text": body,
                         "sections": json.loads(r["sections"] or "[]")})
    return ergebnis


def zahlen_varianten(n: int) -> list:
    """Wie eine Zahl im Textlayer stehen kann: 2600, 2,600, 2, 600."""
    mit_komma = "{:,}".format(n)
    varianten = [str(n), mit_komma, mit_komma.replace(",", ", "),
                 mit_komma.replace(",", " ")]
    # Bei dreistelligen Zahlen sind alle vier identisch; jede Schreibweise
    # zaehlt einmal, nicht viermal.
    return list(dict.fromkeys(varianten))


def steht_im_text(text: str, n: int) -> list:
    """Welche Schreibweisen der Zahl **als Fallzahl** vorkommen.

    Eine Ziffernfolge allein reicht nicht: `504` steht in S007 als `p = 0.504`
    im Text und ist dort keine Fallzahl. Gezaehlt wird nur, was an ein
    Teilnehmerwort, an "per arm/condition" oder an "N =" gebunden ist.
    """
    treffer = []
    for variante in zahlen_varianten(n):
        z = re.escape(variante)
        for muster in (
                r"(?<![\d.])" + z + r"\s+(?:[A-Za-z]+\s+){0,2}"
                r"(?:participants?|respondents?|subjects?)\b",
                r"(?<![\d.])" + z + r"\s+(?:participants?\s+)?"
                r"(?:per\s+(?:arm|condition|group)|in\s+each)",
                r"\b[Nn]\s*=\s*" + z + r"(?![\d.])"):
            if re.search(muster, text):
                treffer.append(variante)
                break
    return treffer


def abdeckung(abschnitt: str, auswahl: str, block: int = 200) -> float:
    """Anteil des Abschnitts, der in der Auswahl vorkommt (200-Zeichen-Blocks)."""
    if not abschnitt:
        return 0.0
    bloecke = [abschnitt[i:i + block]
               for i in range(0, len(abschnitt), block)]
    if not bloecke:
        return 0.0
    da = sum(1 for b in bloecke if b and b in auswahl)
    return da / len(bloecke)


def fenster_bericht(quelle: dict) -> dict:
    text = quelle["text"]
    secs = quelle["sections"]
    teile = reading.fenster(text, secs)
    probe = reading.study_sample(text, secs)
    span_ok = all(text[t["start"]:t["end"]] == t["quote"]
                  for t in probe["zitate"])
    keys = [str(s.get("key") or "") for s in secs]
    return {
        "source_id": quelle["source_id"],
        "titel": quelle["title"],
        "zeichen": len(text),
        "abschnitte": keys,
        "fenster": [f.als_dict() for f in teile],
        "stichprobe": probe,
        "zitate_geprueft": span_ok,
    }


def gate_bericht(db: Database, quellen: list) -> list:
    """Studien aus den Befunden anlegen und das Gate trocken laufen lassen."""
    ensure_study_schema(db)
    ergebnis = []
    for quelle in quellen:
        sid = quelle["source_id"]
        probe = reading.study_sample(quelle["text"], quelle["sections"])
        studien_id = "T-" + sid.replace(":", "-")
        register_study(db, studien_id, design="", recruitment="",
                       setting="", follow_up="")
        register_publication(db, "P-" + sid.replace(":", "-"), doi="",
                             source_id=sid)
        link_publication_to_study(db, "P-" + sid.replace(":", "-"),
                                  studien_id, "Quelle im Lauf")
        zitat = (probe["zitate"][0] if probe["zitate"] else {})
        set_study_sample(
            db, studien_id, n_total=probe["n_total"],
            n_treatment=probe["n_treatment"], n_control=probe["n_control"],
            n_per_condition=probe["n_per_condition"],
            quote=zitat.get("quote", ""), quote_start=zitat.get("start", -1),
            quote_end=zitat.get("end", -1), reason=probe["grund"])
        lauf = inherit_arm_counts(db, studien_id, dry_run=True)
        ergebnis.append({"source_id": sid, "studie": studien_id,
                         "n_total": probe["n_total"],
                         "n_treatment": probe["n_treatment"],
                         "n_control": probe["n_control"],
                         "n_per_condition": probe["n_per_condition"],
                         "grund": probe["grund"],
                         "gate": lauf["gate"], "zeilen": lauf["zeilen"]})
    return ergebnis


def referenz_bericht(quellen: list) -> list:
    """Stehen die Armzahlen der Rekonstruktionstabelle im gespeicherten Text?"""
    with open(REFERENZ, "r", encoding="utf-8") as fh:
        tabelle = json.load(fh)
    texte_nach_s = {q["source_id"]: q["text"] for q in quellen}
    zuordnung = {"S002": "arxiv:2505.00036", "S003": "pmc:PMC12367540",
                 "S007": "pmc:PMC12215518"}
    aus = []
    for eintrag in tabelle.get("effekte", []):
        paar = (eintrag.get("Study_ID"), eintrag.get("Report_ID"))
        if paar not in PAARE:
            continue
        sid = zuordnung.get(paar[0], "")
        text = texte_nach_s.get(sid, "")
        n1, n2 = eintrag.get("n_treatment"), eintrag.get("n_control")
        aus.append({
            "effekt": "%s/%s" % paar, "source_id": sid,
            "n_treatment": n1, "n_control": n2,
            "im_text_treatment": steht_im_text(text, n1) if n1 else [],
            "im_text_control": steht_im_text(text, n2) if n2 else [],
        })
    return aus


def s005_bericht(quellen: list) -> dict:
    """Liegt der Ergebnisabschnitt im Lesebereich - alt (24k) gegen neu?"""
    for quelle in quellen:
        if quelle["source_id"] != "pmc:PMC10878360":
            continue
        text, secs = quelle["text"], quelle["sections"]
        ergebnis = [s for s in secs
                    if str(s.get("key") or "") in reading.ERGEBNIS_SCHLUESSEL]
        if not ergebnis:
            return {"source_id": quelle["source_id"],
                    "hinweis": "kein Ergebnisabschnitt in der Karte"}
        abschnitt = text[int(ergebnis[0]["start"]):int(ergebnis[0]["end"])]
        alt = select_text_for_effects(text, [], 24000, secs)
        teile = reading.fenster(text, secs)
        neu = " ".join(f.text for f in teile if f.key == "results")
        return {"source_id": quelle["source_id"], "zeichen": len(text),
                "ergebnis_abschnitt": [int(ergebnis[0]["start"]),
                                       int(ergebnis[0]["end"])],
                "abdeckung_alt": round(abdeckung(abschnitt, alt), 4),
                "abdeckung_neu": round(abdeckung(abschnitt, neu), 4),
                "fenster": [f.als_dict() for f in teile]}
    return {"hinweis": "S005 nicht im Bestand"}


def konvertierbar(db: Database, quellen: list) -> list:
    """Welche Effektzeilen werden nach der Vererbung konvertierbar?"""
    aus = []
    for quelle in quellen:
        zeilen = db.get_study_effects(source_id=quelle["source_id"])
        mit, ohne = 0, 0
        for zeile in zeilen:
            if not int(zeile.get("quote_start") or -1) >= 0:
                continue
            g, se, skala, grund = standardize(zeile)
            if skala == "hedges_g" and g is not None:
                mit += 1
            else:
                ohne += 1
        if zeilen:
            aus.append({"source_id": quelle["source_id"],
                        "zeilen": len(zeilen), "auf_hedges_g": mit,
                        "ohne_g": ohne})
    return aus


def main() -> int:
    db = kopiere_db()
    quellen = texte(db)
    bericht = {
        "fenster": [fenster_bericht(q) for q in quellen],
        "gate": gate_bericht(db, [q for q in quellen
                                  if q["source_id"] in
                                  ("arxiv:2505.00036", "pmc:PMC12367540",
                                   "pmc:PMC12215518")]),
        "referenz": referenz_bericht(quellen),
        "s005": s005_bericht(quellen),
        "skalen": konvertierbar(db, quellen),
    }
    with open(JSON, "w", encoding="utf-8") as fh:
        json.dump(bericht, fh, ensure_ascii=False, indent=2)
    schreibe_md(bericht)
    aufraeumen()
    print("geschrieben:", BERICHT)
    return 0


def schreibe_md(d: dict) -> None:
    z = ["# Teil B: Mehrfenster-Lesung und Fallzahl-Vererbung", "",
         "Offline auf einer Kopie von `lauf.db`. Kein Modell, kein Netz;",
         "jede Zahl ist aus dem gespeicherten Volltext gelesen und mit",
         "`fulltext[start:end] == quote` geprueft.", "",
         "## 1. Fenster je Quelle", "",
         "| Quelle | Zeichen | Fenster | Zeichen im Fenster | abgeschnitten | Grund |",
         "|---|---|---|---|---|---|"]
    for q in d["fenster"]:
        for f in q["fenster"] or [{"key": "-", "zeichen": 0,
                                   "abgeschnitten": False, "grund": ""}]:
            z.append("| {} | {} | `{}` | {} | {} | {} |".format(
                q["source_id"], q["zeichen"], f["key"], f["zeichen"],
                "ja" if f["abgeschnitten"] else "nein", f.get("grund") or ""))
    z += ["", "Die Abschnittskarten sind der Fundus: S002 hat keine", "Methoden-/Ergebnis-Schluessel (Karte endet bei `references`), S003", "und S007 trennen Methoden und Ergebnisse um mehr als 10.000 Zeichen.", "",
          "## 2. Was der Text ueber die Stichprobe druckt", "",
          "| Quelle | n_total | n_treatment | n_control | pro Bedingung | Grund der Abstinenz |",
          "|---|---|---|---|---|---|"]
    for q in d["fenster"]:
        s = q["stichprobe"]
        z.append("| {} | {} | {} | {} | {} | {} |".format(
            q["source_id"], s.get("n_total") or "-",
            s.get("n_treatment") or "-", s.get("n_control") or "-",
            s.get("n_per_condition") or "-", s.get("grund") or "-"))
    z += ["", "Alle Zitate sind gegen den Text geprueft: " + ", ".join(
        "%s %s" % (q["source_id"], "ok" if q["zitate_geprueft"] else "FEHLER")
        for q in d["fenster"]), "",
          "## 3. Die Armzahlen der Rekonstruktionstabelle im Text", "",
          "| Effekt | n1/n2 (Tabelle) | im Text gefunden |", "|---|---|---|"]
    for r in d["referenz"]:
        z.append("| {} | {}/{} | {} |".format(
            r["effekt"], r["n_treatment"], r["n_control"],
            ", ".join(r["im_text_treatment"] + r["im_text_control"]) or
            "**keine Schreibweise**"))
    z += ["", "## 4. Vererbungs-Gate (Trockenlauf)", "",
          "| Quelle | Gate | Zeilen | Grund |", "|---|---|---|---|"]
    for g in d["gate"]:
        z.append("| {} | {} | {} | {} |".format(
            g["source_id"], "erlaubt" if g["gate"]["erlaubt"] else "abgestanden",
            g["zeilen"], "; ".join(g["gate"]["gruende"]) or "-"))
    s5 = d["s005"]
    z += ["", "## 5. S005: liegt der Ergebnisabschnitt im Lesebereich?", ""]
    if "abdeckung_alt" in s5:
        von, bis = s5["ergebnis_abschnitt"]
        z += ["| Abschnitt | Zeichen | Abdeckung alt (24k-Auswahl) | Abdeckung neu (Ergebnisfenster) |",
              "|---|---|---|---|",
              "| {}–{} | {} | {:.1%} | {:.1%} |".format(
                  von, bis, bis - von, s5["abdeckung_alt"],
                  s5["abdeckung_neu"])]
    else:
        z.append(s5.get("hinweis", ""))
    z += ["", "## 6. Skalen nach der Vererbung", "",
          "| Quelle | Zeilen mit Beleg | auf `hedges_g` | ohne g |", "|---|---|---|---|"]
    for s in d["skalen"]:
        z.append("| {} | {} | {} | {} |".format(
            s["source_id"], s["zeilen"], s["auf_hedges_g"], s["ohne_g"]))
    with open(BERICHT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(z) + "\n")


if __name__ == "__main__":
    sys.exit(main())
