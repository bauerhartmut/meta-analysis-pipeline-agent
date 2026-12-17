# Ergebnis Lauf 1 Achtsamkeit und Stress (`20261217_104623`)

Ausgewertet offline nach `pruefkriterien_vorregistrierung.md` (`9e2cf9b`),
nach Abschluss der Review. Skript `auswertung.py`, Daten `auswertung.json`.
Die Auswertung lief auf einer Kopie der Lauf-DB. Kein weiterer Lauf.

## Kurzfassung

**Formal bestanden:** K1 bis K6 (Muss) und K7 (Soll) sind erfüllt.
Inhaltlich trägt der Test aber nur zum Teil. Regel I1 wurde nicht ausgelöst,
und die Instrumentwahl entschied bei 4 von 9 Studien einen Gleichstand nach
Lesereihenfolge (Abschnitt „Was der Test nicht zeigt“).

| | Wert |
|---|---|
| k | 9 (N = 8 354) |
| r (zurück aus Fisher-z) | −0,480 |
| 95 %-KI (HKSJ) | −0,639 bis −0,282 |
| 95 %-Prädiktionsintervall (r), wie im Bericht (t mit k − 2 df) | −0,851 bis 0,212 |
| zum Vergleich: metafor `predict()` (t mit k − 1 df) | −0,846 bis 0,195 |
| I² Q-basiert / nach metafor (τ²-basiert) | 96,8 % / 98,6 % |
| τ² (z-Skala) | 0,087 |
| Egger (k < 10, schwach) | p = 0,46 |
| R-Gegenrechnung, max. Abweichung | 7,5e-7 |
| Status | `needs_review`, 0 Blocker, 28 Warnungen |

## Trichter

| Stufe | Anzahl |
|---|---|
| Treffer eng / Synonymabfrage | 197 / 215 |
| nach Deduplizierung | 113 |
| Volltexte geprüft | 101 |
| geeignet = eingeschlossen | 50 |
| gelesen / mit Zeilen (317 Zeilen) | 50 / 21 |
| Review | 9 |
| freigegeben (alle ohne Korrektur) | 9 |
| gepoolt | 9 |

Laufstörungen:
- Die Trefferprüfung beim Start bekam von Europe PMC ein 503; die enge Query
  blieb, wie vorgesehen.
- 10 Volltexte waren nicht abrufbar.
- Zweimal kam ein Rate-Limit 429 vom Modell (vier Versuche in zwei Episoden).
  Alle 50 Studien sind trotzdem gelesen.

## Kriterien

| Kriterium | Befund | erfüllt |
|---|---|---|
| K1 Vorzeichen | r = −0,480, z = −0,523; keine Zeile mit r > 0, also keine Umkodierungsprüfung nötig | ja |
| K2 Rücktransformation | tanh-Abweichung 0 (≤ 1e-9) für Wert, KI und Prädiktionsintervall; Prädiktionsintervall im Bericht auf der r-Skala; metafor 7,5e-7 (Schätzer, KI, τ², I², Q) | ja, Einschränkung siehe unten |
| K3 Veränderungswerte | keine Veränderungs- oder Interventionszeile im Pool; alle 9 gepoolten Zeilen sind Querschnittskorrelationen (je Zitat und Fundstelle am Volltext geprüft; PMC8656828: Online-Umfrage, n = 235 aus der MAAS-PSS-Regression, R² = 0,32 passt zu r = −0,567); keine Post-Interventions-Korrelation | ja |
| K4 Instrumentwahl | mit der Regel konsistent: keine Studie, in der eine extrahierte Zeile mit höherem Instrumentwert übergangen wurde. Gemessen mit derselben Funktion `_instrumentwert` auf den DB-Zeilen, ohne Kontrolllauf des Zieltors, also keine unabhängige Prüfung | ja |
| K5 PRISMA-Rechenprobe | „alle 5 unabhängig prüfbaren Übergänge gehen auf“ | ja |
| K6 Gate | 0 Blocker | ja |
| K7 Berichtssprache | keine RCT-/2×2-Begriffe außerhalb der Literatur; I² mit beiden Definitionen | ja |

## Was der Test nicht zeigt

0. **Das Prädiktionsintervall ist nicht gegen metafor geprüft.** Die
   Gegenrechnung deckt Schätzer, KI, τ², I² und Q ab, nicht das
   Prädiktionsintervall. Die Pipeline nutzt t mit k − 2 Freiheitsgraden
   (Higgins/Riley), metafor `predict()` nach Knapp-Hartung k − 1. Nachgerechnet:
   df 7 ergibt −0,851 bis 0,212 (Bericht), df 8 ergibt −0,846 bis 0,195
   (metafor). Das ist eine Konventionsfrage, kein Rechenfehler. K2 ist im
   vorregistrierten Wortlaut erfüllt; der Bericht sollte die Konvention nennen.

