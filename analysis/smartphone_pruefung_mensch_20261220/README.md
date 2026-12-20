# Menschliche Prüfung: Ablauf für die Projektleitung

Stand 2026-12-20. Noch hat kein Mensch geprüft. Alle Studien stehen auf `offen`, nichts ist freigegeben und nichts wurde berechnet.

## Gruppen

| Gruppe | Studien |
|---|---|
| Runde 1, zwei unabhängige Prüfer | 13 Kandidaten, siehe `prioritaeten.csv` |
| zurückgestellt | S13 PMC12450477, S02 PMC12937498, S11 PMC12003382 |
| mögliche Stichprobenüberschneidung | S15 PMC12522340 mit PMC12008721 |
| erst klären | S19 PMC10840536, PMC10900446, PMC11390167, PMC12900322, S30 PMC8611562 |

Der Auftrag nannte „die übrigen zehn der 13“. S13, S02 und S15 gehörten aber nie zu den 13, sondern zu den anderen 9. Deshalb bleiben alle 13 in Runde 1.

## Dateien

| Datei | Zweck |
|---|---|
| `pruefer_A/`, `pruefer_B/` | je ein Ordner zum Weitergeben: Eingabebogen, Anleitung, 13 Prüfblätter |
| `getrennt_gefuehrt/` | Prüfblätter der 9 anderen Studien, ohne Eingabebogen |
| `prioritaeten.csv` | Gruppe und Grund je Studie |
| `einfrieren.py` | prüft, dass Prüfliste und Lauf-Kopie v2 unverändert sind |
| `vergleichen.py` | Vergleich, erst wenn beide Prüfer fertig sind |

Die drei Ordner liegen nur lokal, nicht im Git. `python analysis/smartphone_pruefung_mensch_20261220/erstellen.py` erzeugt sie neu.

## Ablauf

1. Zwei Personen bestimmen und jeder nur den eigenen Ordner geben.
2. Beide Dateien `pruefer_A_fertig.json` und `pruefer_B_fertig.json` einsammeln.
3. Erst dann vergleichen:

```powershell
python analysis/smartphone_pruefung_mensch_20261220/vergleichen.py <Datei A> <Datei B>
```

Das Skript verweigert den Vergleich, solange eine Prüfung unvollständig ist.

| Ergebnis | Bedeutung |
|---|---|
| übereinstimmend geeignet | Beide antworten achtmal `ja`, lesen dasselbe, und es passt zur Prüfliste. |
| übereinstimmend nicht geeignet | Beide geben dieselben Antworten und lehnen die Studie ab. |
| ungeklärt | Jede Abweichung, jedes `unklar`, jeder Widerspruch zur Prüfliste. |

## Bei einem Konflikt

1. Keine Mehrheitsentscheidung und kein Mittelwert.
2. Beide sehen sich die Fundstelle im Original erneut an.
3. Ergebnis, Name und Datum kommen in `vergleich/vergleich.csv`.
4. Klärt das Original die Frage nicht, die Autoren anschreiben.
5. Bis dahin bleibt der Status `ungeklärt`.

Auch „übereinstimmend geeignet“ ist keine Freigabe. Eine Meta-Analyse startet erst nach ausdrücklicher Zustimmung.
