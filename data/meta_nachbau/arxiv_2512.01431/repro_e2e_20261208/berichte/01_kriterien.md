# Schritt 1: Kriterienpruefung der Ziel-Metaanalyse

**Fall:** A meta-analysis of the persuasive power of large language models (arXiv:2512.01431; DOI 10.1038/s41598-025-30783-y).
**Quelle der Metadaten:** `data/meta_nachbau/arxiv_cs_meta/kandidaten.json` (Treffer des arXiv-Adapters in `research_agent/research/search.py`).

| Kriterium | Anforderung | Befund | erfuellt |
|---|---|---|---|
| Korpusgroesse | k = 5..15 | k = 7 Studien, 12 Effektgroessen | ja |
| quantitative Effekte | gepoolter Wert + Einzelwerte | Hedges' g mit REML-Pool, 12 Einzelwerte in der Autorentabelle | ja |
| Open-Access-Quote | >= 80 % echter Volltext | 6/7 = 85.7 % | ja |

## Volltexte

| Studie | Zitat | Quelle | Kennung | Status |
|---|---|---|---|---|
| S001 | Schoenegger et al. 2025 | arXiv | arXiv:2505.09662 | geladen/validiert |
| S002 | Chen et al. 2025 | arXiv | arXiv:2505.00036 | geladen/validiert |
| S003 | Salvi et al. 2025 | Europe PMC (JATS) | PMC12367540 | geladen/validiert |
| S004 | Chu & Liu 2024 | OSF/PsyArXiv | psyarxiv c3549 | geladen/validiert |
| S005 | Goldstein et al. 2024 | Europe PMC (JATS) | PMC10878360 | geladen/validiert |
| S006 | Karinshak et al. 2023 | keine (Verlags-Host) | 10.1145/3579592 | **fehlt** |
| S007 | Bai et al. 2025 | Europe PMC (JATS) | PMC12215518 | geladen/validiert |

Nicht beschafft: Karinshak et al. 2023 (10.1145/3579592): nur Bronze-Kopie beim Verlag. Nach der Policy in `FULLTEXT_ACQUISITION.md` werden Verlags-Hosts nicht automatisch abgerufen; die Studie wurde nicht ersetzt und nicht geschaetzt.

**Entscheidung:** geeignet fuer den End-to-End-Lauf.
