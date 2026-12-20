"""Erzeugt die Prueflisten. Liest nur; rechnet keine Meta-Analyse.

Jeder Beleg wird im Volltext der Kopie gesucht und als ganzer Satz mit
Abschnitt ausgegeben. Fehlt ein Beleg oder eine Tabellenzelle, bricht das
Skript ab. Eine vorhandene Pruefliste wird nicht ueberschrieben, sobald
jemand etwas eingetragen hat.
"""
import csv
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, ".")
from research_agent.meta import regelwerk as rw

HIER = Path(__file__).parent
sys.path.insert(0, str(HIER))
from angaben import A, WEITERE

KOPIE = Path("data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2")
STATUS = json.loads(Path("analysis/smartphone_regelwerk_20261220/status_pubmed.json").read_text(encoding="utf-8"))
FEHLT = "im Text nicht gefunden"
db = sqlite3.connect(f"file:{(KOPIE / 'lauf.db').resolve().as_posix()}?mode=ro", uri=True)
db.row_factory = sqlite3.Row
studien = {z["pmcid"]: z for z in db.execute("SELECT * FROM v2_studien WHERE stand IN ('Pearson','Spearman','ungeklärt')")}
gelesen = {g["pmcid"] for g in json.loads((KOPIE / "berichte_original/lauf.json").read_text(encoding="utf-8"))["gatekeeper"] if g["eingeschlossen"]}
fehler = []


def saetze(artikel):
    """(Abschnitt, Satz) fuer den ganzen Text samt Bildunterschriften."""
    aus = []
    for a in artikel.findall("front/article-meta/abstract"):
        aus += [("Abstract", s) for q in (a.findall(".//p") or [a]) for s in rw._saetze(rw._text(q))]
    for sec in artikel.findall("body/sec"):
        kopf = rw._text(sec.find("title")) or "Text"
        for q in sec.iter():
            if q.tag == "p":
                ort = kopf
                for unter in sec.iter("sec"):
                    if q in list(unter.iter("p")) and rw._text(unter.find("title")):
                        ort = f"{kopf} > {rw._text(unter.find('title'))}" if unter is not sec else kopf
                aus += [(ort, s) for s in rw._saetze(rw._text(q))]
    for tw in artikel.iter("table-wrap"):       # ganze Tabelle als Beleg, nur fuer Fallzahlen
        if tw.find(".//table") is not None:
            aus.append((rw._text(tw.find("label")), rw._text(tw.find(".//table"))))
    return aus


def richtung(text, schlaf):
    """Wie deutlich die Skalenrichtung gedruckt ist."""
    if text == FEHLT:
        return "Richtung nicht gedruckt"
    wort = r"poor|worse|better|bad |greater SA|disorder" if schlaf else r"addict|dependen|risk|severity|tendency|problematic|PSU|SA\b|agree|inclination"
    ohne = re.sub(r"(?i)or (higher|lower|less|more)|(higher|more|less) than \w+", "", text)
    if re.search(r"(?i)scores?.*increase.*decreases", text):
        return "Richtung ausdrücklich gedruckt"
    if re.search(rf"(?i)(higher|lower|greater|better|worse|increase)[^.]{{0,90}}({wort})", ohne) or re.search(r"(?i)severe difficulty|very poor|terrible to", text):
        return "Richtung ausdrücklich gedruckt"
    if re.search(r"(?i)cut-?\s?off|[<>≥]|above|more than|or higher|higher than", text):
        return "Richtung nur über einen Grenzwert belegt"
    return "Richtung nicht ausdrücklich gedruckt"


