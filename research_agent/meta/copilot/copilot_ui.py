"""Seite `/copilot`: drei feste Bereiche (Studien, Volltext, Angaben), Chat als
Schublade darueber.

Die Angaben kommen als Liste vom Server (`angaben.py`) und werden alle mit
denselben Bausteinen gezeichnet; Zitate laufen durch `beleg` und haben damit
einen Sprungknopf. Alle Texte aus Daten werden mit `textContent` gesetzt, auch
der Volltext. Werte brauchen eine markierte Stelle; geschrieben wird nur nach
einem Klick (Karte uebernehmen oder Freigeben).
"""
from __future__ import annotations

import html
import json

from . import formatierung
from .dialog import MODELLE

_CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; height: 100vh; display: flex; flex-direction: column; font: 14px/1.45 system-ui, sans-serif; background: #14181d; color: #e6edf3; }
header { display: flex; gap: 14px; align-items: center; padding: 10px 18px;
  border-bottom: 1px solid #2b333d; background: #1b2027; position: sticky; top: 0; z-index: 2; }
header h1 { font-size: 16px; margin: 0; }
header a { color: #7fb4ff; text-decoration: none; margin-left: auto; }
.badge { display: inline-block; padding: 1px 8px; border-radius: 10px; font-size: 12px;
  border: 1px solid #39434f; background: #232a33; }
.badge.gut { border-color: #2ea043; color: #7ee787; }
.badge.warn { border-color: #d29922; color: #f2cc60; }
.badge.schlecht { border-color: #f85149; color: #ff9b95; }
main { --links: 230px; --rechts: clamp(300px, 30%, 420px); display: grid; grid-template-columns: var(--links) minmax(0, 1fr) var(--rechts); flex: 1; min-height: 0; grid-template-rows: minmax(0, 1fr); position: relative; }
main.ohne-liste { grid-template-columns: minmax(0, 1fr) var(--rechts); }
main.ohne-liste #links, main.ohne-liste #zieh-links { display: none; }
.zieher { position: absolute; top: 0; bottom: 0; width: 11px; z-index: 4; cursor: col-resize; touch-action: none; }
#zieh-links { left: calc(var(--links) - 6px); }
#zieh-rechts { right: calc(var(--rechts) - 6px); }
.zieher::after { content: ''; position: absolute; left: 4px; top: 0; bottom: 0; width: 3px; }
.zieher::before { content: ''; position: absolute; left: 3px; top: calc(50% - 18px); width: 5px; height: 36px; border-radius: 3px; background: #4a5663; z-index: 1; }
.zieher:hover::after, .zieher:focus-visible::after, .zieher.zieht::after { background: #1f6feb; }
.zieher:focus { outline: none; }
body.zieht { user-select: none; cursor: col-resize; }
.zone { display: flex; flex-direction: column; min-height: 0; }
.zonenkopf { padding: 8px 14px; border-bottom: 1px solid #2b333d; background: #181d23; }
.zonenkopf b { display: block; }
.scroll { flex: 1; overflow-y: auto; min-height: 0; }
#mitte { border-right: 1px solid #2b333d; }
#detail { padding: 4px 14px 16px; }
#chat { position: absolute; top: 0; right: 0; bottom: 0; width: var(--rechts); z-index: 3;
  background: #171c22; border-left: 1px solid #2b333d; flex-direction: column; display: none; }
#chat.offen { display: flex; }
#chat > p { padding: 0 14px; }
.chatkopf { display: flex; gap: 8px; align-items: center; padding: 9px 14px; border-bottom: 1px solid #2b333d; }
.chatkopf b { margin-right: auto; }
#chatlog { flex: 1; min-height: 0; overflow-y: auto; padding: 12px 14px; }
.nachricht { overflow-wrap: anywhere; margin: 6px 0 13px; line-height: 1.5; }
.nachricht.nutzer { white-space: pre-wrap; background: #1d3550; border-radius: 10px 10px 2px 10px; padding: 7px 11px; margin-left: 35px; }
.idee { display: block; width: 100%; text-align: left; margin: 6px 0; padding: 8px 10px; }
.idee:hover { border-color: #1f6feb; background: #1f2b3d; }
.eingabe { border-top: 1px solid #2b333d; padding: 11px 14px; max-height: 60%; overflow-y: auto; }
.eingabe textarea { min-height: 67px; display: block; resize: vertical; }
.eingabe .reihe { display: flex; gap: 8px; margin-top: 7px; }
.eingabe select { flex: 1; min-width: 0; font-size: 12px; }
.taten { font-size: 12px; color: #8a97a3; margin: 6px 0; }
.taten summary { font-weight: 400; margin: 0; }
.taten ul { margin: 4px 0; padding-left: 18px; }
.punkte { color: #f0883e; display: inline-block; margin-right: 6px; animation: puls 1.2s ease-in-out infinite; }
@keyframes puls { 50% { opacity: .25; } }
.anhang img { display: block; max-width: 100%; max-height: 180px; margin: 4px 0; }
.anhang { border: 1px solid #1f6feb; border-radius: 6px; padding: 6px 8px; margin: 6px 0; font-size: 12px; }
.zwei { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.leiste { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 6px 0; }
.leiste input { width: 180px; flex: 1; }
.ok { color: #7ee787; font-size: 12px; }
.schritt { display: inline-block; padding: 2px 10px; border-radius: 10px; color: #8a97a3; font-size: 13px; }
.schritt.jetzt { background: #1f6feb; color: #fff; }
.titelzeile { font-weight: 600; }
.wert { font-size: 20px; margin: 2px 0; overflow-wrap: anywhere; }
.wert.lang { font-size: 13px; }
.beleg { border-left: 3px solid #9a6b00; padding: 2px 8px; margin: 6px 0; font-size: 12px; overflow-wrap: anywhere; }
summary { cursor: pointer; margin: 14px 0 4px; font-weight: 600; }
#links { border-right: 1px solid #2b333d; }
.item { padding: 9px 14px; border-bottom: 1px solid #222a33; cursor: pointer; }
.item:hover, .item.aktiv { background: #1f2630; }
.item .titel { color: #9fb0c0; font-size: 12px; margin-top: 2px; }
h2 { font-size: 15px; margin: 18px 0 6px; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th, td { text-align: left; padding: 4px 8px; border-bottom: 1px solid #222a33; vertical-align: top; overflow-wrap: break-word; }
.aender { margin: 8px 0; overflow-wrap: anywhere; }
.aender .alt { color: #8a97a3; text-decoration: line-through; }
header { flex-wrap: wrap; }
th { color: #8a97a3; font-weight: 500; }
.box { border: 1px solid #39434f; border-radius: 8px; padding: 10px 12px; margin: 8px 0; background: #1b2027; }
.box.gleich { border-color: #d29922; }
.box.karte { border-color: #1f6feb; }
.klein { color: #8a97a3; font-size: 12px; }
.frage { border: 1px solid #1f6feb; border-radius: 12px; background: #1b2330; padding: 12px; margin: 10px 0; }
.frage .titelzeile { margin-bottom: 8px; white-space: pre-wrap; overflow-wrap: anywhere; }
.frage button { display: flex; gap: 10px; align-items: baseline; width: 100%; text-align: left; margin: 6px 0; padding: 8px 10px; }
.frage button:hover:not(:disabled) { border-color: #1f6feb; background: #1f2b3d; }
.frage button.gewaehlt { border-color: #2ea043; background: #17301f; opacity: 1; }
.taste { flex: none; min-width: 20px; text-align: center; border: 1px solid #39434f; border-radius: 5px; font-size: 12px; color: #9fb0c0; }
.empfohlen { flex: none; margin-left: auto; font-size: 11px; color: #7ee787; }
mark { background: #5a4a00; color: #fff; padding: 0 2px; }
.volltext { white-space: pre-wrap; overflow-wrap: anywhere; font-size: 14px; line-height: 1.55;
  background: #101419; padding: 12px 16px; }
mark.ziel { background: #9a6b00; outline: 2px solid #f2cc60; }
mark .zahl { background: #fff; color: #000; font-weight: 700; padding: 0 1px; }
mark.such { background: #1f4f8f; }
button { background: #232a33; color: #e6edf3; border: 1px solid #39434f; border-radius: 7px;
  padding: 5px 12px; cursor: pointer; }
button.primar { background: #1f6feb; border-color: #1f6feb; color: #fff; }
button:disabled { opacity: .5; cursor: default; }
input, textarea, select { background: #101419; color: #e6edf3; border: 1px solid #39434f;
  border-radius: 6px; padding: 4px 6px; width: 100%; font: inherit; }
label { display: block; margin: 6px 0 2px; color: #9fb0c0; font-size: 12px; }
.sperre { background: #3a2a00; border-bottom: 1px solid #d29922; padding: 8px 18px; display: none; }
.sperre.fertig { background: #12271a; border-bottom-color: #2ea043; }
a.knopf { display: inline-block; margin: 2px 6px 2px 0; padding: 4px 12px; border: 1px solid #39434f; border-radius: 7px;
  background: #232a33; color: #e6edf3; text-decoration: none; }
a.knopf.primar { background: #1f6feb; border-color: #1f6feb; color: #fff; margin-left: 8px; }
.fehler { color: #ff9b95; margin: 6px 0; }
"""

_JS = r"""
const $ = (s) => document.querySelector(s);
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = String(text); return e; }
async function api(url, body) {
  const opt = body === undefined ? {} : {method: 'POST',
    headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)};
  const r = await fetch(url, opt); let d = {}; try { d = await r.json(); } catch (e) {}
  d._status = r.status; return d;
}
const zahl = (v) => (v === null || v === undefined) ? '-' : (typeof v === 'number' ? String(Math.round(v * 1e4) / 1e4) : String(v));
const kurz = (v) => { const s = (typeof v === 'object' && v !== null) ? JSON.stringify(v) : zahl(v); return s.length > 160 ? s.slice(0, 157) + '...' : s; };
const BADGE = {human_approved: ['freigegeben', 'gut'], human_edited: ['bearbeitet', 'gut'],
  human_rejected: ['abgelehnt', 'schlecht'], offen: ['offen', 'warn']};
let aktiv = null;

async function status() {
  const s = await api('/api/copilot/status'); const p = $('#pool'); p.textContent = '';
  p.append(el('span', 'badge ' + (s.dirty ? 'warn' : 'gut'), s.dirty ? 'Pool: dirty' : 'Pool: sauber'),
    ' ', el('span', 'badge ' + (s.audit && s.audit.ok ? 'gut' : 'schlecht'),
      'Audit: ' + (s.audit ? s.audit.eintraege : '?') + ' Eintr.' + (s.audit && s.audit.ok ? '' : ' (Kette defekt)')),
    ' ', el('span', 'badge', 'offene Karten: ' + (s.offene_karten || 0)));
  const b = $('#sperre');
  b.textContent = '';
  const np = s.neupoolen || {};
  DIRTY = !!s.dirty;
  // Der zweite Teil erkennt den Zustand auch an einem Server ohne das Feld `nie_gerechnet`.
  ERST = !!s.nie_gerechnet || /^Eingaben fehlen.*FileNotFound/.test((np.ergebnis || {}).fehler || '');
  schritte();
  if (ERST) { await erstRechnen(b); b.style.display = 'block'; return; }
  if (s.export_gesperrt) {
    b.append(el('span', '', s.export_hinweis + ' '));
    const kn = el('button', 'primar', np.laeuft ? 'Rechnet ...' : 'Neu poolen'); kn.disabled = !!np.laeuft;
    kn.onclick = async () => { kn.disabled = true; const d = await api('/api/copilot/neupoolen', {}); if (!d.ok) kn.disabled = false; setTimeout(status, 1500); };
    b.append(kn);
  }
  const e = np.ergebnis, fertig = !np.laeuft && s.bericht;
  b.classList.toggle('fertig', !!fertig);
  if (fertig) {
    const w = s.bericht, wert = w.r !== null && w.r !== undefined ? ', r = ' + zahl(w.r) : w.g !== null && w.g !== undefined ? ', g = ' + zahl(w.g) : '';
    const link = (text, href, cls) => { const a = el('a', 'knopf ' + (cls || ''), text); a.href = href; return a; };
    const ansehen = link('Bericht ansehen', '/api/copilot/bericht', 'primar'); ansehen.target = '_blank';
    b.append(el('b', '', 'Fertig gerechnet: k = ' + zahl(w.k) + wert + '. '), ansehen,
      link('Als HTML laden', '/abschluss/metaanalyse_volltext.html'), link('Als Markdown laden', '/abschluss/metaanalyse_volltext.md'),
      el('div', 'klein', 'Alles ist gespeichert, du musst nichts mehr abschließen. Änderst du noch eine Studie, rechnest du danach neu.'
        + (e && (e.offene_studien || []).length ? ' Nicht im Ergebnis, weil noch offen: ' + e.offene_studien.join(', ') : '')));
  }
  if (e && !np.laeuft && !(e.ok && fertig)) {
    const t = e.ok ? ('Neu gepoolt: k = ' + zahl(e.k) + ', r = ' + zahl(e.r) + (e.sauber ? ' (Pool sauber)' : ' - bleibt gesperrt: ' + (e.gruende || []).join('; '))
      + ((e.offene_studien || []).length ? ' | nicht im Pool (offen): ' + e.offene_studien.join(', ') : ''))
      : ('Neu-Pooling gescheitert: ' + (e.fehler || ''));
    b.append(el('div', e.ok && e.sauber ? 'klein' : 'fehler', t));
  }
  b.style.display = (s.export_gesperrt || fertig || (e && !np.laeuft)) ? 'block' : 'none';
}

// Erste Berechnung eines wartenden Laufs: dieselbe Freigabe-Route wie auf der alten Seite.
// Danach ist die Pruefung beendet, deshalb erst mit Rueckfrage.
let RECHNET = false;
async function erstRechnen(b) {
  const studien = (await api('/api/copilot/liste')).studien || [];
  const offen = studien.filter((s) => (s.entscheidung || 'offen') === 'offen').length;
  const frei = studien.filter((s) => ['human_approved', 'human_edited'].includes(s.entscheidung)).length;
  b.textContent = '';
  b.append(el('span', '', frei + ' von ' + studien.length + ' Studien freigegeben' + (offen ? ', ' + offen + ' noch offen' : '')
    + '. Gerechnet wird erst, wenn du es startest. '));
  const f = el('form'); f.method = 'post'; f.action = '/freigeben'; f.style.display = 'inline';
  const kn = el('button', 'primar', RECHNET ? 'Rechnet ...' : 'Metaanalyse berechnen'); kn.disabled = RECHNET || !frei; f.append(kn);
  f.onsubmit = (e) => {
    if (!confirm('Mit ' + frei + ' freigegebenen Studien rechnen?' + (offen ? ' ' + offen + ' offene Studien fehlen dann.' : '')
      + ' Danach ist die Prüfung dieses Laufs beendet.')) { e.preventDefault(); return; }
    RECHNET = true; kn.disabled = true; kn.textContent = 'Rechnet ...'; };
  b.append(f);
}

async function liste() {
  const d = await api('/api/copilot/liste'); const box = $('#liste'); box.textContent = '';
  (d.studien || []).forEach((s) => {
    const it = el('div', 'item' + (s.pmcid === aktiv ? ' aktiv' : ''));
    const kopf = el('div'); kopf.append(el('b', '', s.pmcid + ' '));
    const bd = BADGE[s.entscheidung] || [s.entscheidung, ''];
    kopf.append(el('span', 'badge ' + bd[1], bd[0]));
    if (s.korrigiert) kopf.append(' ', el('span', 'badge warn', 'korrigiert'));
    if (s.gleichstand) kopf.append(' ', el('span', 'badge warn', 'Gleichstand ' + s.gleichstand));
    if (s.latent) kopf.append(' ', el('span', 'badge', 'latent'));
    it.append(kopf, el('div', '', 'r = ' + zahl(s.effect) + ', n = ' + zahl(s.n) + (s.zeilen > 1 ? ' (' + s.zeilen + ' Zeilen)' : '')),
      el('div', 'titel', s.titel));
    it.onclick = () => oeffne(s.pmcid); box.append(it);
  });
}

// ---------------------------------------------- Bausteine (ueberall dieselben)
function knopf(text, tun, cls) { const b = el('button', cls || '', text); b.onclick = tun; return b; }

// Jedes Zitat der Angaben und Karten laeuft hier durch: so hat jedes einen Sprungknopf.
function beleg(b, titel, gesucht) {
  titel = titel || b.titel;
  const box = el('div', 'beleg'); box.append(el('div', '', (titel ? titel + ': ' : '') + '"' + kurz(b.zitat) + '"'));
  if (b.von === null || b.von === undefined) box.append(el('div', 'fehler', 'Stelle im Text nicht gefunden'));
  else box.append(knopf(b.ungefaehr ? '↧ Zum Text (ungefähr)' : '↧ Zum Text', () => springe(b.von, b.bis, gesucht)));
  return box;
}

function block(titel, cls) { const k = el('div', 'box' + (cls ? ' ' + cls : '')); k.append(el('div', 'titelzeile', titel)); return k; }

function angabe(a) {
  const k = block(a.titel);
  k.append(el('div', 'wert' + (typeof a.wert === 'string' ? ' lang' : ''), zahl(a.wert)));
  if (a.hinweis) k.append(el('div', 'klein', a.hinweis));
  a.belege.forEach((b) => k.append(beleg(b, '', {art: a.schluessel, wert: a.wert})));
  if (!a.belege.length && !a.hinweis) k.append(el('div', 'klein', 'Kein Zitat hinterlegt.'));
  if (a.aenderbar) k.append(knopf('Ändern', () => FORM && FORM.zeige()));
  return k;
}

// Deutsche Namen fuer die Felder einer Karte.
const FELD = {effect: 'r', n: 'n', quote: 'Beleg für r', n_zitat: 'Beleg für n', entscheidung: 'Status',
  ablehnungsgrund: 'Ausschlusscode', notiz: 'Notiz', messung_notiz: 'Messnotiz'};
const lesbar = (feld, v) => feld === 'entscheidung' && BADGE[v] ? BADGE[v][0] : kurz(v);

function karte(a) {
  const k = block('Vorschlag: ' + (a.tool === 'update_study_row' ? 'Zeile ändern' : 'Studie ausschließen'), 'karte');
  a.diff.forEach((d) => { const z = el('div', 'aender'); z.append(el('b', '', FELD[d.feld] || d.feld),
    el('div', 'alt', lesbar(d.feld, d.alt)), el('div', '', 'neu: ' + lesbar(d.feld, d.neu))); k.append(z); });
  (a.belege || []).forEach((b) => k.append(beleg(b, b.titel, b.titel === 'Beleg' ? {art: 'r', wert: a.args.r} : {art: 'n', wert: a.args.n})));
  k.append(el('div', 'klein', 'Grund: ' + a.reason));
  const fehler = el('div', 'fehler'); const ja = knopf('Übernehmen', null, 'primar'); const nein = knopf('Verwerfen');
  const tu = async (was) => { ja.disabled = nein.disabled = true;
    const d = await api('/api/copilot/aktion/' + a.id + '/' + was, {});
    if (d.ok) { await alles(); } else { fehler.textContent = d.fehler || 'Fehler'; ja.disabled = nein.disabled = false; if (d.karte_status && d.karte_status !== 'offen') { setTimeout(alles, 1500); } } };
  ja.onclick = () => tu('uebernehmen'); nein.onclick = () => tu('verwerfen');
  k.append(ja, ' ', nein, fehler); return k;
}

async function karten() {
  const d = await api('/api/copilot/aktionen'); const box = $('#karten'); if (!box) return; box.textContent = '';
  const meine = (d.aktionen || []).filter((a) => a.pmcid === aktiv);
  meine.forEach((a) => box.append(karte(a)));
  KARTEN = meine.length; schritte();
}

// ------------------------------------------------------------ Schritte
let STUDIE = null, KARTEN = 0, DIRTY = false, ERST = false;
function schritte() {
  const box = $('#schritte'); box.textContent = '';
  if (!STUDIE) return;
  const offen = STUDIE.zeilen.filter((z) => (z.entscheidung || 'offen') === 'offen');
  const jetzt = KARTEN ? 2 : offen.length ? (offen.some((z) => z.korrigiert) ? 3 : 1) : DIRTY ? 4 : 0;
  ['1 Prüfen', '2 Ändern', '3 Freigeben', ERST ? '4 Berechnen' : '4 Neu poolen'].forEach((t, i) => box.append(el('span', 'schritt' + (i + 1 === jetzt ? ' jetzt' : ''), t)));
  if (!jetzt) box.append((STUDIE.alternativen || []).length
    ? el('span', 'badge warn', 'freigegeben, Alternativen ansehen') : el('span', 'ok', ' Studie erledigt'));
}

// ------------------------------------------------------------ Freigeben
function freigabe(d) {
  const box = el('div');
  d.zeilen.forEach((z) => {
    const e = z.entscheidung || 'offen'; const bd = BADGE[e] || [e, ''];
    const k = block('Freigabe' + (d.zeilen.length > 1 ? ' (Zeile ' + z.row_id + ')' : '')); box.append(k);
    k.append(el('span', 'badge ' + bd[1], bd[0]));
    if (z.ablehnungsgrund) k.append(' ', el('span', 'klein', z.ablehnungsgrund));
    if (e !== 'offen') return;
    k.append(el('div', 'klein', 'Stimmen r und n mit dem Text überein? Dann freigeben.'));
    const mehr = el('div'); const m = el('div', 'fehler');
    const sende = async (extra) => {
      const res = await api('/api/copilot/freigeben', Object.assign({row_id: z.row_id, erwartet: {effect: z.effect, n: z.n}}, extra));
      if (res.ok) { await alles(); return; }
      m.textContent = res.fehler || 'Fehler'; mehr.textContent = '';
      if (!res.sperre) return;
      (res.befunde || []).forEach((b) => mehr.append(el('div', 'klein', b.stufe + ': ' + b.text)));
      const g = el('input'); g.placeholder = 'Begründung (mindestens ' + res.min_zeichen + ' Zeichen)';
      mehr.append(g, knopf('Trotzdem freigeben', () => sende({trotz_befund: true, notiz: g.value})));
    };
    k.append(el('div'), knopf('Freigeben', () => sende({}), 'primar'), mehr, m);
  });
  return box;
}

// ------------------------------------------------------------ Volltext
let VT = {text: '', ziel: null, suche: null, markiert: ''};
let FORM = null, CHAT = null;

function zeichne(art) {
  const box = $('#volltext'); box.textContent = '';
  const marken = [[VT.ziel, 'ziel'], [VT.suche, 'such']].filter((m) => m[0]);
  // Ueberlappen beide, gewinnt das, wohin gerade gesprungen wird.
  if (marken.length === 2 && VT.suche[0] < VT.ziel[1] && VT.ziel[0] < VT.suche[1]) marken.splice(art === 'ziel' ? 1 : 0, 1);
  zeichneText(box, VT.text, marken.map(([b, cls]) => [b[0], b[1], cls]).sort((a, b) => a[0] - b[0]), VT.wert);
  const rahmen = $('#textrahmen'); const sprung = art && box.querySelector('mark.' + art);
  if (!sprung) return;
  rahmen.scrollTop += sprung.getBoundingClientRect().top - rahmen.getBoundingClientRect().top - 80;
  // Breite Tabelle: auch seitlich zum Wert.
  const wert = (art === 'ziel' && box.querySelector('.zahl')) || sprung; const tab = wert.closest('.vttab');
  if (tab) { const t = tab.getBoundingClientRect(), w = wert.getBoundingClientRect();
    if (w.right > t.right || w.left < t.left) tab.scrollLeft += w.left - t.left - t.width / 2; }
}

// Der Wert selbst wird im Zitat hervorgehoben: Alternativen teilen sich oft eine Tabellenzeile.
function springe(von, bis, gesucht) {
  if (!VT.text) return;
  VT.ziel = [von, bis]; VT.wert = null;
  const m = gesucht ? muster(gesucht.art, Number(gesucht.wert)) : null;
  const treffer = m && m.exec(VT.text.slice(von, bis));
  if (treffer) VT.wert = [von + treffer.index, von + treffer.index + treffer[0].length];
  zeichne('ziel');
}

function finde(q) {
  if (!q) return false;
  const klein = VT.text.toLowerCase(), k = q.toLowerCase();
  const ab = VT.suche ? VT.suche[0] + 1 : 0;
  let i = klein.indexOf(k, ab); if (i < 0 && ab) i = klein.indexOf(k);
  if (i < 0) return false;
  VT.suche = [i, i + q.length]; zeichne('such'); return true;
}

// Aus der Markierung wird der Beleg: zu kurze oder mehrfach vorkommende Stellen
// wachsen um ihre Zeile (notfalls die Nachbarzeilen), bis sie eindeutig sind.
// Sonst zeigte der Sprungknopf die falsche Stelle.
function belegAus(von, bis) {
  const t = VT.text; let a = von, b = bis;
  let za = t.lastIndexOf('\n', von - 1) + 1, ze = t.indexOf('\n', bis); if (ze < 0) ze = t.length;
  const einmal = (s) => t.indexOf(s) === t.lastIndexOf(s);
  const tief = (i) => { const c = t.charCodeAt(i); return c >= 0xDC00 && c <= 0xDFFF; };
  while (b - a < 20 || !einmal(t.slice(a, b).trim())) {
    if (a <= za && b >= ze) {
      if (za === 0 && ze === t.length) break;
      za = za > 1 ? t.lastIndexOf('\n', za - 2) + 1 : 0;
      const n = t.indexOf('\n', ze + 1); ze = n < 0 ? t.length : n;
    }
    a = Math.max(za, a - 10); b = Math.min(ze, b + 10);
    if (tief(a)) a -= 1; if (tief(b)) b += 1;
  }
  return t.slice(a, b).trim();
}

document.addEventListener('selectionchange', () => {
  const box = $('#volltext'); const s = window.getSelection();
  if (!box || !s.rangeCount || s.isCollapsed) return;
  const r = s.getRangeAt(0);
  if (!box.contains(r.startContainer) || !box.contains(r.endContainer)) return;
  VT.markiert = r.toString().trim();
  const davor = document.createRange(); davor.setStart(box, 0); davor.setEnd(r.startContainer, r.startOffset);
  const roh = r.toString(); const von = davor.toString().length + (roh.length - roh.trimStart().length);
  VT.bereich = [von, von + VT.markiert.length];
  $('#markiert').textContent = 'Markiert: ' + kurz(VT.markiert);
});

// Die Werkzeugleiste ueber dem Text steht fest im Seitengeruest.
function werkzeugleiste() {
  const info = $('#markiert');
  document.querySelectorAll('[data-markiert]').forEach((b) => {
    b.onmousedown = (e) => e.preventDefault();
    b.onclick = () => {
      if (!VT.markiert) { info.textContent = 'Erst im Volltext eine Stelle markieren.'; return; }
      const ziel = b.dataset.markiert;
      if (ziel === 'chat') { if (CHAT) CHAT.haenge(VT.markiert); }
      else if (FORM) FORM.setze(ziel, belegAus(VT.bereich[0], VT.bereich[1]));
      else info.textContent = 'Bei dieser Studie ist keine Änderung möglich.';
    };
  });
  const suche = $('#suche');
  const such = () => { if (!finde(suche.value)) info.textContent = 'Nicht gefunden: ' + suche.value; };
  $('#weiter').onclick = such; suche.onkeydown = (e) => { if (e.key === 'Enter') such(); };
}

async function volltext(pmcid) {
  const vt = $('#volltext'); vt.textContent = 'Lädt ...'; $('#markiert').textContent = 'Noch nichts markiert.';
  const d = await api('/api/copilot/volltext/' + encodeURIComponent(pmcid));
  if (pmcid !== aktiv) return;
  if (d.fehler) { vt.textContent = d.fehler; return; }
  VT.text = d.vor + d.beleg + d.nach;
  VT.ziel = d.beleg ? [d.vor.length, d.vor.length + d.beleg.length] : null;
  $('#textrahmen').scrollTop = 0; zeichne('ziel');
}

// ------------------------------------------------------------ Werte von Hand
const zahlR = (s) => Number(String(s).trim().replace(/[\u2212\u2013]/g, '-').replace(',', '.'));
// Suchmuster fuer einen gedruckten Wert ('r' oder 'n'); null, wenn keiner moeglich ist.
function muster(art, v) {
  if (art === 'n') return Number.isInteger(v) ? new RegExp('(?<!\\d)(?<!\\d[.,])' + v + '(?!\\d)(?![.,]\\d)') : null;
  if (art !== 'r' || !Number.isFinite(v) || v === 0 || Math.abs(v) >= 1) return null;
  const z = Math.abs(v).toFixed(4).split('.')[1].replace(/0+$/, '');
  const vz = v < 0 ? '[-\\u2212\\u2013]\\s*' : '(?<![-\\u2212\\u2013\\d])(?<![-\\u2212\\u2013]\\s)';
  return new RegExp(vz + '0?[.,\\u00b7]' + z + '0*(?!\\d)');
}
const passt = (art, v, q) => { const m = muster(art, v); return !!m && m.test(q); };
const rImZitat = (r, q) => passt('r', r, q), nImZitat = (n, q) => passt('n', n, q);

// Formular "Wert ändern": zu Beginn verborgen, geoeffnet durch Ändern, Wählen
// oder eine Markierung. Es steht rechts neben dem Text.
function formular(d) {
  const box = block('Wert ändern', 'karte'); box.style.display = 'none';
  const z = d.zeilen[0];
  const feld = (ziel, label, wert) => { const h = el('div'); const i = el('input'); if (wert !== undefined && wert !== null) i.value = wert; h.append(el('label', '', label), i); ziel.append(h); return i; };
  const oben = el('div', 'zwei'); box.append(oben);
  const r = feld(oben, 'r (wie gedruckt)', z.effect), n = feld(oben, 'n', z.n);
  const zitate = {r: '', n: ''};
  const belegfeld = (wofuer, label) => {
    const h = el('div'); box.append(el('label', '', label), h);
    return async () => {
      const zitat = zitate[wofuer]; h.textContent = '';
      if (!zitat) { h.append(el('div', 'klein', 'Im Text markieren, dann "Als Beleg für ' + wofuer + '".')); return; }
      const s = await api('/api/copilot/stelle', {pmcid: d.pmcid, zitat: zitat});
      if (zitat !== zitate[wofuer]) return;
      h.textContent = ''; h.append(beleg(s), knopf('Beleg für ' + wofuer + ' löschen', () => setze(wofuer, '')));
    };
  };
  const maleR = belegfeld('r', 'Beleg für r');
  const alt = el('div', 'leiste'); if (z.quote) alt.append(knopf('Bisherigen Beleg verwenden', () => setze('r', z.quote))); box.append(alt);
  const maleN = belegfeld('n', 'Beleg für n (nur nötig, wenn n neu ist und nicht im Beleg für r steht)');
  const g = feld(box, 'Grund', '');
  const mehr = el('details'); mehr.append(el('summary', 'klein', 'Messnotiz (optional)')); box.append(mehr);
  const x = feld(mehr, 'Messung X', ''), y = feld(mehr, 'Messung Y', '');
  const stand = el('div'); const m = el('div', 'fehler'); const b = knopf('Karte erzeugen', null, 'primar');
  box.append(stand, b, ' ', knopf('Abbrechen', () => { box.style.display = 'none'; }), m);
  const nNeu = () => Number(n.value) !== z.n;
  function pruefe() {
    const rv = zahlR(r.value), nv = Number(n.value); const fehlt = [];
    if (!zitate.r) fehlt.push('Beleg für r markieren');
    else if (!rImZitat(rv, zitate.r)) fehlt.push('r = ' + r.value + ' steht nicht im Beleg');
    if (zitate.n && !nImZitat(nv, zitate.n)) fehlt.push('n = ' + n.value + ' steht nicht im Beleg für n');
    else if (nNeu() && !zitate.n && !nImZitat(nv, zitate.r)) fehlt.push('Stelle mit n = ' + n.value + ' markieren');
    if (!g.value.trim()) fehlt.push('Grund angeben');
    stand.className = fehlt.length ? 'klein' : 'ok';
    stand.textContent = fehlt.length ? 'Noch offen: ' + fehlt.join(' · ') : 'Wert und Beleg passen zusammen.';
    b.disabled = fehlt.length > 0;
  }
  function setze(wofuer, text) { zitate[wofuer] = text; (wofuer === 'r' ? maleR : maleN)(); pruefe(); }
  const zeige = () => { box.style.display = 'block'; box.scrollIntoView({block: 'nearest'}); };
  [r, n, g].forEach((i) => { i.oninput = pruefe; });
  b.onclick = async () => {
    const args = {pmcid: d.pmcid, r: Math.round(zahlR(r.value) * 1e4) / 1e4, n: Number(n.value), measure_x: x.value, measure_y: y.value, source_quote: zitate.r, reason: g.value};
    if (zitate.n) args.n_quote = zitate.n;
    const res = await api('/api/copilot/aktion', {tool: 'update_study_row', args: args});
    m.textContent = res.ok ? '' : (res.fehler || 'abgelehnt');
    if (res.ok) { box.style.display = 'none'; await karten(); await status(); $('#karten').scrollIntoView({block: 'nearest'}); } };
  FORM = {zeige: zeige,
    setze: (wofuer, text) => { setze(wofuer, text); zeige(); $('#markiert').textContent = 'Als Beleg für ' + wofuer + ' übernommen (rechts).'; },
    waehle: (a) => { r.value = a.r; if (a.n !== null && a.n !== undefined) n.value = a.n;
      setze('r', a.belege.length ? a.belege[0].zitat : ''); zeige(); }};
  setze('r', ''); setze('n', ''); return box;
}

function alternative(a) {
  const k = block('Alternative (Gleichstand)', 'gleich');
  k.append(el('div', 'wert', 'r = ' + zahl(a.r) + (a.n === null || a.n === undefined ? '' : ', n = ' + zahl(a.n))));
  k.append(el('div', 'klein', a.text + (a.latent ? ' (Hinweis: latent)' : '')));
  a.belege.forEach((b) => k.append(beleg(b, '', {art: 'r', wert: a.r})));
  if (a.waehlbar) k.append(knopf('Wählen', () => FORM && FORM.waehle(a)));
  return k;
}

function ausschluss(d) {
  const f = el('details'); f.append(el('summary', '', 'Studie ausschließen'));
  const box = el('div', 'box'); f.append(box);
  const cs = el('select'); ['falsche_population', 'falsches_konstrukt', 'veraenderungswert', 'interventionseffekt', 'dublette_stichprobe', 'keine_primaerstudie', 'andere_fragestellung', 'kein_beleg', 'sonstiges'].forEach((c) => cs.append(Object.assign(el('option', '', c), {value: c})));
  const g = el('input'); const m = el('div', 'fehler');
  const b = knopf('Ausschluss-Karte erzeugen', async () => { const res = await api('/api/copilot/aktion', {tool: 'exclude_study', args: {pmcid: d.pmcid, exclusion_code: cs.value, reason: g.value}});
    m.textContent = res.ok ? '' : (res.fehler || 'abgelehnt'); await karten(); await status(); });
  box.append(el('label', '', 'Ausschlusscode'), cs, el('label', '', 'Grund für den Ausschluss'), g, el('div'), b, m); return f;
}

// ------------------------------------------------------------ Studie
async function oeffne(pmcid) {
  const neu = pmcid !== aktiv; aktiv = pmcid;
  const d = await api('/api/copilot/studie/' + encodeURIComponent(pmcid));
  if (pmcid !== aktiv) return;
  const out = $('#detail'); out.textContent = ''; FORM = null; STUDIE = null; KARTEN = 0;
  if (neu) VT = {text: '', ziel: null, suche: null, markiert: ''};
  if (d.fehler) { out.append(el('div', 'fehler', d.fehler)); schritte(); return; }
  STUDIE = d;
  $('#studienkopf').textContent = d.pmcid + (d.jahr ? ' (' + d.jahr + ')' : '') + ': ' + (d.titel || '');
  out.append(Object.assign(el('div'), {id: 'karten'}));
  if (d.zeilen.length === 1) out.append(formular(d));
  else out.append(el('div', 'klein', 'Diese Studie hat ' + d.zeilen.length + ' Zeilen: hier ist nur Freigabe oder Ausschluss möglich.'));
  d.angaben.forEach((a) => out.append(angabe(a)));
  out.append(freigabe(d));
  if (!d.regel_v.verfuegbar) out.append(el('div', 'klein', 'Gleichstand nicht berechnet: ' + d.regel_v.hinweis));
  d.alternativen.forEach((a) => out.append(alternative(a)));
  out.append(ausschluss(d));
  const v = el('details'); v.append(el('summary', '', 'Verworfene Zeilen dieser Studie (' + d.verworfen_gesamt + ')'));
  const tv = el('table'); d.verworfen.forEach((x) => { const r = el('tr'); [x.id, x.outcome, x.grund].forEach((y) => r.append(el('td', '', y))); tv.append(r); }); v.append(tv); out.append(v);
  if (neu) { out.parentElement.scrollTop = 0; await volltext(pmcid); }
  await chat(d.pmcid); await karten(); await liste();
}

// ------------------------------------------------------------ Chat
// Studienliste einklappen: mehr Platz fuer den Volltext. Die Wahl bleibt gemerkt.
function zeigeListe(an) {
  $('main').classList.toggle('ohne-liste', !an);
  $('#listenknopf').textContent = an ? 'Studien ausblenden' : 'Studien einblenden';
  localStorage.setItem('copilot_liste', an ? '1' : '0');
}

function zeigeChat(an) {
  $('#chat').classList.toggle('offen', an);
  $('#chatknopf').textContent = an ? 'Chat schließen' : 'Chat öffnen';
  localStorage.setItem('copilot_chat', an ? '1' : '0');
  const log = $('#chatlog'); if (an && log) log.scrollTop = log.scrollHeight;
}

async function chat(pmcid) {
  const v = await api('/api/copilot/verlauf/' + encodeURIComponent(pmcid));
  if (pmcid !== aktiv) return;
  const box = $('#chat'); box.textContent = '';
  const kopf = el('div', 'chatkopf'); const zu = el('button', '', 'Schließen'); zu.onclick = () => zeigeChat(false);
  kopf.append(el('b', '', 'Chat zu ' + pmcid), zu);
  const log = el('div'); log.id = 'chatlog'; box.append(kopf, log);
  const unten = () => { log.scrollTop = log.scrollHeight; };
  const zeige = (rolle, text) => { let t = text || '';
    if (rolle !== 'nutzer' && t.startsWith('{')) { try { t = JSON.parse(t).antwort || t; } catch (e) {} }
    const m = el('div', 'nachricht ' + (rolle === 'nutzer' ? 'nutzer' : 'md'), rolle === 'nutzer' ? t : '');
    if (rolle !== 'nutzer') markdown(m, t);
    log.append(m); unten(); return m; };
  // Was gerade passiert und was passiert ist: aufklappbare Liste echter Schritte.
  const taten = () => {
    const box = el('details', 'taten'); const kopf = el('summary'); const liste = el('ul');
    const punkte = el('span', 'punkte', '•••'); const jetzt = el('span', '', 'Startet'); const zeit = el('span');
    kopf.append(punkte, jetzt, zeit); box.append(kopf, liste); log.append(box);
    const start = Date.now(); const uhr = setInterval(() => { zeit.textContent = ' ' + Math.round((Date.now() - start) / 1000) + ' s'; }, 500);
    return {
      schritt: (t) => { jetzt.textContent = t; liste.append(el('li', '', t)); unten(); },
      ende: (dauer) => { clearInterval(uhr); punkte.remove(); const n = liste.children.length;
        jetzt.textContent = n + (n === 1 ? ' Schritt' : ' Schritte'); zeit.textContent = dauer ? ', ' + dauer + ' s' : ''; }};
  };
  // Fragefenster: Antworten zum Anklicken (oder Ziffer 1-4), sonst unten frei antworten.
  let offeneFrage = null;
  const zeigeFrage = (f) => {
    const k = el('div', 'frage'); k.append(markdown(el('div', 'titelzeile md'), f.frage));
    const knoepfe = f.optionen.map((o, i) => { const b = el('button'); b.append(el('span', 'taste', i + 1), inline(el('span', 'md'), o));
      if (f.empfohlen === i + 1) b.append(el('span', 'empfohlen', 'empfohlen'));
      b.onclick = () => { if (ok.disabled) return; b.classList.add('gewaehlt'); knoepfe.forEach((x) => { x.disabled = true; });
        offeneFrage = null; feld.value = o; ok.click(); };
      k.append(b); return b; });
    k.append(el('div', 'klein', 'Oder unten selbst antworten.')); log.append(k); offeneFrage = knoepfe; unten(); };
  document.onkeydown = (e) => { if (!offeneFrage || !$('#chat').classList.contains('offen') || e.ctrlKey || e.altKey || e.metaKey) return;
    if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && (e.target !== feld || feld.value)) return;
    const b = offeneFrage['1234'.indexOf(e.key)]; if (b) { e.preventDefault(); b.click(); } };
  (v.verlauf || []).forEach((m) => {
    if (m.schritte) { const t = taten(); m.schritte.forEach(t.schritt); t.ende(m.dauer_s); }
    zeige(m.rolle, m.inhalt); });
  const letzte = (v.verlauf || []).slice(-1)[0];
  let stelle = '';
  const anhang = el('div');
  const haenge = (text) => { stelle = text; anhang.textContent = '';
    if (!text) return;
    const a = el('div', 'anhang', 'Markierte Stelle: ' + kurz(text) + ' '); const weg = el('button', '', 'entfernen');
    weg.onclick = () => haenge(''); a.append(weg); anhang.append(a); };
  // Eingefuegtes Bild (Strg+V): grosse Bilder werden verkleinert, gespeichert wird keines.
  let bild = '';
  const bildbox = el('div');
  const setzeBild = (url) => { bild = url; bildbox.textContent = '';
    if (!url) return;
    const a = el('div', 'anhang', 'Eingefügtes Bild'); const img = el('img'); img.src = url;
    const weg = el('button', '', 'Bild entfernen'); weg.onclick = () => setzeBild('');
    a.append(img, weg); bildbox.append(a); };
  const lies = (datei) => { const l = new FileReader(); l.onload = () => { const img = new Image();
    img.onload = () => { const f = Math.min(1, 1600 / Math.max(img.width, img.height));
      const c = document.createElement('canvas'); c.width = Math.round(img.width * f); c.height = Math.round(img.height * f);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); setzeBild(c.toDataURL('image/png')); };
    img.src = l.result; }; l.readAsDataURL(datei); };
  box.onpaste = (e) => { const i = [...(e.clipboardData || {items: []}).items].find((x) => x.type.startsWith('image/'));
    if (i) { e.preventDefault(); lies(i.getAsFile()); } };
  CHAT = {haenge: (text) => { zeigeChat(true); haenge(text); feld.focus(); }};
  const feld = el('textarea'); feld.rows = 3; feld.placeholder = 'Was soll ich bei dieser Studie tun? Enter sendet, Umschalt+Enter macht eine neue Zeile, Strg+V fügt ein Bild ein.'; feld.setAttribute('aria-label', 'Nachricht'); feld.maxLength = 2000;
  const wahl = el('select'); wahl.setAttribute('aria-label', 'Modell');
  __MODELLE__.forEach(([name, bild]) => wahl.append(Object.assign(
    el('option', '', name + (bild ? ' (multimodal)' : ' (nicht multimodal)')), {value: name})));
  wahl.value = localStorage.getItem('copilot_modell') || 'gwdg/qwen3.8-27b';
  wahl.onchange = () => localStorage.setItem('copilot_modell', wahl.value);
  const ok = el('button', 'primar', 'Senden'); const fehler = el('div', 'fehler'); const hinweis = el('div', 'klein');
  feld.onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); if (!ok.disabled) ok.click(); } };
  ok.onclick = async () => { const text = feld.value.trim() || (bild ? 'Was zeigt das Bild zu dieser Studie?' : stelle ? 'Was sagt die markierte Stelle zu dieser Studie?' : ''); if (!text) return;
    ok.disabled = true; fehler.textContent = ''; hinweis.textContent = ''; offeneFrage = null;
    log.querySelectorAll('.frage button').forEach((x) => { x.disabled = true; });
    if (ideen) ideen.remove();
    zeige('nutzer', text + (stelle ? ' [Markierung: ' + kurz(stelle) + ']' : '') + (bild ? ' [Bild]' : ''));
    feld.value = '';
    const t = taten(); let antwort = null, bisher = '', geplant = 0, fertig = false, d = {ok: false, fehler: 'Verbindung abgebrochen'};
    const ereignis = (e) => {
      if (e.typ === 'schritt') t.schritt(e.text);
      else if (e.typ === 'text') { if (!antwort) antwort = zeige('modell', ''); bisher += e.text;
        if (!geplant) geplant = setTimeout(() => { geplant = 0; if (!fertig) { antwort.textContent = ''; markdown(antwort, bisher); unten(); } }, 60); }
      else if (e.typ === 'ende') d = e; };
    try {
      const res = await fetch('/api/copilot/frage', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({pmcid: pmcid, text: text, zitat: stelle, bild: bild, modell: wahl.value, strom: true})});
      if (!(res.headers.get('Content-Type') || '').includes('ndjson')) d = await res.json();
      else {
        const leser = res.body.getReader(), dekoder = new TextDecoder(); let rest = '';
        for (;;) { const {done, value} = await leser.read(); if (done) break;
          rest += dekoder.decode(value, {stream: true}); const zeilen = rest.split('\n'); rest = zeilen.pop();
          zeilen.filter(Boolean).forEach((z) => ereignis(JSON.parse(z))); }
      }
    } catch (e) { d = {ok: false, fehler: 'Verbindung abgebrochen: ' + e.message}; }
    fertig = true; clearTimeout(geplant);
    if (antwort) { antwort.textContent = ''; markdown(antwort, d.ok ? d.antwort : bisher); }
    t.ende(d.dauer_s); hinweis.textContent = ''; ok.disabled = false;
    if (!d.ok) { if (!feld.value) feld.value = text; fehler.textContent = d.fehler || 'Fehler'; return; }
    feld.value = ''; haenge(''); setzeBild('');
    if (!antwort) zeige('modell', d.antwort); unten();
    hinweis.textContent = d.dauer_s + ' s, ' + d.tokens + ' Tokens, ' + (d.karten || []).length + ' Karte(n)' + (d.bild_modell ? ' · Bild gelesen von ' + d.bild_modell : '');
    (d.abgelehnt || []).forEach((a) => log.append(el('div', 'fehler', 'Vom System abgelehnt (' + a.tool + '): ' + a.grund)));
    (d.vorschlaege || []).forEach((vs) => { const b = el('div', 'box'); b.append(el('div', 'klein', 'Code-Vorschlag: ' + vs.title + ' - ' + vs.description));
      const kn = el('button', '', 'Als Notiz speichern'); kn.onclick = async () => { const r = await api('/api/copilot/vorschlag', vs); kn.textContent = r.ok ? 'gespeichert: ' + r.datei : (r.fehler || 'Fehler'); kn.disabled = true; }; b.append(kn); log.append(b); });
    if ((d.ausgefuehrt || []).length) { await alles(); return; }
    if (d.frage) zeigeFrage(d.frage);
    await karten(); await status(); };
  const ideen = (v.verlauf || []).length ? null : el('div');
  if (ideen) { ideen.append(el('p', 'klein', 'Sag mir, was ich tun soll. Ich prüfe die Studie, ändere Werte mit Beleg aus dem Text, gebe frei oder schließe aus.'));
    ['Stimmen r und n mit dem Text überein?', 'Gibt es im Text einen passenderen Wert für unsere Frage?'].forEach((t) => {
      const b = el('button', 'idee', t); b.onclick = () => { if (ok.disabled) return; feld.value = t; ok.click(); }; ideen.append(b); });
    log.append(ideen); }
  const eingabe = el('div', 'eingabe'), reihe = el('div', 'reihe'); reihe.append(wahl, ok);
  eingabe.append(anhang, bildbox, feld, reihe, hinweis, fehler); box.append(eingabe); unten();
  if (letzte && letzte.frage) zeigeFrage(letzte.frage);
}

// Trennlinien: ziehen, Pfeiltasten oder Doppelklick (Ausgangsbreite). Die Breite bleibt gemerkt.
const BREITE = {links: [150, 1], rechts: [260, -1]}; const MITTE_MIN = 260;
function breite(seite) { const z = $('#' + seite); return z.offsetParent === null ? 0 : z.getBoundingClientRect().width; }
// Merkt sich die Lesestelle im Volltext; der Rueckgabewert stellt sie nach dem Umbruch wieder her.
function lesestelle() {
  const f = $('#textrahmen'); const b = f.getBoundingClientRect(); const y = (e) => e.getBoundingClientRect().top;
  let a = f.querySelector('mark.ziel');
  if (!a || y(a) < b.top || y(a) > b.bottom) {
    const p = document.caretPositionFromPoint ? document.caretPositionFromPoint(b.left + 30, b.top + 30) : null;
    if (!p || !f.contains(p.offsetNode)) return () => {};
    a = document.createRange(); a.setStart(p.offsetNode, p.offset);
    if (p.offsetNode.length > p.offset) a.setEnd(p.offsetNode, p.offset + 1); }
  const vorher = y(a); return () => { f.scrollTop += y(a) - vorher; };
}
function setzeBreite(seite, px, merken, zurueck = lesestelle()) {
  const platz = $('main').clientWidth - breite(seite === 'links' ? 'rechts' : 'links') - MITTE_MIN;
  const w = Math.round(Math.max(BREITE[seite][0], Math.min(px, platz)));
  $('main').style.setProperty('--' + seite, w + 'px'); zurueck();
  if (merken) localStorage.setItem('copilot_breite_' + seite, w);
}
function gemerkteBreiten() { ['rechts', 'links'].forEach((s) => {
  const w = parseInt(localStorage.getItem('copilot_breite_' + s), 10); if (w && breite(s)) setzeBreite(s, w); }); }
function zieher(seite) {
  const g = $('#zieh-' + seite); const richtung = BREITE[seite][1]; let start = null;
  g.onpointerdown = (e) => { if (e.button) return; e.preventDefault(); g.focus(); g.setPointerCapture(e.pointerId);
    start = [e.clientX, breite(seite), false, lesestelle()]; g.classList.add('zieht'); document.body.classList.add('zieht'); };
  g.onpointermove = (e) => { if (!start) return; const d = (e.clientX - start[0]) * richtung;
    if (d) start[2] = true; if (start[2]) setzeBreite(seite, start[1] + d, false, start[3]); };
  g.onpointerup = g.onpointercancel = () => { if (!start) return; if (start[2]) setzeBreite(seite, breite(seite), true);
    start = null; g.classList.remove('zieht'); document.body.classList.remove('zieht'); };
  g.ondblclick = () => { const zurueck = lesestelle(); $('main').style.removeProperty('--' + seite); zurueck(); localStorage.removeItem('copilot_breite_' + seite); };
  g.onkeydown = (e) => { const d = {ArrowLeft: -24, ArrowRight: 24}[e.key]; if (d) { e.preventDefault(); setzeBreite(seite, breite(seite) + d * richtung, true); } };
}
zieher('links'); zieher('rechts'); window.addEventListener('resize', gemerkteBreiten);

async function alles() { await status(); await liste(); if (aktiv) await oeffne(aktiv); }
$('#chatknopf').onclick = () => zeigeChat(!$('#chat').classList.contains('offen'));
zeigeChat(localStorage.getItem('copilot_chat') !== '0'); werkzeugleiste();
$('#listenknopf').onclick = () => { zeigeListe($('main').classList.contains('ohne-liste')); gemerkteBreiten(); };
zeigeListe(localStorage.getItem('copilot_liste') !== '0'); gemerkteBreiten();
alles(); setInterval(status, 15000);
"""


def _zone(kennung: str, frage: str, hilfe: str, kopf: str, inhalt: str) -> str:
    """Jeder Bereich hat dieselbe Form: ein Name, eine Frage, dann der Inhalt."""
    return ("<section class=\"zone\" id=\"%s\"><div class=\"zonenkopf\"><b>%s</b>"
            "<span class=\"klein\">%s</span>%s</div>%s</section>"
            % (kennung, frage, hilfe, kopf, inhalt))


_WERKZEUGE = ("<div class=\"leiste\"><button data-markiert=\"r\">Als Beleg für r</button>"
              "<button data-markiert=\"n\">Als Beleg für n</button>"
              "<button data-markiert=\"chat\">An den Chat</button></div>"
              "<div class=\"leiste\"><input id=\"suche\" placeholder=\"Im Text suchen\">"
              "<button id=\"weiter\">Weitersuchen</button></div>"
              "<div class=\"klein\" id=\"markiert\"></div>")


def seite(lauf: str = "") -> str:
    zonen = (
        _zone("links", "Studien", "Was ist noch offen?", "",
              "<div class=\"scroll\" id=\"liste\"></div>")
        + _zone("mitte", "Volltext", "Wo steht es? <span id=\"studienkopf\"></span>",
                _WERKZEUGE, "<div class=\"scroll\" id=\"textrahmen\"><div class=\"volltext\" "
                "id=\"volltext\">Studie links wählen.</div></div>")
        + _zone("rechts", "Angaben", "Stimmt es? Erst prüfen, dann freigeben.", "",
                "<div class=\"scroll\"><div id=\"detail\"></div></div>"))
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>Copilot-Review</title><style>%s</style></head><body>"
            "<header><button id=\"listenknopf\">Studien ausblenden</button><h1>Copilot-Review</h1><span class=\"klein\">%s</span>"
            "<span id=\"schritte\"></span><span id=\"pool\"></span>"
            "<button id=\"chatknopf\">Chat öffnen</button><a href=\"/\">Alte Review-Seite</a></header>"
            "<div class=\"sperre\" id=\"sperre\"></div>"
            "<main>%s<aside id=\"chat\"><p class=\"klein\">Studie links wählen, um zu chatten.</p>"
            "</aside><div class=\"zieher\" id=\"zieh-links\" role=\"separator\" aria-orientation=\"vertical\" "
            "tabindex=\"0\" aria-label=\"Breite der Studienliste\" title=\"Ziehen: Breite. Doppelklick: zurück\"></div>"
            "<div class=\"zieher\" id=\"zieh-rechts\" role=\"separator\" aria-orientation=\"vertical\" "
            "tabindex=\"0\" aria-label=\"Breite von Chat und Angaben\" title=\"Ziehen: Breite. Doppelklick: zurück\"></div></main><script>%s</script></body></html>"
            % (_CSS + formatierung.CSS, html.escape(lauf or ""), zonen,
               formatierung.JS + _JS.replace("__MODELLE__", json.dumps(list(MODELLE)))))


__all__ = ["seite"]
