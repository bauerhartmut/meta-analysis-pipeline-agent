"""Markdown, Tabellen und Formeln im Chat: der echte JS-Code laeuft in Node."""
from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from research_agent.meta.copilot import copilot_ui, dialog, formatierung

NODE = shutil.which("node")
STUB = r"""
class E { constructor(t) { this.tag = t; this.k = []; this.a = {}; this.style = {}; this.className = ''; }
  append(...x) { this.k.push(...x.filter((y) => y !== '')); }
  setAttribute(n, v) { this.a[n] = String(v); }
  set textContent(t) { this.k = t === '' ? [] : [String(t)]; }
  get textContent() { return this.k.map((x) => typeof x === 'string' ? x : x.textContent).join(''); }
  zeig() { const s = (x) => x.replace(/&/g, '&amp;').replace(/</g, '&lt;');
    return '<' + this.tag + '>' + this.k.map((x) => typeof x === 'string' ? s(x) : x.zeig()).join('') + '</' + this.tag + '>'; } }
const document = {createElement: (t) => new E(t), createElementNS: (n, t) => new E(t)};
function el(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls;
  if (text !== undefined && text !== null) e.textContent = String(text); return e; }
"""
ENDE = r"""
const faelle = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(faelle.map((f) => markdown(el('x'), f).zeig().slice(3, -4))));
"""


def _html(*texte):
    if NODE is None:
        pytest.skip("Node fehlt")
    p = subprocess.run([NODE, "-e", STUB + formatierung.JS + ENDE], input=json.dumps(texte),
                       capture_output=True, text=True, encoding="utf-8", timeout=20)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_fett_und_liste_wie_im_chat():
    h = _html("**Was die Tabelle zeigt (Zeile 7, PSS):**\n- CAMS-R: −.686\n- FFMQ-DES: −.321\n\n**Fazit:** r = −.321")[0]
    assert "<strong>Was die Tabelle zeigt (Zeile 7, PSS):</strong>" in h and "**" not in h
    assert h.count("<li>") == 2 and "<strong>Fazit:</strong> r = −.321" in h


def test_tabelle_und_striche_im_text():
    tab, zitat, formel = _html("| Skala | r |\n|:--|--:|\n| CAMS-R | **−.686** |\n| DES | −.321 |\ndanach",
                               "|Perceived stress|–0.076 (–0.17; 0.02)|0.160* (0.05; 0.27)|0.137* (0.03; 0.24)|–",
                               "| a | b |\n|---|---|\n| $|r|$ | `x|y` |")
    assert tab.count("<tr>") == 3 and "<th>Skala</th>" in tab and "<strong>−.686</strong>" in tab
    assert tab.endswith("<div>danach</div>")
    assert "<table>" not in zitat and "<em>" not in zitat and "0.160* (0.05" in zitat
    assert formel.count("<td>") == 2 and "<code>x|y</code>" in formel and "<math>" in formel


def test_formeln():
    h = _html(r"Fisher: $z = \frac{1}{2}\ln\left(\frac{1+r}{1-r}\right)$", "$$\n\\hat{\\theta} = \\frac{\\sum_{i=1}^k w_i z_i}{\\sum w_i}\n$$",
              r"\(I^2 = 75\,\%\) und \[SE = \frac{1}{\sqrt{n-3}}\]", r"$\tau^2$, $x^23$ und $r_{\text{max}}$")
    assert "<mfrac><mn>1</mn><mn>2</mn></mfrac>" in h[0] and "<mi>ln</mi>" in h[0]
    assert "<munderover>" in h[1] and "<mover>" in h[1]
    assert "<msqrt>" in h[2] and h[2].count("<math>") == 2
    assert "<msup><mi>x</mi><mn>2</mn></msup><mn>3</mn>" in h[3] and "<mtext>max</mtext>" in h[3]
    assert all("<code>" not in x for x in h)


def test_unbekannte_oder_halbe_formel_bleibt_quelltext():
    a, b, c, d = _html(r"$\foo{x}$", r"$\frac{1}{2$", "kostet 5$ oder 10$ mehr", "$$\\frac{1")
    assert a == r"<div><code>\foo{x}</code></div>" and r"<code>\frac{1}{2</code>" in b
    assert c == "<div>kostet 5$ oder 10$ mehr</div>" and "\\frac{1" in d


def test_html_bleibt_text_und_namen_heil():
    a, b = _html("<img src=x onerror=alert(1)> **<b>x</b>**", "row_id 50b01 ist human_approved, p < .05 * 3 * 4")
    assert "<img" not in a and "&lt;img" in a and "&lt;b>" in a
    assert b == "<div>row_id 50b01 ist human_approved, p &lt; .05 * 3 * 4</div>"


