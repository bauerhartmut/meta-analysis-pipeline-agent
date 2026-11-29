# Meta-Analysen der Informatik auf arXiv: Feldaufnahme und Zugangspruefung

Stand: 2026-11-29. Frage: Welche Meta-Analysen mit Informatikbezug liegen auf
arXiv, und bei welchen sind die Primaerstudien vollstaendig offen zugaenglich?

## 1. Suche

Die arXiv-API wurde mit fuenf Abfragen durchsucht (Abstract/Titel nach
`meta-analysis`, eingeschraenkt auf 14 Informatik-Kategorien, plus `stat.ML`).

| Abfrage | Rohtreffer | neue Informatik-Uebersichten |
|---|---:|---:|
| cs_abs_meta | 250 | 249 |
| cs_ti_meta | 125 | 46 |
| cs_abs_sysrev | 51 | 8 |
| statml_abs_meta | 42 | 5 |
| all_meta_broad | 13 | 0 |

Nach Dublettenbereinigung und Filter (Meta-Learning-Papiere ohne
Uebersichtscharakter entfernt): **308 Kandidaten**. Davon nennen **57** bereits im
Abstract eine Studienzahl. Diese 57 wurden als Volltext geladen (arXiv-PDF, laut
Policy erlaubt) und auf Studientabellen geprueft.

Wichtig zur Abgrenzung: Ein grosser Teil der Treffer sind Medizin-, Psychologie-
oder Bildungsarbeiten, die zufaellig in einer Informatik-Kategorie liegen
(z. B. KI-Diagnostik-Reviews). Als Informatik-Meta-Analyse zaehlt hier nur, was
Informatik zum Gegenstand hat (ML-Methoden, NLP, SE, HCI, IR, Game AI).

## 2. Ergebnis

Drei Kandidaten wurden Primaerstudie fuer Primaerstudie geprueft. Nur einer hat
einen vollstaendig belegten offenen Zugang.

| arXiv-ID | Titel | Umfang | Zugang der Primaerstudien |
|---|---|---|---|
| 2512.01431 | A Meta-Analysis of the Persuasive Power of Large Language Mo | 7 Studien / 12 Effektstaerken | 7/7 |
| 2610.33103 | Prospect Theory in Large Language Models | 11 Studien / 102 Parameterschaetzungen | 10/11 |
| 2306.15369 | A Meta-analytical Comparison of Naive Bayes and Random Fores | 5 Studien | 2/5 |

### 2512.01431: A Meta-Analysis of the Persuasive Power of Large Language Models

- Umfang: 7 Studien / 12 Effektstaerken
- Auswertung: Random-Effects (REML), Hedges' g, Subgruppen und Meta-Regression
- Ergebnis im Paper: g = 0,02 [-0,048; 0,093], I2 = 75,97 %
- Zugang: alle 7 Primaerstudien mit belegter offener Kopie

| Primaerstudie | Ort (OpenAlex) | offene Kopie | Host der offenen Kopie |
|---|---|---|---|
| S1 LLMs More Persuasive Than Incentivized Humans |  | ja | arXiv |
| S2 Framework Persuasion Risks Chatbots Democracy | Journal of Experimental Political Science | ja | Journal of Experimental Political Scienc |
| S3 Conversational Persuasiveness of GPT-4 | Nature Human Behaviour | ja | Nature Human Behaviour |
| S4 Can AI tell good stories | Journal of Communication | ja | PsyArXiv (OSF Preprints) |
| S5 How persuasive is AI-generated propaganda | PNAS Nexus | ja | PNAS Nexus |
| S6 Working With AI to Persuade | Proceedings of the ACM on Human-Computer Interaction | ja | Proceedings of the ACM on Human-Computer |
| S7 LLM-generated messages can persuade humans on policy issues | Nature Communications | ja | Nature Communications |

Davon 1 Eintrag im zweiten Durchgang belegt (siehe
`oa_nachpruefung.json`): erster Versuch lief in ein Rate-Limit bzw.
fand den Titel nicht; der Nachweis stammt aus arXiv-API bzw. OpenAlex.

### 2610.33103: Prospect Theory in Large Language Models

- Umfang: 11 Studien / 102 Parameterschaetzungen
- Auswertung: Random-Effects (REML, Knapp-Hartung), Meta-Regression, Leave-one-out
- Ergebnis im Paper: Loss Aversion 1,26 [1,06; 1,46] gegen Human-Benchmark 1,96
- Zugang: 10 von 11 belegt, 1 Masterarbeit ohne oeffentliche Kopie

