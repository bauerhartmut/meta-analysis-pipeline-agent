"""Offline-Pruefung: deckt ein enges Ergebnisfenster die Zieltabellen ab?

Schritt 1 des Nachlaufs (0 Modellaufrufe). Fuer S006 und S004 wird gemessen,
was ein Fenster ab dem Ergebnisabschnitt enthaelt, bevor ein Modell es liest:

* Groesse in Zeichen und Anteil am Volltext,
* Anzahl gedruckter Tabellenunterschriften und Zahlenzeilen im Fenster,
* ob die Zielwerte (M/SD der berichteten Effekte) mit verifiziertem Span
  im Fenster liegen,
* was der bisherige Weg (`reading.fenster`, 24.000er-Budget) im Vergleich
  abdeckt.

S004 hat keine Ergebnisspalte in der Abschnittskarte (die Karte kennt nur
Seitenbloecke). Dort wird deshalb zusaetzlich der Seitenblock geprueft, in dem
die gedruckten Armzeilen stehen - und der Unterschied im Bericht ausgewiesen.

Ergebnis: berichte/10_ergebnisfenster.md, berichte/ergebnisfenster.json.
"""

from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from research_agent.database import Database                      # noqa: E402
from research_agent.meta import reading                            # noqa: E402
from research_agent.research.fulltext import select_text_for_effects  # noqa: E402

LAUF = os.path.join("data", "meta_nachbau", "arxiv_2512.01431",
                    "repro_e2e_20261208")
DB = os.path.join(LAUF, "lauf.db")
BERICHTE = os.path.join(LAUF, "berichte")
JSON_PFAD = os.path.join(BERICHTE, "ergebnisfenster.json")
BERICHT = os.path.join(BERICHTE, "10_ergebnisfenster.md")
BUDGET = 24000

# Zielwerte je Studie: die gedruckten Armwerte der berichteten Effekte. Sie
# muessen woertlich im Fenster stehen, sonst kann kein Leser sie lesen.
ZIELE = {
    "S006": {
        "quelle": "doi:10.1145/3579592",
        "ab": "5.2 Results",
        "werte": [
            ("M/SD CDC-Seite (Tabelle 7, Spalte None)",
             "Msg. Eff. 3.59 0.87 3.45 0.86 3.45 0.93 3.42 1.01"),
            ("M/SD GPT-3-Seite (Tabelle 7, Spalte None)",
             "Msg. Eff. 3.50 1.04 3.47 0.96 3.28 0.95 3.61 0.93"),
        ],
    },
    "S004": {
        "quelle": "osf:c3549",
        "ab": "",
        "werte": [
            ("M/SD Policy Support (Study 2, Tabelle)",
             "4.21 (0.51)      4.17 (0.62)"),
            ("M/SD Behavioral Intention (Study 3, Tabelle)",
             "3.85 (0.87)"),
        ],
    },
}


def spanne(text: str, quote: str) -> dict:
    stelle = text.find(quote)
    return {"quote": quote, "start": stelle,
            "end": stelle + len(quote) if stelle >= 0 else -1,
            "ok": stelle >= 0 and text[stelle:stelle + len(quote)] == quote}


def seitenblock(text: str, sections, quote: str):
    """Der Abschnitt, in dem `quote` gedruckt ist (S004: Seitenblock)."""
    stelle = text.find(quote)
    if stelle < 0:
        return None
    for abschnitt in sections or []:
        if int(abschnitt.get("start", 0)) <= stelle < int(abschnitt.get("end", 0)):
            return {"key": abschnitt.get("key"), "start": abschnitt.get("start"),
                    "end": abschnitt.get("end"),
                    "zeichen": int(abschnitt.get("end", 0))
                               - int(abschnitt.get("start", 0))}
    return None


