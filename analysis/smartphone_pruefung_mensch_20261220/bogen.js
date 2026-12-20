const K = 'pruefbogen_' + P + '_20261220', F = Object.keys(T);
const leer = {pruefer: P, name: '', datum: '', mensch: false, fertig: false, urteile: {}};
let d;
try { d = JSON.parse(localStorage.getItem(K)) || leer } catch (x) { d = leer }
const $ = (s, w = document) => w.querySelector(s), $$ = (s, w = document) => [...w.querySelectorAll(s)];
const u = p => d.urteile[p] = d.urteile[p] || {};
const NICHT = 'nicht gefunden';

function fehlt(p) {
  const x = u(p), f = [];
  const r = (x.eigenes_r || '').trim().replace(/[−–]/, '-'), n = (x.eigenes_n || '').trim();
  if (r != NICHT && !/^-?[01]?[.,]\d+$/.test(r)) f.push('eigenes r fehlt (Zahl oder "nicht gefunden")');
  if (n != NICHT && !/^\d+$/.test(n)) f.push('eigenes n fehlt (ganze Zahl ohne Punkt oder "nicht gefunden")');
  if (!x.eigene_art) f.push('Korrelationsart fehlt');
  if (!(x.fundstelle || '').trim()) f.push('Fundstelle fehlt');
  F.forEach(q => { if (!x[q]) f.push('offen: ' + T[q]) });
  if (F.some(q => x[q] && x[q] != 'ja') && !(x.kommentar || '').trim()) f.push('Begründung fehlt (eine Antwort ist nein oder unklar)');
  if (!x.ki_gesehen) f.push('Angabe zur KI-Einschätzung fehlt');
  return f;
}

function zeig() {
  let n = 0;
  $$('.studie').forEach(s => {
    const f = fehlt(s.dataset.p), z = $('.zustand', s);
    if (!f.length) n++;
    z.textContent = f.length ? 'noch ' + f.length + ' offen' : 'vollständig';
    z.className = 'zustand' + (f.length ? '' : ' gut');
  });
  $('#stand').textContent = n + ' von ' + $$('.studie').length + ' vollständig';
}

function sichern() {
  d.fertig = false;
  try { localStorage.setItem(K, JSON.stringify(d)) }
  catch (x) { $('#meldung').textContent = 'Der Browser speichert nicht. Nutze „Zwischenstand speichern“.' }
  zeig();
}

function fuellen() {
  $('#name').value = d.name; $('#datum').value = d.datum; $('#mensch').checked = d.mensch;
  $$('.studie').forEach(s => {
    const x = u(s.dataset.p);
    $$('input,select,textarea', s).forEach(i => {
      if (i.type == 'radio') i.checked = x[i.dataset.f] == i.value; else i.value = x[i.dataset.f] || '';
    });
  });
  zeig();
}

document.addEventListener('input', ev => {
  const i = ev.target, s = i.closest('.studie');
  if (i.id == 'laden') return;
  if (s) u(s.dataset.p)[i.dataset.f] = i.value;
  else if (i.id == 'mensch') d.mensch = i.checked;
  else d[i.id] = i.value;
  sichern();
});

function datei(name) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(d, null, 1)], {type: 'application/json'}));
  a.download = name; a.click();
}

$('#zwischen').onclick = () => datei('pruefer_' + P + '_zwischenstand.json');
$('#fertig').onclick = () => {
  const m = [];
  if (!d.name.trim()) m.push('Name fehlt');
  if (!d.datum) m.push('Datum fehlt');
  if (!d.mensch) m.push('Bestätigung oben fehlt');
  $$('.studie').forEach(s => { const f = fehlt(s.dataset.p); if (f.length) m.push($('h2', s).textContent + ': ' + f.join('; ')) });
  if (!m.length) { d.fertig = true; datei('pruefer_' + P + '_fertig.json') }
  $('#meldung').textContent = m.length ? 'Noch nicht fertig:\n' + m.join('\n') : 'Fertig. Gib die Datei pruefer_' + P + '_fertig.json ab.';
};
$('#laden').onchange = async ev => {
  try {
    const x = JSON.parse(await ev.target.files[0].text());
    if (x.pruefer != P) throw 0;
    d = x; sichern(); fuellen(); $('#meldung').textContent = 'Zwischenstand geladen.';
  } catch (x) { $('#meldung').textContent = 'Diese Datei gehört nicht zu Prüfer ' + P + '.' }
};
fuellen();