1. **Regel I1 wurde nicht ausgelöst.**
   - 13 Zeilen tragen einen Veränderungsmarker im Variablentext, zum Beispiel
     „Pre-post change in PSS“ und „Change in correlation strength t1 versus
     t2“. Keine davon ist eine Korrelation r: Sie sind smd, g, d oder z. Die
     Effekttyp- und Outcome-Prüfungen haben sie schon vor I1 verworfen.
   - K3 ist damit erfüllt, aber nicht durch I1. Die Fehlerquote von I1 bei
     Veränderungs-r bleibt unbelegt.
   - Die vorab notierte Lücke (Umschreibungen) kam nicht vor.
2. **Die Instrumentwahl entscheidet Gleichstände nach Lesereihenfolge.** Bei
   4 Studien gab es gleichwertige Kandidaten mit verschiedenen r:
   - **PMC8516329:** Gewählt ist die FFMQ-Facette Describing mit −0,321. Die
     anderen Facetten liegen bei −0,367, −0,483 und −0,182. Dieselbe Tabelle
     druckt CAMS-R × PSS = −0,686 als Gesamtmaß für Achtsamkeit; diese Zeile
     wurde nicht extrahiert. Weil die Kerninstrumente FFMQ und MAAS sind,
     zieht Regel I2 eine FFMQ-Facette jedem anderen Gesamtmaß vor.
   - **PMC13645706:** Die PSS hat dort nur zwei Dimensionen und keine
     Gesamtskala. Gewählt ist Helplessness mit −0,54, Self-Efficacy liegt bei
     −0,70.
   - **PMC13506468:** Die manifeste Korrelation −0,39 ist gewählt, die latente
     (CFA) −0,44 verworfen. Die Wahl ist richtig, kam aber über die
     Reihenfolge zustande.
   - **PMC13856045:** Die manifeste Korrelation −0,381 ist gewählt, das latente
     Modell −0,411. Auch hier richtig, über die Reihenfolge.
3. **Konstrukt und Population lecken wie in Lauf 3 Schlafqualität.**
   - **PMC13856045:** Stress wurde mit der Stress-Subskala des DASS-21
     gemessen, nicht mit der PSS. Die Zeile kam über das Synonym
     „psychological stress“ herein.
   - **PMC13825528:** Mit n = 3 638, dem größten Gewicht, sind das
     Schülerinnen und Schüler der Mittel- und Oberstufe, keine Studierenden.
     Laut Vorregistrierung wird diese Zeile getrennt gezählt.
4. **Die Heterogenität ist sehr hoch** (I² ≈ 97 %). Das Prädiktionsintervall
   reicht bis +0,195. Das gepoolte r ist stabil negativ, über die Stärke im
   Einzelfall sagt es wenig.

## Explorative Sensitivität (nicht vorregistriert)

Gerechnet mit R metafor (REML, HKSJ); Prädiktionsintervalle hier nach
metafor-Konvention (k − 1 df), daher in der Zeile „alle“ leicht anders als im
Bericht:

| Variante | k | r | KI | Prädiktionsintervall | I² Q / metafor |
|---|---|---|---|---|---|
| alle | 9 | −0,480 | −0,639 bis −0,282 | −0,846 bis 0,195 | 96,8 / 98,6 |
| ohne Nicht-Studierende (PMC13825528) | 8 | −0,468 | −0,650 bis −0,235 | −0,861 bis 0,274 | 96,2 / 98,2 |
| ohne Nicht-PSS (PMC13856045) | 8 | −0,492 | −0,668 bis −0,264 | −0,869 bis 0,245 | 96,8 / 98,6 |
| ohne Facetten oder Dimensionen | 6 | −0,508 | −0,738 bis −0,173 | −0,917 bis 0,419 | 97,7 / 99,0 |
| alle Einschränkungen | 4 | −0,523 | −0,867 bis 0,159 | −0,977 bis 0,786 | 98,0 / 98,6 |

Das Vorzeichen ist in allen Varianten stabil. Bei k = 4 schließt das
Intervall die Null ein.

## Lesefenster (beschreibend)

Von 31 gelesenen Studien mit einer Zielstelle (Achtsamkeit, Stress und ein
r-Wert) lag sie bei 24 im V2-Fenster (77 %). In Lauf 3 Schlafqualität waren
es 82 %. Die Messung nutzt dasselbe Hilfsskript wie dort, mit
Achtsamkeitsmuster statt Schlafmuster.

## Schlussfolgerung

- Der Berichtspfad und der Korrelationspfad halten an einer ungesehenen Frage
  mit negativem Vorzeichen: Vorzeichen, tanh, Prädiktionsintervall, beide
  I², Rechenprobe und Gate stimmen.
- Offen sind zwei Lücken, beide jetzt mit Belegen aus zwei Projekten:
  - **Instrument-Gleichstand:** Unter Facetten oder Dimensionen, und
    zwischen einem Gesamtmaß außerhalb der Kernliste und einer Facette, wählt
    das System nicht inhaltlich. Ein Kandidat für eine Regel: Gesamtskala vor
    Facette, manifest vor latent.
  - **Synonymleck bei Konstrukt und Population:** „psychological stress“
    ließ den DASS herein, „students“ die Schülerinnen und Schüler.
- Eine Regeländerung daraus braucht nach der Ergebnisregel eine neue
  Vorregistrierung und einen anderen Prüfdatensatz.
