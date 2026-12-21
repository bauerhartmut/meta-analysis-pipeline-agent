"""Agent-Fenster: zeigt live, was der Agent gerade macht.

Eine eigene Seite des Studios (`/agent/<kennung>`), eingebettet in der
Lauf-Karte wie die Review-Workbench. Sie liest `agent_live.json` ueber
`/api/projekte/<kennung>/agent` und den Volltext ueber
`/api/projekte/<kennung>/agent/text`. Keine CDN, kein Fremd-JavaScript.
Links stehen die Studien, in der Mitte der Volltext mit markierten Zitaten,
rechts der Auftrag, die Lesung des Modells, die geprueften Zeilen und das
Protokoll.
"""

from __future__ import annotations

from html import escape

CSS = r"""
:root { --bg:#0e1319; --panel:#151d25; --card:#1a232c; --line:#2a3641;
        --ink:#e8eef4; --muted:#93a3b3; --accent:#2f9e6b; --accent2:#3b82f6;
        --warn:#e0a72a; --bad:#d9534f; }
* { box-sizing:border-box; }
html, body { margin:0; height:100%; }
body { font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
       background:var(--bg); color:var(--ink); font-size:13px; }
header.leiste { display:flex; flex-direction:column; gap:.35rem;
  padding:.55rem .8rem; background:var(--panel);
  border-bottom:1px solid var(--line); }
.zeile { display:flex; gap:.5rem; align-items:center; flex-wrap:wrap; }
.grow { flex:1; }
.muted { color:var(--muted); }
.klein { font-size:.74rem; }
b.zustand { font-size:1rem; }
.dot { width:10px; height:10px; border-radius:50%; background:var(--muted);
  display:inline-block; flex:none; }
@keyframes puls { 0% { box-shadow:0 0 0 0 rgba(47,158,107,.5); }
  70% { box-shadow:0 0 0 8px rgba(47,158,107,0); }
  100% { box-shadow:0 0 0 0 rgba(47,158,107,0); } }
.dot.laeuft { background:var(--accent); animation:puls 1.6s infinite; }
.dot.wartet { background:var(--accent2); animation:puls 2.2s infinite; }
.dot.fertig { background:var(--accent); }
.dot.fehler, .dot.abgebrochen { background:var(--bad); }
.pill { font-size:.72rem; padding:.1rem .45rem; border-radius:999px;
  border:1px solid var(--line); color:var(--muted); white-space:nowrap; }
.pill.tut { color:#04121f; background:var(--accent); border-color:var(--accent);
  font-weight:600; }
.pill.fertig { color:#bfe9d1; border-color:#2f6b4c; }
.badge { font-size:.68rem; padding:.06rem .4rem; border-radius:999px;
  border:1px solid var(--line); color:var(--muted); white-space:nowrap; }
.badge.laeuft { color:#f5dfa5; border-color:#8a6b22; }
.badge.fertig { color:#bfe9d1; border-color:#2f6b4c; }
.badge.fehler { color:#f2c2c1; border-color:#7a3230; }
.badge.roh { color:#cfe0ff; border-color:#33507f; }
.badge.warn { color:#f3dca0; border-color:#8a6b22; }
.balken { height:6px; border-radius:999px; background:#0d141a;
  border:1px solid var(--line); overflow:hidden; }
.balken .fuell { height:100%; width:0; border-radius:999px;
  background:linear-gradient(90deg,#2f9e6b,#3b82f6); transition:width .6s ease; }
main.raster { display:grid; grid-template-columns:270px minmax(0,1fr) 390px;
  gap:0; height:calc(100vh - 88px); min-height:320px; }
aside.links, aside.rechts { overflow:auto; padding:.55rem .6rem;
  background:var(--panel); }
aside.links { border-right:1px solid var(--line); }
aside.rechts { border-left:1px solid var(--line); }
section.mitte { display:flex; flex-direction:column; min-width:0; min-height:0; }
h3 { font-size:.72rem; text-transform:uppercase; letter-spacing:.6px;
  color:var(--muted); margin:.1rem 0 .45rem; display:flex; gap:.4rem;
  align-items:center; }
h4 { font-size:.78rem; margin:.7rem 0 .35rem; color:var(--muted);
  text-transform:uppercase; letter-spacing:.4px; }
h4:first-child { margin-top:0; }
.studie { border:1px solid var(--line); border-radius:8px; padding:.4rem .45rem;
  margin-bottom:.35rem; cursor:pointer; background:var(--card);
  animation:einblenden .25s ease-out; }
@keyframes einblenden { from { opacity:.4; } to { opacity:1; } }
.studie:hover { border-color:#41525f; }
.studie.sel { border-color:var(--accent2); box-shadow:0 0 0 1px var(--accent2); }
.studie.jetzt { background:#16242c; }
.studie .kopf { display:flex; gap:.35rem; align-items:center; margin-bottom:.15rem; }
.studie .titel { display:-webkit-box; -webkit-line-clamp:2;
  -webkit-box-orient:vertical; overflow:hidden; line-height:1.3; }
.leiste2 { display:flex; gap:.45rem; align-items:center; flex-wrap:wrap;
  padding:.45rem .6rem; border-bottom:1px solid var(--line);
  background:var(--panel); position:sticky; top:0; z-index:2; }
.btn { font:inherit; border-radius:6px; border:1px solid var(--line);
  background:#202a33; color:var(--ink); padding:.22rem .55rem;
  cursor:pointer; font-size:.76rem; }
.btn:hover { border-color:#41525f; }
.btn:disabled { opacity:.4; cursor:not-allowed; }
.volltext { flex:1; overflow:auto; padding:.6rem .8rem; line-height:1.55;
  white-space:pre-wrap; word-break:break-word; font-size:.8rem; }
.ausserhalb { opacity:.35; }
mark.mark { background:rgba(224,167,42,.28); color:inherit;
  border-bottom:2px solid var(--warn); padding:0; }
mark.mark.roh { background:rgba(59,130,246,.30); border-bottom-color:var(--accent2); }
mark.mark.warn { background:rgba(217,83,79,.25); border-bottom-color:var(--bad); }
mark.mark.aktiv { background:rgba(47,158,107,.5) !important;
  border-bottom-color:var(--accent) !important; }
.karte { background:var(--card); border:1px solid var(--line);
  border-radius:8px; padding:.5rem .55rem; margin-bottom:.55rem; }
.karte .gross { font-weight:600; font-size:.86rem; margin-bottom:.15rem; }
.aufruf { border:1px solid var(--line); border-radius:7px; padding:.4rem .45rem;
  margin:.35rem 0; background:#121a21; }
.aufruf .kopf { display:flex; gap:.35rem; align-items:center; flex-wrap:wrap;
  margin-bottom:.25rem; }
.wert { display:flex; flex-wrap:wrap; gap:.28rem; margin:.25rem 0; }
.wert span { font-size:.7rem; padding:.06rem .35rem; border-radius:6px;
  background:#0d141a; border:1px solid var(--line); color:var(--ink); }
.wert span.art { color:#cfe0ff; border-color:#33507f; }
.wert span.bad { color:#f2c2c1; border-color:#7a3230; }
.zitat { margin:.3rem 0 0; padding:.3rem .45rem; border-left:3px solid var(--warn);
  background:#0a1016; font-family:ui-monospace,Consolas,monospace;
  font-size:.7rem; line-height:1.4; white-space:pre-wrap; word-break:break-word;
  max-height:9rem; overflow:auto; }
.zitat.roh { border-left-color:var(--accent2); }
.zitat.warn { border-left-color:var(--bad); }
.zeile-titel { font-weight:600; font-size:.8rem; margin-top:.3rem; }
.ereignis { display:flex; gap:.4rem; padding:.14rem 0;
  border-bottom:1px solid rgba(42,54,65,.6); font-size:.74rem; }
.ereignis .z { color:var(--muted); font-family:ui-monospace,Consolas,monospace;
  flex:none; }
.ereignis.warn .t { color:#f3dca0; }
.ereignis.gut .t { color:#bfe9d1; }
details { margin:.25rem 0; }
summary { cursor:pointer; color:#8fc7ff; font-size:.74rem; }
pre.auszug { margin:.25rem 0 0; padding:.35rem .45rem; background:#0a1016;
  border:1px solid var(--line); border-radius:6px; font-size:.7rem;
  white-space:pre-wrap; word-break:break-word; max-height:12rem;
  overflow:auto; font-family:ui-monospace,Consolas,monospace; }
.ring { width:12px; height:12px; border-radius:50%; display:inline-block;
  border:2px solid #2a3641; border-top-color:var(--accent2);
  animation:dreh .9s linear infinite; vertical-align:-2px; }
@keyframes dreh { to { transform:rotate(360deg); } }
.hinweis { font-size:.76rem; color:var(--muted); margin:.2rem 0; }
.fehler { color:#f2c2c1; }
.ok { color:#9fd9b8; }
.leer { padding:.6rem; color:var(--muted); }
@media (max-width: 1000px) {
  main.raster { grid-template-columns:1fr; height:auto; }
  aside.links, aside.rechts { border:none; border-top:1px solid var(--line); }
  .volltext { max-height:60vh; }
}
"""

