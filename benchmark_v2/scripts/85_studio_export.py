"""Schritt 85: Einzeldatei-Export des Demo-Studios (offline, ohne Server).

Schreibt **eine** HTML-Datei, die ohne Python, ohne Netz und ohne CDN laeuft:
die unveraenderte Studio-Seite aus `82` plus ein eingebettetes Datenpaket
(`<script id="studio-daten" type="application/json">`) und ein kleiner
`fetch`-Shim, der `api/liste` und `api/szene` aus diesem Paket beantwortet.

Der Auszug ist kuratiert und deterministisch: feste Startliste (Rundungsfall,
Text-Highlight, Abstentionen, Armvertauschung) plus je Fehlerklasse die
kleinsten `record_id`s, dazu fehlerfreie Records mit vielen Goldzellen als
Kontrast. Keine Auswahl nach Ergebnis im Einzelfall.

Kein Modellaufruf, kein Netz, keine Aenderung an Gold, Scorer oder Studio.

Aufruf:
  `.venv/bin/python benchmark_v2/scripts/85_studio_export.py --export-html \
      benchmark_v2/demo/extraktions_studio_demo.html`
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parent
SCRIPTS = Path(__file__).resolve().parent
AUS = ROOT / "audits" / "goldluecken_20261205"
AUSWERTUNG = AUS / "yun662_variante_auswertung.json"
SET = AUS / "yun662_volltext_set_v2.json"

#: Startliste: die Faelle, die in der Demo erzaehlt werden sollen.
START = [
    ("yun2024:3", "Treffer mit Rundungsfall (50,6 -> 50,7, knapp daneben)"),
    ("yun2024:44", "Text-Highlight im Fliesstext"),
    ("yun2024:11", "Abstention: leere Zellenliste"),
    ("yun2024:135", "Abstention: leere Zellenliste"),
    ("yun2024:75", "Armvertauschung im Gold (zwei Zeitpunkte einer Spalte)"),
    ("yun2024:76", "Armvertauschung im Gold (zwei Zeitpunkte einer Spalte)"),
]
#: Reihenfolge der Themen im Play-Modus.
THEMEN = [
    ("keine_zellen", 6), ("wert_im_text", 8), ("nicht_zelle", 6),
    ("gold_nicht_belegt", 4), ("rundung_oder_format", 4), ("feld_vertauscht", 2),
]


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def kern_ids() -> set[str]:
    """IDs des adjudizierten Kerns, falls eine passende Liste im Audit liegt."""
    for pfad in (AUS / "yun_benchmark_clean_set.json", AUS / "abschlussbilanz_79.json"):
        if not pfad.exists():
            continue
        try:
            daten = json.loads(pfad.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        for schluessel in ("kern", "kern_ids", "adjudiziert", "records"):
            wert = daten.get(schluessel) if isinstance(daten, dict) else None
            if not isinstance(wert, list):
                continue
            ids = {x if isinstance(x, str) else str((x or {}).get("record_id") or "")
                   for x in wert}
            ids = {i for i in ids if i.startswith("yun2024:")}
            if 60 <= len(ids) <= 120:
                return ids
    return set()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-html", type=Path,
                        default=ROOT / "demo" / "extraktions_studio_demo.html")
    parser.add_argument("--max", type=int, default=40, help="Szenen im Auszug")
    args = parser.parse_args()

    S82 = _modul("studio82", "82_demo_webui.py")
    aus = json.loads(AUSWERTUNG.read_text(encoding="utf-8"))
    fn_je: dict[str, list[dict]] = {}
    for f in aus["stufe1_gesamt"]["fehler"]["fn"]:
        fn_je.setdefault(f["record_id"], []).append(f)
    fp_je: dict[str, int] = {}
    for f in aus["stufe1_gesamt"]["fehler"]["fp"]:
        fp_je[f["record_id"]] = fp_je.get(f["record_id"], 0) + 1

    manifest = json.loads(SET.read_text(encoding="utf-8"))
    gold = {z["record_id"]: z.get("gold_zellen") or 0 for z in manifest["records"]}
    vorhanden = set(gold)

    gewaehlt: list[tuple[str, str]] = []
    gesehen: set[str] = set()

    def nimm(rid: str, thema: str) -> None:
        if rid in vorhanden and rid not in gesehen:
            gesehen.add(rid)
            gewaehlt.append((rid, thema))

    for rid, thema in START:
        nimm(rid, thema)

    for klasse, anzahl in THEMEN:
        kandidaten = sorted({r for r, fs in fn_je.items()
                             if any(f["klasse"] == klasse for f in fs)} - gesehen)
        for rid in kandidaten[:anzahl]:
            nimm(rid, f"{klasse}")

    # Kontrast: fehlerfreie Records mit vielen Goldzellen.
    sauber = sorted((rid for rid in vorhanden
                     if rid not in fn_je and rid not in fp_je),
                    key=lambda r: (-gold.get(r, 0), r))
    for rid in sauber[:max(0, args.max - len(gewaehlt))]:
        nimm(rid, "fehlerfrei")
    gewaehlt = gewaehlt[:args.max]

    liste = S82.liste()
    nach_key = {s["key"]: s for s in liste["szenen"]}
    kern = kern_ids()
    szenen, daten, fehlend = [], {}, []
    for rid, thema in gewaehlt:
        key = f"lauf:{rid}"
        if key not in nach_key:
            fehlend.append(rid)
            continue
        code, szene = S82.szene(key)
        if code != 200 or "hinweis" in szene:
            fehlend.append(rid)
            continue
        eintrag = dict(nach_key[key])
        eintrag["thema"] = thema
        eintrag["kern"] = rid in kern
        eintrag["fn"] = len(fn_je.get(rid, []))
        eintrag["fp"] = fp_je.get(rid, 0)
        szenen.append(eintrag)
        szene["thema"] = thema
        szene["kern"] = rid in kern
        daten[key] = szene
    if not szenen:
        print("ABBRUCH: keine Szene gebaut", flush=True)
        return 2

    paket = {
        "export": {
            "stand": liste["stand"], "szenen": len(szenen), "statisch": True,
            "hinweis": ("Statischer Auszug aus dem Extraktions-Studio: 662er-Lauf "
                        "Yun-Volltexte, Modell glm, effort low. Laeuft ohne Server."),
        },
        "lauf": {**liste["lauf"], "gesamt": len(szenen),
                 "beantwortet": len(szenen),
                 "ordner": "eingebettet (offline)"},
        "szenen": szenen,
        "dateien": [],
        "daten": daten,
    }
    roh = json.dumps(paket, ensure_ascii=False, separators=(",", ":"))
    roh = roh.replace("</", "<\\/")

    shim = """
