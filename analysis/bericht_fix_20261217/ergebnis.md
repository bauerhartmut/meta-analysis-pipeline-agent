# Bericht- und Validierungsfixes (17.12.2026)

Anlass: Kritik am Bericht von Lauf 3 Schlafqualität (`20261216_142219`):
RCT-/2×2-Sätze im Korrelationsbericht, PRISMA-Fluss nicht nachvollziehbar,
Status `blocked`, obwohl kein gepoolter Wert betroffen war. Alles offline,
ohne Netzlauf; die Laufdaten selbst wurden nicht verändert.

## 1. Release-Gate an den Designpfad gekoppelt (fa64296)

**Befund:** Alle 9 Blocker (`poolable_quote_text_missing`) betrafen Zeilen,
die das Zieltor schon verworfen hatte. 7 davon sind beta-Zeilen aus
PMC12235964, 1 ist eine Outcome-Abweichung aus PMC12235964, 1 eine aus
PMC12482486. Allen fehlt der Textbezug (`source_text_id` leer). Die
Validierung hat Poolbarkeit nur am Store gemessen (se da, nicht strittig).
Zieltor-Verwerfungen stehen nicht in `rejection_reason`.

**Änderung:** `run_validation(db, live_ids)`. Fehlender Text blockiert nur
noch bei Zeilen, die Zieltor, Armprüfung und Freigabe passiert haben. Ohne
`live_ids` gilt die alte Regel. `quote_mismatch` blockiert weiter immer. Das
gilt für beide Designpfade. Der RCT-Pfad hatte denselben Fehler, sobald sein
Zieltor Zeilen verwirft.

**Nachweis** (`gate_nachweis.py`/`.json`, Kopie von Lauf 3, Erwartung vorher
notiert):

| Regel | Status | Blocker | Warnungen |
|---|---|---|---|
| alt (Store) | blocked | 9 | 31 |
| neu (Designpfad) | needs_review | 0 | 40 |

## 2. Korrelationsbericht ohne RCT-/2×2-Sätze (a12ad8b)

Im Beobachtungspfad gilt jetzt für diese Teile die Fassung mit Korrelation r
und n statt Armen und Ereigniszahlen:
- Herkunft, Hintergrund, Methoden
- Ein- und Ausschlusskriterien
- Modell: der 2×2-Absatz entfällt, statt „gilt nicht“ zu sagen
- PRISMA-Labels
- Tabelle 1 und 2 (n, r, Fisher-z)
- Audit-Tabelle mit atanh(r)-Nachrechnung
- Stärken, Limitationen (neu auch: Zusammenhang statt Wirkungsrichtung) und
  Abschnitt 8

Die PICO-Zeile heißt „Exposition“. Gatekeeper- und metafor-Bericht folgen
dem Design ebenso.

**Prüfung** (`golden.py`): Alle 5 RCT-Läufe ergeben vor und nach der
Änderung bytegleiche Manuskripte und Audit-Tabellen. Im Bericht von Lauf 3
steht außerhalb der Literaturtitel kein „2x2“, „randomisiert“, „Ereignis“,
„Armzahl“, „ln(OR)“ oder „Hedges“ mehr.

## 3. PRISMA-Fluss mit Rechenprobe (897e721, korrigiert im Folgecommit)

Lauf 3 **vorher**: 477 − 87 ≠ 113, 58 → 50 ohne Grund. Außerdem stand
„Identifizierte Datensätze“ doppelt im Fluss.

Lauf 3 **nachher**:

| Stufe | Anzahl |
|---|---|
| Treffer Primärabfrage | 218 |
| Treffer Synonymabfrage | 259 |
| Identifizierte Datensätze (beide Abfragen) | 477 |
| Nicht exportiert (Exportgrenze je Abfrage) | 277 |
| Exportiert aus beiden Abfragen | 200 |
| Davon dieselbe Publikation (PMCID/DOI) | 87 |
| Nach Deduplizierung | 113 |
| Auf Titel/Abstract gescreent | 113 |
| Ausgeschlossen auf Titel/Abstract | 2 |
| Kein freier Volltext (kein PMCID oder Volltext leer) | 2 |
| Volltexte lokal geprüft | 109 |
| Ausgeschlossen im Volltext: keine gedruckte Korrelation | 51 |
| Mit gedruckter Korrelation | 58 |
| Ausgeschlossen nach Relevanzregel (Übersichtsarbeit oder aggregierte Einheit) | 2 |
| Nach Volltextprüfung geeignet | 56 |
| Nicht gelesen: Obergrenze der Studienzahl (Relevanzrang) | 6 |
| Eingeschlossen und gelesen | 50 |
| Ohne Effektzeile in der Lauf-DB | 11 |
| Alle Zeilen am Zieltor verworfen | 18 |
| Zeile am Plausibilitätsgate oder ohne Freigabe verworfen | 1 |
| Mit poolbarer Korrelation | 20 |
| Gepoolt | 20 |