JS = r"""
const KENNUNG = document.body.dataset.kennung
  || decodeURIComponent(location.pathname.replace(/^\/agent\//, "").replace(/\/$/, ""));
const S = {stand: null, auswahl: null, texte: {}, laedt: {}, geladen: {},
           markIndex: 0, textSchluessel: "", html: {}, offen: {},
           timer: null, fehler: ""};

const $ = (id) => document.getElementById(id);
const esc = (t) => String(t === null || t === undefined ? "" : t)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
  .replace(/"/g, "&quot;");

function zahl(v) {
  if (v === null || v === undefined || v === "") return "";
  if (typeof v === "number") return String(v);
  return String(v);
}

function setze(id, html) {
  if (S.html[id] === html) return;
  S.html[id] = html;
  const el = $(id);
  if (el) el.innerHTML = html;
}

const ZUSTAND = {laeuft: "Agent arbeitet", wartet: "Wartet auf Prüfung",
  fertig: "Fertig", fehler: "Fehler", abgebrochen: "Abgebrochen",
  leerlauf: "Bereit"};
const STUDIEN_STATUS = {
  zu_laden: ["lädt", "laeuft"], geladen: ["geladen", "fertig"],
  wartet: ["wartet", ""], offen: ["liest jetzt", "laeuft"],
  gelesen: ["gelesen", "fertig"], leer: ["0 Zeilen", "warn"],
  fehler: ["Fehler", "fehler"]};

function dauer(von, bis) {
  const a = Date.parse(von || "");
  const b = bis ? Date.parse(bis) : Date.now();
  if (!a || !b || b < a) return "";
  let s = Math.round((b - a) / 1000);
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  s = s % 60;
  return (h ? h + " h " : "") + (h || m ? m + " min " : "") + s + " s";
}

function laufZustand(d) {
  const lauf = d.lauf || {};
  if (d.zustand === "laeuft" && lauf.zustand && lauf.zustand !== "laeuft")
    return lauf.zustand;
  return d.zustand || lauf.zustand || "laeuft";
}

function waehleStudie(d) {
  const liste = d.studien || [];
  if (!liste.length) return null;
  const ak = (d.aktuell || {}).pmcid;
  if (S.auswahl && liste.some(s => s.pmcid === S.auswahl)) return S.auswahl;
  if (ak && liste.some(s => s.pmcid === ak)) return ak;
  const mitText = liste.find(s => s.text_id);
  return (mitText || liste[0]).pmcid;
}

function studienKarte(s, ak) {
  const [text, cls] = STUDIEN_STATUS[s.status] || [s.status || "?", ""];
  const n = (s.gespeichert || []).length;
  const label = s.status === "gelesen" ? (n + (n === 1 ? " Zeile" : " Zeilen")) : text;
  return `<div class="studie ${s.pmcid === S.auswahl ? "sel" : ""} ${s.pmcid === ak ? "jetzt" : ""}" data-pmcid="${esc(s.pmcid)}">
    <div class="kopf"><span class="badge ${esc(cls)}">${esc(label)}</span>
      <b>${esc(s.pmcid)}</b>${s.pmcid === ak && s.status === "offen"
        ? '<span class="ring"></span>' : ""}</div>
    <div class="titel klein muted">${esc(s.titel || "ohne Titel")}</div></div>`;
}

function markenAus(text, studie) {
  const aus = [];
  const passt = (m) => !aus.some(a => m.start < a.end && m.end > a.start);
  for (const r of (studie.gespeichert || [])) {
    const q = r.quote || "";
    let start = Number(r.quote_start), ende = Number(r.quote_end);
    if (q && !(start >= 0 && ende > start && text.substr(start, ende - start) === q)) {
      const i = text.indexOf(q);
      if (i >= 0) { start = i; ende = i + q.length; } else { start = -1; }
    }
    if (start >= 0 && ende > start && ende <= text.length) {
      const m = {start, end: ende, art: r.status === "belegt" ? "belegt" : "warn",
                 pass: r.pass, titel: "Pass " + r.pass + " · " + r.status};
      if (passt(m)) aus.push(m);
    }
  }
  for (const c of (studie.aufrufe || [])) {
    for (const r of (c.zeilen || [])) {
      const q = (r.quote || "").trim();
      if (!q) continue;
      const q2 = q.replace(/\s+/g, " ");
      let i = text.indexOf(q), len = q.length;
      if (i < 0 && q2 !== q) { i = text.indexOf(q2); len = q2.length; }
      if (i >= 0) {
        const m = {start: i, end: i + len, art: "roh", pass: c.pass,
                   titel: "Pass " + c.pass + " · Vorschlag des Modells"};
        if (passt(m)) aus.push(m);
      }
    }
  }
  aus.sort((a, b) => a.start - b.start);
  return aus;
}

function markiere(text, marken, fenster) {
  const fAktiv = !!(fenster && fenster.start >= 0
    && fenster.ende > fenster.start && fenster.ende <= text.length);
  const fS = fAktiv ? fenster.start : -1;
  const fE = fAktiv ? fenster.ende : -1;
  const roh = (a, b) => {
    if (b <= a) return "";
    if (!fAktiv) return esc(text.slice(a, b));
    let h = "", pos = a;
    if (pos < fS) {
      const bis = Math.min(b, fS);
      h += `<span class="ausserhalb">${esc(text.slice(pos, bis))}</span>`;
      pos = bis;
    }
    if (pos < b && pos >= fS && pos < fE) {
      const bis = Math.min(b, fE);
      h += esc(text.slice(pos, bis));
      pos = bis;
    }
    if (pos < b)
      h += `<span class="ausserhalb">${esc(text.slice(pos, b))}</span>`;
    return h;
  };
  let h = "", pos = 0;
  marken.forEach((m, i) => {
    if (m.start < pos) return;
    h += roh(pos, m.start);
    h += `<mark class="mark ${m.art}" data-i="${i}" title="${esc(m.titel || "")}">`
       + esc(text.slice(m.start, m.end)) + "</mark>";
    pos = m.end;
  });
  return h + roh(pos, text.length);
}

function wertChips(r, mitStatus) {
  const felder = [
    ["Vergleich", r.comparison], ["Typ", r.effect_type],
    ["Effekt", zahl(r.effect)], ["SE", zahl(r.se)],
    ["KI", r.ci_low !== null && r.ci_low !== undefined && r.ci_low !== ""
      ? zahl(r.ci_low) + " bis " + zahl(r.ci_high)
        + (r.ci_level && r.ci_level !== 0.95 ? " (" + Math.round(r.ci_level * 100) + " %)" : "") : ""],
    ["n", zahl(r.n)], ["Ereignisse", (r.events !== null && r.events !== undefined && r.events !== "")
      ? zahl(r.events) + (r.events_control !== null && r.events_control !== undefined
          && r.events_control !== "" ? " vs. " + zahl(r.events_control) : "") : ""],
    ["Arme", (r.n_treatment !== null && r.n_treatment !== undefined && r.n_treatment !== "")
      ? zahl(r.n_treatment) + " vs. " + zahl(r.n_control) : ""],
    ["Rohwert", r.raw_value], ["Einheit", r.raw_unit], ["Richtung", r.direction]].filter(x => x[1] !== "" && x[1] !== null && x[1] !== undefined);
  let h = `<div class="wert">`;
  if (mitStatus) {
    if (r.status === "belegt") h += `<span class="art">Zitat belegt</span>`;
    else if (r.status === "zitat_fehlt") h += `<span class="bad">Zitat nicht im Text</span>`;
    else if (r.status === "abgelehnt") h += `<span class="bad">abgelehnt: ${esc(r.rejection_reason || "")}</span>`;
    else if (r.status === "roh") h += `<span class="art">Vorschlag, ungeprüft</span>`;
    if (r.disputed) h += `<span class="bad">strittig</span>`;
    if (r.pass) h += `<span>Pass ${esc(r.pass)}</span>`;
  }
  h += felder.map(([k, v]) => `<span>${esc(k)}: ${esc(String(v))}</span>`).join("");
  return h + `</div>`;
}

function baueRechts(d, studie) {
  const ak = d.aktuell || {};
  const lauf = d.lauf || {};
  const z = laufZustand(d);
  const now = Date.now();
  /* Jetzt */
  let h = `<div class="gross">${esc(d.phase || lauf.schritt || "Lauf")}</div>`;
  h += `<div class="hinweis">${esc(d.schritt || lauf.schritt || "")}</div>`;
  const call = ak.call;
  if (z === "wartet" && lauf.review_url)
    h += `<div class="hinweis">Prüfung offen: <a href="${esc(lauf.review_url)}" target="_blank" rel="noopener">${esc(lauf.review_url)}</a></div>`;
  if (call) {
    if (call.status === "laeuft") {
      h += `<div class="hinweis"><span class="ring"></span> Modell liest (Pass ${esc(call.pass)}) seit ${esc(call.begonnen)} …</div>`;
    } else if (call.status === "fertig") {
      h += `<div class="hinweis ok">Pass ${esc(call.pass)}: ${(call.zeilen || []).length} Zeile(n) in der Antwort
        ${call.dauer_ms !== null && call.dauer_ms !== undefined ? "· " + (call.dauer_ms / 1000).toFixed(1).replace(".", ",") + " s" : ""}</div>`;
    } else if (call.fehler) {
      h += `<div class="hinweis fehler">Pass ${esc(call.pass)}: ${esc(call.fehler)}</div>`;
    }
  }
  if (ak.pmcid) {
    h += `<div class="hinweis">Offene Studie: <b>${esc(ak.pmcid)}</b>
      ${ak.status ? "· " + esc({vorbereitet: "wird vorbereitet", wartet_auf_modell: "wartet auf Modell",
        antwort_da: "Antwort da", antwort_fehlt: "keine gültige Antwort", gespeichert: "gespeichert",
        fehler: "Fehler"}[ak.status] || ak.status) : ""}</div>`;
  }
  const zaehler = d.zaehler || {};
  let gelesen = 0, gesamt = (d.studien || []).length;
  for (const s of (d.studien || []))
    if (["gelesen", "leer", "fehler"].includes(s.status)) gelesen++;
  h += `<div class="hinweis klein muted">Studien gelesen: ${gelesen} von ${gesamt}
    · Modellaufrufe: ${esc(zaehler.aufrufe || 0)} · Zeilen gespeichert: ${esc(zaehler.zeilen || 0)}
    ${d.modell || lauf.modell ? "· Modell: " + esc(d.modell || lauf.modell) : ""}
    ${d.modus ? "· Modus: " + esc(d.modus) : ""}</div>`;
  h += `<div class="hinweis klein muted" id="stand-zeit">Stand: ${esc(d.aktualisiert || "")}</div>`;
  setze("jetzt", `<h4>Jetzt</h4>${h}`);

  /* Auftrag */
  let a = `<div class="gross">${esc(d.thema || "(ohne Forschungsfrage)")}</div>`;
  const pico = d.pico || {};
  const namen = {population: "Population", intervention: "Intervention",
                 comparison: "Comparison", outcome: "Outcome"};
  const teile = Object.keys(namen).filter(k => pico[k])
    .map(k => `<span>${esc(namen[k])}: ${esc(pico[k])}</span>`).join("");
  if (teile) a += `<div class="wert">${teile}</div>`;
  const letzte = (studie.aufrufe || []).slice(-1)[0]
    || ((ak.pmcid === studie.pmcid) ? call : null);
  if (letzte && letzte.auftrag) {
    const au = letzte.auftrag;
    a += `<details data-key="auftrag-${esc(studie.pmcid)}-${esc(letzte.nr || "")}" ${S.offen["auftrag-" + studie.pmcid] ? "open" : ""}>
      <summary>Auftrag an das Modell (Pass ${esc(letzte.pass)}): Systemanweisung ${esc(au.system_zeichen)} Zeichen, Eingabe ${esc(au.user_zeichen)} Zeichen</summary>
      <pre class="auszug">${esc(au.system)}</pre>
      <pre class="auszug">${esc(au.user)}</pre></details>`;
  } else {
    a += `<div class="hinweis">Noch kein Auftrag an das Modell für diese Studie.</div>`;
  }
  setze("auftrag", `<h4>Forschungsfrage &amp; PICO</h4>${a}`);

  /* Lesung (Modellantworten) */
  const aufrufe = (studie.aufrufe || []).slice().reverse();
  let l = "";
  if (!aufrufe.length) {
    l = `<div class="hinweis">Noch keine Lesung für ${esc(studie.pmcid)}.</div>`;
  }
  for (const c of aufrufe) {
    const st = c.status === "laeuft" ? `<span class="ring"></span> liest`
      : (c.status === "fehler" ? `<span class="badge fehler">Fehler</span>`
         : `<span class="badge roh">${(c.zeilen || []).length} Zeile(n)</span>`);
    l += `<div class="aufruf"><div class="kopf">
      <b>Pass ${esc(c.pass)}</b> <span class="muted klein">${esc(c.begonnen || "")}</span>
      ${c.dauer_ms !== null && c.dauer_ms !== undefined
        ? `<span class="muted klein">${(c.dauer_ms / 1000).toFixed(1).replace(".", ",")} s</span>` : ""}
      ${st}</div>`;
    if (c.fehler) l += `<div class="hinweis fehler">${esc(c.fehler)}</div>`;
    if (c.status === "fertig" && !(c.zeilen || []).length) {
      l += `<div class="hinweis">${c.antwort
        ? "Antwort des Modells (0 Zeilen):"
        : "Das Modell lieferte 0 Zeilen und keine Antwort."}</div>`;
      if (c.antwort) l += `<pre class="auszug">${esc(c.antwort)}</pre>`;
    }
    for (const r of (c.zeilen || [])) {
      l += `<div class="zeile-titel">${esc(r.outcome || "(ohne Outcome)")}</div>`;
      l += wertChips(r, false);
      if (r.quote) l += `<div class="zitat roh">${esc(r.quote)}</div>`;
    }
    if (c.status === "laeuft" && !(c.zeilen || []).length)
      l += `<div class="hinweis"><span class="ring"></span> Das Modell antwortet noch …</div>`;
    l += `</div>`;
  }
  setze("lesung", `<h4>Lesung des Modells (Rohantwort)</h4>${l}`);

  /* Geprüfte Zeilen */
  const g = (studie.gespeichert || []).slice().reverse();
  let p = "";
  if (!g.length) {
    p = `<div class="hinweis">${studie.status === "offen"
      ? "Die gespeicherten Zeilen erscheinen, sobald beide Lesungen fertig und die Zitate geprüft sind."
      : "Keine gespeicherten Zeilen."}</div>`;
  }
  for (const r of g) {
    p += `<div class="aufruf"><div class="zeile-titel">${esc(r.outcome || "(ohne Outcome)")}</div>`;
    p += wertChips(r, true);
    if (r.quote) p += `<div class="zitat ${r.status === "belegt" ? "" : "warn"}">${esc(r.quote)}</div>`;
    p += `</div>`;
  }
  setze("geprueft", `<h4>Geprüfte Zeilen (${g.length})</h4>${p}`);

  /* Protokoll */
  const ev = (d.ereignisse || []).slice(-16).reverse();
  let e = ev.length ? ev.map(x => `<div class="ereignis ${esc(x.art || "")}">
      <span class="z">${esc(x.zeit || "")}</span><span class="t">${esc(x.text || "")}</span></div>`).join("")
    : `<div class="hinweis">Noch keine Ereignisse.</div>`;
  setze("ereignisse", `<h4>Protokoll</h4>${e}`);
}

function zeichne() {
  const d = S.stand;
  if (!d) return;
  const z = laufZustand(d);
  const liste = d.studien || [];
  const pmcid = waehleStudie(d);
  const studie = liste.find(s => s.pmcid === pmcid) || null;
  const ak = d.aktuell || {};

  $("dot").className = "dot " + (["laeuft", "wartet", "fertig", "fehler",
    "abgebrochen"].includes(z) ? z : "");
  $("zustand").textContent = ZUSTAND[z] || z;
  $("phase").textContent = d.phase || ((d.lauf || {}).schritt || "");
  $("phase").className = "pill " + (z === "laeuft" ? "tut" : (z === "fertig" ? "fertig" : ""));
  $("kopf-studie").textContent = ak.pmcid
    ? "· offen: " + ak.pmcid + (ak.titel ? " – " + ak.titel : "")
    : (d.schritt || "");
  $("schritt").textContent = d.schritt || (d.lauf || {}).schritt || "";
  $("fehler").textContent = S.fehler || "";

  /* Fortschritt */
  const lesend = (d.phase || "") === "Zahlen auslesen"
    || (d.phase || "") === "Gate und Validierung"
    || (d.phase || "") === "Pooling und Manuskript"
    || (d.phase || "") === "Review" || (d.phase || "") === "abgeschlossen";
  let fertig = 0;
  for (const s of liste) {
    if (lesend && ["gelesen", "leer", "fehler"].includes(s.status)) fertig++;
    if (!lesend && ["geladen", "fehler"].includes(s.status)) fertig++;
  }
  const anteil = liste.length ? Math.round(fertig / liste.length * 100) : 0;
  $("fuell").style.width = anteil + "%";
  $("fortschritt").textContent = liste.length
    ? (lesend ? fertig + " von " + liste.length + " Studien gelesen"
              : fertig + " von " + liste.length + " Volltexten geladen")
    : "";

  /* Studienliste */
  let links = "";
  if (S.auswahl) links += `<div class="hinweis"><button class="btn" data-folgen="1">Der aktuellen Studie folgen</button></div>`;
  links += liste.map(s => studienKarte(s, ak.pmcid)).join("");
  if (!liste.length) links += `<div class="leer">Noch keine Studien in diesem Schritt. Die Suche und das Screening laufen.</div>`;
  setze("studien", links);

  baueRechts(d, studie || {pmcid: pmcid || "", aufrufe: [], gespeichert: []});

  /* Volltext */
  if (!studie) {
    setze("volltext", `<div class="leer">Keine Studie ausgewählt.</div>`);
    $("voll-titel").textContent = "Volltext";
    $("voll-meta").textContent = "";
    S.textSchluessel = "";
    return;
  }
  $("voll-titel").textContent = studie.pmcid + (studie.titel ? " – " + studie.titel : "");
  const textId = studie.text_id || "";
  const zwischen = S.texte[studie.pmcid];
  if (!zwischen || (zwischen.text_id || "") !== textId || S.geladen[studie.pmcid] !== textId) {
    if (!S.laedt[studie.pmcid]) ladeText(studie.pmcid, textId);
    if (!zwischen || !zwischen.text) {
      setze("volltext", `<div class="leer"><span class="ring"></span> Volltext wird geladen …</div>`);
      $("voll-meta").textContent = "";
      S.textSchluessel = "";
      return;
    }
  }
  const text = (S.texte[studie.pmcid] || {}).text || "";
  if (!text) {
    setze("volltext", `<div class="leer">Für diese Studie liegt noch kein Volltext vor.</div>`);
    $("voll-meta").textContent = studie.grund || "";
    S.textSchluessel = "";
    return;
  }
  const marken = markenAus(text, studie);
  const fS = Number(studie.lese_start), fE = Number(studie.lese_ende);
  const fenster = (Number.isFinite(fS) && Number.isFinite(fE)
    && fS >= 0 && fE > fS && fE <= text.length)
    ? {start: fS, ende: fE} : null;
  const meta = `${text.length} Zeichen` + (fenster
    ? ` · Lesefenster Zeichen ${fenster.start}–${fenster.ende} (${studie.lesezeichen || fenster.ende - fenster.start} Zeichen)`
    : (studie.lesezeichen ? ` · Lesefenster ${studie.lesezeichen} Zeichen` : ""))
    + (studie.leseherkunft ? ` · ${studie.leseherkunft}` : "")
    + (studie.zeichen ? ` · Volltext ${studie.zeichen} Zeichen` : "")
    + (fenster && (fenster.start > 0 || fenster.ende < text.length)
      ? " · ausgegraut: nicht gelesen" : "");
  $("voll-meta").textContent = meta;
  $("mark-anzahl").textContent = marken.length
    ? marken.length + (marken.length === 1 ? " Markierung" : " Markierungen") : "keine Markierung";
  const sehr = studie.pmcid + "|" + textId + "|"
    + (fenster ? fenster.start + "-" + fenster.ende : "") + "|"
    + marken.map(m => m.start + ":" + m.end + ":" + m.art).join(",");
  if (S.textSchluessel !== sehr) {
    const box = $("volltext");
    const alterScroll = box.scrollTop;
    const studieNeu = S.textSchluessel.split("|")[0] !== studie.pmcid;
    box.innerHTML = markiere(text, marken, fenster);
    S.textSchluessel = sehr;
    S.markIndex = 0;
    if (studieNeu) springeMarke(0);
    else box.scrollTop = alterScroll;
  }
  $("mark-prev").disabled = !marken.length;
  $("mark-next").disabled = !marken.length;
}

function springeMarke(index) {
  const alle = [...document.querySelectorAll("#volltext mark.mark")];
  if (!alle.length) return;
  const i = ((index % alle.length) + alle.length) % alle.length;
  S.markIndex = i;
  alle.forEach((m, j) => m.classList.toggle("aktiv", j === i));
  alle[i].scrollIntoView({block: "center", behavior: "smooth"});
}

async function ladeText(pmcid, textId) {
  S.laedt[pmcid] = true;
  try {
    const r = await fetch(`/api/projekte/${encodeURIComponent(KENNUNG)}/agent/text?pmcid=${encodeURIComponent(pmcid)}`, {cache: "no-store"});
    if (r.ok) {
      const d = await r.json();
      S.texte[pmcid] = {text: d.text || "", text_id: d.text_id || "", zeichen: d.zeichen || 0};
      S.geladen[pmcid] = textId || "";
    }
  } catch (e) { /* naechster Poll versucht es erneut */ }
  S.laedt[pmcid] = false;
  zeichne();
}

async function hole() {
  try {
    const r = await fetch(`/api/projekte/${encodeURIComponent(KENNUNG)}/agent`, {cache: "no-store"});
    if (!r.ok) throw new Error("HTTP " + r.status);
    S.stand = await r.json();
    S.fehler = "";
    zeichne();
  } catch (e) {
    S.fehler = "Kein Live-Stand: " + e.message;
    if ($("fehler")) $("fehler").textContent = S.fehler;
  }
  setTimeout(hole, 1000);
}

function tick() {
  const d = S.stand;
  if (!d) return;
  const lauf = d.lauf || {};
  const z = laufZustand(d);
  // Auch bei "wartet" steht die Uhr: Laufzeit endet mit der letzten
  // Aktualisierung des Live-Bildes, nicht erst mit dem Review.
  const ende = ["wartet", "fertig", "fehler", "abgebrochen"].includes(z);
  $("dauer").textContent = "Laufzeit " + (dauer(lauf.gestartet || d.gestartet,
    ende ? (lauf.beendet || d.aktualisiert) : null) || "–");
}

document.addEventListener("toggle", (ev) => {
  const el = ev.target;
  if (el && el.tagName === "DETAILS" && el.dataset.key)
    S.offen[el.dataset.key.split("-").slice(0, 2).join("-")] = el.open;
}, true);

$("studien").addEventListener("click", (ev) => {
  if (ev.target.closest("[data-folgen]")) { S.auswahl = null; zeichne(); return; }
  const karte = ev.target.closest("[data-pmcid]");
  if (!karte) return;
  S.auswahl = karte.dataset.pmcid;
  zeichne();
});
$("mark-next").onclick = () => springeMarke(S.markIndex + 1);
$("mark-prev").onclick = () => springeMarke(S.markIndex - 1);

hole();
setInterval(tick, 1000);
"""