| Primaerstudie | Ort (OpenAlex) | offene Kopie | Host der offenen Kopie |
|---|---|---|---|
| Ross, Kim & Lo 2024 (COLM) | SSRN Electronic Journal | ja | arXiv |
| Jia et al. 2024 (NeurIPS) | neural information processing systems | ja | neural information processing systems |
| Hartley et al. 2025 (ACL Findings) | Findings of the Association for Computational Linguistics: A | ja | Findings of the Association for Computat |
| Corazzini et al. 2025 | Decision and Gender Biases in Large Language Models: A Behav | ja | arXiv |
| Wang R. et al. 2025 | Rethinking Prospect Theory for LLMs: Revealing the Instabili | ja | arXiv |
| Wang Z. et al. 2025 | Developmental trajectories of decision making and affective  | ja | arXiv |
| Liu et al. 2025 (EMNLP) |  | ja | ACL Anthology |
| Ge, Zhang & Vorobeychik 2026 | Mind the (DH) Gap! A Contrast in Risky Choices Between Reaso | ja | arXiv |
| Yee & Koh 2026 | Calibrating Behavioral Parameters with Large Language Models | ja | arXiv |
| Waisman 2026 (Masterarbeit) |  | nicht belegt | - |
| Yechiam & Tarabeih 2026 | Mimicry without understanding: the origins of decision bias  | ja | arXiv |

Davon 1 Eintrag im zweiten Durchgang belegt (siehe
`oa_nachpruefung.json`): erster Versuch lief in ein Rate-Limit bzw.
fand den Titel nicht; der Nachweis stammt aus arXiv-API bzw. OpenAlex.

### 2306.15369: A Meta-analytical Comparison of Naive Bayes and Random Forest for Software Defect Prediction

- Umfang: 5 Studien
- Auswertung: Random-Effects, standardisierte Mittelwertdifferenz
- Ergebnis im Paper: SMD -0,07 [-0,39; 0,26] (Precision)
- Zugang: nur 2 von 5 offen, als Benchmark unbrauchbar

| Primaerstudie | Ort (OpenAlex) | offene Kopie | Host der offenen Kopie |
|---|---|---|---|
| S1 Alazzam, Alsmadi & Akour 2017 | International Journal of Data Analysis Techniques and Strate | nein | - |
| S2 Kakkar & Jain 2018 |  | nicht belegt | - |
| S3 Bowes, Hall & Petric 2018 | Software Quality Journal | ja | Software Quality Journal |
| S4 Ali, Iqbal & Aftab 2019 | International Journal of Advanced Computer Science and Appli | ja | International Journal of Advanced Comput |
| S5 Khakhar & Dubey 2020 |  | nicht belegt | - |

## 3. Weitere Informatik-Kandidaten (nicht einzeln geprueft)

Diese Arbeiten sind echte Meta-Analysen mit Informatikbezug, ihr Studienzugang
wurde aber nicht Studie fuer Studie geprueft. Bei den grossen k ist ein
vollstaendig offener Pool unwahrscheinlich (Zeitschriftenmix, Verlags-pdfs).

| arXiv-ID | Titel | k (Abstract) | Feld |
|---|---|---:|---|
| 2003.03033 | What is the State of Neural Network Pruning? | 81 | ML-Methodenuebersicht |
| 2407.16895 | (Unfair) Norms in Fairness Research | 139 | Fairness-Forschung |
| 2504.12529 | Is Trust Correlated With Explainability in AI? | 90 | XAI/HCI |
| 2507.11571 | Data-Driven Meta-Analysis ... Sensor-Based Gait Age Estimation | 9 | Sensorik/ML |
| 2509.09728 | Meta-analysis on ML language models for sentiment analysis | 20 | NLP, Zeitschriftenmix |
| 2601.07648 | What Are We Measuring in NLG? | 171 | NLG-Evaluation |
| 2604.05766 | The LLM Effect on IR Benchmarks | 143 | IR |
| 2605.04779 | Meta-analysis: generative AI on productivity and learning in pro | 27 | SE-Bildung |
| 2607.24749 | Game AI Not Fun? Scoping Review and Meta-Analysis | 20 | Game AI |
| 2409.12183 | To CoT or not to CoT? | 110 Papiere | Reasoning |

## 4. Grenzen

- Offener Zugang wurde ueber arXiv-API und OpenAlex (`is_oa`, `best_oa_location`)
  belegt, **nicht** durch Herunterladen jeder Primaerstudie. Verlags-Hosts
  wurden policy-konform nicht automatisch abgerufen.
- `is_oa` von OpenAlex kann auf einer Preprint-Kopie beruhen (Beispiel: die
  Zeitschriftenfassung von S4 ist Abo, die PsyArXiv-Kopie offen). Fuer die
  Frage "Primaertext lesbar" ist das ausreichend, fuer "Verlagsfassung frei" nicht.
- Waisman (2026), Masterarbeit am Technion, liess sich weder in OpenAlex noch
  ueber die Technion-Repositorien finden. Sie bleibt die einzige Luecke bei
  2610.33103 und wurde nicht ersetzt oder geschaetzt.
- Die k-Zahlen stammen aus den Volltexten, nicht aus den Abstracts.

## 5. Reproduktion

```
PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --entdecken --max 250
PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --shortlist
PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta.py --laden <ids...>
PYTHONIOENCODING=utf-8 python scripts/oa_check_studies.py \
    --studien data/meta_nachbau/arxiv_cs_meta/studien_2512.01431.json \
    --aus data/meta_nachbau/arxiv_cs_meta/oa_2512.01431.json
PYTHONIOENCODING=utf-8 python scripts/arxiv_cs_meta_report.py
```
