# Outcome-Tor und Korrelationen: Messung und Lücken (13.12.2026)

Read-only auf einer Kopie von Lauf `20261213_203943` (Kopie in `%TEMP%`).
Kein Netzzugriff, kein Modellaufruf.

## 1. Outcome-Tor mit Messbegriffen

Neu: `literature.OUTCOME_FAMILIEN` oeffnet zu einem Oberbegriff der Frage die
Messbegriffe seiner Familie (`outcome_synonyme`). Eine Familie oeffnet sich nur
ueber ihren Ausloeser; eine Frage nach Mortalitaet oeffnet keine
Bildungsbegriffe. Kein fester Bezug auf IQ oder auf eine einzelne Frage.

Frage dieses Laufs: `outcome = academic achievement` (englisch, so wie der
Suchlauf die PICO uebergibt). Ausloeser `achievement`/`academic` oeffnet die
Familie `bildung` mit 23 Begriffen (WIAT, Key Stage, GPA, grade, math,
mathematics, reading, spelling, comprehension, literacy, numeracy,
test score, attainment, ...).

Messung an 98 gelesenen Zeilen (ohne abgeleitete 2x2-Zeilen):

| Stand | Zeilen, die das Outcome-Tor passieren |
|---|---|
| alt (nur Wortlaut der Frage) | 12 |
| neu (Wortlaut + Messbegriffe) | 48 |

Danach bleiben trotzdem 0 Kandidaten. Die restlichen Tore greifen:

| Grund | alt | neu |
|---|---|---|
| Outcome nennt nicht die Frage | 86 | 50 |
| Studie nennt keine Kontrollbedingung | 5 | 41 |
| keine Ereigniszahlen fuer beide Arme | 7 | 7 |
| Kandidaten (Zielzeilen) | 0 | 0 |

Lesart: das Outcome-Tor war ein Engpass, aber nicht der letzte. Die 36
zusaetzlich erkannten Zeilen sind Korrelationen ohne Kontrollgruppe. Kein
Outcome-Wortlaut oeffnet ein 2x2-Tor, wo keine zwei Arme gedruckt sind.

## 2. Korrelationen (`r`) poolbar machen

### Was schon da ist

`meta/pooling.py` (geschuetzt, nur gelesen) rechnet `r` bereits:

```python
if kind == "r":
    if not -1.0 <= effect <= 1.0: ... "r ausserhalb [-1, 1]"
    if n is None or n <= 3: ... "Fisher-z braucht n > 3"
    return math.atanh(effect), 1.0 / math.sqrt(n - 3.0), SCALE_Z, ""
```

Fisher-z, `SE = 1/sqrt(n-3)`, Skala `fisher_z`. Kein Patch, kein Umbau noetig.

### Was fehlt

Zwei Luecken, beide gemessen:

1. **Das Zieltor laesst `r`-Zeilen nicht durch.** `_zielzeilen` verlangt
   `events` und `events_control` je Arm. Eine Korrelationszeile hat beides
   nicht und faellt mit "keine Ereigniszahlen fuer beide Arme".
2. **Die Fallzahl fehlt in den Zeilen.** In `study_effects` dieses Laufs:

   | Feld | `r`-Zeilen mit Wert (von 61) |
   |---|---|
   | `n` | 0 |
   | `n_treatment` | 0 |
   | `n_control` | 0 |
   | `arm1_n` | 0 |
   | `n_source` (nur Herkunft) | 61, alle leer |

   Ohne `n` gibt es kein `SE_z`; `standardize` wuerde jede Zeile mit
   "Fisher-z braucht n > 3" ablehnen.

### Was noetig waere, in dieser Reihenfolge

1. Extraktion: `n` bei `effect_type = r` verpflichtend fuellen (Prompt-Regel
   wie bei den Armzahlen: nur gedruckter Wert, sonst leer + Grund). Kostet
   einen Netzlauf.
2. Zieltor: eine zweite Kandidatenart fuer `r` mit `n > 3` und ohne Arme.
   Rein lokal, testbar ohne Netz.
3. Pooling: `fisher_z` nicht mit `log_odds` in einen Pool mischen. Getrennt
   poolen, je Skala ein Ergebnis; das Manuskript nennt beide.
4. Bericht: `k` je Skala ausweisen, nie eine Gesamtzahl ueber zwei Skalen.

### Alternative ohne Extraktionslauf: sichtbar statt still

Die verworfenen Zielzeilen stehen in `analyse.json` unter `verworfen_ziel`,
mit `outcome` und Grund. Die Review-Workbench liest `refused`, nicht
`verworfen_ziel`. Eine Uebernahme der verworfenen Zielzeilen in `refused`
macht sie als Zeile mit Grund sichtbar ("Korrelation ohne Fallzahl - nicht
poolbar"). Das ist ein kleiner Umbau in der Analyseausgabe, ohne Netz und
ohne Modell. Nutzen: der Mensch sieht die 48 Zeilen und kann eine Auswahl
von Hand pruefen, statt eine leere Liste zu sehen.

### Umgesetzt (13.12.2026)

`orchestrator._verworfene_als_review` legt jede verworfene Zielzeile als
Review-Zeile an und haengt sie an `refused` an, mit `herkunft = "zieltor"`.
Der Grund wird lesbar: aus "keine Ereigniszahlen fuer beide Arme" wird bei
`effect_type = r` der Satz "Korrelation ohne Fallzahl - nicht poolbar"; das
Outcome der Zeile steht in Klammern dahinter. Die Oberflaeche zeigt damit
eine begruendete Zeile statt einer leeren Liste.

Der Gate-Zaehler bleibt getrennt (`refused_gate`), damit der Bericht nicht
zweimal zaehlt.

## 3. Werkzeuge

- `scripts/pruefe_outcome_tor.py <lauf-ordner>`: die Messung oben,
  read-only auf einer Kopie.
- Tests: `research_agent/tests/test_meta_outcome_familie.py` (8 Tests).
