"""Druckt eine zweite Tabelle mit Zusammenhaengen (auch Validitaetstabellen) beide Namen eines Falls? Zeigt Treffer mit verdeckten Zahlen. `python zweite_tabelle.py`"""
import json
import re
import sys
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
import fragen_wortlaut as w
import matrix
import waehle

HINWEIS = re.compile(r"(?i)correl|discriminant|fornell|htmt|heterotrait|maxr\(h\)|validity|\bAVE\b|\bMSV\b")
eng = lambda y: re.sub(r"[^a-z0-9]", "", y.lower())
kurz = lambda y: eng(re.sub(r"^\W*(\d+|[IVX]+)[.)]\s*|\([^)]*\)", "", y))


def main():
    faelle = [x for x in json.load(open("zwischenspeicher/kandidaten.json", encoding="utf-8"))["K1"] if "a" in x and x["pmcid"] not in w.VERWORFEN]
    for x in faelle:
        for t in ET.fromstring(waehle.volltext(x["pmcid"])).iter():
            if matrix.lokal(t) != "table-wrap":
                continue
            s = matrix.text(t)
            if eng(x["titel_tabelle"])[:50] in eng(s) or not HINWEIS.search(s):
                continue
            if all(len(kurz(y)) > 1 and kurz(y) in eng(s) for y in (x["a"], x["b"])):
                print(x["pmcid"], "|", x["a"], "|", x["b"], "| andere:", re.sub(r"\d*\.\d+", "#", re.sub(r"\s+", " ", s))[:260])


if __name__ == "__main__":
    main()
