"""Formatierte Chat-Antworten: Markdown, Tabellen und LaTeX-Formeln im Browser.

Eigener kleiner Uebersetzer ohne Bibliothek und ohne Netzzugriff. Er baut nur
Elemente und setzt Text mit `textContent`: HTML aus dem Modell bleibt Text.
Formeln werden zu MathML, das der Browser selbst zeichnet. Was der Uebersetzer
nicht kennt, steht unveraendert als Quelltext da, statt falsch zu erscheinen.

Absichtlich nicht unterstuetzt: `_kursiv_` (zerstoert Namen wie `row_id`),
Links und Bilder. `|` im Fliesstext ist keine Tabelle, erst mit Trennzeile.
"""

CSS = """
.md { white-space: normal; }
.md > * { margin: 0 0 8px; }
.md > :last-child { margin-bottom: 0; }
.md .zeilen { white-space: pre-line; }
.md .ueber { font-weight: 650; margin-top: 12px; }
.md .ueber.h1 { font-size: 17px; }
.md .ueber.h2 { font-size: 15.5px; }
.md ul, .md ol { padding-left: 22px; }
.md li { margin: 2px 0; }
.md li > ul, .md li > ol { margin: 2px 0; }
.md code { font-family: ui-monospace, monospace; font-size: .88em; background: #101419;
  border: 1px solid #2b333d; border-radius: 4px; padding: 0 4px; }
.md pre { background: #101419; border: 1px solid #2b333d; border-radius: 7px; padding: 8px 10px; overflow-x: auto; }
.md pre code { border: 0; padding: 0; background: none; white-space: pre; }
.md blockquote { border-left: 3px solid #39434f; padding: 2px 10px; color: #b6c2cd; }
.md hr { border: 0; border-top: 1px solid #2b333d; }
.md .tabelle { overflow-x: auto; border: 1px solid #2b333d; border-radius: 7px; }
.md table { width: 100%; font-size: 13px; font-variant-numeric: tabular-nums; }
.md th { background: #1f2630; color: #c5d0da; font-weight: 600; }
.md th, .md td { overflow-wrap: normal; }
.md tr:last-child td { border-bottom: 0; }
.md .formel { overflow-x: auto; overflow-y: hidden; padding: 4px 0; }
.volltext .vttab { white-space: normal; overflow-x: auto; margin: 8px 0; border: 1px solid #2b333d; border-radius: 7px; }
.volltext table { width: auto; min-width: 100%; font-size: 12.5px; font-variant-numeric: tabular-nums; }
.volltext td { white-space: pre-wrap; overflow-wrap: normal; max-width: 280px; border-right: 1px solid #1c232b; }
.volltext tr:first-child td { background: #1f2630; color: #c5d0da; font-weight: 600; }
.volltext td:first-child { color: #c5d0da; background: #171c22; }
.volltext td:first-child:not(.lose), .md .tabelle tr > :first-child { position: sticky; left: 0; z-index: 1; max-width: 160px; }
.md .tabelle td:first-child { background: #171c22; }
.volltext td.lose { color: #9fb0c0; max-width: none; }
.volltext td:has(mark.ziel) { background: #2a2410; }
.volltext .strich { display: none; }
.volltext .vtueber { font-weight: 650; font-size: 15px; color: #fff; }
.md math { font-family: "Cambria Math", "STIX Two Math", math; font-size: 1.12em; }
"""

