"""Master-Detail-Review-Workbench fuer einen hybriden Metaanalyse-Lauf.

Der hybride Lauf pausiert nach Extraktion, Vergleichs-Gate und Span-Pruefung.
Diese Oberflaeche zeigt den Zwischenstand (`berichte/review.json`), nimmt
menschliche Entscheidungen je Zeile entgegen und loest auf Knopfdruck das
Pooling aus.

Aufbau: links eine Liste aller Studien (Zeilen, Abstinenzen, verworfene
Kandidaten), rechts die Extraktionskarte mit 2x2-Raster, Doppellektuere,
Vergleichs-Gate, Span-Status und Live-Effekt-Rechner - darunter der
gespeicherte Volltext mit hervorgehobener Wertzeile, Kopfzeile und
Treffersuche.

Drei Regeln, die die Oberflaeche durchsetzt:

1. **Ein Zitat ohne Treffer im Volltext ist keine Korrektur.** Wird das Zitat
   geaendert, laeuft `locate_quote` gegen den gespeicherten Volltext; ohne
   Treffer bleibt alles, wie es war.
2. **Zahlen werden geprueft, nicht geglaubt.** `events > n` wird abgelehnt.
3. **Der Mensch entscheidet je Zeile.** Offen, freigegeben, bearbeitet,
   abgelehnt - jede Entscheidung steht in `review.json` und in der Lauf-DB.

Alles laeuft offline: kein CDN, kein Fremd-JavaScript, nur Standardbibliothek
im Server und eingebettetes CSS/JS im Browser. Der Server bindet nur an
`127.0.0.1`.
"""

from __future__ import annotations

import base64
import html
import json
import math
import re
import sqlite3
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple
from urllib.parse import parse_qs

from . import (pooling, review, review_markdown, review_modell, review_pruefung,
               review_upload, review_ursache)
from .convert import g_from_2x2, log_or_from_2x2
from ..models import now_iso

# ---------------------------------------------------------------------- CSS
CSS = """
:root { --bg:#0f1419; --panel:#161d24; --card:#1b242d; --line:#2b3742;
        --ink:#e7edf3; --muted:#93a3b3; --accent:#2f9e6b; --accent2:#3b82f6;
        --warn:#e0a72a; --bad:#d9534f; --quote:#3a3320; --kopf:#1e2f45; }
* { box-sizing:border-box; }
html, body { height:100%; margin:0; }
body { font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
       background:var(--bg); color:var(--ink); font-size:14px; }
a { color:inherit; }

header.top { position:sticky; top:0; z-index:20; display:flex; flex-wrap:wrap;
  gap:.8rem; align-items:center; padding:.55rem .9rem; background:var(--panel);
  border-bottom:1px solid var(--line); }
.brand { display:flex; align-items:center; gap:.5rem; font-weight:600; }
.brand h1 { font-size:.98rem; margin:0; font-weight:600; letter-spacing:.2px; }
.badge { font-size:.72rem; padding:.12rem .45rem; border-radius:999px;
  border:1px solid var(--line); color:var(--muted); white-space:nowrap; }
.badge.approved { color:#bfe9d1; border-color:#2f6b4c; background:#16301f; }
.badge.rejected { color:#f2c2c1; border-color:#7a3230; background:#331a19; }
.badge.edited { color:#cfe0ff; border-color:#33507f; background:#17233a; }
.badge.open { color:var(--muted); }
.badge.stopped { color:#f5dfa5; border-color:#8a6b22; background:#2e2612; }
details.pico { border:1px solid var(--line); border-radius:8px; padding:.15rem .5rem;
  background:var(--card); }
details.pico summary { cursor:pointer; font-size:.8rem; color:var(--muted);
  list-style:none; padding:.15rem 0; }
details.pico[open] summary { margin-bottom:.3rem; color:var(--ink); }
.pico-grid { display:grid; grid-template-columns:repeat(4,minmax(8rem,1fr));
  gap:.35rem .8rem; font-size:.76rem; max-width:70vw; }
.pico-grid div span { display:block; color:var(--muted); font-size:.68rem;
  text-transform:uppercase; letter-spacing:.4px; }
.top-right { margin-left:auto; display:flex; align-items:center; gap:.8rem;
  flex-wrap:wrap; }
.progress { min-width:12rem; }
.progress .bar { height:6px; background:#0b1015; border-radius:999px;
  overflow:hidden; border:1px solid var(--line); }
.progress .bar i { display:block; height:100%; width:0; background:var(--accent);
  transition:width .2s ease; }
.progress .txt { font-size:.74rem; color:var(--muted); display:block;
  margin-top:.2rem; }
.pool { display:flex; gap:.35rem; flex-wrap:wrap; font-size:.75rem; }
.chip { border:1px solid var(--line); background:var(--card); border-radius:6px;
  padding:.16rem .4rem; color:var(--muted); }
.chip b { color:var(--ink); font-weight:600; }
.btn { font:inherit; border-radius:6px; border:1px solid var(--line);
  background:#202a33; color:var(--ink); padding:.35rem .6rem; cursor:pointer; }
.btn:hover { border-color:#41525f; }
.btn.primary { background:var(--accent); border-color:var(--accent); color:#04220f;
  font-weight:600; }
.btn.ok { background:#1f4d36; border-color:#2f6b4c; }
.btn.no { background:#4a2321; border-color:#7a3230; }
.btn.small { font-size:.76rem; padding:.2rem .45rem; }

/* Drei Spalten: Studienliste (einklappbar) | Volltext als A4-Seite |
   Extraktion. Jede Spalte scrollt fuer sich, die Seite selbst nicht. */
main.split { display:grid; grid-template-columns:minmax(15rem,19rem) minmax(0,1fr);
  gap:.8rem; padding:.8rem; height:calc(100vh - var(--kopf, 60px));
  box-sizing:border-box; align-items:stretch;
  transition:grid-template-columns .15s ease; }
main.split.ohne-liste { grid-template-columns:2.2rem minmax(0,1fr); }
main.split.ohne-liste aside.sidebar > :not(.liste-kopf) { display:none; }
main.split.ohne-liste .liste-kopf { flex-direction:column; }
main.split.ohne-liste .liste-kopf .liste-titel { writing-mode:vertical-rl;
  transform:rotate(180deg); }
.liste-kopf { display:flex; align-items:center; gap:.4rem; }
.liste-kopf .liste-titel { font-size:.74rem; color:var(--muted);
  text-transform:uppercase; letter-spacing:.5px; flex:1; }
#btn-liste { min-width:1.8rem; }
/* "Volltext gross": die Extraktionskarte weicht, der Reader nimmt den Platz. */
main.gross section.work > #card { display:none; }
main.gross section.work { grid-template-columns:minmax(0,1fr); }
aside.sidebar { display:flex; flex-direction:column; gap:.5rem; min-height:0;
  min-width:0; }
section.work { min-width:0; }
.card, .zeilen, .md, pre.text { min-width:0; }
input[type=text], input[type=number], input[type=search] {
  font:inherit; background:#0e141a; color:var(--ink); border:1px solid var(--line);
  border-radius:6px; padding:.3rem .45rem; width:100%; }
.tabs { display:flex; gap:.25rem; flex-wrap:wrap; }
.tab { font-size:.74rem; padding:.15rem .45rem; border-radius:999px;
  border:1px solid var(--line); background:var(--card); color:var(--muted);
  cursor:pointer; }
.tab.active, .tab.aktiv { background:var(--accent2); border-color:var(--accent2);
  color:#04121f; font-weight:600; }
ul.list { list-style:none; margin:0; padding:0; overflow:auto; min-height:0;
  flex:1; border:1px solid var(--line); border-radius:8px; background:var(--panel); }
ul.list li { padding:.45rem .55rem; border-bottom:1px solid var(--line);
  cursor:pointer; display:grid; gap:.15rem; }
ul.list li:hover { background:#1d2730; }
ul.list li.active { background:#22303b; box-shadow:inset 3px 0 0 var(--accent2); }
li .row1 { display:flex; align-items:center; gap:.4rem; }
li .pmc { font-family:ui-monospace,Consolas,monospace; font-size:.78rem; }
li .title { color:var(--muted); font-size:.74rem; line-height:1.25;
  display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical;
  overflow:hidden; }

section.work { display:grid; gap:.8rem; min-height:0;
  grid-template-columns:minmax(0, calc(210mm + 1.6rem)) minmax(24rem, 1fr);
  grid-template-rows:minmax(0,1fr); }
/* Volltext links als A4-Seite (210 mm breit), Extraktion rechts daneben. */
.card.reader { order:1; height:auto; min-height:0; }
#card { order:2; max-height:none; overflow:auto; min-height:0; }
.card.reader .md, .card.reader pre.text { width:100%; max-width:210mm;
  margin:0 auto; box-shadow:0 0 0 1px #1c2833, 0 6px 18px rgba(0,0,0,.35); }
.card.reader .md { padding:1.1rem 1.4rem; }
.card { background:var(--panel); border:1px solid var(--line); border-radius:10px;
  padding:.7rem .8rem; min-height:0; max-width:100%; overflow:hidden; }
h2 { font-size:.85rem; margin:0 0 .5rem; text-transform:uppercase;
  letter-spacing:.5px; color:var(--muted); }
h3 { font-size:.8rem; margin:.7rem 0 .35rem; color:var(--muted); }
.grid2 { display:grid; grid-template-columns:1fr 1fr; gap:.7rem; }
.arm { border:1px solid var(--line); border-radius:8px; padding:.5rem .6rem;
  background:var(--card); }
.arm h4 { margin:0 0 .35rem; font-size:.78rem; color:var(--muted); font-weight:600; }
.arm .name { font-size:.72rem; color:var(--muted); margin-bottom:.35rem; }
.fields { display:flex; gap:.5rem; }
.field { flex:1; }
.field label { display:block; font-size:.7rem; color:var(--muted); margin-bottom:.15rem; }
.meta { display:grid; grid-template-columns:repeat(auto-fit,minmax(11rem,1fr));
  gap:.4rem .8rem; font-size:.76rem; margin-top:.6rem; }
.meta div span { color:var(--muted); }
.meta .mono { font-family:ui-monospace,Consolas,monospace; }
.calc { display:flex; gap:.4rem; flex-wrap:wrap; margin-top:.6rem; }
.calc .chip b { font-variant-numeric:tabular-nums; }
.actions { display:flex; gap:.45rem; flex-wrap:wrap; margin-top:.7rem;
  align-items:center; }
.actions .hint { font-size:.72rem; color:var(--muted); }
.error { color:#f2c2c1; font-size:.78rem; margin-top:.4rem; }
.snippet { margin-top:.6rem; font-family:ui-monospace,Consolas,monospace;
  font-size:.74rem; background:#0e141a; border:1px solid var(--line);
  border-radius:6px; padding:.4rem .5rem; max-height:7rem; overflow:auto;
  white-space:pre-wrap; }
.snippet mark { background:#6b5a13; color:#ffe9a8; }

.reader { display:flex; flex-direction:column; min-height:0; }
main.gross .card.reader .md, main.gross .card.reader pre.text { max-width:none; }
.reader-head { display:flex; gap:.4rem; align-items:center; flex-wrap:wrap;
  margin-bottom:.45rem; }
.reader-head .grow { flex:1; min-width:10rem; }
pre.text { margin:0; overflow:auto; flex:1; background:#0b1015; border:1px solid
  var(--line); border-radius:8px; padding:.6rem .2rem .6rem .6rem;
  font-family:ui-monospace,SFMono-Regular,Consolas,monospace; font-size:.78rem;
  line-height:1.45; white-space:pre-wrap; word-break:break-word; }
pre.text .line {
  display:block; padding:0 .35rem; border-left:3px solid transparent; }
/* Tabellenzeilen behalten ihre Spalten: kein Umbruch, waagerechtes Scrollen. */
pre.text .line.tab-zeile { white-space:pre; }
pre.text .line:hover { background:#141c23; }
pre.text .hl-kopf { background:var(--kopf); border-left-color:var(--accent2); }
pre.text .hl-quote { background:var(--quote); border-left-color:var(--warn); }
pre.text mark.hit { background:#7a5c10; color:#fff3c4; padding:0 .05rem; }
pre.text mark.hit.current { background:#c48c10; color:#1a1204; }
.selection { font-size:.74rem; color:var(--muted); margin-top:.35rem; }
.selection code { color:var(--ink); }

/* Klickbare Werte, Kandidaten-Chips und Sprung */
.jump { font:inherit; font-size:.66rem; line-height:1; padding:.05rem .28rem;
  margin-left:.25rem; border-radius:4px; border:1px solid var(--line);
  background:#202a33; color:var(--muted); cursor:pointer; }
.jump:hover { color:var(--ink); border-color:#41525f; }
.quote-feld { margin-top:.5rem; }
.quote-feld .zeile { font-family:ui-monospace,Consolas,monospace; font-size:.74rem;
  background:#0e141a; border:1px solid var(--line); border-radius:6px;
  padding:.35rem .45rem; cursor:pointer; white-space:pre-wrap;
  word-break:break-word; border-left:3px solid var(--warn); }
.quote-feld .zeile:hover { background:#141c23; }
.quote-feld .zeile mark { background:#6b5a13; color:#ffe9a8; }
.vorschlag-box { margin-top:.5rem; padding:.35rem .55rem; border-radius:8px;
  border:1px dashed var(--warn); background:#241f10; }
.vorschlag-box .kopf { display:flex; gap:.6rem; align-items:center;
  flex-wrap:wrap; }
.vorschlag-box .hint { color:var(--muted); font-size:.74rem; margin-top:.2rem; }
.pruefung { margin-top:.5rem; padding:.4rem .55rem; border-radius:8px;
  border:1px solid #33404c; background:#141b22; font-size:.78rem; }
.pruefung.fehler { border-color:var(--bad); background:#2a1515; }
.pruefung.warnung { border-color:var(--warn); }
.pruefung .titel { display:flex; gap:.5rem; align-items:center; font-weight:600;
  margin-bottom:.2rem; }
.pruefung ul { margin:.2rem 0 .2rem 1rem; padding:0; }
.pruefung li.fehler { color:#f2c2c1; }
.pruefung li.warnung { color:#f3dca0; }
.pruefung li.hinweis { color:var(--muted); }
.pruefung table { border-collapse:collapse; margin:.25rem 0; font-size:.75rem; }
.pruefung td, .pruefung th { border:1px solid #33404c; padding:.1rem .4rem;
  text-align:left; }
.pruefung .mono { font-family:ui-monospace,Consolas,monospace; }
.md tr[data-schief] td:first-child { box-shadow:inset 3px 0 0 var(--warn); }
.md tr.hl-quote[data-schief] td:first-child::after,
.md tr.kandidat[data-schief] td:first-child::after { content:" ≠ Kopf";
  color:var(--warn); font-size:.68rem; }
.was-tun { border-radius:10px; padding:.6rem .75rem; margin:0 0 .7rem;
  border:1px solid #2f6b4c; background:#13261b; }
.was-tun.fehler { border-color:var(--bad); background:#2a1515; }
.was-tun.warnung { border-color:var(--warn); background:#262010; }
.was-tun .titel { font-size:.95rem; font-weight:700; margin-bottom:.25rem; }
.was-tun p { margin:.15rem 0; font-size:.8rem; }
.was-tun .knoepfe { display:flex; gap:.4rem; flex-wrap:wrap; margin-top:.45rem;
  align-items:center; }
.was-tun details { margin-top:.4rem; font-size:.74rem; color:var(--muted); }
.was-tun details li { margin:.15rem 0; }
.herkunft { font-size:.68rem; margin-top:.2rem; line-height:1.3; color:var(--muted); }
.herkunft.st-gedruckt { color:#9fd9b8; }
.herkunft.st-gerechnet, .herkunft.st-abweichend { color:#f2c2c1; }
.herkunft button { font-size:.66rem; padding:0 .3rem; margin-left:.25rem; }
input.feld-falsch { border-color:var(--bad); box-shadow:0 0 0 1px var(--bad); }
.lern table { border-collapse:collapse; width:100%; margin:.4rem 0 1rem; }
.lern th, .lern td { border:1px solid #cbd2d9; padding:.3rem .45rem; text-align:left;
  vertical-align:top; font-size:.8rem; }
.lern th { background:#eef2f6; }
.lern .schlecht { color:#a12622; font-weight:700; }
.lern .gut { color:#1d6b42; font-weight:700; }
ul.list li.gruppe { cursor:default; background:#121a21; color:var(--muted);
  font-size:.7rem; text-transform:uppercase; letter-spacing:.5px;
  padding:.35rem .55rem; position:sticky; top:0; z-index:1; }
ul.list li.gruppe b { color:var(--ink); }
.badge.u-zahlen_ungelesen { color:#f3dca0; border-color:var(--warn); }
.badge.u-nur_fliesstext { color:#f3dca0; border-color:#6b5a13; }
.badge.u-keine_primaerstudie, .badge.u-andere_frage { opacity:.65; }
.flag.modell { color:#bfe3cf; border-color:#2f6b4c; }
.was-tun ul.vorschlaege { margin:.3rem 0 .4rem 1.1rem; padding:0; font-size:.82rem; }
.was-tun ul.vorschlaege li { margin:.15rem 0; }
.flag.modell.fehler { color:#f3c0c0; border-color:var(--bad); }
.vorschlag-box.modell { border-color:#3b5f86; }
.flag { font-size:.68rem; padding:.08rem .35rem; border-radius:999px;
  border:1px solid; margin-left:.3rem; }
.flag.fehler { color:#f2c2c1; border-color:var(--bad); background:#331a19; }
.flag.warnung { color:#f3dca0; border-color:var(--warn); }
.chip.alarm { color:#f2c2c1; border-color:var(--bad); background:#331a19; }
.ueberstimmen { display:none; gap:.4rem; align-items:center; margin-top:.4rem; }
.ueberstimmen.an { display:flex; }
.ueberstimmen input { flex:1; }
.badge.suggest { background:#3a3320; color:#f5dfa5; border-color:#6b5a13; }
.badge.abstinenz { background:#2a2020; color:#f2c2c1; border-color:#5a3a3a; }
.kandidaten { display:flex; gap:.35rem; flex-wrap:wrap; margin-top:.45rem; }
.kandidat { display:flex; align-items:center; gap:.35rem; font-size:.73rem;
  border:1px solid var(--line); background:var(--card); border-radius:999px;
  padding:.12rem .3rem .12rem .5rem; }
.kandidat .lab { cursor:pointer; max-width:17rem; overflow:hidden;
  text-overflow:ellipsis; white-space:nowrap; }
.kandidat .lab:hover { color:#fff; text-decoration:underline; }
.kandidat .rolle { font-size:.64rem; color:var(--muted); text-transform:uppercase;
  letter-spacing:.3px; }
.kandidat .fuell { font:inherit; font-size:.66rem; border-radius:999px;
  border:1px solid #33507f; background:#17233a; color:#cfe0ff; cursor:pointer;
  padding:.05rem .4rem; }
.kandidat.haupt { border-color:#2f6b4c; }
.zeilen { margin-top:.55rem; border:1px solid var(--line); border-radius:8px;
  overflow:auto; max-height:11rem; }
.zeilen table { width:100%; border-collapse:collapse; font-size:.73rem; }
.zeilen th, .zeilen td { text-align:left; padding:.22rem .4rem;
  border-bottom:1px solid var(--line); }
.zeilen th { color:var(--muted); font-weight:600; background:#131a21;
  position:sticky; top:0; }
.zeilen tr:hover td { background:#1d2730; }
.zeilen td.zeile-name { cursor:pointer; }
.zeilen .rolle { font-size:.66rem; color:var(--muted); }
.zeilen .rolle.haupt { color:#bfe9d1; }
.zeilen .rolle.fenster { color:#f5dfa5; }
.zeilen .rolle.ohne { color:#f2c2c1; }

/* Markdown-Leseansicht */
.md { overflow:auto; flex:1; background:#0b1015; border:1px solid var(--line);
  border-radius:8px; padding:.4rem .6rem; font-size:.82rem;
  line-height:1.5; white-space:normal; font-family:system-ui,sans-serif; }
.md-block { padding:.1rem .2rem; border-left:3px solid transparent; }
.md-block h1,.md-block h2,.md-block h3,.md-block h4 { margin:.7rem 0 .3rem;
  font-size:.95rem; }
.md-block p { margin:.35rem 0; }
.md-block ul { margin:.3rem 0 .3rem 1.1rem; padding:0; }
/* Tabellen bleiben in ihrer gedruckten Form: Zellen brechen nicht um, die
   Tabelle scrollt waagerecht. Umbruch in 3-Zeichen-Spalten war unlesbar. */
.tab-scroll { overflow-x:auto; margin:.5rem 0; }
.md-table { border-collapse:collapse; width:max-content; min-width:100%;
  font-size:.78rem; font-family:ui-monospace,Consolas,monospace; }
.md-table th, .md-table td { border:1px solid var(--line); padding:.2rem .5rem;
  text-align:left; vertical-align:top; white-space:nowrap; }
/* Kopfzeile bleibt beim Scrollen stehen: sonst fehlt die Armzuordnung. */
.md-table thead th { position:sticky; top:0; background:#101820; z-index:1; }
.md-table th { background:#16202a; color:var(--muted); }
/* Nur die Belegzeile wird gefuellt. Ein gefuellter Tabellenblock war eine
   gelbe Wand und liess die Zeilen wie Kapseln aussehen. */
.md tr.hl-quote { background:var(--quote); }
.md .md-block[data-rolle="quote"] { border-left-color:var(--warn); }
.md tr.hl-kopf { background:var(--kopf); }
.md tr.kandidat { background:#1a2430; }
.md mark.ziel { background:#c48c10; color:#1a1204; padding:0 .05rem; }
/* Eine einzelne Zahl eines Vorschlags: eigene Farbe, damit sie nicht wie
   die ganze Belegzeile aussieht. */
.md mark.ziel.wert { background:#3f8f6b; color:#08170f;
  outline:1px solid #79d6a8; }
/* Zahlen des Vorschlags sind Knoepfe: Klick springt zur Stelle im Volltext. */
.vals { font-family:ui-monospace,Consolas,monospace; white-space:nowrap; }
button.wert { font:inherit; background:#22405c; color:#dff1ff;
  border:1px solid #3f6c93; border-radius:5px; padding:0 .26rem;
  font-family:ui-monospace,Consolas,monospace; cursor:pointer; }
button.wert:hover { background:#2d5a80; }
button.wert:focus-visible { outline:2px solid #7fb2d8; }
.wert.tot { color:var(--muted); border-bottom:1px dashed #4a6172;
  font-family:ui-monospace,Consolas,monospace; cursor:help; }
.vals .trenner { color:var(--muted); padding:0 .12rem; font-size:.78rem; }
.vorschlag-box .beleg { font-family:ui-monospace,Consolas,monospace;
  font-size:.72rem; color:var(--muted); background:#10161d;
  border-left:2px solid var(--line); padding:.2rem .4rem; margin:.25rem 0;
  white-space:pre-wrap; }
.pulse { animation:puls 1.1s ease-out 1; }
@keyframes puls { 0% { box-shadow:0 0 0 0 rgba(224,167,42,.75); }
  45% { box-shadow:0 0 0 7px rgba(224,167,42,.15); }
  100% { box-shadow:0 0 0 0 rgba(224,167,42,0); } }

/* Modale: Upload und Vorschau */
.modal { position:fixed; inset:0; z-index:60; background:rgba(4,7,10,.72);
  display:none; align-items:center; justify-content:center; padding:1rem; }
.modal.open { display:flex; }
.modal .box { background:var(--panel); border:1px solid var(--line);
  border-radius:12px; width:min(60rem,96vw); max-height:92vh; display:flex;
  flex-direction:column; box-shadow:0 18px 50px rgba(0,0,0,.5); }
.modal .box.schmal { width:min(34rem,96vw); }
.modal .kopf { display:flex; align-items:center; gap:.6rem; padding:.6rem .8rem;
  border-bottom:1px solid var(--line); }
.modal .kopf h2 { margin:0; flex:1; }
.modal .rumpf { overflow:auto; padding:.8rem 1rem; }
.modal .fuss { display:flex; gap:.5rem; align-items:center; padding:.6rem .8rem;
  border-top:1px solid var(--line); flex-wrap:wrap; }
.drop { border:2px dashed var(--line); border-radius:10px; padding:1.4rem;
  text-align:center; color:var(--muted); font-size:.85rem; cursor:pointer; }
.drop.aktiv { border-color:var(--accent2); color:var(--ink); }
.upload-liste { margin:.6rem 0 0; padding:0; list-style:none; font-size:.78rem; }
.upload-liste li { padding:.2rem 0; border-bottom:1px solid var(--line); }
.vorschau { background:#fff; color:#1b1b1b; border-radius:8px;
  padding:1rem 1.2rem; font-family:Georgia,"Times New Roman",serif;
  line-height:1.5; font-size:.92rem; }
.vorschau h1 { font-size:1.4rem; } .vorschau h2 { font-size:1.12rem;
  margin-top:1.3rem; } .vorschau h3 { font-size:1rem; }
.vorschau table { border-collapse:collapse; width:100%; margin:.6rem 0;
  font-size:.8rem; }
.vorschau th, .vorschau td { border:1px solid #cbd2d9; padding:.25rem .4rem;
  text-align:left; vertical-align:top; }
.vorschau th { background:#eef2f6; }
.forest { margin:.8rem 0; }
.forest .reihe { display:grid; grid-template-columns:11rem 1fr 9rem;
  gap:.4rem; align-items:center; font-size:.78rem; padding:.1rem 0; }
.forest svg { display:block; width:100%; height:18px; }
.empty { color:var(--muted); font-size:.8rem; }
/* Zu schmal fuer A4 plus Karte: Karte oben, Volltext darunter. */
@media (max-width: 1350px) {
  /* Karte oben, Volltext darunter. Beide Zeilen wachsen mit dem Inhalt und
     die Spalte scrollt; eine 1fr-Zeile quetscht die Karte sonst auf wenige
     Pixel (1264x625: 24 px). */
  section.work { grid-template-columns:minmax(0,1fr);
    grid-template-rows:max-content minmax(30rem,1fr); align-content:start;
    overflow:auto; }
  #card { order:1; max-height:none; min-height:0; overflow:visible; }
  .card.reader { order:2; min-height:30rem; }
}
@media (max-width: 900px) {
  main.split, main.split.ohne-liste { grid-template-columns:minmax(0,1fr); height:auto; }
  .zeilen table { table-layout:fixed; }
  .zeilen td, .zeilen th { overflow-wrap:anywhere; }
  .pico-grid { grid-template-columns:1fr 1fr; max-width:none; }
  ul.list { max-height:14rem; }
  .grid2 { grid-template-columns:1fr; }
}
"""

