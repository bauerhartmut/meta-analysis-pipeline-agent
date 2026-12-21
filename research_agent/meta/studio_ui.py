"""Web-Oberflaeche des Meta-Analysis Studio (nur `127.0.0.1`).

Drei Ansichten und ein Chat, eine Seite, kein CDN und kein Fremd-JavaScript:

* **Projekte** - anlegen, oeffnen, vorhandene Lauf-Ordner aus
  `data/meta_nachbau/` uebernehmen.
* **Projekt & Pipeline** - Forschungsthese, PICO, `max_studien`,
  Betriebsmodus, die fuenf Schritt-Toggles, Uploads (Drag & Drop) und die
  Laufsteuerung mit Live-Status. Bei `awaiting_human_review` erscheint die
  bestehende Drei-Spalten-Workbench (`review_ui`) direkt in der Seite.
* **Chat** - steht neben jeder Ansicht (`copilot/studio_chat.py`).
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
import re
import sqlite3
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, Optional
from urllib.parse import parse_qs, unquote

from . import projects
from .copilot import studio_chat, studio_chat_ui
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
/* Suche auf Englisch: nur Anzeige, kein Feld zum Bearbeiten. */
.query { background:#0a1016; border:1px solid var(--line); border-radius:8px;
  padding:.45rem .55rem; font-family:ui-monospace,Consolas,monospace;
  font-size:.74rem; line-height:1.45; white-space:pre-wrap;
  word-break:break-word; margin:0 0 .5rem; }
.hinweis { font-size:.76rem; color:var(--muted); margin:.35rem 0; }
.ok { color:#9fd9b8; } .fehler { color:#f2c2c1; } .warnung { color:#f3dca0; }
pre.bericht { background:#0a1016; border:1px solid var(--line);
  border-radius:8px; padding:.7rem .8rem; font-size:.78rem;
  white-space:pre-wrap; max-height:70vh; overflow:auto; }
/* Live-Status: Bewegung zeigt nur den Zustand, der Text sagt dasselbe. */
@keyframes puls { 0% { box-shadow:0 0 0 0 rgba(47,158,107,.5); }
  70% { box-shadow:0 0 0 9px rgba(47,158,107,0); }
  100% { box-shadow:0 0 0 0 rgba(47,158,107,0); } }
@keyframes streifen { from { background-position:0 0; }
  to { background-position:32px 0; } }
@keyframes dreh { to { transform:rotate(360deg); } }
@keyframes einblenden { from { opacity:0; transform:translateY(3px); }
  to { opacity:1; transform:none; } }
.dot { width:9px; height:9px; border-radius:50%; background:var(--muted);
  display:inline-block; flex:none; }
.dot.laeuft { background:var(--accent); animation:puls 1.6s infinite; }
.dot.wartet { background:var(--accent2); animation:puls 2.2s infinite; }
.dot.fertig { background:var(--accent); }
.dot.fehler, .dot.abgebrochen { background:var(--bad); }
.kopf { display:flex; gap:.5rem; align-items:center; flex-wrap:wrap; }
.kopf .zustand { font-weight:600; }
.balken { height:8px; border-radius:999px; background:#0d141a;
  border:1px solid var(--line); overflow:hidden; margin:.6rem 0 .35rem; }
.balken .fuell { height:100%; width:0; border-radius:999px;
  background:linear-gradient(90deg,#2f9e6b,#3b82f6);
  transition:width .8s ease; }
.balken.laeuft .fuell { background-image:repeating-linear-gradient(120deg,
  rgba(255,255,255,.20) 0 8px,transparent 8px 16px);
  background-size:32px 100%; animation:streifen 1.1s linear infinite; }
.pillen { display:flex; gap:.3rem; flex-wrap:wrap; margin:.2rem 0 .5rem; }
.pille { font-size:.7rem; padding:.12rem .45rem; border-radius:999px;
  border:1px solid var(--line); color:var(--muted); }
.pille.fertig { color:#bfe9d1; border-color:#2f6b4c; }
.pille.tut { color:#04121f; background:var(--accent);
  border-color:var(--accent); font-weight:600; }
.ring { width:13px; height:13px; border-radius:50%; display:inline-block;
  border:2px solid #2a3641; border-top-color:var(--accent);
  animation:dreh .9s linear infinite; vertical-align:-2px; }
.kacheln { display:grid; gap:.5rem; grid-template-columns:repeat(4,1fr);
  margin:.6rem 0 .2rem; }
.kachel { background:#0d141a; border:1px solid var(--line);
  border-radius:8px; padding:.45rem .55rem; }
.kachel .zahl { font-size:1.15rem; font-weight:600; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.kachel .titel { font-size:.7rem; color:var(--muted); }
.kachel .zusatz { font-size:.7rem; color:var(--muted); }
.log-zeile { animation:einblenden .3s ease-out; }
/* Uebergang: eine Karte fliegt von der Stelle des Klicks oder der Chat-Antwort
   an ihren Platz; geaenderte Felder leuchten kurz auf. */
.geist { position:fixed; z-index:30; pointer-events:none; overflow:hidden;
  border-radius:12px; border:1px solid #4f8ef7; padding:.9rem 1rem;
  background:linear-gradient(135deg,#1d3550,#173a2c); color:var(--ink);
  font-size:1rem; font-weight:600; white-space:nowrap; text-overflow:ellipsis;
  box-shadow:0 18px 50px rgba(0,0,0,.5), 0 0 34px rgba(59,130,246,.35); }
@keyframes leuchten { 0%,100% { box-shadow:0 0 0 0 rgba(47,158,107,0); }
  25% { box-shadow:0 0 0 3px var(--accent), 0 0 24px rgba(47,158,107,.55); } }
.leuchtet { animation:leuchten 1.8s ease-out; border-radius:8px; }
@media (max-width: 820px) {
  .grid, .grid.drei { grid-template-columns:1fr; }
  .kacheln { grid-template-columns:1fr 1fr; }
}
"""

