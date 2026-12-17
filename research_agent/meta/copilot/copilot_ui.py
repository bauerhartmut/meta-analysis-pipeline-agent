"""Seite `/copilot`: links die Studienliste, rechts Detail und Aktionskarten.

Noch ohne Modell. Alle Texte aus Daten werden mit `textContent` gesetzt; nur
der Volltext-Ausschnitt kommt als HTML vom Server, der ihn vollstaendig
escaped und das Zitat mit <mark> auszeichnet (`review_ui.ausschnitt_html`).
"""
from __future__ import annotations

import html

_CSS = """
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; font: 14px/1.45 system-ui, sans-serif; background: #14181d; color: #e6edf3; }
header { display: flex; gap: 14px; align-items: center; padding: 10px 18px;
  border-bottom: 1px solid #2b333d; background: #1b2027; position: sticky; top: 0; z-index: 2; }
header h1 { font-size: 16px; margin: 0; }
header a { color: #7fb4ff; text-decoration: none; margin-left: auto; }
.badge { display: inline-block; padding: 1px 8px; border-radius: 10px; font-size: 12px;
  border: 1px solid #39434f; background: #232a33; }
.badge.gut { border-color: #2ea043; color: #7ee787; }
.badge.warn { border-color: #d29922; color: #f2cc60; }
.badge.schlecht { border-color: #f85149; color: #ff9b95; }
main { display: grid; grid-template-columns: 360px 1fr; min-height: calc(100vh - 50px); }
#liste { border-right: 1px solid #2b333d; overflow-y: auto; max-height: calc(100vh - 50px); }
.item { padding: 9px 14px; border-bottom: 1px solid #222a33; cursor: pointer; }
.item:hover, .item.aktiv { background: #1f2630; }
.item .titel { color: #9fb0c0; font-size: 12px; margin-top: 2px; }
#detail { padding: 16px 22px; overflow-y: auto; max-height: calc(100vh - 50px); }
h2 { font-size: 15px; margin: 18px 0 6px; }
table { border-collapse: collapse; width: 100%; font-size: 13px; }
th, td { text-align: left; padding: 4px 8px; border-bottom: 1px solid #222a33; vertical-align: top; }
th { color: #8a97a3; font-weight: 500; }
.box { border: 1px solid #39434f; border-radius: 8px; padding: 10px 12px; margin: 8px 0; background: #1b2027; }
.box.gleich { border-color: #d29922; }
.box.karte { border-color: #1f6feb; }
.klein { color: #8a97a3; font-size: 12px; }
mark { background: #5a4a00; color: #fff; padding: 0 2px; }
.volltext { white-space: pre-wrap; font-family: ui-monospace, monospace; font-size: 12px;
  background: #101419; padding: 10px; border-radius: 6px; max-height: 260px; overflow-y: auto; }
button { background: #232a33; color: #e6edf3; border: 1px solid #39434f; border-radius: 7px;
  padding: 5px 12px; cursor: pointer; }
button.primar { background: #1f6feb; border-color: #1f6feb; color: #fff; }
button:disabled { opacity: .5; cursor: default; }
input, textarea, select { background: #101419; color: #e6edf3; border: 1px solid #39434f;
  border-radius: 6px; padding: 4px 6px; width: 100%; font: inherit; }
label { display: block; margin: 6px 0 2px; color: #9fb0c0; font-size: 12px; }
.sperre { background: #3a2a00; border-bottom: 1px solid #d29922; padding: 8px 18px; display: none; }
.fehler { color: #ff9b95; margin: 6px 0; }
.chat { opacity: .6; border-style: dashed; }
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
  const t = el('table'); t.append(Object.assign(el('tr'), {innerHTML: '<th>Zeile</th><th>Feld</th><th>alt</th><th>neu</th>'}));
  a.diff.forEach((d) => { const r = el('tr'); [d.row_id, d.feld, kurz(d.alt), kurz(d.neu)].forEach((x) => r.append(el('td', '', x))); t.append(r); });
  k.append(t);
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

async function oeffne(pmcid) {
  aktiv = pmcid; const d = await api('/api/copilot/studie/' + encodeURIComponent(pmcid));
  const out = $('#detail'); out.textContent = '';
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
    const ta = el('table'); ta.append(Object.assign(el('tr'), {innerHTML: '<th>id</th><th>r</th><th>Variablentext</th><th>latent</th>'}));
    rv.gleichstand.forEach((g) => { const r = el('tr'); [g.id, zahl(g.effect), (g.variablentext || '') + (g.quote ? '  | Zitat: ' + g.quote : ''), g.latent ? 'ja (Hinweis)' : 'nein'].forEach((x) => r.append(el('td', '', x))); ta.append(r); });
    b.append(ta); if (!rv.zielzeile_ist_review_zeile) b.append(el('div', 'klein', 'Hinweis: Die Zielzeile der Regel (' + rv.zielzeile_id + ') ist nicht die Zeile in der Review (Review vor Regel V oder von Hand geändert).'));
    b.append(el('div', 'klein', 'latent = Hinweis aus dem Variablentext (z. B. CFA, latent). Fehlt der Hinweis, kann die Zeile trotzdem latent sein.')); out.append(b); }
  out.append(el('h2', '', 'Aktionskarten'), Object.assign(el('div'), {id: 'karten'}));
  out.append(el('h2', '', 'Volltext-Ausschnitt'));
  const vt = el('div', 'volltext'); vt.innerHTML = (d.volltext_ausschnitt && d.volltext_ausschnitt.html) || ''; if (!vt.innerHTML) vt.textContent = (d.volltext_ausschnitt && d.volltext_ausschnitt.hinweis) || 'kein Ausschnitt'; out.append(vt);
  const v = el('details'); v.append(el('summary', '', 'Verworfene Zeilen dieser Studie (' + d.verworfen_gesamt + ')'));
  const tv = el('table'); d.verworfen.forEach((x) => { const r = el('tr'); [x.id, x.outcome, x.grund].forEach((y) => r.append(el('td', '', y))); tv.append(r); }); v.append(tv); out.append(v);
  out.append(formular(d));
  out.append(await chat(d.pmcid));
  await karten(); await liste();
}

function formular(d) {
  const f = el('details'); f.append(el('summary', '', 'Aktionskarte von Hand anlegen (Test, ersetzt später das Modell)'));
  const feld = (name, label, wert, typ) => { const l = el('label', '', label); const i = el(typ === 'area' ? 'textarea' : 'input'); i.name = name; if (wert !== undefined) i.value = wert; f.append(l, i); return i; };
  const z = d.zeilen[0];
  const r = feld('r', 'r (Dezimalzahl wie gedruckt)', z.effect), n = feld('n', 'n', z.n), x = feld('mx', 'Messung X (Notiz)', ''), y = feld('my', 'Messung Y (Notiz)', '');
  const q = feld('q', 'Zitat aus dem Volltext (muss r enthalten)', z.quote, 'area'), g = feld('g', 'Grund', '');
  const m = el('div', 'fehler'); const b = el('button', '', 'Karte erzeugen');
  b.onclick = async () => { const res = await api('/api/copilot/aktion', {tool: 'update_study_row', args: {pmcid: d.pmcid, r: Number(r.value.replace(',', '.')), n: Number(n.value), measure_x: x.value, measure_y: y.value, source_quote: q.value, reason: g.value}});
    m.textContent = res.ok ? '' : (res.fehler || 'abgelehnt'); await karten(); await status(); };
  const cs = el('select'); ['falsche_population', 'falsches_konstrukt', 'veraenderungswert', 'interventionseffekt', 'dublette_stichprobe', 'keine_primaerstudie', 'andere_fragestellung', 'kein_beleg', 'sonstiges'].forEach((c) => cs.append(Object.assign(el('option', '', c), {value: c})));
  const g2 = feld('g2', 'Grund für den Ausschluss', ''); const b2 = el('button', '', 'Ausschluss-Karte erzeugen');
  b2.onclick = async () => { const res = await api('/api/copilot/aktion', {tool: 'exclude_study', args: {pmcid: d.pmcid, exclusion_code: cs.value, reason: g2.value}});
    m.textContent = res.ok ? '' : (res.fehler || 'abgelehnt'); await karten(); await status(); };
  f.append(el('div'), b, el('hr'), el('label', '', 'Ausschlusscode'), cs, b2, m); return f;
}

async function chat(pmcid) {
  const box = el('div', 'box'); box.append(el('b', '', 'Chat zu ' + pmcid));
  const log = el('div'); box.append(log);
  const v = await api('/api/copilot/verlauf/' + encodeURIComponent(pmcid));
  const zeige = (rolle, text) => { let t = text; if (rolle !== 'nutzer') { try { t = JSON.parse(text).antwort || text; } catch (e) {} }
    const m = el('div', rolle === 'nutzer' ? 'klein' : '', (rolle === 'nutzer' ? 'Du: ' : 'Copilot: ') + t); m.style.margin = '6px 0'; log.append(m); };
  (v.verlauf || []).forEach((m) => zeige(m.rolle, m.inhalt));
  const feld = el('textarea'); feld.rows = 2; feld.placeholder = 'Frage zu dieser Studie (z. B. Welche Alternative passt zur Frage und warum?)'; feld.maxLength = 2000;
  const ok = el('button', 'primar', 'Senden'); const fehler = el('div', 'fehler'); const hinweis = el('div', 'klein');
  ok.onclick = async () => { const text = feld.value.trim(); if (!text) return; ok.disabled = true; fehler.textContent = ''; hinweis.textContent = 'Modell antwortet ...';
    zeige('nutzer', text); const d = await api('/api/copilot/frage', {pmcid: pmcid, text: text}); hinweis.textContent = ''; ok.disabled = false;
    if (!d.ok) { fehler.textContent = d.fehler || 'Fehler'; return; }
    feld.value = ''; zeige('modell', JSON.stringify({antwort: d.antwort}));
    hinweis.textContent = d.dauer_s + ' s, ' + d.tokens + ' Tokens, ' + (d.karten || []).length + ' Karte(n)';
    (d.abgelehnt || []).forEach((a) => log.append(el('div', 'fehler', 'Vom System abgelehnt (' + a.tool + '): ' + a.grund)));
    (d.vorschlaege || []).forEach((vs) => { const b = el('div', 'box'); b.append(el('div', 'klein', 'Code-Vorschlag: ' + vs.title + ' - ' + vs.description));
      const kn = el('button', '', 'Als Notiz speichern'); kn.onclick = async () => { const r = await api('/api/copilot/vorschlag', vs); kn.textContent = r.ok ? 'gespeichert: ' + r.datei : (r.fehler || 'Fehler'); kn.disabled = true; }; b.append(kn); log.append(b); });
    await karten(); await status(); };
  box.append(feld, ok, hinweis, fehler); return box;
}

async function alles() { await status(); await liste(); if (aktiv) await oeffne(aktiv); }
alles(); setInterval(status, 15000);
"""


def seite(lauf: str = "") -> str:
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>Copilot-Review</title><style>%s</style></head><body>"
            "<header><h1>Copilot-Review</h1><span class=\"klein\">%s</span>"
            "<span id=\"pool\"></span><a href=\"/\">Alte Review-Seite</a></header>"
            "<div class=\"sperre\" id=\"sperre\"></div>"
            "<main><div id=\"liste\"></div><div id=\"detail\"><p class=\"klein\">"
            "Studie links wählen.</p></div></main><script>%s</script></body></html>"
            % (_CSS, html.escape(lauf or ""), _JS))


__all__ = ["seite"]
