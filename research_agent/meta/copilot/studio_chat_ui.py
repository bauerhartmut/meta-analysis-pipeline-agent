"""Chatspalte des Studios: steht neben jeder Ansicht und bleibt beim Wechseln offen."""
from __future__ import annotations

import json

from . import formatierung
from .dialog import CHAT_MODELLE

CSS = formatierung.CSS + """
:root { --chat:400px; }
#chat { position:fixed; right:0; bottom:0; top:var(--kopf, 52px); width:var(--chat); z-index:15;
  background:#171c22; border-left:1px solid var(--line); display:none; flex-direction:column; }
body.mit-chat #chat { display:flex; }
body.mit-chat { padding-right:var(--chat); }
body.mit-chat header.top { margin-right:calc(-1 * var(--chat)); }
body.zieht { user-select:none; cursor:col-resize; }
#chat-zieher { position:absolute; left:-6px; top:0; bottom:0; width:11px; cursor:col-resize; touch-action:none; }
#chat-zieher::before { content:''; position:absolute; left:3px; top:calc(50% - 18px); width:5px; height:36px;
  border-radius:3px; background:#4a5663; }
#chat-zieher:hover::before, #chat-zieher:focus-visible::before { background:var(--accent2); }
#chat-zieher:focus { outline:none; }
#chat .chatkopf { display:flex; gap:.5rem; align-items:center; padding:.6rem .9rem;
  border-bottom:1px solid var(--line); }
#chat .chatkopf b { margin-right:auto; } #chat .chatkopf .btn { white-space:nowrap; padding-left:.6rem; padding-right:.6rem; }
#chatlog { flex:1; overflow-y:auto; padding:.8rem .9rem; min-height:0; }
#chatlog .nachricht { overflow-wrap:anywhere; margin:.4rem 0 .8rem; line-height:1.5; }
#chatlog .nutzer { white-space:pre-wrap; background:#1d3550; border-radius:10px 10px 2px 10px;
  padding:.45rem .7rem; margin-left:2.2rem; }
#chatlog table { border-collapse:collapse; }
#chatlog th, #chatlog td { text-align:left; padding:4px 8px; border-bottom:1px solid var(--line);
  vertical-align:top; }
#chatlog .taten { font-size:.76rem; color:var(--muted); margin:.4rem 0; }
#chatlog .taten summary { cursor:pointer; }
#chatlog .taten ul { margin:.25rem 0; padding-left:1.1rem; overflow-wrap:anywhere; }
#chatlog .punkte { color:#f0883e; margin-right:.4rem; animation:chatpuls 1.2s ease-in-out infinite; }
@keyframes chatpuls { 50% { opacity:.25; } }
#chat .frage { border:1px solid var(--accent2); border-radius:12px; background:#1b2330; padding:.75rem;
  margin:.6rem 0; }
#chat .frage .titelzeile { font-weight:600; margin-bottom:.5rem; overflow-wrap:anywhere; }
#chat .frage button, #chat .idee { font:inherit; color:var(--ink); background:#202a33;
  border:1px solid var(--line); border-radius:7px; cursor:pointer; display:flex; gap:.6rem;
  align-items:baseline; width:100%; text-align:left; margin:.35rem 0; padding:.5rem .65rem; }
#chat .frage button:hover:not(:disabled), #chat .idee:hover { border-color:var(--accent2); background:#1f2b3d; }
#chat .frage button:disabled { opacity:.5; cursor:default; }
#chat .frage button.gewaehlt { border-color:var(--accent); background:#17301f; opacity:1; }
#chat .taste { flex:none; min-width:20px; text-align:center; border:1px solid var(--line); border-radius:5px;
  font-size:.74rem; color:var(--muted); }
#chat .empfohlen { flex:none; margin-left:auto; font-size:.7rem; color:#7ee787; }
#chat .wache { display:flex; gap:.55rem; align-items:baseline; width:100%; font:inherit; font-size:.78rem;
  text-align:left; color:var(--muted); background:#141a20; border:0; border-bottom:1px solid var(--line);
  padding:.45rem .9rem; cursor:pointer; }
#chat .wache b { color:var(--ink); font-weight:600; }
#chat .wache:disabled { cursor:default; }
#chat .ampel { flex:none; width:9px; height:9px; border-radius:50%; background:var(--accent); align-self:center;
  animation:herz 2.4s ease-in-out infinite; }
#chat .ampel.langsam { background:#f0883e; } #chat .ampel.steht, #chat .ampel.weg { background:#f85149; }
@keyframes herz { 50% { opacity:.35; transform:scale(.75); } }
#chatlog .meldung { border-left:3px solid var(--accent); background:#18222a; border-radius:0 10px 10px 0;
  padding:.55rem .75rem; margin:.6rem 0 .9rem; overflow-wrap:anywhere; line-height:1.5; }
#chatlog .meldung.problem { border-left-color:#f0883e; background:#272019; }
#chatlog .meldung .wer { font-size:.74rem; color:var(--muted); margin-bottom:.2rem; }
#chatlog .meldung .btn { margin-top:.4rem; }
#chatknopf .neu { display:inline-block; min-width:1.25em; margin-left:.4rem; padding:0 .3em; border-radius:1em;
  background:#f85149; color:#fff; font-size:.74rem; text-align:center; }
@media (prefers-reduced-motion: reduce) { #chat .ampel { animation:none; } }
#chat .eingabe { border-top:1px solid var(--line); padding:.7rem .9rem; }
#chat .eingabe textarea { min-height:4.2rem; }
#chat .eingabe .reihe { margin-top:.45rem; flex-wrap:nowrap; }
#chat .eingabe select { min-width:0; flex:1; font-size:.76rem; }
@media (max-width: 820px) {
  body.mit-chat { padding-right:0; } body.mit-chat header.top { margin-right:0; }
  #chat { width:100%; } #chat-zieher { display:none; }
}
"""