JS = r"""
const S = {projekte: [], projekt: null, status: null, config: null,
           meta: null, ansicht: "projekte", timer: null, modelle: [],
           neuGeoeffnet: {}, logAnzahl: 0, logLauf: ""};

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
  document.querySelectorAll("nav button[data-ziel]").forEach(b =>
    b.classList.toggle("aktiv", b.dataset.ziel === aktiv));
}

/* -------------------------------------------------------------- Uebergaenge */
/* Wer selbst navigiert, merkt sich das Ziel: `hashchange` zeichnet dann nicht
   ein zweites Mal (das risse die Animation ab). */
function setzeHash(h) {
  location.hash = h;
  S.gezeigt = location.hash;
}

const ruhig = () => document.hidden
  || matchMedia("(prefers-reduced-motion: reduce)").matches;

/* Alte Ansicht tritt zurueck, `tun` zeichnet die neue, deren Karten gestaffelt
   erscheinen. Mit `quelle` fliegt eine Karte mit `titel` von dort ans Ziel. */
async function mitUebergang(tun, quelle, titel) {
  if (ruhig()) return tun();
  const inhalt = $("inhalt");
  const kurve = "cubic-bezier(.2,.8,.2,1)";
  let geist = null, von = null;
  if (quelle && quelle.isConnected) {
    const q = quelle.getBoundingClientRect();
    const hoehe = Math.min(q.height, 64);
    von = {left: q.left, width: q.width, height: hoehe,
           top: Math.max(8, Math.min(q.top, innerHeight - hoehe - 8))};
    geist = document.createElement("div");
    geist.className = "geist";
    geist.textContent = titel || "";
    for (const k in von) geist.style[k] = von[k] + "px";
    document.body.append(geist);
    geist.animate([{opacity: 0, transform: "scale(.92)"},
                   {opacity: 1, transform: "scale(1.03)"}],
                  {duration: 220, easing: kurve, fill: "forwards"});
  }
  const weg = inhalt.animate(
    [{opacity: 1, transform: "none"}, {opacity: 0, transform: "scale(.98)"}],
    {duration: 200, easing: "ease-in", fill: "forwards"});
  // Los geht es, sobald die Ansicht steht; Status und Berichte laden nach.
  const steht = new Promise(ok => new MutationObserver((_, beobachter) => {
    beobachter.disconnect(); ok(); }).observe(inhalt, {childList: true}));
  const fertig = tun();
  try {
    await Promise.race([steht, fertig]);
  } catch (fehler) {
    if (geist) geist.remove();
    throw fehler;
  } finally { weg.cancel(); }
  window.scrollTo(0, 0);
  const karten = [...inhalt.querySelectorAll(":scope > .card")];
  const start = geist ? 260 : 0;
  const auf = (el, ms, weite) => el.animate(
    [{opacity: 0, transform: `translateY(${weite}px)`}, {opacity: 1, transform: "none"}],
    {duration: 420, delay: start + ms, easing: kurve, fill: "backwards"});
  karten.slice(0, 5).forEach((k, i) => auf(k, i * 70, 18));
  if (!geist) return fertig;
  if (!karten.length) { geist.remove(); return fertig; }
  [...karten[0].querySelectorAll("textarea, .grid > div, h3")].slice(0, 14)
    .forEach((e, i) => auf(e, 120 + i * 35, 10));
  const z = karten[0].getBoundingClientRect();
  const nach = {left: z.left, top: z.top, width: z.width,
                height: Math.min(z.height, innerHeight - z.top)};
  const px = (o) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, v + "px"]));
  geist.animate([{...px(von), opacity: 1, offset: 0},
                 {...px(nach), opacity: 1, offset: .68},
                 {...px(nach), opacity: 0, offset: 1}],
                {duration: 780, easing: kurve, fill: "forwards"})
    .finished.catch(() => {}).then(() => geist.remove());
  return fertig;
}

/* Zeigt, was sich geaendert hat; holt das erste Feld bei Bedarf ins Bild. */
function leuchte(elemente) {
  const da = elemente.filter(Boolean);
  if (!da.length) return;
  const r = da[0].getBoundingClientRect();
  if (r.top < 60 || r.bottom > innerHeight)
    da[0].scrollIntoView({block: "center", behavior: ruhig() ? "auto" : "smooth"});
  da.forEach(e => {
    e.classList.add("leuchtet");
    setTimeout(() => e.classList.remove("leuchtet"), 1900);
  });
}

/* --------------------------------------------------------------- Projekte */
function projektKarte(p) {
  return `<li><div class="grow">
      <div class="name">${esc(p.name)}</div>
      <div class="klein muted">${esc(p.beschreibung || "ohne Beschreibung")}
        · ${esc(p.modus)} · max. ${esc(p.max_studien)} Studien · ${esc(p.slug)}</div>
    </div>
    <button class="btn blau" data-oeffnen="${esc(p.pfad || p.slug)}">Oeffnen</button></li>`;
}

/* Fertige Beispiele: dichotome 2x2-Endpunkte aus RCTs, also das, was der
   Statistik-Kern poolt. Ein Klick legt Projekt, These und PICO an. */
const PRESETS = [
  {name: "Dexmedetomidin vs. Placebo bei postoperativem Delirium",
   text: "RCT, dichotomer Endpunkt: Delir ja/nein je Arm",
   these: "Senkt Dexmedetomidin gegen Placebo die Rate an postoperativem Delir bei Erwachsenen nach Operation?",
   pico: {population: "Erwachsene nach Operation",
          intervention: "Dexmedetomidin", comparison: "Placebo",
          outcome: "postoperatives Delir"}},
  {name: "Ondansetron vs. Placebo bei PONV",
   text: "RCT, dichotomer Endpunkt: Uebelkeit und Erbrechen je Arm",
   these: "Senkt Ondansetron gegen Placebo die Rate an postoperativer Uebelkeit und Erbrechen?",
   pico: {population: "Erwachsene nach Operation",
          intervention: "Ondansetron", comparison: "Placebo",
          outcome: "postoperative Uebelkeit und Erbrechen"}},
  {name: "Ketamin vs. Placebo bei Depression",
   text: "RCT, dichotomer Endpunkt: Ansprechen ja/nein je Arm",
   these: "Erhoeht Ketamin gegen Placebo die Ansprechrate bei therapieresistenter Depression?",
   pico: {population: "Erwachsene mit Depression",
          intervention: "Ketamin", comparison: "Placebo",
          outcome: "Ansprechen der Depression"}},
];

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
      <h3>Was der Kern auswertet</h3>
      <div class="hinweis">Der Statistik-Kern poolt dichotome 2x2-Endpunkte
        (Ereignisse pro Arm aus randomisierten Studien) und gedruckte
        Korrelationen r mit Fallzahl n aus Beobachtungsstudien. Mittelwerte
        poolt er nicht. Deutsche Eingaben werden vor der Suche
        ins Englische uebersetzt.</div>
      <h3>Beispiele mit einem Klick</h3>
      <div class="reihe">${PRESETS.map((p, i) =>
        `<button class="btn blau" data-preset="${i}">${esc(p.name)}</button>`).join("")}</div>
      <div class="hinweis">Ein Klick legt das Projekt an, traegt These und PICO
        ein und oeffnet es.</div>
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
      await oeffneProjekt(projekt.pfad || projekt.slug);
    } catch (fehler) { alert(fehler.message); }
  };
  document.querySelectorAll("[data-oeffnen]").forEach(b =>
    b.onclick = () => oeffneProjekt(b.dataset.oeffnen, b.closest("li"),
      b.closest("li").querySelector(".name").textContent));
  document.querySelectorAll("[data-preset]").forEach(b => b.onclick = async () => {
    const vorlage = PRESETS[Number(b.dataset.preset)];
    try {
      const projekt = await api("/api/projekte", {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({name: vorlage.name, beschreibung: vorlage.text,
                              these: vorlage.these,
                              basis: $("neu-basis").value})});
      await api(`/api/projekte/${encodeURIComponent(projekt.pfad || projekt.slug)}/konfiguration`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({these: vorlage.these, pico: vorlage.pico,
                              max_studien: 8, modus: "hybrid"})});
      await oeffneProjekt(projekt.pfad || projekt.slug);
    } catch (fehler) { alert(fehler.message); }
  });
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

const PHASEN = [["Suche und Screening", "Suche"],
  ["Volltexte lesen", "Volltexte"], ["Zahlen auslesen", "Auslesen"],
  ["Gate und Validierung", "Gate"],
  ["Review", "Review"], ["Pooling und Manuskript", "Pooling"],
  ["abgeschlossen", "Fertig"]];
const ZUSTAND_TEXT = {laeuft: "Laeuft", wartet: "Wartet auf dich",
  fertig: "Fertig", fehler: "Fehler", abgebrochen: "Abgebrochen",
  leerlauf: "Bereit"};

function phaseIndex(schritt) {
  const s = String(schritt || "");
  if (!s) return -1;
  if (s === "Vorbereitung") return 0;
  if (s === "Review vorbereitet") return PHASEN.findIndex(p => p[0] === "Review");
  return PHASEN.findIndex(p => p[0] === s);
}

function dauerText(von, bis) {
  const a = Date.parse(von || "");
  const b = bis ? Date.parse(bis) : Date.now();
  if (!a || !b || b < a) return "";
  let s = Math.round((b - a) / 1000);
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60);
  s = s % 60;
  return (h ? h + " h " : "") + (h || m ? m + " min " : "") + s + " s";
}

/* Rahmen genau einmal bauen. Ein Neuaufbau bei jedem Poll wuerde flackern
   und die eingebettete Workbench jedes Mal neu laden. */
function statusRahmen() {
  const kachel = (id, titel) => `<div class="kachel">
    <div class="zahl" id="${id}">–</div><div class="titel">${titel}</div></div>`;
  $("status").innerHTML = `
    <div class="kopf"><span class="dot" id="st-dot"></span>
      <span class="zustand" id="st-zustand">Bereit</span>
      <span class="klein muted" id="st-lauf"></span></div>
    <div class="pillen">${PHASEN.map((p, i) =>
      `<span class="pille" id="pille-${i}">${esc(p[1])}</span>`).join("")}</div>
    <div class="balken" id="st-balken"><div class="fuell" id="st-fuell"></div></div>
    <div class="hinweis" id="st-schritt"></div>
    <div class="hinweis" id="st-zuletzt"></div>
    <div class="reihe"><span class="hinweis" id="st-hinweis"></span>
      <button class="btn" id="st-beenden" style="display:none">Lauf beenden</button></div>
    <div class="kacheln">
      ${kachel("st-studien", "Studien gelesen")}
      ${kachel("st-gefunden", "Studien gefunden")}
      ${kachel("st-geladen", "davon heruntergeladen")}
      ${kachel("st-dauer", "Laufzeit")}
      ${kachel("st-modus", "Modus")}
      ${kachel("st-modell", "Modell")}
    </div>
    <div id="st-fehler"></div>
    <div id="st-ergebnis" class="hinweis"></div>
    <div id="st-agent"></div>
    <div id="st-review"></div>
    <div class="logs" id="logs"></div>`;
  S.logLauf = "";
  S.logAnzahl = 0;
  $("st-beenden").onclick = () => beendePause(
    (S.projekt && (S.projekt.pfad || S.projekt.slug)) || "");
}

function setzeText(id, text) {
  const el = $(id);
  if (el && el.textContent !== text) el.textContent = text;
}

function statusAktualisiere(s) {
  if (!s) return;
  if (!$("st-zustand")) statusRahmen();
  const z = s.zustand || "leerlauf";
  $("st-dot").className = "dot " + statusKlasse(z);
  setzeText("st-zustand", ZUSTAND_TEXT[z] || z);
  setzeText("st-lauf", `Lauf ${s.lauf_id || "–"} · Modus ${s.modus || "–"}`);

  const idx = phaseIndex(s.schritt);
  PHASEN.forEach((p, i) => {
    const el = $("pille-" + i);
    if (!el) return;
    const klasse = "pille" + (i === idx ? " tut" : (idx >= 0 && i < idx ? " fertig" : ""));
    if (el.className !== klasse) el.className = klasse;
  });
  const prozent = idx < 0 ? 0 : Math.round((idx + 1) / PHASEN.length * 100);
  const fuell = $("st-fuell");
  if (fuell.style.width !== prozent + "%") fuell.style.width = prozent + "%";
  const balken = $("st-balken");
  const balkenKlasse = "balken" + (z === "laeuft" ? " laeuft" : "");
  if (balken.className !== balkenKlasse) balken.className = balkenKlasse;

  setzeText("st-schritt", s.schritt ? "Schritt: " + s.schritt
    : "Noch kein Schritt. Ein Lauf startet die Suche.");
  const logs = Array.isArray(s.logs) ? s.logs : [];
  setzeText("st-zuletzt", logs.length ? "Zuletzt: " + logs[logs.length - 1] : "");
  const f = s.fortschritt || {};
  setzeText("st-studien", f.zu_lesen ? `${f.gelesen || 0} von ${f.zu_lesen}` : String(s.studien || 0));
  setzeText("st-gefunden", (s.gefunden === null || s.gefunden === undefined)
    ? "–" : String(s.gefunden));
  setzeText("st-geladen", (s.volltexte === null || s.volltexte === undefined)
    ? "–" : String(s.volltexte));
  // Im Zustand "wartet" steht die Uhr: die Laufzeit endet mit der letzten
  // Protokollzeile vor der Pause, nicht erst mit dem Review.
  let dauer = "–";
  if (z === "laeuft") {
    dauer = dauerText(s.gestartet, null) || "–";
  } else if (z === "wartet") {
    const bewegt = Number(s.bewegt || 0);
    if (bewegt > 0)
      dauer = dauerText(s.gestartet, new Date(bewegt * 1000).toISOString()) || "–";
  } else {
    dauer = dauerText(s.gestartet, s.beendet) || "–";
  }
  setzeText("st-dauer", dauer);
  setzeText("st-modus", s.modus || "–");
  const k = s.konfiguration || {};
  setzeText("st-modell", k.modell || "–");
  $("st-modell").title = k.modell
    ? k.modell + (k.provider ? " (" + k.provider + ")" : "") : "";

  const fehler = $("st-fehler");
  const fehlerText = s.fehler ? String(s.fehler) : "";
  if (fehler.textContent !== fehlerText) {
    fehler.textContent = fehlerText;
    fehler.className = fehlerText ? "fehler" : "";
  }
  const e = s.ergebnis || {};
  const ergebnisText = (e.gepoolt !== undefined || e.status)
    ? ("Ergebnis: k = " + (e.gepoolt ?? "–") + (e.r !== null && e.r !== undefined && (e.g === null || e.g === undefined)
         ? ", r = " + Number(e.r).toFixed(3)
         : ", g = " + (e.g === null || e.g === undefined ? "–" : Number(e.g).toFixed(3)))
       + ", Blocker = " + (e.blocker ?? "–"))
    : "";
  setzeText("st-ergebnis", ergebnisText);
  $("st-ergebnis").className = ergebnisText ? "hinweis" : "";

  // Agent-Fenster: zeigt waehrend des Laufs und danach, welche Studie offen
  // war, was das Modell gelesen hat und welche Zitate im Volltext stehen.
  const kennung = (S.projekt && (S.projekt.pfad || S.projekt.slug)) || s.slug || "";
  const agentUrl = (z !== "leerlauf" && kennung)
    ? "/agent/" + encodeURIComponent(kennung) : "";
  const agentBox = $("st-agent");
  if (agentBox && agentBox.dataset.url !== agentUrl) {
    agentBox.dataset.url = agentUrl;
    agentBox.innerHTML = agentUrl
      ? `<div class="hinweis ok" id="st-agent-hinweis"></div>
         <div class="iframe-box"><iframe src="${esc(agentUrl)}"
           title="Agent-Fenster"></iframe></div>`
      : "";
  }
  const agentHinweis = $("st-agent-hinweis");
  if (agentHinweis && agentUrl) {
    const text = (z === "laeuft"
      ? "Agent-Fenster: zeigt live die offene Studie, die markierten Zitate und die Lesung des Modells."
      : "Agent-Fenster: Stand des Laufs (offene Studie, markierte Zitate, Lesung des Modells).");
    const key = text + "|" + agentUrl;
    if (agentHinweis.dataset.key !== key) {
      agentHinweis.dataset.key = key;
      agentHinweis.innerHTML = text
        + ` <a href="${esc(agentUrl)}" target="_blank" rel="noopener">in neuem Tab öffnen</a>`;
    }
  }

  // Die Workbench gilt nur waehrend der Pause; danach ist ihr Port zu.
  const url = (z === "wartet") ? (s.review_url || "") : "";
  const box = $("st-review");
  const beenden = $("st-beenden");
  if (beenden) {
    beenden.style.display = (z === "wartet" && !s.zeilen_gesamt) ? "" : "none";
  }
  const pause = $("st-hinweis");
  let pauseText = "";
  if (z === "wartet" && s.treffer === 0)
    pauseText = nullTrefferText(s);
  else if (z === "wartet" && s.zeilen_gesamt === 0)
    pauseText = "Die Suche fand " + s.treffer + " Treffer, aber keine Zeile mit "
      + "gedruckten 2x2-Zahlen. Es gibt nichts freizugeben.";
  else if (z === "wartet")
    pauseText = "Wartet auf deine Freigabe in der Workbench.";
  setzeText("st-hinweis", pauseText);
  pause.className = "hinweis" + (pauseText && s.zeilen_gesamt === 0 ? " warnung" : "");

  if (box.dataset.url !== url) {         /* nur bei Wechsel neu bauen */
    box.dataset.url = url;
    box.innerHTML = url
      ? `<div class="hinweis ok">Review-Workbench offen:
         <a href="${esc(url)}" target="_blank" rel="noopener">${esc(url)}</a> ·
         <a href="${esc(url)}copilot" target="_blank" rel="noopener">Mit Chat prüfen (Copilot)</a></div>
         <div class="iframe-box"><iframe src="${esc(url)}"
           title="Review-Workbench"></iframe></div>`
      : "";
  }
  logZeilen(logs, s.lauf_id);
}

/* Warum fand die Suche nichts? Der Text nennt die echten Zahlen und die
   Query, statt immer auf englische Titel zu tippen. */
function nullTrefferText(s) {
  const st = s.suchstrategie || {};
  const teile = ["Die Suche fand 0 Treffer."];
  const hatEng = st.treffer_eng !== null && st.treffer_eng !== undefined;
  if (!hatEng) {
    teile.push(st.query || s.suchstring
      ? "Die Trefferpruefung vor dem Start lief in eine Zeitueberschreitung; "
        + "die enge Query blieb aktiv."
      : "Der Grund steht im Protokoll unten.");
  } else {
    teile.push("Stufe 1 (eng): " + st.treffer_eng + " Treffer.");
    if (st.treffer_weit !== null && st.treffer_weit !== undefined)
      teile.push("Stufe 2 (Synonyme): " + st.treffer_weit + " Treffer.");
  }
  if (st.deutsch && st.quelle === "lexikon")
    teile.push("Die Begriffe stammen aus dem Woerterbuch, nicht vom Modell.");
  if (st.hinweis) teile.push(st.hinweis + ".");
  const query = String(s.suchstring || st.query || "").trim();
  if (query) teile.push("Query: " + query + ".");
  teile.push("Es gibt hier nichts zu pruefen. Pruefe die Begriffe oben, oder "
    + "nimm eine Frage, die randomisierte Studien hat.");
  return teile.join(" ");
}

function logZeilen(alle, laufId) {
  const box = $("logs");
  if (!box) return;
  if (S.logLauf !== (laufId || "") || alle.length < (S.logAnzahl || 0)) {
    box.innerHTML = "";
    S.logLauf = laufId || "";
    S.logAnzahl = 0;
  }
  for (let i = S.logAnzahl || 0; i < alle.length; i++) {
    const zeile = document.createElement("div");
    zeile.className = "log-zeile";
    zeile.textContent = alle[i];
    box.appendChild(zeile);
  }
  if (alle.length !== (S.logAnzahl || 0)) {
    S.logAnzahl = alle.length;
    box.scrollTop = box.scrollHeight;
  }
}

async function beendePause(slug) {
  if (!slug) return;
  try {
    await api(`/api/projekte/${encodeURIComponent(slug)}/abbrechen`,
              {method: "POST"});
    await aktualisiereStatus(slug);
  } catch (fehler) { alert(fehler.message); }
}

async function aktualisiereStatus(slug) {
  try {
    const status = await api(`/api/projekte/${encodeURIComponent(slug)}/status`);
    S.status = status;
    if ($("status")) statusAktualisiere(status);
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
    const ladeLink = (d, art) => esc(`/api/projekte/${encodeURIComponent(slug)}/bericht?laden=${art}&pfad=${
      encodeURIComponent(d.pfad)}`);
    $("berichte-liste").innerHTML = (daten.dateien || []).length
      ? (daten.dateien || []).map(d => `<li><a href="#" data-bericht="${esc(d.pfad)}">
          ${esc(d.name)}</a> <span class="muted klein">${esc(d.bytes)} B</span>
          <a class="klein" href="${ladeLink(d, "1")}" download>Herunterladen</a>${d.name.endsWith(".md")
            ? ` <a class="klein" href="${ladeLink(d, "ansicht")}" target="_blank" rel="noopener">Ansehen</a> <a class="klein" href="${ladeLink(d, "html")}" download>als HTML</a>` : ""}</li>`).join("")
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

const QUELLEN = {lexikon: "aus der deutschen Beschreibung abgeleitet",
                 modell: "vom Modell uebersetzt",
                 uebernommen: "englische Eingabe uebernommen",
                 bearbeitet: "von dir bearbeitet"};

function zeigeStrategie(s) {
  s = s || {};
  const begriffe = s.begriffe || {};
  if (!$("strat-info")) return;
  if ($("strat-begriffe")) {
    const namen = {population: "Population", intervention: "Intervention",
                   comparison: "Comparison", outcome: "Outcome"};
    $("strat-begriffe").textContent = Object.keys(namen)
      .filter(f => (begriffe[f] || []).length)
      .map(f => namen[f] + ": " + begriffe[f].join(", ")).join("  ·  ");
  }
  for (const f of ["population", "intervention", "comparison", "outcome"]) {
    const feld = $("b-" + f);
    if (feld && document.activeElement !== feld)
      feld.value = (begriffe[f] || []).join(", ");
  }
  if ($("strat-eng")) $("strat-eng").textContent = s.query_eng || "";
  if ($("strat-weit")) $("strat-weit").textContent = s.query_weit || "";
  if (!s.query_eng) {
    $("strat-info").textContent = "Noch keine englische Uebersetzung. Fuelle "
      + "These und PICO; daraus leitet das Studio die Suche ab.";
    return;
  }
  let text = "Quelle: " + (QUELLEN[s.quelle] || s.quelle || "-");
  if (s.gewaehlt) text += " · gewaehlte Stufe: " + s.gewaehlt;
  if (s.treffer_eng !== null && s.treffer_eng !== undefined)
    text += " · Treffer eng: " + s.treffer_eng;
  if (s.treffer_weit !== null && s.treffer_weit !== undefined)
    text += " · Treffer weit: " + s.treffer_weit;
  if (s.design === "beobachtung") text += " · Prognosefrage: kein RCT-Filter";
  if (s.hinweis) text += " · " + s.hinweis;
  if (s.design_hinweis) text += " · " + s.design_hinweis;
  $("strat-info").textContent = text;
}

async function zeigeProjekt(slug) {
  nav("pipeline");
  const d = await api(`/api/projekte/${encodeURIComponent(slug)}`);
  // Ab hier ist der Projektpfad die Kennung; ein Slug faende ein Projekt in
  // einem eigenen Basisordner nicht mehr.
  slug = d.projekt.pfad || slug;
  if (location.hash !== "#projekt/" + encodeURIComponent(slug)) {
    location.replace("#projekt/" + encodeURIComponent(slug));
    S.gezeigt = location.hash;
  }
  if (!S.neuGeoeffnet) S.neuGeoeffnet = {};
  if (d.neu_angelegt) S.neuGeoeffnet[slug] = true;
  const neuAngelegt = !!S.neuGeoeffnet[slug];
  S.projekt = d.projekt; S.meta = d.meta;
  const p = d.projekt;
  const s = p.schritte || {};
  const meta = d.meta;
  $("inhalt").innerHTML = `
    <div class="card">
      <h2>${esc(p.name)} <span class="badge">${esc(p.slug)}</span></h2>
      ${neuAngelegt ? `<div class="hinweis ok">Der Projektordner war nicht
        vorhanden und wurde neu angelegt.</div>` : ""}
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
      <h3>Suche auf Englisch</h3>
      <div class="hinweis">Europe PMC traegt nur englische Titel. Das Studio
        uebersetzt deine deutsche These und PICO. Der erste Begriff je Feld ist
        der Primaerbegriff, weitere sind Synonyme.</div>
      <div class="klein" id="strat-begriffe"></div>
      <details id="eigene-begriffe" style="margin:.4rem 0">
        <summary>Suchbegriffe selbst festlegen</summary>
        <div class="hinweis">Englisch, kommagetrennt; der erste Begriff je Feld
          ist der Primaerbegriff. Phrasen bleiben zusammen. Alle Felder leeren
          und uebernehmen = wieder automatisch ableiten.</div>
        <div class="grid">
          <div><label>Population</label><input type="text" id="b-population"></div>
          <div><label>Intervention / Exposition</label><input type="text" id="b-intervention"></div>
          <div><label>Comparison</label><input type="text" id="b-comparison"></div>
          <div><label>Outcome</label><input type="text" id="b-outcome"></div>
        </div>
        <div class="reihe" style="margin-top:.4rem">
          <button class="btn" id="btn-begriffe">Begriffe uebernehmen</button>
          <span class="hinweis" id="begriffe-info"></span>
        </div>
      </details>
      <label>Enge Query (Stufe 1)</label>
      <div class="query" id="strat-eng"></div>
      <label>Erweiterte Synonym-Query (Stufe 2)</label>
      <div class="query" id="strat-weit"></div>
      <div class="reihe" style="margin-top:.5rem">
        <button class="btn" id="btn-vorschau">Trefferzahl pruefen</button>
        <span class="hinweis" id="vorschau-info">Zaehlt die Treffer beider
          Queries in Europe PMC, ohne Modell und ohne Lauf.</span>
      </div>
      <div class="hinweis" id="strat-info"></div>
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
          pollt den Status und zeigt waehrend des Laufs das Agent-Fenster,
          bei der Pause die Review-Workbench.</span>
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
      // Neue deutsche Beschreibung: englische Suche gleich mit ableiten.
      const frisch = await api(`/api/projekte/${encodeURIComponent(slug)}`);
      zeigeStrategie(frisch.suchstrategie);
      $("speicher-hinweis").textContent = "Gespeichert, Suche neu uebersetzt.";
      setTimeout(() => { if ($("speicher-hinweis")) $("speicher-hinweis").textContent = ""; }, 2500);
    } catch (fehler) { $("speicher-hinweis").textContent = fehler.message; }
  };

  zeigeStrategie(d.suchstrategie);

  if ($("btn-begriffe")) $("btn-begriffe").onclick = async () => {
    const info = $("begriffe-info");
    const begriffe = {};
    for (const f of ["population", "intervention", "comparison", "outcome"])
      begriffe[f] = $("b-" + f).value;
    try {
      const s = await api(`/api/projekte/${encodeURIComponent(slug)}/begriffe`, {
        method: "POST", headers: {"Content-Type": "application/json"},
        body: JSON.stringify({begriffe})});
      zeigeStrategie(s);
      info.textContent = "Uebernommen. Jetzt Trefferzahl pruefen.";
    } catch (fehler) { info.textContent = fehler.message; }
  };

  if ($("btn-vorschau")) $("btn-vorschau").onclick = async () => {
    const info = $("vorschau-info");
    info.textContent = "Pruefe Europe PMC ...";
    try {
      const v = await api(
        `/api/projekte/${encodeURIComponent(slug)}/suchvorschau`,
        {method: "POST"});
      const teile = [
        "Treffer eng: " + (v.treffer_eng === null ? "?" : v.treffer_eng),
        "Synonym: " + (v.treffer_weit === null ? "?" : v.treffer_weit)];
      if (v.design === "beobachtung") teile.push("ohne RCT-Filter");
      if (v.fehler) teile.push("Fehler: " + v.fehler);
      info.textContent = teile.join(" · ");
      if (v.treffer_eng === 0 && v.treffer_weit === 0)
        info.textContent += " · Pruefe die Begriffe: beide Queries finden nichts.";
    } catch (fehler) { info.textContent = fehler.message; }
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
  statusAktualisiere(S.status);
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
async function oeffneProjekt(slug, quelle, titel) {
  if (S.timer) { clearInterval(S.timer); S.timer = null; }
  setzeHash("projekt/" + encodeURIComponent(slug));
  await mitUebergang(() => zeigeProjekt(slug), quelle, titel);
}

async function start() {
  S.gezeigt = location.hash;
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
  if (b.dataset.ziel === "projekte") { setzeHash(""); mitUebergang(zeigeProjekte); }
  if (b.dataset.ziel === "config") { setzeHash("config"); mitUebergang(zeigeConfig); }
  if (b.dataset.ziel === "pipeline") {
    if (S.projekt) oeffneProjekt(S.projekt.pfad || S.projekt.slug);
    else mitUebergang(zeigeProjekte);
  }
});
window.addEventListener("hashchange", () => {
  if (location.hash !== S.gezeigt) start();
});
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
    __CHATKNOPF__
  </nav>
</header>
<main id="inhalt"><p class="muted">Lade Projektliste ...</p></main>
__CHAT__
<script>__JS__</script>
</body></html>
"""