# ----------------------------------------------------------------------- JS
JS = r"""
const S = window.__STATE__ || {};
const KREUZ = Math.sqrt(3) / Math.PI;      // LOG_OR_TO_D in convert.py
const VAR_K = 3 / (Math.PI * Math.PI);     // VAR_LOG_OR_TO_D in convert.py
const Z = 1.96;
let eintraege = S.eintraege || [];
let aktiv = null, daten = null, filter = 'alle', suche = '';
let treffer = [], trefferIndex = -1, pendingSpan = null;

const $ = (id) => document.getElementById(id);
const fmt = (x, d=3) => (x === null || x === undefined || Number.isNaN(x)) ? '–'
  : Number(x).toFixed(d).replace('.', ',');
const esc = (t) => String(t === null || t === undefined ? '' : t)
  .replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');

function statusKlasse(status) {
  return ({human_approved:'approved', human_rejected:'rejected',
           human_edited:'edited', vorschlag:'suggest'})[status] || 'open';
}
function statusText(status) {
  return ({human_approved:'Freigegeben', human_rejected:'Abgelehnt',
           human_edited:'Bearbeitet', vorschlag:'Vorschlag',
           abstinenz:'Abstinenz'})[status] || 'Offen';
}

/* Zaehler je Filter auf den Reitern: der Reiter nennt seine Zahl. */
function zaehleFilter() {
  const alle = (S.eintraege || []);
  const zahlen = {};
  alle.forEach(e => { zahlen[e.filter] = (zahlen[e.filter] || 0) + 1; });
  zahlen.alle = alle.length;
  zahlen.befund = alle.filter(e => e.befund === 'fehler').length;
  zahlen.zahlen = alle.filter(e => e.ursache === 'zahlen_ungelesen').length;
  document.querySelectorAll('.tabs .tab[data-filter]').forEach(btn => {
    const name = btn.dataset.filter;
    const text = {alle:'Alle', offen:'Offen', vorschlag:'Vorschlag',
                  abstinenz:'Abstinenz', freigegeben:'Freigegeben',
                  abgelehnt:'Abgelehnt', befund:'⚠ Befund', zahlen:'Zahlen da'}[name] || name;
    btn.textContent = `${text} (${zahlen[name] || 0})`;
  });
}

/* ---------------------------------------------------------- Effekt-Rechner */
function effekt(e1, n1, e2, n2) {
  const roh = [e1, n1, e2, n2];
  if (roh.some(z => z === null || z === undefined || z === ''))
    return {fehler: 'Zahlen fehlen'};
  // Erst in Zahlen umwandeln: `"14" > "130"` waere sonst ein Textvergleich.
  const [a0, n1z, e2z, n2z] = roh.map(Number);
  if ([a0, n1z, e2z, n2z].some(z => Number.isNaN(z)))
    return {fehler: 'Zahlen fehlen'};
  if (n1z <= 0 || n2z <= 0 || a0 < 0 || e2z < 0 || a0 > n1z || e2z > n2z)
    return {fehler: 'Zellwerte unplausibel'};
  e1 = a0; n1 = n1z; e2 = e2z; n2 = n2z;
  let a = +e1, b = +n1 - +e1, c = +e2, d = +n2 - +e2;
  let note = '';
  if (a === 0 || b === 0 || c === 0 || d === 0) {
    a += .5; b += .5; c += .5; d += .5;
    note = 'Haldane-Anscombe +0,5';
  }
  const lnor = Math.log((a*d)/(b*c));
  const varLn = 1/a + 1/b + 1/c + 1/d;
  const seLn = Math.sqrt(varLn);
  const df = (+n1) + (+n2) - 2;
  const j = df > 0 ? 1 - 3/(4*df - 1) : 1;
  const g = j * lnor * KREUZ;
  const varD = varLn * VAR_K;
  const seG = j * Math.sqrt(varD);
  return {or: Math.exp(lnor), orLow: Math.exp(lnor - Z*seLn),
          orHigh: Math.exp(lnor + Z*seLn), seLn, lnor,
          g, seG, gLow: g - Z*seG, gHigh: g + Z*seG, j, note};
}

function renderCalc() {
  const e1 = $('e1') ? $('e1').value : null;
  const r = effekt(e1, $('n1') ? $('n1').value : null,
                   $('e2') ? $('e2').value : null,
                   $('n2') ? $('n2').value : null);
  const ziel = $('calc');
  if (!ziel) return;
  if (r.fehler) { ziel.innerHTML = `<span class="chip">${esc(r.fehler)}</span>`; return; }
  ziel.innerHTML =
    `<span class="chip">g <b>${fmt(r.g)}</b> (${fmt(r.gLow)}–${fmt(r.gHigh)})</span>` +
    `<span class="chip">OR <b>${fmt(r.or,2)}</b> (${fmt(r.orLow,2)}–${fmt(r.orHigh,2)})</span>` +
    `<span class="chip">SE(g) <b>${fmt(r.seG)}</b></span>` +
    `<span class="chip">SE(lnOR) <b>${fmt(r.seLn)}</b></span>` +
    (r.note ? `<span class="chip">${esc(r.note)}</span>` : '');
}

/* ---------------------------------------------------------------- Zustand */
function renderKopf() {
  $('progress-text').textContent = `${S.geprueft} von ${S.gesamt} geprüft`;
  $('progress-bar').style.width = S.gesamt ? Math.round(100*S.geprueft/S.gesamt) + '%' : '0';
  $('pool-chips').innerHTML = poolChips(S.pool);
  $('status-badge').textContent = S.status || '–';
}
function poolChips(pool) {
  pool = pool || {};
  if (!pool.k) return '<span class="chip">Pool: keine freigegebene Zeile</span>';
  const gKi = (pool.g_low === null || pool.g_low === undefined) ? '' :
    ` (${fmt(pool.g_low)}–${fmt(pool.g_high)})`;
  return `<span class="chip">k <b>${pool.k}</b></span>` +
    `<span class="chip">g <b>${fmt(pool.g)}</b>${gKi}</span>` +
    `<span class="chip">OR <b>${fmt(pool.or,2)}</b></span>` +
    `<span class="chip">95 %-KI <b>${fmt(pool.ci_low,2)}–${fmt(pool.ci_high,2)}</b></span>` +
    `<span class="chip">I² <b>${pool.i2 === null || pool.i2 === undefined ? 'n. d.' : fmt(pool.i2,1) + ' %'}</b></span>` +
    (pool.hinweis ? `<span class="chip hinweis" title="${esc(pool.hinweis)}">${esc(pool.hinweis)}</span>` : '') +
    (pool.mit_befund ? `<span class="chip alarm" title="Freigegebene Zeilen mit Fehlerbefund und ohne Begründung - Filter ⚠ Befund">⚠ ${pool.mit_befund} im Pool mit Befund</span>` : '');
}

function sichtbar() {
  if (typeof zaehleFilter === 'function') zaehleFilter();
  return eintraege.filter(e => {
    if (filter === 'befund') { if (e.befund !== 'fehler') return false; }
    else if (filter === 'zahlen') { if (e.ursache !== 'zahlen_ungelesen') return false; }
    else if (filter !== 'alle' && e.filter !== filter) return false;
    if (!suche) return true;
    const t = (e.pmcid + ' ' + (e.titel || '') + ' ' + (e.grund || '')).toLowerCase();
    return t.includes(suche);
  });
}

function flagge(e) {
  let aus = '';
  if (e.befund) {
    const text = e.befund === 'fehler' ? '⚠ Befund' : 'Hinweis';
    aus += `<span class="flag ${e.befund}" title="${esc((e.befunde || []).join(' · ')
      || 'Warnung der Plausibilitätsprüfung')}">${text}</span>`;
  }
  if (e.modell) {
    const t = {sauber: 'Modell ✓', warnung: 'Modell ?', fehler: 'Modell ⚠'}[e.modell] || 'Modell';
    aus += `<span class="flag modell ${esc(e.modell)}" title="Gespeicherte Modellantwort,
      geprüft gegen den Tabellenkopf">${t}</span>`;
  }
  return aus;
}

const URSACHE_KURZ = {zahlen_ungelesen: 'Zahlen da', nur_fliesstext: 'Fließtext',
  nichts_gefunden: 'Nichts gefunden', andere_frage: 'Andere Frage',
  keine_primaerstudie: 'Keine Studie'};

/* Zeilen und Vorschlaege zuerst, dann die Abstinenzen nach Ursache - die
   Gruppen mit Arbeit oben. Innerhalb einer Gruppe bleibt die Laufreihenfolge. */
function geordnet(liste) {
  const rang = (e) => e.ursache_rang === undefined ? -1 : e.ursache_rang;
  return liste.map((e, i) => [e, i]).sort((a, b) =>
    (rang(a[0]) - rang(b[0])) || (a[1] - b[1])).map(x => x[0]);
}

function eintragHtml(e) {
  const badge = e.ursache
    ? `<span class="badge u-${esc(e.ursache)}">${esc(URSACHE_KURZ[e.ursache] || 'Abstinenz')}</span>`
    : `<span class="badge ${statusKlasse(e.status || e.entscheidung)}">${statusText(e.status || e.entscheidung)}</span>`;
  return `<li data-id="${esc(e.id)}" class="${e.id === aktiv ? 'active' : ''}">
      <div class="row1">
        <span class="pmc">${esc(e.pmcid || e.id)}</span>${badge}${flagge(e)}
      </div>
      <div class="title">${esc(e.ursache_text || e.titel || e.grund || '')}</div>
    </li>`;
}

function renderListe() {
  const liste = geordnet(sichtbar());
  const anzahl = {};
  liste.forEach(e => { if (e.ursache) anzahl[e.ursache] = (anzahl[e.ursache] || 0) + 1; });
  let gruppe = null;
  const teile = [];
  liste.forEach(e => {
    const neu = e.ursache ? e.ursache : (e.art === 'zeile' ? 'zeilen' : 'vorschlag');
    if (neu !== gruppe && e.ursache) {
      teile.push(`<li class="gruppe">${esc(e.ursache_titel)} <b>(${anzahl[e.ursache]})</b></li>`);
    }
    gruppe = neu;
    teile.push(eintragHtml(e));
  });
  $('list').innerHTML = teile.length ? teile.join('')
    : '<li><span class="empty">Kein Eintrag für diesen Filter.</span></li>';
  liste.forEach(e => {
    const li = $('list').querySelector(`li[data-id="${e.id}"]`);
    if (li) li.onclick = () => open(e.id);
  });
}

let ladeToken = 0;

async function open(id) {
  aktiv = id;
  if (decodeURIComponent((location.hash || '').slice(1)) !== id)
    history.replaceState(null, '', '#' + encodeURIComponent(id));
  const token = ++ladeToken;
  renderListe();
  $('card').innerHTML = '<p class="empty">Lade Studie …</p>';
  try {
    const antwort = await fetch('/api/studie/' + encodeURIComponent(id));
    const geladen = await antwort.json();
    // Schnelles Klicken: nur die zuletzt gewaehlte Studie darf die Karte fuellen.
    if (token !== ladeToken) return;
    daten = geladen;
    if (!antwort.ok) throw new Error(geladen.fehler || 'Laden fehlgeschlagen');
    renderKarte(daten);
    renderReader(daten.text || '', daten.spans || {});
  } catch (fehler) {
    if (token !== ladeToken) return;
    $('card').innerHTML = `<p class="error">${esc(fehler.message)}</p>`;
    $('reader').innerHTML = '';
  }
}

function renderKarte(d) {
  const z = d.zeile || {};
  const istZeile = !!d.zeile;
  const korr = (d.pruefung || {}).korrektur || {};
  // Ohne gespeicherten Armnamen: der Arm, unter dessen Spalte die
  // eingetragene Zahl steht (nur bei belegter Zuordnung und eindeutiger Zahl).
  const armLautSpalte = (wert) => {
    const arme = ((d.pruefung || {}).arme || []).filter(a => a.e !== null && a.e === wert);
    if (arme.length !== 1) return '';
    const rolle = ({i:'Intervention', k:'Kontrolle'})[arme[0].rolle] || 'Rolle nicht belegt';
    return `${arme[0].name} (laut Spalte · ${rolle})`;
  };
  const armI = z.arm_i || d.arm_i || korr.arm_i || armLautSpalte(z.events) || 'nicht erkannt';
  const armK = z.arm_k || d.arm_k || korr.arm_k || armLautSpalte(z.events_control) || 'nicht erkannt';
  const p1 = z.pass1, p2 = z.pass2;
  const passText = (p) => p ? `E1 ${esc(p.e1)}/${esc(p.n1)} · E2 ${esc(p.e2)}/${esc(p.n2)}`
                           : 'nicht aufgezeichnet';
  const gate = z.vergleich_gate || d.vergleich_gate || '–';
  const gateGrund = z.vergleich_grund || d.vergleich_grund || '';
  const spanOk = z.verifikation || d.verifikation || '–';
  const span = (z.quote_start !== undefined && z.quote_end !== undefined)
    ? `${z.quote_start}:${z.quote_end}` : (d.span || '–');
  $('card').innerHTML = `
    ${wasTunHtml(d)}
    <h2>Extraktion &amp; Doppellektüre</h2>
    ${z.effect_type === 'r' ? `<div class="arm korrelation">
      <h4>Korrelation (Beobachtungspfad)</h4>
      <div class="name">Vergleich: <b>${esc(z.comparison || '–')}</b></div>
      <div class="name">Outcome: <b>${esc(z.outcome || '–')}</b></div>
      <div class="fields">
        <div class="field"><label for="rr">r (korrigierbar, Wert im Zitat)
          <button class="jump" data-sprung="quote"
          title="Zur Wertzeile im Volltext">↧ Text</button></label>
          <input type="number" id="rr" min="-0.999" max="0.999" step="0.001"
            value="${z.effect ?? ''}">
          <div class="herkunft">${z.r_quelle === 'hand'
            ? 'r von Hand korrigiert (Modell: ' + esc(z.effect_modell ?? '–') + ')'
            : 'r aus der Doppellektüre'}</div></div>
        <div class="field"><label for="nr">n (korrigierbar, Beleg im Text)
          <button class="jump" data-sprung="n"
          title="Zur Fundstelle der Fallzahl im Volltext">↧ Text</button></label>
          <input type="number" id="nr" min="4" value="${z.n ?? ''}">
          <div class="herkunft">${z.n_quelle === 'abstract'
            ? 'n aus dem Abstract (Gesamtstichprobe) – im Text prüfen'
            : (z.n_quelle === 'hand' ? 'n von Hand korrigiert (im Text belegt)'
            : 'n aus der Zeile')}</div>
          <div class="herkunft" id="n-beleg">${nBelegText(d.n_beleg)}</div></div>
        <div class="field"><label>Skala</label>
          <div class="mono">${esc(z.scale || 'Fisher-z')}</div></div>
      </div></div>` : ''}
    <div class="grid2"${z.effect_type === 'r' ? ' style="display:none"' : ''}>
      <div class="arm">
        <h4>Interventionsarm</h4>
        <div class="name">Armname laut Kopfzeile: <b>${esc(armI)}</b></div>
        <div class="fields">
          <div class="field"><label for="e1">Ereignisse (E1)
            <button class="jump" data-sprung="quote" title="Zur Wertzeile im Volltext">↧ Text</button></label>
            <input type="number" id="e1" min="0" value="${z.events ?? ''}">
            <div class="herkunft" id="h-e1"></div></div>
          <div class="field"><label for="n1">Gesamt (n1)
            <button class="jump" data-sprung="n1"
              title="Zur Fallzahl im Tabellenkopf">↧ Text</button></label>
            <input type="number" id="n1" min="0" value="${z.n_treatment ?? ''}">
            <div class="herkunft" id="h-n1"></div></div>
        </div>
      </div>
      <div class="arm">
        <h4>Kontrollarm</h4>
        <div class="name">Armname laut Kopfzeile: <b>${esc(armK)}</b></div>
        <div class="fields">
          <div class="field"><label for="e2">Ereignisse (E2)
            <button class="jump" data-sprung="quote" title="Zur Wertzeile im Volltext">↧ Text</button></label>
            <input type="number" id="e2" min="0" value="${z.events_control ?? ''}">
            <div class="herkunft" id="h-e2"></div></div>
          <div class="field"><label for="n2">Gesamt (n2)
            <button class="jump" data-sprung="n2"
              title="Zur Fallzahl im Tabellenkopf">↧ Text</button></label>
            <input type="number" id="n2" min="0" value="${z.n_control ?? ''}">
            <div class="herkunft" id="h-n2"></div></div>
        </div>
      </div>
    </div>
    <div class="calc" id="calc"></div>
    <div id="pruefung">${pruefungHtml(istZeile ? d.pruefung : null, 'Plausibilitätsprüfung (Kopf, Arme, Fallzahlen)')}</div>
    <div class="meta">
      <div><span>Pass 1 (Doppellektüre):</span> <span class="mono">${passText(p1)}</span></div>
      <div><span>Pass 2:</span> <span class="mono">${passText(p2)}</span></div>
      <div><span>Komparator-Gate:</span> <b>${esc(gate)}</b> ${gateGrund ? '· ' + esc(gateGrund) : ''}</div>
      <div><span>Span:</span> <b>${esc(spanOk)}</b> <span class="mono">${esc(span)}</span></div>
      <div><span>Quelle:</span> <span class="mono">${esc(z.text_id || d.text_id || '–')}</span></div>
      <div><span>Quelle der Zahlen:</span> <b>${esc(d.quelle || z.herkunft || d.herkunft || 'Extraktion')}</b></div>
    </div>
    ${z.ausschnitt || d.ausschnitt ? `<div class="quote-feld"><div class="zeile"
      data-sprung="quote" title="Klick: zur Wertzeile im Volltext springen">${d.snippet_html || esc(z.ausschnitt || '')}</div></div>` : ''}
    ${vorschlagHtml(d)}
    ${modellHtml(d)}
    <div class="kandidaten" id="kandidaten">${kandidatenHtml(d)}</div>
    <div class="zeilen" id="zeilen-liste">${zeilenListeHtml(d)}</div>
    <div class="actions">
      <button class="btn ok" id="btn-ok">Freigeben <kbd>A</kbd></button>
      <button class="btn" id="btn-edit">Korrigiert freigeben <kbd>S</kbd></button>
      <button class="btn no" id="btn-no">Ablehnen <kbd>R</kbd></button>
      <span class="hint">J/K: nächste/vorherige Studie · /: Suche · L: Liste</span>
    </div>
    <div class="ueberstimmen" id="ueberstimmen">
      <input type="text" id="notiz" minlength="15"
        placeholder="Begründung, warum der Befund nicht zutrifft (mindestens 15 Zeichen)">
      <button class="btn" id="btn-trotz" type="button">Trotz Befund freigeben</button>
    </div>
    <div class="error" id="fehler"></div>`;
  ['e1','n1','e2','n2'].forEach(id => { const el = $(id); if (el) el.oninput = () => { renderCalc(); pruefeLive(); }; });
  renderCalc();
  renderHerkunft(d.pruefung || (istZeile ? null : d.vorschlag_pruefung));
  bindeWasTun(d);
  if ($('btn-ok')) $('btn-ok').onclick = () => entscheiden('human_approved', false);
  if ($('btn-edit')) $('btn-edit').onclick = () => entscheiden('human_edited', true);
  if ($('btn-no')) $('btn-no').onclick = () => entscheiden('human_rejected', false);
  if ($('btn-trotz')) $('btn-trotz').onclick = () => {
    const begruendung = $('notiz').value.trim();
    if (begruendung.length < MIN_BEGRUENDUNG) {
      $('fehler').textContent = 'Begründung zu kurz: mindestens ' +
        MIN_BEGRUENDUNG + ' Zeichen.';
      $('notiz').focus();
      return;
    }
    if (letzteSperre) letzteSperre(true);
  };
  bindeKarte();
}

// Muss zu review_ui.UEBERSTIMMEN_MIN passen.
const MIN_BEGRUENDUNG = 15;
let letzteSperre = null;

function zeigeSperre(ergebnis, wiederholen) {
  $('fehler').innerHTML = esc(ergebnis.fehler || 'Freigabe gesperrt') +
    pruefungHtml({befunde: ergebnis.befunde || [], korrektur: ergebnis.korrektur,
                  arme: []}, 'Warum gesperrt');
  $('ueberstimmen').classList.add('an');
  letzteSperre = wiederholen;
  bindeKorrektur($('fehler'), ergebnis.korrektur);
}

async function entscheiden(entscheidung, mitZahlen, trotz, grund) {
  if (!daten) return;
  const z = daten.zeile;
  if (!z) return;
  const koerper = {row_id: z.row_id, entscheidung: entscheidung};
  if (grund) { koerper.grund = grund; koerper.notiz = 'Ablehnung: ' + grund; }
  if (trotz) {
    const begruendung = $('notiz').value.trim();
    if (begruendung.length < MIN_BEGRUENDUNG) {
      $('fehler').textContent = 'Begründung zu kurz: mindestens ' +
        MIN_BEGRUENDUNG + ' Zeichen.';
      return;
    }
    koerper.trotz_befund = true; koerper.notiz = begruendung;
  }
  if (mitZahlen) {
    koerper.events = $('e1').value; koerper.n_treatment = $('n1').value;
    koerper.events_control = $('e2').value; koerper.n_control = $('n2').value;
    if (z.effect_type === 'r' && $('nr')) koerper.n = $('nr').value;
    if (z.effect_type === 'r' && $('rr')) koerper.r = $('rr').value;
    koerper.quote = z.quote;
  }
  if (pendingSpan) {
    koerper.quote = pendingSpan.quote;
    koerper.quote_start = pendingSpan.start;
    koerper.quote_end = pendingSpan.end;
  }
  const antwort = await fetch('/api/entscheidung', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(koerper)});
  const ergebnis = await antwort.json();
  if (antwort.status === 409 && ergebnis.sperre) {
    zeigeSperre(ergebnis, (t) => entscheiden(entscheidung, mitZahlen, t));
    return;
  }
  if (!antwort.ok) { $('fehler').textContent = ergebnis.fehler || 'Fehler'; return; }
  pendingSpan = null; letzteSperre = null;
  uebernehmen(ergebnis);
  weiter(1);
}

function uebernehmen(ergebnis) {
  eintraege = ergebnis.eintraege || eintraege;
  S.pool = ergebnis.pool || S.pool;
  S.geprueft = ergebnis.geprueft; S.gesamt = ergebnis.gesamt;
  renderKopf(); renderListe();
}

async function manuellFreigeben(trotz) {
  if (!daten || daten.zeile) return;
  const a = daten.abstinenz || {};
  if (!pendingSpan) { $('fehler').textContent = 'Zuerst eine Zeile im Volltext markieren.'; return; }
  const koerper = {source_id: a.source_id || daten.text_id, text_id: daten.text_id,
    pmcid: a.pmcid || a.source_id, titel: a.titel || '',
    outcome: (S.pico || {}).outcome || '', comparison: (S.pico || {}).comparison || '',
    events: $('e1').value, n_treatment: $('n1').value,
    events_control: $('e2').value, n_control: $('n2').value,
    quote: pendingSpan.quote, herkunft: pendingSpan.herkunft || 'hand'};
  if (trotz === true) {
    const begruendung = $('notiz').value.trim();
    if (begruendung.length < MIN_BEGRUENDUNG) {
      $('fehler').textContent = 'Begründung zu kurz: mindestens ' +
        MIN_BEGRUENDUNG + ' Zeichen.';
      return;
    }
    koerper.trotz_befund = true; koerper.notiz = begruendung;
  }
  const antwort = await fetch('/api/zeile', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(koerper)});
  const ergebnis = await antwort.json();
  if (antwort.status === 409 && ergebnis.sperre) {
    zeigeSperre(ergebnis, (t) => manuellFreigeben(t));
    return;
  }
  if (!antwort.ok) { $('fehler').textContent = ergebnis.fehler || 'Fehler'; return; }
  letzteSperre = null;
  pendingSpan = null;
  uebernehmen(ergebnis);
  if (ergebnis.row_id) open(ergebnis.row_id);
}

/* ------------------------------------------------- Kandidaten und Zeilenliste */
function kandidatenHtml(d) {
  const cands = d.kandidaten || [];
  if (!cands.length) {
    return '<span class="empty">Keine weiteren Outcome-Zeilen im Volltext erkannt.</span>';
  }
  return cands.map((k, i) => {
    const klasse = (k.rolle === 'Hauptpool' || k.rolle === 'Outcome-Kandidat') ? 'kandidat haupt' : 'kandidat';
    const fenster = k.fenster_text ? ` · ${esc(k.fenster_text)}` : '';
    return `<span class="${klasse}" data-kandidat="${i}">
      <span class="lab" title="Klick: zur Zeile im Volltext springen">${esc(k.label)}</span>
      <span class="rolle">${esc(k.rolle)}${fenster}</span>
      <button class="fuell" data-fuellen="${i}"
        title="Diese Zahlen in das 2x2-Raster übernehmen">→ 2×2</button></span>`;
  }).join('');
}

/* Hat der Harness die Zeile schon eingetragen, sind die Vorschlaege
   erledigt: die Zeile selbst ist das Ergebnis, das der Mensch prueft. */
function harnessZeile(d) { return !!(d.zeile && d.zeile.quelle_art === 'harness_modell'); }

/* Jede Zahl eines Vorschlags nennt ihre Stelle im Volltext. Ein Klick
   springt dorthin und markiert die Ziffern. Ohne belegte Stelle bleibt die
   Zahl stehen, ist aber nicht klickbar - eine gerechnete Zahl hat keinen
   Text, an dem sie steht. */
function wertKnopf(v, name, text) {
  const st = ((v && v.stellen) || {})[name] || [-1, -1];
  if (st[0] >= 0 && st[1] > st[0]) {
    return `<button class="wert" type="button" data-wert="w-${name}"
      data-von="${st[0]}" data-bis="${st[1]}"
      title="Klick: ${esc(text)} im Volltext markieren (${st[0]}:${st[1]})">${esc(text)}</button>`;
  }
  return `<span class="wert tot" title="Diese Zahl steht nicht wörtlich im Text - sie ist aus gedruckten Werten gerechnet">${esc(text)}</span>`;
}

function wertPaar(v) {
  return wertKnopf(v, 'e1', v.e1) + '<span class="trenner">/</span>' +
    wertKnopf(v, 'n1', v.n1) + ' <span class="trenner">gegen</span> ' +
    wertKnopf(v, 'e2', v.e2) + '<span class="trenner">/</span>' +
    wertKnopf(v, 'n2', v.n2);
}

/* Die Belegstelle des Vorschlags als Text: der Mensch sieht die Zeile, aus
   der die Zahlen kommen, ohne die Ansicht zu wechseln. */
function belegHtml(v) {
  const zitat = String((v && v.quote) || '').replace(/\s+/g, ' ').trim();
  if (!zitat) return '';
  return `<div class="beleg" title="Belegstelle des Vorschlags im Volltext">Beleg: ${
    esc(zitat.slice(0, 240))}${zitat.length > 240 ? ' …' : ''}</div>`;
}

function vorschlagHtml(d) {
  const v = d.vorschlag;
  if (!v || harnessZeile(d)) return '';
  return `<div class="vorschlag-box">
    <div class="kopf"><b>Vorschlag (Prüfung nötig)</b>
      <span class="vals">${wertPaar(v)}</span>
      <button class="btn small" data-vorschlag="1" type="button"
        title="Zahlen ins 2x2 uebernehmen und Zeile anlegen">Als Zeile übernehmen</button></div>
    <div class="hint">${esc(v.herleitung || '')}</div>
    ${belegHtml(v)}
    <div class="hint">Klick auf eine Zahl: sie wird im Volltext markiert.
      Zahlen ohne Rahmen sind gerechnet und stehen nicht wörtlich im Text.</div>
    ${pruefungHtml(d.vorschlag_pruefung, 'Prüfung des Vorschlags gegen den Tabellenkopf')}</div>`;
}

function modellHtml(d) {
  const m = d.modell;
  if (!m || harnessZeile(d)) return '';
  if (!m.vorschlag) {
    return m.notiz ? `<div class="hint modell-notiz">Modell: ${esc(m.notiz)}</div>` : '';
  }
  const v = m.vorschlag;
  return `<div class="vorschlag-box modell">
    <div class="kopf"><b>Modell-Vorschlag (${esc(m.modell || '')})</b>
      <span class="vals">${wertPaar(v)}</span>
      <button class="btn small" data-modell="1" type="button"
        title="Zahlen ins 2x2 uebernehmen; Freigabe nur ohne Fehlerbefund">Als Zeile übernehmen</button></div>
    <div class="hint">${esc(v.herleitung || '')}</div>
    ${belegHtml(v)}
    <div class="hint">Klick auf eine Zahl: sie wird im Volltext markiert.</div>
    ${pruefungHtml(m.pruefung, 'Prüfung des Modell-Vorschlags gegen den Tabellenkopf')}</div>`;
}

/* ------------------------------------------------------- Was tun? (Klartext) */
const GRUND_TEXT = {falscher_vergleich: 'falscher Vergleich', falsche_intervention:
  'falsche Intervention', keine_primaerdaten: 'keine Primärdaten', falsche_zeile:
  'falsche Tabellenzeile'};

function ursacheHtml(d) {
  const u = d.ursache;
  if (!u || d.zeile) return '';
  let knopf = '';
  const m = d.modell;
  if (m && m.vorschlag) {
    const v = m.vorschlag;
    const ohne = m.stufe === 'sauber';
    return `<div class="was-tun ${ohne ? 'ok' : 'warnung'}"><div class="titel">${esc(u.titel)} -
      Modell-Vorschlag ${ohne ? 'ohne Befund' : 'mit Befund'}</div>
      <p>${esc(u.text)}</p>
      <p>Die gespeicherte Antwort von ${esc(m.modell || 'dem Modell')} nennt
      <b>${esc(v.e1)}/${esc(v.n1)} vs ${esc(v.e2)}/${esc(v.n2)}</b>${ohne
        ? '; die Kopfprüfung findet keinen Widerspruch.'
        : '; die Kopfprüfung hat Befunde - unten lesen.'}</p>
      <div class="knoepfe"><button class="btn ${ohne ? 'ok' : ''}" type="button" data-modell="1">
        Modell-Vorschlag übernehmen</button>
        <span class="hint">füllt das 2x2; anlegen mit "Zeile manuell"</span></div></div>`;
  }
  if (u.zeile && u.zeile.start >= 0) {
    knopf = `<button class="btn" type="button" data-wt="springen">Zur Stelle im Volltext ↧</button>
      <span class="hint">dort markieren, Zahlen eintragen, "Zeile manuell"</span>`;
  } else if (u.art === 'keine_primaerstudie' || u.art === 'andere_frage') {
    knopf = '<span class="hint">Nichts zu tun - die Studie bleibt zu Recht draußen.</span>';
  }
  const stufe = u.art === 'zahlen_ungelesen' || u.art === 'nur_fliesstext' ? 'warnung' : 'ok';
  return `<div class="was-tun ${stufe}"><div class="titel">${esc(u.titel)}</div>
    <p>${esc(u.text)}</p><div class="knoepfe">${knopf}</div></div>`;
}

/* Alle Vorschlaege einer Studie ohne Zeile, bester zuerst (ohne Befund vor
   Warnung vor Fehler; bei Gleichstand der Lauf vor dem Modell). */
const STUFE_RANG = {fehler: 2, warnung: 1};
function vorschlagListe(d) {
  const liste = [];
  if (d.vorschlag && d.vorschlag_pruefung) {
    const v = d.vorschlag;
    liste.push({name: v.art === 'kandidat' ? 'Kandidat des Regellesers'
        : (v.art === 'prosa' ? 'Vorschlag aus dem Ergebnistext' : 'Vorschlag des Laufs (Prozent-Rückrechnung)'),
      v, w: d.vorschlag_pruefung.was_tun || {},
      herkunft: v.art === 'kandidat' ? 'kandidat'
        : (v.art === 'prosa' ? 'vorschlag_prosa' : 'vorschlag_prozent')});
  }
  if (d.modell && d.modell.vorschlag) {
    liste.push({name: 'Modell-Vorschlag (' + (d.modell.modell || 'Modell') + ')',
      v: d.modell.vorschlag, w: (d.modell.pruefung || {}).was_tun || {},
      herkunft: 'vorschlag_modell'});
  }
  return liste.map((e, i) => [e, i]).sort((a, b) =>
    ((STUFE_RANG[a[0].w.stufe] || 0) - (STUFE_RANG[b[0].w.stufe] || 0)) || (a[1] - b[1]))
    .map(x => x[0]);
}

function ohneZeileHtml(d) {
  const liste = vorschlagListe(d);
  if (!liste.length) return ursacheHtml(d);
  const best = liste[0];
  const stufe = best.w.stufe || 'ok';
  const brauchbar = stufe !== 'fehler';
  const titel = !brauchbar ? '⚠ Noch keine Zeile - kein Vorschlag ist übernehmbar'
    : (stufe === 'warnung' ? '△ Noch keine Zeile - bester Vorschlag mit Warnung'
      : '✓ Noch keine Zeile - ein Vorschlag passt zum gedruckten Tabellenkopf');
  const eintraege = liste.map(e => {
    const sym = e.w.stufe === 'fehler' ? '⚠' : (e.w.stufe === 'warnung' ? '△' : '✓');
    const label = e.v.label || '';
    return `<li><b>${esc(e.name)}:</b> <span class="vals">${wertPaar(e.v)}</span>${label ? ' aus Zeile „' + esc(label.slice(0, 60)) + '“' : ''}
      - ${sym} ${esc(e.w.titel || '')}</li>`;
  }).join('');
  let knoepfe = '';
  if (brauchbar) {
    knoepfe = `<button class="btn ${stufe === 'warnung' ? '' : 'ok'}" type="button" data-wt="fuellen">
        Werte übernehmen: ${esc(best.v.e1)}/${esc(best.v.n1)} vs ${esc(best.v.e2)}/${esc(best.v.n2)}</button>
      <span class="hint">füllt die leeren Felder; anlegen mit "Zeile manuell", die Sperre prüft erneut</span>`;
  } else if (d.ursache && d.ursache.zeile && d.ursache.zeile.start >= 0) {
    knoepfe = '<button class="btn" type="button" data-wt="springen">Zur Stelle im Volltext ↧</button>';
  }
  const ursache = d.ursache ? `<p><b>${esc(d.ursache.titel)}:</b> ${esc(d.ursache.text)}</p>` : '';
  return `<div class="was-tun ${brauchbar ? (stufe === 'warnung' ? 'warnung' : 'ok') : 'fehler'}">
    <div class="titel">${titel}</div>
    <p>Die Extraktionsfelder sind leer: für diese Studie ist noch keine Zeile angelegt.
    Geprüft wurden nur die Vorschläge.</p>${ursache}
    <ul class="vorschlaege">${eintraege}</ul><div class="knoepfe">${knoepfe}</div></div>`;
}

function wasTunHtml(d) {
  if (!d.zeile) return ohneZeileHtml(d);
  const p = d.zeile ? d.pruefung : d.vorschlag_pruefung;
  const w = p && p.was_tun;
  if (!w) return ursacheHtml(d);
  const istZeile = !!d.zeile;
  const vorsatz = istZeile ? '' : (d.ursache ? `<p><b>${esc(d.ursache.titel)}:</b>
    ${esc(d.ursache.text)}</p>` : '<p><b>Zum Vorschlag:</b></p>');
  const saetze = (w.saetze || []).map(t => `<p>${esc(t)}</p>`).join('');
  let knoepfe = '';
  if (w.aktion === 'ablehnen' && istZeile) {
    knoepfe = `<button class="btn no" type="button" data-wt="ablehnen">Ablehnen: ${esc(GRUND_TEXT[w.grund] || w.grund)}</button>`;
  } else if (w.aktion === 'ablehnen') {
    knoepfe = '<span class="hint">Vorschlag nicht übernehmen; die Studie bleibt Abstinenz.</span>';
  } else if (w.aktion === 'kopfwerte') {
    knoepfe = `<button class="btn ok" type="button" data-wt="kopfwerte">Gedruckte Werte eintragen</button>
      <span class="hint">danach "Korrigiert freigeben" (S)</span>`;
  } else if (w.aktion === 'andere_zeile') {
    knoepfe = '<button class="btn" type="button" data-wt="kandidaten">Richtige Zeile in der Kandidatenliste wählen ↓</button>';
  } else if (w.aktion === 'freigeben' && istZeile) {
    knoepfe = '<span class="hint">Freigeben mit A, wenn der Beleg die Frage trifft.</span>';
  } else if (!istZeile && d.vorschlag && (w.aktion === 'freigeben' || w.aktion === 'pruefen')) {
    knoepfe = `<button class="btn ok" type="button" data-wt="anlegen">Zeile prüfen und anlegen</button>
      <span class="hint">${esc(d.vorschlag.e1)}/${esc(d.vorschlag.n1)} vs
      ${esc(d.vorschlag.e2)}/${esc(d.vorschlag.n2)} · der Beleg wird zeichengleich geprüft</span>`;
  }
  const verbessern = (w.verbessern || []).length ? `<details><summary>Was an der
    Extraktion zu ändern ist (${w.verbessern.length})</summary><ul>` +
    w.verbessern.map(t => `<li>${esc(t)}</li>`).join('') + '</ul></details>' : '';
  const symbol = w.stufe === 'fehler' ? '⚠' : (w.stufe === 'warnung' ? '△' : '✓');
  return `<div class="was-tun ${esc(w.stufe)}"><div class="titel">${symbol} ${esc(w.titel)}</div>
    ${vorsatz}${saetze}<div class="knoepfe">${knoepfe}</div>${verbessern}</div>`;
}

function bindeWasTun(d) {
  const p = d.zeile ? d.pruefung : d.vorschlag_pruefung;
  const w = (p && p.was_tun) || {};
  document.querySelectorAll('#card [data-wt]').forEach(btn => {
    btn.onclick = () => {
      const art = btn.dataset.wt;
      if (art === 'ablehnen') entscheiden('human_rejected', false, false, w.grund);
      else if (art === 'kopfwerte' && p.korrektur) {
        ['e1', 'n1', 'e2', 'n2'].forEach(k => { if ($(k)) $(k).value = p.korrektur[k]; });
        renderCalc(); pruefeLive();
        $('fehler').textContent = 'Gedruckte Werte eingetragen - mit "Korrigiert freigeben" (S) speichern.';
      } else if (art === 'kandidaten' && $('kandidaten')) {
        $('kandidaten').scrollIntoView({behavior: 'smooth', block: 'center'});
      } else if (art === 'fuellen') {
        const e = vorschlagListe(d)[0];
        if (!e) return;
        ['e1', 'n1', 'e2', 'n2'].forEach(k => { if ($(k)) $(k).value = e.v[k]; });
        renderCalc();
        pendingSpan = {quote: e.v.quote, start: e.v.start, end: e.v.ende, herkunft: e.herkunft};
        $('selection').textContent = e.name + ' übernommen: Armnamen prüfen, dann "Zeile manuell".';
        pruefeLive();
        if (e.v.start >= 0) springeZuSpan([e.v.start, e.v.ende], 'kandidat');
      } else if (art === 'springen' && d.ursache && d.ursache.zeile) {
        springeZuSpan([d.ursache.zeile.start, d.ursache.zeile.ende], 'kandidat');
      } else if (art === 'anlegen' && d.vorschlag) {
        const v = d.vorschlag;
        ['e1', 'n1', 'e2', 'n2'].forEach(k => { if ($(k)) $(k).value = v[k]; });
        renderCalc();
        pendingSpan = {quote: v.quote, start: v.start, end: v.ende,
          herkunft: v.art === 'kandidat' ? 'kandidat'
            : (v.art === 'prosa' ? 'vorschlag_prosa' : 'vorschlag_prozent')};
        manuellFreigeben();
      }
    };
  });
}

/* Unter jedem Zahlenfeld: woher die Zahl stammt. */
function renderHerkunft(p) {
  const felder = (p && p.felder) || {};
  ['e1', 'n1', 'e2', 'n2'].forEach(name => {
    const ziel = $('h-' + name), feld = felder[name], eingabe = $(name);
    if (!ziel) return;
    if (eingabe) eingabe.classList.toggle('feld-falsch',
      !!feld && (feld.status === 'gerechnet' || feld.status === 'abweichend'));
    if (!feld) { ziel.className = 'herkunft'; ziel.innerHTML = ''; return; }
    const symbol = {gedruckt: '✓', gerechnet: '✗', abweichend: '✗', unbekannt: '?'}[feld.status] || '';
    ziel.className = 'herkunft st-' + feld.status;
    ziel.innerHTML = `${symbol} ${esc(feld.text)}` + (feld.soll !== undefined && feld.soll !== null
      ? `<button class="btn small" type="button" data-soll="${esc(feld.soll)}">${esc(feld.soll)} eintragen</button>` : '');
    const knopf = ziel.querySelector('[data-soll]');
    if (knopf) knopf.onclick = () => { eingabe.value = knopf.dataset.soll; renderCalc(); pruefeLive(); };
  });
}

/* ------------------------------------------------------------ Lernsignale */
async function zeigeLernsignale() {
  oeffneModal('lern-modal');
  const ziel = $('lern-inhalt');
  ziel.innerHTML = '<p>Werte die Zeilen aus …</p>';
  try {
    const l = await (await fetch('/api/lernsignale')).json();
    const quellen = (l.quellen || []).map(q => {
      const anteil = q.zeilen ? q.mit_fehler / q.zeilen : 0;
      return `<tr><td>${esc(q.quelle)}</td><td>${q.zeilen}</td>
        <td class="gut">${q.sauber}</td>
        <td class="${q.mit_fehler ? 'schlecht' : ''}">${q.mit_fehler} (${Math.round(anteil * 100)} %)</td>
        <td>${q.abgelehnt}</td></tr>`;
    }).join('');
    const arten = (l.fehlerarten || []).map(a => `<tr><td><b>${esc(a.kurz || a.code)}</b>
      <div class="hint">${esc(a.code)}</div></td><td>${a.anzahl}</td>
      <td>${esc(a.verbessern || '–')}</td><td>${(a.beispiele || []).map(esc).join('<br>')}</td></tr>`).join('');
    ziel.innerHTML = `
      <p>Jede Zeile im Pool hat eine <b>Quelle</b>: die Stufe, die ihre Zahlen geliefert hat.
      Die Prüfung vergleicht die Zahlen mit dem gedruckten Tabellenkopf. Eine Quelle mit vielen
      Fehlerbefunden ist die Stelle, an der die Extraktion verbessert werden muss.
      Ein Sprachmodell ist an diesen Zahlen nur beteiligt, wenn die Quelle "Extraktion im Lauf" heißt.</p>
      <h3>1. Welche Quelle liefert falsche Zahlen?</h3>
      <table><thead><tr><th>Quelle der Zahlen</th><th>Zeilen</th><th>ohne Befund</th>
        <th>mit Fehlerbefund</th><th>abgelehnt</th></tr></thead><tbody>${quellen ||
        '<tr><td colspan="5">Noch keine Zeilen.</td></tr>'}</tbody></table>
      <h3>2. Welche Fehler, und was ist an der Extraktion zu ändern?</h3>
      <table><thead><tr><th>Fehlerart</th><th>Anzahl</th><th>Verbesserung der Extraktion</th>
        <th>Beispiele</th></tr></thead><tbody>${arten ||
        '<tr><td colspan="4">Keine Fehlerbefunde.</td></tr>'}</tbody></table>`;
  } catch (fehler) {
    ziel.innerHTML = `<p class="error">${esc(fehler.message)}</p>`;
  }
}

/* ------------------------------------------------- Plausibilitaetspruefung */
function pruefungHtml(p, titel) {
  if (!p) return '';
  const befunde = p.befunde || [];
  const stufe = befunde.some(b => b.stufe === 'fehler') ? 'fehler'
    : (befunde.some(b => b.stufe === 'warnung') ? 'warnung' : '');
  const kopf = befunde.length
    ? `${stufe === 'fehler' ? '⚠' : '△'} ${esc(titel)}: ${befunde.length} Befund(e)`
    : `✓ ${esc(titel)}: keine Befunde`;
  const liste = befunde.length ? '<ul>' + befunde.map(b =>
    `<li class="${esc(b.stufe)}"><b>${esc(b.stufe)}</b> · ${esc(b.text)}</li>`).join('') + '</ul>' : '';
  const arme = (p.arme || []).length ? `<table><thead><tr><th>Arm laut Kopf</th>
    <th>n (gedruckt)</th><th>E (Spalte)</th><th>Rolle</th></tr></thead><tbody>` +
    p.arme.map(a => `<tr><td>${esc(a.name)}</td><td class="mono">${esc(a.n ?? '–')}</td>
      <td class="mono">${esc(a.e ?? 'offen')}</td>
      <td>${({i:'Intervention', k:'Kontrolle'})[a.rolle] || 'nicht belegt'}</td></tr>`).join('') +
    '</tbody></table>' : '';
  const zuordnung = p.zuordnung ? `<div class="hint">Spaltenzuordnung: ${esc(p.zuordnung)}</div>` : '';
  const k = p.korrektur;
  const korrektur = k ? `<div>Werte laut Kopf: <span class="mono">${esc(k.e1)}/${esc(k.n1)}
    vs ${esc(k.e2)}/${esc(k.n2)}</span>
    <button class="btn small" type="button" data-korrektur="1"
      title="Gedruckte Kopfwerte in das 2x2-Raster übernehmen">Kopfwerte übernehmen</button></div>` : '';
  return `<div class="pruefung ${stufe}"><div class="titel">${kopf}</div>${liste}${arme}${zuordnung}${korrektur}</div>`;
}

function bindeKorrektur(wurzel, korrektur) {
  if (!wurzel || !korrektur) return;
  wurzel.querySelectorAll('[data-korrektur]').forEach(btn => {
    btn.onclick = () => {
      ['e1', 'n1', 'e2', 'n2'].forEach(k => { if ($(k)) $(k).value = korrektur[k]; });
      renderCalc();
      $('fehler').textContent = 'Kopfwerte übernommen - "Korrigiert freigeben" speichert sie.';
    };
  });
}

let pruefTimer = null;
function pruefeLive() {
  if (!daten || !daten.text_id || !$('pruefung')) return;
  clearTimeout(pruefTimer);
  pruefTimer = setTimeout(async () => {
    const quelle = pendingSpan || (daten.zeile ? {quote: daten.zeile.quote,
      start: (daten.spans || {}).quote ? daten.spans.quote[0] : -1} : null);
    if (!quelle) return;
    const koerper = {text_id: daten.text_id, start: quelle.start, quote: quelle.quote,
      e1: $('e1').value, n1: $('n1').value, e2: $('e2').value, n2: $('n2').value};
    try {
      const antwort = await fetch('/api/pruefung', {method: 'POST',
        headers: {'Content-Type': 'application/json'}, body: JSON.stringify(koerper)});
      if (!antwort.ok) return;
      const p = await antwort.json();
      renderHerkunft(p);
      $('pruefung').innerHTML = pruefungHtml(p, pendingSpan
        ? 'Prüfung der markierten Zeile' : 'Plausibilitätsprüfung (Kopf, Arme, Fallzahlen)');
      bindeKorrektur($('pruefung'), p.korrektur);
    } catch (_) { /* Pruefung ist Hilfe, kein Gate im Browser */ }
  }, 350);
}

function zeilenListeHtml(d) {
  const zeilen = d.zeilen_liste || [];
  if (!zeilen.length) return '<span class="empty">Keine Zeilen gelesen.</span>';
  const klasse = (rolle) => rolle === 'Hauptpool' ? 'haupt'
    : (rolle === 'Ohne Span' ? 'ohne'
    : (rolle === 'Zeitfenster-Abweichung' ? 'fenster' : ''));
  return `<h3>Alle extrahierten Zeilen dieser Studie (${zeilen.length})</h3>
    <table><thead><tr><th>Zeile</th><th>E1/n1</th><th>E2/n2</th>
    <th>Zeitfenster</th><th>Status</th></tr></thead><tbody>` +
    zeilen.map((z, i) => `<tr>
      <td class="zeile-name" data-sprung-start="${z.start}" data-sprung-ende="${z.ende}"
        title="Klick: im Volltext anspringen">${esc(z.label || '—')}</td>
      ${z.effect_type === 'r'
        ? `<td class="mono" colspan="2">r ${esc(z.r)} · n ${esc(z.n)}</td>`
        : `<td class="mono">${esc(z.e1)}/${esc(z.n1)}</td>
      <td class="mono">${esc(z.e2)}/${esc(z.n2)}</td>`}
      <td>${esc(z.fenster_text || '–')}</td>
      <td><span class="rolle ${klasse(z.rolle)}">${esc(z.rolle)}</span></td>
    </tr>`).join('') + '</tbody></table>';
}

function bindeKarte() {
  bindeKorrektur($('pruefung'), (daten && daten.pruefung || {}).korrektur);
  document.querySelectorAll('.vorschlag-box').forEach(box =>
    bindeKorrektur(box, (daten && daten.vorschlag_pruefung || {}).korrektur));
  // Jeder Sprungknopf nennt sein Ziel selbst: `quote` fuer E1/E2,
  // `n1`/`n2` fuer die Fallzahl im Tabellenkopf.
  document.querySelectorAll('#card [data-sprung]').forEach(el => {
    el.onclick = (ev) => {
      ev.preventDefault();
      const ziel = el.dataset.sprung;
      springeZuSpan(daten && daten.spans ? daten.spans[ziel] : null, ziel);
    };
  });
  // Eine Zahl des Vorschlags: eigener Sprung auf die Stelle, eigene Marke.
  document.querySelectorAll('#card [data-wert]').forEach(btn => {
    btn.onclick = (ev) => {
      ev.preventDefault();
      const von = parseInt(btn.dataset.von, 10);
      const bis = parseInt(btn.dataset.bis, 10);
      if (!(von >= 0 && bis > von)) return;
      if (!springeZuSpan([von, bis], btn.dataset.wert))
        $('selection').textContent = 'Stelle nicht gefunden - im Rohtext suchen.';
    };
  });
  document.querySelectorAll('#card [data-fuellen]').forEach(btn => {
    btn.onclick = (ev) => {
      ev.stopPropagation();
      uebernehmeKandidat(parseInt(btn.dataset.fuellen, 10));
    };
  });
  document.querySelectorAll('#card .kandidat .lab').forEach(el => {
    el.onclick = () => {
      const i = parseInt(el.parentElement.dataset.kandidat, 10);
      const k = (daten.kandidaten || [])[i];
      if (k) springeZuSpan([k.start, k.ende], 'kandidat');
    };
  });
  document.querySelectorAll('#card [data-modell]').forEach(btn => {
    btn.onclick = () => {
      const v = daten && daten.modell && daten.modell.vorschlag;
      if (!v) return;
      ['e1', 'n1', 'e2', 'n2'].forEach(k => { if ($(k)) $(k).value = v[k]; });
      renderCalc();
      pendingSpan = {quote: v.quote, start: v.start, end: v.ende, herkunft: 'vorschlag_modell'};
      $('selection').textContent = 'Modell-Vorschlag: Befunde lesen, Armnamen prüfen, '
        + 'dann "Zeile manuell" bestätigen.';
      pruefeLive();
      if (v.start >= 0) springeZuSpan([v.start, v.ende], 'kandidat');
    };
  });
  document.querySelectorAll('#card [data-vorschlag]').forEach(btn => {
    btn.onclick = () => {
      const v = daten && daten.vorschlag;
      if (!v) return;
      ['e1', 'n1', 'e2', 'n2'].forEach(k => { if ($(k)) $(k).value = v[k]; });
      renderCalc();
      pendingSpan = {quote: v.quote, start: v.start, end: v.ende,
        herkunft: v.art === 'kandidat' ? 'kandidat'
          : (v.art === 'prosa' ? 'vorschlag_prosa' : 'vorschlag_prozent')};
      $('selection').textContent = 'Vorschlag aus Prozenten: Armnamen prüfen, '
        + 'dann "Zeile manuell" bestätigen.';
      pruefeLive();
      if (v.start >= 0) springeZuSpan([v.start, v.ende], 'kandidat');
    };
  });
  document.querySelectorAll('#zeilen-liste .zeile-name').forEach(el => {
    el.onclick = () => springeZuSpan([parseInt(el.dataset.sprungStart, 10),
                                      parseInt(el.dataset.sprungEnde, 10)], null);
  });
}

function uebernehmeKandidat(i) {
  const k = (daten && daten.kandidaten || [])[i];
  if (!k) return;
  $('e1').value = k.e1; $('n1').value = k.n1;
  $('e2').value = k.e2; $('n2').value = k.n2;
  renderCalc();
  pendingSpan = {quote: k.quote, start: k.start, end: k.ende,
    herkunft: k.vorschlag ? 'vorschlag_prozent' : 'kandidat'};
  $('selection').textContent = `Kandidat übernommen: ${k.label} · ` +
    `${k.start}:${k.ende} · Prüfung zeichengleich`;
  pruefeLive();
  springeZuSpan([k.start, k.ende], 'kandidat');
}

/* ---------------------------------------------------------------- Springen */
function zentriere(el) {
  const c = $('reader');
  const r = el.getBoundingClientRect(), cr = c.getBoundingClientRect();
  c.scrollTop += r.top - cr.top - c.clientHeight / 2 + r.height / 2;
}

function pulseAn(el) {
  if (!el) return;
  el.classList.remove('pulse');
  void el.offsetWidth;          // Neustart der Animation erzwingen
  el.classList.add('pulse');
  setTimeout(() => el.classList.remove('pulse'), 1200);
}

function elementZuSpan(start, ende, rolle) {
  const ziel = $('reader');
  if (!ziel) return null;
  if (rolle) {
    const direkt = ziel.querySelector(`[data-rolle="${rolle}"]`);
    if (direkt) return direkt;
  }
  if (start === null || start === undefined || start < 0) return null;
  const bloecke = [...ziel.querySelectorAll('[data-start]')];
  const passt = bloecke.filter(b => {
    const s = parseInt(b.dataset.start, 10), e = parseInt(b.dataset.ende, 10);
    return s <= start && e >= (ende || start);
  });
  return passt.length ? passt[passt.length - 1] : null;
}

// Fundstelle der Fallzahl n (Korrelationspfad): Kontext und Zahl der Stellen.
function nBelegText(b) {
  if (!b) return '';
  if (!b.anzahl) return 'n steht nicht als Zahl im Volltext – Beleg fehlt';
  return `Beleg ${esc(b.art)}: „…${esc(b.kontext)}…“` +
    (b.anzahl > 1 ? ` · ${b.anzahl} Stellen im Text` : '');
}

function springeZuSpan(span, rolle) {
  const start = span ? span[0] : null, ende = span ? span[1] : null;
  // Genauer Treffer zuerst: eine einzelne gedruckte Zahl hat eine eigene id.
  const genau = rolle && start >= 0 ? document.getElementById('ziel-' + rolle) : null;
  const el = genau || elementZuSpan(start, ende, rolle);
  if (!el) return false;
  el.scrollIntoView({behavior: 'smooth', block: 'center', inline: 'nearest'});
  zentriere(el);
  pulseAn(el);
  const zeile = el.closest ? el.closest('tr') : null;
  if (zeile && zeile !== el) pulseAn(zeile);
  return true;
}

/* ------------------------------------------------------------------ Reader */
// Standard ist die Leseansicht. Die Tabellen dort brechen nicht mehr um.
// Der Rohtext (zeichengleiche Offsets) bleibt einen Klick entfernt.
let ansicht = 'md';        // 'md' = Leseansicht, 'raw' = Rohtext mit Offsets

function aktualisiereAnsicht() {
  if ($('ansicht-md')) $('ansicht-md').classList.toggle('active', ansicht === 'md');
  if ($('ansicht-raw')) $('ansicht-raw').classList.toggle('active', ansicht === 'raw');
  if ($('reader-hinweis')) {
    $('reader-hinweis').textContent = ansicht === 'md'
      ? 'Leseansicht · Anker und Prüfung laufen auf dem Rohtext'
      : 'Rohtext · Zeichen-Offsets exakt';
  }
}

function renderReader(text, spans) {
  const ziel = $('reader');
  if (!text) { ziel.innerHTML = '<p class="empty">Kein Volltext gespeichert.</p>'; return; }
  if (ansicht === 'md' && daten && daten.lese_html) {
    ziel.className = 'md';
    ziel.innerHTML = daten.lese_html;
    speichereZeilen(text);
    // Lieber die Belegzeile selbst anspringen als den ganzen Block.
    const erstes = ziel.querySelector('tr.hl-quote') ||
                   ziel.querySelector('[data-rolle="quote"]') ||
                   ziel.querySelector('tr.hl-kopf') ||
                   ziel.querySelector('[data-rolle="kopf"]');
    if (erstes) zentriere(erstes);
    aktualisiereAnsicht();
    $('selection').textContent = '';
    return;
  }
  ziel.className = 'text';
  const qs = spans.quote || [-1, -1], ks = spans.kopf || [-1, -1];
  let pos = 0, out = '';
  text.split('\n').forEach((zeile) => {
    const start = pos, ende = pos + zeile.length;
    const trefferQuote = qs[0] >= 0 && start <= qs[1] && ende >= qs[0];
    const trefferKopf = ks[0] >= 0 && start <= ks[1] && ende >= ks[0];
    const klasse = trefferQuote ? 'hl-quote' : (trefferKopf ? 'hl-kopf' : '');
    const tab = zeile.trim().startsWith('|') ? ' tab-zeile' : '';
    // Der Zeilenumbruch steht als eigener Textknoten im Reader: nur so
    // stimmen die Zeichen-Offsets einer Textauswahl mit `text` ueberein.
    out += `<span class="line ${klasse}${tab}" data-start="${start}" data-ende="${ende}">${esc(zeile) || ' '}</span>\n`;
    pos = ende + 1;
  });
  ziel.innerHTML = out;
  speichereZeilen(text);
  const erstes = ziel.querySelector('.hl-quote') || ziel.querySelector('.hl-kopf');
  if (erstes) zentriere(erstes);
  aktualisiereAnsicht();
  $('selection').textContent = '';
}

let zeilenDaten = [];
function speichereZeilen(text) {
  zeilenDaten = []; let pos = 0;
  text.split('\n').forEach(zeile => {
    zeilenDaten.push({start: pos, ende: pos + zeile.length});
    pos += zeile.length + 1;
  });
}

function auswahlSpan() {
  const auswahl = window.getSelection();
  if (!auswahl || auswahl.isCollapsed) return null;
  const bereich = auswahl.getRangeAt(0);
  const pre = $('reader');
  if (!pre.contains(bereich.commonAncestorContainer)) return null;
  // Laenge des Textes vom Reader-Anfang bis zur Grenze: das zaehlt auch
  // Zeilenumbrueche und funktioniert, wenn die Grenze ein Element ist.
  const bis = (container, offset) => {
    const r = document.createRange();
    r.selectNodeContents(pre);
    try { r.setEnd(container, offset); } catch (e) { return -1; }
    return r.toString().length;
  };
  const start = bis(bereich.startContainer, bereich.startOffset);
  const ende = bis(bereich.endContainer, bereich.endOffset);
  if (start < 0 || ende <= start) return null;
  return {start, ende};
}

async function auswahlUebernehmen() {
  const span = auswahlSpan();
  if (!span) { $('selection').textContent = 'Keine Textstelle markiert.'; return; }
  const text = daten && daten.text ? daten.text : '';
  const quote = text.slice(span.start, span.ende);
  const antwort = await fetch('/api/zitat', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({text_id: daten.text_id, quote: quote,
                          start: span.start, end: span.ende})});
  const ergebnis = await antwort.json();
  if (!antwort.ok || !ergebnis.ok) {
    $('selection').innerHTML = `<span class="error">${esc(ergebnis.fehler || 'Zitat nicht belegt')}</span>`;
    return;
  }
  pendingSpan = {quote: quote, start: ergebnis.start, end: ergebnis.end};
  $('selection').innerHTML = `Beleg übernommen: <code>${ergebnis.start}:${ergebnis.end}</code> · ` +
    `${quote.length} Zeichen · Prüfung <b>zeichengleich</b>`;
  const btn = $('btn-manuell');
  if (btn) btn.disabled = false;
}

function suchen(vorwaerts) {
  const begriff = $('search-text').value.trim();
  const pre = $('reader');
  if (!begriff) { renderReader(daten ? daten.text : '', daten ? daten.spans : {}); treffer = []; return; }
  // Treffer brauchen Zeichen-Offsets: dafuer in den Rohtext wechseln.
  if (ansicht !== 'raw') {
    ansicht = 'raw';
    renderReader(daten && daten.text ? daten.text : '', daten ? daten.spans : {});
  }
  const text = daten && daten.text ? daten.text : '';
  treffer = []; trefferIndex = -1;
  const klein = text.toLowerCase(), nadel = begriff.toLowerCase();
  let i = klein.indexOf(nadel);
  while (i >= 0) { treffer.push(i); i = klein.indexOf(nadel, i + nadel.length); }
  $('reader').innerHTML = markiere(text, treffer, nadel.length, -1);
  if (treffer.length) { trefferIndex = vorwaerts ? 0 : treffer.length - 1; springe(); }
  $('hit-info').textContent = treffer.length ? `${trefferIndex+1} von ${treffer.length}` : 'kein Treffer';
}

function springe() {
  const pre = $('reader');
  pre.querySelectorAll('mark.hit').forEach(m => m.classList.remove('current'));
  const marken = pre.querySelectorAll('mark.hit');
  if (!marken.length) return;
  const ziel = marken[trefferIndex];
  ziel.classList.add('current');
  ziel.scrollIntoView({block: 'center'});
  $('hit-info').textContent = `${trefferIndex+1} von ${treffer.length}`;
}

function markiere(text, stellen, laenge, aktivIndex) {
  let out = '', pos = 0;
  for (const stelle of stellen) {
    out += esc(text.slice(pos, stelle));
    out += `<mark class="hit">${esc(text.slice(stelle, stelle + laenge))}</mark>`;
    pos = stelle + laenge;
  }
  out += esc(text.slice(pos));
  return out.split('\n').map(z => `<span class="line">${z || ' '}</span>`).join('');
}

/* ---------------------------------------------------------------- Steuerung */
function weiter(schritt) {
  const liste = geordnet(sichtbar());
  if (!liste.length) return;
  let i = liste.findIndex(e => e.id === aktiv);
  if (i < 0) i = 0;
  i = (i + schritt + liste.length) % liste.length;
  open(liste[i].id);
}

document.addEventListener('keydown', (ev) => {
  const tag = (ev.target.tagName || '').toLowerCase();
  if (tag === 'input' || tag === 'textarea') return;
  const taste = ev.key.toLowerCase();
  if (taste === 'a') { entscheiden('human_approved', false); ev.preventDefault(); }
  else if (taste === 's') { entscheiden('human_edited', true); ev.preventDefault(); }
  else if (taste === 'r') { entscheiden('human_rejected', false); ev.preventDefault(); }
  else if (taste === 'j') { weiter(1); ev.preventDefault(); }
  else if (taste === 'k') { weiter(-1); ev.preventDefault(); }
  else if (taste === '/') { $('search').focus(); ev.preventDefault(); }
  else if (taste === 'l' && window.__liste) { window.__liste(); ev.preventDefault(); }
});

/* ------------------------------------------------------------------ Modale */
function oeffneModal(id) { const m = $(id); if (m) m.classList.add('open'); }
function schliesseModal(id) { const m = $(id); if (m) m.classList.remove('open'); }

async function ladeZustand() {
  const antwort = await fetch('/api/zustand');
  const z = await antwort.json();
  eintraege = z.eintraege || eintraege;
  S.pool = z.pool || S.pool; S.geprueft = z.geprueft; S.gesamt = z.gesamt;
  renderKopf(); renderListe();
}

/* ------------------------------------------------------------------ Upload */
async function dateienHochladen(dateien) {
  const liste = $('upload-liste');
  if (!dateien || !dateien.length) return;
  liste.innerHTML = '<li>Lade hoch und lese …</li>';
  const form = new FormData();
  [...dateien].forEach(d => form.append('dateien', d, d.name));
  try {
    const antwort = await fetch('/api/upload', {method: 'POST', body: form});
    const ergebnis = await antwort.json();
    if (!antwort.ok) throw new Error(ergebnis.fehler || 'Upload fehlgeschlagen');
    const neu = (ergebnis.neu || []).map(n => `<li>✓ <b>${esc(n.titel || n.source_id)}</b> — ` +
      esc(n.art === 'zeile' ? `Zeile gelesen: ${n.e1}/${n.n1} gegen ${n.e2}/${n.n2}`
                            : 'Abstinenz: ' + (n.grund || '')) + '</li>');
    const fehler = (ergebnis.fehler || []).map(f => `<li class="error">✗ ${esc(f)}</li>`);
    liste.innerHTML = neu.concat(fehler).join('') || '<li>Keine Datei verarbeitet.</li>';
    await ladeZustand();
  } catch (fehler) {
    liste.innerHTML = `<li class="error">${esc(fehler.message)}</li>`;
  }
}

/* ----------------------------------------------------------------- Vorschau */
async function zeigeVorschau() {
  oeffneModal('vorschau-modal');
  const ziel = $('vorschau-inhalt');
  ziel.innerHTML = '<p>Erzeuge Vorschau aus den freigegebenen Zeilen …</p>';
  try {
    const antwort = await fetch('/api/vorschau');
    const daten = await antwort.json();
    if (!antwort.ok) throw new Error(daten.fehler || 'Vorschau fehlgeschlagen');
    ziel.innerHTML = daten.html || '<p>Kein Inhalt.</p>';
    $('vorschau-status').textContent = daten.hinweis || '';
  } catch (fehler) {
    ziel.innerHTML = `<p class="error">${esc(fehler.message)}</p>`;
  }
}

function start() {
  renderKopf(); renderListe();
  $('search').oninput = (ev) => { suche = ev.target.value.toLowerCase(); renderListe(); };
  document.querySelectorAll('.tab').forEach(tab => {
    tab.onclick = () => {
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active'); filter = tab.dataset.filter; renderListe();
    };
  });
  $('search-text').oninput = () => suchen(true);
  $('hit-prev').onclick = () => { if (treffer.length) { trefferIndex = (trefferIndex - 1 + treffer.length) % treffer.length; springe(); } };
  $('hit-next').onclick = () => { if (treffer.length) { trefferIndex = (trefferIndex + 1) % treffer.length; springe(); } };
  $('take-quote').onclick = auswahlUebernehmen;
  if ($('btn-manuell')) $('btn-manuell').onclick = manuellFreigeben;
  $('ansicht-md').onclick = () => {
    ansicht = 'md';
    renderReader(daten ? daten.text : '', daten ? daten.spans : {});
  };
  $('ansicht-raw').onclick = () => {
    ansicht = 'raw';
    renderReader(daten ? daten.text : '', daten ? daten.spans : {});
  };
  $('btn-upload').onclick = () => { $('upload-liste').innerHTML = ''; oeffneModal('upload-modal'); };
  $('datei').onchange = (ev) => dateienHochladen(ev.target.files);
  const drop = $('drop');
  if (drop) {
    ['dragenter', 'dragover'].forEach(e => drop.addEventListener(e, (ev) => {
      ev.preventDefault(); drop.classList.add('aktiv');
    }));
    ['dragleave', 'drop'].forEach(e => drop.addEventListener(e, (ev) => {
      ev.preventDefault(); drop.classList.remove('aktiv');
    }));
    drop.addEventListener('drop', (ev) => dateienHochladen(ev.dataTransfer.files));
    drop.onclick = () => $('datei').click();
  }
  // Die Kopfzeile bricht je nach Breite um: ihre echte Hoehe bestimmt,
  // wie viel Platz die drei Spalten haben.
  const kopfHoehe = () => {
    const kopf = document.querySelector('header');
    if (kopf) document.documentElement.style.setProperty('--kopf', kopf.offsetHeight + 'px');
  };
  kopfHoehe();
  window.addEventListener('resize', kopfHoehe);
  const haupt = document.querySelector('main.split');
  const setzeListe = (zu) => {
    haupt.classList.toggle('ohne-liste', zu);
    $('btn-liste').textContent = zu ? '»' : '«';
    try { localStorage.setItem('review-liste-zu', zu ? '1' : '0'); } catch (_) {}
  };
  let listeZu = false;
  try { listeZu = localStorage.getItem('review-liste-zu') === '1'; } catch (_) {}
  setzeListe(listeZu);
  $('btn-liste').onclick = () => setzeListe(!haupt.classList.contains('ohne-liste'));
  window.__liste = () => $('btn-liste').click();
  $('btn-gross').onclick = () => {
    const haupt = document.querySelector('main.split');
    haupt.classList.toggle('gross');
    $('btn-gross').classList.toggle('aktiv', haupt.classList.contains('gross'));
  };
  $('btn-vorschau').onclick = zeigeVorschau;
  $('btn-lern').onclick = zeigeLernsignale;
  if ($('form-final')) $('form-final').onsubmit = (ev) => {
    const n = (S.pool || {}).mit_befund || 0;
    if (n && !confirm(`${n} freigegebene Zeile(n) haben einen Fehlerbefund ohne `
        + 'Begründung (Filter ⚠ Befund). Trotzdem finalisieren und poolen?')) ev.preventDefault();
  };
  document.querySelectorAll('[data-zu]').forEach(el => {
    el.onclick = () => schliesseModal(el.dataset.zu);
  });
  document.querySelectorAll('.modal').forEach(m => {
    m.addEventListener('click', (ev) => { if (ev.target === m) m.classList.remove('open'); });
  });
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape') document.querySelectorAll('.modal.open')
      .forEach(m => m.classList.remove('open'));
  });
  // Direktlink `#<id>` oeffnet eine Studie (Befund teilen, Screenshot).
  const anker = decodeURIComponent((location.hash || '').slice(1));
  const ziel = eintraege.find(e => e.id === anker) || geordnet(sichtbar())[0];
  if (ziel) open(ziel.id);
  window.addEventListener('hashchange', () => {
    const id = decodeURIComponent((location.hash || '').slice(1));
    if (id && id !== aktiv && eintraege.some(e => e.id === id)) open(id);
  });
}
document.addEventListener('DOMContentLoaded', start);
"""


