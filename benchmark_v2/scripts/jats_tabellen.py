"""JATS-Tabellen als Raster mit Spalten- und Zeilenpfaden.

Der Fliesstext, den der Agent heute liest, ist eine Ableitung des JATS-XML; in
ihm sind die Tabellen zu Zeilen aus Zelltexten zusammengefallen. Dieses Modul
liest die Tabellen dort, wo die Struktur noch steht: `rowspan`/`colspan` werden
aufgeloest, mehrzeilige Kopfzeilen zu **Spaltenpfaden** zusammengesetzt
(`Week 12 > Mean (SD)`), fuehrende `th`-Zellen einer Koerperzeile zum
**Zeilenpfad**, dazu Tabellen-ID, Label, Caption und `<table-wrap-foot>`.

Bewusst konservativ: keine Spaltenbedeutung wird geraten. Eine Zelle mit
`colspan` belegt mehrere Rasterplaetze mit demselben Text; welche Spalte
gemeint ist, entscheidet der Aufrufer anhand der Pfade. Fehlt `<thead>`, gelten
nur fuehrende Zeilen, deren Zellen **alle** `th` sind, als Kopf.

Ausgabe je Tabelle:
    id, label, caption, fussnoten, kopf_zeilen, spalten, spaltenpfade,
    raster (Texte je Zeile/Spalte), zeilen (mit label und werte), markdown

Kein Netz, keine Modellaufrufe.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from lxml import etree

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import number_tokens  # noqa: E402

XML_CACHE = ROOT / "sources" / "jats_xml"


def localname(tag: Any) -> str:
    if not isinstance(tag, str):
        return ""
    return tag.rsplit("}", 1)[1] if "}" in tag else tag


def text_of(el: Any) -> str:
    return re.sub(r"\s+", " ", "".join(el.itertext())).strip()


def _parser() -> etree.XMLParser:
    return etree.XMLParser(recover=True, resolve_entities=False, no_network=True, huge_tree=True)


def _trs(el: Any) -> list[Any]:
    return [x for x in el.iter() if localname(x.tag) == "tr"]


def _kopf_und_koerper(table: Any) -> tuple[list[Any], list[Any]]:
    """(Kopfzeilen, Koerperzeilen) in Dokumentreihenfolge.

    `<thead>`/`<tbody>` sind die Auszeichnung; fehlen sie, entscheidet die
    Zellart: fuehrende Zeilen aus lauter `th` sind Kopf.
    """
    kopf: list[Any] = []
    koerper: list[Any] = []
    for kind in table:
        name = localname(kind.tag)
        if name == "thead":
            kopf.extend(_trs(kind))
        elif name in ("tbody", "tfoot"):
            koerper.extend(_trs(kind))
        elif name == "tr":
            koerper.append(kind)
    if kopf:
        return kopf, koerper
    for i, tr in enumerate(koerper):
        zellen = [c for c in tr if localname(c.tag) in ("td", "th")]
        if zellen and all(localname(c.tag) == "th" for c in zellen):
            kopf.append(tr)
        else:
            koerper = koerper[i:]
            break
    else:
        koerper = []
    return kopf, koerper


def _span(wert: Any) -> int:
    try:
        return max(1, min(50, int(wert or 1)))
    except (TypeError, ValueError):
        return 1


def raster_bauen(table: Any) -> dict[str, Any]:
    """Raster aus rowspan/colspan, mit Kopfmarkierung und Spaltenpfaden."""
    kopf_trs, koerper_trs = _kopf_und_koerper(table)
    belegt: dict[tuple[int, int], str] = {}
    zellen: list[dict[str, Any]] = []
    raster: list[list[str]] = []
    kopf_zeilen = len(kopf_trs)
    spalten = 0
    for r, tr in enumerate(kopf_trs + koerper_trs):
        spalte = 0
        werte: list[str] = []
        for cell in tr:
            if localname(cell.tag) not in ("td", "th"):
                continue
            while (r, spalte) in belegt:
                spalte += 1
            text = text_of(cell)
            rowspan, colspan = _span(cell.get("rowspan")), _span(cell.get("colspan"))
            for dr in range(rowspan):
                for dc in range(colspan):
                    belegt[(r + dr, spalte + dc)] = text
            zellen.append({
                "zeile": r, "spalte": spalte, "text": text,
                "rowspan": rowspan, "colspan": colspan,
                "kopf": r < kopf_zeilen, "art": localname(cell.tag),
            })
            werte.extend([text] + [""] * (colspan - 1))
            spalte += colspan
        raster.append(werte)

    # Die Breite folgt der Belegung, nicht den Zelltexten: eine Zelle mit
    # colspan belegt mehrere Spalten, auch wenn ihre Zeile sie nicht auffuellt.
    spalten = max((c + 1 for (_r, c) in belegt), default=0)
    voll: list[list[str]] = []
    for r in range(len(kopf_trs) + len(koerper_trs)):
        voll.append([belegt.get((r, c), "") for c in range(spalten)])

    spaltenpfade = []
    for c in range(spalten):
        # Eine Kopfzelle mit rowspan steht in jeder Kopfzeile; im Pfad zaehlt sie
        # einmal, sonst hiesse dieselbe Spalte "Treatment > Treatment".
        pfad: list[str] = []
        for r in range(kopf_zeilen):
            text = voll[r][c]
            if text and (not pfad or pfad[-1] != text):
                pfad.append(text)
        spaltenpfade.append(" > ".join(pfad))
    return {
        "kopf_zeilen": kopf_zeilen,
        "spalten": spalten,
        "raster": voll,
        "zellen": zellen,
        "spaltenpfade": spaltenpfade,
        "koerper_start": kopf_zeilen,
    }


ZAHL_MUSTER = re.compile(r"^[-\u2212\u2013]?\d[\d.,\u00a0]*$")


def ist_zahl(text: str) -> bool:
    return bool(ZAHL_MUSTER.fullmatch((text or "").strip()))


def zeilen_mit_label(raster: dict[str, Any]) -> list[dict[str, Any]]:
    """Koerperzeilen mit Zeilenpfad und Werten.

    Zeilenlabel ist die fuehrende `th`-Zelle. In JATS steht das Label aber
    haeufig in der ersten `td`. Deshalb gilt zusaetzlich: enthaelt die erste
    Zelle Text (mindestens ein Buchstabe) und steht in derselben Zeile
    mindestens eine Zahl, ist sie das Label. Die Herkunft steht in
    `label_quelle` (`th`, `spalte1` oder leer) — geraten wird nichts.
    """
    label_spalten = 0
    for z in raster["zellen"]:
        if z["kopf"]:
            continue
        if z["art"] == "th" and z["spalte"] == label_spalten:
            label_spalten = max(label_spalten, z["spalte"] + z["colspan"])
    zeilen = []
    for i in range(raster["koerper_start"], len(raster["raster"])):
        werte = raster["raster"][i]
        label = " ".join(w for w in werte[:label_spalten] if w)
        quelle = "th" if label else ""
        if not label and werte and re.search(r"[A-Za-z]", werte[0] or "") \
                and any(ist_zahl(w) for w in werte[1:]):
            label, quelle = werte[0], "spalte1"
        zeilen.append({"index": i, "label": label, "label_quelle": quelle,
                       "werte": werte, "label_spalten": label_spalten})
    return zeilen


def als_text(tabelle: dict[str, Any]) -> str:
    """Vollstaendiger Block: Label, Caption, Raster, Fussnoten.

    Das ist die Form, die der Prompt bekommt: die Ueberschrift ordnet die
    Tabelle ein ("Table 2: primary outcome at Week 12"), die Fussnoten tragen
    Einheiten und Abkuerzungen.
    """
    kopf = " ".join(x for x in (tabelle.get("label"), tabelle.get("caption")) if x)
    teile = [f"[{kopf or 'Tabelle ohne Label'}] (id {tabelle.get('id') or '-'})"]
    teile.append(tabelle["markdown"])
    if tabelle.get("fussnoten"):
        teile.append("Fussnoten: " + " | ".join(tabelle["fussnoten"]))
    return "\n".join(teile)


def als_markdown(tabelle: dict[str, Any]) -> str:
    """Eine Kopfzeile aus den Spaltenpfaden, dann die Rasterzeilen."""
    breite = tabelle["spalten"]
    kopf = [p or f"Spalte {i + 1}" for i, p in enumerate(tabelle["spaltenpfade"])]
    kopf = kopf[:breite] + [""] * max(0, breite - len(kopf))
    zeilen = [f"| {' | '.join(kopf)} |", f"| {' | '.join(['---'] * breite)} |"]
    for zeile in tabelle["raster"][tabelle["koerper_start"]:]:
        zeilen.append(f"| {' | '.join(zeile)} |")
    return "\n".join(zeilen)


def tabellen_aus_xml(data: bytes) -> list[dict[str, Any]]:
    root = etree.fromstring(data, parser=_parser())
    if root is None:
        raise ValueError("JATS-XML nicht parsebar")
    tabellen = []
    for tw in root.iter():
        if localname(tw.tag) != "table-wrap":
            continue
        table = None
        for el in tw.iter():
            if localname(el.tag) == "table":
                table = el
                break
        if table is None:
            continue
        label, caption, fussnoten = "", "", []
        for el in tw.iter():
            name = localname(el.tag)
            if name == "label" and not label:
                label = text_of(el)
            elif name == "caption" and not caption:
                caption = text_of(el)
            elif name in ("table-wrap-foot", "fn"):
                wert = text_of(el)
                if wert and wert not in fussnoten:
                    fussnoten.append(wert)
        raster = raster_bauen(table)
        if not raster["raster"]:
            continue
        tabelle = {
            "index": len(tabellen),
            "id": tw.get("id") or "",
            "label": label,
            "caption": caption,
            "fussnoten": fussnoten,
            **raster,
        }
        tabelle["zeilen"] = zeilen_mit_label(raster)
        tabelle["markdown"] = als_markdown(tabelle)
        tabelle["zellzahlen"] = sum(
            len(number_tokens(t)) for zeile in tabelle["raster"] for t in zeile
        )
        tabellen.append(tabelle)
    return tabellen


def tabellen_aus_datei(pfad: Path) -> list[dict[str, Any]]:
    return tabellen_aus_xml(Path(pfad).read_bytes())


def alle_tabellen(verzeichnis: Path = XML_CACHE) -> dict[str, list[dict[str, Any]]]:
    """PMCID -> Tabellen; liest nur vorhandene Cache-Dateien."""
    out: dict[str, list[dict[str, Any]]] = {}
    for pfad in sorted(Path(verzeichnis).glob("*.xml")):
        try:
            out[pfad.stem] = tabellen_aus_datei(pfad)
        except Exception as exc:  # noqa: BLE001 - eine kaputte Datei stoppt den Rest nicht
            out[pfad.stem] = []
            print(f"WARNUNG: {pfad.name} nicht lesbar: {type(exc).__name__}: {exc}", file=sys.stderr)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--xml", help="eine XML-Datei rendern")
    parser.add_argument("--dir", default=str(XML_CACHE), help="Verzeichnis mit XML-Cache")
    parser.add_argument("--markdown", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    if args.xml:
        tabellen = tabellen_aus_datei(Path(args.xml))
    else:
        tabellen = [t for liste in alle_tabellen(Path(args.dir)).values() for t in liste]
    for t in tabellen:
        if args.markdown:
            print(f"## {t['label']} {t['caption']}\n\n{t['markdown']}\n")
        elif args.json:
            print(json.dumps(t, ensure_ascii=False, indent=1))
        else:
            print(f"{t['label'] or t['id']:<12} Spalten {t['spalten']:>2}  Zeilen "
                  f"{len(t['zeilen']):>3}  Kopfzeilen {t['kopf_zeilen']}  "
                  f"Zellen {t['zellzahlen']:>4}  {t['caption'][:60]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