def beleg(pmcid, alle, anfang, feld):
    if not anfang:
        return FEHLT, ""
    if anfang == "@RICHTUNG":
        treffer = [x for x in alle if re.search(r"(?i)sleep|PSQI|score", x[1]) and
                   re.search(r"(?i)(higher|lower|larger|greater)[^.]{0,80}(poorer|worse|better|lower) |poorer the|worse the", x[1])]
        treffer = [x for x in treffer if re.search(r"(?i)sleep|the score", x[1])]
    elif ".*" in anfang or "|" in anfang:
        treffer = [x for x in alle if re.match(anfang, x[1])]
    else:
        treffer = [x for x in alle if x[1].startswith(anfang)] or [x for x in alle if anfang in x[1]]
    if not treffer:
        fehler.append(f"{pmcid} {feld}: Beleg nicht gefunden: {anfang}")
        return "FEHLER", ""
    haupt = [x for x in treffer if x[0] != "Abstract"]
    ort, satz = (haupt or treffer)[0]
    return satz, ort


def zelle(pmcid, artikel, tab):
    nr, zeile, spalte, wert = tab
    for tw in artikel.iter("table-wrap"):
        if rw._text(tw.find("label")).rstrip(".: ") != nr:
            continue
        gitter = rw._gitter(tw.find(".//table"))
        gruppe = ""
        for z in gitter:
            if z[0] and not any(z[1:]):
                gruppe = z[0]           # Zwischenzeile: Name der folgenden Werte
            if zeile not in z[:2] and not (zeile == gruppe and z[0] == "Correlation coefficient"):
                continue
            for i, c in enumerate(z):
                kopf = [k[i] for k in gitter[:3] if i < len(k)]
                if c == wert and spalte in kopf:
                    name = spalte
                    if re.fullmatch(r"\d\.?", spalte):      # Nummer im Kopf: Name der so nummerierten Zeile
                        ziffer = spalte.rstrip(".")
                        namen = [" ".join(x[:2]) if x[0].rstrip(".") == ziffer else x[0] for x in gitter[1:]
                                 if re.match(rf"{ziffer}(\D|$)", x[0])]
                        if namen:
                            name = f"{spalte} (= {namen[0]})"
                    schlaf = r"(?i)sleep|PSQ|\bSQI?\b|\bSCI\b|T\d SD\b"
                    handy = r"(?i)phone|SAS|\bSA\b|\bPSU\b|SABAS|SPAS|Mobile"
                    if not any(re.search(schlaf, x) and re.search(handy, y) for x, y in ((zeile, name), (name, zeile))) and zeile != "SAS-SV versus PSQI":
                        fehler.append(f"{pmcid}: Zeile/Spalte passt nicht zum Paar: {zeile} / {name}")
                    return f"{nr}, Zeile \"{zeile}\", Spalte \"{name}\"", " | ".join(x for x in z if x), rw._text(tw.find("caption"))
    fehler.append(f"{pmcid}: Zelle nicht gefunden: {tab}")
    return "FEHLER", "", ""


def literatur(artikel):
    m = artikel.find("front/article-meta")
    namen = [f"{rw._text(c.find('.//surname'))} {''.join(x[0] for x in re.split(r'[ -]', rw._text(c.find('.//given-names'))) if x)}"
             for c in m.findall("contrib-group/contrib") if c.get("contrib-type", "author") == "author" and c.find(".//surname") is not None]
    if not namen:
        fehler.append(f"{rw._text(m.find('title-group/article-title'))[:60]}: keine Autoren gefunden")
    autor = ", ".join(namen[:3]) + (" et al." if len(namen) > 3 else "")
    jahr = min((rw._text(d.find("year")) for d in m.findall("pub-date") if d.find("year") is not None), default="")
    journal = rw._text(artikel.find("front/journal-meta//journal-title"))
    band, heft = rw._text(m.find("volume")), rw._text(m.find("issue"))
    seiten = "-".join(x for x in (rw._text(m.find("fpage")), rw._text(m.find("lpage"))) if x) or rw._text(m.find("elocation-id"))
    doi = next((rw._text(i) for i in m.findall("article-id") if i.get("pub-id-type") == "doi"), "")
    return f"{autor} ({jahr}). {rw._text(m.find('title-group/article-title'))}. {journal}, {band}{f'({heft})' if heft else ''}, {seiten}.", doi, seiten