# ------------------------------------------------------------------ Formate
def _text(wert, standard: str = "-") -> str:
    """Ein Anzeigewert als Text; fehlende Werte werden zum Platzhalter."""
    if wert is None or wert == "":
        return standard
    return str(wert)


def _zahl(wert, stellen: int = 3) -> str:
    if wert is None or wert == "":
        return "-"
    try:
        return ("%." + str(int(stellen)) + "f") % float(wert)
    except (TypeError, ValueError):
        return _text(wert)


def _esc(wert) -> str:
    return html.escape(_text(wert), quote=True)


def ausschnitt_html(ausschnitt: str, quote: str) -> str:
    """Der Ausschnitt mit fett markiertem Zitat - vollstaendig escaped.

    Gesucht wird der erste Treffer des Zitats im Ausschnitt. Ein Zitat, das
    im Ausschnitt nicht steht (etwa nach einer Kuerzung), bleibt unmarkiert;
    die Stelle wird dann nicht erfunden.
    """
    roh = _text(ausschnitt, "")
    zit = _text(quote, "")
    if not roh:
        return "<em>kein Kontext-Ausschnitt</em>"
    stelle = roh.find(zit) if zit else -1
    if stelle < 0:
        return html.escape(roh, quote=False)
    vorher = html.escape(roh[:stelle], quote=False)
    mitte = html.escape(roh[stelle:stelle + len(zit)], quote=False)
    nachher = html.escape(roh[stelle + len(zit):], quote=False)
    return vorher + "<mark>" + mitte + "</mark>" + nachher


