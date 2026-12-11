"""Harness zuerst, Mensch danach: Modellergebnisse als offene Review-Zeilen.

Bisher landeten gespeicherte Modellantworten (Harness v3, `answers.jsonl`)
nur als Vorschlag in der Oberflaeche; der Mensch musste jede Zahl selbst
uebernehmen und anlegen. Dieses Modul traegt sie **direkt** ein - als Zeile
mit Entscheidung `offen`, Beleg-Span, Kopf-Span und dem Ergebnis der
Kopfpruefung. Der Mensch prueft und gibt frei oder lehnt ab.

Was nicht eingetragen wird (Grund steht im Bericht):

* Studien, die schon eine Zeile haben (der Mensch entscheidet dort).
* "Keine Primaerstudie" und "Andere Fragestellung" (`review_ursache`):
  das Modell liest dort Metaanalyse-Summen und fremde Vergleiche.
* Antworten ohne alle vier Zahlen oder ohne genau eine Tabellenzeile
  (`review_modell.vorschlag`).

Zeilen mit Fehlerbefund werden eingetragen, aber nur mit Befund und
Freigabesperre - der Mensch sieht sie und lehnt ab. In den Pool zaehlen
ohnehin nur freigegebene Zeilen.
"""

from __future__ import annotations

from typing import Dict, List

from . import review, review_modell, review_pruefung, review_ursache

QUELLE_ART = "harness_modell"
HERKUNFT = "Harness (Modell, gespeicherte Antwort) - zur Prüfung"


def _arm(pruefung: dict, rolle: str) -> str:
    treffer = [a for a in pruefung.get("arme") or [] if a.get("rolle") == rolle]
    return str(treffer[0].get("zelle") or treffer[0].get("name") or "") if len(treffer) == 1 else ""


def zeile_aus_vorschlag(text: str, text_id: str, pmcid: str, titel: str,
                        modell: str, v: dict, pruefung: dict, datei: str) -> dict:
    """Eine offene Review-Zeile aus einem Modell-Vorschlag."""
    from .convert import g_from_2x2

    g = g_from_2x2(v["e1"], v["n1"], v["e2"], v["n2"])
    zeile = {
        "row_id": "harness-%s" % pmcid,
        "text_id": text_id, "source_id": pmcid, "pmcid": pmcid, "titel": titel,
        "outcome": v.get("label") or "", "comparison": "",
        "events": v["e1"], "n_treatment": v["n1"],
        "events_control": v["e2"], "n_control": v["n2"],
        "est": getattr(g, "g", None), "se": getattr(g, "se", None),
        "quote": v["quote"], "quote_start": v["start"], "quote_end": v["ende"],
        "kopf": pruefung.get("kopf") or "",
        "kopf_start": pruefung.get("kopf_start", -1),
        "arm_i": _arm(pruefung, "i"), "arm_k": _arm(pruefung, "k"),
        "verifikation": "ok (Tabellenzeile zeichengleich im Volltext)",
        "vergleich_gate": "Kopfprüfung", "vergleich_grund": "",
        "herkunft": "%s: %s" % (HERKUNFT, modell),
        "quelle_art": QUELLE_ART, "modell": modell, "modell_datei": datei,
        "entscheidung": review.OFFEN, "korrigiert": False,
        "pruefung_befunde": [{"stufe": b.get("stufe"), "code": b.get("code"),
                              "text": b.get("text")}
                             for b in pruefung.get("befunde") or []],
    }
    ausschnitt = review.kontext_ausschnitt(text, v["start"], v["ende"])
    zeile.update({"ausschnitt": ausschnitt["ausschnitt"],
                  "ausschnitt_start": ausschnitt["ausschnitt_start"],
                  "ausschnitt_ende": ausschnitt["ausschnitt_ende"]})
    return zeile


def trage_ein(zustand: dict, basis, volltext, kandidaten) -> Dict[str, List[dict]]:
    """Modellantworten aus `basis/harness_*/answers.jsonl` als offene Zeilen.

    `volltext(text_id, pmcid) -> (text_id, text)` und
    `kandidaten(text, pico) -> list` kommen von der Oberflaeche, damit
    Textquelle und Kandidatenlesung dieselben sind wie dort.
    Aendert `zustand` und gibt `{"eingetragen": [...], "uebersprungen": [...]}`.
    """
    pico = zustand.get("pico") or {}
    antworten = review_modell.lade_antworten(basis)
    mit_zeile = {str(z.get("pmcid") or z.get("source_id") or "").replace("pmc:", "")
                 for z in zustand.get("zeilen") or []}
    bericht: Dict[str, List[dict]] = {"eingetragen": [], "uebersprungen": []}
    for absatz in zustand.get("abstinenz") or []:
        pmcid = str(absatz.get("source_id") or "")
        if not pmcid or pmcid in mit_zeile:
            continue
        antwort = antworten.get(pmcid)
        if antwort is None:
            bericht["uebersprungen"].append({"pmcid": pmcid, "grund": "keine Modellantwort"})
            continue
        text_id, text = volltext(str(absatz.get("text_id") or ""), pmcid)
        if not text:
            bericht["uebersprungen"].append({"pmcid": pmcid, "grund": "kein Volltext"})
            continue
        ursache = review_ursache.ordne_ein(text, pico, kandidaten(text, pico))
        if ursache["art"] in (review_ursache.KEINE_PRIMAER, review_ursache.ANDERE_FRAGE):
            bericht["uebersprungen"].append({"pmcid": pmcid, "grund": ursache["titel"]})
            continue
        ergebnis = review_modell.vorschlag(text, antwort, pico)
        v = ergebnis.get("vorschlag")
        if not v:
            bericht["uebersprungen"].append({"pmcid": pmcid,
                                             "grund": ergebnis.get("notiz") or "kein Vorschlag"})
            continue
        pruefung = review_pruefung.pruefe_zeile(text, v["start"], v, pico, v["quote"])
        zeile = zeile_aus_vorschlag(text, text_id, pmcid, str(absatz.get("titel") or ""),
                                    ergebnis.get("modell") or "", v, pruefung,
                                    str(antwort.get("datei") or ""))
        zustand.setdefault("zeilen", []).append(zeile)
        mit_zeile.add(pmcid)
        bericht["eingetragen"].append({
            "pmcid": pmcid, "werte": [v["e1"], v["n1"], v["e2"], v["n2"]],
            "befunde": [b["code"] for b in zeile["pruefung_befunde"]],
            "fehler": review_pruefung.hat_fehler(pruefung)})
    return bericht


__all__ = ["QUELLE_ART", "trage_ein", "zeile_aus_vorschlag"]
