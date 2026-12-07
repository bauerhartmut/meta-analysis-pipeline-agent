"""Schritt 80: lokales Web-Dashboard fuer den 662er-Lauf.

Die Seite liest ausschliesslich vorhandene Artefakte und schreibt nichts:

- `run_yun662_volltext_variante/antworten.jsonl` (fertige Antworten)
- `run_yun662_volltext_variante/aufrufe.jsonl` (Telemetrie je Versuch)
- `run_yun662_volltext_variante/run_config.json` (Modell, Budget, Reihenfolge)
- `run_yun662_volltext_variante/lauf_bericht.json` (falls der Lauf beendet ist)
- `yun662_volltext_set_v2.json` (Goldzellen je Record)
- `yun662_variante_auswertung.json` und `yun662_v2_baseline.json` (falls vorhanden)

Kein Modellaufruf, keine Schluessel, kein CDN: HTML, CSS und SVG entstehen aus
der Standardbibliothek. Der Server hoert nur auf 127.0.0.1.

Aufruf: `.venv/bin/python benchmark_v2/scripts/80_yun662_webui.py --port 8765`
"""

from __future__ import annotations

import argparse
import json
import threading
from collections import Counter
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUS = ROOT / "audits" / "goldluecken_20261205"
LAUF = ROOT / "experiments" / "v8" / "run_yun662_volltext_variante"
SET = AUS / "yun662_volltext_set_v2.json"
AUSWERTUNG = AUS / "yun662_variante_auswertung.json"
BASELINE = AUS / "yun662_v2_baseline.json"

_sperre = threading.Lock()
_cache: dict[str, tuple[float, object]] = {}


def _lies(pfad: Path) -> object | None:
    """JSON mit mtime-Cache; fehlende oder halb geschriebene Dateien sind None."""
    try:
        mtime = pfad.stat().st_mtime
    except OSError:
        return None
    with _sperre:
        treffer = _cache.get(str(pfad))
        if treffer and treffer[0] == mtime:
            return treffer[1]
    try:
        daten = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    with _sperre:
        _cache[str(pfad)] = (mtime, daten)
    return daten


def _zeilen(pfad: Path) -> list[dict]:
    """JSONL zeilenweise; eine unvollstaendige letzte Zeile wird ignoriert."""
    try:
        roh = pfad.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    aus = []
    for z in roh.splitlines():
        z = z.strip()
        if not z:
            continue
        try:
            aus.append(json.loads(z))
        except json.JSONDecodeError:
            continue
    return aus


def _zeit(text: str | None) -> datetime | None:
    try:
        return datetime.strptime(str(text), "%Y-%m-%dT%H:%M:%S")
    except (TypeError, ValueError):
        return None