def pruefe(studie: str, db: Database) -> dict:
    angabe = ZIELE[studie]
    quelle = angabe["quelle"]
    zeile = db.get_source_text_for_source(quelle)
    if not zeile:
        return {"studie": studie, "fehler": "kein Volltext"}
    text = db.read_source_text(zeile["id"]) or ""
    sections = json.loads(zeile.get("sections") or "[]")

    fenster = reading.ergebnisfenster(text, sections, ab=angabe.get("ab", ""))
    aus = {
        "studie": studie, "quelle": quelle, "textzeile": zeile["id"],
        "volltext_zeichen": len(text), "abschnitte": len(sections),
        "fenster": {k: v for k, v in fenster.items() if k != "text"},
        "fallback": fenster.get("fallback", ""),
        "herkunft": fenster.get("herkunft", ""),
        "fenster_anteil": (round(fenster["zeichen"] / len(text), 4)
                           if fenster["zeichen"] and text else 0.0),
        "ziele": [spanne(fenster["text"], quote)
                  for _, quote in angabe["werte"]],
        "ziele_im_fenster": all(spanne(fenster["text"], quote)["ok"]
                                for _, quote in angabe["werte"]),
    }
    # Gegenprobe: was waehlt der bisherige Weg bei 24.000 Zeichen?
    alt = reading.fenster(text, sections, BUDGET)
    aus["alt"] = [f.als_dict() for f in alt]
    aus["alt_ziele_im_fenster"] = {
        f.key: all(spanne(f.text, quote)["ok"]
                   for _, quote in angabe["werte"]) for f in alt}
    if fenster["text"]:
        gewaehlt = select_text_for_effects(fenster["text"],
                                           ["effect", "message", "AI"],
                                           BUDGET, None)
        aus["select_text_zeichen"] = len(gewaehlt)
        aus["select_text_vollstaendig"] = gewaehlt == fenster["text"]
        aus["select_text_ziele_ok"] = all(
            spanne(gewaehlt, quote)["ok"] for _, quote in angabe["werte"])
    # S004: die Abschnittskarte hat keine Ergebnisspalte - welcher Block
    # traegt die gedruckten Armzeilen?
    aus["seitenblock"] = seitenblock(text, sections, angabe["werte"][0][1])
    if aus["seitenblock"]:
        block = text[aus["seitenblock"]["start"]:aus["seitenblock"]["end"]]
        aus["seitenblock_ziele_im_block"] = all(
            spanne(block, quote)["ok"] for _, quote in angabe["werte"])
    else:
        aus["seitenblock_ziele_im_block"] = False
    return aus


