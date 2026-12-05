"""Schritt 18: Gold-Adjudikation der 40 Typkonflikt-Zeilen (nur lesend).

Setzt die Kategorien des Nutzers um:

- ``A_gold_unvollstaendig``: Die Publikation druckt den Wert eindeutig (als
  LS-Mean oder Median), das Gold enthaelt aber nur die Gruppengroessen.
- ``B_typ_widerspruch``: Registry und Publikation widersprechen sich im
  Statistiktyp (Registry ``least_squares_mean``, Tabelle ``Mean (SD)``).
- ``C_extraktion_falsch``: Gold korrekt, Extraktion semantisch falsch. Hier
  nicht vergeben, weil keine Modellvorhersagen geprueft werden.
- ``D_nicht_entscheidbar``: Wert in keiner Tabelle auffindbar.

Zusaetzlich wird je Zeile vermerkt, ob die gedruckte Fallzahl am Wert von der
Gold-Fallzahl abweicht (``populationshinweis``) — das ist der Fall, in dem die
Registry die randomisierte Gruppe fuehrt, die Tabelle aber die analysierte.

Keine Gold-, Prompt- oder Test-Aenderung, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Einzelfall, von Hand geprueft: der Tabellenblock von Tabelle 3 wird an einer
# Leerzeile getrennt, deshalb findet der Zellabgleich dort keinen Kontext und
# ordnet 0.06 dem KI 0.31 (0.06 to 1.54) zu. Tabelle 3, Zeile «Final visit»:
# 674 (92.7) | 0.06 | 0.025 | 699 (93.7) | -0.07 | 0.024.
OVERRIDES = {
    "bmv2:36cd40e65c199243": (
        "A_gold_unvollstaendig",
        "Tabelle 3, Zeile «Final visit»: 0.06 mit SE 0.025 und n 674 (von Hand geprueft)",
    ),
}

STUDIEN_TEXT = {
    "NCT01855919": (
        "Tabelle 2 fuehrt die Spalten «Baseline Mean ± SD (n)» und «Week 14 LS "
        "Mean Change ± SE (n)». Der Registry-Wert steht in der MMRM-Zeile, die "
        "gedruckte Fallzahl daneben ist 200 bzw. 209, waehrend das Gold 226/230 "
        "fuehrt (Full Analysis Set). Wert und Statistiktyp sind damit belegt, die "
        "Gold-Fallzahl gehoert aber zu einer anderen Population."
    ),
    "NCT00941798": (
        "Tabelle 3 hat eigene Spalten «LS mean» und «SE» je Arm; Tabelle 2 "
        "berichtet «Follow-up time, median months (range)». Beide Statistiken "
        "sind im Goldschema nicht abbildbar, die Werte stehen aber eindeutig da."
    ),
    "NCT01648582": (
        "Tabelle 2 ist mit «Mean (SD) vital signs» ueberschrieben, die Zeilen "
        "tragen Werte wie «-5.53 (12.037)». Das ist ein arithmetischer Mittelwert "
        "mit Standardabweichung, nicht ein LS-Mean — die Registry behauptet das "
        "Gegenteil. Der Text nennt MMRM nur fuer die Effektivitaetsendpunkte, "
        "Vitalzeichen laufen unter Safety."
    ),
}


def kontext(treffer: dict) -> str:
    return f"{treffer.get('caption') or ''} ⏎ {treffer.get('kopf') or ''}".lower()


def beleg_treffer(z: dict) -> dict:
    """Der Beleg mit Statistik-Kontext, nicht einfach der erste Treffer.

    Ein Wert wie 0.06 kommt auch in einem KI (``0.31 (0.06 to 1.54)``) vor;
    fuer die Adjudikation zaehlt die Zelle, deren Tabelle die Statistik nennt.
    """
    if not z["treffer"]:
        return {}
    for treffer in z["treffer"]:
        text = kontext(treffer)
        if any(k in text for k in ("ls mean", "least-squares", "least squares", "mean (sd)", "median")):
            return treffer
    return z["treffer"][0]


def verdict(z: dict) -> tuple[str, str]:
    if z["record_id"] in OVERRIDES:
        return OVERRIDES[z["record_id"]]
    typen = {t for t in z["registry"]["value_type"].values() if t}
    if not z["treffer"]:
        return "D_nicht_entscheidbar", "Wert in keiner Tabelle gefunden"
    kontext_text = kontext(beleg_treffer(z))
    if "median" in typen:
        return "A_gold_unvollstaendig", "Median (Registry), Gold kennt kein Median-Feld"
    if "least-squares" in kontext_text or "ls mean" in kontext_text:
        return "A_gold_unvollstaendig", "LS-Mean/SE gedruckt, Gold haelt nur Gruppengroessen"
    if "mean (sd)" in kontext_text:
        return "B_typ_widerspruch", "Tabelle druckt Mean (SD), Registry sagt least_squares_mean"
    return "D_nicht_entscheidbar", "Statistiktyp aus dem Tabellenkopf nicht bestimmbar"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--belege", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()

    basis = ROOT / "audits" / "goldluecken_20261205"
    belege_pfad = Path(args.belege) if args.belege else basis / "adjudikation_belege.json"
    daten = json.loads(belege_pfad.read_text(encoding="utf-8"))
    zeilen = daten["zeilen"]
    exposed = daten["audit_exposed"]

    for z in zeilen:
        kategorie, grund = verdict(z)
        z["kategorie"] = kategorie
        z["begruendung"] = grund
        treffer = beleg_treffer(z)
        z["populationshinweis"] = any(
            treffer.get("n_gedruckt") is not None
            and n_gold is not None
            and treffer.get("n_gedruckt") != n_gold
            for n_gold in (
                z["registry"]["n"].get("intervention"),
                z["registry"]["n"].get("comparator"),
            )
        )

    kategorien = Counter(z["kategorie"] for z in zeilen)
    ausgabe = Path(args.out) if args.out else basis / "adjudikation.md"

    t = [
        "# Gold-Adjudikation der Typkonflikt-Zeilen",
        "",
        f"Lauf `{daten['run_id']}`. Zeilen: **{len(zeilen)}** (Train/Dev).",
        f"Test-Zeilen: {len(exposed)}, nur als `audit_exposed` gefuehrt, nicht bearbeitet.",
        "Keine Gold-, Prompt- oder Test-Aenderung, keine Modellaufrufe.",
        "",
        "## Methode",
        "",
        "Grundlage sind die Publikationstabellen selbst, nicht Suchfenster im Text.",
        "Fuer jede Zeile wird die Zelle bestimmt, in der der Registry-Wert steht;",
        "aus derselben Zelle kommen die gedruckte Fallzahl `(n)` und die Streuung",
        "hinter `±`, aus dem Tabellenkopf der Statistiktyp. Die Belege stehen",
        "vollstaendig in `adjudikation_belege.md` (Tabellenbloecke im Wortlaut).",
        "",
        "Die frueheren A/B-Zuordnungen aus Schritt 16 sind damit ersetzt: jene",
        "Heuristik suchte Zeilen ueber einen Suchwert und griff mehrfach daneben",
        "(Zeichenfenster statt Zeile, Fallzahl am Wert, Goldzahlen als Suchwerte).",
        "",
        "> **Ueberholt durch Phase 3:** `phase3_bericht.md` ordnet die zehn",
        "> `B_typ_widerspruch`-Zeilen als **Quellenkonflikt** ein (`D`): die Streuung ist",
        "> dort belegt die gedruckte SD, der Statistiktyp bleibt zwischen Publikation",
        "> (`Mean (SD)`) und Registry (`LS means ... MMRM`) offen. Die Kategorie `B`",
        "> bezeichnet hier also keinen Goldfehler, sondern einen ungeloesten Konflikt.",
        "",
        "## Kategorien",
        "",
        "| Kategorie | Bedeutung | Zeilen |",
        "| --- | --- | ---: |",
        "| `A_gold_unvollstaendig` | Publikation druckt den Wert eindeutig, Gold haelt nur Gruppengroessen | "
        f"{kategorien.get('A_gold_unvollstaendig', 0)} |",
        "| `B_typ_widerspruch` | Registry und Publikation widersprechen sich im Statistiktyp | "
        f"{kategorien.get('B_typ_widerspruch', 0)} |",
        "| `C_extraktion_falsch` | Gold korrekt, Extraktion semantisch falsch | "
        f"{kategorien.get('C_extraktion_falsch', 0)} |",
        "| `D_nicht_entscheidbar` | mit den Quellen nicht entscheidbar | "
        f"{kategorien.get('D_nicht_entscheidbar', 0)} |",
        "",
        "`C` bleibt hier leer, weil nur Goldzellen ohne Wert geprueft werden; ohne",
        "Vorhersagen gibt es keine Extraktion zu bewerten. Das ist eine Eigenschaft",
        "der Stichprobe, keine Entlastung des Modells.",
        "",
        "## Befund je Studie",
        "",
    ]
    for studie in sorted({z["studie"] for z in zeilen}):
        gruppe = [z for z in zeilen if z["studie"] == studie]
        kat = Counter(z["kategorie"] for z in gruppe)
        t += [
            f"### {studie} — {len(gruppe)} Zeilen",
            "",
            STUDIEN_TEXT.get(studie, ""),
            "",
            "Kategorien: "
            + ", ".join(f"`{k}` {v}" for k, v in sorted(kat.items()))
            + ".",
            "",
        ]

    t += [
        "## Populationshinweis",
        "",
        "Bei "
        f"**{sum(1 for z in zeilen if z['populationshinweis'])}** Zeilen weicht die am Wert",
        "gedruckte Fallzahl von der Gold-Fallzahl ab. Betroffen sind ausschliesslich",
        "Zeilen aus NCT01855919: das Gold fuehrt dort die randomisierte Gruppe",
        "(226/230), die MMRM-Zelle die analysierte (200/209). Beides ist fuer sich",
        "richtig, aber nicht dieselbe Population — genau der Punkt, den das Schema",
        "trennen muss.",
        "",
        "## Zeilen",
        "",
        "| record_id | Studie | Registry-Wert | Typ | Zelle im Wortlaut | n am Wert | Gold-n | Kategorie |",
        "| --- | --- | --- | --- | --- | ---: | ---: | --- |",
    ]
    for z in sorted(zeilen, key=lambda x: (x["studie"], x["record_id"])):
        treffer = beleg_treffer(z)
        werte = z["registry"]["werte"]
        typ = z["registry"]["value_type"].get("intervention") or ""
        zelle = str(treffer.get("zelle") or "—").replace("|", "/")[:60]
        t.append(
            f"| `{z['record_id']}` | {z['studie']} | {werte['intervention']} / "
            f"{werte['comparator']} | {typ} | {zelle} | "
            f"{treffer.get('n_gedruckt', '—')} | "
            f"{z['registry']['n'].get('intervention', '—')} | `{z['kategorie']}` |"
        )
    t += [
        "",
        "## Offene Punkte vor einer Gold-Aenderung",
        "",
        "1. Die Fallzahl am Wert muss je Zeile entschieden werden: analysierte",
        "   Population (am Wert gedruckt) oder randomisierte Gruppe (Registry).",
        "   Beides zu fuehren ist die einzige Variante ohne Informationsverlust.",
        "2. Fuer NCT01855919 stehen vier Auswertungsmethoden in derselben Tabelle",
        "   (MMRM, LOCF, BOCF, m-BOCF) mit unterschiedlichen Werten. Der Registry-",
        "   Wert entspricht jeweils MMRM; das Gold muss die Methode benennen.",
        "3. Fuer NCT01648582 ist zu entscheiden, ob die Registry-Angabe",
        "   `least_squares_mean` fuer Vitalzeichen uebernommen wird oder die",
        "   Publikation (Mean mit SD). Diese Entscheidung ist inhaltlich, nicht",
        "   technisch.",
        "4. Die zwei Test-Zeilen aus NCT00811395 bleiben `audit_exposed` und werden",
        "   hier nicht bewertet.",
        "",
        "## Was daraus fuer die Bewertung folgt",
        "",
        "Ein Modell, das bei diesen Zeilen den gedruckten Wert korrekt extrahiert,",
        "kann heute nicht richtig liegen: die Goldzelle existiert nicht, und ein",
        "Ersatzwert waere per Definition falsch. Die Kennzahl ohne diese Zeilen",
        "(F1 0.942) ist deshalb keine gereinigte Leistung, sondern eine Obergrenze",
        "unter den bisherigen Bewertungsannahmen.",
        "",
    ]
    ausgabe.write_text("\n".join(t) + "\n", encoding="utf-8")
    print(f"geschrieben: {ausgabe}")
    for k, v in sorted(kategorien.items()):
        print(f"  {k}: {v}")
    print(f"  populationshinweis: {sum(1 for z in zeilen if z['populationshinweis'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