def zustand_bauen() -> dict:
    manifest = _lies(SET) or {}
    config = _lies(LAUF / "run_config.json") or {}
    bericht = _lies(LAUF / "lauf_bericht.json")
    eintraege = {z["record_id"]: z for z in manifest.get("records", [])}
    reihenfolge = [r for r in config.get("reihenfolge", []) if r in eintraege]

    antworten = _zeilen(LAUF / "antworten.jsonl")
    letzte_antwort: dict[str, dict] = {}
    for z in antworten:
        if z.get("record_id"):
            letzte_antwort[z["record_id"]] = z

    aufrufe = _zeilen(LAUF / "aufrufe.jsonl")
    je_record: dict[str, dict] = {}
    for z in aufrufe:
        rid = z.get("record_id")
        if not rid:
            continue
        alt = je_record.get(rid)
        if alt is None or int(z.get("versuch") or 0) >= int(alt.get("versuch") or 0):
            je_record[rid] = z

    records = []
    for rid in reihenfolge or list(eintraege):
        e = eintraege.get(rid, {})
        a = letzte_antwort.get(rid)
        u = je_record.get(rid) or {}
        if a is not None:
            zustand = "ok"
        elif u.get("zustand") == "endgueltig_fehlgeschlagen":
            zustand = "fehlgeschlagen"
        elif u.get("zustand") == "voruebergehend_fehlgeschlagen":
            zustand = "wiederholung"
        elif u.get("zustand") == "inhalt_unlesbar":
            zustand = "unlesbar"
        else:
            zustand = "offen"
        records.append({
            "record_id": rid,
            "pmcid": e.get("pmcid"),
            "route": e.get("route"),
            "zustand": zustand,
            "versuche": u.get("versuch") or 0,
            "letzter_status": u.get("http_status"),
            "letzter_grund": u.get("grund") or "",
            "gold_zellen": e.get("gold_zellen") or 0,
            "gold_input": e.get("gold_input") or 0,
            "gold_material": e.get("gold_material") or 0,
            "gold_tabellen": e.get("gold_tabellen") or 0,
            "tabellen": len(e.get("tabellen_ids") or []),
            "eingabe_zeichen": e.get("eingabe_zeichen") or 0,
            "content_zeichen": len(a.get("content") or "") if a else None,
            "completion_tokens": a.get("completion_tokens") if a else None,
            "reasoning_tokens": a.get("reasoning_tokens") if a else None,
            "finish_reason": a.get("finish_reason") if a else None,
        })

    # Zeitachse und Rate aus der Telemetrie: erster Aufruf bis jetzt.
    zeiten = [t for t in (_zeit(z.get("ts")) for z in aufrufe) if t]
    ok_zeiten = [t for t in (_zeit(z.get("ts")) for z in aufrufe if z.get("klasse") == "ok") if t]
    jetzt = datetime.now()
    start = min(zeiten) if zeiten else None
    ende = max(zeiten) if zeiten else None
    verstrichen = (jetzt - start).total_seconds() / 60 if start else 0.0
    fertig = len(letzte_antwort)
    rate = fertig / verstrichen if verstrichen > 0.2 else 0.0
    rest = max(0, len(records) - fertig)
    eta = rest / rate if rate > 0 else None
    letzter_aufruf = (jetzt - ende).total_seconds() if ende else None

    kumulativ = []
    for i, t in enumerate(sorted(ok_zeiten), start=1):
        if start:
            kumulativ.append([round((t - start).total_seconds() / 60, 2), i])

    retry_hist = Counter(int(z.get("versuch") or 0) for z in aufrufe)
    status_hist = Counter(str(z.get("http_status")) for z in aufrufe)
    gruende = Counter(str(z.get("grund") or "-") for z in aufrufe if z.get("klasse") != "ok")

    gold = {
        "gesamt": sum(r["gold_zellen"] for r in records),
        "input": sum(r["gold_input"] for r in records),
        "material": sum(r["gold_material"] for r in records),
        "erreicht": sum(r["gold_input"] for r in records if r["zustand"] == "ok"),
        "erreicht_gesamt": sum(r["gold_zellen"] for r in records if r["zustand"] == "ok"),
        "records_mit_tabellen": sum(1 for r in records if r["tabellen"]),
        "records_jats": sum(1 for r in records if r["route"] == "jats_xml"),
        "records_markdown": sum(1 for r in records if r["route"] != "jats_xml"),
    }
    tokens = [r["completion_tokens"] for r in records if r["completion_tokens"]]
    reason = [r["reasoning_tokens"] for r in records if r["reasoning_tokens"] is not None]
    leer = [r["record_id"] for r in records
            if r["zustand"] == "ok" and (r["content_zeichen"] or 0) < 40]

    return {
        "stand": jetzt.strftime("%Y-%m-%dT%H:%M:%S"),
        "lauf": {
            "name": LAUF.name, "modell": config.get("modell"),
            "modell_id": config.get("modell_id"),
            "reasoning_effort": config.get("reasoning_effort"),
            "max_tokens": config.get("max_tokens"),
            "eingabe_budget": config.get("eingabe_budget"),
            "prompt_limit": config.get("prompt_limit"),
            "records": len(records), "auftraege": config.get("auftraege"),
            "start": start.strftime("%Y-%m-%dT%H:%M:%S") if start else None,
            "letzter_aufruf_vor_s": round(letzter_aufruf, 1) if letzter_aufruf is not None else None,
        },
        "fortschritt": {
            "fertig": fertig, "gesamt": len(records), "rest": rest,
            "quote": round(fertig / len(records), 4) if records else 0.0,
            "verstrichen_min": round(verstrichen, 1),
            "rate_pro_min": round(rate, 3),
            "eta_min": round(eta, 1) if eta is not None else None,
            "kumulativ": kumulativ[-400:],
        },
        "telemetrie": {
            "aufrufe": len(aufrufe), "versuche": len(aufrufe),
            "ok": sum(1 for z in aufrufe if z.get("klasse") == "ok"),
            "http_429": sum(1 for z in aufrufe if z.get("http_status") == 429),
            "andere_fehler": sum(1 for z in aufrufe
                                 if z.get("klasse") != "ok" and z.get("http_status") != 429),
            "klassen": dict(Counter(str(z.get("klasse")) for z in aufrufe)),
            "status": dict(status_hist),
            "gruende": dict(gruende.most_common(8)),
            "retry_histogramm": {str(k): v for k, v in sorted(retry_hist.items())},
        },
        "zustaende": dict(Counter(r["zustand"] for r in records)),
        "tokens": {
            "completion_median": _median(tokens),
            "completion_summe": sum(tokens),
            "reasoning_median": _median(reason),
            "leere_antworten": leer,
        },
        "gold": gold,
        "records": records,
        "bericht": bericht,
        "auswertung": _lies(AUSWERTUNG),
        "baseline": _lies(BASELINE),
    }


