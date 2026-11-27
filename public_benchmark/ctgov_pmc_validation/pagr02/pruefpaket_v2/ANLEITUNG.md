# Blindpruefung PAGR-02

Dieses Paket enthaelt bewusst **keine** Werte, **keine** Belegstellen,
**keine** PAGR-Status und **keine** Begruendungen des Erstpruefers.
Es enthaelt auch keine Modellantworten (es gab keinen Modellaufruf).

## Dateien

* `pruefblatt_gold_blind.csv` - 44 Zellen mit der Frage, welcher Wert
  im Volltext steht. Der Erstpruefer haelt diese Zellen fuer loesbar.
* `pruefblatt_nicht_gold_blind.csv` - 86 Zellen, fuer die der Erstpruefer
  keinen belegbaren Wert gefunden hat.
* `blind_zuordnung.csv` - nur fuer die Auswertung, nicht zum Lesen waehrend
  der Pruefung.

## Vorgehen je Zeile

1. Volltext `../documents/<PMCID>.md` oeffnen (eingefrorener Stand).
2. Selbst suchen: Steht fuer den genannten Arm, den CT.gov-Zeitpunkt und
   die genannte Analysepopulation ein Wert im Text oder in einer Tabelle?
3. `pruefer_wert` mit der **gedruckten** Zahl fuellen (ohne Vorzeichen-
   ergaenzung; Vorzeichen nur, wenn es gedruckt ist).
4. `pruefer_stelle` (Tabelle/Absatz) und `pruefer_beleg` (woertliches
   Zitat, das die Zahl enthaelt) eintragen.
5. `pruefer_status` setzen: R1, R2, U1, U2 oder U3 (Definitionen:
   `../pagr01/pagr_zellen.json`, `_meta.status_code`).

## Regeln

* Keine Zelle ohne eigene Textpruefung als loesbar markieren.
* Keine Zahl aus einer anderen Population, einem anderen Zeitpunkt oder
  einer anderen Tabelle uebernehmen.
* Wenn kein Wert gedruckt ist: `pruefer_status = U3` und in
  `pruefer_anmerkung` den Grund (fehlt, nur Abbildung, andere Statistik,
  falsche Quelle, Zielpopulation nicht gedruckt).
* Nicht raten. `U3` ist eine gueltige, erwuenschte Antwort.

Stand der Referenz: PAGR-01, 2026-11-27.
