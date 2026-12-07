"""Schritt 82: Demo-Studio fuer den Yun-662-Agenten (lokale Web-UI).

Die Seite zeigt in Echtzeit, was der Agent je Studie tut: gerouteter Volltext,
gebauter Prompt (mit Hash-Nachweis), Modellantwort mit Dauer und Tokens und
jede extrahierte Zelle mit ihrem `verbatim_quote`, das im Text markiert und
angescrollt wird. Alles kommt aus echten Artefakten (`81_demo_szenen.py`);
es gibt keinen Modellaufruf und keinen Schluessel im Prozess.

Ablauf:
- Die Playlist folgt `run_yun662_volltext_variante/antworten.jsonl`; neue
  Antworten erscheinen ohne Neuladen.
- Dateien in `benchmark_v2/demo/volltexte/` erscheinen als eigene Szenen.
  Bekannte Corpus-Dateien nutzen ihre echten Antworten; unbekannte brauchen
  eine Sidecar-JSON mit intervention, comparator, outcome, outcome_type und
  zeigen dann den Prompt-Aufbau ohne Modellantwort.

Aufruf: `.venv/bin/python benchmark_v2/scripts/82_demo_webui.py --port 8766`
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
LAUF = ROOT / "experiments" / "v8" / "run_yun662_volltext_variante"
INBOX = ROOT / "demo" / "volltexte"
ENDUNGEN = {".xml", ".md", ".txt", ".json"}

_sperre = threading.Lock()
_szenen: dict[str, tuple[float, dict]] = {}


def _modul(name: str, datei: str):
    spez = importlib.util.spec_from_file_location(name, SCRIPTS / datei)
    modul = importlib.util.module_from_spec(spez)
    spez.loader.exec_module(modul)
    return modul


def _lade_modul():
    global _S81
    if _S81 is None:
        _S81 = _modul("demo81", "81_demo_szenen.py")
    return _S81


_S81 = None


def umgebung():
    global _UMG, _UMG_ZEIT
    s81 = _lade_modul()
    with _sperre:
        if _UMG is None or time.time() - _UMG_ZEIT > 300:
            _UMG = s81.Umgebung()
            _UMG_ZEIT = time.time()
        return _UMG


_UMG = None
_UMG_ZEIT = 0.0


def _antworten() -> dict[str, dict]:
    s81 = _lade_modul()
    return s81.aktuelle_antworten()


def inbox_dateien() -> list[Path]:
    if not INBOX.exists():
        return []
    return sorted((p for p in INBOX.iterdir()
                   if p.is_file() and p.suffix.lower() in ENDUNGEN
                   and not p.name.startswith(".")
                   and not p.name.lower().startswith("readme")),
                  key=lambda p: p.name.lower())


def liste() -> dict:
    s81 = _lade_modul()
    letzte = _antworten()
    u = umgebung()
    reihenfolge = u.reihenfolge or list(letzte)
    szenen = []
    for rid in reihenfolge:
        z = letzte.get(rid)
        if z is None:
            continue
        e = u.eintrag(rid)
        rec = u.records[rid]
        szenen.append({
            "key": f"lauf:{rid}", "quelle": "lauf", "record_id": rid,
            "pmcid": e.get("pmcid"), "route": e.get("route"),
            "outcome": (rec.get("context") or {}).get("outcome") or "",
            "outcome_type": (rec.get("context") or {}).get("outcome_type") or "",
            "intervention": (rec.get("context") or {}).get("intervention") or "",
            "gold_zellen": e.get("gold_zellen") or 0,
            "dauer_s": z.get("elapsed_s"), "tokens": z.get("completion_tokens"),
            "finish_reason": z.get("finish_reason"),
        })
    dateien = []
    for pfad in inbox_dateien():
        if pfad.suffix.lower() == ".json":
            continue
        try:
            daten, hinweis = s81.szene_fuer_datei(pfad, u)
        except Exception as fehler:  # Demo darf nie hart abbrechen
            daten, hinweis = None, f"Fehler: {type(fehler).__name__}: {fehler}"
        dateien.append({
            "key": f"datei:{pfad.stem}", "quelle": "datei", "datei": pfad.name,
            "record_id": (daten or {}).get("record_id") or pfad.stem,
            "status": "bereit" if daten else "hinweis", "hinweis": hinweis,
            "outcome": ((daten or {}).get("kontext") or {}).get("outcome") or "",
            "zellen": len((daten or {}).get("zellen") or []),
        })
    return {
        "stand": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "lauf": {
            "modell": u.config.get("modell_id") or u.config.get("modell"),
            "effort": u.config.get("reasoning_effort"),
            "gesamt": len(u.reihenfolge),
            "beantwortet": len(letzte),
            "ordner": str(INBOX.relative_to(ROOT.parent)).replace("\\", "/"),
        },
        "szenen": szenen, "dateien": dateien,
    }


def szene(key: str) -> tuple[int, dict]:
    s81 = _lade_modul()
    u = umgebung()
    try:
        mtime = (LAUF / "antworten.jsonl").stat().st_mtime
    except OSError:
        mtime = 0.0
    if key.startswith("lauf:"):
        rid = key[5:]
        with _sperre:
            treffer = _szenen.get(key)
            if treffer and treffer[0] == mtime:
                return 200, treffer[1]
        zeile = _antworten().get(rid)
        if zeile is None or rid not in u.records:
            return 404, {"fehler": "Szene nicht gefunden"}
        daten = s81.szene(zeile, u)
        daten["key"] = key
    elif key.startswith("datei:"):
        name = key[6:]
        pfad = next((p for p in inbox_dateien() if p.stem == name), None)
        if pfad is None:
            return 404, {"fehler": "Datei nicht gefunden"}
        try:
            fmtime = pfad.stat().st_mtime
        except OSError:
            fmtime = 0.0
        with _sperre:
            treffer = _szenen.get(key)
            if treffer and treffer[0] == fmtime:
                return 200, treffer[1]
        daten, hinweis = s81.szene_fuer_datei(pfad, u)
        if daten is None:
            return 200, {"fehler": hinweis, "key": key, "hinweis": True}
        daten["key"] = key
        mtime = fmtime
    else:
        return 400, {"fehler": "unbekannter Schluessel"}
    with _sperre:
        _szenen[key] = (mtime, daten)
        if len(_szenen) > 80:
            _szenen.pop(next(iter(_szenen)))
    return 200, daten


SEITE = r"""<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Extraktions-Studio</title>
<style>
  :root{
    --bg:#07090d; --panel:#0e131b; --panel2:#121924; --linie:#1d2632;
    --text:#e8edf5; --muted:#7d8899; --akzent:#4ea1ff; --ok:#31d68f;
    --warn:#f5c451; --rot:#f0655d; --iv:#4ea1ff; --co:#c084fc;
  }
  *{box-sizing:border-box}
  html,body{height:100%}
  body{margin:0;background:
      radial-gradient(1200px 600px at 15% -10%, #12203a 0%, transparent 60%),
      radial-gradient(900px 500px at 100% 0%, #1a1430 0%, transparent 55%),
      var(--bg);
    color:var(--text);font:14px/1.55 "Segoe UI",system-ui,sans-serif;overflow:hidden}
  .app{display:grid;grid-template-columns:290px 1fr 400px;
       grid-template-rows:56px 1fr 62px;height:100vh}
  header{grid-column:1/-1;display:flex;align-items:center;gap:18px;
         padding:0 20px;border-bottom:1px solid var(--linie);
         background:rgba(10,14,20,.85);backdrop-filter:blur(8px)}
  .marke{font-weight:650;letter-spacing:.3px;font-size:15px;display:flex;
         align-items:center;gap:10px}
  .puls{width:9px;height:9px;border-radius:50%;background:var(--ok);
        box-shadow:0 0 0 0 rgba(49,214,143,.6);animation:puls 2s infinite}
  @keyframes puls{70%{box-shadow:0 0 0 9px rgba(49,214,143,0)}100%{box-shadow:0 0 0 0 rgba(49,214,143,0)}}
  header .spacer{flex:1}
  .chip{border:1px solid var(--linie);background:var(--panel);border-radius:999px;
        padding:5px 12px;font-size:12px;color:var(--muted);white-space:nowrap}
  .chip b{color:var(--text);font-weight:600}
  .chip.kennzahlen{max-width:60ch;overflow:hidden;text-overflow:ellipsis}
  .qbadge{font-size:10px;letter-spacing:.06em;text-transform:uppercase;color:#08111d;
          background:var(--akzent);border-radius:5px;padding:2px 6px;margin-left:9px;
          vertical-align:3px;font-weight:700;white-space:nowrap}
  .qbadge.yun{background:var(--warn)}
  aside{border-right:1px solid var(--linie);overflow:auto;background:rgba(9,12,17,.6)}
  aside h3{margin:0;padding:12px 16px 8px;font-size:11px;letter-spacing:.1em;
           text-transform:uppercase;color:var(--muted)}
  .eintrag{padding:9px 16px;border-left:3px solid transparent;cursor:pointer;
           display:flex;gap:9px;align-items:baseline}
  .eintrag:hover{background:#101725}
  .eintrag.aktiv{background:#132033;border-left-color:var(--akzent)}
  .eintrag .rid{font-size:12.5px;font-weight:600;font-variant-numeric:tabular-nums}
  .eintrag .sub{font-size:11px;color:var(--muted);overflow:hidden;text-overflow:ellipsis;
                white-space:nowrap;flex:1}
  .eintrag .n{font-size:11px;color:var(--ok);font-variant-numeric:tabular-nums}
  .eintrag.neu .rid::after{content:"NEU";font-size:9px;color:#0b0f15;background:var(--ok);
                           border-radius:4px;padding:1px 4px;margin-left:6px;vertical-align:2px}
  main{overflow:hidden;display:grid;grid-template-rows:auto auto 1fr}
  .kopf{padding:16px 22px 12px;border-bottom:1px solid var(--linie)}
  .kopf h1{margin:0;font-size:21px;font-weight:640;letter-spacing:.2px}
  .kopf .meta{color:var(--muted);font-size:12.5px;margin-top:4px}
  .kontext{display:flex;gap:10px;margin-top:12px;flex-wrap:wrap}
  .kv{border:1px solid var(--linie);background:var(--panel);border-radius:8px;
      padding:6px 11px;font-size:12px;max-width:100%}
  .kv span{color:var(--muted);display:block;font-size:10px;letter-spacing:.07em;
           text-transform:uppercase}
  .schritte{display:flex;gap:8px;padding:12px 22px;border-bottom:1px solid var(--linie);
            flex-wrap:wrap}
  .schritt{display:flex;align-items:center;gap:8px;border:1px solid var(--linie);
           background:var(--panel);border-radius:8px;padding:7px 12px;font-size:12px;
           color:var(--muted);transition:.35s;flex:1;min-width:150px}
  .schritt .dot{width:8px;height:8px;border-radius:50%;background:#2a3543;flex:none}
  .schritt.an{border-color:#2c4a72;background:#101b2b;color:var(--text)}
  .schritt.an .dot{background:var(--akzent);box-shadow:0 0 8px var(--akzent)}
  .schritt.fertig .dot{background:var(--ok)}
  .schritt .txt{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .buehne{position:relative;overflow:hidden}
  #text{position:absolute;inset:0;overflow:auto;padding:18px 26px 60px;
        font-size:13.5px;line-height:1.75;color:#aeb9c9;white-space:pre-wrap;
        font-family:"Iowan Old Style",Georgia,serif}
  #text mark{background:rgba(78,161,255,.22);color:#eaf2ff;border-radius:3px;
             box-shadow:0 0 0 2px rgba(78,161,255,.25);padding:1px 0}
  #text .treffer{scroll-margin:180px}
  .kein-text{color:var(--muted);font-style:italic}
  .rechts{border-left:1px solid var(--linie);overflow:auto;background:rgba(9,12,17,.55);
          padding:16px}
  .rechts h3{margin:0 0 10px;font-size:11px;letter-spacing:.1em;
             text-transform:uppercase;color:var(--muted)}
  .zelle{border:1px solid var(--linie);background:linear-gradient(180deg,#111925,#0d141d);
         border-radius:10px;padding:12px 13px;margin-bottom:11px;
         opacity:0;transform:translateY(10px) scale(.985);transition:.45s}
  .zelle.da{opacity:1;transform:none}
  .zelle .oben{display:flex;align-items:center;gap:8px;margin-bottom:6px}
  .feld{font-size:10.5px;letter-spacing:.05em;text-transform:uppercase;
        color:#b9c6d8;background:#1a2431;border-radius:5px;padding:2px 7px}
  .arm{font-size:10px;border-radius:5px;padding:2px 7px;font-weight:600}
  .arm.intervention{background:rgba(78,161,255,.16);color:var(--iv)}
  .arm.comparator{background:rgba(192,132,252,.16);color:var(--co)}
  .wert{font-size:23px;font-weight:650;font-variant-numeric:tabular-nums;
        letter-spacing:-.3px}
  .label{font-size:11.5px;color:var(--muted);margin-top:2px}
  .zitat{margin-top:9px;border-left:2px solid #2b3a4d;padding:6px 0 6px 10px;
         font-size:11.8px;color:#95a3b6;font-style:italic;max-height:96px;overflow:auto}
  .zitat b{background:rgba(49,214,143,.16);color:#c9f5e2;font-style:normal;
           border-radius:3px;padding:0 2px}
  .zitat .fehlt{color:var(--warn)}
  .leer{color:var(--muted);font-size:12.5px;font-style:italic}
  .tabs{display:flex;gap:6px;margin-bottom:11px}
  .tab{flex:1;background:var(--panel);border:1px solid var(--linie);border-radius:7px;
       padding:5px 8px;font-size:11.5px;color:var(--muted);cursor:pointer}
  .tab:hover{border-color:#33507a}
  .tab.an{background:#132033;border-color:#2c4a72;color:var(--text);font-weight:600}
  .bsumme{border:1px solid var(--linie);background:#0f1722;border-radius:8px;
          padding:9px 11px;font-size:12px;color:var(--muted);margin-bottom:11px}
  .bsumme b{color:var(--text);font-variant-numeric:tabular-nums}
  .beweis{border:1px solid var(--linie);background:linear-gradient(180deg,#111925,#0d141d);
          border-radius:9px;padding:9px 10px;margin-bottom:8px}
  .beweis.treffer{border-color:#1f5c42}
  .beweis.fehler{border-color:#5c2a28}
  .beweis.zusatz{border-style:dashed}
  .beweis .kopf{display:flex;justify-content:space-between;align-items:center;gap:8px}
  .beweis .status{font-size:10px;font-weight:650;border-radius:5px;padding:2px 6px;
                  white-space:nowrap}
  .beweis .status.ok{background:rgba(49,214,143,.16);color:var(--ok)}
  .beweis .status.nein{background:rgba(240,101,93,.16);color:var(--rot)}
  .beweis .status.warn{background:rgba(245,196,81,.16);color:var(--warn)}
  .werte{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);
         align-items:end;gap:6px;margin-top:7px}
  .werte .seite{min-width:0}
  .werte .seite span{display:block;font-size:9.5px;letter-spacing:.08em;
                     text-transform:uppercase;color:var(--muted)}
  .werte .seite b{display:block;font-size:17px;font-variant-numeric:tabular-nums;
                  letter-spacing:-.2px;overflow-wrap:anywhere}
  .werte .seite i{display:block;font-size:10.5px;color:var(--muted);font-style:normal}
  .werte .seite.leer b{color:#4a5768;font-weight:500}
  .werte .pfeil{color:#33414f;font-size:13px;padding-bottom:4px}
  .bmeta{display:flex;gap:5px;flex-wrap:wrap;margin-top:6px}
  .bmeta .tag{font-size:10px;color:var(--muted);border:1px solid var(--linie);
              border-radius:4px;padding:1px 5px}
  .bmeta .tag.warn{color:var(--warn);border-color:#4a3d17}
  footer{grid-column:1/-1;border-top:1px solid var(--linie);display:flex;
         align-items:center;gap:14px;padding:0 18px;background:rgba(10,14,20,.9)}
  button{background:var(--panel2);color:var(--text);border:1px solid var(--linie);
         border-radius:8px;padding:7px 13px;font-size:12.5px;cursor:pointer}
  button:hover{border-color:#33507a}
  button.haupt{background:var(--akzent);border-color:var(--akzent);color:#04101f;
               font-weight:650}
  .spur{flex:1;height:6px;background:#18202c;border-radius:4px;overflow:hidden;
        position:relative;cursor:pointer}
  .spur i{position:absolute;left:0;top:0;bottom:0;background:linear-gradient(90deg,#2b6fb5,#4ea1ff);
          width:0}
  .zeit{font-variant-numeric:tabular-nums;font-size:12px;color:var(--muted);
        min-width:112px;text-align:right}
  select{background:var(--panel2);color:var(--text);border:1px solid var(--linie);
         border-radius:8px;padding:7px 9px;font-size:12.5px}
  .warnung{color:var(--warn);font-size:12px}
  @media (max-width:1200px){.app{grid-template-columns:230px 1fr 330px}}
  @media (max-width:900px){
    body{overflow:auto;overflow-x:hidden}
    .app{grid-template-columns:minmax(0,1fr);grid-template-rows:56px auto auto auto auto;
         height:auto;min-height:100vh;width:100%;overflow-x:hidden}
    aside{max-height:230px;border-right:none;border-bottom:1px solid var(--linie)}
    main{grid-template-rows:auto auto 58vh;min-width:0;overflow:hidden}
    .kopf,.schritte{padding-left:14px;padding-right:14px}
    .kopf h1{font-size:18px;overflow-wrap:anywhere}
    .kopf .meta{overflow-wrap:anywhere}
    .kontext{flex-direction:column;gap:7px}
    .kv{max-width:100%;overflow-wrap:anywhere}
    .schritte{flex-direction:column;gap:6px}
    .schritt{min-width:0;width:100%}
    .rechts{border-left:none;border-top:1px solid var(--linie);max-height:none;min-width:0}
    footer{position:sticky;bottom:0;height:56px;gap:8px;padding:0 10px;flex-wrap:nowrap}
    footer button{padding:6px 9px}
    .zeit{min-width:62px;font-size:11px}
  }
</style>
</head>
<body>
<div class="app">
  <header>
    <div class="marke"><span class="puls" id="puls"></span>Extraktions-Studio</div>
    <span class="chip" id="c-modell">–</span>
    <span class="chip" id="c-fortschritt">–</span>
    <span class="chip kennzahlen" id="c-quellen" hidden></span>
    <div class="spacer"></div>
    <span class="chip" id="c-ordner">–</span>
    <span class="chip" id="c-uhr">–</span>
  </header>

  <aside>
    <h3 id="h-ordner">Volltexte im Ordner</h3>
    <div id="ordner"><div class="eintrag"><span class="sub">keine Dateien</span></div></div>
    <h3>Laufende Analyse</h3>
    <div id="playlist"></div>
  </aside>

  <main>
    <div class="kopf">
      <h1 id="titel">warte auf Daten …</h1>
      <div class="meta" id="untertitel"></div>
      <div class="kontext" id="kontext"></div>
    </div>
    <div class="schritte" id="schritte"></div>
    <div class="buehne"><div id="text"><span class="kein-text">Kein Volltext geladen.</span></div></div>
  </main>

  <div class="rechts">
    <div class="tabs">
      <button class="tab an" data-tab="zellen">Extraktion</button>
      <button class="tab" data-tab="beweis">Beweis</button>
    </div>
    <div id="zellen"><div class="leer">Noch keine Zellen in dieser Szene.</div></div>
    <div id="beweis" hidden></div>
  </div>

  <footer>
    <button class="haupt" id="play">▶ Play</button>
    <button id="zurueck">⏮</button>
    <button id="weiter">⏭</button>
    <select id="tempo">
      <option value="1">1×</option>
      <option value="1.6" selected>1,6×</option>
      <option value="2.5">2,5×</option>
      <option value="4">4×</option>
    </select>
    <div class="spur" id="spur"><i id="spur-i"></i></div>
    <div class="zeit" id="zeit">0 / 0</div>
  </footer>
</div>
<script>
const zustand = {liste:null, szene:null, index:0, spielt:false, timer:null,
                 schrittTimer:[], zellTimer:null, tempo:1.6, fertig:false,
                 ansicht:"zellen"};
/* Urteile des Scorers, gleiche Klassen wie in 81_demo_szenen.py. */
const KLASSE = {
  richtig:["Treffer","ok"],
  arm_vertauscht:["Arm vertauscht","nein"],
  feld_vertauscht:["Feld vertauscht","nein"],
  falsche_zeile:["falsche Zeile","nein"],
  rundung_oder_format:["knapp daneben (<=1 %)","warn"],
  wert_im_text:["im Text, nicht als Zelle","warn"],
  nicht_zelle:["im Text, nicht als Zelle","warn"],
  vorzeichen_abweichend:["Vorzeichen abweichend","nein"],
  wert_nicht_im_text:["Wert nirgends im Text","nein"],
  nicht_extrahiert:["nicht extrahiert","nein"],
  keine_zellen:["Antwort ohne Zellen","nein"],
  kein_aufruf:["kein Aufruf","nein"],
  offen:["ohne Urteil","warn"]
};
const $ = id => document.getElementById(id);
/* Der Export aus 87 bettet Liste und Szenen als JSON ein. Dann wird weder
   gefetcht noch gepollt; alles andere bleibt identisch. */
const EINGEBETTET = (typeof window !== "undefined" && window.STUDIO_DATEN) || null;

function esc(s){return String(s ?? "").replace(/[&<>]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;"}[c]));}

function nutzeListe(d){
  const vorher = zustand.liste;
  zustand.liste = d;
  zeichneListe(d);
  if(!zustand.szene && d.szenen.length) springe(0, false);
  if(vorher && d.szenen.length > vorher.szenen.length && zustand.spielt){
    /* neue Antworten: Playlist wächst, aktuelle Szene bleibt stehen */
  }
  $("c-modell").innerHTML = `<b>${esc(d.lauf.modell||"–")}</b> · effort ${esc(d.lauf.effort||"–")}`;
  $("c-fortschritt").innerHTML = `<b>${d.lauf.beantwortet}</b> / ${d.lauf.gesamt} Studien`;
  $("c-ordner").innerHTML =
    `${EINGEBETTET ? "Offline" : "Ordner"} <b>${esc(d.lauf.ordner)}</b>`;
  $("c-uhr").textContent = new Date().toLocaleTimeString("de-DE");
  const kz = d.lauf.kennzahlen || [], kq = $("c-quellen");
  if(kq){
    kq.hidden = !kz.length;
    if(kz.length) kq.innerHTML = kz.map(k =>
      `${esc(k.label)} <b>${esc(k.wert)}</b>`).join("  ·  ");
  }
}

async function holeListe(){
  if(EINGEBETTET){
    if(!zustand.liste) nutzeListe(EINGEBETTET.liste);
    return;
  }
  try{
    const r = await fetch("api/liste",{cache:"no-store"});
    if(!r.ok) throw new Error("HTTP "+r.status);
    nutzeListe(await r.json());
  }catch(e){
    $("c-uhr").textContent = "offline";
  }
}

function zeichneListe(d){
  const ordner = $("ordner");
  if(!d.dateien.length){
    ordner.innerHTML = `<div class="eintrag"><span class="sub">Ordner leer – Volltext ablegen</span></div>`;
  } else {
    ordner.innerHTML = d.dateien.map(f => `
      <div class="eintrag ${zustand.szene && zustand.szene.key === f.key ? "aktiv":""}"
           data-key="${esc(f.key)}">
        <div style="flex:1;min-width:0">
          <div class="rid">${esc(f.datei)}</div>
          <div class="sub">${esc(f.hinweis || f.outcome || f.status)}</div>
        </div>
        ${f.zellen ? `<span class="n">${f.zellen} Z.</span>` : ""}
      </div>`).join("");
    ordner.querySelectorAll(".eintrag").forEach(el =>
      el.onclick = () => springeKey(el.dataset.key, true));
  }
  const pl = $("playlist");
  pl.innerHTML = d.szenen.map((s,i) => `
    <div class="eintrag ${zustand.szene && zustand.szene.key === s.key ? "aktiv":""}"
         data-i="${i}" data-key="${esc(s.key)}">
      <div style="flex:1;min-width:0">
        <div class="rid">${esc(s.record_id)}</div>
        <div class="sub">${s.quelle_label ? esc(s.quelle_label) + " · " : ""}${esc(s.outcome || s.route || "")}</div>
      </div>
      <span class="n">${s.gold_zellen}</span>
    </div>`).join("");
  pl.querySelectorAll(".eintrag").forEach(el =>
    el.onclick = () => springe(Number(el.dataset.i), false));
}

async function springeKey(key, sofort){
  const d = zustand.liste;
  if(!d) return;
  const i = d.szenen.findIndex(s => s.key === key);
  if(i >= 0) return springe(i, sofort);
  await lade(key, sofort);
}

async function springe(i, sofort){
  const d = zustand.liste;
  if(!d || !d.szenen.length) return;
  zustand.index = Math.max(0, Math.min(d.szenen.length-1, i));
  await lade(d.szenen[zustand.index].key, sofort);
}

async function lade(key, sofort){
  if(EINGEBETTET){
    const daten = EINGEBETTET.szenen[key];
    if(!daten){
      $("zellen").innerHTML = `<div class="leer">Szene fehlt: ${esc(key)}</div>`;
      return;
    }
    zustand.szene = daten;
    zeichneSzene(daten, sofort);
    return;
  }
  try{
    const r = await fetch("api/szene?key=" + encodeURIComponent(key), {cache:"no-store"});
    const daten = await r.json();
    if(!r.ok || daten.hinweis){
      $("zellen").innerHTML = `<div class="leer">${esc(daten.fehler || "Szene fehlt")}</div>`;
      return;
    }
    zustand.szene = daten;
    zeichneSzene(daten, sofort);
  }catch(e){
    $("zellen").innerHTML = `<div class="leer">Fehler: ${esc(e.message)}</div>`;
  }
}

function leereTimer(){
  zustand.schrittTimer.forEach(t => clearTimeout(t));
  zustand.schrittTimer = [];
  clearTimeout(zustand.zellTimer);
}

function zeichneSzene(s, sofort){
  leereTimer();
  const k = s.kontext || {};
  $("titel").innerHTML = esc(s.record_id) +
    (s.studie && s.studie.pmcid ? "  ·  " + esc(s.studie.pmcid) : "") +
    (s.quelle_label
      ? `<span class="qbadge${s.quelle === "yun" ? " yun" : ""}">${esc(s.quelle_label)}</span>`
      : "");
  const bil = s.bilanz || {};
  $("untertitel").innerHTML =
    `${esc(k.outcome || "–")} · ${esc(k.outcome_type || "–")} · ` +
    `${s.material.zeichen.toLocaleString("de-DE")} Zeichen · ` +
    `${s.material.tabellen.length} Tabelle(n) · ` +
    `Gold ${s.studie.gold_zellen} Zellen (${s.studie.gold_input} erreichbar)`;
  $("kontext").innerHTML = `
    <div class="kv"><span>Intervention</span>${esc(k.intervention)}</div>
    <div class="kv"><span>Comparator</span>${esc(k.comparator)}</div>
    <div class="kv"><span>Zeitpunkt</span>${esc(k.zeitpunkt || "nicht gesetzt")}</div>`;

  const a = s.antwort || {};
  const schritte = [
    ["Volltext geroutet", `${s.route === "jats_xml" ? "JATS-XML" : "Markdown"} · ${s.material.zeichen.toLocaleString("de-DE")} Zeichen`],
    ["Prompt gebaut", `${s.prompt.zeichen.toLocaleString("de-DE")} Zeichen · Hash ${s.prompt.verifiziert ? "verifiziert" : "nicht im Lauf"}`],
    ["Modellaufruf", a.dauer_s != null ? `${a.dauer_s.toFixed(1)} s · ${a.completion_tokens ?? "–"} Tokens · ${a.versuche ?? 1} Versuch(e)` : "keine Modellantwort"],
    ["Zellen extrahiert", `${bil.zellen || 0} Zellen · ${bil.quotes_gefunden || 0}/${bil.quotes_gesamt || 0} Zitate im Text`],
  ];
  $("schritte").innerHTML = schritte.map(([t, u], i) =>
    `<div class="schritt" data-i="${i}"><span class="dot"></span>
      <span class="txt"><b>${esc(t)}</b><br>${esc(u)}</span></div>`).join("");

  zeichneText(s);
  $("zellen").innerHTML = `<div class="leer">Der Agent beginnt …</div>`;
  if(zustand.ansicht === "beweis"){ zeichneBeweis(s); return ablaufSofort(s); }
  if(sofort) return ablaufSofort(s);
  return ablauf(s);
}

function zeichneText(s){
  const text = s.material.text || "";
  const el = $("text");
  if(!text){ el.innerHTML = `<span class="kein-text">Kein Text im Material.</span>`; return; }
  el.textContent = text;
  const zellen = (s.zellen || []).filter(z => z.gefunden && z.position);
  if(!zellen.length) return;
  /* Zitate rueckwaerts markieren, damit Offsets gueltig bleiben */
  const sortiert = [...zellen].sort((a,b) => b.position[0] - a.position[0]);
  let html = esc(text);
  for(const z of sortiert){
    const [start, ende] = z.position;
    const vor = html.slice(0, start), mitte = html.slice(start, ende), nach = html.slice(ende);
    html = vor + `<mark class="treffer" data-feld="${esc(z.field)}">` + mitte + "</mark>" + nach;
  }
  el.innerHTML = html;
}

function ablaufSofort(s){
  document.querySelectorAll(".schritt").forEach(e => e.classList.add("fertig"));
  if(zustand.ansicht === "zellen") zeichneZellen(s, (s.zellen||[]).length);
  zustand.fertig = true;
}

function zahlText(v){
  return Number(v).toLocaleString("de-DE", {maximumFractionDigits: 4});
}

function zeichneBeweis(s){
  const box = $("beweis");
  const b = s.beweis || {};
  const zeilen = b.zeilen || [];
  const bil = b.bilanz || {};
  if(!zeilen.length){
    box.innerHTML = `<div class="leer">${bil.gold
      ? "Keine Zellen fuer diesen Auftrag."
      : "Fuer diesen Record ist keine Goldzelle hinterlegt."}</div>`;
    return;
  }
  const gold = bil.gold || 0, tp = bil.treffer || 0, fp = bil.fp || 0;
  let kopf = `<b>${tp}</b> von <b>${gold}</b> Goldzellen getroffen`;
  if(bil.gold_belegt != null && bil.gold_belegt < gold){
    kopf += ` · <b>${bil.tp_belegt}</b> von <b>${bil.gold_belegt}</b> im Material belegten`;
  }
  kopf += ` · <b>${bil.fn}</b> offen`;
  if(fp) kopf += ` · <b>${fp}</b> Modellwert(e) ohne Treffer`;
  box.innerHTML = `<div class="bsumme">${kopf}</div>` + zeilen.map(z => {
    const [txt, art] = KLASSE[z.status] || [z.status_text || "?", "warn"];
    const istGold = z.art === "gold";
    const klasse = z.status === "richtig" ? "treffer" : (istGold ? "fehler" : "zusatz");
    const tags = [];
    if(z.arm_hinweis) tags.push(`<span class="tag warn">Arm anders benannt (Scorer prueft Arm nicht)</span>`);
    if(istGold && !z.im_text) tags.push(`<span class="tag warn">Wert steht nicht im Material</span>`);
    if(z.abstand && z.status !== "richtig") tags.push(`<span class="tag">Abstand ${zahlText(z.abstand)}</span>`);
    return `<div class="beweis ${klasse}">
      <div class="kopf">
        <span class="feld">${esc(z.field)}</span>
        <span class="status ${art}">${esc(txt)}</span>
      </div>
      <div class="werte">
        <div class="seite ${istGold ? "" : "leer"}">
          <span>Gold</span>
          <b>${istGold ? zahlText(z.gold_value) : "—"}</b>
          <i>${esc(istGold ? (z.gold_arm || "—") : "keine Goldzelle")}</i>
        </div>
        <div class="pfeil">→</div>
        <div class="seite ${z.modell_value == null ? "leer" : ""}">
          <span>Modell</span>
          <b>${z.modell_value == null ? "—" : zahlText(z.modell_value)}</b>
          <i>${esc(z.modell_value == null ? "nicht extrahiert" : (z.modell_arm || "Arm fehlt"))}</i>
        </div>
      </div>
      ${tags.length ? `<div class="bmeta">${tags.join("")}</div>` : ""}
    </div>`;
  }).join("");
}

function ablauf(s){
  zustand.fertig = false;
  const t = zustand.tempo;
  const schritte = [...document.querySelectorAll(".schritt")];
  schritte.forEach((el,i) => {
    zustand.schrittTimer.push(setTimeout(() => {
      schritte.forEach(x => x.classList.remove("an"));
      el.classList.add("an");
      if(i > 0) schritte[i-1].classList.add("fertig");
      if(i === 1) scrollZitat(0);
    }, i * 900 / t));
  });
  const start = 4 * 900 / t;
  const n = (s.zellen||[]).length;
  zustand.schrittTimer.push(setTimeout(() => {
    schritte.forEach(x => x.classList.add("fertig"));
    $("zellen").innerHTML = "";
    let i = 0;
    const takt = () => {
      if(i >= n){ zustand.fertig = true; return; }
      zeichneZellen(s, i+1);
      scrollZitat(i);
      i++;
      zustand.zellTimer = setTimeout(takt, 1100 / t);
    };
    takt();
  }, start));
}

function zeichneZellen(s, bis){
  const zellen = (s.zellen || []).slice(0, bis);
  const box = $("zellen");
  if(!zellen.length){
    box.innerHTML = `<div class="leer">${s.bilanz && s.bilanz.fehler
      ? "Keine Zellen: " + esc(s.bilanz.fehler)
      : "Der Agent hat keine Zelle für dieses Outcome gefunden."}</div>`;
    return;
  }
  box.innerHTML = zellen.map((z, i) => `
    <div class="zelle" data-i="${i}">
      <div class="oben">
        <span class="feld">${esc(z.field)}</span>
        <span class="arm ${esc(z.arm || "intervention")}">${esc(z.arm || "intervention")}</span>
      </div>
      <div class="wert">${Number(z.value).toLocaleString("de-DE", {maximumFractionDigits: 4})}</div>
      <div class="label">${esc([z.row_label, z.col_label].filter(Boolean).join(" · ") || z.source_table_id || "")}</div>
      <div class="zitat">${zitatHtml(z)}</div>
    </div>`).join("");
  requestAnimationFrame(() => box.querySelectorAll(".zelle").forEach(el => el.classList.add("da")));
}

function zitatHtml(z){
  const q = z.verbatim_quote || "";
  if(!q) return `<span class="fehlt">kein Zitat geliefert</span>`;
  if(!z.gefunden) return `<span class="fehlt">Zitat nicht wörtlich im Text:</span> ${esc(q)}`;
  return `„${esc(q)}“`;
}

function scrollZitat(i){
  const marks = document.querySelectorAll("#text mark.treffer");
  const zelle = (zustand.szene && zustand.szene.zellen) || [];
  const feld = zelle[i] && zelle[i].field;
  const ziel = [...marks].find(m => m.dataset.feld === feld);
  if(ziel){
    ziel.scrollIntoView({behavior:"smooth", block:"center"});
    marks.forEach(m => m.style.boxShadow = "0 0 0 2px rgba(78,161,255,.25)");
    ziel.style.boxShadow = "0 0 0 3px rgba(49,214,143,.55)";
  }
}

function takt(){
  const d = zustand.liste;
  if(!d || !d.szenen.length) return;
  if(!zustand.fertig) return;               /* Szene laeuft noch */
  if(zustand.index >= d.szenen.length - 1){ pause(); return; }
  springe(zustand.index + 1, false);
}

function play(){
  zustand.spielt = true;
  $("play").textContent = "⏸ Pause";
  clearInterval(zustand.timer);
  zustand.timer = setInterval(takt, 2400);
  if(zustand.fertig) takt();
}
function pause(){
  zustand.spielt = false;
  $("play").textContent = "▶ Play";
  clearInterval(zustand.timer);
}

$("play").onclick = () => zustand.spielt ? pause() : play();
$("weiter").onclick = () => { pause(); springe(zustand.index + 1, true); };
$("zurueck").onclick = () => { pause(); springe(zustand.index - 1, true); };
$("tempo").onchange = e => { zustand.tempo = Number(e.target.value);
  if(zustand.szene) zeichneSzene(zustand.szene, true); };
$("spur").onclick = e => {
  const d = zustand.liste;
  if(!d || !d.szenen.length) return;
  const r = e.currentTarget.getBoundingClientRect();
  const p = Math.min(1, Math.max(0, (e.clientX - r.left) / r.width));
  pause(); springe(Math.round(p * (d.szenen.length - 1)), true);
};

function fortschritt(){
  const d = zustand.liste;
  if(!d || !d.szenen.length) return;
  const p = (zustand.index + 1) / d.szenen.length;
  $("spur-i").style.width = (p * 100).toFixed(2) + "%";
  $("zeit").textContent = `${zustand.index + 1} / ${d.szenen.length}`;
}

document.querySelectorAll(".tab").forEach(b => b.onclick = () => {
  if(zustand.ansicht === b.dataset.tab) return;
  zustand.ansicht = b.dataset.tab;
  document.querySelectorAll(".tab").forEach(x =>
    x.classList.toggle("an", x === b));
  $("zellen").hidden = zustand.ansicht !== "zellen";
  $("beweis").hidden = zustand.ansicht !== "beweis";
  if(zustand.szene) zeichneSzene(zustand.szene, true);
});

if(EINGEBETTET){
  const h = document.getElementById("h-ordner"), o = document.getElementById("ordner");
  if(h) h.hidden = true;
  if(o) o.hidden = true;
}
setInterval(() => { if(zustand.liste) zeichneListe(zustand.liste); fortschritt(); }, 1000);
if(!EINGEBETTET) setInterval(holeListe, 4000);
holeListe();
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    def _sende(self, code: int, typ: str, koerper: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(koerper)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            self.wfile.write(koerper)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self) -> None:  # noqa: N802
        teile = urlparse(self.path)
        pfad = teile.path
        if pfad in ("/", "/index.html"):
            self._sende(200, "text/html; charset=utf-8", SEITE.encode("utf-8"))
        elif pfad == "/api/liste":
            self._sende(200, "application/json; charset=utf-8",
                        json.dumps(liste(), ensure_ascii=False).encode("utf-8"))
        elif pfad == "/api/szene":
            key = (parse_qs(teile.query).get("key") or [""])[0]
            code, daten = szene(key)
            self._sende(code, "application/json; charset=utf-8",
                        json.dumps(daten, ensure_ascii=False).encode("utf-8"))
        else:
            self._sende(404, "text/plain; charset=utf-8", b"nicht gefunden")

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args()
    INBOX.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Studio: http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