def main() -> int:
    db = Database(DB)
    daten = [pruefe(studie, db) for studie in ZIELE]
    os.makedirs(BERICHTE, exist_ok=True)
    with open(JSON_PFAD, "w", encoding="utf-8") as datei:
        json.dump({"budget": BUDGET, "studien": daten}, datei,
                  ensure_ascii=False, indent=1)

    z = [
        "# Enges Ergebnisfenster: Groesse und Abdeckung (0 Modellaufrufe)",
        "",
        "Geprueft wird, ob ein Fenster ab dem Ergebnisabschnitt die gedruckte",
        "Tabelle der berichteten Effekte wirklich enthaelt. Regeln: das Fenster",
        "beginnt am ersten Ergebnisabschnitt, endet an dessen Abschnittsende",
        "und greift hoechstens %d Zeichen weiter bis zur letzten gedruckten"
        % reading.MAX_ANSCHLUSS,
        "Zahlenzeile (`reading.ergebnisfenster`).",
        "",
        "| Studie | Volltext | Fenster | Anteil | Herkunft | Tabellen | Zahlenzeilen |",
        "|---|---|---|---|---|---|---|",
    ]
    for d in daten:
        if d.get("fehler"):
            z.append("| %s | - | - | - | - | - | - |" % d["studie"])
            continue
        f = d["fenster"]
        z.append("| %s | %d | %d-%d (%d Zeichen) | %.1f %% | %s | %d | %d |"
                 % (d["studie"], d["volltext_zeichen"], f["start"], f["end"],
                    f["zeichen"], 100 * d["fenster_anteil"],
                    d.get("fallback") or "Ergebnisspalte",
                    len(f["tabellen"]), f["zahlenzeilen"]))
    z += [
        "",
        "Tabellen im Fenster:",
        "",
    ]
    for d in daten:
        if d.get("fehler"):
            continue
        if not d["fenster"]["tabellen"]:
            z.append("* %s: keine Tabellenunterschrift im Fenster." % d["studie"])
            continue
        for t in d["fenster"]["tabellen"]:
            z.append("* %s: `%s` (%d-%d)"
                     % (d["studie"], t["caption"], t["start"], t["end"]))
    z += [
        "",
        "## Zielwerte im Fenster",
        "",
        "| Studie | Zielwert | Span | im Fenster |",
        "|---|---|---|---|",
    ]
    for d in daten:
        if d.get("fehler"):
            continue
        for (name, _), ziel in zip(ZIELE[d["studie"]]["werte"], d["ziele"]):
            z.append("| %s | %s `%s` | %s | %s |"
                     % (d["studie"], name, ziel["quote"],
                        ("%d-%d" % (ziel["start"], ziel["end"]))
                        if ziel["ok"] else "-",
                        "ja" if ziel["ok"] else "nein"))
    z += [
        "",
        "## Gegenprobe: bisheriger Weg (`reading.fenster`, 24.000 Zeichen)",
        "",
        "| Studie | Fenster | Bereich | Zeichen | abgeschnitten | Ziele drin |",
        "|---|---|---|---|---|---|",
    ]
    for d in daten:
        if d.get("fehler"):
            continue
        for f in d["alt"]:
            z.append("| %s | %s | %d-%d | %d | %s | %s |"
                     % (d["studie"], f["key"], f["start"], f["end"],
                        f["zeichen"], "ja" if f["abgeschnitten"] else "nein",
                        "ja" if d["alt_ziele_im_fenster"].get(f["key"])
                        else "nein"))
    z += [
        "",
        "## Eingrenzung durch `select_text_for_effects`",
        "",
        "| Studie | Fenster bleibt ganz | Zeichen nach Auswahl | Ziele drin |",
        "|---|---|---|---|",
    ]
    for d in daten:
        if d.get("fehler") or "select_text_zeichen" not in d:
            z.append("| %s | - | - | - |" % d["studie"])
            continue
        z.append("| %s | %s | %d | %s |"
                 % (d["studie"], "ja" if d["select_text_vollstaendig"] else "nein",
                    d["select_text_zeichen"],
                    "ja" if d["select_text_ziele_ok"] else "nein"))
    z += ["", "## Befund", ""]
    s006 = next((d for d in daten if d["studie"] == "S006"), {})
    s004 = next((d for d in daten if d["studie"] == "S004"), {})
    if s006.get("fenster"):
        anfang = s006["fenster"]["start"]
        block = next((s for s in s006["fenster"]["abschnitte"]
                      if s["start"] <= anfang < s["end"]), None)
        laenge = (block["end"] - block["start"]) if block else 0
        z.append(
            "* S006: %d Zeichen, beide Tabellenzeilen im Fenster: %s. Das "
            "Fenster ist **groesser** als die veranschlagten 4.000 Zeichen - "
            "`5.2 Results` allein sind %d Zeichen (%d-%d). Ein "
            "4.000-Zeichen-Fenster nur um die Tabellen (ca. %d-%d) wuerde "
            "`5.2 Results` verlieren; deshalb liest der Nachlauf den ganzen "
            "Ergebnisbereich von `5.2 Results` bis zum Tabellenende."
            % (s006["fenster"]["zeichen"],
               "ja" if s006["ziele_im_fenster"] else "nein",
               laenge, block["start"] if block else 0,
               block["end"] if block else 0,
               max(0, s006["fenster"]["end"] - 4000),
               s006["fenster"]["end"]))
    if s004.get("fenster") and s004["fenster"].get("zeichen"):
        z.append(
            "* S004: keine Ergebnisspalte in der Abschnittskarte (%d "
            "Abschnitte, alle Seitenbloecke). Das Fenster kommt deshalb aus "
            "dem Tabellenanker-Fallback: %d-%d (%d Zeichen, %s), beide "
            "Zielwerte darin: %s. Der Anker liegt im Block `%s`."
            % (s004["abschnitte"], s004["fenster"]["start"],
               s004["fenster"]["end"], s004["fenster"]["zeichen"],
               s004.get("herkunft") or "-",
               "ja" if s004.get("ziele_im_fenster") else "nein",
               (s004.get("seitenblock") or {}).get("key", "-")))
    elif s004.get("seitenblock"):
        z.append(
            "* S004: keine Ergebnisspalte in der Abschnittskarte und kein "
            "Tabellenanker-Fenster; die Armzeilen stehen im Block `%s` "
            "(%d-%d)." % (s004["seitenblock"]["key"],
                          s004["seitenblock"]["start"],
                          s004["seitenblock"]["end"]))
    z += [""]
    with open(BERICHT, "w", encoding="utf-8") as datei:
        datei.write("\n".join(z))
    print("\n".join(z))
    print("\ngeschrieben: %s" % BERICHT)
    # Beide Fenster muessen stehen und ihre Zielwerte enthalten.
    ok = all(d.get("fenster", {}).get("zeichen") and d.get("ziele_im_fenster")
             for d in daten if not d.get("fehler"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
