"""Bericht zum engen S006-Fensterlauf (Schritt 2, 2 Modellaufrufe).

Liest die zwei Extraktionsartefakte und schreibt, was jeder Aufruf gelesen hat:

* Aufruf 1: ganzes Ergebnisfenster (`reading.ergebnisfenster`, ab
  `5.2 Results`) - das Modell liest den Fliesstext, die Tabelle nicht.
* Aufruf 2: nur der gedruckte Tabellenblock (Zeichenbereich 66000-67323, als
  Parameter uebergeben) - das Modell liest Tabelle 7 als Armzeile, aber mit
  der falschen Spalte.

Gezaehlt wird, was im Artefakt steht: Armzeilen, davon mit vollem Paar (M und
SD je Arm) und davon mit dem gedruckten Paar der Spalte `None`
(3.42/1.01 gegen 3.61/0.93). Das zweite Artefakt listet **alle** Zeilen der
Quelle, auch die frueherer Laeufe; der Bericht sagt das dazu.

Ergebnis: berichte/11_s006_fensterlauf.md, berichte/s006_fensterlauf.json.
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DATEN = os.path.join("data", "meta_nachbau", "arxiv_2512.01431", "daten")
BERICHTE = os.path.join(LAUF, "berichte")
PAAR_CDC = [3.42, 1.01]
PAAR_GPT3 = [3.61, 0.93]
# Parameter des zweiten Aufrufs (`--von 66000 --bis 67323`). Keine Messung:
# der Bereich wurde bewusst auf den gedruckten Tabellenblock gelegt.
BEREICH_2 = (66000, 67323)

AUFRUFE = (
    ("fenster", "s006_extraktion.json",
     "ganzes Ergebnisfenster (ab `5.2 Results`), 1 Aufruf", None),
    ("bereich", "s006_extraktion_bereich.json",
     "nur der gedruckte Tabellenblock, 1 Aufruf", BEREICH_2),
)


def lade(name: str) -> dict:
    pfad = os.path.join(DATEN, name)
    if not os.path.exists(pfad):
        return {}
    with open(pfad, encoding="utf-8") as datei:
        return json.load(datei)


def volles_paar(zeile: dict) -> bool:
    return all(zeile.get(k) is not None for k in
               ("arm1_mean", "arm1_sd", "arm2_mean", "arm2_sd"))


def trifft_ziel(zeile: dict) -> bool:
    arm1 = [zeile.get("arm1_mean"), zeile.get("arm1_sd")]
    arm2 = [zeile.get("arm2_mean"), zeile.get("arm2_sd")]
    return ((arm1 == PAAR_CDC and arm2 == PAAR_GPT3)
            or (arm1 == PAAR_GPT3 and arm2 == PAAR_CDC))


def auswerten(schluessel: str, datei: str, titel: str,
              ersatzbereich=None, fremd=None) -> dict:
    """Ein Aufruf. `fremd` sind Zeilen-IDs, die ein frueherer Aufruf schrieb."""
    daten = lade(datei)
    if not daten:
        return {"schluessel": schluessel, "titel": titel, "fehlt": True}
    fenster = daten.get("fenster") or {}
    if not fenster and ersatzbereich:
        von, bis = ersatzbereich
        fenster = {"start": von, "ende": bis, "zeichen": bis - von,
                   "anschluss": 0, "ab": "Bereich %d-%d" % (von, bis)}
    von = int(fenster.get("start") or -1)
    bis = int(fenster.get("ende") or -1)
    zeilen = [z for z in (daten.get("zeilen") or [])
              if fremd is None or z.get("id") not in fremd]
    arme = [z for z in zeilen if z.get("arm1_mean") is not None
            or z.get("arm2_mean") is not None]
    return {
        "schluessel": schluessel, "titel": titel, "datei": datei,
        "modell": daten.get("modell"),
        "fenster": {k: fenster.get(k) for k in ("start", "ende", "zeichen",
                                                "ab", "anschluss")},
        "zeichen_gelesen": daten.get("zeichen_gelesen"),
        "fehlschlag": daten.get("fehlschlag") or "",
        "zeilen_gesamt": len(zeilen),
        "eigene_zeilen": fremd is not None,
        "armzeilen": len(arme),
        "armzeilen_im_bereich": sum(
            1 for z in arme if von <= int(z.get("quote_start") or -1) <= bis),
        "volles_paar": sum(1 for z in arme if volles_paar(z)),
        "zielpaar": sum(1 for z in arme if trifft_ziel(z)),
        "armzeilen_liste": [
            {"id": z.get("id"), "outcome": z.get("outcome"),
             "comparison": z.get("comparison"),
             "arm1_label": z.get("arm1_label"), "arm1_mean": z.get("arm1_mean"),
             "arm1_sd": z.get("arm1_sd"), "arm2_label": z.get("arm2_label"),
             "arm2_mean": z.get("arm2_mean"), "arm2_sd": z.get("arm2_sd"),
             "quote_start": z.get("quote_start"),
             "quote_end": z.get("quote_end"),
             "volles_paar": volles_paar(z), "zielpaar": trifft_ziel(z),
             "im_bereich": von <= int(z.get("quote_start") or -1) <= bis}
            for z in arme],
    }


def kurz(text, laenge: int = 40) -> str:
    zusammen = " ".join(str(text or "").split())
    return zusammen if len(zusammen) <= laenge else zusammen[:laenge - 3] + "..."


def zahl(wert) -> str:
    if wert is None:
        return "-"
    if isinstance(wert, float) and wert == int(wert):
        return str(int(wert))
    return str(wert)


def main() -> int:
    # Die Zeilen des ersten Aufrufs trennen die des zweiten: das zweite
    # Artefakt listet alle Zeilen der Quelle, nicht nur die neuen.
    erste = {z.get("id") for z in (lade(AUFRUFE[0][1]).get("zeilen") or [])}
    ergebnisse = [auswerten(*aufruf) for aufruf in AUFRUFE[:1]]
    ergebnisse.append(auswerten(*AUFRUFE[1], fremd=erste))
    fenster_datei = os.path.join(BERICHTE, "ergebnisfenster.json")
    vorab = {}
    if os.path.exists(fenster_datei):
        with open(fenster_datei, encoding="utf-8") as datei:
            vorab = json.load(datei)
    s006 = next((d for d in vorab.get("studien") or []
                 if d.get("studie") == "S006"), {})

    z = [
        "# S006: enger Fensterlauf (2 Modellaufrufe, 09.12.2026)",
        "",
        "Ziel war, dass der Extraktor die Mittelwerte und Streuungen aus",
        "Tabelle 7 als **Zeile** liest (`CDC 3.42 (1.01)` gegen",
        "`GPT-3 3.61 (0.93)`) statt nur den Fliesstext-`t`-Test. Vorab",
        "gemessen wurde das in `10_ergebnisfenster.md` (0 Modellaufrufe).",
        "",
        "## Vorab: Groesse des Fensters",
        "",
    ]
    if s006.get("fenster"):
        z += [
            "| Groesse | Wert |",
            "|---|---|",
            "| Fenster | %s-%s |" % (s006["fenster"].get("start"),
                                      s006["fenster"].get("end")),
            "| Zeichen | %s (%.1f %% des Volltexts) |"
            % (zahl(s006["fenster"].get("zeichen")),
               100 * float(s006.get("fenster_anteil") or 0.0)),
            "| Tabellenunterschriften darin | %d |"
            % len(s006["fenster"].get("tabellen") or []),
            "| Beide Zielzeilen darin | %s |"
            % ("ja" if s006.get("ziele_im_fenster") else "nein"),
            "| Anschluss ueber das Abschnittsende | %s Zeichen |"
            % zahl(s006["fenster"].get("anschluss")),
            "",
            "Das Fenster ist groesser als die veranschlagten 4.000 Zeichen:",
            "`5.2 Results` allein sind rund 11.800 Zeichen, und das",
            "Abschnittsende von `6.2 Results` schneidet Tabelle 7 in der",
            "Mitte durch (die Haelfte `Actual GPT-3` liegt dahinter).",
            "",
        ]
    z += ["## Die zwei Aufrufe", ""]
    for e in ergebnisse:
        if e.get("fehlt"):
            z += ["* `%s`: Artefakt fehlt." % e["titel"], ""]
            continue
        f = e["fenster"]
        z += [
            "### %s" % e["titel"],
            "",
            "| Kennzahl | Wert |",
            "|---|---|",
            "| Modell | %s |" % (e.get("modell") or "-"),
            "| Gelesener Text | %s Zeichen (%s-%s) |"
            % (zahl(e.get("zeichen_gelesen")), f.get("start"), f.get("ende")),
            "| Zeilen%s | %d |" % (" dieses Aufrufs" if e.get("eigene_zeilen")
                                    else " im Artefakt (alle der Quelle)",
                                    e["zeilen_gesamt"]),
            "| Armzeilen (M oder SD gesetzt) | %d |" % e["armzeilen"],
            "| davon mit Spann im gelesenen Bereich | %d |"
            % e["armzeilen_im_bereich"],
            "| davon mit vollem Paar (M und SD je Arm) | %d |"
            % e["volles_paar"],
            "| davon mit dem Paar der Spalte `None` | %d |" % e["zielpaar"],
            "| Fehlschlag | %s |" % (e.get("fehlschlag") or "nein"),
            "",
        ]
        im_bereich = [a for a in e["armzeilen_liste"] if a["im_bereich"]]
        if im_bereich:
            z += [
                "| Zeile | Ergebnis | Vergleich | Arm 1 (M, SD) | Arm 2 (M, SD) | volles Paar |",
                "|---|---|---|---|---|---|",
            ]
            for a in im_bereich:
                z.append("| `%s` | %s | %s | %s %s (%s) | %s %s (%s) | %s |" % (
                    a["id"], kurz(a["outcome"], 28), kurz(a["comparison"], 44),
                    a["arm1_label"] or "-", zahl(a["arm1_mean"]),
                    zahl(a["arm1_sd"]), a["arm2_label"] or "-",
                    zahl(a["arm2_mean"]), zahl(a["arm2_sd"]),
                    "ja" if a["volles_paar"] else "nein"))
            z.append("")
    z += ["## Befund", ""]
    eins, zwei = ergebnisse[0], ergebnisse[1]
    if not eins.get("fehlt") and not zwei.get("fehlt"):
        z += [
            "* Aufruf 1 (%s Zeichen) hat **%d Armzeilen** gelesen, davon "
            "**%d mit vollem Paar**: das Modell ist dem Fliesstext gefolgt und "
            "hat die Tabelle ignoriert. Seine Armwerte stammen aus "
            "`M = 3.98, SE = .05` - die Streuung ist dort ein Standardfehler, "
            "keine SD."
            % (zahl(eins.get("zeichen_gelesen")), eins["armzeilen"],
               eins["volles_paar"]),
            "* Aufruf 2 (%s Zeichen, nur der Tabellenblock) liest Tabelle 7 "
            "als Zeilen mit Armwerten: **%d Armzeilen, davon %d mit vollem "
            "Paar**. Die Tabelle ist damit lesbar - aber **keine** Zeile "
            "traegt das Paar der Spalte `None` (`3.42 / 1.01` gegen "
            "`3.61 / 0.93`): das Modell nimmt in jeder Tabellenhaelfte die "
            "erste Datenspalte (`CDC` mit Etikett), teils mit vertauschten "
            "Spaltennamen."
            % (zahl(zwei.get("zeichen_gelesen")), zwei["armzeilen"],
               zwei["volles_paar"]),
            "* Folge: `S006/R002` bleibt auf dem geprueften Spaltenlesen "
            "(`09_s006_sensitivitaet.md`, g = 0.195315 gegen publiziert "
            "0.195395). Ein falsch zugeordnetes Paar wird nicht als Basis "
            "genommen.",
            "* Vor Aufruf 1 standen 17 Zeilen der Doppellektuere in der DB "
            "(Volltextlauf 09.12.2026); das erste Artefakt listet mit 34 "
            "Zeilen beide Staende.",
            "* Der Textlayer erklaert den Fehler: die Kopfzeile steht als "
            "`CDC Doctors AI None M SD M SD M SD M SD`, und die zweite "
            "Tabellenhaelfte beginnt mit `2.40 Actual` / `GPT-` / "
            "`3 Labeled` - die Spaltennamen sind dort nicht zusammenhaengend "
            "gedruckt.",
            "* Ein Vergleich trug den Beispieltext des Prompts "
            "(`by sleep diaries`); der Prompt nennt seit 09.12.2026 kein "
            "Beispielinstrument mehr.",
            "",
            "Zwei Aufrufe waren freigegeben, zwei sind verbraucht. Der",
            "naechste Schritt braucht keine weitere Modellfreigabe: die",
            "Spaltenzuordnung ist deterministisch pruefbar (Kopfzeile plus",
            "Spaltenzahl), nicht durch einen dritten Leseversuch.",
            "",
        ]
    with open(os.path.join(BERICHTE, "s006_fensterlauf.json"), "w",
              encoding="utf-8") as datei:
        json.dump({"aufrufe": ergebnisse}, datei, ensure_ascii=False, indent=1)
    with open(os.path.join(BERICHTE, "11_s006_fensterlauf.md"), "w",
              encoding="utf-8") as datei:
        datei.write("\n".join(z))
    print("\n".join(z))
    return 0


if __name__ == "__main__":
    sys.exit(main())