def seite() -> str:
    """Die eine Seite der Oberflaeche (CSS/JS eingebettet, kein CDN)."""
    return (SEITE.replace("__CSS__", CSS + studio_chat_ui.CSS)
            .replace("__CHATKNOPF__", studio_chat_ui.KNOPF)
            .replace("__CHAT__", studio_chat_ui.HTML)
            .replace("__JS__", JS + studio_chat_ui.JS))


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
        self.chat = studio_chat.StudioChat(basis, secrets_pfad)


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

        def _lade_herunter(self, kennung: str, abfrage: Dict) -> None:
            """Bericht als Datei; `laden=html` wandelt Markdown um."""
            from . import review, review_markdown
            from .copilot.aktionen import export_gesperrt

            pfad = str(abfrage.get("pfad") or "")
            teile = pfad.split("/")
            if len(teile) != 4 or (teile[0], teile[2]) != ("laeufe", "berichte") or ".." in teile:
                raise ValueError("Nur Berichte eines Laufs lassen sich herunterladen")
            lauf = Path(projects.lade_projekt(kennung, basis)["pfad"]) / "laeufe" / teile[1]
            if (lauf / "berichte" / review.REVIEW_DATEI).is_file():
                gesperrt, grund = export_gesperrt(review.lade_review(lauf))
                if gesperrt:
                    self._fehler(grund, 409)
                    return
            text = projects.lies_bericht(kennung, pfad, basis, max_zeichen=None)
            name, art = teile[3], "text/plain; charset=utf-8"
            if abfrage["laden"] == "html" and name.endswith(".md"):
                text, name, art = review_markdown.text_zu_html(text), name[:-3] + ".html", "text/html; charset=utf-8"
            name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
            if abfrage["laden"] == "ansicht" and name.endswith(".md"):
                self._sende(review_markdown.text_zu_html(text))
                return
            self._sende(text, art=art, kopf={
                "Content-Disposition": 'attachment; filename="%s"' % name})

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
                    # Kein Browser-Cache: nach einem Neustart soll die Seite
                    # immer zum laufenden Code passen.
                    self._sende(seite(), kopf={"Cache-Control": "no-store"})
                    return
                if studio_chat.behandle(self, studio.chat, "GET", pfad):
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
                if len(teile) == 2 and teile[0] == "agent":
                    from . import agent_ui

                    self._sende(agent_ui.seite(unquote(teile[1])),
                                kopf={"Cache-Control": "no-store"})
                    return
                if len(teile) >= 3 and teile[0] == "api" and teile[1] == "projekte":
                    kennung = unquote(teile[2])
                    if len(teile) == 3:
                        # Ein fehlender Ordner wird beim Oeffnen angelegt.
                        self._json(_projekt_detail(kennung, basis, anlegen=True))
                        return
                    if teile[3] == "agent" and len(teile) == 4:
                        self._json(projects.agent_live_stand(kennung, basis))
                        return
                    if (teile[3] == "agent" and len(teile) == 5
                            and teile[4] == "text"):
                        self._json(projects.agent_live_text(
                            kennung, abfrage.get("pmcid") or "", basis))
                        return
                    if teile[3] == "status":
                        status = projects.lauf_status(kennung, basis)
                        status.update(_review_kennzahlen(status))
                        self._json(status)
                        return
                    if teile[3] == "bericht" and abfrage.get("laden"):
                        self._lade_herunter(kennung, abfrage)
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
                if studio_chat.behandle(self, studio.chat, "POST", pfad):
                    return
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
                    projekt = projects.oeffne_oder_anlegen(
                        unquote(str(daten.get("pfad") or daten.get("slug") or "")),
                        basis, name=str(daten.get("name") or ""))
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
                    kennung, aktion = unquote(teile[2]), teile[3]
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
                    if aktion == "abbrechen":
                        status = projects.lauf_status(kennung, basis)
                        self._json(_beende_pause(status))
                        return
                    if aktion == "begriffe":
                        daten = self._rumpf()
                        self._json(projects.setze_eigene_begriffe(
                            kennung, daten.get("begriffe") if isinstance(
                                daten.get("begriffe"), dict) else {}, basis))
                        return
                    if aktion == "suchvorschau":
                        self._json(_suchvorschau(kennung, basis))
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


