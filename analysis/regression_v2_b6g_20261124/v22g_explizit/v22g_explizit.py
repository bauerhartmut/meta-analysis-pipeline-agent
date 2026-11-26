"""V2.2-G: Strenger Explizit-Check fuer die 125 group_size-FN-Zellen.

Klassen je Zelle:
 A) explizit_n     - Goldwert direkt nach `n =` / `N =` / `(n` / `n=`
 B) explizit_satz  - Goldwert (Ziffer oder ausgeschriebene Zahl <= 100) im
                     Abstand <= 40 Zeichen zu Teilnehmernomen oder zu
                     randomized/enrolled/allocated/assigned/analysed
 C) abgeleitet     - nicht explizit, aber v * k (k = 2..12) ist eine im Text
                     genannte Gesamtzahl bei Teilnehmern
 D) nur_zufallstreffer - v kommt vor, aber ohne Teilnehmerbezug
 E) nicht_gefunden - v kommt im Text nicht vor

Nur lesend, kein Modellaufruf.
"""
from __future__ import annotations
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

OUT = Path(__file__).resolve().parent
AUD = REPO / "analysis/regression_v2_b6g_20261124/missing_field_audit_phase1/audit_truncation_zeilen.csv"
RECORDS_FILE = REPO / "public_benchmark/extended_benchmark/records/yun699_volltext_v2.jsonl"
MD_DIR = REPO / "public_benchmark/raw_data/yun_volltexte_20261121/markdown_v2"

# Teilnehmernomen (Basisliste aus dem Auftrag, Erweiterungen markiert).
NOMEN = [
    "patients", "participants", "subjects", "women", "men", "children",
    "infants", "animals", "goats", "rats", "mice", "eyes", "teeth",
    # Erweiterungen (dokumentiert im Bericht):
    "adults", "volunteers", "individuals", "persons", "people", "cases",
    "dogs", "rabbits", "sheep", "pigs", "monkeys", "piglets", "lambs",
    "foetuses", "fetuses", "neonates",
]
VERBEN = ["randomized", "randomised", "enrolled", "allocated", "assigned",
          "analysed", "analyzed", "included", "recruited", "studied"]

SPELL = {0: "zero", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five",
         6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
         11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
         15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen",
         19: "nineteen"}
ZEHNER = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty",
          7: "seventy", 8: "eighty", 9: "ninety"}


def wort(n: int) -> str | None:
    """Englische Zahlwortform fuer 1..999 (nur fuer die Suche)."""
    if n < 1 or n > 999:
        return None
    if n < 20:
        return SPELL[n]
    if n < 100:
        z, r = divmod(n, 10)
        return ZEHNER[z] + ("-" + SPELL[r] if r else "")
    h, r = divmod(n, 100)
    rest = (" " + wort(r)) if r else ""
    return SPELL[h] + " hundred" + rest


def varianten(v: int) -> list[str]:
    aus = [str(v)]
    if v >= 1000:
        aus.append(f"{v:,}")
    return aus


def muster_zahl(v: int, mit_wort: bool) -> str:
    """Ziffernform mit Zifferngrenzen, Zahlwort mit Buchstabengrenzen.

    Wichtig: ohne Buchstabengrenze trifft "eight" auch in "weight".
    """
    ziffern = "|".join(re.escape(x) for x in varianten(v))
    teile = ["(?<![0-9.,])(?:" + ziffern + ")(?![0-9.,])"]
    if mit_wort:
        w = wort(v)
        if w:
            wort_muster = w.replace("-", "[- ]").replace(" ", r"\s+")
            # Gross-/Kleinschreibung: Zahlwoerter stehen oft am Satzanfang.
            teile.append("(?<![A-Za-z])(?i:" + wort_muster + ")(?![A-Za-z])")
    return "(?:" + "|".join(teile) + ")"


