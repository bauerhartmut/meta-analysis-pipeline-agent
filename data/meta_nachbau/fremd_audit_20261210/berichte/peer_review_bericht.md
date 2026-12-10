# Gutachterbericht: automatischer Metaanalyse-Audit

**Manuskript:** `data/meta_nachbau/fremd_audit_20261210/manuskript.md`

**Quelle der Behauptungen:** Modellaufruf

## Zusammenfassung

- Geprüfte Primärstudien: **6**
- davon direkt im Review belegt und verifiziert: **0**
- davon aus dem Primärvolltext rekonstruiert: **2**
- Kritische Befunde: **1**
- Hinweise: **4**
- Nicht prüfbar: **10**
- Behaupteter Pool: g = fehlt; nachgerechnet: g = -0.4122 (k = 2)
- R-Gegenrechnung: größte Abweichung 2.17e-06

## 1. Kritische Befunde (Major)

| Pruefung | Studie | Befund |
|---|---|---|
| Volltext | Zhu, Youzhuang, 2026 | Kein Volltext im Verzeichnis: weder ueber den PMCID (fehlt) noch ueber die Autoren im Volltextkopf zuzuordnen. |

## 2. Hinweise und Abweichungen (Minor / Needs Review)

| Pruefung | Studie | Befund |
|---|---|---|
| Rekonstruktion | Chao-Bang Ma, 2024 | Im Review nicht gedruckt; aus dem Volltext mit zwei gleichen Lesungen span-verifiziert: 11/130 gegen 14/130. |
| Rekonstruktion | Honglin Fu, 2025 | Im Review nicht gedruckt; aus dem Volltext mit zwei gleichen Lesungen span-verifiziert: 0/53 gegen 4/53. |
| Anzahl gepoolter Studien | - | Manuskript nennt k = 3; aus den offenen Volltexten sind k = 2 span-verifiziert, davon 2 aus dem Volltext rekonstruiert. Die fehlenden Studien ohne offenen Volltext sind der Grund fuer die Differenz. |
| Egger-Test | - | Egger-Test bei k = 2: unterpowert, Aussagekraft gering. |

## 3. Direkt im Review belegt und verifiziert

| Studie | PMCID | E1/n1 | E2/n2 | g (Manuskript) | g (nachgerechnet) | Span | Vergleich | Status |
|---|---|---|---|---|---|---|---|---|
| Jiamin Ma, 2023 | PMC10318106 | fehlt/31 | fehlt/31 | fehlt | fehlt | fehlt | ok | nicht verifiziert |
| Zhu, Youzhuang, 2026 | - | fehlt/186 | fehlt/186 | fehlt | fehlt | fehlt | verletzt | ohne Volltext |
| Cuifang Huang, 2024 | PMC11495772 | fehlt/108 | fehlt/101 | fehlt | fehlt | fehlt | ok | nicht verifiziert |
| Zhaojun Jing, 2024 | PMC10943442 | fehlt/44 | fehlt/43 | fehlt | fehlt | fehlt | ok | nicht verifiziert |

Ein Befund gilt als verifiziert, wenn die Rohzahlen zeichengleich im Volltext stehen, das Vergleichs-Gate sie durchlässt und die Nachrechnung den genannten Wert bestätigt.

### Bestätigte Kennzahlen

- **PRISMA-Arithmetik:** gescreent - ausgeschlossen = Volltexte stimmt (18).
- **PRISMA-Arithmetik:** Volltexte - kein Volltext = eingeschlossen stimmt (6).

## 4. Aus Primärvolltext rekonstruiert

Zahl im Review nicht gedruckt; aus dem Volltext der Primärstudie gelesen und mit zwei gleichen Lesungen span-verifiziert.

| Studie | PMCID | E1/n1 | E2/n2 | g (nachgerechnet) | Beleg |
|---|---|---|---|---|---|
| Chao-Bang Ma, 2024 | PMC11609288 | 11/130 | 14/130 | -0.1466 | / Delirium incidence, n (%) / 11(8.5) / 14(10.8) / 0.528 / |
| Honglin Fu, 2025 | PMC12335161 | 0/53 | 4/53 | -1.2452 | / POD within 72 h / 4(7.5) / 0 / 2.338 / 0.126 / |

## 5. Nicht prüfbar

- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rekonstruktion: Rohzahlen fehlen im Review und sind nicht rekonstruierbar: mehrere Tabellenzeilen fuer das Outcome (4) - Zuordnung nicht eindeutig.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rekonstruktion: Rohzahlen fehlen im Review und sind nicht rekonstruierbar: keine Tabellenzeile mit zwei Ereigniszellen und aufloesbaren Armnamen.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rekonstruktion: Rohzahlen fehlen im Review und sind nicht rekonstruierbar: keine Tabellenzeile mit zwei Ereigniszellen und aufloesbaren Armnamen.
- Pool-Vergleich: Pool, KI und Heterogenitaet werden nicht gegeneinander gestellt: die Zahl der verifizierten Studien weicht ab (k = 2 gegen 3).
- Pool-Vergleich (Skala): Review: RR 0.27 bis 0.88; aus den verifizierten Rohzahlen: OR 0.09 bis 2.54. Die Intervalle ueberlappen sich; die Skalen sind verschieden (RR gegen OR).

## 6. Methode

Der Audit liest die behaupteten Zahlen aus dem Manuskript, sucht jede Rohzahl im Volltext und verlangt einen zeichengenauen Span (`fulltext[start:end] == quote`). Die Doppellektüre läuft über denselben Extraktor wie die Manuskripterstellung. Gerechnet wird ausschließlich aus verifizierten Rohzahlen: ln(OR) mit Haldane-Anscombe bei Nullzellen, Hedges' g über `meta/convert.py`, Pooling mit REML und Hartung-Knapp-Sidak. Nichts wird geschätzt; fehlt ein Wert, steht das als nicht prüfbar im Bericht. Druckt das Review keine Rohzahlen (nur Forest Plots als Bild), liest der Audit sie aus dem Volltext der Primärstudie - erst deterministisch (Wertzeile, Kopfzeile mit Armnamen oder Legende, Prozentprobe), dann gegen die Doppellektüre. Nur wenn beide Lesungen dieselben vier Zahlen liefern und beide Spans stimmen, entsteht eine rekonstruierte Zeile.

