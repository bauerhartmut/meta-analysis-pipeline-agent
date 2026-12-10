# Gutachterbericht: automatischer Metaanalyse-Audit

**Manuskript:** `data/meta_nachbau/fremd_audit_20261210/manuskript.md`

**Quelle der Behauptungen:** Modellaufruf

## Zusammenfassung

- Geprüfte Primärstudien: **6**
- davon vollständig verifiziert: **0**
- Kritische Befunde: **2**
- Hinweise: **0**
- Nicht prüfbar: **6**
- Behaupteter Pool: g = fehlt; nachgerechnet: g = fehlt (k = 0)
- R-Gegenrechnung: nicht gerechnet (weniger als zwei verifizierte Zeilen)

## 1. Kritische Befunde (Major)

| Pruefung | Studie | Befund |
|---|---|---|
| Volltext | Zhu, Youzhuang, 2026 | Kein Volltext im Verzeichnis: weder ueber den PMCID (fehlt) noch ueber die Autoren im Volltextkopf zuzuordnen. |
| Anzahl gepoolter Studien | - | Manuskript nennt k = 3, verifiziert sind k = 0. |

## 2. Hinweise und Abweichungen (Minor / Needs Review)

Keine Befunde.

## 3. Verifizierte Befunde

| Studie | PMCID | E1/n1 | E2/n2 | g (Manuskript) | g (nachgerechnet) | Span | Vergleich | Status |
|---|---|---|---|---|---|---|---|---|
| Jiamin Ma, 2023 | PMC10318106 | fehlt/31 | fehlt/31 | fehlt | fehlt | fehlt | ok | nicht verifiziert |
| Chao-Bang Ma, 2024 | PMC11609288 | fehlt/130 | fehlt/130 | fehlt | fehlt | fehlt | ok | nicht verifiziert |
| Zhu, Youzhuang, 2026 | - | fehlt/186 | fehlt/186 | fehlt | fehlt | fehlt | verletzt | ohne Volltext |
| Cuifang Huang, 2024 | PMC11495772 | fehlt/108 | fehlt/101 | fehlt | fehlt | fehlt | ok | nicht verifiziert |
| Honglin Fu, 2025 | PMC12335161 | fehlt/53 | fehlt/53 | fehlt | fehlt | fehlt | ok | nicht verifiziert |
| Zhaojun Jing, 2024 | PMC10943442 | fehlt/44 | fehlt/43 | fehlt | fehlt | fehlt | ok | nicht verifiziert |

Ein Befund gilt als verifiziert, wenn die Rohzahlen zeichengleich im Volltext stehen, das Vergleichs-Gate sie durchlässt und die Nachrechnung den genannten Wert bestätigt.

### Bestätigte Kennzahlen

- **PRISMA-Arithmetik:** gescreent - ausgeschlossen = Volltexte stimmt (18).
- **PRISMA-Arithmetik:** Volltexte - kein Volltext = eingeschlossen stimmt (6).

## 4. Nicht prüfbar

- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Rohzahlen: Das Manuskript nennt keine vollstaendige 2x2-Tafel fuer diese Studie.
- Pool-Vergleich: Pool, KI und Heterogenitaet werden nicht gegeneinander gestellt: die Zahl der verifizierten Studien weicht ab (k = 0 gegen 3).

## 5. Methode

Der Audit liest die behaupteten Zahlen aus dem Manuskript, sucht jede Rohzahl im Volltext und verlangt einen zeichengenauen Span (`fulltext[start:end] == quote`). Die Doppellektüre läuft über denselben Extraktor wie die Manuskripterstellung. Gerechnet wird ausschließlich aus verifizierten Rohzahlen: ln(OR) mit Haldane-Anscombe bei Nullzellen, Hedges' g über `meta/convert.py`, Pooling mit REML und Hartung-Knapp-Sidak. Nichts wird geschätzt; fehlt ein Wert, steht das als nicht prüfbar im Bericht.

