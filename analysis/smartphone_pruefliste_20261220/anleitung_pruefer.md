# Anleitung für die menschliche Prüfung

Es gibt zwei Listen:

- `pruefliste_22_vorgemerkt.csv`: die 22 vorgemerkten Werte
- `faelle_18_ungeklaert.csv`: die 18 ungeklärten Fälle

Zum Lesen ist `pruefbericht.md` bequemer. Eingetragen wird nur in den CSV-Dateien.

## Öffnen

Die Dateien sind UTF-8 mit Semikolon als Trennzeichen. Deutsches Excel kann Werte wie `0.250` beim Doppelklick umwandeln. Nimm deshalb **Daten > Aus Text/CSV** und stelle alle Spalten auf **Text**. Speichere wieder als CSV UTF-8.

## Je Studie

1. Öffne den Link in der Spalte `link`, am besten das PDF.
2. Suche die Stelle aus `fundstelle`. Vergleiche r samt Vorzeichen.
3. Prüfe, ob Zeile und Spalte wirklich Smartphone-Sucht und Schlaf sind, mit dem Gesamtwert der Skala.
4. Prüfe, ob n zu genau dieser Korrelation gehört. Der Hinweis steht in `n_bezug`.
5. Prüfe, ob Pearson oder Spearman ausdrücklich dasteht.
6. Prüfe die Richtung der Schlafskala. Ein hoher PSQI heißt schlechter Schlaf.
7. Lies `status_hinweis` und `probleme`.
8. Trage dein Urteil ein.

## Eintragen

| Spalte | Inhalt |
|---|---|
| `mensch_status` | `offen`, `freigegeben` oder `abgelehnt` |
| `mensch_r`, `mensch_n` | der Wert, den du selbst im Artikel gelesen hast (bei Freigabe Pflicht) |
| `mensch_name` | dein Name oder Kürzel |
| `mensch_datum` | JJJJ-MM-TT |
| `mensch_kommentar` | bei `abgelehnt` Pflicht, und bei `freigegeben`, wenn dein Wert abweicht |

- **Freigeben:** nur wenn r, n, Art, Skalen und Richtung am Original stimmen.
- **Ablehnen:** wenn der Wert nicht zur Frage passt oder nachweislich falsch ist.
- **Offen lassen:** wenn etwas nicht zu klären ist. Nicht raten.

Ändere keine anderen Spalten. Bei zwei Prüfern arbeitet jeder in einer eigenen Kopie, ohne das Urteil des anderen zu sehen. Eine KI darf hier nicht als Prüfer eingetragen werden.

## Kontrolle danach

```powershell
python analysis/smartphone_pruefliste_20261220/pruefen.py
```

Das Skript meldet fehlende Angaben und versehentlich geänderte Spalten. Eine Freigabe in der Liste startet keine Berechnung.
