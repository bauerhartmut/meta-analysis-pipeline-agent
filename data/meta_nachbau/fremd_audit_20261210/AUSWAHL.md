# Auswahl der fremden Metaanalyse (10.12.2026)

Ziel: eine publizierte Open-Access-Metaanalyse mit dichotomen 2x2-Zahlen und
4 bis 7 Primaerstudien, deren Volltexte ebenfalls in Europe PMC liegen.

## Suchlauf (0 Modellaufrufe)

Europe PMC REST, `resultType=lite`:

```
OPEN_ACCESS:Y AND HAS_FT:Y AND (PUB_TYPE:"Meta-Analysis" OR PUB_TYPE:"Systematic Review")
AND (ABSTRACT:"five randomized controlled trials" OR ABSTRACT:"six randomized controlled trials"
OR ABSTRACT:"seven randomized controlled trials" OR ABSTRACT:"five trials" OR ABSTRACT:"six trials"
OR ABSTRACT:"seven trials") AND ABSTRACT:risk
```

Treffer: 966. Geprueft wurden die ersten 25 Treffer und danach gezielt
Reviews mit dichotomem Hauptoutcome. Verworfen wurden Reviews mit 8 und mehr
Studien (z. B. PMC13670551 mit 11, PMC12501672 mit 12), Reviews mit
kontinuierlichem Hauptoutcome (Zeit bis zur Defaekation, VAS) und Reviews,
deren Primaerstudien nicht offen verfuegbar sind.

## Gewaehlt

**PMC13843002** — "Effects of perioperative continuous infusion of esketamine
on postoperative delirium in older adults: a systematic review and
meta-analysis" (2026). Sechs randomisierte Studien, 1096 Patienten,
Hauptoutcome: Inzidenz von POD (dichotom). Berichtet RR = 0,49
(95 %-KI 0,27 bis 0,88), I^2 = 29 %.

Der Review pooled fuer das Hauptoutcome nur **drei** der sechs Studien
(719 Patienten); die uebrigen drei tragen andere Outcomes. Das ist die
interessante Stelle fuer den Audit.

## Volltexte

Behauptungen: Volltext-XML des Reviews, als Text mit Tabellen und
Autorenzeilen abgelegt in `manuskript.md`.

| Ref | Studie | PMCID | im Review gepoolt (POD Tag 1-3) |
|---|---|---|---|
| 20 | Ma, Jiamin 2023 | PMC10318106 | nein |
| 21 | Ma, Chao-Bang 2024 | PMC11609288 | ja |
| 22 | Zhu, Youzhuang 2026 | nicht offen (Anesthesiology) | ja |
| 23 | Huang, Cuifang 2024 | PMC11495772 | nein |
| 24 | Fu, Honglin 2025 | PMC12335161 | ja |
| 25 | Jing, Zhaojun 2024 | PMC10943442 | ja |

Fuenf von sechs Volltexten liegen offen vor. Der sechste (Zhu 2026,
Anesthesiology) ist nicht Open Access; fuer ihn gibt es keinen Volltext im
Verzeichnis, und der Audit meldet das als Befund.

Die Volltexte selbst sind nicht im Repository (fremde Artikel); ihr Abruf ist
ueber die PMCID in der Tabelle oben reproduzierbar
(`https://www.ebi.ac.uk/europepmc/webservices/rest/<PMCID>/fullTextXML`).