# ------------------------------------------------------------ Live-Pooling
def _live_pool(zustand: dict) -> dict:
    """Pool ueber die freigegebenen und bearbeiteten Zeilen (nur Rechnung).

    Gibt `k`, den g-Pool, den OR-Pool mit Intervall und I^2 zurueck. Bei
    weniger als zwei Zeilen steht das im Feld `hinweis`, nie eine erfundene
    Zahl.
    """
    frei = (review.FREIGEGEBEN, review.BEARBEITET)
    zeilen = [z for z in (zustand.get("zeilen") or [])
              if z.get("entscheidung") in frei]
    or_zeilen: List[dict] = []
    g_zeilen: List[dict] = []
    for z in zeilen:
        werte = [z.get(k) for k in ("events", "n_treatment", "events_control",
                                    "n_control")]
        if any(wert in (None, "") for wert in werte):
            continue
        log_or, var, _note = log_or_from_2x2(*[float(w) for w in werte])
        if log_or is None or not var:
            continue
        g = g_from_2x2(*[float(w) for w in werte])
        if g.g is not None and g.se:
            g_zeilen.append({"label": z.get("row_id") or z.get("pmcid") or "",
                             "source_id": z.get("row_id") or "",
                             "est": g.g, "se": g.se})
        or_zeilen.append({"label": z.get("row_id") or z.get("pmcid") or "",
                          "source_id": z.get("row_id") or "",
                          "est": log_or, "se": math.sqrt(var)})
    aus = {"k": len(or_zeilen), "g": None, "g_low": None, "g_high": None,
           "or": None, "ci_low": None, "ci_high": None, "i2": None,
           "hinweis": ""}
    if len(or_zeilen) < 2:
        aus["hinweis"] = "weniger als zwei poolbare Zeilen"
        if len(or_zeilen) == 1:
            # Bei k = 1 ist kein Pool moeglich, aber die Einzelstudie hat ein
            # eigenes 95 %-KI - das ist keine erfundene Zahl und wird gezeigt.
            z = or_zeilen[0]
            aus["or"] = math.exp(z["est"])
            aus["ci_low"] = math.exp(z["est"] - 1.96 * z["se"])
            aus["ci_high"] = math.exp(z["est"] + 1.96 * z["se"])
            if g_zeilen:
                aus["g"] = g_zeilen[0]["est"]
                aus["g_low"] = g_zeilen[0]["est"] - 1.96 * g_zeilen[0]["se"]
                aus["g_high"] = g_zeilen[0]["est"] + 1.96 * g_zeilen[0]["se"]
            aus["hinweis"] = ("k = 1: kein Pool, sondern die Einzelstudie "
                              "mit eigenem 95 %-KI; I² ist nicht definiert")
        return aus
    or_pool = pooling.pool(or_zeilen, "reml")
    g_pool = pooling.pool(g_zeilen, "reml")
    aus.update({
        "g": g_pool.get("pooled"), "i2": or_pool.get("i2"),
        "g_low": g_pool.get("ci_low"), "g_high": g_pool.get("ci_high"),
        "or": math.exp(or_pool["pooled"]),
        "ci_low": math.exp(or_pool["ci_low"]),
        "ci_high": math.exp(or_pool["ci_high"]),
        "tau2": or_pool.get("tau2_reml"),
    })
    return aus


# --------------------------------------------------------------- Eintraege
def _entscheidung(zeile: dict) -> str:
    return str(zeile.get("entscheidung") or review.OFFEN)


def _filter(entscheidung: str) -> str:
    if entscheidung == review.FREIGEGEBEN:
        return "freigegeben"
    if entscheidung == review.BEARBEITET:
        return "freigegeben"
    if entscheidung == review.ABGELEHNT:
        return "abgelehnt"
    return "offen"


def _eintraege(zustand: dict) -> List[dict]:
    """Alle Studien des Laufs als Liste: Zeilen, Abstinenzen, Kandidaten."""
    aus: List[dict] = []
    gesehen = set()
    for zeile in zustand.get("zeilen") or []:
        row_id = str(zeile.get("row_id") or "")
        pmcid = str(zeile.get("pmcid") or zeile.get("source_id") or "")
        gesehen.add(pmcid)
        aus.append({
            "id": row_id or pmcid, "row_id": row_id, "pmcid": pmcid,
            "titel": zeile.get("titel") or "", "jahr": zeile.get("jahr"),
            "text_id": zeile.get("text_id") or "",
            "entscheidung": _entscheidung(zeile), "filter": _filter(_entscheidung(zeile)),
            "art": "zeile", "grund": "",
        })
    for eintrag in zustand.get("abstinenz") or []:
        quelle = str(eintrag.get("source_id") or "")
        if quelle in gesehen:
            continue
        # Eine Abstinenz mit rueckgerechneter Armzahl ist ein Vorschlag:
        # eigener Reiter, eigener Badge, eigener Grund fuer den Menschen.
        vorschlag = eintrag.get("vorschlag") or None
        aus.append({
            "id": "abs:%s" % quelle, "row_id": "", "pmcid": quelle,
            "titel": eintrag.get("titel") or "", "jahr": eintrag.get("jahr"),
            "text_id": eintrag.get("text_id") or "",
            "entscheidung": "",
            "status": "vorschlag" if vorschlag else "abstinenz",
            "filter": "vorschlag" if vorschlag else "abstinenz",
            "art": "abstinenz", "vorschlag": vorschlag,
            "grund": eintrag.get("grund") or "",
        })
    for studie in zustand.get("studien") or []:
        quelle = str(studie.get("source_id") or studie.get("pmcid") or "")
        if not quelle or quelle in gesehen:
            continue
        aus.append({
            "id": "studie:%s" % quelle, "row_id": "", "pmcid": quelle,
            "titel": studie.get("titel") or "", "jahr": studie.get("jahr"),
            "text_id": studie.get("text_id") or "",
            "entscheidung": "", "filter": "abstinenz", "art": "kandidat",
            "grund": studie.get("grund") or "kein Effektwert extrahiert",
        })
    return aus


def _zaehler(eintraege: List[dict]) -> Tuple[int, int]:
    geprueft = sum(1 for e in eintraege if e["art"] == "zeile"
                   and e["entscheidung"] in (review.FREIGEGEBEN,
                                             review.BEARBEITET,
                                             review.ABGELEHNT))
    gesamt = sum(1 for e in eintraege if e["art"] == "zeile")
    return geprueft, gesamt


def _zeilen_werte(zeile: dict) -> Dict[str, object]:
    return {"e1": zeile.get("events"), "n1": zeile.get("n_treatment"),
            "e2": zeile.get("events_control"), "n2": zeile.get("n_control")}


def _pruefe(db_pfad: str, text_id: str, start, werte: Dict[str, object],
            pico: dict, quote: str = "", text: str = "") -> dict:
    """Plausibilitaetspruefung gegen den gedruckten Tabellenkopf (read-only)."""
    if not text:
        _tid, text = _volltext(db_pfad, [str(text_id or "")])
    if not text:
        return {"befunde": [], "arme": [], "korrektur": None, "zuordnung": "",
                "kopf": "", "ohne_text": True}
    try:
        start = int(start) if start not in (None, "") else -1
    except (TypeError, ValueError):
        start = -1
    if start < 0 and quote:
        from .extraction import locate_quote

        span = locate_quote(text, quote)
        start = int(span.start) if span is not None else -1
    return review_pruefung.pruefe_zeile(text, start, werte, pico, quote)


def _befund_stufe(pruefung: Optional[dict]) -> str:
    stufen = {b.get("stufe") for b in (pruefung or {}).get("befunde") or []}
    if review_pruefung.FEHLER in stufen:
        return review_pruefung.FEHLER
    if review_pruefung.WARNUNG in stufen:
        return review_pruefung.WARNUNG
    return ""


_URSACHE_CACHE: Dict[tuple, dict] = {}


def _ursache(db_pfad: str, text_id: str, quelle: str, pico: dict) -> dict:
    """Warum die Studie ohne Zeile blieb (Volltexte sind unveraenderlich:
    der Cache haengt an Text-ID und PICO)."""
    schluessel = (db_pfad, str(text_id or ""), str(quelle or ""),
                  json.dumps(pico or {}, sort_keys=True))
    if schluessel not in _URSACHE_CACHE:
        _tid, text = _volltext(db_pfad, [str(text_id or ""), str(quelle or "")])
        if not text:
            ergebnis = {"art": review_ursache.NICHTS,
                        "titel": review_ursache.TITEL[review_ursache.NICHTS],
                        "text": "Kein Volltext im Cache."}
        else:
            ergebnis = review_ursache.ordne_ein(text, pico or {},
                                               _kandidaten(text, pico or {}, None))
        _URSACHE_CACHE[schluessel] = ergebnis
    return _URSACHE_CACHE[schluessel]


_MODELL_CACHE: Dict[tuple, dict] = {}
_MODELL_STILL = (review_ursache.KEINE_PRIMAER, review_ursache.ANDERE_FRAGE)


