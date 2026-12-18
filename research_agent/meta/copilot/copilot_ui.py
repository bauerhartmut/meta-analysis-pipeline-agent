"""Seite `/copilot`: links die Studienliste, rechts Detail und Aktionskarten.

Rechts daneben der Chat (ein- und ausklappbar). Alle Texte aus Daten werden mit `textContent` gesetzt, auch
der Volltext (die <mark>-Elemente entstehen im Browser). Werte von Hand brauchen
eine im Volltext markierte Stelle; geschrieben wird weiter nur ueber Karten.
"""
from __future__ import annotations

import html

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
main { display: grid; grid-template-columns: 270px minmax(0, 1fr) clamp(270px, 28%, 420px); flex: 1; min-height: 0; grid-template-rows: minmax(0, 1fr); }
main.ohne-chat { grid-template-columns: 270px minmax(0, 1fr); }
main.ohne-chat #chat { display: none; }
#chat { border-left: 1px solid #2b333d; padding: 12px 14px; overflow-y: auto; }
#chatlog { margin: 8px 0; }
.anhang { border: 1px solid #1f6feb; border-radius: 6px; padding: 6px 8px; margin: 6px 0; font-size: 12px; }
.zwei { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
.leiste { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin: 6px 0; }
.leiste input { width: 180px; }
.ok { color: #7ee787; font-size: 12px; }
summary { cursor: pointer; margin: 14px 0 4px; font-weight: 600; }
#liste { border-right: 1px solid #2b333d; overflow-y: auto; }
.item { padding: 9px 14px; border-bottom: 1px solid #222a33; cursor: pointer; }
.item:hover, .item.aktiv { background: #1f2630; }
.item .titel { color: #9fb0c0; font-size: 12px; margin-top: 2px; }
#detail { padding: 16px 22px; overflow-y: auto; }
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
mark { background: #5a4a00; color: #fff; padding: 0 2px; }
.volltext { white-space: pre-wrap; font-family: ui-monospace, monospace; font-size: 12px;
  background: #101419; padding: 10px; border-radius: 6px; max-height: 420px; overflow-y: auto; }
mark.such { background: #1f4f8f; }
button { background: #232a33; color: #e6edf3; border: 1px solid #39434f; border-radius: 7px;
  padding: 5px 12px; cursor: pointer; }
button.primar { background: #1f6feb; border-color: #1f6feb; color: #fff; }
button:disabled { opacity: .5; cursor: default; }
input, textarea, select { background: #101419; color: #e6edf3; border: 1px solid #39434f;
  border-radius: 6px; padding: 4px 6px; width: 100%; font: inherit; }
label { display: block; margin: 6px 0 2px; color: #9fb0c0; font-size: 12px; }
.sperre { background: #3a2a00; border-bottom: 1px solid #d29922; padding: 8px 18px; display: none; }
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
  if (s.export_gesperrt) {
    b.append(el('span', '', s.export_hinweis + ' '));
    const kn = el('button', 'primar', np.laeuft ? 'Rechnet ...' : 'Neu poolen'); kn.disabled = !!np.laeuft;
    kn.onclick = async () => { kn.disabled = true; const d = await api('/api/copilot/neupoolen', {}); if (!d.ok) kn.disabled = false; setTimeout(status, 1500); };
    b.append(kn);
  }
  const e = np.ergebnis;
  if (e && !np.laeuft) {
    const t = e.ok ? ('Neu gepoolt: k = ' + zahl(e.k) + ', r = ' + zahl(e.r) + (e.sauber ? ' (Pool sauber)' : ' - bleibt gesperrt: ' + (e.gruende || []).join('; '))
      + ((e.offene_studien || []).length ? ' | nicht im Pool (offen): ' + e.offene_studien.join(', ') : ''))
      : ('Neu-Pooling gescheitert: ' + (e.fehler || ''));
    b.append(el('div', e.ok && e.sauber ? 'klein' : 'fehler', t));
  }
  b.style.display = (s.export_gesperrt || (e && !np.laeuft)) ? 'block' : 'none';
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

function karte(a) {
  const k = el('div', 'box karte');
  k.append(el('b', '', (a.tool === 'update_study_row' ? 'Zeile ändern' : 'Studie ausschließen') + ' - ' + a.pmcid));
  a.diff.forEach((d) => { const z = el('div', 'aender'); z.append(el('b', '', d.feld + ' '), el('span', 'klein', '(Zeile ' + d.row_id + ')'),
    el('div', 'alt', kurz(d.alt)), el('div', '', 'neu: ' + kurz(d.neu))); k.append(z); });
  if (a.source_quote) k.append(el('div', 'klein', 'Beleg: ' + a.source_quote));
  k.append(el('div', 'klein', 'Grund: ' + a.reason));
  const fehler = el('div', 'fehler'); const ja = el('button', 'primar', 'Übernehmen'); const nein = el('button', '', 'Verwerfen');
  const tu = async (was) => { ja.disabled = nein.disabled = true;
    const d = await api('/api/copilot/aktion/' + a.id + '/' + was, {});
    if (d.ok) { await alles(); } else { fehler.textContent = d.fehler || 'Fehler'; ja.disabled = nein.disabled = false; if (d.karte_status && d.karte_status !== 'offen') { setTimeout(alles, 1500); } } };
  ja.onclick = () => tu('uebernehmen'); nein.onclick = () => tu('verwerfen');
  k.append(el('div'), ja, ' ', nein, fehler); return k;
}

async function karten() {
  const d = await api('/api/copilot/aktionen'); const box = $('#karten'); box.textContent = '';
  const meine = (d.aktionen || []).filter((a) => a.pmcid === aktiv);
  if (!meine.length) { box.append(el('div', 'klein', 'Keine offenen Aktionskarten zu dieser Studie.')); return; }
  meine.forEach((a) => box.append(karte(a)));
}

// ------------------------------------------------------------ Volltext
let VT = {text: '', beleg: null, suche: null, markiert: ''};
let FORM = null, CHAT = null;

function zeichne(ziel) {
  const box = $('#volltext'); if (!box) return;
  box.textContent = ''; let pos = 0, sprung = null;
  const ueber = VT.beleg && VT.suche && VT.suche[0] < VT.beleg[1] && VT.beleg[0] < VT.suche[1];
  const marken = [[ueber && ziel === 'such' ? null : VT.beleg, ''], [ueber && ziel !== 'such' ? null : VT.suche, 'such']].filter((m) => m[0]).sort((a, b) => a[0][0] - b[0][0]);
  marken.forEach(([bereich, cls]) => { if (bereich[0] < pos) return;
    box.append(document.createTextNode(VT.text.slice(pos, bereich[0])));
    const m = el('mark', cls, VT.text.slice(bereich[0], bereich[1])); box.append(m); pos = bereich[1];
    if (cls === ziel) sprung = m; });
  box.append(document.createTextNode(VT.text.slice(pos)));
  if (sprung) box.scrollTop += sprung.getBoundingClientRect().top - box.getBoundingClientRect().top - 60;
}

function finde(q, weiter) {
  if (!q) return false;
  const ab = weiter && VT.suche ? VT.suche[0] + 1 : 0;
  let i = VT.text.indexOf(q, ab); if (i < 0 && ab) i = VT.text.indexOf(q);
  if (i < 0) return false;
  VT.suche = [i, i + q.length]; zeichne('such'); $('#volltext').scrollIntoView({block: 'nearest'}); return true;
}

document.addEventListener('selectionchange', () => {
  const box = $('#volltext'); const s = window.getSelection();
  if (!box || !s.rangeCount || s.isCollapsed) return;
  const r = s.getRangeAt(0);
  if (!box.contains(r.startContainer) || !box.contains(r.endContainer)) return;
  VT.markiert = r.toString().trim();
  const v = $('#markiert'); if (v) v.textContent = 'Markiert: ' + kurz(VT.markiert);
});

function volltext(pmcid) {
  const box = el('div'); box.append(el('h2', '', 'Volltext: Stelle markieren'));
  const l = el('div', 'leiste'); const info = el('div', 'klein', 'Noch nichts markiert.'); info.id = 'markiert';
  const knopf = (text, tun) => { const b = el('button', '', text);
    b.onmousedown = (e) => e.preventDefault();
    b.onclick = () => { if (!VT.markiert) { info.textContent = 'Erst im Volltext eine Stelle markieren.'; return; } tun(VT.markiert); };
    l.append(b); };
  knopf('Beleg übernehmen (r)', (t) => FORM && FORM.setze('r', t));
  knopf('Als Beleg für n', (t) => FORM && FORM.setze('n', t));
  knopf('An Copilot senden', (t) => CHAT && CHAT.haenge(t));
  const suche = el('input'); suche.placeholder = 'Im Text suchen';
  const los = el('button', '', 'Weitersuchen');
  const such = () => { if (!finde(suche.value, true)) info.textContent = 'Nicht gefunden: ' + suche.value; };
  los.onclick = such; suche.onkeydown = (e) => { if (e.key === 'Enter') such(); };
  const zum = el('button', '', 'Zum aktuellen Beleg'); zum.onclick = () => zeichne('');
  l.append(suche, los, zum);
  const vt = el('div', 'volltext', 'Lädt ...'); vt.id = 'volltext';
  box.append(l, info, vt);
  api('/api/copilot/volltext/' + encodeURIComponent(pmcid)).then((d) => {
    if (pmcid !== aktiv) return;
    if (d.fehler) { vt.textContent = d.fehler; return; }
    VT.text = d.vor + d.beleg + d.nach;
    VT.beleg = d.beleg ? [d.vor.length, d.vor.length + d.beleg.length] : null;
    zeichne('');
  });
  return box;
}

// ------------------------------------------------------------ Werte von Hand
const zahlR = (s) => Number(String(s).trim().replace(/[\u2212\u2013]/g, '-').replace(',', '.'));
function rImZitat(r, q) {
  if (!Number.isFinite(r) || r === 0 || Math.abs(r) >= 1) return false;
  const z = Math.abs(r).toFixed(4).split('.')[1].replace(/0+$/, '');
  const vz = r < 0 ? '[-\\u2212\\u2013]\\s*' : '(?<![-\\u2212\\u2013\\d])(?<![-\\u2212\\u2013]\\s)';
  return new RegExp(vz + '0?[.,\\u00b7]' + z + '0*(?!\\d)').test(q);
}
const nImZitat = (n, q) => Number.isInteger(n) && new RegExp('(?<!\\d)(?<!\\d[.,])' + n + '(?!\\d)(?![.,]\\d)').test(q);

function werte(d) {
  const f = el('details'); f.open = true; f.append(el('summary', '', 'Wert von Hand ändern'));
  const box = el('div', 'box'); f.append(box);
  const z = d.zeilen[0];
  if (d.zeilen.length !== 1) { box.append(el('div', 'klein', 'Diese Studie hat ' + d.zeilen.length + ' Zeilen: hier ist nur der Ausschluss möglich.')); return f; }
  const feld = (ziel, label, wert, typ) => { const h = el('div'); const i = el(typ || 'input'); if (wert !== undefined && wert !== null) i.value = wert; h.append(el('label', '', label), i); ziel.append(h); return i; };
  const oben = el('div', 'zwei'); box.append(oben);
  const r = feld(oben, 'r (wie gedruckt)', z.effect), n = feld(oben, 'n', z.n);
  const q = feld(box, 'Beleg für r (nur durch Markieren im Volltext)', '', 'textarea'); q.readOnly = true; q.rows = 2;
  const alt = el('div', 'leiste'); const nimm = el('button', '', 'Aktuellen Beleg verwenden');
  nimm.onclick = () => { q.value = z.quote || ''; pruefe(); };
  alt.append(el('span', 'klein', 'Aktuell: ' + kurz(z.quote || '-')), nimm); const weg = (ziel, text) => { const b2 = el('button', '', text); b2.onclick = () => { ziel().value = ''; pruefe(); }; return b2; };
  alt.append(weg(() => q, 'Beleg für r löschen')); box.append(alt);
  const nq = feld(box, 'Beleg für n (nur nötig, wenn n neu ist und nicht im Beleg für r steht)', '', 'textarea'); nq.readOnly = true; nq.rows = 1;
  const nl = el('div', 'leiste'); nl.append(weg(() => nq, 'Beleg für n löschen')); box.append(nl);
  const g = feld(box, 'Grund', '');
  const mehr = el('details'); mehr.append(el('summary', 'klein', 'Messnotiz (optional)')); box.append(mehr);
  const x = feld(mehr, 'Messung X', ''), y = feld(mehr, 'Messung Y', '');
  const stand = el('div'); const m = el('div', 'fehler'); const b = el('button', 'primar', 'Karte erzeugen');
  box.append(stand, b, m);
  const nNeu = () => Number(n.value) !== z.n;
  function pruefe() {
    const rv = zahlR(r.value), nv = Number(n.value); const fehlt = [];
    if (!q.value) fehlt.push('Beleg für r markieren');
    else if (!rImZitat(rv, q.value)) fehlt.push('r = ' + r.value + ' steht nicht im Beleg');
    if (nq.value && !nImZitat(nv, nq.value)) fehlt.push('n = ' + n.value + ' steht nicht im Beleg für n');
    else if (nNeu() && !nq.value && !nImZitat(nv, q.value)) fehlt.push('Stelle mit n = ' + n.value + ' markieren');
    if (!g.value.trim()) fehlt.push('Grund angeben');
    stand.className = fehlt.length ? 'klein' : 'ok';
    stand.textContent = fehlt.length ? 'Noch offen: ' + fehlt.join(' · ') : 'Wert und Beleg passen zusammen.';
    b.disabled = fehlt.length > 0;
  }
  [r, n, g].forEach((i) => { i.oninput = pruefe; });
  b.onclick = async () => {
    const args = {pmcid: d.pmcid, r: Math.round(zahlR(r.value) * 1e4) / 1e4, n: Number(n.value), measure_x: x.value, measure_y: y.value, source_quote: q.value, reason: g.value};
    if (nq.value) args.n_quote = nq.value;
    const res = await api('/api/copilot/aktion', {tool: 'update_study_row', args: args});
    m.textContent = res.ok ? '' : (res.fehler || 'abgelehnt'); await karten(); await status();
    if (res.ok) $('#karten').scrollIntoView({block: 'nearest'}); };
  FORM = {setze: (wofuer, text) => { (wofuer === 'r' ? q : nq).value = text; f.open = true; pruefe();
    const info = $('#markiert'); if (info) info.textContent = 'Als Beleg für ' + wofuer + ' übernommen (siehe oben).'; }};
  pruefe(); return f;
}

function ausschluss(d) {
  const f = el('details'); f.append(el('summary', '', 'Studie ausschließen'));
  const box = el('div', 'box'); f.append(box);
  const cs = el('select'); ['falsche_population', 'falsches_konstrukt', 'veraenderungswert', 'interventionseffekt', 'dublette_stichprobe', 'keine_primaerstudie', 'andere_fragestellung', 'kein_beleg', 'sonstiges'].forEach((c) => cs.append(Object.assign(el('option', '', c), {value: c})));
  const g = el('input'); const m = el('div', 'fehler'); const b = el('button', '', 'Ausschluss-Karte erzeugen');
  b.onclick = async () => { const res = await api('/api/copilot/aktion', {tool: 'exclude_study', args: {pmcid: d.pmcid, exclusion_code: cs.value, reason: g.value}});
    m.textContent = res.ok ? '' : (res.fehler || 'abgelehnt'); await karten(); await status(); };
  box.append(el('label', '', 'Ausschlusscode'), cs, el('label', '', 'Grund für den Ausschluss'), g, el('div'), b, m); return f;
}

// ------------------------------------------------------------ Studie
async function oeffne(pmcid) {
  aktiv = pmcid; const d = await api('/api/copilot/studie/' + encodeURIComponent(pmcid));
  const out = $('#detail'); out.textContent = ''; FORM = null; VT = {text: '', beleg: null, suche: null, markiert: ''};
  if (d.fehler) { out.append(el('div', 'fehler', d.fehler)); return; }
  out.append(el('h2', '', d.pmcid + (d.jahr ? ' (' + d.jahr + ')' : '')), el('div', 'klein', d.titel));
  out.append(el('h2', '', 'Zeilen in der Review'));
  const t = el('table'); t.append(Object.assign(el('tr'), {innerHTML: '<th>Zeile</th><th>r</th><th>n</th><th>Maß (Variablentext)</th><th>Entscheidung</th>'}));
  d.zeilen.forEach((z) => { const r = el('tr'); const bd = BADGE[z.entscheidung || 'offen'] || [z.entscheidung, ''];
    const mass = [z.outcome, z.comparison].filter(Boolean).join(' | ') + (z.messung_notiz ? '  [Notiz: ' + z.messung_notiz.x + ' x ' + z.messung_notiz.y + ']' : '');
    [z.row_id, zahl(z.effect), zahl(z.n), mass].forEach((x) => r.append(el('td', '', x)));
    const td = el('td'); td.append(el('span', 'badge ' + bd[1], bd[0])); if (z.ablehnungsgrund) td.append(' ' + z.ablehnungsgrund); r.append(td); t.append(r); });
  out.append(t);
  const rv = d.regel_v; out.append(el('h2', '', 'Regel V: Gleichstand'));
  if (!rv.verfuegbar) out.append(el('div', 'box', 'Nicht berechnet: ' + rv.hinweis));
  else if (!rv.gleichstand.length) out.append(el('div', 'klein', 'Kein Gleichstand: es gibt keine gleichrangige Zeile mit anderem r.'));
  else { const b = el('div', 'box gleich');
    b.append(el('div', '', 'Gleichrangige Alternativen (die Wahl blieb unverändert; das System entscheidet hier nicht):'));
    const ta = el('table'); ta.append(Object.assign(el('tr'), {innerHTML: '<th>id</th><th>r</th><th>Variablentext</th><th>latent</th><th></th>'}));
    rv.gleichstand.forEach((g) => { const r = el('tr'); [g.id, zahl(g.effect), (g.variablentext || '') + (g.quote ? '  | Zitat: ' + g.quote : ''), g.latent ? 'ja (Hinweis)' : 'nein'].forEach((x) => r.append(el('td', '', x)));
      const td = el('td'); if (g.quote) { const k = el('button', '', 'im Text zeigen'); k.onclick = () => { if (!finde(g.quote, false)) k.textContent = 'nicht gefunden'; }; td.append(k); } r.append(td); ta.append(r); });
    b.append(ta); if (!rv.zielzeile_ist_review_zeile) b.append(el('div', 'klein', 'Hinweis: Die Zielzeile der Regel (' + rv.zielzeile_id + ') ist nicht die Zeile in der Review (Review vor Regel V oder von Hand geändert).'));
    b.append(el('div', 'klein', 'latent = Hinweis aus dem Variablentext (z. B. CFA, latent). Fehlt der Hinweis, kann die Zeile trotzdem latent sein.')); out.append(b); }
  out.append(el('h2', '', 'Aktionskarten'), Object.assign(el('div'), {id: 'karten'}));
  out.append(werte(d), volltext(d.pmcid), ausschluss(d));
  const v = el('details'); v.append(el('summary', '', 'Verworfene Zeilen dieser Studie (' + d.verworfen_gesamt + ')'));
  const tv = el('table'); d.verworfen.forEach((x) => { const r = el('tr'); [x.id, x.outcome, x.grund].forEach((y) => r.append(el('td', '', y))); tv.append(r); }); v.append(tv); out.append(v);
  await chat(d.pmcid); await karten(); await liste();
}

// ------------------------------------------------------------ Chat
function zeigeChat(an) {
  $('main').classList.toggle('ohne-chat', !an);
  $('#chatknopf').textContent = an ? 'Chat ausblenden' : 'Chat einblenden';
  localStorage.setItem('copilot_chat', an ? '1' : '0');
}

async function chat(pmcid) {
  const v = await api('/api/copilot/verlauf/' + encodeURIComponent(pmcid));
  if (pmcid !== aktiv) return;
  const box = $('#chat'); box.textContent = '';
  const kopf = el('div', 'leiste'); const zu = el('button', '', 'Einklappen'); zu.onclick = () => zeigeChat(false);
  kopf.append(el('b', '', 'Chat zu ' + pmcid), zu);
  const log = el('div'); log.id = 'chatlog'; box.append(kopf, log);
  const zeige = (rolle, text) => { let t = text; if (rolle !== 'nutzer') { try { t = JSON.parse(text).antwort || text; } catch (e) {} }
    const m = el('div', rolle === 'nutzer' ? 'klein' : '', (rolle === 'nutzer' ? 'Du: ' : 'Copilot: ') + t); m.style.margin = '6px 0'; log.append(m); };
  (v.verlauf || []).forEach((m) => zeige(m.rolle, m.inhalt));
  let stelle = '';
  const anhang = el('div');
  const haenge = (text) => { stelle = text; anhang.textContent = '';
    if (!text) return;
    const a = el('div', 'anhang', 'Markierte Stelle: ' + kurz(text) + ' '); const weg = el('button', '', 'entfernen');
    weg.onclick = () => haenge(''); a.append(weg); anhang.append(a); };
  CHAT = {haenge: (text) => { zeigeChat(true); haenge(text); feld.focus(); }};
  const feld = el('textarea'); feld.rows = 3; feld.placeholder = 'Frage zu dieser Studie (z. B. Welche Alternative passt zur Frage und warum?)'; feld.maxLength = 2000;
  const ok = el('button', 'primar', 'Senden'); const fehler = el('div', 'fehler'); const hinweis = el('div', 'klein');
  ok.onclick = async () => { const text = feld.value.trim() || (stelle ? 'Was sagt die markierte Stelle zu dieser Studie?' : ''); if (!text) return;
    ok.disabled = true; fehler.textContent = ''; hinweis.textContent = 'Modell antwortet ...';
    zeige('nutzer', text + (stelle ? ' [Markierung: ' + kurz(stelle) + ']' : ''));
    const d = await api('/api/copilot/frage', {pmcid: pmcid, text: text, zitat: stelle}); hinweis.textContent = ''; ok.disabled = false;
    if (!d.ok) { fehler.textContent = d.fehler || 'Fehler'; return; }
    feld.value = ''; haenge(''); zeige('modell', JSON.stringify({antwort: d.antwort}));
    hinweis.textContent = d.dauer_s + ' s, ' + d.tokens + ' Tokens, ' + (d.karten || []).length + ' Karte(n)';
    (d.abgelehnt || []).forEach((a) => log.append(el('div', 'fehler', 'Vom System abgelehnt (' + a.tool + '): ' + a.grund)));
    (d.vorschlaege || []).forEach((vs) => { const b = el('div', 'box'); b.append(el('div', 'klein', 'Code-Vorschlag: ' + vs.title + ' - ' + vs.description));
      const kn = el('button', '', 'Als Notiz speichern'); kn.onclick = async () => { const r = await api('/api/copilot/vorschlag', vs); kn.textContent = r.ok ? 'gespeichert: ' + r.datei : (r.fehler || 'Fehler'); kn.disabled = true; }; b.append(kn); log.append(b); });
    await karten(); await status(); };
  box.append(anhang, feld, ok, hinweis, fehler);
}

async function alles() { await status(); await liste(); if (aktiv) await oeffne(aktiv); }
$('#chatknopf').onclick = () => zeigeChat($('main').classList.contains('ohne-chat'));
zeigeChat(localStorage.getItem('copilot_chat') !== '0');
alles(); setInterval(status, 15000);
"""


def seite(lauf: str = "") -> str:
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>Copilot-Review</title><style>%s</style></head><body>"
            "<header><h1>Copilot-Review</h1><span class=\"klein\">%s</span>"
            "<span id=\"pool\"></span><button id=\"chatknopf\">Chat</button><a href=\"/\">Alte Review-Seite</a></header>"
            "<div class=\"sperre\" id=\"sperre\"></div>"
            "<main><div id=\"liste\"></div><div id=\"detail\"><p class=\"klein\">"
            "Studie links wählen.</p></div>"
            "<aside id=\"chat\"><p class=\"klein\">Studie links wählen, um zu chatten.</p></aside></main><script>%s</script></body></html>"
            % (_CSS, html.escape(lauf or ""), _JS))


__all__ = ["seite"]