def zeile(pmcid):
    d, a = studien[pmcid], A[pmcid]
    art = rw.lies((KOPIE / "fulltext" / f"{pmcid}.xml").read_text(encoding="utf-8"))
    alle = saetze(art)
    lit, doi, seiten = literatur(art)
    herkunft = ("alter Pool" if d["original_r"] is not None else
                "neu vorgeschlagen (im alten Lauf gelesen, nicht gepoolt)" if pmcid in gelesen else "neu vorgeschlagen (im alten Lauf nie gelesen)")
    if d["stand"] == "ungeklärt":
        herkunft = herkunft.replace("neu vorgeschlagen", "neu, nur als ungeklärter Fall")
    if a["tab"]:
        fund, tabzeile, titel = zelle(pmcid, art, a["tab"])
        zitat_tab = f"{titel} || {tabzeile}"
    else:
        fund, zitat_tab = "nur im Fließtext", ""
    satz, ort = beleg(pmcid, alle, a["satz"], "Wert")
    weitere = []
    for w in WEITERE.get(pmcid, []):
        if isinstance(w, tuple):
            stelle, text, _ = zelle(pmcid, art, w)
            weitere.append(f"{stelle}: {w[3]} || {text}")
        else:
            text, wo = beleg(pmcid, alle, w, "weiterer Wert")
            weitere.append(f"{wo}: {text}")
    fuss = " ".join(rw._text(x) for t in art.iter("table-wrap") if a["tab"] and rw._text(t.find("label")).rstrip(".: ") == a["tab"][0]
                    for x in t.findall("table-wrap-foot"))
    r = a["r"] or d["r_gedruckt"]
    r = r.replace("−", "-").replace("–", "-")
    wert = re.findall(r"-?\d\.\d+", r)[0]

    def enthaelt(text):
        zahlen = re.findall(r"(?<![\d.])-?\d?\.\d+", re.sub(r"(?<=\d),(?=\d)", ".", re.sub("[−–]", "-", text)))
        return float(wert) in [float(x) for x in zahlen]
    if a["tab"] and not enthaelt(a["tab"][3]):
        fehler.append(f"{pmcid}: r {r} passt nicht zur Zelle {a['tab'][3]}")
    if a["satz"] and not enthaelt(satz):
        fehler.append(f"{pmcid}: r {r} steht nicht im Satz: {satz[:200]}")
    n = a["n"] or d["n"]
    n_satz, n_ort = beleg(pmcid, alle, a["n_b"], "n")
    if pmcid != "PMC10294134" and not re.search(rf"(?<!\d){n}(?!\d)", n_satz.replace(",", "")) and \
            pmcid != "PMC12513410":
        fehler.append(f"{pmcid}: n {n} steht nicht im Beleg: {n_satz[:200]}")
    n_art = "steht an der Korrelationstabelle" if a["tab"] and re.search(
        rf"(?i)n\s*=\s*{n}(?!\d)", (zitat_tab + " " + " ".join(rw._text(x) for t in art.iter("table-wrap") if rw._text(t.find("label")).rstrip(".: ") == a["tab"][0]
                                                             for x in t.findall("table-wrap-foot"))).replace(",", "")) else \
        "ausgewertete Stichprobe; an der Korrelation selbst ist kein n gedruckt"
    if pmcid == "PMC13833705":
        n_art = "steht in der Tabellenzeile"
    st = STATUS[pmcid]
    ruf = [v["typ"] for v in st["verweise"] if re.search("(?i)retract|erratum|concern|correct", v["typ"])]
    h, ho = beleg(pmcid, alle, a["h_b"], "Handy-Skala")
    hr, hro = beleg(pmcid, alle, a["hr_b"], "Handy-Richtung")
    sl, so = beleg(pmcid, alle, a["s_b"], "Schlaf-Skala")
    sr, sro = beleg(pmcid, alle, a["sr_b"], "Schlaf-Richtung")
    ar, aro = beleg(pmcid, alle, a["art_b"], "Korrelationsart")
    return {
        "nr": d["nr"], "pmcid": pmcid, "pmid": st["pmid"], "doi": doi, "link": f"https://pmc.ncbi.nlm.nih.gov/articles/{pmcid}/",
        "literatur": lit, "gruppe": "ungeklärt" if d["stand"] == "ungeklärt" else "vorgemerkt", "herkunft": herkunft,
        "fundstelle": fund + (f"; Satz in: {ort}" if ort else ""), "seite": "nicht bestimmbar (XML ohne Seitenzahlen)" + (f"; Artikel {seiten}" if seiten else ""),
        "zitat_tabelle": zitat_tab, "tabellen_fussnote": fuss, "zitat_satz": "" if satz == FEHLT else satz, "weitere_werte": " ## ".join(weitere),
        "alter_lauf_r_n": f"r {d['original_r']}, n {d['original_n']}" if d["original_r"] is not None else "",
        "handy_variable": a["h"], "handy_beleg": h, "handy_ort": ho, "handy_richtung": richtung(hr, False), "handy_richtung_beleg": hr,
        "schlaf_variable": a["sl"], "schlaf_beleg": sl, "schlaf_ort": so,
        "korrelationsart": a["art"], "korrelationsart_beleg": ar, "korrelationsart_ort": aro,
        "r_gedruckt": r, "vorzeichen": "negativ" if r.startswith("-") else "positiv",
        "n": n, "n_bezug": n_art, "n_beleg": n_satz, "n_ort": n_ort,
        "schlaf_richtung": a["richtung"], "schlaf_richtung_nachweis": richtung(sr, True), "schlaf_richtung_beleg": sr, "umpolung": a["umpolung"],
        "status_hinweis": ("PubMed: " + ", ".join(ruf) if ruf else "PubMed 2026-12-20: kein Rückzug, keine Korrektur") + (f" | {a['hinweis']}" if a["hinweis"] else ""),
        "probleme": a["probleme"] or "keine gefunden", "ki_vorschlag": a["vorschlag"],
        "mensch_status": "offen", "mensch_r": "", "mensch_n": "", "mensch_name": "", "mensch_datum": "", "mensch_kommentar": ""}


