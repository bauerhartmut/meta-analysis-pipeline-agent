# P6-Nachtrag (Zellen) und Ankerlauf (20 SE-Anker)

Zwei Schritte: erst die Zählebene sauber stellen, dann die Anker vierdimensional
prüfen. Beides read-only; Gold, Scorer und V2.0 bleiben unberührt.

## 1. P6-Nachtrag: Zellen statt Bindungen

`zuordnung/zellidentitaet.py` fasst gebundene Zuordnungen je Rasterzelle
zusammen. Es ändert **keinen Status** – es zählt anders und weist Konflikte aus.

Schlüssel: `record_id | Dokument | Tabelle | Zeile | Spalte` (ohne Position im
Zelltext).

| Regel | Umsetzung | Prüfung |
| --- | --- | --- |
| keine inhaltliche Deduplizierung | Zeile und Spalte im Schlüssel | zwei Zellen mit gleichem Wert bleiben getrennt (Test) |
| keine Vermischung von Records | `record_id` im Schlüssel | derselbe Rasterplatz in zwei Records = zwei Zellen (Test) |
| keine stille Auswahl | `status=konflikt` bei >1 Arm/Outcome/Zeitpunkt | Konfliktfall als Test, keine Auswahl |

**Ergebnis (P6-Stand):**

| Kennzahl | Wert |
| --- | --- |
| gebundene Zuordnungen | 32 |
| eindeutige Zellen | **17** |
| Zellen mit mehreren Bindungen | 13 |
| Bindungen je Zelle | 1,88 |
| Zellen im Konflikt | **0** |

Fast die Hälfte der 32 Bindungen war also Doppelzählung derselben Zelle
(mehrere Zahlen in einem Zelltext). Für jede Trefferquote ist 17 die richtige
Zahl, nicht 32. Konflikte gibt es keine: keine Zelle beansprucht zwei
verschiedene Arme, Outcomes oder Zeitpunkte.

## 2. Ankerlauf: 20 SE-Anker, vier Bedingungen

Bedingungen je Anker: Zahl innerhalb der Rundungstoleranz (halbe Einheit der
letzten gedruckten Stelle, z. B. 0,005 bei „0,13"), richtiger Arm, richtiges
Outcome (Record-Outcome aus dem Kontext), Zeitpunkt strukturell belegt.

| Dimension | Treffer |
| --- | --- |
| Zahl als Kandidat im XML vorhanden | **20 / 20** |
| Zahl gebunden | 0 / 20 |
| Arm korrekt | 0 / 20 |
| Outcome korrekt | 0 / 20 |
| Zeitpunkt strukturell belegt | 0 / 20 |
| **vollständig getroffen** | **0 / 20** |
| falsch gebunden | **0** |
| mehrdeutig | **20** |
| nicht gebunden (Zahl fehlt) | 0 |
| eindeutige Ankerzellen | 0 |

Das ist derselbe Befund wie in P2, jetzt präziser: Die Anker scheitern **nicht**
an fehlenden Zahlen – alle 20 Prüfwerte stehen als Kandidat im XML –, sondern
an der Bindung. Für jeden Anker gibt es Kandidaten (6 bis 42 je Prüfwert), und
keiner davon ist `bound`; alle 20 Fälle sind mehrdeutig. Falsch gebunden ist
keiner, was die Fehlgriffquote bei 0 hält, aber der Recall bleibt 0.

## 3. Was das für die 32 Bindungen heißt

Keine der 32 Bindungen (17 Zellen) liegt auf einer Ankerzelle. Die Anker sind
damit **nicht** der Beleg, dass diese Bindungen die richtigen Datenpunkte
beschreiben – sie berühren sie gar nicht. Was P6 gezeigt hat, bleibt gültig
(jede Bindung folgt lokal aus ihrer Zeile), aber es ist eine strukturelle, keine
inhaltliche Validierung.

## Grenzen

1. **Zeitpunkt ist nicht referenzgeprüft.** Die Ankerdatei nennt keinen
   Messzeitpunkt. Die Dimension zählt nur „strukturell belegt"; das steht so im
   JSON (`zeitpunkt_referenz: null`).
2. **Ankerprüfung filtert nach Dokument, nicht nach Record.** Bewusst
   großzügig: Wenn ein Wert irgendwo im Dokument gebunden wäre, gälte der Anker
   als getroffen. Die 0 ist damit eine Obergrenze, keine strenge Messung.
3. **20 Anker sind eine kleine, bekannte Menge.** Auch ein gutes Ergebnis wäre
   kein Generalisierungsnachweis; hier ist es ohnehin 0.
4. **Die Mehrdeutigkeit ist der Blocker, nicht die Extraktion.** Warum die
   Kandidaten mehrdeutig sind (Arm, Outcome, Kennzahl, Zeile), sagt dieser Lauf
   nicht – dafür braucht es die Einzelfallsezierung.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_p6/v22p_06b_zellen.py
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_anker/v22p_07_anker.py
python -m pytest public_benchmark/tests -q
python scripts/pruefe_report_patch.py
```

Artefakte: `v22p_p6/v22p_06b_zellen.json`, `v22p_anker/v22p_07_anker.json`
(mit Einzelfallliste und XML-Fundstellen).