def _suchvorschau(kennung: str, basis=None) -> dict:
    """Trefferzahlen beider Queries vor dem Lauf (ohne Modell, ohne Datensaetze)."""
    projekt = projects.lade_projekt(kennung, basis)
    strategie = projects.suchstrategie_fuer_anzeige(projekt)
    aus = {
        "query_eng": str(strategie.get("query_eng") or ""),
        "query_weit": str(strategie.get("query_weit") or ""),
        "design": str(strategie.get("design") or ""),
        "design_hinweis": str(strategie.get("design_hinweis") or ""),
        "treffer_eng": None, "treffer_weit": None, "fehler": "",
    }
    fehler = []
    if aus["query_eng"]:
        try:
            aus["treffer_eng"] = projects.trefferzahl_leicht(aus["query_eng"])
        except Exception as exc:              # Netz: die Zahl fehlt, der Rest bleibt
            fehler.append("eng: %s" % (exc,))
    if aus["query_weit"] and aus["query_weit"] != aus["query_eng"]:
        try:
            aus["treffer_weit"] = projects.trefferzahl_leicht(aus["query_weit"])
        except Exception as exc:
            fehler.append("weit: %s" % (exc,))
    elif aus["query_weit"]:
        aus["treffer_weit"] = aus["treffer_eng"]
    aus["fehler"] = "; ".join(fehler)
    return aus


