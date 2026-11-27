# Blindpruefung PAGR-01

Dieses Paket enthaelt **keine** Modellantworten (es gab keinen Modellaufruf),
**keine** Registerwerte, **keine** PAGR-Status und **keine**
Zuordnungsbegruendung des Erstpruefers. Ziel ist eine unabhaengige zweite
Pruefung der paper-anchored Goldzellen.

## Dateien

* `pruefblatt_gold.csv` — 44 Zellen mit behauptetem Wert und Belegstelle.
* `pruefblatt_nicht_gold.csv` — 86 Zellen ohne Paper-Wert mit der Begruendung des Erstpruefers.

## Vorgehen

1. Volltext unter `../documents/<PMCID>.md` oeffnen (eingefrorener Stand).
2. Belegstelle suchen (`beleg`-Spalte; Tabellenzeilen sind Pipe-Zeilen).
3. Pruefen, ob der behauptete Wert an dieser Stelle fuer **diesen Arm** und
   **diesen CT.gov-Zeitpunkt** steht.
4. `pruefer2_wert_korrekt` (ja/nein/unklar) und
   `pruefer2_arm_zeitpunkt_korrekt` (ja/nein/unklar) ausfuellen.
5. `pruefer2_status` mit R1/R2/U1/U2/U3 setzen (Definitionen in
   `../pagr_zellen.json`, Abschnitt `_meta.status_code`).
6. Fuer `pruefblatt_nicht_gold.csv` nur pruefen, ob tatsaechlich kein
   extrahierbarer Wert vorliegt; Status und Anmerkung eintragen.

## Regeln

* Keine Zelle ohne eigene Textpruefung als korrekt markieren.
* Abweichungen nicht durch Numeriknaehe begruenden, sondern durch die Stelle.
* Der Erstpruefer bleibt als Reviewer 1 gekennzeichnet; eine Bestaetigung durch
  Reviewer 2 ist keine Doppelpruefung, wenn Reviewer 2 dieselbe Person ist.

Rueckgabe: ausgefuellte CSV plus kurze Anmerkung. Die Datei
`../pagr_adjudication.py` uebernimmt die Auswertung, sobald die Spalten gefuellt
sind.