def test_verschachtelt_nummeriert_und_code():
    a, b, c = _html("1. eins\n   - innen\n\n2. zwei", "```\n| a | b |\n**x**\n```\n# Titel\n> Zitat\n---", "- offen\n```\nnie zu")
    assert a.count("<ol>") == 1 and a.count("<li>") == 3 and "<ul>" in a
    assert "<pre><code>| a | b |\n**x**</code></pre>" in b and "<blockquote>" in b and "<hr>" in b
    assert "nie zu" in c


def test_jeder_anfang_einer_antwort_laesst_sich_zeichnen():
    ganz = "**A** $\\frac{1}{\\sqrt{n}}$\n\n| a | b |\n|---|---|\n| 1 | $x_i$ |\n\n1. x\n   - y\n$$\\begin{cases} a & b \\\\ c & d \\end{cases}$$\n`z`"
    assert len(_html(*[ganz[:i] for i in range(len(ganz) + 1)])) == len(ganz) + 1


def test_seite_und_prompt():
    seite = copilot_ui.seite("L1")
    assert "function markdown(" in seite and ".md table" in seite and "innerHTML" not in seite
    assert "Markdown-Tabelle" in dialog.system_prompt() and "$$" in dialog.system_prompt()


def test_signifikanzsterne_bleiben_stehen():
    a, b = _html("PSS: −.686**|−.321**|−.367** und .12*, .13*", "**r = −.321**, p")
    assert a == "<div>PSS: −.686**|−.321**|−.367** und .12*, .13*</div>"
    assert b == "<div><strong>r = −.321</strong>, p</div>"


TEXT_ENDE = r"""
document.createTextNode = (t) => { const e = new E('#'); e.k = [String(t)]; e.zeig = () => t.replace(/</g, '&lt;'); return e; };
const faelle = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const suche = (e, f, aus = []) => { if (typeof e !== 'string') { if (f(e)) aus.push(e); e.k.forEach((x) => suche(x, f, aus)); } return aus; };
process.stdout.write(JSON.stringify(faelle.map(([t, marken, wert]) => { const b = el('x'); zeichneText(b, t, marken, wert);
  return {gleich: b.textContent === t, html: b.zeig(), tabellen: suche(b, (e) => e.tag === 'table').length,
    zeilen: suche(b, (e) => e.tag === 'tr').map((r) => r.k.map((c) => suche(c, (x) => x.className === 'strich').reduce((s, x) => s.replace(x.textContent, ''), c.textContent))),
    ziel: suche(b, (e) => e.tag === 'mark' && e.className === 'ziel').map((e) => e.textContent),
    zahl: suche(b, (e) => e.className === 'zahl').map((e) => e.textContent), ueber: suche(b, (e) => e.className === 'vtueber').map((e) => e.textContent)}; })));
"""


def _volltext_js(*faelle):
    if NODE is None:
        pytest.skip("Node fehlt")
    p = subprocess.run([NODE, "-e", STUB + formatierung.JS + TEXT_ENDE], input=json.dumps(faelle),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout)


def test_volltext_tabelle_behaelt_jedes_zeichen_und_die_marken():
    t = ("Intro | Text.\n\n| |DM|ER\n|ER|0.092|\u2013|\n|A|B\n|---|---|---|\n|PS|\u20130.076 (x)|0.160*\nCorrelations\n\nEnde <b>.")
    zitat = "|PS|\u20130.076 (x)|0.160*"
    v = t.index(zitat)
    w = t.index("0.076")
    r, ohne = _volltext_js([t, [[v, v + len(zitat), "ziel"]], [w, w + 5]], [t, [], None])
    assert r["gleich"] and ohne["gleich"] and r["tabellen"] == 1
    assert r["zeilen"][0] == [" ", "DM", "ER"] and r["zeilen"][-1] == ["PS", "\u20130.076 (x)", "0.160*"]
    assert ["|ER|0.092|\u2013|"] in r["zeilen"] and ["|A|B"] in r["zeilen"]      # andere Zellenzahl: lose
    assert "".join(r["ziel"]) == zitat.replace("|", "") and r["zahl"] == ["0.076"]
    assert r["ueber"] == ["Correlations"] and "&lt;b>" in r["html"]


def test_volltext_zufaellig_bleibt_zeichengleich():
    import random

    z = random.Random(5)
    faelle = []
    for _ in range(300):
        t = "".join(z.choice("|||\n\nab1 -#.*\u2013") for _ in range(z.randrange(120)))
        a, b = sorted(z.randrange(len(t) + 1) for _ in range(2))
        c = z.randint(b, len(t))
        faelle.append([t, [[a, b, "ziel"], [b, c, "such"]], [a, (a + b) // 2]])
    assert all(r["gleich"] for r in _volltext_js(*faelle, ["", [], None]))