def read_csv(pfad: Path) -> list[dict]:
    with open(pfad, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def volltext(doc_id: str) -> str:
    p = MD_DIR / f"{doc_id}.md"
    return p.read_text(encoding="utf-8", errors="replace") if p.is_file() else ""


def abschnitt(text: str, pos: int) -> str:
    kopf = text[:pos]
    treffer = list(re.finditer(r"^#{1,6}\s*(.+)$", kopf, flags=re.M))
    return treffer[-1].group(1).strip() if treffer else "(kein Abschnitt)"


def kategorie(text: str, pos: int, zeile: str) -> str:
    if "|" in zeile:
        return "Tabelle"
    titel = abschnitt(text, pos).lower()
    if "abstract" in titel:
        return "Abstract"
    if any(w in titel for w in ("method", "material", "patient", "participant",
                                "design", "procedure", "surgical", "statistic",
                                "intervention", "population", "grouping",
                                "randomi", "study")):
        return "Methoden"
    if any(w in titel for w in ("result", "outcome", "finding", "efficacy",
                                "safety", "assessment", "analysis")):
        return "Ergebnisse"
    return f"Sonstige: {abschnitt(text, pos)}"


def zeile_um(text: str, pos: int) -> str:
    start = text.rfind("\n", 0, pos) + 1
    ende = text.find("\n", pos)
    return text[start:ende if ende != -1 else len(text)]


def kontext(text: str, pos: int, ende: int, breite: int = 40) -> str:
    a = max(0, pos - breite)
    b = min(len(text), ende + breite)
    return re.sub(r"\s+", " ", text[a:b]).strip()


EINHEITEN = ("week", "day", "month", "year", "hour", "min", "mg", "ml", "mm",
             "kg", "cm", "%", "point", "score", "mmhg", "time", "cycle",
             "repetition", "session", "dose", "gy", "sec")
NOMEN_MUSTER = "|".join(re.escape(n) for n in NOMEN)


def total_bei_teilnehmern(text: str, pos: int, ende: int) -> str:
    """Gesamtzahl direkt bei einem Teilnehmernomen (streng, max. 3 Woerter dazwischen).

    Verhindert Treffer wie "24 weeks ... goats", die nur zufaellig im Fenster liegen.
    """
    nach = text[ende:ende + 40].lower()
    m = re.match(r"[\s,]*((?:[a-z][a-z-]*\s+){0,3})(" + NOMEN_MUSTER + r")\b", nach)
    if m and not any(u in m.group(1) for u in EINHEITEN):
        return m.group(2)
    vor = text[max(0, pos - 25):pos].lower()
    m2 = re.search(r"(" + NOMEN_MUSTER + r")\s+(?:of\s+|were\s+|was\s+)?$", vor)
    if m2:
        return m2.group(1)
    return ""


ZAHLWORT = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
           "2": 2, "3": 3, "4": 4, "5": 5, "6": 6}


def gruppen_anzahl(text: str, pos: int, ende: int) -> int | None:
    """Im Text genannte Gruppenzahl in der Naehe der Gesamtzahl (2..6)."""
    fenster = text[max(0, pos - 320):ende + 320].lower()
    m = re.search(r"\b(two|three|four|five|six|2|3|4|5|6)\s*(?:treatment\s+|study\s+|experimental\s+)?groups?\b", fenster)
    return ZAHLWORT[m.group(1)] if m else None


def naehe_teilnehmer(text: str, pos: int, ende: int, breite: int = 40) -> tuple[bool, str]:
    a = max(0, pos - breite)
    b = min(len(text), ende + breite)
    fenster = text[a:b].lower()
    for n in NOMEN:
        if re.search(r"\b" + re.escape(n) + r"\b", fenster):
            return True, n
    for v in VERBEN:
        if re.search(r"\b" + re.escape(v) + r"\b", fenster):
            return True, v
    return False, ""


def klassifiziere(text: str, v: int) -> dict:
    """Liefert Klasse und Fundstelle fuer eine Zelle."""
    if not text:
        return {"klasse": "E", "beleg": "kein Volltext", "kontext": "", "abschnitt": ""}
    # A) n =
    pat_a = re.compile(r"(?i)(?:\bn\s*=\s*|\(\s*n\s*=\s*)" + muster_zahl(v, False))
    for m in pat_a.finditer(text):
        z = zeile_um(text, m.start())
        return {"klasse": "A", "beleg": f"n= {v}", "kontext": kontext(text, m.start(), m.end()),
                "abschnitt": kategorie(text, m.start(), z), "zeile": z.strip()[:200]}
    # B) Satz mit Teilnehmernomen
    pat_b = re.compile(muster_zahl(v, True))
    treffer_b = None
    for m in pat_b.finditer(text):
        nah, wort = naehe_teilnehmer(text, m.start(), m.end())
        if nah:
            treffer_b = (m, wort)
            break
    if treffer_b:
        m, wort = treffer_b
        z = zeile_um(text, m.start())
        return {"klasse": "B", "beleg": f"naehe:{wort}", "kontext": kontext(text, m.start(), m.end()),
                "abschnitt": kategorie(text, m.start(), z), "zeile": z.strip()[:200]}
    # C) abgeleitet: v * k ist Gesamtzahl bei Teilnehmern, wobei k die im Text
    #    genannte Gruppenzahl sein muss (kein beliebiger Teiler).
    for k in range(2, 7):
        gesamt = v * k
        pat_c = re.compile(muster_zahl(gesamt, True))
        for m in pat_c.finditer(text):
            wort = total_bei_teilnehmern(text, m.start(), m.end())
            if not wort:
                continue
            genannt = gruppen_anzahl(text, m.start(), m.end())
            if genannt != k:
                continue
            z = zeile_um(text, m.start())
            return {"klasse": "C", "beleg": f"{v} x {k} = {gesamt} ({wort}, {k} Gruppen)",
                    "kontext": kontext(text, m.start(), m.end()),
                    "abschnitt": kategorie(text, m.start(), z), "zeile": z.strip()[:200]}
    # D) nur Zufallstreffer (Hinweis, wenn der Satzbezug nur weiter entfernt liegt)
    for m in pat_b.finditer(text):
        z = zeile_um(text, m.start())
        weit, wort_weit = naehe_teilnehmer(text, m.start(), m.end(), breite=120)
        return {"klasse": "D", "beleg": "Fund ohne Teilnehmerbezug im 40-Zeichen-Fenster",
                "satzbezug_weit": weit, "satzbezug_wort": wort_weit,
                "kontext": kontext(text, m.start(), m.end()),
                "abschnitt": kategorie(text, m.start(), z), "zeile": z.strip()[:200]}
    # E) nicht gefunden
    return {"klasse": "E", "beleg": "Zahl nicht im Text", "kontext": "", "abschnitt": ""}


