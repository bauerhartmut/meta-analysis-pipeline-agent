"""Erzeugt Pruefblaetter, Eingabeboegen und Prioritaetenliste. Rechnet nichts."""
import csv
import html
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True          # im eingefrorenen Ordner darf nichts entstehen
sys.path.insert(0, ".")
from research_agent.meta import regelwerk as rw

HIER = Path(__file__).parent
LISTE = Path("analysis/smartphone_pruefliste_20261220")
VOLL = Path("data/projekte/smartphone-sucht-und-schlafqualitaet/audit_kopien/20261219_231601_v2/fulltext")
sys.path[:0] = [str(HIER), str(LISTE)]
from angaben import A
from festlegung import FRAGEN, GRUPPE, PRUEFFRAGEN, UEBER, ZUR, ZUSATZTABELLEN

e = html.escape
zeilen = json.loads((LISTE / "daten.json").read_text(encoding="utf-8"))["pruefliste_22_vorgemerkt.csv"]
FEHLT = "im Text nicht gefunden"
KOPF = ('<!doctype html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>TITEL</title><style>'
        + (HIER / "stil.css").read_text(encoding="utf-8") + "</style></head><body>")


def name(z):
    return f"{z['nr']} {z['pmcid']}" if z["nr"] else z["pmcid"]


def lies(pmcid):
    return rw.lies((VOLL / f"{pmcid}.xml").read_text(encoding="utf-8"))


def link(url, text):
    return f'<a href="{e(url)}" target="_blank" rel="noopener">{e(text)}</a>'


def tabelle(artikel, nr, zeile=None, spalte=None, wert=None):
    """Ganze Tabelle; eine gesuchte Zielzelle muss genau einmal vorkommen."""
    for tw in artikel.iter("table-wrap"):
        if rw._text(tw.find("label")).rstrip(".: ") != nr:
            continue
        roh = tw.find(".//table")
        gitter, kopf_n = rw._gitter(roh), len(roh.findall("thead/tr"))
        ziele, gruppe = [], ""
        for i, z in enumerate(gitter):
            if z[0] and not any(z[1:]):
                gruppe = z[0]
            if zeile in z[:2] or (zeile == gruppe and z[0] == "Correlation coefficient"):
                ziele += [(i, j) for j, c in enumerate(z) if c == wert and spalte in [k[j] for k in gitter[:3] if j < len(k)]]
        assert len(ziele) == (wert is not None), (nr, zeile, ziele)
        zi, zj = ziele[0] if ziele else (-1, -1)
        reihen = []
        for i, z in enumerate(gitter):
            art = "th" if i < kopf_n else "td"
            klassen = ["ziel" if (i, j) == (zi, zj) else "reihe" if i == zi else "" for j in range(len(z))]
            reihen.append("<tr>" + "".join(f'<{art} class="{k}">{e(c)}</{art}>' for k, c in zip(klassen, z)) + "</tr>")
        fuss = " ".join(rw._text(x) for x in tw.findall("table-wrap-foot"))
        return (f"<p><b>{e(nr)}</b> {e(rw._text(tw.find('caption')))}</p><div class=roll><table>{''.join(reihen)}</table></div>"
                + (f"<p class=ort>Fußnote: {e(fuss)}</p>" if fuss else ""))
    raise AssertionError(nr)


def absaetze(artikel):
    """(Ort, Text) fuer Zusammenfassung, Fliesstext und Bildunterschriften."""
    aus = [("Abstract", rw._text(p)) for a in artikel.findall("front/article-meta/abstract") for p in (a.findall(".//p") or [a])]
    eltern = {kind: k for k in artikel.iter() for kind in k}
    for p in artikel.findall("body//p"):
        ort, k = [], p
        while k in eltern:
            k = eltern[k]
            if k.tag == "sec":
                ort.insert(0, rw._text(k.find("title")))
            elif k.tag in ("fig", "table-wrap"):
                ort.append(rw._text(k.find("label")))
        aus.append((" > ".join(x for x in ort if x) or "Text", rw._text(p)))
    return aus


def markiert(text, zitate):
    """Absatz mit farbig hervorgehobenen Zitaten."""
    marken = [""] * len(text)
    for art, satz in zitate:
        i = text.find(satz)
        while i >= 0:
            for k in range(i, i + len(satz)):
                marken[k] = marken[k] or art
            i = text.find(satz, i + 1)
    aus, i = "", 0
    while i < len(text):
        j = i
        while j < len(text) and marken[j] == marken[i]:
            j += 1
        aus += f'<mark class="{marken[i]}">{e(text[i:j])}</mark>' if marken[i] else e(text[i:j])
        i = j
    return aus


def absatz(ort, inhalt):
    return f"<div class=absatz><div class=ort>{e(ort)}</div>{inhalt}</div>"