def _modell(db_pfad: str, text_id: str, quelle: str, pico: dict,
            ursache: Optional[dict]) -> dict:
    """Gespeicherte Modellantwort als geprueften Vorschlag (kein Netz).

    Bei "Keine Primaerstudie" und "Andere Fragestellung" wird der Vorschlag
    unterdrueckt: das Modell liest dort Metaanalyse-Summen und fremde
    Vergleiche (UI-Demo 2026-12-11)."""
    if not db_pfad:
        return {}
    schluessel = (db_pfad, str(text_id or ""), str(quelle or ""),
                  json.dumps(pico or {}, sort_keys=True), (ursache or {}).get("art"))
    if schluessel in _MODELL_CACHE:
        return _MODELL_CACHE[schluessel]
    antworten = review_modell.lade_antworten(Path(db_pfad).parent)
    antwort = antworten.get(str(quelle or ""))
    ergebnis: dict = {}
    if antwort is not None:
        _tid, text = _volltext(db_pfad, [str(text_id or ""), str(quelle or "")])
        ergebnis = review_modell.vorschlag(text, antwort, pico) if text else {}
        v = ergebnis.get("vorschlag")
        if v and ursache and ursache.get("art") in _MODELL_STILL:
            ergebnis = {"modell": ergebnis.get("modell"), "werte": v,
                        "notiz": "%s nennt %s/%s vs %s/%s - unterdrückt: %s."
                        % (ergebnis.get("modell"), v["e1"], v["n1"], v["e2"], v["n2"],
                           ursache.get("titel"))}
        elif v:
            pruefung = review_pruefung.pruefe_zeile(text, v["start"], v, pico or {},
                                                    v["quote"])
            ergebnis["pruefung"] = pruefung
            ergebnis["stufe"] = _befund_stufe(pruefung) or "sauber"
    _MODELL_CACHE[schluessel] = ergebnis
    return ergebnis


def _markiere_befunde(zustand: dict, eintraege: List[dict], db_pfad: str) -> int:
    """Befundstufe je Zeile in die Liste; Rueckgabe: freigegebene mit Fehler."""
    if not db_pfad:
        return 0
    pico = zustand.get("pico") or {}
    nach_id = {str(z.get("row_id") or ""): z for z in zustand.get("zeilen") or []}
    offen = 0
    for eintrag in eintraege:
        zeile = nach_id.get(eintrag.get("row_id") or "")
        if eintrag.get("art") in ("abstinenz", "kandidat") and not eintrag.get("vorschlag"):
            u = _ursache(db_pfad, eintrag.get("text_id"), eintrag.get("pmcid"), pico)
            m = _modell(db_pfad, eintrag.get("text_id"), eintrag.get("pmcid"), pico, u)
            if m.get("vorschlag"):
                eintrag["modell"] = m.get("stufe")
            eintrag.update({"ursache": u["art"], "ursache_titel": u["titel"],
                            "ursache_text": u["text"],
                            "ursache_rang": review_ursache.RANG.get(u["art"], 9)})
            continue
        if eintrag.get("vorschlag"):
            u = _ursache(db_pfad, eintrag.get("text_id"), eintrag.get("pmcid"), pico)
            m = _modell(db_pfad, eintrag.get("text_id"), eintrag.get("pmcid"), pico, u)
            if m.get("vorschlag"):
                eintrag["modell"] = m.get("stufe")
        if eintrag.get("art") == "zeile" and zeile is not None:
            pruefung = _pruefe(db_pfad, zeile.get("text_id"),
                               zeile.get("quote_start"), _zeilen_werte(zeile),
                               pico, str(zeile.get("quote") or ""))
        elif eintrag.get("vorschlag"):
            v = eintrag["vorschlag"]
            pruefung = _pruefe(db_pfad, eintrag.get("text_id"), v.get("start"),
                               v, pico, str(v.get("quote") or ""))
        else:
            continue
        eintrag["befund"] = _befund_stufe(pruefung)
        eintrag["befunde"] = [b.get("text") for b in pruefung.get("befunde") or []
                              if b.get("stufe") == review_pruefung.FEHLER]
        if zeile is not None and eintrag["befund"] == review_pruefung.FEHLER \
                and eintrag.get("entscheidung") in review.FREIGABEN \
                and not zeile.get("befund_ueberstimmt"):
            offen += 1
    return offen


def _zustand_json(zustand: dict, db_pfad: str = "") -> dict:
    eintraege = _eintraege(zustand)
    geprueft, gesamt = _zaehler(eintraege)
    pool = _live_pool(zustand)
    pool["mit_befund"] = _markiere_befunde(zustand, eintraege, db_pfad)
    return {"lauf": zustand.get("lauf") or "",
            "modus": zustand.get("modus") or "hybrid",
            "status": zustand.get("status") or "",
            "pico": zustand.get("pico") or {},
            "eintraege": eintraege, "geprueft": geprueft, "gesamt": gesamt,
            "pool": pool}


# --------------------------------------------------------- Volltext-Zugriff
def _db(db_pfad: str):
    if not db_pfad:
        return None
    try:
        from ..database import Database

        return Database(str(db_pfad))
    except Exception:
        return None


def _text_lesen(db, text_id: str) -> str:
    """Volltext zu einer Kennung lesen - auch wenn die Kennung die Quelle ist.

    `save_source_text` vergibt als Zeilen-ID den Hash des Textes; die Quelle
    (etwa `pruefstand:PMC1`) steht in `source_id`. Beide Wege werden geprueft.
    """
    if db is None or not text_id:
        return ""
    try:
        text = db.read_source_text(str(text_id)) or ""
    except Exception:
        text = ""
    if text:
        return text
    try:
        zeile = db.get_source_text_for_source(str(text_id)) or {}
    except Exception:
        zeile = {}
    if zeile.get("id"):
        try:
            return db.read_source_text(str(zeile["id"])) or ""
        except Exception:
            return ""
    return ""


def _volltext(db_pfad: str, kandidaten: List[str]) -> Tuple[str, str]:
    """(text_id, text) aus dem Volltext-Cache; ('', '') ohne Treffer."""
    db = _db(db_pfad)
    if db is None:
        return "", ""
    for text_id in kandidaten:
        if not text_id:
            continue
        text = _text_lesen(db, str(text_id))
        if text:
            return str(text_id), text
    return "", ""


def _kandidaten_ids(eintrag: dict, zeile: Optional[dict]) -> List[str]:
    aus: List[str] = []
    for wert in ((zeile or {}).get("text_id"), eintrag.get("text_id"),
                 (zeile or {}).get("source_text_id"),
                 "review-pmc:%s" % eintrag.get("pmcid"),
                 (zeile or {}).get("source_id"), eintrag.get("pmcid")):
        if wert and str(wert) not in aus:
            aus.append(str(wert))
    return aus


def _zeilen_label(quote: str) -> str:
    """Der Zeilenname einer Tabellenzeile (erste Zelle, sonst Anfang)."""
    roh = (quote or "").strip()
    if roh.startswith("|"):
        zellen = [z.strip() for z in roh.strip("|").split("|")]
        for zelle in zellen:
            if zelle and not re.fullmatch(r"[\d\s.,()%<>-]+", zelle):
                return zelle[:80]
    return roh[:80]


MAX_KANDIDATEN = 40

# Eine Ereigniszelle mit gedrucktem Prozentwert: `6 (10.0)`, `4 (12.90%)`.
_PROZENT_ZELLE = re.compile(
    r"^(\d{1,3})\s*\(\s*(\d{1,3}(?:[.,]\d{1,2})?)\s*%\s*\)$")


def prozent_rueckrechnung(zeile: str) -> Optional[dict]:
    """Armzahlen aus gedruckten `E (p%)`-Zellen zurueckrechnen.

    Regel: `n = round(E / (p / 100))`, Rueckprobe
    `abs(E / n * 100 - p) <= 0.05`. Ohne zwei solche Zellen, ohne eindeutige
    Zahl oder ohne Rueckprobe gibt es **keinen** Vorschlag - der Mensch
    bekommt nur, was aus gedruckten Werten folgt.
    """
    if not (zeile or "").strip():
        return None
    zellen = [z.strip() for z in zeile.strip().strip("|").split("|")]
    treffer = []
    for zelle in zellen:
        m = _PROZENT_ZELLE.match(zelle)
        if not m:
            continue
        e = int(m.group(1))
        p = float(m.group(2).replace(",", "."))
        if e <= 0 or p <= 0 or p > 100:
            return None
        n = int(round(e / (p / 100.0)))
        if n < e or abs(e / n * 100.0 - p) > 0.05:
            return None
        treffer.append((e, n, p))
    if len(treffer) != 2:
        return None
    (e1, n1, p1), (e2, n2, p2) = treffer
    return {
        "e1": e1, "n1": n1, "e2": e2, "n2": n2,
        "quote": zeile.strip(),
        "herleitung": (
            "n = round(E / p%%): %d / %.2f%% = %d (Rueckprobe %.2f%%), "
            "%d / %.2f%% = %d (Rueckprobe %.2f%%); Spalte 1 als "
            "Interventionsarm angenommen - Armnamen im Text pruefen"
            % (e1, p1, n1, e1 / n1 * 100.0, e2, p2, n2, e2 / n2 * 100.0)),
    }


def _zahl_span(text: str, von: int, bis: int, wert) -> List[int]:
    """Span einer gedruckten Zahl innerhalb `[von, bis)`, sonst leer.

    Nur bei genau einer eigenstaendigen Fundstelle: eine Zahl, die auch in
    einem Prozentwert oder einer anderen Zelle steht, wird nicht geraten.
    """
    if not text or von < 0 or bis <= von or wert in (None, ""):
        return [-1, -1]
    try:
        zahl = str(int(wert))
    except (TypeError, ValueError):
        return [-1, -1]
    fenster = text[max(0, von):min(len(text), bis)]
    funde = []
    i = -1
    while True:
        i = fenster.find(zahl, i + 1)
        if i < 0:
            break
        links = fenster[i - 1] if i > 0 else ""
        rechts = (fenster[i + len(zahl)]
                  if i + len(zahl) < len(fenster) else "")
        if not links.isdigit() and not rechts.isdigit():
            funde.append(i)
    if len(funde) != 1:
        return [-1, -1]
    pos = max(0, von) + funde[0]
    return [pos, pos + len(zahl)]


def _vorschlag_stellen(text: str,
                       vorschlag: Optional[dict]) -> Dict[str, List[int]]:
    """Wo die vier Zahlen eines Vorschlags im Volltext stehen.

    Gesucht wird im Belegfenster des Vorschlags (Span der Zeile, sonst ueber
    das Zitat gefunden). Eine gerechnete Zahl (Prozent-Rueckrechnung) steht
    dort nicht und bleibt ohne Stelle - lieber kein Sprung als ein falscher.
    """
    leer = {name: [-1, -1] for name in ("e1", "n1", "e2", "n2")}
    if not text or not vorschlag:
        return leer
    von = int(vorschlag.get("start") or -1)
    bis = int(vorschlag.get("ende") or -1)
    zitat = str(vorschlag.get("quote") or "")
    if (von < 0 or bis <= von or bis > len(text)
            or text[von:bis].strip() != zitat.strip()):
        if not zitat:
            return leer
        from .extraction import locate_quote

        span = locate_quote(text, zitat)
        if span is None:
            return leer
        von, bis = int(span.start), int(span.end)
    return {name: _zahl_span(text, von, bis, vorschlag.get(name))
            for name in leer}


def _kandidaten(text: str, pico: dict, haupt: Optional[dict],
                haupt_start: int = -1) -> List[dict]:
    """Alle Tabellenzeilen mit zwei Ereigniszellen - auch fremde Endpunkte.

    Der Auditor liest nur Zeilen zum Review-Outcome. Hier ist die Frage eine
    andere: *wofür* stehen die uebrigen Zahlen im Text? Darum wird jede Zeile
    unter einer Armkopfzeile mit genau zwei Zahlen aufgenommen und nach ihrer
    Rolle benannt: Hauptpool, Zeitfenster-Abweichung, Sekundaeroutcome.
    Ohne Armkopf oder ohne eindeutige Armzuordnung bleibt die Zeile weg.
    """
    if not (text or "").strip():
        return []
    try:
        from .literature import pico_begriffe
        from .reviewer import (_arm_ordnung, _stunden, _zell_zahl, _zeilen_offsets,
                                _zellen)
        from .reading import outcome_muster
    except Exception:
        return []
    begriffe = pico_begriffe(pico or {})
    # Kernwoerter ("delirium", "POD") statt aller Outcome-Woerter: sonst
    # wird jede Zeile mit "surgery" oder "Postoperative" Outcome-Kandidat.
    muster = review_ursache.kern_muster(pico) or outcome_muster(begriffe.get("outcome") or [])
    ziel = _stunden(str((pico or {}).get("outcome") or ""))
    haupt_vier = None
    if haupt:
        werte = [haupt.get(k) for k in ("events", "n_treatment",
                                         "events_control", "n_control")]
        if all(w not in (None, "") for w in werte):
            haupt_vier = tuple(int(w) for w in werte)
    aus: List[dict] = []
    gesehen = set()
    gesehen_vorschlag = set()
    kopf_zellen: List[str] = []
    kopf_quote = ""
    kopf_start = -1
    kopf_index = -99
    for i, (zeile, offset) in enumerate(_zeilen_offsets(text or "")):
        zellen = _zellen(zeile)
        if len(zellen) >= 3 and sum(
                1 for z in zellen if re.search(r"[nN]\s*=\s*\d{1,4}", z)) >= 2:
            kopf_zellen, kopf_quote = zellen, zeile.strip()
            kopf_start, kopf_index = offset, i
            continue
        if not kopf_zellen or i - kopf_index > 40:
            # Ohne Armkopf bleibt eine Zeile mit zwei gedruckten `E (p%)`
            # ein Vorschlag: die Armzahl ist rueckrechenbar, die
            # Armzuordnung muss der Mensch pruefen.
            vorschlag = prozent_rueckrechnung(zeile)
            if vorschlag is not None and offset not in gesehen_vorschlag:
                gesehen_vorschlag.add(offset)
                vorschlag.update({
                    "label": _zeilen_label(zeile),
                    "start": offset, "ende": offset + len(zeile.rstrip()),
                    "kopf": "", "kopf_start": -1, "fenster": _stunden(zeile),
                    "fenster_text": ("%d h" % _stunden(zeile)
                                     if _stunden(zeile) else ""),
                    "rolle": "Vorschlag (Prüfung nötig)", "vorschlag": True})
                aus.append(vorschlag)
            continue
        paare = [(z, _zell_zahl(z)) for z in zellen]
        paare = [(z, w) for z, w in paare if w is not None]
        if len(paare) != 2:
            continue
        ordnung = dict(_arm_ordnung(kopf_zellen, text, begriffe))
        # Legende in Klammerform (`placebo (Group C)`) kennt der Reviewer
        # nicht; die Pruefung loest sie nur bei einheitlichem Befund auf.
        for zelle in kopf_zellen:
            if not ordnung.get(zelle) and re.search(r"[nN]\s*=\s*\d", zelle):
                ordnung[zelle] = review_pruefung._rolle_aus_klammer(
                    review_pruefung._armname(zelle), text, pico or {})
        arme = []
        for zelle in kopf_zellen:
            treffer = re.search(r"[nN]\s*=\s*(\d{1,4})", zelle)
            if treffer:
                arme.append((ordnung.get(zelle, ""), int(treffer.group(1))))
        if len(arme) != 2 or sorted(a for a, _ in arme) != ["i", "k"]:
            continue
        e_i = e_k = n_i = n_k = None
        for (_zelle, (wert, _pct)), (marke, n) in zip(paare, arme):
            if marke == "i":
                e_i, n_i = int(wert), n
            else:
                e_k, n_k = int(wert), n
        if None in (e_i, e_k, n_i, n_k) or e_i > n_i or e_k > n_k:
            continue
        if offset in gesehen:
            continue
        gesehen.add(offset)
        vier = (e_i, n_i, e_k, n_k)
        fenster = _stunden(zeile)
        label = _zeilen_label(zeile)
        passt_outcome = bool(muster and muster.search(zeile))
        # Hauptzeile ist die Zeile am gespeicherten Span - nicht jede Zeile mit
        # denselben Zahlen (eine andere Zeile kann zufaellig gleich aussehen).
        ist_haupt = (int(haupt_start) >= 0 and offset == int(haupt_start)) or \
                    (int(haupt_start) < 0 and haupt_vier is not None
                     and vier == haupt_vier)
        if ist_haupt:
            rolle = "Hauptpool"
        elif passt_outcome and ziel is not None and fenster is not None \
                and int(fenster) != int(ziel):
            rolle = "Zeitfenster-Abweichung"
        elif review_pruefung._NICHT_EREIGNIS.search(label):
            rolle = "Nicht-Ereignis"
        elif passt_outcome and not haupt:
            # Ohne Hauptzeile ist eine Zeile, die das Review-Outcome nennt,
            # der erste Kandidat - nicht ein Sekundaeroutcome.
            rolle = "Outcome-Kandidat"
        else:
            rolle = "Sekundäroutcome"
        aus.append({"label": label, "e1": e_i, "n1": n_i, "e2": e_k,
                    "n2": n_k, "quote": zeile.strip(), "start": offset,
                    "ende": offset + len(zeile.rstrip()),
                    "kopf": kopf_quote, "kopf_start": kopf_start,
                    "fenster": fenster,
                    "fenster_text": ("%d h" % fenster) if fenster else "",
                    "rolle": rolle})
        if len(aus) >= MAX_KANDIDATEN:
            break
    # Laerm begrenzen: mit bekannter Hauptzeile zaehlt nur deren Tabelle
    # (plus Zeilen, die das Review-Outcome nennen). Ohne Hauptzeile bleibt
    # die Liste der ganzen Studie - dort ist jede Zeile eine Information.
    haupt_kopf = (haupt or {}).get("kopf_start")
    if haupt_kopf is not None:
        aus = [k for k in aus
               if k["kopf_start"] == int(haupt_kopf)
               or k["rolle"] not in ("Sekundäroutcome", "Nicht-Ereignis")]
    rang = {"Hauptpool": 0, "Outcome-Kandidat": 1, "Zeitfenster-Abweichung": 2,
            "Sekundäroutcome": 3, "Nicht-Ereignis": 4}
    aus.sort(key=lambda k: rang.get(k["rolle"], 3))
    return aus


def _zeilen_start(text: str, start: int, ende: int) -> int:
    """Zeilenanfang der Zeile, in der `start` liegt (fuer den Kopf-Span)."""
    if start < 0 or not text:
        return -1
    anfang = text.rfind("\n", 0, min(start, len(text))) + 1
    return anfang


def _fallzahl_im_kopf(text: str, kopf_start: int, kopf_zeile: str,
                      arm: str, wert) -> List[int]:
    """Span der gedruckten Fallzahl eines Arms in der Kopfzeile.

    Gesucht wird die Zelle mit dem Armnamen und darin die Ziffern der
    gelesenen Fallzahl. Ohne genau einen Armtreffer und genau eine
    Ziffernfolge gibt es keinen Span: lieber kein Sprung als ein falscher.
    """
    arm_wort = str(arm or "").strip()
    if not text or kopf_start < 0 or not kopf_zeile or not arm_wort:
        return [-1, -1]
    if wert in (None, ""):
        return [-1, -1]
    try:
        zahl = str(int(wert))
    except (TypeError, ValueError):
        return [-1, -1]
    zellen = [z for z in kopf_zeile.split("|") if arm_wort in z]
    if len(zellen) != 1:
        return [-1, -1]
    zelle = zellen[0]
    funde = []
    i = -1
    while True:
        i = zelle.find(zahl, i + 1)
        if i < 0:
            break
        links = zelle[i - 1] if i > 0 else ""
        rechts = zelle[i + len(zahl)] if i + len(zahl) < len(zelle) else ""
        if not links.isdigit() and not rechts.isdigit():
            funde.append(i)
    if len(funde) != 1:
        return [-1, -1]
    pos = kopf_start + kopf_zeile.index(zelle) + funde[0]
    return [pos, pos + len(zahl)]


def _n_muster(n: int) -> "re.Pattern":
    """Ganze Zahl n wie gedruckt: 1297, 1,297, 1 297 (auch schmales Leerzeichen)."""
    roh = str(int(n))
    varianten = [re.escape(roh)]
    if len(roh) > 3:
        kopf, rest = roh[:-3], roh[-3:]
        varianten += [re.escape(kopf) + r"[,\u2009\u202f ]" + re.escape(rest)]
    return re.compile(r"(?<![\d.,])(?:%s)(?![\d]|[.,]\d)" % "|".join(varianten))


_N_ETIKETT = re.compile(r"\b[nN]\s*[=:]\s*$|\b(?:sample|total|participants|"
                        r"students|respondents)\b[^.]{0,30}$", re.I)


def _n_beleg(text: str, n, anker: int = -1) -> dict:
    """Wo steht die Fallzahl einer r-Zeile im Volltext?

    Bevorzugt eine Stelle mit Etikett (`n = 300`, `N = 300`, `300 students`
    zaehlt nicht, nur davor stehende Woerter), dann die naechste zum Zitat.
    Rueckgabe: span (oder [-1, -1]), Anzahl Fundstellen, Kontext, Art.
    """
    leer = {"span": [-1, -1], "anzahl": 0, "kontext": "", "art": "kein Treffer"}
    try:
        zahl = int(n)
    except (TypeError, ValueError):
        return leer
    if not text or zahl <= 0:
        return leer
    treffer = list(_n_muster(zahl).finditer(text))
    if not treffer:
        return leer

    def etikett(m) -> bool:
        return bool(_N_ETIKETT.search(text[max(0, m.start() - 40):m.start()]))

    def rang(m):
        abstand = abs(m.start() - anker) if anker >= 0 else m.start()
        return (0 if etikett(m) else 1, abstand)

    beste = min(treffer, key=rang)
    a, b = beste.start(), beste.end()
    kontext = re.sub(r"\s+", " ", text[max(0, a - 60):min(len(text), b + 40)]).strip()
    return {"span": [a, b], "anzahl": len(treffer), "kontext": kontext,
            "art": "mit Etikett (n = ...)" if etikett(beste) else "ohne Etikett"}


def _r_muster(wert: str) -> Optional["re.Pattern"]:
    """Korrelationswert wie gedruckt: 0.531, .531, 0,531; Vorzeichen bindend."""
    roh = str(wert).strip().replace(",", ".").replace("\u2212", "-")
    m = re.fullmatch(r"(-?)0?\.(\d{1,4})", roh)
    if not m:
        return None
    minus, ziffern = m.group(1), m.group(2)
    vorzeichen = r"[-\u2212\u2013]\s*" if minus else r"(?<![-\u2212\u2013\d])(?<![-\u2212\u2013]\s)"
    return re.compile(vorzeichen + r"0?[.,\u00b7]" + ziffern + r"(?!\d)")


def _studie(zustand: dict, db_pfad: str, eintrag_id: str) -> dict:
    """Alles, was die Detailansicht braucht: Zeile, Volltext, Spans."""
    eintraege = _eintraege(zustand)
    eintrag = next((e for e in eintraege if e["id"] == eintrag_id), None)
    if eintrag is None:
        return {"fehler": "unbekannte Studie: %s" % eintrag_id}
    zeile = next((z for z in (zustand.get("zeilen") or [])
                  if str(z.get("row_id") or z.get("pmcid")) ==
                  str(eintrag.get("row_id") or eintrag.get("pmcid"))), None)
    text_id, text = _volltext(db_pfad, _kandidaten_ids(eintrag, zeile))
    spans = {"quote": [-1, -1], "kopf": [-1, -1],
             "n1": [-1, -1], "n2": [-1, -1], "n": [-1, -1]}
    n_beleg = None
    if zeile is not None and text:
        start = int(zeile.get("quote_start") or -1)
        ende = int(zeile.get("quote_end") or -1)
        zitat = str(zeile.get("quote") or "")
        if start < 0 or ende <= start or text[start:ende] != zitat:
            if zitat:
                from .extraction import locate_quote

                span = locate_quote(text, zitat)
                if span is not None:
                    start, ende = int(span.start), int(span.end)
        if start >= 0 and ende > start:
            spans["quote"] = [start, ende]
        kopf_start = int(zeile.get("kopf_start") or -1)
        if kopf_start >= 0:
            kopf_text = str(zeile.get("kopf") or "")
            spans["kopf"] = [kopf_start, kopf_start + len(kopf_text)]
            spans["n1"] = _fallzahl_im_kopf(text, kopf_start, kopf_text,
                                            str(zeile.get("arm_i") or ""),
                                            zeile.get("n_treatment"))
            spans["n2"] = _fallzahl_im_kopf(text, kopf_start, kopf_text,
                                            str(zeile.get("arm_k") or ""),
                                            zeile.get("n_control"))
        if str(zeile.get("effect_type") or "").lower() == "r":
            # Korrelationspfad: Fundstelle der Fallzahl n im Volltext.
            n_beleg = _n_beleg(text, zeile.get("n"), spans["quote"][0])
            spans["n"] = list(n_beleg["span"])
    ausschnitt = ""
    if zeile is not None:
        ausschnitt = ausschnitt_html(str(zeile.get("ausschnitt") or ""),
                                     str(zeile.get("quote") or ""))
    pico = zustand.get("pico") or {}
    kandidaten = _kandidaten(text, pico, zeile, spans["quote"][0])
    marken = []
    if spans["quote"][0] >= 0:
        marken.append({"start": spans["quote"][0], "ende": spans["quote"][1],
                       "klasse": "quote"})
    if spans["kopf"][0] >= 0:
        marken.append({"start": spans["kopf"][0], "ende": spans["kopf"][1],
                       "klasse": "kopf"})
    # Die Fallzahl steht im Tabellenkopf ("Group E N=130"), nicht in der
    # Wertzeile. Ein eigener Span macht den Sprung von n1/n2 ehrlich.
    for name in ("n1", "n2", "n"):
        if spans[name][0] >= 0:
            marken.append({"start": spans[name][0], "ende": spans[name][1],
                           "klasse": "fallzahl", "id": "ziel-" + name})
    for k in kandidaten:
        marken.append({"start": k["start"], "ende": k["ende"],
                       "klasse": "kandidat"})
    haupt_ok = bool(zeile) and str((zeile or {}).get("verifikation") or "").startswith("ok")
    zeilen_liste: List[dict] = []
    if zeile is not None:
        zeilen_liste.append({
            "label": _zeilen_label(str(zeile.get("quote") or "")) or "Hauptzeile",
            "e1": zeile.get("events"), "n1": zeile.get("n_treatment"),
            "e2": zeile.get("events_control"), "n2": zeile.get("n_control"),
            "effect_type": zeile.get("effect_type") or "",
            "r": zeile.get("effect"), "n": zeile.get("n"),
            "quote": zeile.get("quote") or "",
            "start": spans["quote"][0], "ende": spans["quote"][1],
            "fenster_text": "",
            "rolle": "Hauptpool" if haupt_ok else "Ohne Span",
            "ist_haupt": True})
    for k in kandidaten:
        if zeile is not None and k["start"] == spans["quote"][0]:
            continue                       # die Hauptzeile steht schon oben
        zeilen_liste.append(dict(k, ist_haupt=False))
    # Der Vorschlag kommt aus dem Zustand (Lauf) oder aus der Lesung (Text).
    vorschlag = None
    for absatz in zustand.get("abstinenz") or []:
        if str(absatz.get("source_id") or "") == str(eintrag.get("pmcid") or ""):
            vorschlag = absatz.get("vorschlag") or None
    if vorschlag is None:
        vorschlag = next((k for k in kandidaten if k.get("vorschlag")), None)
    ursache = None
    if zeile is None and text:
        ursache = _ursache(db_pfad, text_id, eintrag.get("pmcid"), pico)
        if vorschlag is None and ursache.get("kandidat"):
            k = ursache["kandidat"]
            vorschlag = dict(k, art="kandidat", vorschlag=True,
                             herleitung="Tabellenzeile '%s' unter dem Armkopf `%s`"
                             % (k.get("label"), (k.get("kopf") or "")[:120]))
    modell = _modell(db_pfad, text_id, eintrag.get("pmcid"), pico, ursache) \
        if text else {}
    # Jede gedruckte Zahl des Vorschlags bekommt ihre eigene Stelle: der
    # Mensch springt von der Zahl zum Beleg, statt ihn zu suchen.
    if vorschlag is not None:
        vorschlag = dict(vorschlag,
                         stellen=_vorschlag_stellen(text, vorschlag))
    if modell and modell.get("vorschlag"):
        modell = dict(modell, vorschlag=dict(
            modell["vorschlag"],
            stellen=_vorschlag_stellen(text, modell["vorschlag"])))
    # Zahlenmarken nur dort, wo die Zitatmarke sie nicht schon deckt: eine
    # Marke pro Stelle, sonst faerbt die Zeile die Zahl mit ein.
    belegt = [(int(m["start"]), int(m.get("ende") or 0)) for m in marken
              if str(m.get("klasse")) in ("quote", "kopf", "fallzahl")]
    for vorschlag_daten in (vorschlag, (modell or {}).get("vorschlag")):
        if not isinstance(vorschlag_daten, dict):
            continue
        for name, (a, b) in sorted((vorschlag_daten.get("stellen") or {}).items()):
            if a < 0 or b <= a:
                continue
            if any(s < b and e > a for s, e in belegt):
                continue
            marken.append({"start": a, "ende": b, "klasse": "wert",
                           "id": "ziel-w-" + name})
            belegt.append((a, b))
    lese_html = review_markdown.zu_html(text, marken) if text else ""
    pruefung = None
    if zeile is not None and text:
        pruefung = _pruefe(db_pfad, text_id, spans["quote"][0],
                           _zeilen_werte(zeile), pico,
                           str(zeile.get("quote") or ""), text)
    vorschlag_pruefung = None
    if vorschlag is not None and text:
        vorschlag_pruefung = _pruefe(db_pfad, text_id, vorschlag.get("start"),
                                     vorschlag, pico,
                                     str(vorschlag.get("quote") or ""), text)
    return {"eintrag": eintrag, "zeile": zeile, "text": text,
            "pruefung": pruefung, "vorschlag_pruefung": vorschlag_pruefung,
            "ursache": ursache, "modell": modell or None,
            "quelle": (QUELLE_NAMEN.get(_quelle_art(zeile, zustand), "")
                       if zeile is not None else ""),
            "text_id": text_id, "spans": spans, "snippet_html": ausschnitt,
            "n_beleg": n_beleg,
            "vorschlag": vorschlag,
            "kandidaten": kandidaten, "zeilen_liste": zeilen_liste,
            "lese_html": lese_html,
            "vergleich_gate": (zeile or {}).get("vergleich_gate") or "",
            "vergleich_grund": (zeile or {}).get("vergleich_grund") or "",
            "verifikation": (zeile or {}).get("verifikation") or "",
            "abstinenz": ({"source_id": eintrag.get("pmcid"),
                           "pmcid": eintrag.get("pmcid"),
                           "titel": eintrag.get("titel") or "",
                           "grund": eintrag.get("grund") or "",
                           "text_id": eintrag.get("text_id") or ""}
                          if eintrag.get("art") != "zeile" else None)}


