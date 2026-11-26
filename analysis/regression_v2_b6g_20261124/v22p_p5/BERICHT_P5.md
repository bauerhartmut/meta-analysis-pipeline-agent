# P5 – p-Wert-Spalten und Armzahlprüfung

Kleiner Sicherheits-Patch auf P2/P3. Kein neuer Recall, keine neuen Formeln,
keine Änderung an Gold, Scorer oder V2.0. Ziel war, zwei konkrete
Fehlbindungstypen strukturell auszuschließen, die P4 sichtbar gemacht hat.

## Was geändert wurde

**P5a – Vergleichsspalten (`zuordnung/spaltenfilter.py`)**

| Funktion | Zweck |
| --- | --- |
| `ist_p_wert` | erkennt `p`, `p =`, `p-value`, `p control-GDM1`, `P for trend` |
| `ist_konfidenzintervall` | erkennt `95% CI`, `confidence interval` – **nicht** gesperrt |
| `spaltenart` | `p_wert` / `konfidenzintervall` / `kennzahl` / `sonstig` |
| `ist_kennzahlspalte` | N, Mean, SD, SE, Median, Range, Prozent |

Die Sperre greift in `validator.ordne`: enthält die Kopfkette eines Kandidaten
eine p-Wert-Stufe, wird die Zuordnung `unbound` mit der Begründung
„Vergleichsspalte (p-Wert): keine Arm- oder Kennzahlbindung". Sie steht am Ende
der Prüfkette und überstimmt jede Teilbindung. Konfidenzintervalle bleiben
bindbar, weil sie für die SD-Ableitung gebraucht werden.

Zusätzlich verwirft `namen._kopfzellen` p-Wert-Kopfzellen als Namenskandidaten.
Damit kann eine Vergleichsspalte nicht mehr über `teilmenge` als Arm dienen.

**P5b – Armzahl (`zuordnung/armzahl.py`)**

`pruefe_armzahl(graph, spalte, name, registerarme)` vergleicht nur Arme
**derselben Kopfstufe**: gleiche Kettenlänge wie die geprüfte Spalte,
Kennzahl- und Strukturwörter gefiltert. Ergebnis ist ein `ArmzahlBefund` mit
`ok`, `abweichung` oder `nicht_pruefbar`.

Bei Abweichung setzt `validator` die Zuordnung auf `unbound` und protokolliert
„Armzahl-Abweichung: N Tabellenarme in Kopfstufe K gegen M Registerarme". Der
Arm selbst wird **nicht** umgeschrieben – es entsteht keine neue Armzuordnung.
Der Statuskatalog von P2 bleibt vierwertig.

`ordne()` hat dafür zwei neue Parameter: `registerarme` (Default: Zahl der
übergebenen Armnamen) und `sperren` (nur für den Vorher-nachher-Vergleich,
Standard `True`).

## Ergebnis: P2 (57.250 Hypothesen, 28 Dokumente mit Zellen)

| | vorher | nachher |
| --- | --- | --- |
| unbound | 56.710 | 56.928 |
| ambiguous | 511 | 293 |
| bound | **29** | **29** |
| Mehrdeutigkeitsanteil | 0,89 % | 0,51 % |

- **4 Bindungen zurückgenommen**, alle mit demselben Grund:
  „Armzahl-Abweichung: 3 Tabellenarme in Kopfstufe 1 gegen 2 Registerarme".
- **4 Bindungen neu entstanden**, weil eine gesperrte p-Spalte vorher als
  konkurrierender Kandidat die Entdopplung mehrdeutig machte. Das ist kein
  Recall-Gewinn durch neue Heuristik, sondern ein Nebeneffekt der Sperre; er
  wird hier ausdrücklich als solcher geführt.
- **0 Bindungen an p-Wert-Spalten** – vorher wie nachher. Der Fehlertyp trat in
  P2 also nicht auf; die Sperre ist Vorsorge, kein Nachweis eines Gewinns.
- **0 CI-Spalten irrtümlich gesperrt** (44 CI-Spalten erkannt, 44 p-Spalten).

## Ergebnis: P3 (Namensauflösung, 927 Zuordnungen)

| | vorher | nachher |
| --- | --- | --- |
| bound | 181 | 181 |
| ambiguous | 430 | 430 |
| unbound | 266 | 266 |
| invalid | 50 | 50 |
| Arm Anchor Coverage | 15,58 % | 15,58 % |

Unverändert. Der in P4 benannte Fall `p control-GDM1` (PMC5976949) war bereits
vor P5 nur `ambiguous`, nicht `bound`; in der aktuellen XML-Fassung tritt die
Zelle gar nicht mehr als Kandidat auf. Der Kandidatenfilter ist damit
strukturell wirksam, ohne die P3-Zahlen zu verschieben – es gibt dort nichts
zu reparieren, was nicht schon repariert war.

## Erfolgskriterien

| Kriterium | Erwartung | Ist |
| --- | --- | --- |
| Bindung an erkannte p-Wert-Spalten | 0 | 0 |
| Bestehende P2-Bindungen | keine stille Überschreibung | 4 Verluste, jeder einzeln mit Grund |
| Armzahl-Differenzen | explizit protokolliert | 7 Tabellen, 120 Zuordnungen |
| Unbekannte Tabellenstrukturen | fail-closed | `nicht_pruefbar` → keine Bindung |
| Reproduzierbarkeit | identische Ergebnisse | zwei Läufe im Skript, gleiche Zahlen |
| Gold / Scorer / V2.0 | unverändert | unverändert |

## Grenzen

1. **Die Armzahl-Diagnose ist kein Genauigkeitsnachweis.** 120 Zuordnungen mit
   ursächlicher Abweichung sind eine Kennzahl, keine Validierung: ohne
   unabhängige Referenz ist nicht gesagt, dass die verbleibenden Bindungen
   richtig sind.
2. **`_arme_der_stufe` zählt Kopfzellen, nicht Studienarme.** Beispiel
   PMC4144850/t004: dort stehen „Control Group (N, Mean)", „Intervention Group
   (N, Mean)" und zwei ITT-Differenzspalten in derselben Stufe; die Prüfung
   zählt 4 Arme. Die Folge ist fail-closed (unbound), also unschädlich, aber die
   Zahl überschätzt die Arme.
3. **P3 bleibt unberührt.** Die eigentlich offene Frage – ob Namen an der
   richtigen Tabellenzeile hängen – ist P6, nicht P5.

## Reproduktion

```
PYTHONIOENCODING=utf-8 python analysis/regression_v2_b6g_20261124/v22p_p5/v22p_05_vorher_nachher.py
python -m pytest public_benchmark/tests -q
python scripts/pruefe_report_patch.py
```

Artefakt: `v22p_05_vorher_nachher.json` (beide Läufe, Verluste, Kriterien).