KNOPF = '<button id="chatknopf" type="button" aria-expanded="false" aria-controls="chat">Chat</button>'

HTML = """<aside id="chat" aria-label="Chat">
  <div id="chat-zieher" role="separator" aria-orientation="vertical" tabindex="0" aria-label="Breite des Chats"
    title="Ziehen: Breite. Doppelklick: zurück"></div>
  <div class="chatkopf"><b>Chat</b><button class="btn" id="chat-ping" hidden title="Benachrichtigung, auch wenn du in einem anderen Fenster bist">Ping an</button><button class="btn" id="chat-neu">Neues Gespräch</button>
    <button class="btn" id="chat-zu">Schließen</button></div>
  <div id="chat-wache" aria-live="off"></div>
  <div id="chatlog"></div>
  <div class="eingabe"><textarea id="chat-feld" maxlength="2000" aria-label="Nachricht"
      placeholder="Was soll ich tun? Enter sendet, Umschalt+Enter macht eine neue Zeile."></textarea>
    <div class="reihe"><select id="chat-modell" aria-label="Modell"></select>
      <button class="btn primary" id="chat-senden">Senden</button></div>
    <div class="fehler klein" id="chat-fehler" role="alert"></div></div>
</aside>"""

_JS = r"""
const log = $('chatlog'), feld = $('chat-feld'), senden = $('chat-senden'), fehler = $('chat-fehler'), wahl = $('chat-modell');
const merke = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
const hole = (k) => { try { return localStorage.getItem(k); } catch (e) { return null; } };
const unten = () => { log.scrollTop = log.scrollHeight; };
let offeneFrage = null;

function zeigeChat(an) {
  document.body.classList.toggle('mit-chat', an);
  $('chatknopf').classList.toggle('aktiv', an); $('chatknopf').setAttribute('aria-expanded', String(an));
  if (an) { unten(); if (!document.hidden) gelesen(); }
}
function nachricht(rolle, inhalt) {
  const m = el('div', 'nachricht ' + (rolle === 'nutzer' ? 'nutzer' : 'md'), rolle === 'nutzer' ? inhalt : undefined);
  if (rolle !== 'nutzer') markdown(m, inhalt); log.append(m); unten(); return m;
}
function taten() {
  const box = el('details', 'taten'), kopf = el('summary'), liste = el('ul');
  const punkte = el('span', 'punkte', '•••'), jetzt = el('span', '', 'Startet'), zeit = el('span');
  kopf.append(punkte, jetzt, zeit); box.append(kopf, liste); log.append(box);
  const start = Date.now(), uhr = setInterval(() => { zeit.textContent = ' ' + Math.round((Date.now() - start) / 1000) + ' s'; }, 500);
  return { schritt: (t) => { jetzt.textContent = t; liste.append(el('li', '', t)); unten(); },
    ende: (dauer) => { clearInterval(uhr); punkte.remove(); const n = liste.children.length;
      jetzt.textContent = n + (n === 1 ? ' Schritt' : ' Schritte'); zeit.textContent = dauer ? ', ' + dauer + ' s' : ''; } };
}
function zeigeFrage(f) {
  const k = el('div', 'frage'); k.append(markdown(el('div', 'titelzeile md'), f.frage));
  offeneFrage = f.optionen.map((o, i) => { const b = el('button'); b.append(el('span', 'taste', i + 1), inline(el('span', 'md'), o));
    if (f.empfohlen === i + 1) b.append(el('span', 'empfohlen', 'empfohlen'));
    b.onclick = () => { if (senden.disabled) return; b.classList.add('gewaehlt'); sende(o); };
    k.append(b); return b; });
  k.append(el('div', 'klein muted', 'Oder unten selbst antworten.')); log.append(k); unten();
}
function begruessung() {
  const k = el('div'); k.id = 'chat-ideen';
  k.append(el('p', 'muted', 'Sag mir, was du vorhast. Ich öffne Projekte, lege neue an, stelle sie ein und starte Läufe. '
    + 'Laufende Läufe überwache ich und melde mich von selbst. ' + 'Oder wir reden erst über dein Thema.'));
  ['Welche Projekte habe ich und wie ist ihr Stand?', 'Ich habe ein Thema und will erst darüber reden.'].forEach((t) => {
    const b = el('button', 'idee', t); b.onclick = () => sende(t); k.append(b); });
  log.append(k);
}

// Formularfelder der Projektansicht: Kennung, Name fuer den Chat, gespeicherter Wert.
const FELDER = [['these', 'These', (p) => p.these], ['p-population', 'Population', (p) => p.pico.population],
  ['p-intervention', 'Intervention', (p) => p.pico.intervention], ['p-comparison', 'Comparison', (p) => p.pico.comparison],
  ['p-outcome', 'Outcome', (p) => p.pico.outcome], ['max-studien', 'max. Studien', (p) => p.max_studien],
  ['modus', 'Betriebsmodus', (p) => p.modus]];
const alsText = (v) => String(v === null || v === undefined ? '' : v).replace(/\r\n/g, '\n');
const pfadOffen = () => (S.ansicht === 'pipeline' && S.projekt && $('these')) ? (S.projekt.pfad || '') : '';
function ungespeichert() {
  if (!pfadOffen()) return [];
  const p = S.projekt, aus = FELDER.filter(([id, , wert]) => $(id) && $(id).value !== alsText(wert(p)))
    .map(([id, name, wert]) => ({name, alt: wert(p), neu: $(id).value, wert, setze: (v) => { $(id).value = v; }}));
  document.querySelectorAll('[data-schritt]').forEach((c) => { const s = c.dataset.schritt, wert = (q) => !!(q.schritte || {})[s];
    if (c.checked !== wert(p)) aus.push({name: 'Pipeline-Schritte', alt: wert(p), neu: c.checked, wert,
      setze: (v) => { document.querySelector('[data-schritt="' + s + '"]').checked = v; }}); });
  return aus;
}
// Zeigt, was der Chat getan hat. Getipptes bleibt stehen, ausser der Chat hat genau dieses Feld geaendert.
async function wechsle(a, quelle) {
  if (a.ansicht === 'config') { setzeHash('config'); return mitUebergang(zeigeConfig, quelle, 'API & Modelle'); }
  if (a.ansicht === 'projekte') { setzeHash(''); return mitUebergang(zeigeProjekte, quelle, 'Projekte'); }
  if (pfadOffen() !== a.pfad) return oeffneProjekt(a.pfad, quelle, a.titel);
  const getippt = ungespeichert(), y = window.scrollY, vorher = S.projekt, lief = !!(S.status && S.status.laeuft);
  const begriffe = $('strat-begriffe').textContent;
  await zeigeProjekt(a.pfad);
  getippt.forEach((g) => { if (alsText(g.wert(S.projekt)) === alsText(g.alt)) g.setze(g.neu); });
  window.scrollTo(0, y);
  const neu = FELDER.filter(([, , wert]) => alsText(wert(vorher)) !== alsText(wert(S.projekt))).map(([id]) => $(id));
  if ($('strat-begriffe').textContent !== begriffe) neu.push($('strat-begriffe'));
  if (!lief && S.status && S.status.laeuft) neu.unshift($('status').closest('.card'));
  leuchte(neu);
}

async function sende(t) {
  t = (t || '').trim(); if (!t || senden.disabled) return;
  senden.disabled = true; $('chat-neu').disabled = true; fehler.textContent = ''; offeneFrage = null;
  if ($('chat-ideen')) $('chat-ideen').remove();
  log.querySelectorAll('.frage button').forEach((x) => { x.disabled = true; });
  gelesen(); nachricht('nutzer', t); if (feld.value.trim() === t) feld.value = '';
  const s = taten(); let antwort = null, bisher = '', geplant = 0, fertig = false, d = {ok: false, fehler: 'Verbindung abgebrochen'};
  const ereignis = (e) => {
    if (e.typ === 'schritt') s.schritt(e.text);
    else if (e.typ === 'text') { if (!antwort) antwort = nachricht('modell', ''); bisher += e.text;
      if (!geplant) geplant = setTimeout(() => { geplant = 0; if (!fertig) { antwort.textContent = ''; markdown(antwort, bisher); unten(); } }, 60); }
    else if (e.typ === 'ende') d = e; };
  try {
    const res = await fetch('/api/chat', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({
      text: t, modell: wahl.value, ort: {ansicht: S.ansicht, projekt: pfadOffen(), ungespeichert: [...new Set(ungespeichert().map((g) => g.name))]}})});
    if (!(res.headers.get('Content-Type') || '').includes('ndjson')) d = await res.json();
    else { const leser = res.body.getReader(), dekoder = new TextDecoder(); let rest = '';
      for (;;) { const {done, value} = await leser.read(); if (done) break;
        rest += dekoder.decode(value, {stream: true}); const zeilen = rest.split('\n'); rest = zeilen.pop();
        zeilen.filter(Boolean).forEach((z) => ereignis(JSON.parse(z))); } }
  } catch (e) { d = {ok: false, fehler: 'Verbindung abgebrochen: ' + e.message}; }
  fertig = true; clearTimeout(geplant); s.ende(d.dauer_s); senden.disabled = false; $('chat-neu').disabled = false;
  if (!d.ok) { if (!feld.value) feld.value = t; fehler.textContent = d.fehler || 'Fehler'; return; }
  if (antwort) { antwort.textContent = ''; markdown(antwort, d.antwort); }
  else if (!d.frage || d.antwort !== d.frage.frage) antwort = nachricht('modell', d.antwort);
  if (d.frage) zeigeFrage(d.frage);
  unten();
  if (d.ansicht) { try { await wechsle(d.ansicht, antwort && (antwort.lastElementChild || antwort)); } catch (e) { fehler.textContent = 'Ansicht nicht geladen: ' + e.message; } }
}

// ------------------------------------------------ Meldungen, die der Chat von selbst schickt
let ungelesen = 0, stand = null, verloren = 0;
const titel = document.title;
function zaehle() {
  document.title = (ungelesen ? '(' + ungelesen + ') ' : '') + titel;
  const k = $('chatknopf'), alt = k.querySelector('.neu'); if (alt) alt.remove();
  if (ungelesen) k.append(el('span', 'neu', ungelesen));
}
const gelesen = () => { ungelesen = 0; zaehle(); };
const sichtbar = () => !document.hidden && document.hasFocus() && document.body.classList.contains('mit-chat');
function zeigeMeldung(m) {
  if ($('chat-ideen')) $('chat-ideen').remove();
  const amEnde = log.scrollHeight - log.scrollTop - log.clientHeight < 80;
  const k = el('div', 'meldung ' + (m.schwere || '')); k.append(el('div', 'wer', 'Von selbst gemeldet, ' + m.zeit + ' Uhr'), markdown(el('div', 'md'), m.inhalt));
  if (m.ansicht) { const b = el('button', 'btn', 'Projekt öffnen'); b.onclick = () => wechsle(m.ansicht, k).catch((e) => { fehler.textContent = e.message; }); k.append(b); }
  // Waehrend einer Antwort darunter einfuegen, ohne den Leser wegzuschieben.
  log.append(k); if (amEnde) unten();
}
let ton = null;
document.addEventListener('pointerdown', () => { try { ton = ton || new AudioContext(); } catch (e) {} }, {once: true});
function klinge() {
  if (!ton) return;
  [[660, 0], [880, .16]].forEach(([hz, ab]) => { const o = ton.createOscillator(), g = ton.createGain(), t = ton.currentTime + ab;
    o.frequency.value = hz; g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(.12, t + .02);
    g.gain.exponentialRampToValueAtTime(.0001, t + .3); o.connect(g).connect(ton.destination); o.start(t); o.stop(t + .32); });
}
function pinge(text, marke) {
  if (!sichtbar()) { ungelesen += 1; zaehle(); }
  klinge();
  if (sichtbar() || !('Notification' in window) || Notification.permission !== 'granted') return;
  try { const n = new Notification('Meta-Analysis Studio', {body: text.replace(/[*`]/g, '').slice(0, 220), tag: marke});
    n.onclick = () => { window.focus(); zeigeChat(true); unten(); n.close(); }; } catch (e) { /* Handy-Browser erlauben das nur Apps */ }
}
function zeigeWache(d) {
  const w = $('chat-wache'); w.textContent = '';
  const zeile = (ampel, name, text, pfad) => { const b = el('button', 'wache'), t = el('span'); b.type = 'button';
    t.append(el('b', '', name), document.createTextNode(' ' + text)); b.append(el('span', 'ampel ' + ampel), t);
    if (pfad) b.onclick = () => wechsle({ansicht: 'projekt', pfad: pfad, titel: name}, b).catch((e) => { fehler.textContent = e.message; });
    else b.disabled = true; w.append(b); };
  if (!d) return zeile('weg', 'Keine Verbindung zum Studio.', 'Ich kann gerade nichts überwachen.');
  const alt = d.geprueft_vor_s === null || d.geprueft_vor_s > 90;
  if (d.wache.length && alt) zeile('weg', 'Die Überwachung antwortet nicht.', 'Das Studio muss neu gestartet werden, wenn der Lauf fertig ist.');
  d.wache.forEach((b) => zeile(b.ampel, b.name, b.phase + (b.stand ? ', ' + b.stand : '')
    + (b.gruende.length ? ': ' + b.gruende.join('; ') : ''), b.pfad));
}
async function herzschlag() {
  try {
    const d = await api('/api/chat?seit=' + (stand ? stand.nummer : 0));
    if (verloren >= 3) pinge('Die Verbindung zum Studio ist wieder da.', 'verbindung');
    verloren = 0;
    if (!stand || stand.kennung !== d.kennung) await lade();
    else if (d.nummer > stand.nummer) { stand.nummer = d.nummer;
      d.verlauf.forEach((m) => { zeigeMeldung(m); pinge(m.inhalt, 'nr' + d.kennung + m.nr); }); }
    zeigeWache(d);
  } catch (e) {
    verloren += 1;
    if (verloren === 3) { zeigeWache(null); pinge('Keine Verbindung zum Studio. Ich kann gerade nichts überwachen.', 'verbindung'); }
  }
  setTimeout(herzschlag, 5000);
}
function zeigePingKnopf() {
  const k = $('chat-ping'), da = 'Notification' in window && window.isSecureContext;
  k.hidden = !da || Notification.permission === 'granted';
  if (da && Notification.permission === 'denied') { k.disabled = true; k.textContent = 'Ping gesperrt';
    k.title = 'Der Browser blockiert Benachrichtigungen. Erlaube sie über das Symbol links neben der Adresse.'; }
}
$('chat-ping').onclick = async () => { const a = await Notification.requestPermission(); zeigePingKnopf();
  if (a === 'granted') try { new Notification('Meta-Analysis Studio', {body: 'Ab jetzt melde ich mich hier, wenn etwas ist.', tag: 'probe'}); } catch (e) {} };
document.addEventListener('visibilitychange', () => { if (sichtbar()) gelesen(); });
window.addEventListener('focus', () => { if (sichtbar()) gelesen(); });

async function lade() {
  let v = []; try { const d = await api('/api/chat'); v = d.verlauf || []; stand = {nummer: d.nummer, kennung: d.kennung}; zeigeWache(d); } catch (e) {}
  log.textContent = '';
  if (!v.length) return begruessung();
  v.forEach((m) => { if (m.rolle === 'waechter') return zeigeMeldung(m);
    if (m.schritte) { const s = taten(); m.schritte.forEach(s.schritt); s.ende(m.dauer_s); }
    if (!m.frage || m.inhalt !== m.frage.frage) nachricht(m.rolle, m.inhalt); });
  const letzte = v[v.length - 1]; if (letzte.frage) zeigeFrage(letzte.frage);
  unten();
}

const setzeBreite = (px) => { const b = Math.round(Math.max(300, Math.min(px, window.innerWidth - 360)));
  document.documentElement.style.setProperty('--chat', b + 'px'); return b; };
const zieher = $('chat-zieher');
zieher.onpointerdown = (e) => { e.preventDefault(); zieher.setPointerCapture(e.pointerId); document.body.classList.add('zieht');
  zieher.onpointermove = (m) => merke('studio_chat_breite', setzeBreite(document.documentElement.clientWidth - m.clientX)); };
zieher.onpointerup = zieher.onpointercancel = () => { zieher.onpointermove = null; document.body.classList.remove('zieht'); };
zieher.ondblclick = () => merke('studio_chat_breite', setzeBreite(400));
zieher.onkeydown = (e) => { const r = {ArrowLeft: 20, ArrowRight: -20}[e.key];
  if (r) { e.preventDefault(); merke('studio_chat_breite', setzeBreite($('chat').offsetWidth + r)); } };
if (hole('studio_chat_breite')) setzeBreite(Number(hole('studio_chat_breite')) || 400);
const kopfleiste = document.querySelector('header.top');
new ResizeObserver(() => document.documentElement.style.setProperty('--kopf', kopfleiste.offsetHeight + 'px')).observe(kopfleiste);

__MODELLE__.forEach((m) => wahl.append(Object.assign(el('option', '', m), {value: m})));
wahl.value = hole('copilot_modell') || wahl.options[0].value; if (!wahl.value) wahl.selectedIndex = 0;
wahl.onchange = () => merke('copilot_modell', wahl.value);
const schalte = (an) => { zeigeChat(an); merke('studio_chat', an ? '1' : '0'); if (an) feld.focus(); };
$('chatknopf').onclick = () => schalte(!document.body.classList.contains('mit-chat'));
$('chat-zu').onclick = () => schalte(false);
$('chat-neu').onclick = async () => { try {
  await api('/api/chat/neu', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{}'});
  offeneFrage = null; fehler.textContent = ''; await lade(); feld.focus(); } catch (e) { fehler.textContent = e.message; } };
senden.onclick = () => sende(feld.value);
feld.onkeydown = (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); sende(feld.value); } };
document.addEventListener('keydown', (e) => {
  if (!offeneFrage || !document.body.classList.contains('mit-chat') || e.ctrlKey || e.altKey || e.metaKey) return;
  if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && (e.target !== feld || feld.value)) return;
  const b = offeneFrage['1234'.indexOf(e.key)]; if (b) { e.preventDefault(); b.click(); } });
zeigeChat(hole('studio_chat') ? hole('studio_chat') === '1' : window.innerWidth > 820);
zeigePingKnopf();
lade().then(() => setTimeout(herzschlag, 5000));
"""

# Eigener Namensraum: das Studio hat eigene Kurzfunktionen ($, esc, api, S).
JS = ("\n(() => {\nconst el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls;\n"
      "  if (text !== undefined && text !== null) e.textContent = String(text); return e; };\n"
      + formatierung.JS + _JS.replace("__MODELLE__", json.dumps(list(CHAT_MODELLE))) + "})();\n")

__all__ = ["CSS", "KNOPF", "HTML", "JS"]