# ------------------------------------------------------- Server-Rendering
def _badge(entscheidung: str) -> str:
    klasse = {review.FREIGEGEBEN: "approved", review.BEARBEITET: "edited",
              review.ABGELEHNT: "rejected"}.get(entscheidung, "open")
    text = {review.FREIGEGEBEN: "Freigegeben", review.BEARBEITET: "Bearbeitet",
            review.ABGELEHNT: "Abgelehnt"}.get(entscheidung, "Offen")
    return '<span class="badge %s">%s</span>' % (klasse, text)


def _liste_html(eintraege: List[dict], aktiv: str = "") -> str:
    if not eintraege:
        return '<li><span class="empty">Kein Eintrag für diesen Filter.</span></li>'
    teile = []
    for e in eintraege:
        klasse = "active" if e["id"] == aktiv else ""
        if e.get("art") == "zeile":
            badge = _badge(e.get("entscheidung") or "")
        else:
            badge = '<span class="badge stopped">Abstinenz / Nachprüfen</span>'
        teile.append(
            '<li data-id="%s" class="%s"><div class="row1">'
            '<span class="pmc">%s</span>%s</div>'
            '<div class="title">%s</div></li>'
            % (_esc(e["id"]), klasse, _esc(e.get("pmcid") or e["id"]), badge,
               _esc(e.get("titel") or e.get("grund") or "")))
    return "".join(teile)


def _karte_html(daten: dict) -> str:
    """Erste Karte serverseitig - damit die Seite ohne JavaScript lesbar ist."""
    zeile = daten.get("zeile") or {}
    if daten.get("abstinenz"):
        a = daten["abstinenz"]
        return ('<p class="empty">Für %s liegt keine Zeile vor: %s. Markieren '
                'Sie im Volltext die Wertzeile und tragen Sie die vier Zahlen '
                'ein, um die Zeile manuell freizugeben.</p>'
                % (_esc(a.get("pmcid")), _esc(a.get("grund") or "ohne Grund")))
    return (
        '<p><span class="badge %s">%s</span> '
        '<b>%s</b> · E1/n1 <span class="mono">%s/%s</span> · E2/n2 '
        '<span class="mono">%s/%s</span> · g <span class="mono">%s</span></p>'
        '<div class="snippet">%s</div>'
        % ({review.FREIGEGEBEN: "approved", review.BEARBEITET: "edited",
            review.ABGELEHNT: "rejected"}.get(zeile.get("entscheidung"), "open"),
           _esc(zeile.get("entscheidung") or "offen"),
           _esc(zeile.get("pmcid") or zeile.get("row_id")),
           _esc(zeile.get("events")), _esc(zeile.get("n_treatment")),
           _esc(zeile.get("events_control")), _esc(zeile.get("n_control")),
           _zahl(zeile.get("est")),
           daten.get("snippet_html") or "<em>kein Kontext-Ausschnitt</em>"))


def seite(zustand: dict, db_pfad: str = "") -> str:
    """Die Workbench als vollstaendiges HTML-Dokument (ohne CDN)."""
    zustand = zustand or {}
    kennzahlen = _zustand_json(zustand, db_pfad)
    pico = kennzahlen.get("pico") or {}
    erste = (kennzahlen.get("eintraege") or [None])[0]
    daten = _studie(zustand, db_pfad, erste["id"]) if erste else {}
    karte = _karte_html(daten) if daten and not daten.get("fehler") else ""
    state_json = json.dumps(kennzahlen, ensure_ascii=False).replace("</", "<\\/")
    return """<!doctype html><html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Review · %(lauf)s</title><style>%(css)s</style></head><body>
<header class="top">
  <div class="brand"><h1>%(lauf)s</h1>
    <span class="badge" id="status-badge">%(status)s</span>
    <span class="badge">%(modus)s</span></div>
  <details class="pico"><summary>PICO</summary><div class="pico-grid">
    <div><span>Population</span>%(pop)s</div>
    <div><span>Intervention</span>%(int)s</div>
    <div><span>Comparison</span>%(comp)s</div>
    <div><span>Outcome</span>%(out)s</div>
  </div></details>
  <div class="top-right">
    <a class="btn" href="/copilot">Mit Chat prüfen</a>
    <div class="progress"><div class="bar"><i id="progress-bar"></i></div>
      <span class="txt" id="progress-text">%(geprueft)d von %(gesamt)d geprüft</span></div>
    <div class="pool" id="pool-chips">%(pool)s</div>
    <button class="btn" id="btn-vorschau" type="button">Vorschau Metaanalyse</button>
    <button class="btn" id="btn-lern" type="button"
      title="Welche Extraktionsstufe liefert falsche Zahlen - und was daran zu ändern ist">Lernsignale</button>
    <button class="btn" id="btn-upload" type="button">+ Studien hochladen</button>
    <form method="post" action="/freigeben" id="form-final">
      <button class="btn primary" type="submit">Finalisieren, R-Check &amp;
      Bericht erstellen</button></form>
  </div>
</header>
<main class="split">
  <aside class="sidebar">
    <div class="liste-kopf">
      <button class="btn small" id="btn-liste" type="button"
        title="Studienliste ein-/ausklappen (L)">«</button>
      <span class="liste-titel">Studien</span>
    </div>
    <input type="text" id="search" placeholder="Suche: PMCID oder Titel">
    <div class="tabs">
      <button class="tab active" data-filter="alle">Alle</button>
      <button class="tab" data-filter="offen">Offen</button>
      <button class="tab" data-filter="vorschlag">Vorschlag</button>
      <button class="tab" data-filter="zahlen"
        title="Abstinenzen, bei denen die Tabelle passende Zahlen druckt">Zahlen da</button>
      <button class="tab" data-filter="abstinenz">Abstinenz</button>
      <button class="tab" data-filter="freigegeben">Freigegeben</button>
      <button class="tab" data-filter="abgelehnt">Abgelehnt</button>
      <button class="tab" data-filter="befund"
        title="Zeilen und Vorschläge mit Fehlerbefund der Plausibilitätsprüfung">⚠ Befund</button>
    </div>
    <ul class="list" id="list">%(liste)s</ul>
  </aside>
  <section class="work">
    <div class="card" id="card"><h2>Extraktion &amp; Doppellektüre</h2>%(karte)s</div>
    <div class="card reader">
      <div class="reader-head">
        <h2 style="margin:0">Volltext</h2>
        <input class="grow" type="text" id="search-text" placeholder="Im Volltext suchen">
        <button class="btn small" id="btn-gross" type="button"
          title="Extraktionskarte ausblenden, Volltext groß zeigen">Volltext groß ⤢</button>
        <button class="btn small" id="hit-prev" title="Vorheriger Treffer">◀</button>
        <button class="btn small" id="hit-next" title="Nächster Treffer">▶</button>
        <span class="hint" id="hit-info">0 von 0</span>
        <span class="tabs" style="gap:.2rem">
          <button class="tab active" id="ansicht-md" type="button"
            title="Formatierte Leseansicht aus Markdown">Leseansicht</button>
          <button class="tab" id="ansicht-raw" type="button"
            title="Rohtext mit exakten Zeichen-Offsets">Rohtext</button></span>
        <button class="btn small" id="take-quote"
          title="Markierte Textstelle als Beleg übernehmen">Beleg übernehmen</button>
        <button class="btn small" id="btn-manuell" disabled
          title="Zeile für eine Abstinenz-Studie manuell anlegen">Zeile manuell</button>
      </div>
      <pre class="text" id="reader"><span class="line empty">
        Volltext wird geladen …</span></pre>
      <div class="selection" id="selection"></div>
      <div class="selection" id="reader-hinweis">Leseansicht · Anker und Prüfung laufen auf dem Rohtext</div>
    </div>
  </section>
</main>

<div class="modal" id="upload-modal" role="dialog" aria-label="Studien hochladen">
  <div class="box schmal">
    <div class="kopf"><h2>Studien hochladen</h2>
      <button class="btn small" data-zu="upload-modal" type="button">Schließen</button></div>
    <div class="rumpf">
      <div class="drop" id="drop">
        Dateien hier hineinziehen oder klicken<br>
        <span class="hint">.pdf · .md · .xml (JATS) · .txt — Textlayer nötig, kein Scan</span>
      </div>
      <input type="file" id="datei" multiple accept=".pdf,.md,.markdown,.xml,.txt,.jats" hidden>
      <ul class="upload-liste" id="upload-liste"></ul>
    </div>
    <div class="fuss">
      <span class="hint">Die Datei wird im Lauf gespeichert, als Volltext registriert und
        deterministisch gelesen. Die Doppellektüre mit Modell läuft nur im Hybrid-Lauf.</span>
    </div>
  </div>
</div>

<div class="modal" id="lern-modal" role="dialog" aria-label="Lernsignale">
  <div class="box">
    <div class="kopf"><h2>Lernsignale: was die Prüfung über die Extraktion sagt</h2>
      <button class="btn small" data-zu="lern-modal" type="button">Schließen</button></div>
    <div class="rumpf"><div class="vorschau lern" id="lern-inhalt"></div></div>
    <div class="fuss">
      <a class="btn small" href="/api/lernsignale" download="lernsignale.json">JSON herunterladen</a>
      <span class="hint">Nur Zählung der Zeilen dieses Laufs; jede Zahl ist über die Liste nachprüfbar.</span>
    </div>
  </div>
</div>

<div class="modal" id="vorschau-modal" role="dialog" aria-label="Vorschau Metaanalyse">
  <div class="box">
    <div class="kopf"><h2>Vorschau Metaanalyse</h2>
      <span class="hint" id="vorschau-status"></span>
      <button class="btn small" data-zu="vorschau-modal" type="button">Schließen</button></div>
    <div class="rumpf"><div class="vorschau" id="vorschau-inhalt"></div></div>
    <div class="fuss">
      <a class="btn small" id="vorschau-md" href="/api/vorschau.md" download>Markdown herunterladen</a>
      <a class="btn small" id="vorschau-html" href="/api/vorschau.html" download>HTML herunterladen</a>
      <span class="hint">Die Vorschau sperrt den Review nicht und schreibt keinen Bericht.</span>
    </div>
  </div>
</div>
<script>window.__STATE__ = %(state)s;</script>
<script>%(js)s</script>
</body></html>
""" % {"lauf": _esc(kennzahlen.get("lauf") or "Review"),
       "css": CSS, "js": JS, "state": state_json,
       "status": _esc(kennzahlen.get("status")),
       "modus": _esc(kennzahlen.get("modus")),
       "pop": _esc(pico.get("population")),
       "int": _esc(pico.get("intervention")),
       "comp": _esc(pico.get("comparison")),
       "out": _esc(pico.get("outcome")),
       "geprueft": kennzahlen.get("geprueft") or 0,
       "gesamt": kennzahlen.get("gesamt") or 0,
       "pool": _pool_html(kennzahlen.get("pool") or {}),
       "liste": _liste_html(kennzahlen.get("eintraege") or [],
                            erste["id"] if erste else ""),
       "karte": karte}


def _pool_html(pool: dict) -> str:
    if not pool.get("k"):
        return '<span class="chip">Pool: keine freigegebene Zeile</span>'
    return ('<span class="chip">k <b>%s</b></span>'
            '<span class="chip">g <b>%s</b></span>'
            '<span class="chip">OR <b>%s</b></span>'
            '<span class="chip">95 %%-KI <b>%s–%s</b></span>'
            '<span class="chip">I² <b>%s %%</b></span>'
            % (pool.get("k"), _zahl(pool.get("g")), _zahl(pool.get("or"), 2),
               _zahl(pool.get("ci_low"), 2), _zahl(pool.get("ci_high"), 2),
               _zahl(pool.get("i2"), 1)))


def _meldung_seite(titel: str, inhalt: str) -> str:
    return ("<!doctype html><html lang=\"de\"><head><meta charset=\"utf-8\">"
            "<title>%s</title><style>%s</style></head><body><h1>%s</h1>"
            "%s</body></html>" % (_esc(titel), CSS, _esc(titel), inhalt))


# ---------------------------------------------------------------- Abschluss
# Feste Namen: die Download-Knoepfe holen nur diese drei Dateien. Ein Pfad
# aus der Adresse wird nie an das Dateisystem weitergereicht.
MANUSKRIPT_DATEI = "metaanalyse_volltext.md"
ABSCHLUSS_DATEIEN = (MANUSKRIPT_DATEI, "metaanalyse_volltext.html",
                     "analyse.json")


def _r_abgleich(berichte: Path, analyse: dict) -> dict:
    """Gegenrechnung in R `metafor` ueber den bestehenden Pfad des Repos.

    Dieselben yi/vi, die der Harness gepoolt hat. Fehlt R oder `metafor`,
    bleibt die Abweichung `None` und der Hinweis nennt den Grund - nie 0.
    """
    if len(analyse.get("usable") or []) < 2:
        return {"max_abweichung": None,
                "hinweis": "weniger als zwei poolbare Zeilen"}
    try:
        from .orchestrator import rechnung_in_r
    except Exception as exc:
        return {"max_abweichung": None,
                "hinweis": "R-Pfad des Repos nicht verfuegbar (%r)" % (exc,)}
    try:
        return rechnung_in_r(Path(berichte), analyse)
    except Exception as exc:
        return {"max_abweichung": None, "hinweis": "R-Aufruf: %r" % (exc,)}


def _standard_abschluss(verzeichnis, db_pfad: str = "",
                        mit_r: bool = True) -> dict:
    """Abschluss ohne externen Callback: die freigegebenen Zeilen zaehlen.

    Kein Modellaufruf. `convert`/`pooling` rechnen den Pool aus
    `berichte/review.json`, R `metafor` prueft gegen (wenn vorhanden),
    `manuscript` schreibt Volltext und Audit-Tabelle. Alles landet in
    `berichte/`; die Rueckgabe traegt die Kennzahlen fuer die Abschlussseite.
    """
    from . import manuscript

    basis = Path(verzeichnis)
    berichte = basis / manuscript.BERICHTE
    berichte.mkdir(parents=True, exist_ok=True)
    zustand = review.lade_review(basis)
    if not (zustand.get("zeilen") or []):
        raise ValueError("kein Zwischenstand: berichte/%s fehlt oder ist leer"
                         % review.REVIEW_DATEI)
    analyse, lauf, pico = _vorschau_teile(zustand, basis, db_pfad)
    abgleich = (_r_abgleich(berichte, analyse) if mit_r else
                {"max_abweichung": None, "hinweis": "R nicht angefordert"})
    analyse_pfad = berichte / "analyse.json"
    analyse_pfad.write_text(json.dumps(analyse, ensure_ascii=False, indent=2)
                            + "\n", encoding="utf-8")
    text = manuscript.manuskript_text(analyse, lauf, abgleich, lauf["topic"],
                                      lauf["forschungsfrage"], pico)
    manuskript = berichte / manuscript.MANUSKRIPT
    manuskript.write_text(text, encoding="utf-8")
    audit = berichte / manuscript.AUDIT
    audit.write_text(manuscript.audit_text(analyse, lauf, abgleich),
                     encoding="utf-8")
    pool = analyse.get("pool_reml") or {}
    return {
        "ok": True,
        "verzeichnis": str(basis),
        "k": pool.get("k") if pool.get("k") is not None
        else len(analyse.get("usable") or []),
        "g": pool.get("pooled"),
        "ci_low": pool.get("hksj_low"),
        "ci_high": pool.get("hksj_high"),
        "i2": pool.get("i2"),
        "tau2": pool.get("tau2_reml"),
        "r_abweichung": abgleich.get("max_abweichung"),
        "r_hinweis": abgleich.get("hinweis") or "",
        "dateien": [str(analyse_pfad), str(manuskript), str(audit)],
    }


_ABSCHLUSS_CSS = """
.abschluss { max-width: 820px; }
.abschluss h1 { margin-bottom: 6px; }
.abschluss .lead { color: #9fb0c0; margin: 0 0 20px; }
.abschluss .kacheln { display: flex; flex-wrap: wrap; gap: 12px; margin: 18px 0 22px; }
.abschluss .kachel { background: #1b2027; border: 1px solid #2b333d;
  border-radius: 10px; padding: 12px 16px; min-width: 140px; }
.abschluss .kachel span { display: block; font-size: 11px; letter-spacing: .08em;
  text-transform: uppercase; color: #8a97a3; margin-bottom: 4px; }
.abschluss .kachel b { font-size: 21px; font-weight: 600; }
.abschluss .knoepfe { display: flex; flex-wrap: wrap; gap: 10px; margin: 20px 0; }
.abschluss a.btn { display: inline-block; text-decoration: none; padding: 8px 14px;
  border-radius: 8px; border: 1px solid #39434f; background: #232a33; color: #e6edf3; }
.abschluss a.btn.primary { background: #1f6feb; border-color: #1f6feb; color: #fff; }
.abschluss a.btn:hover { border-color: #6b7a8c; }
.abschluss .r-zeile { color: #9fb0c0; font-size: 13px; margin: 0 0 6px; }
.abschluss .dateien { color: #7d8b99; font-size: 12px; font-family: ui-monospace, monospace; }
"""


def _dateien_eingebettet(berichte: Path) -> str:
    """Download-Knoepfe mit dem Inhalt in der Seite, ohne Server nutzbar."""
    markdown = berichte / MANUSKRIPT_DATEI
    if not markdown.is_file():
        return ""
    text = markdown.read_text(encoding="utf-8")
    inhalte = [("Bericht als HTML", "metaanalyse_volltext.html", "text/html",
                review_markdown.text_zu_html(text)),
               ("Bericht als Markdown", MANUSKRIPT_DATEI, "text/markdown", text)]
    analyse = berichte / "analyse.json"
    if analyse.is_file():
        inhalte.append(("analyse.json", "analyse.json", "application/json",
                        analyse.read_text(encoding="utf-8")))
    return "".join(
        '<a class="btn%s" download="%s" href="data:%s;charset=utf-8;base64,%s">%s</a>' % (
            " primary" if i == 0 else "", _esc(name), art,
            base64.b64encode(inhalt.encode("utf-8")).decode("ascii"), _esc(titel))
        for i, (titel, name, art, inhalt) in enumerate(inhalte))


def _ergebnis_seite(ergebnis: Optional[dict], beendet_in: Optional[Path] = None) -> str:
    """Abschlussseite: Kennzahlen, Download-Knoepfe, Weg zurueck.

    Kein rohes JSON. Nach dem Standard-Abschluss laeuft der Server weiter.
    Endet er stattdessen mit dieser Seite, nennt `beendet_in` das
    Lauf-Verzeichnis: Zahlen und Dateien kommen dann von dort in die Seite.
    """
    if beendet_in is not None:
        berichte = Path(beendet_in) / "berichte"
        ergebnis = dict(_lies_json(berichte / "lauf_ergebnis.json"),
                        **{k: v for k, v in (ergebnis or {}).items() if v is not None})
        ergebnis.pop("dateien", None)
    if ergebnis is None:
        return _meldung_seite("Freigegeben",
                              "<p>Freigabe ohne Rueckgabe.</p>")
    d = dict(ergebnis)
    k = d.get("k") if d.get("k") is not None else d.get("gepoolt")
    g = d.get("g")
    if g is None and isinstance(d.get("pooled"), (int, float)):
        g = d.get("pooled")
    abw = d.get("r_abweichung")
    if abw is None:
        abw = d.get("max_abweichung_r")

    kacheln = []
    if k is not None:
        kacheln.append(("k (gepoolt)", _zahl(k, 0)))
    if g is not None:
        kacheln.append(("gepoolter Effekt g", _zahl(g, 3)))
    if d.get("ci_low") is not None and d.get("ci_high") is not None:
        kacheln.append(("95 %-KI (HKSJ)", "%s bis %s" % (
            _zahl(d.get("ci_low"), 3), _zahl(d.get("ci_high"), 3))))
    if d.get("i2") is not None:
        kacheln.append(("I²", _zahl(d.get("i2"), 1) + " %"))
    if d.get("tau2") is not None:
        kacheln.append(("τ² (REML)", _zahl(d.get("tau2"), 4)))
    if g is None and d.get("r") is not None:
        kacheln.insert(1, ("r (gepoolt)", _zahl(d.get("r"), 3)))
    if abw is not None:
        kacheln.append(("R-Abweichung", "%.1e" % float(abw)))
    kachel_html = "".join(
        '<div class="kachel"><span>%s</span><b>%s</b></div>' % (_esc(name), _esc(wert))
        for name, wert in kacheln) or '<div class="kachel"><span>Pool</span><b>-</b></div>'
    if abw is not None:
        r_text = ("R `metafor` Gegenrechnung: größte Abweichung %.1e "
                  "(Ziel < 1e-5)." % float(abw))
    else:
        r_text = ("R `metafor` Gegenrechnung: nicht gerechnet (%s)."
                  % (d.get("r_hinweis") or "-"))
    knoepfe = "".join(
        '<a class="btn%s" href="/abschluss/%s">%s</a>' % (
            " primary" if i == 0 else "", _esc(name), _esc(text))
        for i, (name, text) in enumerate((
            ("metaanalyse_volltext.md", "Bericht als Markdown"),
            ("metaanalyse_volltext.html", "Bericht als HTML"),
            ("analyse.json", "analyse.json"))))
    knoepfe += '<a class="btn" href="/">Zurück zur Übersicht</a>'
    weiter = "Der Server läuft weiter."
    if beendet_in is not None:
        knoepfe = "" if d.get("pool_dirty") else _dateien_eingebettet(berichte)
        weiter = ("Die Prüfung ist beendet, du kannst diese Seite schließen. "
                  "Alle Berichte stehen auch im Studio beim Projekt.")
    dateien = ""
    if d.get("dateien"):
        dateien = '<p class="dateien">%s</p>' % _esc(
            " · ".join(str(p) for p in d.get("dateien") or []))
    warnung = ""
    if d.get("pool_dirty"):
        warnung = ('<p class="r-zeile" style="color:#f2cc60">Pool bleibt gesperrt '
                   '(dirty), die Downloads sind gesperrt: %s</p>'
                   % _esc("; ".join(str(g) for g in d["pool_dirty"])))
    inhalt = (
        '<div class="abschluss"><h1>Abschluss: gepoolt und Bericht erstellt</h1>'
        + warnung +
        '<p class="lead">Die freigegebenen Zeilen sind gepoolt, das '
        'Literaturverzeichnis steht, der Volltext ist geschrieben. '
        '%s</p>'
        '<div class="kacheln">%s</div><p class="r-zeile">%s</p>'
        '<div class="knoepfe">%s</div>%s</div>'
        % (weiter, kachel_html, _esc(r_text), knoepfe, dateien))
    return _meldung_seite("Abschluss", "<style>%s</style>%s"
                          % (_ABSCHLUSS_CSS, inhalt))


def _fehler(text: str, zustand: dict) -> str:
    return _meldung_seite("Fehler", "<p>%s</p>" % html.escape(text))