def blatt(z):
    p, art = z["pmcid"], lies(z["pmcid"])
    gruppe, grund = GRUPPE.get(p, (ZUR, ""))
    felder = (("wert", "zitat_satz"), ("n", "n_beleg"), ("handy", "handy_beleg"), ("handy", "handy_richtung_beleg"),
              ("schlaf", "schlaf_beleg"), ("schlaf", "schlaf_richtung_beleg"), ("art", "korrelationsart_beleg"))
    zitate = [(k, z[f]) for k, f in felder if z[f] and z[f] != FEHLT]
    offen, texte, schon = {s for _, s in zitate}, [], set()
    for ort, t in absaetze(art):
        treffer = {s for _, s in zitate if s in t}
        stichprobe = re.search(r"(?i)particip|sample|population|setting", ort) and not re.search(r"(?i)ethic|discussion|limitation", ort)
        if (treffer or ort == "Abstract" or stichprobe) and t not in schon:
            schon.add(t)
            offen -= treffer
            texte.append(absatz(ort, markiert(t, zitate)))
    assert not offen, (p, offen)
    lizenz = art.find(".//permissions/license")
    cc = re.search(r"licenses/([a-z-]+)/", "".join(lizenz.itertext()) + " ".join(v for k in lizenz.iter() for v in k.attrib.values()))
    status, _, hinweis = z["status_hinweis"].partition(" | ")
    werte = (("Korrelationswert", z["r_gedruckt"]), ("Korrelationsart", z["korrelationsart"]), ("Stichprobengröße", f"{z['n']} ({z['n_bezug']})"),
             ("Smartphone-Skala", f"{z['handy_variable']}. {z['handy_richtung']}"), ("Schlaf-Skala", z["schlaf_variable"]),
             ("Richtung der Schlafskala", f"{z['schlaf_richtung']}. {z['schlaf_richtung_nachweis']}"), ("Umpolung", z["umpolung"]),
             ("Fundstelle", z["fundstelle"]), ("Seite", z["seite"]), ("Rückzug oder Korrektur", status))
    h = [KOPF.replace("TITEL", e(f"Prüfblatt {name(z)}")), f"<p class=l>Prüfblatt {e(name(z))} · {e(gruppe)}</p>",
         f"<h1>{e(rw._text(art.find('front/article-meta/title-group/article-title')))}</h1>",
         f"<p>{e(z['literatur'])}<br>PMID {e(z['pmid'])} · DOI {e(z['doi'])} · Lizenz {('CC ' + cc.group(1).upper()) if cc else 'siehe Original'}</p>",
         f"<p>{link(z['link'], 'Originalartikel mit PDF öffnen')}</p>"]
    if grund:
        h.append(f"<div class=box><b>{e(gruppe)}:</b> {e(grund)}. Diese Studie gehört nicht zu Runde 1.</div>")
    h += ["<h2>Offene Fragen</h2><ul>" + "".join(f"<li>{e(q)}</li>" for q in FRAGEN[p]) + "</ul>",
          "<h2>Fundstelle</h2>", tabelle(art, *A[p]["tab"]) if A[p]["tab"] else "<p>Der Wert steht in keiner Tabelle, nur unten im Text (gelb).</p>",
          *(f"<h2>Weitere Tabelle zu den offenen Fragen</h2>{tabelle(art, t)}" for t in ZUSATZTABELLEN.get(p, [])),
          "<h2>Originaltext</h2><p>Farben: <mark class=wert>Wert</mark> <mark class=n>Fallzahl</mark> <mark class=handy>Smartphone-Skala</mark> "
          "<mark class=schlaf>Schlaf-Skala</mark> <mark class=art>Korrelationsart</mark>. Das ist nur eine Auswahl, maßgeblich ist der Originalartikel.</p>", *texte,
          "<h2>Extrahierte Angaben</h2><p>Von einer KI gelesen, von keinem Menschen bestätigt.</p><table>",
          *(f"<tr><th>{e(k)}</th><td>{e(str(v))}</td></tr>" for k, v in werte), "</table>"]
    if p == "PMC12522340":
        b = lies("PMC12008721")
        h += ["<h2>Zum Vergleich: PMC12008721</h2>", f"<p><b>{e(rw._text(b.find('front/article-meta/title-group/article-title')))}</b><br>"
              + link("https://pmc.ncbi.nlm.nih.gov/articles/PMC12008721/", "Originalartikel öffnen") + "</p>",
              *(absatz(o, re.sub(r"(?<![\d.])(451|68\.7%?|81\.23%?|86\.47%?)(?!\d)", r"<mark class=n>\1</mark>", e(t)))
                for o, t in absaetze(b) if o == "Abstract" or re.search(r"(?<!\d)451(?!\d)|68\.7|81\.23|86\.47", t))]
    h += ["<h2>KI-Einschätzung</h2><details class=box><summary>Erst nach deiner eigenen Entscheidung öffnen</summary>",
          f"<p><b>Vorschlag:</b> {e(z['ki_vorschlag'])}</p><p><b>Gefundene Probleme:</b> {e(z['probleme'])}</p>",
          f"<p><b>Hinweis:</b> {e(hinweis)}</p>" if hinweis else "", "<p>Das ist eine maschinelle Einschätzung und keine Freigabe.</p></details></body></html>"]
    return "\n".join(h)