def _beende_pause(status: dict, timeout: float = 5.0) -> dict:
    """Schickt 'Abbrechen' an die Review-Workbench des laufenden Laufs."""
    url = str(status.get("review_url") or "").strip()
    if not url:
        raise ValueError("Kein offener Review-Lauf")
    ziel = url.rstrip("/") + "/abbrechen"
    anfrage = urllib.request.Request(
        ziel, data=b"{}", method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(anfrage, timeout=timeout) as antwort:
            return {"ok": True, "status": antwort.status, "workbench": ziel}
    except (urllib.error.URLError, OSError) as exc:
        raise ValueError("Workbench nicht erreichbar: %r" % (exc,))


def _gefunden(lauf_ordner: Path) -> Optional[int]:
    """Kandidaten aus `lauf.db`, nur lesend und ohne den Lauf zu stoeren.

    Die Zahl steht waehrend der Suche noch in keinem Bericht; die Tabelle
    `screening` bekommt je Kandidat eine Zeile, sobald er geprueft ist.
    """
    db = Path(lauf_ordner) / "lauf.db"
    if not db.exists():
        return None
    try:
        ziel = db.resolve().as_uri() + "?mode=ro"
        conn = sqlite3.connect(ziel, uri=True, timeout=1.0)
        try:
            zeile = conn.execute("select count(*) from screening").fetchone()
        finally:
            conn.close()
    except sqlite3.Error:
        return None
    return int(zeile[0]) if zeile else None


def _review_kennzahlen(status: dict) -> dict:
    """Treffer und Zeilen aus `review.json` des Laufs, nur zur Anzeige."""
    aus = {"treffer": None, "zeilen_gesamt": None, "suchstring": "",
           "volltexte": None, "gefunden": None}
    ordner = Path(str(status.get("lauf_verzeichnis") or ""))
    volltext_ordner = ordner / "fulltext"
    if volltext_ordner.is_dir():
        try:
            aus["volltexte"] = projects.anzahl_volltexte(ordner)
        except OSError:
            aus["volltexte"] = None
    if ordner.is_dir():
        aus["gefunden"] = _gefunden(ordner)
    if status.get("zustand") == "fertig":
        try:        # nach einem Neu-Pooling gilt die Datei, nicht der Stand vom Laufende
            aus["ergebnis"] = dict(status.get("ergebnis") or {}, **json.loads(
                (ordner / "berichte" / "lauf_ergebnis.json").read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            pass
    datei = ordner / "berichte" / "review.json"
    if not datei.is_file():
        return aus
    try:
        daten = json.loads(datei.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return aus
    suche = daten.get("suche") or {}
    aus["treffer"] = int(suche.get("nach_deduplizierung") or 0)
    aus["zeilen_gesamt"] = len(daten.get("zeilen") or [])
    aus["suchstring"] = str(((suche.get("q1") or {}).get("query")) or "")
    return aus


def _projekt_detail(slug_oder_pfad, basis=None, anlegen: bool = False) -> dict:
    lader = projects.oeffne_oder_anlegen if anlegen else projects.lade_projekt
    projekt = lader(slug_oder_pfad, basis)
    return {"projekt": _projekt_kurz(projekt),
            "neu_angelegt": bool(projekt.get("neu_angelegt")),
            # Die englischen Begriffe werden aus der deutschen These/PICO
            # abgeleitet, damit sie ohne Knopfdruck in der Anzeige stehen.
            "suchstrategie": projects.suchstrategie_fuer_anzeige(projekt),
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


# Name des PCs im eigenen Tailnet. Der Zugriff von aussen laeuft ueber
# `tailscale serve`; das Studio bindet weiterhin nur an 127.0.0.1.
# Siehe docs/studio_zugriff.md.
TAILNET_HOST = "desktop-kajfm1n.tail74c3b0.ts.net"


def starte(host: str = "127.0.0.1", port: int = 8765, *,
           blockierend: bool = True, basis=None, secrets_pfad=None,
           log: Callable[[str], None] = print, waechter: bool = False) -> dict:
    """Startet die Oberflaeche; bindet nur an `127.0.0.1`.

    `waechter` startet den Herzschlag, der Laeufe beobachtet und sich im Chat
    von selbst meldet; `main` schaltet ihn ein.
    """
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
    if waechter:
        studio.chat.waechter.starte()
    log("Von aussen (Tailnet): https://%s/ - nach 'tailscale serve --bg %d'"
        % (TAILNET_HOST, echter_port))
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
    starte(port=args.port, basis=args.basis or None, waechter=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["seite", "starte", "stoppe", "main"]