# ------------------------------------------------------------------ Korrektur
def _pruefe_zitat(db_pfad: str, text_id: str, quote: str):
    """(start, ende, grund): neuer Span fuer ein geaendertes Zitat."""
    if not str(quote or "").strip():
        return None, None, "Zitat ist leer"
    if not db_pfad:
        return None, None, "kein Datenbankpfad gesetzt"
    try:
        from .extraction import locate_quote

        text = _text_lesen(_db(db_pfad), str(text_id or ""))
    except Exception as exc:  # Datenbank nicht lesbar: keine Korrektur
        return None, None, "Volltext nicht lesbar (%r)" % (exc,)
    if not text:
        return None, None, "Volltext nicht lesbar"
    span = locate_quote(text, quote)
    if span is None:
        return None, None, "Zitat steht nicht im Volltext"
    return int(span.start), int(span.end), ""


def _zahlen_pruefen(werte: Dict[str, object]) -> str:
    """Grund, warum die Zahlen nicht gelten - oder ''."""
    zahlen = {}
    for name in ("events", "events_control", "n_treatment", "n_control"):
        roh = werte.get(name)
        if roh is None or str(roh).strip() == "":
            continue
        try:
            zahlen[name] = int(str(roh).strip())
        except ValueError:
            return "'%s' ist keine ganze Zahl" % name
        if zahlen[name] < 0:
            return "'%s' ist negativ" % name
    if "events" in zahlen and "n_treatment" in zahlen \
            and zahlen["events"] > zahlen["n_treatment"]:
        return "Ereignisse (Intervention) groesser als Armzahl"
    if "events_control" in zahlen and "n_control" in zahlen \
            and zahlen["events_control"] > zahlen["n_control"]:
        return "Ereignisse (Kontrolle) groesser als Armzahl"
    return ""


def _wende_korrektur(zeile: dict, form: Dict[str, str], db_pfad: str) -> str:
    """Aendert eine Zeile an Ort und Stelle. Rueckgabe: Fehlergrund oder ''."""
    grund = _zahlen_pruefen(form)
    if grund:
        return grund
    geaendert = False
    for name in ("events", "events_control", "n_treatment", "n_control"):
        roh = form.get(name)
        if roh is None or str(roh).strip() == "":
            continue
        zeile[name] = int(str(roh).strip())
        geaendert = True
    roh_n = form.get("n")
    if (roh_n is not None and str(roh_n).strip() != ""
            and str(zeile.get("effect_type") or "").lower() == "r"):
        try:
            n_neu = int(str(roh_n).strip())
        except ValueError:
            return "'n' ist keine ganze Zahl"
        if n_neu <= 3:
            return "n muss groesser als 3 sein (Fisher-z)"
        if n_neu != zeile.get("n"):
            # Textbeleg: die Zahl muss als ganze Zahl im Volltext stehen.
            text = ""
            try:
                from ..database import Database

                if db_pfad:
                    text = Database(str(db_pfad)).read_source_text(
                        str(zeile.get("text_id") or "")) or ""
            except Exception:
                text = ""
            if not re.search(r"(?<!\d)(?<!\d[.,])%d(?!\d)(?![.,]\d)" % n_neu, text):
                return "n = %d steht nicht im Volltext - kein Beleg" % n_neu
            zeile["n"] = n_neu
            zeile["n_quelle"] = "hand"
            geaendert = True
    roh_r = form.get("r")
    r_neu = None
    if (roh_r is not None and str(roh_r).strip() != ""
            and str(zeile.get("effect_type") or "").lower() == "r"):
        try:
            r_neu = float(str(roh_r).strip().replace(",", "."))
        except ValueError:
            return "'r' ist keine Zahl"
        if not -1 < r_neu < 1:
            return "r muss zwischen -1 und 1 liegen"
        if zeile.get("effect") is not None and abs(r_neu - float(zeile["effect"])) < 1e-12:
            r_neu = None                     # unveraendert
    neues_zitat = form.get("quote")
    if neues_zitat is not None and str(neues_zitat) != str(zeile.get("quote") or ""):
        start, ende, fehler = _pruefe_zitat(db_pfad, zeile.get("text_id"),
                                            str(neues_zitat))
        if fehler:
            return fehler
        zeile["quote"] = str(neues_zitat)
        zeile["quote_start"] = start
        zeile["quote_end"] = ende
        zeile["verifikation"] = "ok"
        text = ""
        try:
            from ..database import Database

            if db_pfad:
                text = Database(str(db_pfad)).read_source_text(
                    str(zeile.get("text_id") or "")) or ""
        except Exception:
            text = ""
        if text:
            ausschnitt = review.kontext_ausschnitt(text, start, ende)
            zeile.update({"ausschnitt": ausschnitt["ausschnitt"],
                          "ausschnitt_start": ausschnitt["ausschnitt_start"],
                          "ausschnitt_ende": ausschnitt["ausschnitt_ende"]})
        geaendert = True
    if r_neu is not None:
        # Textbeleg: der neue Wert muss im (ggf. eben uebernommenen) Zitat
        # stehen, nicht nur irgendwo im Volltext - Wert und Stelle gehoeren
        # zusammen.
        muster = _r_muster(str(roh_r))
        zitat = str(zeile.get("quote") or "")
        if muster is None:
            return "r = %s: bitte als Dezimalzahl wie gedruckt eingeben (z. B. 0.531)" % roh_r
        if not muster.search(zitat):
            return ("r = %s steht nicht im Zitat - erst die Zeile im Volltext "
                    "markieren und 'Beleg übernehmen'" % roh_r)
        zeile.setdefault("effect_modell", zeile.get("effect"))
        zeile["effect"] = r_neu
        zeile["r_quelle"] = "hand"
        geaendert = True
    if geaendert and str(zeile.get("effect_type") or "").lower() == "r" \
            and (r_neu is not None or zeile.get("n_quelle") == "hand"):
        # Anzeige in review.json passend halten (Fisher-z); der Pool im Lauf
        # rechnet est/se ohnehin mit `standardize` neu.
        try:
            zeile["est"] = math.atanh(float(zeile["effect"]))
            zeile["se"] = 1.0 / math.sqrt(int(zeile["n"]) - 3)
        except (KeyError, TypeError, ValueError):
            pass
    if geaendert:
        zeile["korrigiert"] = True
    return ""


# ------------------------------------------------------------------ Vorschau
def _lies_json(pfad) -> dict:
    """JSON lesen; fehlende oder kaputte Datei ergibt {} (kein Absturz)."""
    try:
        datei = Path(pfad)
        if not datei.exists():
            return {}
        daten = json.loads(datei.read_text(encoding="utf-8"))
        return daten if isinstance(daten, dict) else {}
    except Exception:
        return {}


def _lauf_aus_datei(verzeichnis) -> dict:
    """`berichte/lauf.json` eines echten Laufs lesen, sonst `kandidaten.json`."""
    if not verzeichnis:
        return {}
    berichte = Path(verzeichnis) / "berichte"
    lauf = _lies_json(berichte / "lauf.json")
    if not lauf.get("kandidaten"):
        ersatz = _lies_json(berichte / "kandidaten.json")
        if isinstance(ersatz.get("kandidaten"), list):
            lauf = dict(lauf, kandidaten=ersatz["kandidaten"])
    return lauf


def _bibliografie(zustand: dict, lauf: dict, db_pfad: str) -> Dict[str, dict]:
    """Bibliografische Angaben je Studie - nur aus lokalen, belegten Quellen.

    Reihenfolge: Kandidatenliste des Laufs (Europe PMC), Tabellen der
    Lauf-DB (`meta_publications`, `sources`), dann `review.json`. Jede Quelle
    fuellt nur, was sie belegt; nichts wird ergaenzt oder geschaetzt.
    """
    aus: Dict[str, dict] = {}

    def setze(pmcid, name: str, wert) -> None:
        kennung = str(pmcid or "").split(":")[-1]
        text = wert if isinstance(wert, (int, float)) else " ".join(str(wert or "").split())
        if not kennung or text in ("", None):
            return
        ziel = aus.setdefault(kennung, {})
        if ziel.get(name) in (None, ""):
            ziel[name] = text

    for kandidat in lauf.get("kandidaten") or []:
        if not isinstance(kandidat, dict):
            continue
        for name in ("authors", "title", "journal", "year", "doi", "pmid"):
            setze(kandidat.get("pmcid"), name, kandidat.get(name))
    if db_pfad:
        pfad = Path(db_pfad)
        verbindung = None
        if pfad.exists():
            try:
                verbindung = sqlite3.connect("file:%s?mode=ro" % pfad.as_posix(),
                                             uri=True)
            except Exception:
                verbindung = None
        if verbindung is not None:
            try:
                for zeile in verbindung.execute(
                        "select source_id, title, year, journal, doi, pmid "
                        "from meta_publications"):
                    for name, wert in zip(("title", "year", "journal",
                                           "doi", "pmid"), zeile[1:]):
                        setze(zeile[0], name, wert)
                for zeile in verbindung.execute(
                        "select id, title, author, publication_date, doi "
                        "from sources"):
                    setze(zeile[0], "title", zeile[1])
                    setze(zeile[0], "authors", zeile[2])
                    jahr = str(zeile[3] or "")[:4]
                    if jahr.isdigit():
                        setze(zeile[0], "year", int(jahr))
                    setze(zeile[0], "doi", zeile[4])
            except Exception:
                pass
            finally:
                verbindung.close()
    for eintrag in _eintraege(zustand):
        pmcid = str(eintrag.get("pmcid") or "")
        titel = " ".join(str(eintrag.get("titel") or "").split())
        if titel and titel != pmcid:      # der PMCID ist kein Titel
            setze(pmcid, "title", titel)
        setze(pmcid, "year", eintrag.get("jahr"))
    return aus


def _suche_normalisiert(suche: dict) -> dict:
    """`review.json` speichert `q1_treffer`, das Manuskript `q1.treffer_gesamt`."""
    suche = dict(suche or {})
    for feld, alt in (("q1", "q1_treffer"), ("q2", "q2_treffer")):
        if not isinstance(suche.get(feld), dict):
            suche[feld] = {"query": suche.get(feld) or "",
                           "treffer_gesamt": suche.get(alt)}
    return suche


def _gewichte_prozent(rows: Sequence[dict], tau2) -> Dict[str, float]:
    """Random-Effects-Gewichte in Prozent, eine Nachkommastelle.

    w_i = 1 / (SE_i^2 + tau^2), danach w_i / sum(w) * 100. Gerundet wird mit
    dem groessten Rest, damit die gedruckte Summe genau 100,0 ergibt.
    """
    if tau2 is None or not rows:
        return {}
    roh: List[float] = []
    for zeile in rows:
        try:
            se = float(zeile.get("se") or 0.0)
        except (TypeError, ValueError):
            se = 0.0
        if se <= 0:
            return {}
        roh.append(1.0 / (se * se + float(tau2)))
    summe = sum(roh)
    if summe <= 0:
        return {}
    prozent = [wert / summe * 100.0 for wert in roh]
    zehntel = [int(math.floor(wert * 10.0)) for wert in prozent]
    offen = 1000 - sum(zehntel)
    reihenfolge = sorted(range(len(prozent)),
                         key=lambda i: -(prozent[i] * 10.0 - zehntel[i]))
    for i in reihenfolge[:max(0, offen)]:
        zehntel[i] += 1
    return {str(z.get("source_id")): t / 10.0
            for z, t in zip(rows, zehntel) if z.get("source_id")}


def _vorschau_analyse(zustand: dict, lauf: Optional[dict] = None) -> dict:
    """Analyse-Form fuer `manuscript` aus den freigegebenen Zeilen.

    Gerechnet wird mit denselben Funktionen wie im Lauf (`convert` und
    `pooling`); fehlt eine Zahl, faellt die Zeile aus `usable`, nicht auf 0.
    Die Zaehler der PRISMA-Stufen kommen aus `review.json` selbst.
    """
    lauf = lauf or {}
    frei = review.FREIGABEN
    usable: List[dict] = []
    g_zeilen: List[dict] = []
    lnor_zeilen: List[dict] = []
    for zeile in zustand.get("zeilen") or []:
        if str(zeile.get("entscheidung") or "") not in frei:
            continue
        werte = [zeile.get(k) for k in ("events", "n_treatment",
                                        "events_control", "n_control")]
        if any(wert in (None, "") for wert in werte):
            continue
        e1, n1, e2, n2 = [float(w) for w in werte]
        g = g_from_2x2(e1, n1, e2, n2)
        log_or, var, _note = log_or_from_2x2(e1, n1, e2, n2)
        if g.g is None or not g.se or log_or is None or not var:
            continue
        quelle = str(zeile.get("pmcid") or zeile.get("source_id")
                     or zeile.get("row_id") or "")
        # Dieselbe Schreibweise wie im echten Lauf (`pmc:PMC...`): sonst
        # zaehlt der Gatekeeper dieselbe Studie ein zweites Mal.
        if quelle and not quelle.startswith("pmc:"):
            quelle = "pmc:" + quelle
        usable.append({"label": quelle, "source_id": quelle,
                       "est": g.g, "se": g.se,
                       "events": int(e1), "n_treatment": int(n1),
                       "events_control": int(e2), "n_control": int(n2),
                       "outcome": zeile.get("outcome") or "",
                       "quote": zeile.get("quote") or "",
                       "quote_start": zeile.get("quote_start") or -1,
                       "freigabe": ("Mensch (korrigiert)"
                                    if zeile.get("entscheidung") == review.BEARBEITET
                                    else "Mensch"),
                       "entscheidung": zeile.get("entscheidung")})
        g_zeilen.append({"label": quelle, "source_id": quelle,
                         "est": g.g, "se": g.se})
        lnor_zeilen.append({"label": quelle, "source_id": quelle,
                            "est": log_or, "se": math.sqrt(var)})
    # Zaehler aus dem Zwischenstand: eine Studie ist eine Quelle, eine Zeile
    # ist eine poolbare 2x2-Tafel. Nichts davon wird geschaetzt.
    eintraege = _eintraege(zustand)
    studien = len(eintraege)
    mit_zeile = {str(z.get("pmcid") or z.get("source_id") or "")
                 for z in (zustand.get("zeilen") or []) if z}
    mit_zeile.discard("")
    gruende: Dict[str, int] = {}
    for eintrag in eintraege:
        if str(eintrag.get("pmcid") or "") in mit_zeile:
            continue
        grund = " ".join(str(eintrag.get("grund") or "").split())
        grund = grund or "ohne Grund im Zwischenstand"
        gruende[grund] = gruende.get(grund, 0) + 1
    analyse: Dict = {
        "usable": usable,
        "prisma": {
            "identifiziert": lauf.get("treffer_gesamt") or studien,
            "gescreent": lauf.get("exportiert") or studien,
            "ausgeschlossen_abstract": 0,
            "kein_volltext": 0,
            "volltext_geprueft": studien,
            "ohne_zahlen": max(0, studien - len(mit_zeile)),
            "geeignet": len(mit_zeile),
            "eingeschlossen": len(mit_zeile),
            "poolbar": len({str(z.get("source_id")) for z in usable}) or None,
            "gepoolt": len(usable),
            "excluded_reasons": gruende,
        },
        "validierung": {"status": "Vorschau (nicht abgeschlossen)",
                        "blockers": [], "warnings": []},
    }
    if len(g_zeilen) >= 2:
        pool_g = pooling.pool(g_zeilen, "reml")
        analyse["pool_reml"] = pool_g
        analyse["pool_lnor"] = pooling.pool(lnor_zeilen, "reml")
        tau2 = pool_g.get("tau2_reml")
        if tau2 is None:
            tau2 = pool_g.get("tau2")
        analyse["gewichte"] = _gewichte_prozent(usable, tau2)
    return analyse


def _forest_html(analyse: dict) -> str:
    """Forest-Plot als HTML/SVG - je Zeile ein Balken mit 95 %-KI."""
    zeilen = [z for z in (analyse.get("usable") or []) if z.get("est") is not None]
    if len(zeilen) < 1:
        return ""
    unten, oben = 0.0, 0.0
    for z in zeilen:
        ci = 1.96 * float(z.get("se") or 0)
        unten = min(unten, float(z["est"]) - ci)
        oben = max(oben, float(z["est"]) + ci)
    spanne = (oben - unten) or 1.0
    breite = 480

    def x(wert: float) -> float:
        return max(0.0, min(breite, (wert - unten) / spanne * breite))

    reihen = []
    for z in zeilen:
        ci = 1.96 * float(z.get("se") or 0)
        a, b = x(float(z["est"]) - ci), x(float(z["est"]) + ci)
        m = x(float(z["est"]))
        farbe = "#2f9e6b" if float(z["est"]) < 0 else "#d9534f"
        reihen.append(
            '<div class="reihe"><span>%s</span><svg viewBox="0 0 %d 18" '
            'preserveAspectRatio="none"><line x1="%.1f" y1="9" x2="%.1f" '
            'y2="9" stroke="#55636f" stroke-width="1.4"/><line x1="%.1f" '
            'y1="4" x2="%.1f" y2="14" stroke="#55636f"/><line x1="%.1f" '
            'y1="4" x2="%.1f" y2="14" stroke="#55636f"/><rect x="%.1f" '
            'y="4" width="5" height="10" fill="%s"/></svg>'
            '<span class="mono">%.3f (%.3f–%.3f)</span></div>'
            % (_esc(z.get("source_id") or z.get("label")), breite, a, b, a, a,
               b, b, m, farbe, float(z["est"]), float(z["est"]) - ci,
               float(z["est"]) + ci))
    achse = x(0.0)
    return ('<div class="forest"><h3>Forest-Plot (Vorschau)</h3>'
            + "".join(reihen) +
            '<div class="reihe"><span>Nullinie</span><svg viewBox="0 0 %d 18" '
            'preserveAspectRatio="none"><line x1="%.1f" y1="0" x2="%.1f" '
            'y2="18" stroke="#8a97a3" stroke-dasharray="3 3"/></svg>'
            '<span class="mono">g = 0</span></div></div>' % (breite, achse, achse))


def _vorschau_teile(zustand: dict, verzeichnis=None,
                    db_pfad: str = "") -> Tuple[dict, dict, dict]:
    """(Analyse, Lauf-Daten, PICO) fuer Vorschau und Abschluss.

    Dieselbe Rechnung an beiden Stellen: die Vorschau zeigt sie, der
    Abschluss schreibt sie weg. Zwei Wege waeren zwei Wahrheiten.
    """
    lauf_datei = _lauf_aus_datei(verzeichnis)
    bibliografie = _bibliografie(zustand, lauf_datei, db_pfad)
    analyse = _vorschau_analyse(zustand, lauf_datei)
    pico = zustand.get("pico") or {}
    suche = _suche_normalisiert(zustand.get("suche") or lauf_datei.get("suche") or {})
    q1 = suche.get("q1")
    treffer = lauf_datei.get("treffer_gesamt")
    if treffer in (None, ""):
        treffer = (q1 or {}).get("treffer_gesamt") if isinstance(q1, dict) else None
    exportiert = lauf_datei.get("exportiert")
    if exportiert in (None, ""):
        exportiert = (analyse.get("prisma") or {}).get("gescreent")
    lauf = dict(lauf_datei)
    lauf.update({
        "lauf": zustand.get("lauf") or "",
        "topic": (zustand.get("topic") or lauf_datei.get("topic")
                  or zustand.get("lauf") or "Metaanalyse"),
        "forschungsfrage": (zustand.get("forschungsfrage")
                            or lauf_datei.get("forschungsfrage") or ""),
        "modus": zustand.get("modus") or lauf_datei.get("modus") or "hybrid",
        "datenbank": (lauf_datei.get("datenbank")
                      or "Lauf-Datenbank (Review-Oberfläche)"),
        "suche": suche,
        "kandidaten": [dict(pmcid=pmcid, **daten)
                       for pmcid, daten in bibliografie.items()],
        "treffer_gesamt": treffer,
        "exportiert": exportiert,
        # Alle Zeilen der Vorschau hat ein Mensch entschieden: der Pool
        # besteht nur aus freigegebenen oder korrigierten Zeilen.
        "freigaben": lauf_datei.get("freigaben") or {
            "mensch": len(analyse.get("usable") or []), "automatisch": 0},
        "verzeichnis": str(verzeichnis or ""),
    })
    if not lauf.get("gatekeeper"):
        lauf["gatekeeper"] = [
            {"pmcid": eintrag.get("pmcid") or eintrag.get("id"),
             "vorpruefung": "pruefen",
             "anzahl_treffer": 1 if eintrag.get("art") == "zeile" else 0,
             "eingeschlossen": eintrag.get("art") == "zeile"}
            for eintrag in _eintraege(zustand)]
    return analyse, lauf, pico


def _vorschau(zustand: dict, verzeichnis=None, db_pfad: str = "") -> dict:
    """Die aktuelle Metaanalyse als Markdown und HTML (ohne Sperren)."""
    from .manuscript import manuskript_text

    analyse, lauf, pico = _vorschau_teile(zustand, verzeichnis, db_pfad)
    try:
        text = manuskript_text(analyse, lauf, {}, lauf["topic"],
                               lauf["forschungsfrage"], pico)
    except Exception as exc:
        text = "# Vorschau nicht erzeugbar\n\nFehler: %r" % (exc,)
    k = len(analyse.get("usable") or [])
    hinweis = ("%d freigegebene Zeile(n) in der Vorschau" % k)
    if k < 2:
        hinweis += " - kein Pool, nur Einzelzahlen"
    return {"markdown": text, "html": review_markdown.zu_html(text) +
            _forest_html(analyse), "hinweis": hinweis, "k": k}


# Woher die Zahlen einer manuell angelegten Zeile stammen. Das ist das
# Lernsignal: welche Stufe hat den Wert geliefert, den der Mensch prueft?
HERKUNFT_TEXTE = {
    "vorschlag_prozent": "Vorschlag (Rückrechnung aus Prozent)",
    "vorschlag_prosa": "Vorschlag (Zahlen aus dem Ergebnistext)",
    "kandidat": "Kandidat (Tabellenzeile unter Armkopf)",
    "vorschlag_modell": "Vorschlag (Modell, gespeicherte Antwort)",
    "hand": "von Hand markiert",
}
QUELLE_NAMEN = dict(HERKUNFT_TEXTE, lauf="Extraktion im Lauf",
                    harness_modell="Harness (Modell), vom Menschen zu prüfen")


def _quelle_art(zeile: dict, zustand: dict) -> str:
    """Quelle einer Zeile - auch fuer Zeilen von vor dieser Kennzeichnung.

    Altbestand: stimmt die Zeile mit dem Vorschlag ihrer Abstinenz ueberein,
    stammt sie aus diesem Vorschlag (so hat das Demo-Skript sie angelegt).
    """
    if zeile.get("quelle_art"):
        return str(zeile["quelle_art"])
    if not str(zeile.get("herkunft") or "").startswith("manuell"):
        return "lauf"
    vier = tuple(zeile.get(k) for k in ("events", "n_treatment",
                                         "events_control", "n_control"))
    for eintrag in zustand.get("abstinenz") or []:
        v = eintrag.get("vorschlag") or {}
        if str(eintrag.get("source_id")) != str(zeile.get("source_id")):
            continue
        if tuple(v.get(k) for k in ("e1", "n1", "e2", "n2")) == vier:
            return "vorschlag_prosa" if v.get("art") == "prosa" else "vorschlag_prozent"
    return "hand"


def lernsignale(zustand: dict, db_pfad: str) -> dict:
    """Was die Review-Entscheidungen ueber die Extraktion verraten.

    Je Quelle (Lauf, Prozent-Vorschlag, Prosa-Vorschlag, Kandidat, Hand):
    wie viele Zeilen sauber sind, wie viele einen Fehlerbefund tragen, wie
    viele abgelehnt wurden. Je Fehlerart: Anzahl, Beispiele und was an der
    Extraktion zu aendern ist. Nur Zaehlung, keine Schaetzung.
    """
    pico = zustand.get("pico") or {}
    quellen: Dict[str, Dict[str, object]] = {}
    arten: Dict[str, Dict[str, object]] = {}
    for zeile in zustand.get("zeilen") or []:
        art = _quelle_art(zeile, zustand)
        pruefung = _pruefe(db_pfad, zeile.get("text_id"), zeile.get("quote_start"),
                           _zeilen_werte(zeile), pico, str(zeile.get("quote") or ""))
        codes = sorted({b.get("code") for b in pruefung.get("befunde") or []
                        if b.get("stufe") == review_pruefung.FEHLER})
        q = quellen.setdefault(art, {"quelle": QUELLE_NAMEN.get(art, art),
                                     "zeilen": 0, "sauber": 0, "mit_fehler": 0,
                                     "abgelehnt": 0})
        q["zeilen"] += 1
        if zeile.get("entscheidung") == review.ABGELEHNT:
            q["abgelehnt"] += 1
        if codes:
            q["mit_fehler"] += 1
        elif zeile.get("entscheidung") != review.ABGELEHNT:
            q["sauber"] += 1
        grund = str(zeile.get("ablehnungsgrund") or "")
        for code in codes or ([grund] if grund else []):
            eintrag = arten.setdefault(code, {
                "code": code, "anzahl": 0, "beispiele": [],
                "kurz": (review_pruefung.BEFUND_TEXTE.get(code) or {}).get(
                    "kurz", "").format(vergleich=pico.get("comparison") or "?",
                                       intervention=pico.get("intervention") or "?"),
                "verbessern": (review_pruefung.BEFUND_TEXTE.get(code) or {}).get(
                    "verbessern", "")})
            eintrag["anzahl"] += 1
            eintrag["beispiele"].append("%s (%s)" % (
                zeile.get("pmcid") or zeile.get("source_id"), QUELLE_NAMEN.get(art, art)))
    return {"quellen": sorted(quellen.values(), key=lambda q: -q["zeilen"]),
            "fehlerarten": sorted(arten.values(), key=lambda a: -a["anzahl"]),
            "pico": pico}


def _wahr(wert) -> bool:
    return str(wert or "").strip().lower() in ("1", "true", "ja", "on", "yes")


# Mindestlaenge der Begruendung beim Ueberstimmen eines Fehlerbefunds.
UEBERSTIMMEN_MIN = 15


def _sperre(pruefung: Optional[dict], form: Dict) -> Optional[dict]:
    """Fehlerbefund sperrt die Freigabe - ausser mit Begruendung.

    Ueberstimmen ist erlaubt (der Mensch entscheidet), aber nie still: es
    braucht `trotz_befund` und eine Begruendung mit mindestens
    `UEBERSTIMMEN_MIN` Zeichen, und beides wird an der Zeile gespeichert.
    """
    if not review_pruefung.hat_fehler(pruefung):
        return None
    notiz = str(form.get("notiz") or "").strip()
    if _wahr(form.get("trotz_befund")) and len(notiz) >= UEBERSTIMMEN_MIN:
        return None
    if _wahr(form.get("trotz_befund")):
        grund = ("Überstimmen braucht eine Begründung mit mindestens %d Zeichen "
                 "(eingegeben: %d) - kein bloßes Kürzel" % (UEBERSTIMMEN_MIN,
                                                            len(notiz)))
    else:
        grund = ("Prüfbefund sperrt die Freigabe - Werte korrigieren oder "
                 "mit Begründung trotzdem freigeben")
    return {"fehler": grund,
            "sperre": True,
            "min_zeichen": UEBERSTIMMEN_MIN,
            "befunde": (pruefung or {}).get("befunde") or [],
            "korrektur": (pruefung or {}).get("korrektur")}