def _median(werte: list) -> float | None:
    if not werte:
        return None
    s = sorted(werte)
    m = len(s) // 2
    return float(s[m]) if len(s) % 2 else round((s[m - 1] + s[m]) / 2, 1)


SEITE = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Yun-662-Lauf</title>
<style>
  :root {
    --bg: #0f1115; --panel: #171a21; --linie: #262b35; --text: #e6e9ef;
    --muted: #8b93a3; --ok: #35c98a; --warten: #f2c14e; --fehler: #e5645c;
    --offen: #3a4150; --akzent: #6aa9ff;
  }
  * { box-sizing: border-box; }
  body { margin: 0; background: var(--bg); color: var(--text);
         font: 14px/1.5 "Segoe UI", system-ui, sans-serif; }
  header { padding: 18px 24px; border-bottom: 1px solid var(--linie);
           display: flex; flex-wrap: wrap; gap: 16px; align-items: baseline; }
  h1 { font-size: 18px; margin: 0; font-weight: 600; letter-spacing: .2px; }
  header .meta { color: var(--muted); font-size: 12.5px; }
  main { padding: 20px 24px 48px; max-width: 1500px; margin: 0 auto; }
  .gitter { display: grid; gap: 16px;
            grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  .karte { background: var(--panel); border: 1px solid var(--linie);
           border-radius: 10px; padding: 16px; }
  .karte h2 { font-size: 12px; text-transform: uppercase; letter-spacing: .08em;
              color: var(--muted); margin: 0 0 10px; font-weight: 600; }
  .zahl { font-size: 30px; font-weight: 600; font-variant-numeric: tabular-nums; }
  .zahl klein { font-size: 14px; color: var(--muted); font-weight: 400; }
  .hinweis { color: var(--muted); font-size: 12.5px; margin-top: 6px; }
  .balken { height: 10px; border-radius: 6px; background: var(--offen);
            overflow: hidden; margin-top: 10px; }
  .balken > i { display: block; height: 100%; background: var(--ok); width: 0; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { text-align: right; padding: 7px 10px; border-bottom: 1px solid var(--linie); }
  th:first-child, td:first-child { text-align: left; }
  th { color: var(--muted); font-weight: 500; font-size: 12px;
       text-transform: uppercase; letter-spacing: .05em; }
  .breit { grid-column: 1 / -1; }
  #raster { display: grid; gap: 2px; margin-top: 4px;
            grid-template-columns: repeat(auto-fill, minmax(9px, 1fr)); }
  #raster i { aspect-ratio: 1; border-radius: 2px; background: var(--offen);
              display: block; }
  #raster i.ok { background: var(--ok); }
  #raster i.wiederholung { background: var(--warten); }
  #raster i.fehlgeschlagen { background: var(--fehler); }
  #raster i.unlesbar { background: var(--akzent); }
  .legende { display: flex; gap: 16px; flex-wrap: wrap; color: var(--muted);
             font-size: 12.5px; margin-top: 12px; }
  .legende span::before { content: ""; display: inline-block; width: 9px; height: 9px;
                          border-radius: 2px; margin-right: 6px; background: var(--offen); }
  .legende .l-ok::before { background: var(--ok); }
  .legende .l-w::before { background: var(--warten); }
  .legende .l-f::before { background: var(--fehler); }
  .legende .l-u::before { background: var(--akzent); }
  .laufend { display: inline-block; width: 8px; height: 8px; border-radius: 50%;
             background: var(--ok); margin-right: 7px; animation: puls 1.6s infinite; }
  @keyframes puls { 50% { opacity: .25; } }
  code { background: #10131a; padding: 1px 6px; border-radius: 4px;
         font-size: 12.5px; color: #c9d4e6; }
  .zwei { display: grid; gap: 16px; grid-template-columns: 1.4fr 1fr; }
  @media (max-width: 900px) { .zwei { grid-template-columns: 1fr; } }
  .tabelle-scroll { max-height: 420px; overflow: auto; }
  .status-ok { color: var(--ok); } .status-w { color: var(--warten); }
  .status-f { color: var(--fehler); } .status-o { color: var(--muted); }
</style>
</head>
<body>
<header>
  <h1><span class="laufend" id="puls"></span>Yun-662-Variantenlauf</h1>
  <span class="meta" id="kopfmeta">lade …</span>
</header>
<main>
  <div class="gitter">
    <div class="karte">
      <h2>Fortschritt</h2>
      <div class="zahl" id="f-fertig">–</div>
      <div class="balken"><i id="f-balken"></i></div>
      <div class="hinweis" id="f-hinweis"></div>
    </div>
    <div class="karte">
      <h2>Rate und Restzeit</h2>
      <div class="zahl" id="f-rate">–</div>
      <div class="hinweis" id="f-eta"></div>
    </div>
    <div class="karte">
      <h2>Goldzellen erreicht</h2>
      <div class="zahl" id="f-gold">–</div>
      <div class="hinweis" id="f-goldhinweis"></div>
    </div>
    <div class="karte">
      <h2>Drosselung</h2>
      <div class="zahl" id="f-429">–</div>
      <div class="hinweis" id="f-429hinweis"></div>
    </div>
  </div>

  <div class="gitter" style="margin-top:16px">
    <div class="karte breit">
      <h2>Alle 662 Records</h2>
      <div id="raster"></div>
      <div class="legende">
        <span class="l-ok">beantwortet</span>
        <span class="l-w">wird wiederholt</span>
        <span class="l-f">endgültig fehlgeschlagen</span>
        <span class="l-u">Inhalt unlesbar</span>
        <span>grau: offen</span>
      </div>
    </div>

    <div class="karte zwei" style="grid-column:1/-1; display:grid">
      <div>
        <h2>Antworten über die Zeit</h2>
        <svg id="kurve" viewBox="0 0 640 220" width="100%" height="220"
             preserveAspectRatio="none"></svg>
        <div class="hinweis" id="kurve-hinweis"></div>
      </div>
      <div>
        <h2>Versuche je Auftrag</h2>
        <table><tbody id="retry"></tbody></table>
        <h2 style="margin-top:16px">Gründe für Fehlversuche</h2>
        <table><tbody id="gruende"></tbody></table>
      </div>
    </div>

    <div class="karte breit">
      <h2>Auswertung</h2>
      <div id="auswertung" class="hinweis">Noch kein Auswertungsartefakt.</div>
    </div>

    <div class="karte breit">
      <h2>Records mit den meisten Fehlversuchen</h2>
      <div class="tabelle-scroll">
        <table>
          <thead><tr><th>Record</th><th>Zustand</th><th>Versuche</th>
            <th>Gold</th><th>Gold erreichbar</th><th>Tabellen</th>
            <th>Zeichen</th><th>Grund</th></tr></thead>
          <tbody id="langsam"></tbody>
        </table>
      </div>
    </div>
  </div>
</main>
<script>
const farben = {ok:"ok", wiederholung:"wiederholung", fehlgeschlagen:"fehlgeschlagen",
                unlesbar:"unlesbar", offen:"offen"};
let letzteDaten = null;

function kurz(n) {
  if (n === null || n === undefined) return "–";
  return new Intl.NumberFormat("de-DE").format(n);
}
function dauer(min) {
  if (min === null || min === undefined || !isFinite(min)) return "–";
  if (min < 1) return "unter 1 Minute";
  if (min < 90) return Math.round(min) + " Minuten";
  const h = Math.floor(min / 60), m = Math.round(min % 60);
  return h + " h " + m + " min";
}

function zeichneKurve(kumulativ, gesamt) {
  const svg = document.getElementById("kurve");
  const B = 640, H = 220, r = 28, o = 22;
  const maxX = Math.max(1, ...kumulativ.map(p => p[0]));
  const pfad = kumulativ.map((p, i) => {
    const x = o + (p[0] / maxX) * (B - o - r);
    const y = H - r - (p[1] / Math.max(1, gesamt)) * (H - r - o);
    return (i ? "L" : "M") + x.toFixed(1) + " " + y.toFixed(1);
  }).join(" ");
  const ziel = H - r - (Math.min(gesamt, 662) / Math.max(1, gesamt)) * (H - r - o);
  svg.innerHTML =
    `<line x1="${o}" y1="${H - r}" x2="${B - r}" y2="${H - r}" stroke="#262b35"/>` +
    `<line x1="${o}" y1="${ziel.toFixed(1)}" x2="${B - r}" y2="${ziel.toFixed(1)}"
       stroke="#3a4150" stroke-dasharray="4 4"/>` +
    `<text x="${B - r}" y="${(ziel - 6).toFixed(1)}" fill="#8b93a3"
       font-size="10" text-anchor="end">662</text>` +
    `<path d="${pfad}" fill="none" stroke="#35c98a" stroke-width="2"/>` +
    `<text x="${o}" y="${H - 6}" fill="#8b93a3" font-size="10">0 min</text>` +
    `<text x="${B - r}" y="${H - 6}" fill="#8b93a3" font-size="10"
       text-anchor="end">${maxX.toFixed(0)} min</text>`;
}

function auswertungHtml(a, b) {
  if (!a) return "Noch kein Auswertungsartefakt.";
  const zeile = (name, s) => {
    if (!s) return "";
    const g = s.gesamt || {};
    return `<tr><td>${name}</td><td>${kurz(s.records)}</td><td>${kurz(s.goldzellen)}</td>
      <td>${kurz(g.tp)}</td><td>${kurz(g.fp)}</td><td>${kurz(g.fn)}</td>
      <td>${g.precision ?? "–"}</td><td>${g.recall ?? "–"}</td><td>${g.f1 ?? "–"}</td></tr>`;
  };
  let html = `<table><thead><tr><th>Stufe</th><th>Records</th><th>Goldzellen</th>
    <th>TP</th><th>FP</th><th>FN</th><th>Precision</th><th>Recall</th><th>F1</th>
    </tr></thead><tbody>` + zeile("Alle Goldzellen", a.stufe1_gesamt) +
    zeile("Im Material belegt", a.stufe2_material);
  if (b && b.gesamt) {
    const g = b.gesamt;
    html += `<tr><td>V2-Baseline</td><td>${kurz(b.records)}</td><td>${kurz(b.goldzellen)}</td>
      <td>${kurz(g.tp)}</td><td>${kurz(g.fp)}</td><td>${kurz(g.fn)}</td>
      <td>${g.precision}</td><td>${g.recall}</td><td>${g.f1}</td></tr>`;
  }
  return html + "</tbody></table>";
}

async function hole() {
  try {
    const r = await fetch("api/status", {cache: "no-store"});
    if (!r.ok) throw new Error("HTTP " + r.status);
    letzteDaten = await r.json();
    zeichne(letzteDaten);
    document.getElementById("puls").style.background =
      (letzteDaten.fortschritt.fertig >= letzteDaten.fortschritt.gesamt) ? "#8b93a3" : "#35c98a";
  } catch (e) {
    document.getElementById("kopfmeta").textContent =
      "Keine Verbindung (" + e.message + ") – letzter Stand bleibt stehen.";
  }
}

function zeichne(d) {
  const f = d.fortschritt, l = d.lauf, t = d.telemetrie, g = d.gold;
  document.getElementById("kopfmeta").textContent =
    `${l.modell_id || l.modell} · effort ${l.reasoning_effort} · ` +
    `Start ${l.start || "–"} · Stand ${d.stand.replace("T", " ")}`;

  document.getElementById("f-fertig").innerHTML =
    `${kurz(f.fertig)} <small>von ${kurz(f.gesamt)}</small>`;
  document.getElementById("f-balken").style.width = (f.quote * 100).toFixed(1) + "%";
  document.getElementById("f-hinweis").textContent =
    `${(f.quote * 100).toFixed(1)} % · ${kurz(f.rest)} offen · seit ${dauer(f.verstrichen_min)}`;

  document.getElementById("f-rate").textContent = f.rate_pro_min
    ? f.rate_pro_min.toFixed(2) + " / min" : "–";
  document.getElementById("f-eta").textContent = f.eta_min !== null
    ? "Restzeit grob " + dauer(f.eta_min) + " (linear fortgeschrieben)"
    : "Noch keine Rate messbar";

  document.getElementById("f-gold").innerHTML =
    `${kurz(g.erreicht)} <small>von ${kurz(g.input)} erreichbaren</small>`;
  document.getElementById("f-goldhinweis").textContent =
    `${kurz(g.gesamt)} Goldzellen gesamt, davon ${kurz(g.material)} im Material belegt; ` +
    `bei beantworteten Records ${kurz(g.erreicht_gesamt)} Zellen im Gold.`;

  document.getElementById("f-429").textContent = kurz(t.http_429);
  document.getElementById("f-429hinweis").textContent =
    `${kurz(t.versuche)} Versuche für ${kurz(f.fertig)} Antworten · ` +
    `${kurz(t.andere_fehler)} andere Fehlversuche`;

  const raster = document.getElementById("raster");
  raster.innerHTML = d.records.map(r =>
    `<i class="${farben[r.zustand] || "offen"}" title="${r.record_id} · ${r.zustand}` +
    `${r.versuche ? " · " + r.versuche + " Versuche" : ""}` +
    `${r.letzter_status ? " · HTTP " + r.letzter_status : ""}` +
    ` · Gold ${r.gold_input}/${r.gold_zellen}"></i>`).join("");

  zeichneKurve(f.kumulativ, f.gesamt);
  document.getElementById("kurve-hinweis").textContent =
    `${f.kumulativ.length} beantwortete Aufrufe auf der Zeitachse; ` +
    `letzter Aufruf vor ${l.letzter_aufruf_vor_s ?? "–"} s.`;

  const retry = document.getElementById("retry");
  retry.innerHTML = Object.entries(t.retry_histogramm).map(([k, v]) =>
    `<tr><td>${k} Versuch${k === "1" ? "" : "e"}</td><td>${kurz(v)}</td></tr>`).join("");
  const gruende = document.getElementById("gruende");
  gruende.innerHTML = Object.entries(t.gruende).map(([k, v]) =>
    `<tr><td>${k}</td><td>${kurz(v)}</td></tr>`).join("") ||
    `<tr><td>keine Fehlversuche</td><td>0</td></tr>`;

  document.getElementById("auswertung").innerHTML = auswertungHtml(d.auswertung, d.baseline);

  const langsam = [...d.records]
    .sort((a, b) => b.versuche - a.versuche || a.record_id.localeCompare(b.record_id))
    .slice(0, 25);
  const kl = {ok: "status-ok", wiederholung: "status-w", fehlgeschlagen: "status-f"};
  document.getElementById("langsam").innerHTML = langsam.map(r =>
    `<tr><td>${r.record_id}</td><td class="${kl[r.zustand] || "status-o"}">${r.zustand}</td>
     <td>${r.versuche}</td><td>${r.gold_zellen}</td><td>${r.gold_input}</td>
     <td>${r.tabellen}</td><td>${kurz(r.content_zeichen)}</td>
     <td>${r.letzter_grund || "–"}</td></tr>`).join("");
}

hole();
setInterval(hole, 5000);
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
        self.wfile.write(koerper)

    def do_GET(self) -> None:  # noqa: N802
        pfad = self.path.split("?", 1)[0]
        if pfad in ("/", "/index.html"):
            self._sende(200, "text/html; charset=utf-8", SEITE.encode("utf-8"))
        elif pfad == "/api/status":
            daten = json.dumps(zustand_bauen(), ensure_ascii=False).encode("utf-8")
            self._sende(200, "application/json; charset=utf-8", daten)
        else:
            self._sende(404, "text/plain; charset=utf-8", b"nicht gefunden")

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Dashboard: http://127.0.0.1:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