JS = r"""
// ------------------------------------------------------------ Formeln (LaTeX -> MathML)
const MATHNS = 'http://www.w3.org/1998/Math/MathML';
const ZEICHEN = {alpha: 'α', beta: 'β', gamma: 'γ', delta: 'δ', epsilon: 'ϵ', varepsilon: 'ε', zeta: 'ζ', eta: 'η',
  theta: 'θ', kappa: 'κ', lambda: 'λ', mu: 'μ', nu: 'ν', xi: 'ξ', pi: 'π', rho: 'ρ', sigma: 'σ', tau: 'τ', phi: 'ϕ',
  varphi: 'φ', chi: 'χ', psi: 'ψ', omega: 'ω', Gamma: 'Γ', Delta: 'Δ', Theta: 'Θ', Lambda: 'Λ', Xi: 'Ξ', Pi: 'Π',
  Sigma: 'Σ', Phi: 'Φ', Psi: 'Ψ', Omega: 'Ω', infty: '∞', partial: '∂', ell: 'ℓ'};
const OPERATOR = {cdot: '⋅', times: '×', div: '÷', pm: '±', mp: '∓', leq: '≤', le: '≤', geq: '≥', ge: '≥', neq: '≠',
  ne: '≠', approx: '≈', sim: '∼', equiv: '≡', propto: '∝', ll: '≪', gg: '≫', to: '→', rightarrow: '→', leftarrow: '←',
  Rightarrow: '⇒', Leftrightarrow: '⇔', in: '∈', notin: '∉', subset: '⊂', cup: '∪', cap: '∩', forall: '∀', exists: '∃',
  nabla: '∇', int: '∫', mid: '|', vert: '|', lvert: '|', rvert: '|', ldots: '…', dots: '…', cdots: '⋯', lbrace: '{',
  rbrace: '}', langle: '⟨', rangle: '⟩', '{': '{', '}': '}', '|': '‖', '%': '%', '#': '#', '&': '&', '$': '$', '_': '_'};
const GROSS = {sum: '∑', prod: '∏'};
const FUNKTION = ['log', 'ln', 'exp', 'sin', 'cos', 'tan', 'tanh', 'artanh', 'arctanh', 'min', 'max', 'lim', 'det'];
const AKZENT = {bar: '¯', overline: '¯', hat: '^', widehat: '^', tilde: '~', vec: '→', dot: '˙'};
const ABSTAND = {',': '.17em', ':': '.22em', ';': '.28em', ' ': '.25em', '!': '0em', quad: '1em', qquad: '2em'};

function mathEl(tag, kinder, attr) {
  const e = document.createElementNS(MATHNS, tag);
  if (typeof kinder === 'string') e.textContent = kinder; else (kinder || []).forEach((k) => e.append(k));
  Object.entries(attr || {}).forEach(([k, v]) => e.setAttribute(k, v)); return e;
}
// Wirft bei allem Unbekannten; der Aufrufer zeigt dann den Quelltext.
function formelTeile(tex) {
  const t = tex.match(/\\[a-zA-Z]+|\\[\s\S]|\d+(?:[.,]\d+)*|\s+|[\s\S]/gu) || []; let i = 0;
  const leer = () => { while (i < t.length && /^\s/.test(t[i])) i++; };
  const reihe = (k) => k.length === 1 ? k[0] : mathEl('mrow', k);
  const roh = () => { leer(); if (t[i] !== '{') throw Error('Klammer fehlt'); i++; let s = '';
    for (let tiefe = 1; ; i++) { if (i >= t.length) throw Error('Klammer offen');
      if (t[i] === '{') tiefe++; if (t[i] === '}' && !--tiefe) { i++; return s; } s += t[i]; } };
  const arg = () => { leer(); if (i >= t.length) throw Error('Argument fehlt');
    if (t[i] === '{') { i++; const k = folge(['}']); i++; return reihe(k); }
    if (/^\d{2,}$/.test(t[i])) { const z = t[i]; t.splice(i, 1, z[0], z.slice(1)); }   // x^23 = x^2 3
    return atom(); };
  const klammer = () => { leer(); let z = t[i++]; if (z === undefined) throw Error('Klammer fehlt');
    if (z[0] === '\\') { z = OPERATOR[z.slice(1)]; if (!z) throw Error('Klammer unbekannt'); } return z === '.' ? '' : z; };
  function umgebung() {
    const name = roh().replace('*', ''); const rand = {matrix: ['', ''], pmatrix: ['(', ')'], bmatrix: ['[', ']'],
      vmatrix: ['|', '|'], cases: ['{', ''], aligned: ['', ''], align: ['', '']}[name];
    if (!rand) throw Error('Umgebung unbekannt'); const zeilen = [[]];
    for (;;) { zeilen[zeilen.length - 1].push(mathEl('mtd', folge(['&', '\\\\', '\\end'])));
      const z = t[i++]; if (z === '\\\\') zeilen.push([]); else if (z === '\\end') { roh(); break; } }
    const art = name === 'cases' ? 'left' : name.startsWith('align') ? 'right left' : 'center';
    const tab = mathEl('mtable', zeilen.map((z) => mathEl('mtr', z)), {columnalign: art});
    return mathEl('mrow', [mathEl('mo', rand[0], {stretchy: 'true'}), tab, mathEl('mo', rand[1], {stretchy: 'true'})]);
  }
  function atom() {
    leer(); const z = t[i++]; if (z === undefined) throw Error('Ende');
    if (z === '{') { const k = folge(['}']); i++; return reihe(k); }
    if (z[0] === '\\') { const n = z.slice(1);
      if (n === 'frac' || n === 'dfrac' || n === 'tfrac') { const a = arg(); return mathEl('mfrac', [a, arg()]); }
      if (n === 'binom') { const a = arg(); return mathEl('mrow', [mathEl('mo', '('), mathEl('mfrac', [a, arg()], {linethickness: '0'}), mathEl('mo', ')')]); }
      if (n === 'sqrt') { leer(); if (t[i] !== '[') return mathEl('msqrt', [arg()]);
        i++; const g = reihe(folge([']'])); i++; return mathEl('mroot', [arg(), g]); }
      if (['text', 'textbf', 'textit', 'mbox'].includes(n)) return mathEl('mtext', roh().replace(/\\([_%&#$])/g, '$1').replace(/^ | $/g, '\u00a0'));
      if (n === 'operatorname' || n === 'mathrm') return mathEl('mi', roh().replace(/\\[,;: ]/g, ' '), {mathvariant: 'normal'});
      if (n === 'mathbf' || n === 'boldsymbol' || n === 'bm') return mathEl('mrow', [arg()], {style: 'font-weight:bold'});
      if (n === 'left') { const a = klammer(); const k = folge(['\\right']); i++; const b = klammer();
        return mathEl('mrow', [mathEl('mo', a, {stretchy: 'true'}), ...k, mathEl('mo', b, {stretchy: 'true'})]); }
      if (/^[bB]igg?[lr]?$/.test(n)) return mathEl('mo', klammer());
      if (n === 'begin') return umgebung();
      if (n === 'displaystyle' || n === 'limits' || n === 'nolimits') return mathEl('mrow', []);
      if (Object.hasOwn(AKZENT, n)) return mathEl('mover', [arg(), mathEl('mo', AKZENT[n], {stretchy: n === 'overline' ? 'true' : 'false'})], {accent: 'true'});
      if (Object.hasOwn(ABSTAND, n)) return mathEl('mspace', [], {width: ABSTAND[n]});
      if (Object.hasOwn(GROSS, n)) return mathEl('mo', GROSS[n], {movablelimits: 'true', largeop: 'true'});
      if (Object.hasOwn(ZEICHEN, n)) return mathEl('mi', ZEICHEN[n]);
      if (Object.hasOwn(OPERATOR, n)) return mathEl('mo', OPERATOR[n]);
      if (FUNKTION.includes(n)) return mathEl('mi', n);
      throw Error('unbekannt: ' + z); }
    if (/^\d/.test(z)) return mathEl('mn', z);
    if (/^\p{L}$/u.test(z)) return mathEl('mi', z);
    if (z === "'") return mathEl('mo', '′');
    if ('^_&}'.includes(z)) throw Error('unerwartet: ' + z);
    return mathEl('mo', z === '-' ? '−' : z, '()[]|'.includes(z) ? {stretchy: 'false'} : {});
  }
  function folge(ende) {
    const aus = [];
    for (;;) { leer(); if (i >= t.length) { if (ende.length) throw Error('Ende fehlt'); return aus; }
      if (ende.includes(t[i])) return aus;
      const basis = atom(); let tief = null, hoch = null;
      for (leer(); t[i] === '^' || t[i] === '_'; leer()) { const z = t[i++];
        if (z === '^') { if (hoch) throw Error('doppelt'); hoch = arg(); } else { if (tief) throw Error('doppelt'); tief = arg(); } }
      const gross = Object.values(GROSS).includes(basis.textContent) || ['lim', 'min', 'max'].includes(basis.textContent);
      aus.push(tief && hoch ? mathEl(gross ? 'munderover' : 'msubsup', [basis, tief, hoch])
        : tief ? mathEl(gross ? 'munder' : 'msub', [basis, tief]) : hoch ? mathEl(gross ? 'mover' : 'msup', [basis, hoch]) : basis); }
  }
  return folge([]);
}
function formel(tex, gross) {
  try { return mathEl('math', [mathEl('mrow', formelTeile(tex.trim()))], gross ? {display: 'block'} : {}); }
  catch (e) { return el('code', '', tex.trim()); }
}

// ------------------------------------------------------------ Markdown -> Elemente
const SPANNE = new RegExp([
  /(`+)([^`]|[^`][\s\S]*?[^`])\1(?!`)/, /\$\$([\s\S]+?)\$\$/, /\\\[([\s\S]+?)\\\]/, /\\\(([\s\S]+?)\\\)/,
  /(?<![\w$\\])\$(?![\s$])((?:[^$\n\\]|\\[\s\S])*?(?:[^\s$\\]|\\[^\s]))\$(?![\w$])/, /(?<![\d*])\*\*(?=\S)([\s\S]*?\S)\*\*(?!\*)/,
  /(?<![\w*)])\*(?![\s*])([^*\n]*[^\s*])\*(?![\w*])/, /~~(?=\S)([\s\S]*?\S)~~/, /\\([*`$|~#\\])/].map((r) => r.source).join('|'));
function inline(ziel, text) {
  let rest = text;
  for (let m = SPANNE.exec(rest); m; m = SPANNE.exec(rest)) {
    ziel.append(rest.slice(0, m.index)); const [, , code, dd, eckig, rund, d, fett, kursiv, weg, zeichen] = m;
    const innen = (tag, t) => ziel.append(inline(el(tag), t));
    if (code !== undefined) ziel.append(el('code', '', code.trim() || code));
    else if (dd !== undefined || eckig !== undefined) ziel.append(formel(dd !== undefined ? dd : eckig, true));
    else if (rund !== undefined || d !== undefined) ziel.append(formel(rund !== undefined ? rund : d, false));
    else if (fett !== undefined) innen('strong', fett);
    else if (kursiv !== undefined) innen('em', kursiv);
    else if (weg !== undefined) innen('del', weg);
    else ziel.append(zeichen);
    rest = rest.slice(m.index + m[0].length); }
  ziel.append(rest); return ziel;
}
// Trennt an |, aber nicht in `Code`, $Formel$ oder nach \.
function zellen(zeile) {
  const aus = ['']; const s = zeile.trim().replace(/^\|/, '');
  for (const m of s.matchAll(/`[^`]*`|\$[^$\n]+\$|\\\([\s\S]*?\\\)|\\\||[\s\S]/g)) {
    if (m[0] === '|') aus.push(''); else aus[aus.length - 1] += m[0] === '\\|' ? '|' : m[0]; }
  if (aus.length > 1 && !aus[aus.length - 1].trim()) aus.pop();
  return aus.map((z) => z.trim());
}
const TRENNZEILE = /^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$/;
const PUNKT = /^(\s*)([-*+•]|\d{1,3}[.)])\s+(.*)$/;
function markdown(ziel, text) {
  const z = String(text || '').replace(/\r\n?/g, '\n').split('\n'); let i = 0;
  const istTabelle = (k) => k + 1 < z.length && z[k].includes('|') && z[k + 1].includes('|') && TRENNZEILE.test(z[k + 1])
    && zellen(z[k]).length === zellen(z[k + 1]).length;
  const beginnt = (k) => /^\s*(```|#{1,6}\s|>|\$\$|\\\[)/.test(z[k]) || PUNKT.test(z[k]) || /^\s*([-*_])(\s*\1){2,}\s*$/.test(z[k]) || istTabelle(k);
  function liste() {
    const [, tief, art] = PUNKT.exec(z[i]); const nr = /^\d/.test(art); const l = el(nr ? 'ol' : 'ul');
    if (nr && parseInt(art, 10) !== 1) l.setAttribute('start', parseInt(art, 10));
    let punkt = null;
    while (i < z.length) { const m = PUNKT.exec(z[i]);
      if (m && m[1].length > tief.length + 1 && punkt) { punkt.append(liste()); continue; }
      if (m && m[1].length + 1 >= tief.length && /^\d/.test(m[2]) === nr) { punkt = el('li'); l.append(punkt); i++;
        let t = m[3]; while (i < z.length && /^\s+\S/.test(z[i]) && !beginnt(i)) t += '\n' + z[i++].trim();
        const s = el('span', 'zeilen'); punkt.append(inline(s, t)); continue; }
      if (!z[i].trim() && i + 1 < z.length) { const n = PUNKT.exec(z[i + 1]);   // Leerzeile zwischen Punkten
        if (n && (n[1].length > tief.length + 1 || /^\d/.test(n[2]) === nr) && n[1].length + 1 >= tief.length) { i++; continue; } }
      return l; }
    return l;
  }
  while (i < z.length) {
    const zeile = z[i]; let m;
    if (!zeile.trim()) { i++; continue; }
    if ((m = /^\s*```/.exec(zeile))) { const code = []; for (i++; i < z.length && !/^\s*```\s*$/.test(z[i]); i++) code.push(z[i]);
      i++; const p = el('pre'); p.append(el('code', '', code.join('\n'))); ziel.append(p); continue; }
    if ((m = /^\s*(\$\$|\\\[)/.exec(zeile))) { const zu = m[1] === '$$' ? '$$' : '\\]'; let k = i; let t = zeile.trim().slice(2);
      while (!t.includes(zu) && k + 1 < z.length) t += '\n' + z[++k];
      const e = t.indexOf(zu); if (e >= 0 && !t.slice(e + 2).replace(/[.,;]/, '').trim()) {
        const f = el('div', 'formel'); f.append(formel(t.slice(0, e), true)); ziel.append(f); i = k + 1; continue; } }
    if (istTabelle(i)) { const rand = zellen(z[i + 1]).map((c) => c.endsWith(':') ? (c.startsWith(':') ? 'center' : 'right') : '');
      const tab = el('table'), kopf = el('thead'), rumpf = el('tbody');
      const reihe = (tag, s) => { const r = el('tr'); const c = zellen(s); rand.forEach((a, k) => {
        const x = inline(el(tag), c[k] || ''); if (a) x.style.textAlign = a; r.append(x); });
        c.slice(rand.length).forEach((u) => r.append(inline(el(tag), u))); return r; };   // nichts verschlucken
      kopf.append(reihe('th', z[i])); for (i += 2; i < z.length && z[i].includes('|'); i++) rumpf.append(reihe('td', z[i]));
      tab.append(kopf, rumpf); const h = el('div', 'tabelle'); h.append(tab); ziel.append(h); continue; }
    if ((m = /^\s*(#{1,6})\s+(.*?)\s*#*$/.exec(zeile))) { ziel.append(inline(el('div', 'ueber h' + m[1].length), m[2])); i++; continue; }
    if (/^\s*([-*_])(\s*\1){2,}\s*$/.test(zeile)) { ziel.append(el('hr')); i++; continue; }
    if (/^\s*>/.test(zeile)) { const q = []; for (; i < z.length && /^\s*>/.test(z[i]); i++) q.push(z[i].replace(/^\s*>\s?/, ''));
      ziel.append(markdown(el('blockquote'), q.join('\n'))); continue; }
    if (PUNKT.test(zeile)) { ziel.append(liste()); continue; }
    const absatz = [z[i++]]; while (i < z.length && z[i].trim() && !beginnt(i)) absatz.push(z[i++]);
    ziel.append(inline(el('div', 'zeilen'), absatz.join('\n')));
  }
  return ziel;
}

// ------------------------------------------------------------ Volltext
// Nur die Darstellung aendert sich: der Textinhalt der Elemente ist Zeichen fuer
// Zeichen der Originaltext (Trennstriche und Umbrueche sind versteckt, nicht weg).
// Positionen von Belegen, Suche und Markierung gelten deshalb weiter.
// marken: [[von, bis, klasse]] ohne Ueberlappung; wert: [von, bis] im Beleg oder null.
function zeichneText(box, text, marken, wert) {
  const stueck = (ziel, von, bis) => {
    const grenzen = new Set([von, bis]);
    marken.forEach((m) => { grenzen.add(m[0]); grenzen.add(m[1]); }); if (wert) wert.forEach((w) => grenzen.add(w));
    const g = [...grenzen].filter((x) => x >= von && x <= bis).sort((a, b) => a - b); let letzte = null, mark = null;
    for (let i = 0; i + 1 < g.length; i++) { const [a, b] = [g[i], g[i + 1]]; const t = text.slice(a, b);
      const m = marken.find((x) => x[0] <= a && b <= x[1]);
      if (!m) { ziel.append(document.createTextNode(t)); continue; }
      if (m !== letzte) { mark = el('mark', m[2]); ziel.append(mark); letzte = m; }
      const zahl = m[2] === 'ziel' && wert && wert[0] <= a && b <= wert[1];
      mark.append(zahl ? el('span', 'zahl', t) : document.createTextNode(t)); } };
  const versteckt = (ziel, von, bis) => { if (bis > von) ziel.append(el('span', 'strich', text.slice(von, bis))); };
  const z = []; for (let p = 0; p <= text.length;) { let e = text.indexOf('\n', p); e = e < 0 ? text.length : e; z.push([p, e]); p = e + 1; }
  const roh = (k) => text.slice(z[k][0], z[k][1]);
  const ende = (k) => Math.min(text.length, z[k][1] + 1);   // mit Zeilenumbruch
  const reihe = (k) => { const s = roh(k).trim(); return s.startsWith('|') ? s.length > 1 : s.split('|').length > 2; };
  const leer = (k) => k < 0 || k >= z.length || !roh(k).trim();
  function tabelle(von, bis) {
    const zeilen = [];
    for (let k = von; k < bis; k++) { const c = []; let p = z[k][0] + (roh(k).length - roh(k).trimStart().length);
      if (text[p] === '|') p++;
      for (let i = p; i <= z[k][1]; i++) if (i === z[k][1] || text[i] === '|') { c.push([p, i]); p = i + 1; }
      zeilen.push(c); }
    // Nur Zeilen mit der haeufigsten Zellenzahl stehen in Spalten. Andere (verbundene
    // Koepfe) bleiben lose: eine geratene Spalte waere eine falsche Zuordnung.
    const strich = (k) => /^[\s|:-]*-{3}[\s|:-]*$/.test(roh(k));
    const zahl = {}; zeilen.forEach((c, i) => { if (!strich(von + i)) zahl[c.length] = (zahl[c.length] || 0) + 1; });
    const n = Number(Object.keys(zahl).sort((a, b) => zahl[b] - zahl[a] || b - a)[0] || 1);
    const tab = el('table'), rumpf = el('tbody');
    zeilen.forEach((c, i) => { const k = von + i; const r = el('tr');
      if (strich(k)) { r.className = 'strich'; const td = el('td'); td.append(text.slice(z[k][0], ende(k))); r.append(td); }
      else if (c.length !== n) { const td = el('td', 'lose'); td.setAttribute('colspan', n); stueck(td, z[k][0], z[k][1]); versteckt(td, z[k][1], ende(k)); r.append(td); }
      else { let p = z[k][0]; c.forEach(([a, b], j) => { const td = el('td'); versteckt(td, p, a); stueck(td, a, b); p = b;
        if (j === n - 1) versteckt(td, b, ende(k)); r.append(td); }); }
      rumpf.append(r); });
    tab.append(rumpf); const h = el('div', 'vttab'); h.append(tab); return h;
  }
  let offen = 0; const bisher = (p) => { if (p > offen) stueck(box, offen, p); };
  for (let k = 0; k < z.length; k++) {
    let m = k; while (m < z.length && reihe(m)) m++;
    if (m - k >= 2) { bisher(z[k][0]); box.append(tabelle(k, m)); offen = ende(m - 1); k = m - 1; continue; }
    const s = roh(k).trim(); const raute = /^\s*#{1,6}\s+(?=\S)/.exec(roh(k));
    if (raute || (s.length > 2 && s.length <= 70 && /^(\d+(\.\d+)*\.?\s+)?\p{Lu}/u.test(s) && !/[.,;:|)\d]$/.test(s) && leer(k + 1) && (leer(k - 1) || reihe(k - 1)))) {
      bisher(z[k][0]); const u = el('span', 'vtueber'); const ab = z[k][0] + (raute ? raute[0].length : 0);
      versteckt(u, z[k][0], ab); stueck(u, ab, z[k][1]); box.append(u); offen = z[k][1]; }
  }
  bisher(text.length);
}
"""

__all__ = ["CSS", "JS"]