def _vermerke_pruefung(zeile: dict, pruefung: Optional[dict], form: Dict) -> None:
    zeile["pruefung_befunde"] = [
        {"stufe": b.get("stufe"), "code": b.get("code"), "text": b.get("text")}
        for b in (pruefung or {}).get("befunde") or []]
    if review_pruefung.hat_fehler(pruefung):
        zeile["befund_ueberstimmt"] = str(form.get("notiz") or "").strip()
    else:
        zeile.pop("befund_ueberstimmt", None)


def _neue_zeile(zustand: dict, db_pfad: str, form: Dict[str, str]) -> Dict:
    """Eine Zeile fuer eine Abstinenz-Studie manuell anlegen (mit Span)."""
    text_id = str(form.get("text_id") or "")
    quote = str(form.get("quote") or "")
    grund = _zahlen_pruefen(form)
    if grund:
        return {"fehler": grund}
    start, ende, fehler = _pruefe_zitat(db_pfad, text_id, quote)
    if fehler:
        return {"fehler": fehler}
    werte = {name: int(str(form.get(name))) for name in
             ("events", "n_treatment", "events_control", "n_control")
             if str(form.get(name) or "").strip() != ""}
    if len(werte) != 4:
        return {"fehler": "alle vier Zellwerte fehlen oder sind unvollstaendig"}
    log_or, _var, _note = log_or_from_2x2(werte["events"], werte["n_treatment"],
                                          werte["events_control"],
                                          werte["n_control"])
    if log_or is None:
        return {"fehler": "2x2-Tafel nicht rechenbar"}
    g = g_from_2x2(werte["events"], werte["n_treatment"],
                   werte["events_control"], werte["n_control"])
    text = _text_lesen(_db(db_pfad), text_id)
    pruefung = _pruefe(db_pfad, text_id, start,
                       {"e1": werte["events"], "n1": werte["n_treatment"],
                        "e2": werte["events_control"], "n2": werte["n_control"]},
                       zustand.get("pico") or {}, quote, text)
    gesperrt = _sperre(pruefung, form)
    if gesperrt:
        return gesperrt
    # Eine zweite Zeile derselben Studie darf die erste nicht verdecken.
    basis_id = "manuell-%s" % (form.get("pmcid") or text_id)
    vorhanden = {str(z.get("row_id")) for z in zustand.get("zeilen") or []}
    row_id, nummer = basis_id, 2
    while row_id in vorhanden:
        row_id, nummer = "%s-%d" % (basis_id, nummer), nummer + 1
    zeile = {
        "row_id": row_id,
        "text_id": text_id, "source_id": form.get("source_id") or text_id,
        "pmcid": form.get("pmcid") or "", "titel": form.get("titel") or "",
        "outcome": form.get("outcome") or "", "comparison": form.get("comparison") or "",
        "events": werte["events"], "n_treatment": werte["n_treatment"],
        "events_control": werte["events_control"],
        "n_control": werte["n_control"],
        "est": g.g, "se": g.se, "quote": quote,
        "quote_start": start, "quote_end": ende,
        "verifikation": "ok (manuell, zeichengleich)",
        "vergleich_gate": "manuell freigegeben", "vergleich_grund": "",
        "herkunft": HERKUNFT_TEXTE.get(str(form.get("herkunft") or ""),
                                       "manuell (Abstinenz-Studie)"),
        "quelle_art": str(form.get("herkunft") or "hand")
        if str(form.get("herkunft") or "") in HERKUNFT_TEXTE else "hand",
        "entscheidung": review.BEARBEITET, "korrigiert": True,
        "entschieden_am": now_iso(), "notiz": str(form.get("notiz") or ""),
    }
    _vermerke_pruefung(zeile, pruefung, form)
    if text:
        ausschnitt = review.kontext_ausschnitt(text, start, ende)
        zeile.update({"ausschnitt": ausschnitt["ausschnitt"],
                      "ausschnitt_start": ausschnitt["ausschnitt_start"],
                      "ausschnitt_ende": ausschnitt["ausschnitt_ende"]})
    zustand.setdefault("zeilen", []).append(zeile)
    return {"zeile": zeile}


# --------------------------------------------------------------------- Server
class _Lauf:
    """Geteilter Zustand zwischen Handlern und Aufrufer."""

    def __init__(self, verzeichnis: Path, lauf: str, db_pfad: str,
                 bei_freigabe: Optional[Callable[[], dict]],
                 log: Callable[[str], None]):
        self.verzeichnis = verzeichnis
        self.lauf = lauf or ""
        self.db_pfad = db_pfad or ""
        self.bei_freigabe = bei_freigabe
        self.log = log
        self.freigegeben = False
        self.abgebrochen = False
        self.ergebnis: Optional[dict] = None
        self.server: Optional[ThreadingHTTPServer] = None
        self.fehler = ""


def _handler_klasse(lauf: _Lauf):
    class Handler(BaseHTTPRequestHandler):
        server_version = "MetaReview/2.0"

        def log_message(self, *args, **kwargs):   # Konsole bleibt ruhig
            return

        # ---------------------------------------------------------- Antworten
        def _sende(self, inhalt: str, status: int = 200,
                   kopf: Optional[Dict[str, str]] = None,
                   art: str = "text/html; charset=utf-8") -> None:
            daten = inhalt.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", art)
            self.send_header("Content-Length", str(len(daten)))
            for name, wert in (kopf or {}).items():
                self.send_header(name, wert)
            self.end_headers()
            self.wfile.write(daten)

        def _json(self, daten: dict, status: int = 200) -> None:
            self._sende(json.dumps(daten, ensure_ascii=False), status,
                        art="application/json; charset=utf-8")

        def _weiter(self) -> None:
            self._sende("", 303, {"Location": "/"})

        def _stoppe_spaeter(self) -> None:
            server = lauf.server
            if server is None:
                return
            threading.Timer(0.3, server.shutdown).start()

        def _abschluss_datei(self, name: str) -> None:
            """Artefakte des Abschlusses zum Herunterladen.

            Nur die festen Namen aus `ABSCHLUSS_DATEIEN`: der Pfad aus der
            Adresse waehlt aus dieser Liste, er wird nie angehaengt.
            """
            name = (name or "").strip("/")
            if self._export_gesperrt():
                return
            if name not in ABSCHLUSS_DATEIEN:
                self._sende(_meldung_seite(
                    "Unbekannte Datei",
                    "<p>Verfügbar sind nur %s.</p>" % ", ".join(
                        "<code>%s</code>" % _esc(n) for n in ABSCHLUSS_DATEIEN)),
                    404)
                return
            berichte = Path(lauf.verzeichnis) / "berichte"
            markdown = berichte / MANUSKRIPT_DATEI
            if name.endswith(".html"):
                if not markdown.exists():
                    self._sende(_meldung_seite(
                        "Noch kein Bericht",
                        "<p>Bitte zuerst finalisieren.</p>"), 404)
                    return
                inhalt = review_markdown.text_zu_html(
                    markdown.read_text(encoding="utf-8"))
                art = "text/html; charset=utf-8"
            else:
                datei = berichte / name
                if not datei.exists():
                    self._sende(_meldung_seite(
                        "Noch kein Bericht",
                        "<p>Bitte zuerst finalisieren.</p>"), 404)
                    return
                inhalt = datei.read_text(encoding="utf-8")
                art = ("text/markdown; charset=utf-8" if name.endswith(".md")
                       else "application/json; charset=utf-8")
            self._sende(inhalt, art=art, kopf={
                "Content-Disposition": 'attachment; filename="%s"' % name})

        def _zustand(self) -> dict:
            return review.lade_review(lauf.verzeichnis)

        def _rumpf(self) -> Dict:
            laenge = int(self.headers.get("Content-Length") or 0)
            roh = self.rfile.read(laenge).decode("utf-8", "replace") if laenge else ""
            art = (self.headers.get("Content-Type") or "").lower()
            if "application/json" in art:
                try:
                    daten = json.loads(roh or "{}")
                    return daten if isinstance(daten, dict) else {}
                except ValueError:
                    return {}
            return {k: v[0] for k, v in parse_qs(roh, keep_blank_values=True).items()}

        def _antwort_nach_aenderung(self, zustand: dict, extra: Dict = None) -> None:
            review.schreibe_review(lauf.verzeichnis, zustand)
            kennzahlen = _zustand_json(zustand, lauf.db_pfad)
            daten = {"ok": True, "pool": kennzahlen["pool"],
                     "eintraege": kennzahlen["eintraege"],
                     "geprueft": kennzahlen["geprueft"],
                     "gesamt": kennzahlen["gesamt"]}
            daten.update(extra or {})
            self._json(daten)

        # --------------------------------------------------------------- GET
        def _copilot(self, methode: str, pfad: str) -> bool:
            if pfad != "/copilot" and not pfad.startswith("/api/copilot"):
                return False
            from .copilot import routen

            return routen.behandle(self, lauf, methode, pfad)

        def _export_gesperrt(self) -> bool:
            """Export nur bei sauberem Pool (Copilot-Aenderungen seit dem Pooling)."""
            from .copilot import aktionen as copilot_aktionen

            gesperrt, grund = copilot_aktionen.export_gesperrt(self._zustand())
            if gesperrt:
                self._sende(_meldung_seite(
                    "Export gesperrt", "<p>%s</p><p><a href=\"/\">Zurück zur "
                    "Übersicht</a> und dort finalisieren.</p>" % html.escape(grund)), 409)
            return gesperrt

        def do_GET(self):                        # noqa: N802 (HTTP-API)
            pfad = self.path.split("?")[0]
            if self._copilot("GET", pfad):
                return
            if pfad in ("/", "/index.html"):
                self._sende(seite(self._zustand(), lauf.db_pfad))
                return
            if pfad.startswith("/abschluss/"):
                self._abschluss_datei(pfad[len("/abschluss/"):])
                return
            if pfad == "/api/zustand":
                self._json(_zustand_json(self._zustand(), lauf.db_pfad))
                return
            if pfad == "/api/lernsignale":
                self._json(lernsignale(self._zustand(), lauf.db_pfad))
                return
            if pfad == "/api/pool":
                self._json(_live_pool(self._zustand()))
                return
            if pfad in ("/api/vorschau", "/api/preview"):
                self._json(_vorschau(self._zustand(), lauf.verzeichnis,
                                     lauf.db_pfad))
                return
            if pfad in ("/api/vorschau.md", "/api/vorschau.html",
                        "/api/preview.md", "/api/preview.html"):
                if self._export_gesperrt():
                    return
                vorschau = _vorschau(self._zustand(), lauf.verzeichnis,
                                     lauf.db_pfad)
                if pfad.endswith(".md"):
                    inhalt = vorschau["markdown"]
                    art = "text/markdown; charset=utf-8"
                    name = "metaanalyse_vorschau.md"
                else:
                    inhalt = review_markdown.text_zu_html(vorschau["markdown"])
                    art = "text/html; charset=utf-8"
                    name = "metaanalyse_vorschau.html"
                self._sende(inhalt, art=art, kopf={
                    "Content-Disposition": 'attachment; filename="%s"' % name})
                return
            if pfad.startswith("/api/studie/"):
                eintrag_id = pfad[len("/api/studie/"):]
                from urllib.parse import unquote

                daten = _studie(self._zustand(), lauf.db_pfad,
                                unquote(eintrag_id))
                self._json(daten, 200 if "fehler" not in daten else 404)
                return
            self._sende(_meldung_seite("Nicht gefunden",
                                       "<p>Unbekannter Pfad.</p>"), 404)

        # -------------------------------------------------------------- POST
        def do_POST(self):                       # noqa: N802 (HTTP-API)
            pfad = self.path.split("?")[0]
            if self._copilot("POST", pfad):
                return
            if pfad == "/entscheidung":
                self._entscheidung(self._rumpf(), weiterleiten=True)
            elif pfad == "/api/entscheidung":
                self._entscheidung(self._rumpf(), weiterleiten=False)
            elif pfad == "/api/zeile":
                self._zeile(self._rumpf())
            elif pfad == "/api/zitat":
                self._zitat(self._rumpf())
            elif pfad == "/api/pruefung":
                form = self._rumpf()
                self._json(_pruefe(
                    lauf.db_pfad, str(form.get("text_id") or ""),
                    form.get("start"), {k: form.get(k) for k in
                                        ("e1", "n1", "e2", "n2")},
                    self._zustand().get("pico") or {},
                    str(form.get("quote") or "")))
            elif pfad == "/api/upload":
                self._upload()
            elif pfad == "/freigeben":
                self._freigeben()
            elif pfad == "/abbrechen":
                lauf.abgebrochen = True
                self._sende(_meldung_seite(
                    "Abgebrochen",
                    "<p>Der Lauf wurde ohne Pooling beendet. Der Zwischenstand "
                    "bleibt in <code>berichte/review.json</code> erhalten.</p>"))
                self._stoppe_spaeter()
            else:
                self._sende(_meldung_seite("Nicht gefunden",
                                           "<p>Unbekannter Pfad.</p>"), 404)

        # ------------------------------------------------------- Entscheidung
        def _entscheidung(self, form: Dict, weiterleiten: bool = False) -> None:
            row_id = str(form.get("row_id") or "")
            entscheidung = str(form.get("entscheidung") or "")
            if entscheidung not in review.ENTSCHEIDUNGEN:
                self._json({"fehler": "ungueltige Entscheidung"}, 400) \
                    if not weiterleiten else self._sende(
                        _meldung_seite("Ungueltige Entscheidung",
                                       "<p>Erlaubt sind <code>human_approved</code>, "
                                       "<code>human_edited</code> und "
                                       "<code>human_rejected</code>.</p>"), 400)
                return
            zustand = self._zustand()
            zeile = next((z for z in (zustand.get("zeilen") or [])
                          if str(z.get("row_id")) == row_id), None)
            if zeile is None:
                self._json({"fehler": "unbekannte Zeile: %s" % row_id}, 404)
                return
            fehler = _wende_korrektur(zeile, form, lauf.db_pfad)
            if fehler:
                self._json({"fehler": fehler}, 400)
                return
            if entscheidung in review.FREIGABEN:
                pruefung = _pruefe(lauf.db_pfad, zeile.get("text_id"),
                                   zeile.get("quote_start"), _zeilen_werte(zeile),
                                   zustand.get("pico") or {},
                                   str(zeile.get("quote") or ""))
                gesperrt = _sperre(pruefung, form)
                if gesperrt:
                    # Nichts gespeichert: die Korrektur lebt nur im Speicher.
                    if weiterleiten:
                        self._sende(_meldung_seite(
                            "Freigabe gesperrt", "<p>%s</p>" % html.escape(
                                "; ".join(b["text"] for b in gesperrt["befunde"]))), 409)
                    else:
                        self._json(gesperrt, 409)
                    return
                _vermerke_pruefung(zeile, pruefung, form)
            zeile["entscheidung"] = entscheidung
            zeile["notiz"] = str(form.get("notiz") or "")
            # Jede Entscheidung bekommt einen UTC-Zeitstempel: der Audit-Pfad
            # haengt daran, und ein Freigabezeitpunkt bleibt nie leer.
            zeile["entschieden_am"] = now_iso()
            if entscheidung == review.ABGELEHNT and form.get("grund"):
                zeile["ablehnungsgrund"] = str(form.get("grund"))
            elif entscheidung != review.ABGELEHNT:
                zeile.pop("ablehnungsgrund", None)
            if entscheidung == review.BEARBEITET:
                zeile["korrigiert"] = True
            review.schreibe_review(lauf.verzeichnis, zustand)
            try:
                db_obj = _db(lauf.db_pfad)
                if db_obj is not None:
                    review.speichere_entscheidung(db_obj, lauf.lauf, row_id,
                                                  entscheidung,
                                                  str(form.get("notiz") or ""))
            except Exception as exc:      # Datenbank ist Protokoll, kein Gate
                lauf.log("Entscheidung nicht in der DB gespeichert: %r" % (exc,))
            if weiterleiten:
                self._weiter()
                return
            self._antwort_nach_aenderung(zustand)

        # ------------------------------------------------------- manuelle Zeile
        def _zeile(self, form: Dict) -> None:
            zustand = self._zustand()
            ergebnis = _neue_zeile(zustand, lauf.db_pfad, form)
            if ergebnis.get("sperre"):
                self._json(ergebnis, 409)
                return
            if ergebnis.get("fehler"):
                self._json({"fehler": ergebnis["fehler"]}, 400)
                return
            zeile = ergebnis["zeile"]
            try:
                db_obj = _db(lauf.db_pfad)
                if db_obj is not None:
                    review.speichere_entscheidung(
                        db_obj, lauf.lauf, zeile["row_id"],
                        review.BEARBEITET, "manuell aus dem Volltext")
            except Exception as exc:
                lauf.log("Manuelle Zeile nicht in der DB: %r" % (exc,))
            self._antwort_nach_aenderung(zustand, {"row_id": zeile["row_id"]})

        # --------------------------------------------------------------- Zitat
        def _zitat(self, form: Dict) -> None:
            text_id = str(form.get("text_id") or "")
            quote = str(form.get("quote") or "")
            start, ende, fehler = _pruefe_zitat(lauf.db_pfad, text_id, quote)
            if fehler:
                self._json({"ok": False, "fehler": fehler}, 400)
                return
            self._json({"ok": True, "start": start, "end": ende,
                        "quote": quote})

        # -------------------------------------------------------------- Upload
        def _upload(self) -> None:
            # Die Grenze ist gross-/kleinschreibungssensitiv: der Kopf bleibt
            # unveraendert, nur die Pruefung des Medientyps ist tolerant.
            art = self.headers.get("Content-Type") or ""
            if "multipart/form-data" not in art.lower():
                self._json({"fehler": "multipart/form-data erwartet"}, 400)
                return
            laenge = int(self.headers.get("Content-Length") or 0)
            if laenge <= 0:
                self._json({"fehler": "leerer Upload"}, 400)
                return
            if laenge > 80 * 1024 * 1024:
                self._json({"fehler": "Upload groesser als 80 MB"}, 413)
                return
            rumpf = self.rfile.read(laenge)
            felder = review_upload.zerlege_multipart(rumpf, art)
            if not felder:
                self._json({"fehler": "keine Datei im Upload gefunden"}, 400)
                return
            zustand = self._zustand()
            db_obj = _db(lauf.db_pfad)
            neu: List[dict] = []
            fehler: List[str] = []
            for feld in felder:
                name = str(feld.get("dateiname") or "")
                if not name:
                    continue
                text, kind, problem = review_upload.text_aus_datei(
                    name, feld.get("daten") or b"")
                if problem:
                    fehler.append("%s: %s" % (name, problem))
                    continue
                ergebnis = review_upload.registriere_studie(
                    zustand, db_obj, name, text, lauf.verzeichnis, kind)
                if ergebnis.get("fehler"):
                    fehler.append("%s: %s" % (name, ergebnis["fehler"]))
                    continue
                neu.append(ergebnis)
                lauf.log("Upload: %s -> %s" % (name, ergebnis.get("art")))
            if neu:
                review.schreibe_review(lauf.verzeichnis, zustand)
            kennzahlen = _zustand_json(zustand, lauf.db_pfad)
            self._json({"ok": bool(neu), "neu": neu, "fehler": fehler,
                        "pool": kennzahlen["pool"],
                        "eintraege": kennzahlen["eintraege"],
                        "geprueft": kennzahlen["geprueft"],
                        "gesamt": kennzahlen["gesamt"]},
                       200 if neu else 400)

        # ------------------------------------------------------------ Freigabe
        def _freigeben(self) -> None:
            lauf.freigegeben = True
            if lauf.bei_freigabe is None:
                # Ohne externen Callback ist der Standard-Abschluss der Lauf:
                # freigegebene Zeilen poolen, in R gegenrechnen, Manuskript
                # schreiben. Kein Modellaufruf, keine offene Frage.
                try:
                    lauf.ergebnis = _standard_abschluss(lauf.verzeichnis,
                                                        lauf.db_pfad)
                except Exception as exc:
                    lauf.fehler = repr(exc)
                    lauf.freigegeben = False
                    self._sende(_meldung_seite(
                        "Abschluss fehlgeschlagen",
                        "<p>%s</p><p><a href=\"/\">Zurück zur Übersicht</a></p>"
                        % html.escape(repr(exc))), 500)
                    return
            else:
                try:
                    lauf.ergebnis = lauf.bei_freigabe()
                except Exception as exc:
                    lauf.fehler = repr(exc)
                    lauf.freigegeben = False
                    self._sende(_meldung_seite(
                        "Freigabe fehlgeschlagen",
                        "<p>%s</p>" % html.escape(repr(exc))), 500)
                    self._stoppe_spaeter()
                    return
            if lauf.db_pfad and lauf.lauf:
                try:
                    db_obj = _db(lauf.db_pfad)
                    # Nur aus der Pause heraus: der finale Lauf setzt danach
                    # selbst `complete`, und die Kette soll nicht zurueckfallen.
                    if db_obj is not None and review.aktueller_status(
                            db_obj, lauf.lauf) in (review.STATUS_WARTET, ""):
                        review.setze_status(
                            db_obj, lauf.lauf, review.STATUS_FREIGEGEBEN,
                            "Freigabe ueber die Review-Oberflaeche")
                except Exception as exc:
                    lauf.log("Status nicht gespeichert: %r" % (exc,))
            try:
                from .copilot import sperre

                sauber, gruende = sperre.nach_abschluss(lauf.verzeichnis)
                if not sauber:
                    lauf.log("Pool bleibt dirty: " + "; ".join(gruende))
                    lauf.ergebnis = dict(lauf.ergebnis or {}, pool_dirty=gruende)
            except Exception as exc:      # Anzeige-Hilfe, kein Abschluss-Gate
                lauf.log("Pool-Status nicht geprueft: %r" % (exc,))
            self._sende(_ergebnis_seite(
                lauf.ergebnis, lauf.verzeichnis if lauf.bei_freigabe is not None else None))
            # Nur der externe Callback beendet den Server: danach fuehrt der
            # Aufrufer den Lauf weiter. Der Standard-Abschluss laesst ihn
            # laufen, damit Uebersicht und Downloads erreichbar bleiben.
            if lauf.bei_freigabe is not None:
                self._stoppe_spaeter()

    return Handler


def starte(verzeichnis, bei_freigabe: Optional[Callable[[], dict]] = None, *,
           lauf: str = "", db_pfad: str = "", host: str = "127.0.0.1",
           port: int = 8765, blockierend: bool = True,
           log: Callable[[str], None] = print) -> dict:
    """Startet die Review-Oberflaeche und wartet auf Freigabe oder Abbruch.

    `bei_freigabe` wird beim Klick auf "Finalisieren" aufgerufen; die
    Rueckgabe ist ein dict, das die Abschlussseite anzeigt. Ohne Funktion
    laeuft der Standard-Abschluss: die freigegebenen Zeilen aus
    `berichte/review.json` werden gepoolt, in R gegengerechnet (wenn
    vorhanden) und als Manuskript geschrieben. Der Server bleibt dann an.

    `blockierend=False` startet den Server in einem Thread und gibt ihn im
    Feld `server` zurueck (Feld `offen` sagt, ob der Review noch laeuft).
    """
    basis = Path(verzeichnis)
    laufname = lauf or basis.name
    zustand_lauf = _Lauf(basis, laufname, db_pfad or "", bei_freigabe, log)
    handler = _handler_klasse(zustand_lauf)
    server = ThreadingHTTPServer((host or "127.0.0.1", int(port)), handler)
    server.daemon_threads = True
    zustand_lauf.server = server
    echter_port = int(server.server_address[1])
    url = "http://%s:%d/" % (server.server_address[0], echter_port)
    log("Review-Oberflaeche: %s" % url)

    ergebnis = {"url": url, "port": echter_port, "freigegeben": False,
                "ergebnis": None, "offen": True}
    if blockierend:
        try:
            server.serve_forever(poll_interval=0.2)
        finally:
            server.server_close()
        ergebnis.update({"freigegeben": zustand_lauf.freigegeben,
                         "ergebnis": zustand_lauf.ergebnis,
                         "offen": not (zustand_lauf.freigegeben
                                       or zustand_lauf.abgebrochen),
                         "abgebrochen": zustand_lauf.abgebrochen})
        return ergebnis
    thread = threading.Thread(target=server.serve_forever,
                              kwargs={"poll_interval": 0.2}, daemon=True)
    thread.start()
    ergebnis.update({"server": server, "thread": thread})
    return ergebnis


def stoppe(server) -> None:
    """Beendet den Server (aus einem anderen Thread als der Handler)."""
    if server is None:
        return
    try:
        threading.Thread(target=server.shutdown, daemon=True).start()
    except Exception:
        pass


def main(argv=None) -> int:
    """Startet die Oberflaeche fuer einen vorhandenen Zwischenstand.

    Gedacht fuer einen Lauf, der schon pausiert hat: der Zustand kommt aus
    `berichte/review.json`. Ohne diese Datei gibt es nichts zu pruefen - dann
    endet der Aufruf mit Hinweis und Code 2, statt eine leere Seite zu zeigen.
    """
    import argparse

    parser = argparse.ArgumentParser(
        prog="python -m research_agent.meta.review_ui",
        description="Review-Oberflaeche fuer einen pausierten Metaanalyse-Lauf.")
    parser.add_argument("verzeichnis",
                        help="Lauf-Verzeichnis mit berichte/review.json")
    parser.add_argument("--port", type=int, default=8765,
                        help="Port (nur 127.0.0.1), Standard 8765")
    parser.add_argument("--db", default="",
                        help="Pfad der Lauf-Datenbank (Standard: <verzeichnis>/lauf.db)")
    parser.add_argument("--lauf", default="",
                        help="Name des Laufs (Standard: Verzeichnisname)")
    args = parser.parse_args(argv)
    basis = Path(args.verzeichnis)
    zustand = review.lade_review(basis)
    if not (zustand.get("zeilen") or zustand.get("lauf")):
        print("Kein Zwischenstand: %s fehlt oder ist leer."
              % (basis / "berichte" / review.REVIEW_DATEI))
        return 2
    db_pfad = args.db or str(basis / "lauf.db")
    print("Lauf: %s · Modus: %s · Zeilen: %d"
          % (zustand.get("lauf") or args.lauf or basis.name,
             zustand.get("modus") or "hybrid",
             len(zustand.get("zeilen") or [])))
    try:
        starte(basis, None, lauf=args.lauf or str(zustand.get("lauf") or ""),
               db_pfad=db_pfad, port=args.port)
    except KeyboardInterrupt:
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["starte", "stoppe", "seite", "main", "ausschnitt_html"]
