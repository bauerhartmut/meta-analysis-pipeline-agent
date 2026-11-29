# Phase A: Strategievergleich Coding-Agent / Research Agent — S004

Stand 2026-11-29. Entwicklungsfall: S004 (ANOVA-Tabellen mit M (SD)).
Alle Zahlen stammen aus `daten/phase3_msd_messung.json`,
`daten/phase2d_s004_layout.json` und den Läufen davor.

## Offenlegung vorab

Der Coding-Agent kannte beim Debuggen die Goldwerte von S004 (4,17 / 0,62),
weil sie aus dem Audit stammen. Das Modul selbst nimmt **kein** Gold
entgegen: `msd_zellen()` bekommt Layouttext und Dokumenttext, sonst nichts.
Ein Blindlauf nach Phase D ist damit möglich, aber noch nicht durchgeführt —
und das ist der Unterschied zwischen "Modul ist goldfrei" und "Leistung ist
blind gemessen". Nur das Erste ist belegt.

## Die neun Untersuchungspunkte

| Punkt | Research Agent (Ist) | Coding-Agent (getan) | Ergebnis |
|---|---|---|---|
| Dokumentenanalyse | Volltext über `pdftotext`, dann Tabellenheuristik auf Zeilen mit Zifferndichte | Zuerst Seiten mit dem gesuchten Zahlenmuster lokalisiert (`4.17` → Seite 7), dann nur diese Seite betrachtet | Seitenlokalisierung spart Arbeit, ändert aber nichts an der Lesbarkeit |
| PDF-Verarbeitung | `pdftotext -layout` → Textlayer | Zusätzlich `pypdf` `extract_text(extraction_mode="layout")` | **Der entscheidende Unterschied**: pypdf hält die Spalten, pdftotext verliert sie in dieser Tabelle |
| Tabellen | Caption öffnet Block, Zellen nur bei CI oder Effektkeyword | Caption-Erkennung repariert ("Table 2" ohne Titel), M(SD)-Paare über x-Position zugeordnet | 0 → 179 Zellen für S004 |
| Informationssuche | Promptfenster um Ergebnis-Marker | Zeilenlabel (erste Nicht-Paar-Zelle) + Tabellenlabel aus der Caption | Zeilenlabels vorhanden ("Policy Support"), Tabellenlabels Table 1–3 |
| Extraktion | Modell liest Zahlen aus dem Text | Deterministisch: Paar-Regex, x-Zuordnung, Zahl im Druckformat erhalten | 179 von 179 Zellen mit Beleg im Dokumenttext |
| Plausibilitätsprüfung | Modell + Zitatprüfung gegen Text | Zitat am **Paar** verankert, nicht an der Zeile (Layoutzeile nur 6/27 belegbar, Paar 14/22) | Jede Zelle trägt ihren eigenen Beleg |
| Berechnung | `scales.py`, d-Konversion | nicht angefasst: die Konversion bleibt Python | unverändert, 8 Tests grün |
| Fehlerbehandlung | leere Antwort = kein Fund | Armlabel nur, wenn es ein Wort ist und die Spalte überdeckt; sonst leer | 0 falsche Arme statt 17 Fragmente ("2 / Study 12") |
| Verifikation | Zitat gegen Text, 1-%-Toleranz | Belegquote je Zelle, Tests, Messung über alle vorhandenen PDFs | 16 neue Tests grün |

## Was der Coding-Agent anders macht — und was nicht

**Anders (übertragbar):**

1. *Zweiter Textlayer statt mehr Prompt.* Nicht das Budget war das Problem,
   sondern der falsche Extraktor. pypdf-Layout liefert das Raster.
2. *Zahl am Paar belegen.* Die Zitatprüfung scheiterte an der ganzen
   Layoutzeile; das Zahlenpaar steht im Text. Beleg granularer = prüfbar.
3. *Struktur vor Modell.* Was deterministisch lesbar ist, muss kein Modell
   lesen. Das spart Aufrufe und macht das Ergebnis reproduzierbar.
4. *Fragmente verwerfen.* Ein Label wie "2 / Study 12" ist kein Arm. Leer ist
   ehrlicher als falsch.

**Nicht anders (Grenze):**

Die Armzuordnung aus mehrzeiligen Köpfen gelingt auf den echten PDFs noch
nicht: 0 von 179 Zellen tragen einen Arm. Die Gruppenlabels stehen zentriert
über Spaltenblöcken; die x-Überlappung mit der einzelnen Messspalte reicht
nicht. Dafür braucht es ein Gruppenspalten-Modell (Label gilt für die Spanne
aller Spalten, die es überspannt), nicht eine gelockerte Schwelle.

## Generalisierung (Phase E, vorläufig)

| Studie | PDF vorhanden | Zellen | belegt | mit Arm |
|---|---|---:|---:|---:|
| S001 | ja | 20 | 20 | 0 |
| S002 | ja | **0** | 0 | 0 |
| S004 | ja | 179 | 179 | 0 |

S002 liefert null Zellen: dort stehen keine M(SD)-Paare, sondern
Ereignis-/Verhältnistabellen. Das Modul ist damit **nicht** als
allgemeiner Tabellenleser belegt, sondern als Leser für Mittelwerttabellen.
Für S003, S005 und S007 liegen keine PDFs im Arbeitsverzeichnis — sie sind
als Testfälle noch nicht verfügbar.
