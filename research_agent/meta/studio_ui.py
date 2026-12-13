"""Web-Oberflaeche des Meta-Analysis Studio (nur `127.0.0.1`).

Drei Ansichten, eine Seite, kein CDN und kein Fremd-JavaScript:

* **Projekte** - anlegen, oeffnen, vorhandene Lauf-Ordner aus
  `data/meta_nachbau/` uebernehmen.
* **Projekt & Pipeline** - Forschungsthese, PICO, `max_studien`,
  Betriebsmodus, die fuenf Schritt-Toggles, Uploads (Drag & Drop) und die
  Laufsteuerung mit Live-Status. Bei `awaiting_human_review` erscheint die
  bestehende Drei-Spalten-Workbench (`review_ui`) direkt in der Seite.
* **API & Modelle** - HRZ/GWDG und eine eigene OpenAI-kompatible API,
  Modelle aus `/models` (mit Fallback-Liste) und ein Verbindungstest mit
  Modellname und Latenz.

Alle Zugangsdaten liegen lokal in `data/.studio_secrets.json` (gitignored).
Die Oberflaeche bekommt nur maskierte Schluessel; `projekt.json` sieht nie
einen Schluessel.

Start: `python -m research_agent.meta studio --port 8765`
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, Optional
from urllib.parse import parse_qs

from . import projects
from .review_upload import zerlege_multipart

MAX_RUMPF = 64 * 1024 * 1024

CSS = """
:root { --bg:#0e1319; --panel:#151d25; --card:#1a232c; --line:#2a3641;
        --ink:#e8eef4; --muted:#93a3b3; --accent:#2f9e6b; --accent2:#3b82f6;
        --warn:#e0a72a; --bad:#d9534f; }
* { box-sizing:border-box; }
html, body { margin:0; height:100%; }
body { font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
       background:var(--bg); color:var(--ink); font-size:14px; }
a { color:#8fc7ff; }
header.top { position:sticky; top:0; z-index:20; display:flex; gap:1rem;
  align-items:center; flex-wrap:wrap; padding:.6rem 1rem;
  background:var(--panel); border-bottom:1px solid var(--line); }
.brand { font-weight:600; letter-spacing:.2px; }
.brand span { color:var(--accent); }
nav { display:flex; gap:.35rem; margin-left:auto; }
nav button { font:inherit; border-radius:7px; border:1px solid var(--line);
  background:var(--card); color:var(--muted); padding:.35rem .7rem;
  cursor:pointer; }
nav button.aktiv { background:var(--accent2); border-color:var(--accent2);
  color:#04121f; font-weight:600; }
main { padding:1rem; max-width:1180px; margin:0 auto; }
h2 { font-size:1rem; margin:0 0 .7rem; }
h3 { font-size:.82rem; text-transform:uppercase; letter-spacing:.6px;
  color:var(--muted); margin:1.2rem 0 .5rem; }
.card { background:var(--panel); border:1px solid var(--line);
  border-radius:10px; padding:.9rem 1rem; margin-bottom:1rem; }
.grid { display:grid; gap:.7rem; grid-template-columns:1fr 1fr; }
.grid.drei { grid-template-columns:1fr 1fr 1fr; }
label { display:block; font-size:.74rem; color:var(--muted);
  margin-bottom:.2rem; }
input[type=text], input[type=password], input[type=number], textarea, select {
  font:inherit; width:100%; background:#0d141a; color:var(--ink);
  border:1px solid var(--line); border-radius:6px; padding:.4rem .5rem; }
textarea { min-height:4.5rem; resize:vertical; }
.btn { font:inherit; border-radius:7px; border:1px solid var(--line);
  background:#202a33; color:var(--ink); padding:.42rem .8rem;
  cursor:pointer; }
.btn:hover { border-color:#41525f; }
.btn.primary { background:var(--accent); border-color:var(--accent);
  color:#04220f; font-weight:600; }
.btn.blau { background:#1d3550; border-color:#2f5280; }
.btn:disabled { opacity:.45; cursor:not-allowed; }
.reihe { display:flex; gap:.5rem; flex-wrap:wrap; align-items:center; }
.muted { color:var(--muted); }
.klein { font-size:.76rem; }
.projekt-liste { list-style:none; margin:0; padding:0; }
.projekt-liste li { border:1px solid var(--line); border-radius:8px;
  padding:.6rem .7rem; margin-bottom:.5rem; background:var(--card);
  display:flex; gap:.6rem; align-items:center; flex-wrap:wrap; }
.projekt-liste .name { font-weight:600; }
.projekt-liste .grow { flex:1; min-width:12rem; }
.badge { font-size:.7rem; padding:.08rem .4rem; border-radius:999px;
  border:1px solid var(--line); color:var(--muted); }
.badge.laeuft { color:#f5dfa5; border-color:#8a6b22; }
.badge.wartet { color:#cfe0ff; border-color:#33507f; }
.badge.fertig { color:#bfe9d1; border-color:#2f6b4c; }
.badge.fehler { color:#f2c2c1; border-color:#7a3230; }
.toggle { display:flex; gap:.55rem; align-items:flex-start; padding:.4rem 0;
  border-bottom:1px solid var(--line); }
.toggle:last-child { border-bottom:none; }
.toggle input { margin-top:.2rem; }
.toggle .titel { font-size:.85rem; }
.toggle .hilfe { font-size:.74rem; color:var(--muted); }
.drop { border:2px dashed var(--line); border-radius:10px; padding:1.1rem;
  text-align:center; color:var(--muted); cursor:pointer; }
.drop.aktiv { border-color:var(--accent2); color:var(--ink); }
.dateien { list-style:none; margin:.5rem 0 0; padding:0; font-size:.78rem; }
.dateien li { padding:.2rem 0; border-bottom:1px solid var(--line); }
.logs { background:#0a1016; border:1px solid var(--line); border-radius:8px;
  padding:.55rem .65rem; font-family:ui-monospace,Consolas,monospace;
  font-size:.74rem; line-height:1.45; max-height:16rem; overflow:auto;
  white-space:pre-wrap; margin:.4rem 0 0; }
.iframe-box { margin-top:.6rem; border:1px solid var(--line);
  border-radius:8px; overflow:hidden; background:#0a1016; }
.iframe-box iframe { width:100%; height:min(78vh, 900px); border:0;
  display:block; }
.hinweis { font-size:.76rem; color:var(--muted); margin:.35rem 0; }
.ok { color:#9fd9b8; } .fehler { color:#f2c2c1; } .warnung { color:#f3dca0; }
pre.bericht { background:#0a1016; border:1px solid var(--line);
  border-radius:8px; padding:.7rem .8rem; font-size:.78rem;
  white-space:pre-wrap; max-height:70vh; overflow:auto; }
@media (max-width: 820px) {
  .grid, .grid.drei { grid-template-columns:1fr; }
}
"""

JS = r"""
const S = {projekte: [], projekt: null, status: null, config: null,
           meta: null, ansicht: "projekte", timer: null, modelle: []};

const $ = (id) => document.getElementById(id);
const esc = (t) => String(t === null || t === undefined ? "" : t)
  .replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;")
  .replace(/"/g,"&quot;");

async function api(pfad, optionen) {
  const antwort = await fetch(pfad, optionen || {});
  let daten = {};
  try { daten = await antwort.json(); } catch (e) { daten = {}; }
  if (!antwort.ok) throw new Error(daten.fehler || ("HTTP " + antwort.status));
  return daten;
}

function nav(aktiv) {
  S.ansicht = aktiv;
  document.querySelectorAll("nav button").forEach(b =>
    b.classList.toggle("aktiv", b.dataset.ziel === aktiv));
}

/* --------------------------------------------------------------- Projekte */
function projektKarte(p) {
  return `<li><div class="grow">
      <div class="name">${esc(p.name)}</div>
      <div class="klein muted">${esc(p.beschreibung || "ohne Beschreibung")}
        · ${esc(p.modus)} · max. ${esc(p.max_studien)} Studien · ${esc(p.slug)}</div>
    </div>
    <button class="btn blau" data-oeffnen="${esc(p.slug)}">Oeffnen</button></li>`;
}

async function zeigeProjekte() {
  nav("projekte");
  const daten = await api("/api/projekte");
  S.projekte = daten.projekte || [];
  let laeufe = [];
  try { laeufe = (await api("/api/laeufe")).laeufe || []; } catch (e) { laeufe = []; }
  $("inhalt").innerHTML = `
    <div class="card">
      <h2>Neues Projekt</h2>
      <div class="grid">
        <div><label>Name</label><input type="text" id="neu-name"
          placeholder="z. B. Ondansetron gegen PONV"></div>
        <div><label>Kurzbeschreibung</label><input type="text" id="neu-text"
          placeholder="Was soll gepoolt werden?"></div>
        <div><label>Basisordner (leer = data/projekte)</label>
          <input type="text" id="neu-basis" placeholder="data/projekte"></div>
        <div style="display:flex;align-items:flex-end">
          <button class="btn primary" id="btn-neu">Projekt anlegen</button></div>
      </div>
      <div class="hinweis">Ein Projekt bekommt einen eigenen Ordner mit
        <code>projekt.json</code>, <code>uploads/</code>,
        <code>volltexte/</code> und <code>berichte/</code>.</div>
    </div>
    <div class="card">
      <h2>Projekte (${S.projekte.length})</h2>
      ${S.projekte.length ? `<ul class="projekt-liste" id="liste">${
          S.projekte.map(projektKarte).join("")}</ul>`
        : `<p class="muted">Noch kein Projekt angelegt.</p>`}
    </div>
    <div class="card">
      <h2>Vorhandene Lauf-Ordner (${laeufe.length})</h2>
      <div class="hinweis">Gefunden in <code>data/meta_nachbau/</code> und in
        Projektordnern. Ein Lauf-Ordner enthaelt <code>lauf.db</code> oder
        <code>berichte/review.json</code>.</div>
      ${laeufe.length ? `<ul class="projekt-liste">${laeufe.map(l => `<li>
          <div class="grow"><div class="name">${esc(l.name)}</div>
          <div class="klein muted">${esc(l.quelle)} · Status ${esc(l.status)}
          · ${esc(l.zeilen)} Zeilen · ${esc(l.geaendert || "")}</div></div>
          <span class="badge">${esc(l.status)}</span></li>`).join("")}</ul>`
        : `<p class="muted">Keine Lauf-Ordner gefunden.</p>`}
    </div>`;
  $("btn-neu").onclick = async () => {
    try {
      const projekt = await api("/api/projekte", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({name: $("neu-name").value,
                              beschreibung: $("neu-text").value,
                              basis: $("neu-basis").value})});
      await oeffneProjekt(projekt.slug);
    } catch (fehler) { alert(fehler.message); }
  };
  document.querySelectorAll("[data-oeffnen]").forEach(b =>
    b.onclick = () => oeffneProjekt(b.dataset.oeffnen));
}

/* --------------------------------------------------------- Projektansicht */
function schrittHtml(schluessel, meta, wert) {
  return `<div class="toggle">
    <input type="checkbox" data-schritt="${esc(schluessel)}" ${wert ? "checked" : ""}>
    <div><div class="titel">${esc(meta.titel)}</div>
      <div class="hilfe">${esc(meta.hilfe)}</div></div></div>`;
}

function statusKlasse(z) {
  return ["laeuft","wartet","fertig","fehler","abgebrochen","leerlauf"]
    .includes(z) ? z : "";
}

function statusHtml(s) {
  if (!s) return `<p class="muted">Noch kein Lauf.</p>`;
  const k = statusKlasse(s.zustand);
  let h = `<div class="reihe"><span class="badge ${k}">${esc(s.zustand)}</span>
    <span class="klein muted">Lauf ${esc(s.lauf_id || "–")} · Modus
    ${esc(s.modus || "–")}</span></div>`;
  h += `<div class="hinweis">Schritt: <b>${esc(s.schritt || "–")}</b>
    · gelesene Studien: <b>${esc(s.studien || 0)}</b></div>`;
  if (s.konfiguration && s.konfiguration.modell)
    h += `<div class="hinweis">Modell: ${esc(s.konfiguration.modell)}
      (${esc(s.konfiguration.provider || "")})</div>`;
  if (s.fehler) h += `<div class="fehler">${esc(s.fehler)}</div>`;
  if (s.review_url) {
    h += `<div class="hinweis ok">Review-Workbench offen:
      <a href="${esc(s.review_url)}" target="_blank" rel="noopener">${esc(s.review_url)}</a></div>
      <div class="iframe-box"><iframe src="${esc(s.review_url)}"
        title="Review-Workbench"></iframe></div>`;
  }
  const e = s.ergebnis || {};
  if (e.gepoolt !== undefined || e.status) {
    h += `<div class="hinweis">Ergebnis: k = ${esc(e.gepoolt ?? "–")},
      g = ${esc(e.g === null || e.g === undefined ? "–" : Number(e.g).toFixed(3))},
      Blocker = ${esc(e.blocker ?? "–")}</div>`;
  }
  h += `<pre class="logs">${esc((s.logs || []).join("\n") || "keine Ausgabe")}</pre>`;
  return h;
}

async function aktualisiereStatus(slug) {
  try {
    const status = await api(`/api/projekte/${encodeURIComponent(slug)}/status`);
    S.status = status;
    if ($("status")) $("status").innerHTML = statusHtml(status);
    if ($("btn-start"))
      $("btn-start").disabled = !!(status.laeuft || status.zustand === "wartet");
    if (status.zustand === "fertig" || status.zustand === "fehler") {
      clearInterval(S.timer); S.timer = null;
      if (status.zustand === "fertig") ladeBerichte(slug);
    }
  } catch (fehler) { /* Polling darf die Seite nicht leeren */ }
}

async function ladeBerichte(slug) {
  try {
    const daten = await api(`/api/projekte/${encodeURIComponent(slug)}/bericht`);
    if (!$("berichte-liste")) return;
    $("berichte-liste").innerHTML = (daten.dateien || []).length
      ? (daten.dateien || []).map(d => `<li><a href="#" data-bericht="${esc(d.pfad)}">
          ${esc(d.name)}</a> <span class="muted klein">${esc(d.bytes)} B</span></li>`).join("")
      : `<li class="muted">Noch keine Berichte.</li>`;
    document.querySelectorAll("[data-bericht]").forEach(a => a.onclick = async (ev) => {
      ev.preventDefault();
      try {
        const text = await api(`/api/projekte/${encodeURIComponent(slug)}/bericht?pfad=${
          encodeURIComponent(a.dataset.bericht)}`);
        $("bericht-vorschau").innerHTML = `<pre class="bericht">${esc(text.inhalt || "")}</pre>`;
      } catch (fehler) { $("bericht-vorschau").innerHTML =
        `<div class="fehler">${esc(fehler.message)}</div>`; }
    });
  } catch (fehler) { /* egal */ }
}

async function zeigeProjekt(slug) {
  nav("pipeline");
  const d = await api(`/api/projekte/${encodeURIComponent(slug)}`);
  S.projekt = d.projekt; S.meta = d.meta;
  const p = d.projekt;
  const s = p.schritte || {};
  const meta = d.meta;
  $("inhalt").innerHTML = `
    <div class="card">
      <h2>${esc(p.name)} <span class="badge">${esc(p.slug)}</span></h2>
      <label>Forschungsthese / Forschungsfrage</label>
      <textarea id="these">${esc(p.these || "")}</textarea>
      <div class="grid" style="margin-top:.6rem">
        <div><label>Population</label><input type="text" id="p-population" value="${esc(p.pico.population)}"></div>
        <div><label>Intervention</label><input type="text" id="p-intervention" value="${esc(p.pico.intervention)}"></div>
        <div><label>Comparison</label><input type="text" id="p-comparison" value="${esc(p.pico.comparison)}"></div>
        <div><label>Outcome</label><input type="text" id="p-outcome" value="${esc(p.pico.outcome)}"></div>
        <div><label>max. Studien</label><input type="number" id="max-studien" min="1" max="50" value="${esc(p.max_studien)}"></div>
        <div><label>Betriebsmodus</label><select id="modus">${
          meta.modi.map(m => `<option value="${esc(m)}" ${m === p.modus ? "selected" : ""}>${esc(m)} - ${esc(meta.modus_texte[m] || "")}</option>`).join("")}</select></div>
      </div>
      <h3>Pipeline-Schritte</h3>
      ${meta.schritte.map(e => schrittHtml(e[0], {titel: e[1], hilfe: e[2]}, s[e[0]])).join("")}
      <div class="reihe" style="margin-top:.8rem">
        <button class="btn primary" id="btn-speichern">Konfiguration speichern</button>
        <span class="hinweis" id="speicher-hinweis"></span>
      </div>
    </div>

    <div class="card">
      <h2>Eigene Studien (uploads/)</h2>
      <div class="drop" id="drop">Dateien hierher ziehen oder klicken
        (.pdf, .xml, .md, .txt)</div>
      <input type="file" id="datei" multiple accept=".pdf,.xml,.md,.markdown,.txt,.jats" style="display:none">
      <ul class="dateien" id="dateien"></ul>
    </div>

    <div class="card">
      <h2>Lauf</h2>
      <div class="reihe">
        <button class="btn primary" id="btn-start">Lauf starten</button>
        <span class="hinweis">Der Lauf laeuft im Hintergrund; diese Seite
          pollt den Status und zeigt bei der Pause die Review-Workbench.</span>
      </div>
      <div id="status"></div>
    </div>

    <div class="card">
      <h2>Berichte des letzten Laufs</h2>
      <ul class="dateien" id="berichte-liste"></ul>
      <div id="bericht-vorschau"></div>
    </div>`;

  const dateienHtml = (liste) => (liste || []).length
    ? liste.map(d => `<li>${esc(d.name)} <span class="muted klein">${esc(d.bytes)} B</span></li>`).join("")
    : `<li class="muted">Noch keine Datei.</li>`;
  $("dateien").innerHTML = dateienHtml(d.uploads);

  $("btn-speichern").onclick = async () => {
    const schritte = {};
    document.querySelectorAll("[data-schritt]").forEach(c =>
      schritte[c.dataset.schritt] = c.checked);
    try {
      await api(`/api/projekte/${encodeURIComponent(slug)}/konfiguration`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          these: $("these").value, max_studien: $("max-studien").value,
          modus: $("modus").value, schritte,
          pico: {population: $("p-population").value,
                 intervention: $("p-intervention").value,
                 comparison: $("p-comparison").value,
                 outcome: $("p-outcome").value}})});
      $("speicher-hinweis").textContent = "Gespeichert.";
      setTimeout(() => { if ($("speicher-hinweis")) $("speicher-hinweis").textContent = ""; }, 2500);
    } catch (fehler) { $("speicher-hinweis").textContent = fehler.message; }
  };

  const drop = $("drop");
  drop.onclick = () => $("datei").click();
  drop.ondragover = (ev) => { ev.preventDefault(); drop.classList.add("aktiv"); };
  drop.ondragleave = () => drop.classList.remove("aktiv");
  drop.ondrop = (ev) => {
    ev.preventDefault(); drop.classList.remove("aktiv");
    hochladen(slug, ev.dataTransfer.files);
  };
  $("datei").onchange = () => hochladen(slug, $("datei").files);

  $("btn-start").onclick = async () => {
    try {
      await api(`/api/projekte/${encodeURIComponent(slug)}/start`, {method: "POST"});
      $("btn-start").disabled = true;
      startePolling(slug);
    } catch (fehler) { alert(fehler.message); }
  };

  await aktualisiereStatus(slug);
  $("status").innerHTML = statusHtml(S.status);
  await ladeBerichte(slug);
  if (S.status && S.status.laeuft) startePolling(slug);
}

async function hochladen(slug, dateien) {
  if (!dateien || !dateien.length) return;
  for (const datei of dateien) {
    const form = new FormData();
    form.append("datei", datei, datei.name);
    try {
      const antwort = await fetch(`/api/projekte/${encodeURIComponent(slug)}/upload`,
                                  {method: "POST", body: form});
      const daten = await antwort.json();
      if (!antwort.ok) throw new Error(daten.fehler || "Upload fehlgeschlagen");
    } catch (fehler) { alert(datei.name + ": " + fehler.message); }
  }
  await zeigeProjekt(slug);
}

function startePolling(slug) {
  if (S.timer) clearInterval(S.timer);
  S.timer = setInterval(() => aktualisiereStatus(slug), 1800);
}

/* ------------------------------------------------------------- API & Modelle */
function providerFelder(schluessel, daten, titel) {
  return `<div class="card"><h2>${esc(titel)}</h2>
    <div class="grid">
      <div><label>Name</label><input type="text" id="${schluessel}-name" value="${esc(daten.name || "")}"></div>
      <div><label>Base-URL</label><input type="text" id="${schluessel}-base" value="${esc(daten.base_url || "")}" placeholder="https://.../api"></div>
      <div><label>API-Key ${daten.key_gesetzt ? `<span class="ok">(gesetzt ${esc(daten.api_key)})</span>` : `<span class="warnung">(fehlt)</span>`}</label>
        <input type="password" id="${schluessel}-key" placeholder="leer = vorhandenen Schluessel behalten"></div>
      <div><label>Modell</label><input type="text" id="${schluessel}-modell" value="${esc(daten.modell || "")}" list="modell-liste"></div>
      ${schluessel === "eigene" ? `
      <div><label>Modell nur Extraktion (optional)</label><input type="text" id="eigene-mex" value="${esc(daten.modell_extraktion || "")}"></div>
      <div><label>Modell nur Komparatorpruefung (optional)</label><input type="text" id="eigene-mko" value="${esc(daten.modell_komparator || "")}"></div>` : ""}
    </div></div>`;
}

async function zeigeConfig() {
  nav("config");
  const daten = await api("/api/config");
  S.config = daten;
  $("inhalt").innerHTML = `
    <div class="card">
      <h2>Zugangsdaten (nur lokal)</h2>
      <div class="hinweis">Gespeichert in <code>${esc(daten.secrets_datei)}</code>
        (gitignored). Das Projekt-JSON enthaelt keinen Schluessel; die
        Oberflaeche sieht nur maskierte Werte.</div>
      <div class="reihe" style="margin-top:.5rem">
        <label style="margin:0">Aktiver Provider</label>
        <select id="aktiv" style="max-width:20rem">
          <option value="hrz" ${daten.aktiv === "hrz" ? "selected" : ""}>HRZ / GWDG</option>
          <option value="eigene" ${daten.aktiv === "eigene" ? "selected" : ""}>Eigene API (OpenAI-kompatibel)</option>
        </select>
        <span class="klein muted">${daten.env_key_hrz ? "HRZ-Schluessel aus Umgebung vorhanden" : ""}</span>
      </div>
    </div>
    ${providerFelder("hrz", daten.hrz, "Provider 1: HRZ / GWDG")}
    ${providerFelder("eigene", daten.eigene, "Provider 2: Eigene API")}
    <datalist id="modell-liste">${(daten.modelle_fallback || []).map(m =>
      `<option value="${esc(m)}"></option>`).join("")}</datalist>
    <div class="card">
      <h2>Pruefung</h2>
      <div class="reihe">
        <button class="btn primary" id="btn-config-speichern">Speichern</button>
        <button class="btn blau" id="btn-modelle">Modelle laden (/models)</button>
        <button class="btn" id="btn-test">Verbindung testen</button>
        <span class="hinweis" id="config-hinweis"></span>
      </div>
      <div id="modell-quelle" class="hinweis"></div>
    </div>`;

  $("btn-config-speichern").onclick = async () => {
    try {
      await api("/api/config", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({
          aktiv: $("aktiv").value,
          hrz: {name: $("hrz-name").value, base_url: $("hrz-base").value,
                api_key: $("hrz-key").value, modell: $("hrz-modell").value},
          eigene: {name: $("eigene-name").value, base_url: $("eigene-base").value,
                   api_key: $("eigene-key").value, modell: $("eigene-modell").value,
                   modell_extraktion: $("eigene-mex").value,
                   modell_komparator: $("eigene-mko").value}})});
      $("config-hinweis").textContent = "Gespeichert (Schluessel maskiert).";
      await zeigeConfig();
    } catch (fehler) { $("config-hinweis").textContent = fehler.message; }
  };
  $("btn-modelle").onclick = async () => {
    const aktiv = $("aktiv").value;
    try {
      const daten = await api(`/api/config/modelle?provider=${encodeURIComponent(aktiv)}`);
      S.modelle = daten.modelle || [];
      const liste = S.modelle.map(m => `<option value="${esc(m)}"></option>`).join("");
      $("modell-liste").innerHTML = liste;
      $("modell-quelle").innerHTML = `Quelle: <b>${esc(daten.quelle)}</b>
        ${daten.hinweis ? "· " + esc(daten.hinweis) : ""} ·
        ${S.modelle.length} Modelle`;
    } catch (fehler) { $("modell-quelle").textContent = fehler.message; }
  };
  $("btn-test").onclick = async () => {
    $("config-hinweis").textContent = "Teste ...";
    try {
      const ergebnis = await api("/api/config/test", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({provider: $("aktiv").value})});
      $("config-hinweis").innerHTML = ergebnis.ok
        ? `<span class="ok">OK</span> · Modell ${esc(ergebnis.modell)} ·
           ${esc(ergebnis.latenz_ms)} ms`
        : `<span class="fehler">Fehler: ${esc(ergebnis.fehler)}</span>`;
    } catch (fehler) {
      $("config-hinweis").innerHTML = `<span class="fehler">${esc(fehler.message)}</span>`;
    }
  };
}

/* ------------------------------------------------------------------ Start */
async function oeffneProjekt(slug) {
  if (S.timer) { clearInterval(S.timer); S.timer = null; }
  location.hash = "projekt/" + encodeURIComponent(slug);
  await zeigeProjekt(slug);
}

async function start() {
  const hash = decodeURIComponent((location.hash || "").slice(1));
  try {
    if (hash.startsWith("projekt/")) await zeigeProjekt(hash.slice(8));
    else if (hash === "config") await zeigeConfig();
    else await zeigeProjekte();
  } catch (fehler) {
    $("inhalt").innerHTML = `<div class="card fehler">${esc(fehler.message)}</div>`;
    await zeigeProjekte();
  }
}

document.querySelectorAll("nav button").forEach(b => b.onclick = () => {
  if (b.dataset.ziel === "projekte") { location.hash = ""; zeigeProjekte(); }
  if (b.dataset.ziel === "config") { location.hash = "config"; zeigeConfig(); }
  if (b.dataset.ziel === "pipeline") {
    if (S.projekt) { location.hash = "projekt/" + S.projekt.slug; zeigeProjekt(S.projekt.slug); }
    else zeigeProjekte();
  }
});
window.addEventListener("hashchange", start);
start();
"""

SEITE = """<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meta-Analysis Studio</title>
<style>__CSS__</style></head>
<body>
<header class="top">
  <div class="brand">Meta-Analysis <span>Studio</span></div>
  <nav>
    <button data-ziel="projekte" class="aktiv">Projekte</button>
    <button data-ziel="pipeline">Projekt &amp; Pipeline</button>
    <button data-ziel="config">API &amp; Modelle</button>
  </nav>
</header>
<main id="inhalt"><p class="muted">Lade Projektliste ...</p></main>
<script>__JS__</script>
</body></html>
"""


def seite() -> str:
    """Die eine Seite der Oberflaeche (CSS/JS eingebettet, kein CDN)."""
    return SEITE.replace("__CSS__", CSS).replace("__JS__", JS)


def _json_koerper(wert) -> str:
    return json.dumps(wert, ensure_ascii=False)


class _Studio:
    """Geteilter Zustand: Basisordner und Secrets-Pfad (fuer Tests)."""

    def __init__(self, basis=None, secrets_pfad=None,
                 log: Callable[[str], None] = print):
        self.basis = basis
        self.secrets_pfad = secrets_pfad
        self.log = log
        self.server: Optional[ThreadingHTTPServer] = None


def _handler_klasse(studio: _Studio):
    basis = studio.basis
    secrets_pfad = studio.secrets_pfad

    class Handler(BaseHTTPRequestHandler):
        server_version = "MetaStudio/1.0"

        def log_message(self, *args, **kwargs):
            return

        # ---------------------------------------------------------- Antworten
        def _sende(self, inhalt: str, status: int = 200,
                   art: str = "text/html; charset=utf-8",
                   kopf: Optional[Dict[str, str]] = None) -> None:
            daten = inhalt.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", art)
            self.send_header("Content-Length", str(len(daten)))
            for name, wert in (kopf or {}).items():
                self.send_header(name, wert)
            self.end_headers()
            self.wfile.write(daten)

        def _json(self, daten, status: int = 200) -> None:
            self._sende(json.dumps(daten, ensure_ascii=False, default=str),
                        status, "application/json; charset=utf-8")

        def _fehler(self, text: str, status: int = 400) -> None:
            self._json({"fehler": str(text)}, status)

        def _rumpf(self) -> Dict:
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge <= 0 or laenge > MAX_RUMPF:
                return {}
            roh = self.rfile.read(laenge)
            art = (self.headers.get("Content-Type") or "").lower()
            if "application/json" in art:
                try:
                    daten = json.loads(roh.decode("utf-8", "replace") or "{}")
                    return daten if isinstance(daten, dict) else {}
                except ValueError:
                    return {}
            return {k: v[0] for k, v in
                    parse_qs(roh.decode("utf-8", "replace"),
                             keep_blank_values=True).items()}

        # --------------------------------------------------------------- GET
        def do_GET(self):                        # noqa: N802 (HTTP-API)
            pfad = self.path.split("?")[0]
            abfrage = {k: v[0] for k, v in parse_qs(
                self.path.split("?")[1] if "?" in self.path else "").items()}
            try:
                if pfad in ("/", "/index.html"):
                    self._sende(seite())
                    return
                if pfad == "/api/meta":
                    self._json(_meta())
                    return
                if pfad == "/api/projekte":
                    self._json({"projekte": [
                        _projekt_kurz(p) for p in
                        projects.liste_projekte(basis)]})
                    return
                if pfad == "/api/laeufe":
                    self._json({"laeufe": projects.entdeckte_laeufe(
                        nachbau=abfrage.get("nachbau") or None)})
                    return
                if pfad == "/api/config":
                    self._json(projects.oeffentliche_einstellungen(
                        secrets_pfad))
                    return
                if pfad == "/api/config/modelle":
                    self._json(projects.liste_modelle(
                        projects.aktiver_provider(
                            pfad=secrets_pfad,
                            schluessel=abfrage.get("provider") or None)))
                    return
                teile = [t for t in pfad.split("/") if t]
                if len(teile) >= 3 and teile[0] == "api" and teile[1] == "projekte":
                    kennung = teile[2]
                    if len(teile) == 3:
                        self._json(_projekt_detail(kennung, basis))
                        return
                    if teile[3] == "status":
                        self._json(projects.lauf_status(kennung, basis))
                        return
                    if teile[3] == "bericht":
                        if abfrage.get("pfad"):
                            self._json({"inhalt": projects.lies_bericht(
                                kennung, abfrage["pfad"], basis)})
                        else:
                            self._json({"dateien": projects.projekt_berichte(
                                kennung, basis)})
                        return
                self._fehler("unbekannter Pfad: %s" % pfad, 404)
            except FileNotFoundError as exc:
                self._fehler(str(exc), 404)
            except (ValueError, RuntimeError) as exc:
                self._fehler(str(exc), 400)
            except Exception as exc:       # Serverfehler sichtbar machen
                self._fehler(repr(exc), 500)

        # --------------------------------------------------------------- POST
        def do_POST(self):                       # noqa: N802 (HTTP-API)
            pfad = self.path.split("?")[0]
            try:
                if pfad == "/api/projekte":
                    daten = self._rumpf()
                    projekt = projects.neues_projekt(
                        str(daten.get("name") or ""),
                        str(daten.get("beschreibung") or ""),
                        basis=daten.get("basis") or basis,
                        these=str(daten.get("these") or ""))
                    self._json(_projekt_kurz(projekt), 201)
                    return
                if pfad == "/api/projekte/oeffnen":
                    daten = self._rumpf()
                    projekt = projects.lade_projekt(
                        str(daten.get("pfad") or daten.get("slug") or ""), basis)
                    self._json(_projekt_kurz(projekt))
                    return
                if pfad == "/api/config":
                    self._json(projects.setze_einstellungen(
                        self._rumpf(), secrets_pfad))
                    return
                if pfad == "/api/config/test":
                    daten = self._rumpf()
                    ergebnis = projects.teste_verbindung(
                        projects.aktiver_provider(
                            pfad=secrets_pfad,
                            schluessel=daten.get("provider") or None))
                    self._json(ergebnis)
                    return
                teile = [t for t in pfad.split("/") if t]
                if (len(teile) == 4 and teile[0] == "api"
                        and teile[1] == "projekte"):
                    kennung, aktion = teile[2], teile[3]
                    if aktion == "konfiguration":
                        daten = self._rumpf()
                        projekt = projects.konfiguriere(
                            kennung, these=daten.get("these"),
                            pico=daten.get("pico") if isinstance(
                                daten.get("pico"), dict) else None,
                            max_studien=daten.get("max_studien"),
                            modus=daten.get("modus"),
                            schritte=daten.get("schritte") if isinstance(
                                daten.get("schritte"), dict) else None,
                            basis=basis)
                        self._json(_projekt_kurz(projekt))
                        return
                    if aktion == "start":
                        self._json(projects.starte_lauf(kennung, basis))
                        return
                    if aktion == "upload":
                        self._json(_upload(kennung), 201)
                        return
                self._fehler("unbekannter Pfad: %s" % pfad, 404)
            except FileNotFoundError as exc:
                self._fehler(str(exc), 404)
            except (ValueError, RuntimeError) as exc:
                self._fehler(str(exc), 400)
            except Exception as exc:
                self._fehler(repr(exc), 500)

        # ------------------------------------------------------------ Upload
        def _upload(self, kennung: str) -> dict:
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge <= 0 or laenge > MAX_RUMPF:
                raise ValueError("Upload ohne Inhalt oder zu gross")
            roh = self.rfile.read(laenge)
            felder = zerlege_multipart(
                roh, self.headers.get("Content-Type") or "")
            dateien = [f for f in felder if f.get("dateiname")]
            if not dateien:
                raise ValueError("keine Datei im Upload")
            aus = {"dateien": []}
            for feld in dateien:
                aus["dateien"].append(projects.speichere_upload(
                    kennung, feld["dateiname"], feld["daten"], basis))
            return aus

    return Handler


def _projekt_kurz(projekt: dict) -> dict:
    return {k: projekt.get(k) for k in
            ("slug", "name", "beschreibung", "pfad", "these", "pico",
             "max_studien", "modus", "schritte", "geaendert", "angelegt")}


def _projekt_detail(slug_oder_pfad, basis=None) -> dict:
    projekt = projects.lade_projekt(slug_oder_pfad, basis)
    return {"projekt": _projekt_kurz(projekt),
            "uploads": projects.projekt_dateien(projekt, "uploads"),
            "volltexte": projects.projekt_dateien(projekt, "volltexte"),
            "laeufe": list(projekt.get("laeufe") or []),
            "meta": _meta(),
            "status": projects.lauf_status(projekt)}


def _meta() -> dict:
    return {
        "schritte": [[key, titel, hilfe]
                     for key, (titel, hilfe) in projects.SCHRITTE.items()],
        "modi": list(projects.MODI),
        "modus_texte": dict(projects.MODUS_TEXTE),
        "max_upload_mb": 40,
        "secrets_datei": str(projects.SECRETS_DATEI),
    }


class _Server(ThreadingHTTPServer):
    # Ein belegter Port ist ein Fehler, keine stille Zweitbindung: unter
    # Windows teilen sich sonst zwei Server denselben Port, und Anfragen
    # landen beim falschen Prozess (auf 8765 lief die Review-Oberflaeche).
    allow_reuse_address = False
    daemon_threads = True


def starte(host: str = "127.0.0.1", port: int = 8765, *,
           blockierend: bool = True, basis=None, secrets_pfad=None,
           log: Callable[[str], None] = print) -> dict:
    """Startet die Oberflaeche; bindet nur an `127.0.0.1`."""
    if host not in ("127.0.0.1", "localhost"):
        raise ValueError("Das Studio bindet nur an 127.0.0.1")
    studio = _Studio(basis=basis, secrets_pfad=secrets_pfad, log=log)
    try:
        server = _Server((host, int(port)), _handler_klasse(studio))
    except OSError as exc:
        raise RuntimeError("Port %s ist belegt (%s) - anderen Port mit "
                           "--port waehlen" % (port, exc))
    server.daemon_threads = True
    studio.server = server
    echter_port = int(server.server_address[1])
    url = "http://%s:%d/" % (server.server_address[0], echter_port)
    log("Meta-Analysis Studio: %s" % url)
    ergebnis = {"url": url, "port": echter_port, "offen": True}
    if blockierend:
        try:
            server.serve_forever(poll_interval=0.2)
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
            ergebnis["offen"] = False
        return ergebnis
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.2}, daemon=True)
    thread.start()
    ergebnis.update({"server": server, "thread": thread})
    return ergebnis


def stoppe(server) -> None:
    """Beendet den Server aus einem anderen Thread."""
    if server is None:
        return
    try:
        threading.Thread(target=server.shutdown, daemon=True).start()
    except Exception:
        pass


def main(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m research_agent.meta studio",
        description="Meta-Analysis Studio: Projekte, Pipeline, API-Konfiguration.")
    parser.add_argument("--port", type=int, default=8765,
                        help="Port (Bindung nur 127.0.0.1), Standard 8765")
    parser.add_argument("--basis", default="",
                        help="Basisordner der Projekte (Standard data/projekte)")
    args = parser.parse_args(argv)
    starte(port=args.port, basis=args.basis or None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["seite", "starte", "stoppe", "main"]
