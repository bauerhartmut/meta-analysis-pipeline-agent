"""Schritt 54: Offline-Fehlersektion von Arm B (0 Modellaufrufe).

Die A/B-Auswertung (Schritt 53) nennt nur Klassen. Diese Sektion zerlegt die
18 vom Zitat-Gatekeeper verworfenen Zellen, die 50 False Positives und die
22 False Negatives von Arm B in belegte Ursachen:

1. **Gatekeeper-Autopsie.** Fuer jede verworfene Zelle wird die Fundstelle in
   den zitierten Tabellen gesucht: steht die Zahl im Zitat, im zitierten
   Zeilentext, im **Spaltenkopf** der zitierten Spalte, als Prozent aus zwei
   gedruckten Zahlen, als Zahlenwort ("two") oder als Negation ("no events")?
   Danach werden zwei korrigierte Gatekeeper-Varianten auf allen 244 Zellen
   gemessen, damit die Korrektur nicht geraten wird.
2. **False Positives.** Getrennt nach der Verwechslungsart, mit der Fundstelle
   als Beleg: Feld im Gold gar nicht vorhanden (`feld_nicht_im_gold`),
   Gruppengroesse aus dem Spaltenkopf `(n = 41)`, analysiertes n aus
   `2.46 ± 0.07 (209)`, Wert aus der falschen Spalte derselben Zeile.
3. **Vorzeichen.** Fuer jeden der 15 Faelle wird geprueft, ob der gedruckte
   Wert das Vorzeichen traegt. Achtung: die Klasse `vorzeichen_abweichend`
   entsteht in `40_v8_auswertung` aus einem Tokenizer, dessen Muster das
   typografische Minus U+2212 nicht kennt. Der Befund trennt Modellfehler von
   Messartefakt.
4. **False Negatives.** Stand der Goldwert in der Eingabe (eingeschlossene
   Tabelle, ausgelassene Tabelle, nur Fliesstext), und wurde das Feld
   ueberhaupt ausgegeben?

Dazu die Fehlerarithmetik F1 = 2TP/(2TP+FP+FN): welche Fehlerbloecke reichen
fuer >0,95. Das sind Rechnungen, keine Messungen.

Kein Netz, keine Modellaufrufe, keine Aenderung an Gold oder Scorer.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from collections import Counter, defaultdict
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

AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_ab"
KERN = AUS / "paarweise_kern.json"
BUDGET = 12000
TOL = 1e-6
RUNDUNG = 0.05

# Zahlen mit typografischem Minus: U+2212, U+2013 zaehlen als Vorzeichen.
ZAHL = re.compile(r"[-\u2212\u2013]?\d[\d.,\u00a0]*\d|[-\u2212\u2013]?\d")
ZAHLWORT = {"zero": 0, "no": 0, "none": 0, "one": 1, "two": 2, "three": 3, "four": 4,
            "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "eleven": 11, "twelve": 12}
STOPP = {"the", "and", "with", "from", "for", "was", "were", "this", "that", "of", "in",
         "to", "a", "an", "at", "on", "by", "n", "number", "patients", "patient"}


def lade_modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


A = lade_modul("auswertung40", "40_v8_auswertung.py")
G = lade_modul("gate50", "50_gatekeeper.py")


def lade_zeilen(pfad: Path) -> list[dict]:
    if not pfad.exists():
        return []
    return [json.loads(l) for l in pfad.read_text(encoding="utf-8").splitlines() if l.strip()]


def normiere(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def als_zahl(token: str) -> float | None:
    s = token.replace("\u00a0", "").replace(" ", "").replace("\u2212", "-").replace("\u2013", "-")
    if "," in s and "." in s:
        s = s.replace(",", "")
    elif "," in s:
        s = s.replace(",", "") if re.fullmatch(r"-?[1-9]\d{0,2}(?:,\d{3})+", s) else s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def zahlen(text: str, mit_vorzeichen: bool = True) -> list[float]:
    out = []
    for m in ZAHL.finditer(text or ""):
        w = als_zahl(m.group(0))
        if w is None:
            continue
        out.append(w if mit_vorzeichen else abs(w))
    return out


def trifft(wert: float, kandidaten: list[float], tol: float = TOL) -> bool:
    return any(abs(k - wert) <= tol for k in kandidaten)


def worte_als_zahlen(text: str) -> list[float]:
    out = []
    for wort in re.findall(r"[A-Za-z]+", (text or "").lower()):
        if wort in ZAHLWORT:
            out.append(float(ZAHLWORT[wort]))
    return out


def tokens(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z\u00e4\u00f6\u00fc\u00df]{3,}", (text or "").lower())
            if w not in STOPP}


def matching(gold: list[dict], zellen: list[dict]) -> tuple[set[int], list[int], list[int]]:
    """Treffer wie `40_v8_auswertung.analysiere`: je Feld der naechste Wert."""
    used: set[int] = set()
    tp_gold: set[int] = set()
    for gi, g in enumerate(gold):
        kand = [(abs(z["value"] - g["value"]), j) for j, z in enumerate(zellen)
                if j not in used and z["field"] == g["field"]]
        if kand:
            d, j = min(kand)
            if d <= TOL:
                used.add(j)
                tp_gold.add(gi)
    fp = [j for j in range(len(zellen)) if j not in used]
    fn = [gi for gi in range(len(gold)) if gi not in tp_gold]
    return tp_gold, fp, fn


def kennzahlen(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": round(p, 4), "recall": round(r, 4),
            "f1": round(2 * p * r / (p + r) if p + r else 0.0, 4)}


def tabelle_finden(tabellen: list[dict], tabelle_id: str) -> dict | None:
    return next((t for t in tabellen
                 if tabelle_id in (str(t.get("id") or ""), str(t.get("label") or ""))), None)


def zeile_finden(tabelle: dict, label: str) -> dict | None:
    ziel = normiere(label)
    if not ziel:
        return None
    exact = [z for z in tabelle["zeilen"] if normiere(z["label"]) == ziel]
    if exact:
        return exact[0]
    nah = [z for z in tabelle["zeilen"] if ziel and ziel in normiere(z["label"])]
    return nah[0] if nah else None


def spalte_zu_label(tabelle: dict, col_label: str) -> int | None:
    """Spaltenindex zum zitierten Spaltenlabel — nur bei eindeutigem Treffer.

    Wortgleichheit reicht nicht: in Table 2 heissen zwei Spalten
    "Teriflunomide 14 mg + GA"; erst die Zahlen im Kopf (48 week, n = 41) trennen
    sie. Bleiben mehrere Kandidaten, wird abgestanden (None), nicht geraten.
    """
    ziel = tokens(col_label)
    ziel_zahlen = set(zahlen(col_label))
    if not ziel and not ziel_zahlen:
        return None
    bewertet = []
    for i, pfad in enumerate(tabelle.get("spaltenpfade") or []):
        pfad_zahlen = set(zahlen(pfad))
        punkte = len(ziel & tokens(pfad))
        # Exakte Zahlengleichheit ist der staerkere Beleg: "ETN(n=190)n (%)" hat
        # nur ein Wort-Token, ist aber ueber die Zahl eindeutig.
        exakt = bool(ziel_zahlen) and pfad_zahlen == ziel_zahlen
        if ziel and punkte < 2 and not exakt:
            continue
        if ziel_zahlen and not pfad_zahlen <= ziel_zahlen:
            continue
        if not ziel and not pfad_zahlen:
            continue
        bewertet.append((punkte, i))
    if not bewertet:
        return None
    beste = max(p for p, _i in bewertet)
    kand = [i for p, i in bewertet if p == beste]
    return kand[0] if len(kand) == 1 else None


def wert_im_spaltenkopf(tabelle: dict, zelle: dict) -> str:
    """Zahl im Kopf der zitierten Spalte (Spaltenpfad oder Kopfzeile)."""
    wert = zelle["value"]
    i = spalte_zu_label(tabelle, str(zelle.get("col_label") or ""))
    if i is None:
        return ""
    pfad = (tabelle.get("spaltenpfade") or [""] * (i + 1))[i]
    if trifft(wert, zahlen(pfad)):
        return pfad
    kopf = tabelle.get("kopf_zeilen") or 0
    for r in range(min(kopf, len(tabelle["raster"]))):
        text = tabelle["raster"][r][i] if i < len(tabelle["raster"][r]) else ""
        if text and trifft(wert, zahlen(text)):
            return text
    return ""


def fundstellen(tabellen: list[dict], wert: float) -> list[dict]:
    out = []
    for t in tabellen:
        for zeile in t["zeilen"]:
            for spalte, text in enumerate(zeile["werte"]):
                if not text or not trifft(wert, zahlen(text)):
                    continue
                pfad = (t["spaltenpfade"] + [""] * (spalte + 1))[spalte]
                out.append({"tabelle": t.get("label") or t.get("id") or "",
                            "caption": (t.get("caption") or "")[:180],
                            "zeile": zeile["label"], "spalte": spalte,
                            "pfad": re.sub(r"\s+", " ", pfad or "").strip(),
                            "text": text})
    return out


def fundstellen_betrag(tabellen: list[dict], betrag: float) -> list[dict]:
    """Fundstellen eines Betrags, unabhaengig vom gedruckten Vorzeichen."""
    out = []
    for t in tabellen:
        for zeile in t["zeilen"]:
            for spalte, text in enumerate(zeile["werte"]):
                if not text or not trifft(betrag, [abs(w) for w in zahlen(text)]):
                    continue
                pfad = (t["spaltenpfade"] + [""] * (spalte + 1))[spalte]
                out.append({"tabelle": t.get("label") or t.get("id") or "",
                            "zeile": zeile["label"], "spalte": spalte,
                            "pfad": re.sub(r"\s+", " ", pfad or "").strip(), "text": text})
    return out


def prozent_aus_paar(text: str, wert: float) -> bool:
    ns = [n for n in zahlen(text) if n not in (0.0, 1.0, 100.0)]
    for i, a in enumerate(ns):
        for j, b in enumerate(ns):
            if i == j or b == 0:
                continue
            if abs(100.0 * a / b - abs(wert)) <= RUNDUNG:
                return True
    return False


def gatekeeper_variante(zelle: dict, tabellen: list[dict], variante: int) -> tuple[bool, str, float]:
    """0 = strikt wie im Lauf, 1 = + Spaltenkopf, 2 = + Zahlenwörter/Negation.

    Die Zitatpruefung bleibt: ein Zitat, das nicht in der zitierten Tabelle
    steht, wird in keiner Variante akzeptiert.
    """
    tid = str(zelle.get("source_table_id") or "").strip()
    if not tid:
        return False, "ohne source_table_id", zelle["value"]
    if tid.lower() == "text":
        zitat = str(zelle.get("verbatim_quote") or "")
        if not zitat.strip():
            return False, "kein verbatim_quote", zelle["value"]
        if trifft(zelle["value"], zahlen(zitat)):
            return True, "", zelle["value"]
        if variante >= 2 and (trifft(zelle["value"], worte_als_zahlen(zitat))
                              or (zelle["value"] == 0 and re.search(r"\bno\b|\bnone\b", zitat, re.I))):
            return True, "", zelle["value"]
        return False, "Zahl steht nicht im Zitat", zelle["value"]
    tabelle = tabelle_finden(tabellen, tid)
    if tabelle is None:
        return False, "Tabelle nicht im Dokument", zelle["value"]
    zitat = str(zelle.get("verbatim_quote") or "").strip()
    if not zitat:
        return False, "kein verbatim_quote", zelle["value"]
    zelltexte = [str(z.get("text") or "") for z in tabelle.get("zellen", []) if z.get("text")]
    if not any(zitat in t or t in zitat for t in zelltexte):
        return False, "Zitat steht nicht in der Tabelle", zelle["value"]
    if trifft(zelle["value"], zahlen(zitat)):
        wert = G.vorzeichen_aus_quelle(zitat, zelle["value"])
        return True, "", wert if wert is not None else zelle["value"]

    if variante >= 1:
        kopf = wert_im_spaltenkopf(tabelle, zelle)
        if kopf:
            wert = G.vorzeichen_aus_quelle(kopf, zelle["value"])
            return True, "", wert if wert is not None else zelle["value"]
        zeile = zeile_finden(tabelle, str(zelle.get("row_label") or ""))
        bezug = " ".join(zeile["werte"]) if zeile else ""
        if zeile and trifft(zelle["value"], zahlen(bezug)):
            wert = G.vorzeichen_aus_quelle(bezug, zelle["value"])
            return True, "", wert if wert is not None else zelle["value"]
    if variante >= 2:
        zeile2 = zeile_finden(tabelle, str(zelle.get("row_label") or ""))
        for text in (zitat, " ".join(zeile2["werte"]) if zeile2 else ""):
            if not text:
                continue
            if any(abs(abs(w) - abs(zelle["value"])) <= RUNDUNG for w in zahlen(text)):
                wert = G.vorzeichen_aus_quelle(text, zelle["value"])
                return True, "", wert if wert is not None else zelle["value"]
    return False, "Zahl steht nicht im Zitat", zelle["value"]


def gatekeeper_befund(zelle: dict, tabellen: list[dict]) -> dict:
    """Warum fehlt die Zahl im Zitat? Nur belegbare Befunde."""
    wert = zelle["value"]
    tabelle = tabelle_finden(tabellen, str(zelle.get("source_table_id") or ""))
    zitat = str(zelle.get("verbatim_quote") or "")
    befund = {"im_zitat": trifft(wert, zahlen(zitat)),
              "im_zeilentext": False, "im_spaltenkopf": "",
              "rundung": any(abs(abs(n) - abs(wert)) <= RUNDUNG for n in zahlen(zitat)),
              "zahlenwort": trifft(wert, worte_als_zahlen(zitat))
                           or (wert == 0 and bool(re.search(r"\bno\b|\bnone\b", zitat, re.I))),
              "andere_tabelle": False}
    if tabelle is not None:
        befund["im_spaltenkopf"] = wert_im_spaltenkopf(tabelle, zelle)
        zeile = zeile_finden(tabelle, str(zelle.get("row_label") or ""))
        if zeile is not None:
            befund["im_zeilentext"] = trifft(wert, zahlen(" ".join(zeile["werte"])))
    if not befund["im_zitat"] and not befund["im_zeilentext"] and not befund["im_spaltenkopf"]:
        befund["andere_tabelle"] = any(
            trifft(wert, zahlen(text))
            for t in tabellen if t is not tabelle
            for zeile in t["zeilen"] for text in zeile["werte"] if text)
    return befund


def befund_klasse(befund: dict) -> str:
    if befund["im_zitat"]:
        return "zahl_doch_im_zitat"
    if befund["im_spaltenkopf"]:
        return "zahl_im_spaltenkopf"
    if befund["im_zeilentext"]:
        return "zitat_gekuerzt"
    if befund["zahlenwort"]:
        return "zahlwort_oder_negation"
    if befund["rundung"]:
        return "rundung_oder_format"
    if befund["andere_tabelle"]:
        return "falsche_tabelle_zitiert"
    return "nicht_belegt"


def fp_klasse_neu(zelle: dict, gold: list[dict], tabellen: list[dict],
                  rec: dict) -> tuple[str, dict]:
    """Ursache eines FP mit Beleg; `zuordnung_unklar` heisst: nicht entscheidbar."""
    feld, wert = zelle["field"], zelle["value"]
    gold_felder = {g["field"] for g in gold}
    tabelle = tabelle_finden(tabellen, str(zelle.get("source_table_id") or ""))
    stellen = fundstellen(tabellen, wert)
    zeile = zeile_finden(tabelle, str(zelle.get("row_label") or "")) if tabelle else None
    beleg = {"fundstelle": stellen[0] if stellen else None, "n_fundstellen": len(stellen),
             "wert_im_spaltenkopf": ""}

    if feld not in gold_felder:
        # Feld im Gold dieses Records nicht vorgesehen: der Feldsatz passt nicht
        # zum Outcome-Typ. Gleichzeitig pruefen, ob die Fundstelle zum Outcome passt.
        outcome = tokens(str((rec.get("context") or {}).get("outcome") or ""))
        nah = tokens(" ".join([str(stellen[0]["zeile"]) if stellen else "",
                               str(stellen[0]["caption"]) if stellen else ""]))
        return ("feld_nicht_im_gold_gleiches_outcome" if outcome & nah
                else "feld_nicht_im_gold_anderes_outcome"), beleg
    if feld.endswith("group_size"):
        kopf = wert_im_spaltenkopf(tabelle, zelle) if tabelle else ""
        if kopf:
            beleg["wert_im_spaltenkopf"] = kopf
            return "n_aus_spaltenkopf", beleg
        zitat = str(zelle.get("verbatim_quote") or "")
        if "±" in zitat and re.search(r"\(\s*\d+\s*\)", zitat):
            return "analysiertes_n", beleg
    if zeile is not None and tabelle is not None:
        spalten_mit_wert = [i for i, text in enumerate(zeile["werte"])
                            if text and trifft(wert, zahlen(text))]
        ziel = spalte_zu_label(tabelle, str(zelle.get("col_label") or ""))
        if spalten_mit_wert and ziel is not None and ziel not in spalten_mit_wert:
            beleg["spalten_mit_wert"] = spalten_mit_wert
            beleg["ziel_spalte"] = ziel
            return "falsche_spalte", beleg
    return "zuordnung_unklar", beleg


def main() -> int:
    records = lade_zeilen(ROOT / "experiments" / "v8" / "records_95.jsonl")
    kern = set(json.loads(KERN.read_text(encoding="utf-8"))["ids"])
    xml = {p.stem for p in (ROOT / "sources" / "jats_xml").glob("*.xml")}
    records = [r for r in records if r["record_id"] in kern
               and (r.get("document") or {}).get("id") in xml]
    rec_map = {r["record_id"]: r for r in records}

    antworten: dict[str, dict[str, dict]] = defaultdict(dict)
    for z in lade_zeilen(LAUF / "antworten.jsonl"):
        if str(z.get("content") or "").strip():
            antworten[str(z["record_id"])][str(z["arm"])] = z
    ids = [rid for rid in rec_map if all(a in antworten[rid] for a in ("A", "B"))]

    tabellen = JT.alle_tabellen()
    textcache: dict[str, str] = {}

    def text_von(rec: dict) -> str:
        p = REPO / ((rec.get("document") or {}).get("path") or "")
        if str(p) not in textcache:
            textcache[str(p)] = p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""
        return textcache[str(p)]

    gate_zellen: list[dict] = []
    fp_faelle: list[dict] = []
    vorzeichen_faelle: list[dict] = []
    fn_faelle: list[dict] = []
    gate_varianten = {0: [0, 0, 0], 1: [0, 0, 0], 2: [0, 0, 0]}
    summen_b = [0, 0, 0]
    zellzahl = 0
    feldsatz = Counter()
    fp_typ = Counter()

    for rid in ids:
        rec = rec_map[rid]
        pmcid = (rec.get("document") or {}).get("id") or ""
        tabs = tabellen.get(pmcid, [])
        gold = A.gold_zellen(rec)
        zellen, _fehler = EV.parse_zellen(antworten[rid]["B"].get("content") or "")
        zellzahl += len(zellen)
        tp_gold, fp_idx, fn_idx = matching(gold, zellen)
        summen_b[0] += len(tp_gold)
        summen_b[1] += len(fp_idx)
        summen_b[2] += len(fn_idx)
        gold_stellen = tuple(sorted({g["field"].split("_", 1)[1] for g in gold}))
        feldsatz[((rec.get("context") or {}).get("outcome_type") or "-", gold_stellen)] += 1
        volltext = text_von(rec)
        volltext_zahlen = zahlen(volltext)
        volltext_zahlen_alt = A.zahlen(volltext)
        eingabe = JE.baue_eingabe(rec, tabs, volltext, BUDGET)
        eingabe_zahlen = zahlen(eingabe["text"])
        tabs_drin = set(eingabe["tabellen"])

        for variante in gate_varianten:
            behalten = []
            for z in zellen:
                ok, _g, wert = gatekeeper_variante(z, tabs, variante)
                if ok:
                    behalten.append({"field": z["field"], "arm": z["arm"], "value": wert})
            t_gold, f_idx, n_idx = matching(gold, behalten)
            gate_varianten[variante][0] += len(t_gold)
            gate_varianten[variante][1] += len(f_idx)
            gate_varianten[variante][2] += len(n_idx)

        for j, z in enumerate(zellen):
            ok, grund, _w = EV.pruefe(z, tabs)
            if ok:
                continue
            befund = gatekeeper_befund(z, tabs)
            gate_zellen.append({
                "record_id": rid, "feld": z["field"], "arm": z["arm"], "wert": z["value"],
                "zeilenlabel": z.get("row_label", ""), "spaltenlabel": z.get("col_label", ""),
                "tabelle": z.get("source_table_id", ""),
                "zitat": z.get("verbatim_quote", "")[:120],
                "grund": grund, "war_treffer": j not in fp_idx,
                "klasse": befund_klasse(befund),
                "im_spaltenkopf": befund["im_spaltenkopf"][:60]})

        for j in fp_idx:
            z = zellen[j]
            klasse40 = A.fp_klasse({"field": z["field"], "arm": z["arm"], "value": z["value"]},
                                   gold, [(g["field"], g["arm"], g["value"]) for r in records
                                          for g in A.gold_zellen(r)
                                          if r["provenance"]["study_id"] == rec["provenance"]["study_id"]],
                                   volltext_zahlen)
            klasse40_alt = A.fp_klasse({"field": z["field"], "arm": z["arm"], "value": z["value"]},
                                       gold, [(g["field"], g["arm"], g["value"]) for r in records
                                              for g in A.gold_zellen(r)
                                              if r["provenance"]["study_id"] == rec["provenance"]["study_id"]],
                                       volltext_zahlen_alt)
            klasse, beleg = fp_klasse_neu(z, gold, tabs, rec)
            fp_typ[((rec.get("context") or {}).get("outcome_type") or "-",
                    "mean/sd" if z["field"].endswith(("mean", "standard_deviation")) else "zaehlung")] += 1
            fall = {"record_id": rid, "feld": z["field"], "arm": z["arm"], "wert": z["value"],
                    "klasse40": klasse40, "klasse40_alt": klasse40_alt, "klasse": klasse,
                    "outcome_typ": (rec.get("context") or {}).get("outcome_type"),
                    "zeilenlabel": z.get("row_label", ""),
                    "spaltenlabel": z.get("col_label", ""),
                    "zeitpunkt": z.get("timepoint", ""),
                    "wert_in_eingabe": trifft(z["value"], eingabe_zahlen),
                    **beleg}
            fp_faelle.append(fall)

            if klasse40_alt == "vorzeichen_abweichend":
                gedruckt = [st for st in fundstellen_betrag(tabs, abs(z["value"]))
                            if trifft(z["value"], zahlen(st["text"]))]
                partner = [g for g in gold if g["field"] == z["field"] and g["arm"] == z["arm"]
                           and abs(abs(g["value"]) - abs(z["value"])) <= TOL]
                vorzeichen_faelle.append({
                    "record_id": rid, "feld": z["field"], "modell": z["value"],
                    "gold": partner[0]["value"] if partner else None,
                    "klasse_neu": klasse40,
                    "vorzeichen_in_quelle": bool(gedruckt),
                    "zeichen_gedruckt": gedruckt[0]["text"][:40] if gedruckt else "",
                    "zeilenlabel": gedruckt[0]["zeile"][:40] if gedruckt else z.get("row_label", "")[:40],
                    "artefakt": klasse40 != "vorzeichen_abweichend" and bool(gedruckt),
                })

        for gi in fn_idx:
            g = gold[gi]
            felder_ausgegeben = [z for z in zellen if z["field"] == g["field"]]
            naechste = (min(felder_ausgegeben, key=lambda z: abs(z["value"] - g["value"]))
                        if felder_ausgegeben else None)
            in_tabelle = [i for i, t in enumerate(tabs)
                          if any(trifft(g["value"], zahlen(text)) for zeile in t["zeilen"]
                                 for text in zeile["werte"] if text)]
            if any(i in tabs_drin for i in in_tabelle):
                herkunft = "tabelle_eingeschlossen"
            elif in_tabelle:
                herkunft = "tabelle_ausgelassen"
            elif trifft(g["value"], eingabe_zahlen):
                herkunft = "nur_fliessabsatz"
            else:
                herkunft = "nicht_in_eingabe"
            fn_faelle.append({
                "record_id": rid, "feld": g["field"], "gold": g["value"], "herkunft": herkunft,
                "feld_ausgegeben": bool(felder_ausgegeben),
                "naechste_vorhersage": ({"wert": naechste["value"],
                                          "zeitpunkt": naechste.get("timepoint", "")}
                                         if naechste else None)})

    kontrolle = {"tp": summen_b[0], "fp": summen_b[1], "fn": summen_b[2]}
    erwartet = json.loads((AUS / "ab_57.json").read_text(encoding="utf-8"))["arme"]["B"]
    reproduziert = all(kontrolle[k] == erwartet[k] for k in ("tp", "fp", "fn"))

    varianten = {f"v{v}": kennzahlen(*w) for v, w in gate_varianten.items()}
    fp_klassen = Counter(f["klasse"] for f in fp_faelle)
    fp_klassen40 = Counter(f["klasse40"] for f in fp_faelle)
    gate_klassen = Counter(z["klasse"] for z in gate_zellen)
    gate_tp = sum(1 for z in gate_zellen if z["war_treffer"])
    vera = Counter("scorer_artefakt" if f["artefakt"] else "modal_abweichend"
                   for f in vorzeichen_faelle)
    fn_herkunft = Counter(f["herkunft"] for f in fn_faelle)
    fn_ausgabe = Counter("feld_ausgegeben" if f["feld_ausgegeben"] else "feld_nicht_ausgegeben"
                         for f in fn_faelle)

    tp, fp, fn_ = summen_b
    n_schema = fp_klassen.get("feld_nicht_im_gold_gleiches_outcome", 0) \
        + fp_klassen.get("feld_nicht_im_gold_anderes_outcome", 0)
    n_zuordnung = fp - n_schema
    ms_faelle = [f for f in fp_faelle
                 if f["feld"].endswith(("mean", "standard_deviation"))]
    ms_records = len({f["record_id"] for f in ms_faelle})
    scenarien = [
        {"name": "Ist (Arm B)", "tp": tp, "fp": fp, "fn": fn_},
        {"name": f"nur die {n_schema} Feld-Schema-FP weg", "tp": tp, "fp": n_zuordnung, "fn": fn_},
        {"name": f"alle {fp} FP weg, FN bleiben", "tp": tp, "fp": 0, "fn": fn_},
        {"name": f"alle {fp} FP weg, die Haelfte der {fn_} FN geholt",
         "tp": tp + fn_ // 2, "fp": 0, "fn": fn_ - fn_ // 2},
        {"name": f"alle {fp} FP weg, alle {fn_} FN geholt", "tp": tp + fn_, "fp": 0, "fn": 0},
        {"name": "alle FN geholt, FP bleiben", "tp": tp + fn_, "fp": fp, "fn": 0},
    ]
    for s in scenarien:
        s.update(kennzahlen(s["tp"], s["fp"], s["fn"]))

    bericht = {
        "records": len(ids), "zellen_b": zellzahl, "kontrolle": kontrolle,
        "reproduziert_schritt53": reproduziert,
        "gatekeeper": {"verworfen": len(gate_zellen), "davon_treffer": gate_tp,
                       "klassen": dict(gate_klassen), "varianten": varianten,
                       "faelle": gate_zellen},
        "fp": {"gesamt": len(fp_faelle), "klassen": dict(fp_klassen),
               "mean_sd": {"zellen": len(ms_faelle), "records": ms_records},
               "klassen40": dict(fp_klassen40), "outcome_typ": {f"{k[0]}|{k[1]}": v
                                                                for k, v in fp_typ.items()},
               "faelle": fp_faelle},
        "feldsatz": {f"{k[0]}|{'+'.join(k[1])}": v for k, v in feldsatz.items()},
        "vorzeichen": {"gesamt": len(vorzeichen_faelle), "arten": dict(vera),
                       "faelle": vorzeichen_faelle},
        "fn": {"gesamt": len(fn_faelle), "herkunft": dict(fn_herkunft),
               "ausgabe": dict(fn_ausgabe), "faelle": fn_faelle},
        "scenarien": scenarien,
        "hinweis_scenarien": "Rechenscenarien aus TP/FP/FN, keine Messung",
    }
    AUS.mkdir(parents=True, exist_ok=True)
    (AUS / "ab_57_fehlersektion.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (AUS / "ab_57_fehlersektion.md").write_text(
        "\n".join(_md(bericht, varianten, fp_klassen, fp_klassen40, gate_klassen, gate_tp,
                      vera, fn_herkunft, fn_ausgabe, scenarien, fp_faelle, vorzeichen_faelle,
                      gate_zellen, fn_faelle, feldsatz, fp_typ, n_schema, n_zuordnung)) + "\n",
        encoding="utf-8")

    print(f"Records {len(ids)} | Zellen B {zellzahl} | Kontrolle {kontrolle} "
          f"(Schritt 53: {erwartet['tp']}/{erwartet['fp']}/{erwartet['fn']}, reproduziert {reproduziert})")
    print(f"  Gatekeeper: {len(gate_zellen)} verworfen, {gate_tp} Treffer | {dict(gate_klassen)}")
    for name, w in varianten.items():
        print(f"    {name}: TP {w['tp']} FP {w['fp']} FN {w['fn']} F1 {w['f1']:.4f}")
    print(f"  FP-Klassen {dict(fp_klassen)}")
    print(f"  Vorzeichen {dict(vera)} von {len(vorzeichen_faelle)}")
    print(f"  FN {dict(fn_herkunft)} | {dict(fn_ausgabe)}")
    for s in scenarien:
        print(f"  Szenario {s['name']}: F1 {s['f1']:.4f}")
    return 0


def _md(bericht, varianten, fp_klassen, fp_klassen40, gate_klassen, gate_tp, vera,
        fn_herkunft, fn_ausgabe, scenarien, fp_faelle, vorzeichen_faelle, gate_zellen,
        fn_faelle, feldsatz, fp_typ, n_schema, n_zuordnung) -> list[str]:
    w = bericht["kontrolle"]
    md = [
        "# Arm B — Fehlersektion (offline, 0 Modellaufrufe)",
        "",
        f"Grundlage: `run_ab/antworten.jsonl`, {bericht['records']} Kern-Records, "
        f"{bericht['zellen_b']} Zellen. Reproduktion von Schritt 53: "
        f"TP {w['tp']}, FP {w['fp']}, FN {w['fn']} "
        f"({'ja' if bericht['reproduziert_schritt53'] else 'NEIN'}).",
        "",
        "Jede Ursache ist mechanisch belegt (Fundstelle, gedruckter Wert, Vorhandensein "
        "in der Eingabe). Wo der Beleg nicht reicht, steht `zuordnung_unklar`.",
        "",
        "## Ergebnis in einem Absatz",
        "",
        "Zwei der drei vermuteten Fehlerbloecke sind anders, als sie aussehen. Die 15 "
        "Vorzeichen-Faelle sind **kein Modellfehler**: das Modell hat in allen 15 das "
        "gedruckte Minus uebernommen, die Klasse entsteht aus einem Tokenizer-Artefakt "
        "(U+2212). Die 40 Mean/SD-FP liegen **alle** in `continuous`-Records, deren Gold "
        "nur `group_size` fuehrt — ein Feldsatz-Konflikt mit dem Gold, kein Lesefehler. "
        "Der Gatekeeper verliert seine 15 Treffer, weil die Zahl im **Spaltenkopf** "
        "`(n = 41)` steht und nicht im Zeilenzitat; ein korrigierter Check holt alle 15 "
        "zurueck und stellt F1 exakt auf den Stand ohne Gatekeeper.",
        "",
        "Nur beim dritten Verdacht bleibt ein Rest: falsche Population und falscher "
        "Zeitpunkt existieren, aber klein — 2 Zellen nehmen das analysierte n einer "
        "MMRM-Analyse statt des randomisierten n (der ITT/PP-Fall), und das Modell "
        "deklariert bei **keinem** der 50 FP einen Zeitpunkt, weshalb eine "
        "Zeitpunkt-Abweichung hier nicht belegbar ist. Was bleibt, ist nicht Zuordnung, "
        "sondern Vollstaendigkeit: 14 der 22 FN sind Felder, die das Modell gar nicht "
        "ausgegeben hat.",
        "",
        "## 1. Gatekeeper: die 18 verworfenen Zellen",
        "",
        f"Verworfen {bericht['gatekeeper']['verworfen']}, davon **{gate_tp} Treffer** und "
        f"{bericht['gatekeeper']['verworfen'] - gate_tp} bereits falsch.",
        "",
        "| Befund | Zellen |",
        "| --- | ---: |",
    ]
    for k, v in gate_klassen.most_common():
        md.append(f"| `{k}` | {v} |")
    md += [
        "",
        "| Record | Feld | Wert | Treffer | Befund | Zahl im Spaltenkopf | Zitat |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ]
    for z in gate_zellen:
        md.append(f"| `{z['record_id'][-8:]}` | `{z['feld']}` | {z['wert']:g} "
                  f"| {'ja' if z['war_treffer'] else 'nein'} | `{z['klasse']}` "
                  f"| {z['im_spaltenkopf'] or '-'} | {z['zitat'][:50].replace('|', '/')} |")
    md += [
        "",
        "### Korrigierte Varianten, gemessen auf allen "
        f"{bericht['zellen_b']} B-Zellen",
        "",
        "| Variante | TP | FP | FN | Precision | Recall | F1 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    namen = {"v0": "0 strikt (wie im Lauf)", "v1": "1 + Zahl im Spaltenkopf/Zeilentext",
             "v2": "2 + Zahlenwort/Negation/Rundung"}
    for k in ("v0", "v1", "v2"):
        x = varianten[k]
        md.append(f"| {namen[k]} | {x['tp']} | {x['fp']} | {x['fn']} | {x['precision']:.4f} "
                  f"| {x['recall']:.4f} | {x['f1']:.4f} |")
    md += [
        "",
        f"Variante 1 holt {varianten['v1']['tp'] - varianten['v0']['tp']} TP zurueck, "
        f"kostet aber noch {bericht['kontrolle']['tp'] - varianten['v1']['tp']} TP "
        f"(F1 {varianten['v1']['f1']:.4f}). Variante 2 holt auch diese zurueck: "
        f"{varianten['v2']['tp']} TP, {varianten['v2']['fp']} FP, F1 "
        f"{varianten['v2']['f1']:.4f} — **identisch mit dem Stand ohne Gatekeeper**. "
        "Der Check verliert dann keinen einzigen Treffer und entfernt auch keinen "
        "False Positive; er wird damit zur reinen Belegkontrolle. Ein Rueckkanal ist "
        "fuer diese 18 Faelle nicht noetig.",
        "",
        "**Korrektur, konkret:** `verbatim_quote` bleibt Pflicht, aber die Pruefung "
        "akzeptiert zusaetzlich den Kopf der zitierten Spalte (`col_label` gegen "
        "`spaltenpfade` gematcht, Zahl im Kopftext). Ohne diese Erweiterung bestraft der "
        "Check genau die Zellen, die eine Gruppengroesse korrekt aus `(n = 41)` holen.",
        "",
        "## 2. Die 50 False Positives",
        "",
        "| Klasse | Fälle |",
        "| --- | ---: |",
    ]
    for k, v in fp_klassen.most_common():
        md.append(f"| `{k}` | {v} |")
    md += [
        "",
        f"Der groesste Block ({n_schema} Zellen: "
        f"{fp_klassen.get('feld_nicht_im_gold_gleiches_outcome', 0) + fp_klassen.get('feld_nicht_im_gold_anderes_outcome', 0)} "
        "davon Mean/SD) hat ein Feld, das im Gold dieses Records gar nicht vorkommt. "
        "Das ist kein Lesefehler, sondern ein Feldsatz-Konflikt. "
        f"Die restlichen {n_zuordnung} sind Zuordnungsfehler im engeren Sinn.",
        "",
        "### Warum der Feldsatz nicht passt",
        "",
        "| Outcome-Typ | Gold-Felder | Records |",
        "| --- | --- | ---: |",
    ]
    for k, v in feldsatz.most_common():
        typ, felder = k
        md.append(f"| `{typ}` | `{'+'.join(felder)}` | {v} |")
    md += [
        "",
        "| Outcome-Typ | FP-Art | Zellen |",
        "| --- | --- | ---: |",
    ]
    for (typ, art), v in sorted(fp_typ.items(), key=lambda p: -p[1]):
        md.append(f"| `{typ}` | {art} | {v} |")
    md += [
        "",
        f"Alle {bericht['fp']['mean_sd']['zellen']} Mean/SD-FP sitzen in `continuous`-"
        f"Records und stammen aus {bericht['fp']['mean_sd']['records']} Records, deren "
        "Gold **nur** `group_size` fuehrt — die Studie berichtet sehr wohl Mittelwerte, "
        "das Gold dieser Zeile aber nicht. Das Modell liefert also Werte, die im Paper "
        "stehen und trotzdem als FP zaehlen. Diese Zellen sind mit Prompt-Arbeit "
        "nicht zu gewinnen; sie brauchen eine **Gold-Entscheidung** (Feld aufnehmen "
        "oder Record als reine n-Zeile kennzeichnen).",
        "",
        f"### Die {n_zuordnung} uebrigen FP einzeln",
        "",
        "| Record | Feld | Wert | Klasse | Zeilenlabel | Spaltenlabel | Fundstelle |",
        "| --- | --- | ---: | --- | --- | --- | --- |",
    ]
    for f in fp_faelle:
        if f["klasse"].startswith("feld_nicht_im_gold"):
            continue
        st = f["fundstelle"]
        if f.get("wert_im_spaltenkopf"):
            fund = "Kopf: " + f["wert_im_spaltenkopf"][:34]
        elif st:
            fund = f"{st['tabelle']} / {st['zeile'][:20] or st['text'][:16]}"
        else:
            fund = "-"
        md.append(f"| `{f['record_id'][-8:]}` | `{f['feld']}` | {f['wert']:g} | `{f['klasse']}` "
                  f"| {f['zeilenlabel'][:26] or '-'} | {f['spaltenlabel'][:24] or '-'} "
                  f"| {fund.replace('|', '/')} |")
    md += [
        "",
        "## 3. Die 15 Vorzeichen-Faelle",
        "",
        f"| Art | Fälle |",
        "| --- | ---: |",
    ]
    for k, v in vera.most_common():
        md.append(f"| `{k}` | {v} |")
    md += [
        "",
        "| Record | Feld | Modell | gedruckt in der Quelle | Zeile |",
        "| --- | --- | ---: | --- | --- |",
    ]
    for f in vorzeichen_faelle:
        md.append(f"| `{f['record_id'][-8:]}` | `{f['feld']}` | {f['modell']:g} "
                  f"| {f['zeichen_gedruckt'] or '-'} | {f['zeilenlabel'] or '-'} |")
    md += [
        "",
        f"In {sum(1 for f in vorzeichen_faelle if f['artefakt'])} von "
        f"{len(vorzeichen_faelle)} Faellen traegt der gedruckte Wert das Vorzeichen, das "
        "das Modell geliefert hat. Die Klasse `vorzeichen_abweichend` entsteht, weil "
        "`40_v8_auswertung.ZAHL` nur den ASCII-Bindestrich als Minus kennt: `\u22120.063` "
        "wird als `0.063` gelesen, der signierte Wert ist im Text also \"nicht vorhanden\", "
        "sein Betrag schon. Das ist der bekannte Vorzeichen-Artefakt aus Phase 1, hier "
        "zum ersten Mal zellgenau belegt. Die Folge: **kein Vorzeichen-Problem im "
        "Modell, sondern im Scorer** — und die Klasse zaehlt derzeit 15 FP, die keine sind.",
        "",
        "## 4. Die 22 False Negatives",
        "",
        "| Herkunft des Goldwertes | Zellen |",
        "| --- | ---: |",
    ]
    for k, v in fn_herkunft.most_common():
        md.append(f"| `{k}` | {v} |")
    md += ["", "| Ausgabe zum Feld | Zellen |", "| --- | ---: |"]
    for k, v in fn_ausgabe.most_common():
        md.append(f"| `{k}` | {v} |")
    md += [
        "",
        "| Record | Feld | Gold | Herkunft | Feld ausgegeben | naechste Vorhersage |",
        "| --- | --- | ---: | --- | --- | --- |",
    ]
    for f in fn_faelle:
        nv = f["naechste_vorhersage"]
        vorhersage = f"{nv['wert']:g} ({nv['zeitpunkt'][:14] or '-'})" if nv else "-"
        md.append(f"| `{f['record_id'][-8:]}` | `{f['feld']}` | {f['gold']:g} "
                  f"| `{f['herkunft']}` | {'ja' if f['feld_ausgegeben'] else 'nein'} "
                  f"| {vorhersage} |")
    md += [
        "",
        f"In der Eingabe standen {sum(1 for f in fn_faelle if f['herkunft'] != 'nicht_in_eingabe')} "
        f"von {len(fn_faelle)} Goldwerten, davon {fn_herkunft.get('tabelle_ausgelassen', 0)} in "
        "einer Tabelle, die das Budget nicht aufnahm. "
        f"{fn_ausgabe.get('feld_nicht_ausgegeben', 0)} FN sind Felder, die das Modell "
        "gar nicht ausgegeben hat — das ist Auslassung, nicht Fehllesung. Genau dort "
        "setzt Dekomposition an.",
        "",
        "## 5. Fehlerarithmetik bis >0,95",
        "",
        "F1 = 2TP/(2TP+FP+FN); die Zeilen sind Rechnungen mit den heutigen Zellzahlen, "
        "**keine Messungen**:",
        "",
        "| Szenario | TP | FP | FN | F1 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for s in scenarien:
        md.append(f"| {s['name']} | {s['tp']} | {s['fp']} | {s['fn']} | {s['f1']:.4f} |")
    md += [
        "",
        f"Selbst mit **null** FP bleibt F1 bei {scenarien[2]['f1']:.4f}, solange die "
        f"{bericht['kontrolle']['fn']} FN stehen. Precision allein traegt die 0,95 nicht; "
        "der Sprung braucht Recall. Und die 40 Feldsatz-FP verschwinden nicht durch "
        "Prompting, sondern nur durch eine Gold-Entscheidung oder durch ein Schema, das "
        "sich am Outcome-Typ des Records orientiert.",
        "",
        "## 6. Bauplan Stufe 2",
        "",
        _bauplan(bericht, fp_klassen, vera, fn_herkunft, fn_ausgabe, varianten,
                 n_schema, n_zuordnung),
        "",
        "## Grenzen",
        "",
        "- Die Sektion liest dieselben Antworten wie Schritt 53; sie aendert weder Gold "
        "noch Scorer. Der U+2212-Befund ist eine Aussage ueber die Klassifikation, nicht "
        "ueber F1: TP/FP/FN bleiben gleich.",
        "- `feld_nicht_im_gold_*` heisst: das Feld fehlt im Gold **dieses Records**. Ob "
        "der Wert fachlich richtig ist, sagt die Klasse nicht — sie sagt nur, dass er "
        "hier nicht zaehlen kann.",
        "- `zuordnung_unklar` bleibt stehen, wo Fundstelle und Label keine Entscheidung "
        "tragen. Diese Faelle sind einzeln zu lesen.",
        "- Die Szenarien unterstellen, dass eine Fehlerbehebung keine neuen Fehler "
        "erzeugt.",
        "",
    ]
    return md


def _bauplan(bericht, fp_klassen, vera, fn_herkunft, fn_ausgabe, varianten,
             n_schema, n_zuordnung) -> str:
    tp = bericht["kontrolle"]["tp"]
    return "\n".join([
        f"Die Sektion stuetzt vier Eingriffe, keinen mehr. Reihenfolge nach Hebel:",
        "",
        f"1. **Gold-Entscheidung zu den {n_schema} Feldsatz-FP (groesster Hebel, 0 "
        "API-Kosten).** In 14 `continuous`-Records fuehrt das Gold nur `group_size`, "
        "waehrend die Tabelle Mittelwerte druckt. Zwei Wege: (a) die Mean/SD-Zellen "
        "dieser Zeilen ins Gold aufnehmen (Adjudikation, dann steigen TP und FP "
        "gemeinsam), oder (b) die Records als reine n-Zeilen kennzeichnen und das "
        "Schema anweisen, fuer sie **keine** Mean/SD-Zellen zu liefern. (b) ist "
        "billiger, (a) ist ehrlicher am Paper. Ohne Entscheidung bleibt der Block "
        "eine Konstante im Nenner.",
        "",
        f"2. **Schema am Outcome-Typ ausrichten (Prompt, kein Gold).** `binary` -> "
        "`group_size` + `events`, `continuous` -> `group_size` + `mean` + "
        "`standard_deviation`, je Zeitpunkt genau eine Zelle pro Arm. Die heutigen "
        f"{n_zuordnung} Zuordnungs-FP sind fast alle Randfaelle dieses Schemas: n aus "
        "dem Spaltenkopf, analysiertes n aus `± SE (n)`, Wert aus der Nachbarspalte.",
        "",
        f"3. **Zitat-Check um den Spaltenkopf erweitern (Code, sofort).** Messung oben: "
        f"Variante 1 holt {varianten['v1']['tp'] - varianten['v0']['tp']} TP zurueck, "
        f"F1 {varianten['v0']['f1']:.4f} -> {varianten['v1']['f1']:.4f}, und sie behaelt "
        "nur Zellen, deren Zahl in der zitierten Tabelle gedruckt steht. Ein Rueckkanal "
        "('Zelle verworfen, bitte neu belegen') ist damit unnoetig — er waere erst "
        "sinnvoll, wenn ein Zitat fehlt, nicht wenn es nur die falsche Zeile nennt.",
        "",
        "4. **Dekomposition je Tabelle und Ziel-Outcome (der eigentliche Netzlauf).** "
        f"Die {fn_ausgabe.get('feld_nicht_ausgegeben', 0)} FN ohne jede Ausgabe zum Feld "
        "sind der Beleg, dass ein Prompt fuer den ganzen Artikel Zeilen uebersieht. "
        "Fokus pro (Record x Tabelle) mit Pflicht, jede Zeile mit Outcome-Bezug "
        "entweder zu belegen oder ausdruecklich zu verneinen, macht Recall pruefbar.",
        "",
        f"**Reihenfolge mit Kosten:** 1 und 2 sind offline entscheidbar, 3 ist eine "
        "Code-Aenderung mit Trockenlauf, 4 kostet einen Netzlauf von grob 120-170 "
        "Aufrufen (Record x Tabelle). Solange 1 offen ist, kann 4 die 0,95 nicht "
        f"zeigen: {n_schema} von 50 FP sind dann rechnerisch nicht erreichbar.",
        "",
        f"**Was das realistisch bedeutet:** die 0,95 ist nicht durch Modellarbeit "
        f"allein zu holen. Mit {tp} TP, {bericht['kontrolle']['fp']} FP und "
        f"{bericht['kontrolle']['fn']} FN liegt die Obergrenze bei sauberer Precision "
        f"bei 0,9463. Erst Gold-Entscheidung plus Recall-Gewinn machen daraus >0,95.",
    ])


if __name__ == "__main__":
    raise SystemExit(main())