def bogen(pruefer, reihen):
    h = [KOPF.replace("TITEL", f"Eingabebogen Prüfer {pruefer}"), f"<h1>Eingabebogen Prüfer {pruefer}</h1>",
         f"<p>{len(reihen)} Studien. Prüfe jede am Originalartikel. Sprich bis zur Abgabe nicht mit dem anderen Prüfer über deine Urteile.</p>",
         "<div class=leiste><b id=stand></b><button id=zwischen>Zwischenstand speichern</button><label class=knopf>Zwischenstand laden<input id=laden type=file accept=.json hidden></label>"
         "<button id=fertig>Abschließen</button></div><p id=meldung role=status></p>",
         "<div class=felder><label>Name oder Kürzel<input id=name type=text></label><label>Datum<input id=datum type=date></label></div>",
         "<p><label><input id=mensch type=checkbox> Ich bin ein Mensch, prüfe selbst und kenne die Urteile des anderen Prüfers nicht.</label></p>"]
    for z in reihen:
        p = z["pmcid"]
        h += [f'<section class=studie data-p="{p}"><h2>{e(name(z))}</h2><span class=zustand></span><p>{e(z["literatur"])}</p>',
              f"<p>{link(f'pruefblaetter/{p}.html', 'Prüfblatt öffnen')} · {link(z['link'], 'Originalartikel öffnen')}</p>",
              '<div class=felder><label>Selbst gelesenes r<input type=text data-f=eigenes_r placeholder="mit Vorzeichen"></label>'
              '<label>Selbst gelesenes n<input type=text data-f=eigenes_n placeholder="ganze Zahl"></label>'
              "<label>Korrelationsart laut Artikel<select data-f=eigene_art><option value=''>bitte wählen</option>"
              + "".join(f"<option>{x}</option>" for x in ("Pearson", "Spearman", "andere", "nicht angegeben")) + "</select></label>"
              '<label>Fundstelle im Original<input type=text data-f=fundstelle placeholder="Seite, Tabelle, Abschnitt"></label></div>']
        for k, frage, hilfe in PRUEFFRAGEN:
            h.append(f'<div class=frage role=radiogroup aria-label="{e(frage)}"><div><b>{e(frage)}</b><small>{e(hilfe)}</small></div><div>' + "".join(
                f'<label><input type=radio name="{p}_{k}" data-f="{k}" value="{v}"> {v}</label>' for v in ("ja", "nein", "unklar")) + "</div></div>")
        h.append("<div class=felder><label>Begründung (Pflicht bei nein oder unklar)<textarea data-f=kommentar></textarea></label>"
                 "<label>KI-Einschätzung vor deiner Entscheidung gesehen?<select data-f=ki_gesehen><option value=''>bitte wählen</option><option>nein</option><option>ja</option></select></label></div></section>")
    fragen = json.dumps({k: f for k, f, _ in PRUEFFRAGEN}, ensure_ascii=False)
    h.append(f"<script>const P = '{pruefer}', T = {fragen};\n{(HIER / 'bogen.js').read_text(encoding='utf-8')}</script></body></html>")
    return "\n".join(h)


if __name__ == "__main__":
    runde1 = [z for z in zeilen if z["pmcid"] not in GRUPPE]
    rest = sorted((z for z in zeilen if z["pmcid"] in GRUPPE), key=lambda z: GRUPPE[z["pmcid"]][0], reverse=True)
    assert len(runde1) == 13 and len(rest) == 9 and all(z["ki_vorschlag"] == "zur Freigabe vorgeschlagen" for z in runde1)
    for ordner, reihen in (("pruefer_A/pruefblaetter", runde1), ("pruefer_B/pruefblaetter", runde1), ("getrennt_gefuehrt", rest)):
        (HIER / ordner).mkdir(parents=True, exist_ok=True)
        for z in reihen:
            (HIER / ordner / f"{z['pmcid']}.html").write_text(blatt(z), encoding="utf-8", newline="\n")
    anleitung = (HIER / "anleitung_pruefer.md").read_text(encoding="utf-8")
    for x in "AB":
        (HIER / f"pruefer_{x}" / "eingabebogen.html").write_text(bogen(x, runde1), encoding="utf-8", newline="\n")
        (HIER / f"pruefer_{x}" / "anleitung.md").write_text(anleitung, encoding="utf-8", newline="\n")
    with (HIER / "prioritaeten.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";", lineterminator="\n")
        w.writerow(["studie", "gruppe", "grund", "ki_vorschlag_pruefliste", "menschlicher_status", "literatur"])
        for z in runde1 + rest:
            w.writerow([name(z), *GRUPPE.get(z["pmcid"], (ZUR, "")), z["ki_vorschlag"], "offen", z["literatur"]])
        w.writerow(["PMC12008721", UEBER, "Vergleichsstudie zu S15 PMC12522340; druckt kein r und gehört nicht zu den 22", "", "offen", ""])
    print(len(runde1), "Prüfblätter je Prüfer,", len(rest), "getrennt geführt, 2 Eingabebögen")