def main() -> int:
    zeilen = read_csv(AUD)
    prompt = [z for z in zeilen if z["status"] == "im_prompt_trotzdem_fn"]
    gs = [z for z in prompt if z["field"].split("_", 1)[-1] == "group_size"]

    texte: dict[str, str] = {}
    ergebnis = []
    for z in gs:
        doc = z["dokument_id"]
        if doc not in texte:
            texte[doc] = volltext(doc)
        v = float(z["gold_value"])
        vi = int(round(v))
        info = klassifiziere(texte[doc], vi) if abs(v - vi) < 1e-9 else {
            "klasse": "nicht geprüft", "beleg": "Goldwert nicht ganzzahlig", "kontext": "", "abschnitt": ""}
        ergebnis.append({
            "record_id": z["record_id"],
            "split": "dev379" if z["split"] == "dev379" else "disjunkt320",
            "dokument": doc,
            "arm": z["arm"],
            "gold": v,
            "klasse": info["klasse"],
            "beleg": info.get("beleg", ""),
            "abschnitt": info.get("abschnitt", ""),
            "kontext": (info.get("kontext") or "")[:80],
            "satzbezug_weit": info.get("satzbezug_weit", False),
            "satzbezug_wort": info.get("satzbezug_wort", ""),
            "zeile": (info.get("zeile") or "")[:200],
        })

    def agg(rows: list[dict]) -> dict:
        zellen = Counter(r["klasse"] for r in rows)
        recs = defaultdict(set)
        docs = defaultdict(set)
        for r in rows:
            recs[r["klasse"]].add(r["record_id"])
            docs[r["klasse"]].add(r["dokument"])
        dok_top = {k: Counter(r["dokument"] for r in rows if r["klasse"] == k).most_common(5)
                   for k in sorted(zellen)}
        return {
            "zellen_je_klasse": dict(sorted(zellen.items())),
            "records_je_klasse": {k: len(v) for k, v in sorted(recs.items())},
            "dokumente_je_klasse": {k: len(v) for k, v in sorted(docs.items())},
            "dokumente_top5_je_klasse": dok_top,
        }

    dev = [r for r in ergebnis if r["split"] == "dev379"]
    dis = [r for r in ergebnis if r["split"] == "disjunkt320"]

    # Records je Dokument in Klasse A+B
    ab_records = {(r["record_id"], r["dokument"]) for r in ergebnis if r["klasse"] in ("A", "B")}
    je_dok = Counter(d for _r, d in ab_records)

    werte = [float(z["gold_value"]) for z in prompt]
    klein = sum(1 for w in werte if w <= 30)
    klein_gs = sum(1 for z in gs if float(z["gold_value"]) <= 30)

    res = {
        "zellen_gesamt": len(ergebnis),
        "d_mit_weitem_satzbezug": sum(1 for r in ergebnis if r["klasse"] == "D" and r.get("satzbezug_weit")),
        "dev": agg(dev),
        "disjunkt": agg(dis),
        "gesamt": agg(ergebnis),
        "records_je_dokument_klasse_ab": {
            "records_gesamt": len(ab_records),
            "dokumente_gesamt": len(je_dok),
            "top5": je_dok.most_common(5),
        },
        "kleine_goldwerte": {
            "im_prompt_zellen_gesamt": len(prompt),
            "gold_werte_le_30": klein,
            "group_size_zellen_gesamt": len(gs),
            "group_size_gold_werte_le_30": klein_gs,
        },
        "nomenliste": NOMEN,
        "erweiterungen_nomen": ["adults", "volunteers", "individuals", "persons", "people",
                                "cases", "dogs", "rabbits", "sheep", "pigs", "monkeys",
                                "piglets", "lambs", "foetuses", "fetuses", "neonates"],
        "zellen": ergebnis,
    }
    (OUT / "v22g_explizit.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")

    for teil in ("gesamt", "dev", "disjunkt"):
        print(teil, json.dumps(res[teil]["zellen_je_klasse"], ensure_ascii=False),
              "records", json.dumps(res[teil]["records_je_klasse"], ensure_ascii=False))
    print("A+B records je Dokument:", json.dumps(res["records_je_dokument_klasse_ab"], ensure_ascii=False))
    print("kleine Goldwerte:", json.dumps(res["kleine_goldwerte"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