<div id="export-banner">Statischer Export &middot; %%SZENEN%% Szenen &middot; offline, keine Serververbindung</div>
<style>
  #export-banner{position:fixed;right:14px;bottom:74px;z-index:99;padding:6px 10px;
    border-radius:999px;background:#0d1117;border:1px solid #30363d;color:#8b949e;
    font:12px/1.3 ui-monospace,SFMono-Regular,Menlo,monospace;opacity:.92}
</style>
<script id="studio-daten" type="application/json">%%DATEN%%</script>
<script>
(function(){
  var paket = JSON.parse(document.getElementById("studio-daten").textContent);
  function antwort(obj, status){
    return Promise.resolve(new Response(JSON.stringify(obj), {
      status: status || 200, headers: {"Content-Type": "application/json"}}));
  }
  var echt = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = function(url, opt){
    var u = String(url);
    if(u.indexOf("api/liste") === 0){
      return antwort({stand: paket.export.stand, lauf: paket.lauf,
                      szenen: paket.szenen, dateien: paket.dateien});
    }
    if(u.indexOf("api/szene") === 0){
      var key = decodeURIComponent((u.split("key=")[1] || "").split("&")[0]);
      var s = paket.daten[key];
      return s ? antwort(s) : antwort({fehler: "Szene nicht im Export"}, 404);
    }
    return echt ? echt(url, opt) : antwort({}, 404);
  };
  document.addEventListener("DOMContentLoaded", function(){
    /* Nur den Ordner-Block ausblenden, nie das <aside>: das ist eine
       Grid-Spalte, und ein verstecktes <aside> verschiebt das ganze Layout. */
    var ordner = document.getElementById("ordner");
    if(ordner){
      var titel = ordner.previousElementSibling;
      if(titel && titel.tagName === "H3") titel.style.display = "none";
      ordner.style.display = "none";
    }
    var chip = document.getElementById("c-ordner");
    if(chip) chip.style.display = "none";
    document.title = "Extraktions-Studio (Export)";
  });
})();
</script>
"""
    shim = shim.replace("%%SZENEN%%", str(len(szenen))).replace("%%DATEN%%", roh)
    seite = S82.SEITE
    if "<body>" not in seite:
        print("ABBRUCH: kein <body> in der Studio-Seite", flush=True)
        return 2
    html = seite.replace("<body>", "<body>\n" + shim, 1)
    args.export_html.parent.mkdir(parents=True, exist_ok=True)
    args.export_html.write_text(html, encoding="utf-8", newline="\n")

    bericht = {
        "stand": liste["stand"], "datei": str(args.export_html),
        "bytes": args.export_html.stat().st_size,
        "szenen": len(szenen), "fehlend": fehlend,
        "themen": {t: sum(1 for s in szenen if s["thema"] == t) for t in
                   dict.fromkeys(s["thema"] for s in szenen)},
        "kern": sum(1 for s in szenen if s["kern"]),
        "sha256": hashlib.sha256(args.export_html.read_bytes()).hexdigest(),
        "modellaufrufe": 0, "netz": False,
    }
    (ROOT / "demo" / "extraktions_studio_demo.bericht.json").write_text(
        json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{args.export_html} | {bericht['bytes']:,} Bytes | {len(szenen)} Szenen "
          f"| Themen {bericht['themen']} | Kern {bericht['kern']} | fehlend {fehlend}",
          flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