HTML = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent-Fenster</title>
<style>__CSS__</style></head>
<body data-kennung="__KENNUNG__">
<header class="leiste">
  <div class="zeile">
    <span class="dot" id="dot"></span>
    <b class="zustand" id="zustand">Lade …</b>
    <span class="pill" id="phase"></span>
    <span class="muted klein" id="kopf-studie"></span>
    <span class="grow"></span>
    <span class="muted klein" id="dauer"></span>
  </div>
  <div class="balken"><div class="fuell" id="fuell"></div></div>
  <div class="zeile klein">
    <span class="muted" id="schritt"></span>
    <span class="grow"></span>
    <span class="ok" id="fortschritt"></span>
    <span class="fehler" id="fehler"></span>
  </div>
</header>
<main class="raster">
  <aside class="links"><h3>Studien</h3><div id="studien"></div></aside>
  <section class="mitte">
    <div class="leiste2">
      <b id="voll-titel">Volltext</b>
      <span class="muted klein" id="voll-meta"></span>
      <span class="grow"></span>
      <button class="btn" id="mark-prev" title="vorherige Markierung">&#9664;</button>
      <button class="btn" id="mark-next" title="nächste Markierung">&#9654;</button>
      <span class="muted klein" id="mark-anzahl"></span>
    </div>
    <div class="volltext" id="volltext"><div class="leer">Lade …</div></div>
  </section>
  <aside class="rechts">
    <div class="karte" id="jetzt"></div>
    <div class="karte" id="auftrag"></div>
    <div class="karte" id="lesung"></div>
    <div class="karte" id="geprueft"></div>
    <div class="karte" id="ereignisse"></div>
  </aside>
</main>
<script>__JS__</script>
</body></html>
"""


def seite(kennung: str = "") -> str:
    """Das Agent-Fenster als fertige HTML-Seite (CSS/JS eingebettet)."""
    return (HTML.replace("__CSS__", CSS)
            .replace("__KENNUNG__", escape(str(kennung or ""), quote=True))
            .replace("__JS__", JS))


__all__ = ["seite", "CSS", "JS"]