if __name__ == "__main__":
    listen = {"pruefliste_22_vorgemerkt.csv": [p for p in studien if studien[p]["stand"] != "ungeklärt"],
              "faelle_18_ungeklaert.csv": [p for p in studien if studien[p]["stand"] == "ungeklärt"]}
    a, b = map(set, listen.values())
    assert len(a) == 22 and len(b) == 18 and not a & b and a | b == set(A), (len(a), len(b), set(A) ^ (a | b))
    fertig = {}
    for name, menge in listen.items():
        reihen = [zeile(p) for p in menge]
        fertig[name] = sorted(reihen, key=lambda z: (not z["korrelationsart"].startswith("Pearson"), z["herkunft"] != "alter Pool", z["nr"] or "T", z["pmcid"]))
    if fehler:
        raise SystemExit("\n".join(fehler))
    for name, reihen in fertig.items():
        ziel = HIER / name
        if ziel.exists() and any(z["mensch_status"] != "offen" or z["mensch_name"] for z in csv.DictReader(open(ziel, encoding="utf-8-sig"), delimiter=";")):
            raise SystemExit(f"{name} enthält schon menschliche Einträge; nichts überschrieben.")
        with ziel.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, list(reihen[0]), delimiter=";", lineterminator="\n")
            w.writeheader()
            w.writerows(reihen)
        print(name, len(reihen))
    (HIER / "daten.json").write_text(json.dumps(fertig, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    from berichte import schreibe
    schreibe(HIER, *fertig.values())