Rechenprobe: alle 5 unabhängig prüfbaren Übergänge gehen auf.

**Korrektur zu 897e721.** Die erste Fassung meldete „alle 6 Übergänge gehen
auf“. Zwei davon waren aber Zirkelschlüsse:
- Volltext → geeignet folgt aus dem Gatekeeper per Definition.
- „Keine Zeile erreichte das Zieltor“ war als Restgröße definiert, also war
  auch Einschluss → Pool erfüllt.

Jetzt gilt:
- Der erste Übergang zählt nicht mehr als Probe.
- Quellen ohne Effektzeile werden unabhängig gezählt, als Eingeschlossene
  minus `prisma.effects_with_source`. Auf der Kopie von Lauf 3 geprüft: Alle
  39 Quellen mit Zeilen gehören zu den 50 eingeschlossenen.
- Die unabhängige Zählung gilt nur, wenn der Gatekeeper den Einschluss
  festgelegt hat und die DB-Zahl den Einschluss nicht übersteigt. Sonst steht
  dort „als Differenz“, und der Übergang zählt nicht.
- Negative Zählwerte werden nie gedruckt.
- Neu ist die Stufe „Alle Zeilen in der Armprüfung entfernt“ (RCT-Pfad,
  Abschnitt 2.3a).
- Im RCT-Pfad heißt die Obergrenze „Rangfolge“, weil dort nicht nach Relevanz
  sortiert wird.

**Dabei gefunden:**
- Der alte Bericht zählte 58 geeignete Studien, der Lauf selbst 56
  (`lauf_ergebnis.json`). Die 2 Übersichtsarbeiten sind nach der
  Relevanzregel nicht geeignet.
- „Kein freier Volltext“ umfasst einen Eintrag ohne PMCID und PMC10661443
  mit leerem XML-Volltext. Die Lauf-DB nennt nur den ersten als Grund.
- Zwei IQ-Offline-Proben tragen Gatekeeper-Listen ohne `vorpruefung`. Daraus
  wurden bisher stillschweigend Nullen; jetzt steht dort „nicht erfasst“.

Die Rechenprobe steht in jedem Bericht und benennt jeden Übergang, der nicht
aufgeht. Bei allen 10 Läufen ändert sich nur Abschnitt 3.1. Ergebnis je Lauf:

| Lauf | unabhängig prüfbar | gehen auf | Lücke |
|---|---|---|---|
| schlafqualitaet 20261216_142219 | 5 | 5 | - |
| schlafqualitaet 20261216_120450 | 5 | 5 | - |
| IQ 20261215_115030 | 5 | 5 | - |
| dexmedetomidin 20261213_214816 | 5 | 5 | - |
| ondansetron 20261213_121059 | 5 | 4 | 1 Quelle |
| autonom_e2e_20261210 | 3 | 2 | 1 Quelle |
| IQ zieltor_v2, IQ review2, eigene_meta, repro_e2e | 0 | - | keine Stufe vollständig erfasst |

**Ursache der beiden Lücken** (geprüft auf DB-Kopien, nur lesend):
- ondansetron, PMC4124476: 25 Zeilen, alle schon vor dem Zieltor mit „kein
  Effektwert gelesen“ verworfen.
- autonom_e2e, PMC9984261: 2 Zeilen, ebenso verworfen.

Diese älteren Läufe schreiben solche Vorab-Verwerfungen nicht in
`verworfen_ziel`; Lauf 3 tut es (3 Zeilen „kein Effektwert gelesen“). Die
Lücke ist echt und bleibt im Bericht benannt. Es gibt keine Sammelzeile, die
sie verdeckt.

## Grenzen

- Die gespeicherten Berichte der alten Läufe werden nicht neu geschrieben.
  Die Fixes wirken beim nächsten Lauf oder bei erneutem
  `schreibe_manuskript`.
- Das Gate stützt sich auf die gepoolten Zeilen. Eine Zeile, die ein Mensch
  in der Review verworfen hat, kann nicht mehr blockieren. Das ist gewollt:
  Sie ist nicht im Pool.
