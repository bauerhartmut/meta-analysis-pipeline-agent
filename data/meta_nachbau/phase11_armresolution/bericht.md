# Phase 11: Arm Resolution — Bericht

Design: `praeregistrierung.md`. Register: `arm_register.json`.
Ergebnis: `ergebnis.json`. **Kein Modellaufruf, 0 Tokens.**

## Ergebnis: 6 von 7 Kriterien

| # | Kriterium | Ergebnis |
|---|---|---|
| 1 | S001 Alias `Claude` → intervention | **bestanden** (Alias `claude`, über Pfad `[..., 'claude', 'm (sd)']`) |
| 2 | S002 Alias vorhanden, Kontrastspalte unresolved | **bestanden** |
| 3 | S002 Placebo bekommt `placebo` | **bestanden** (nicht comparator, nicht intervention) |
| 4 | S002 Header-Pfade 3/3 | **offen** (0/3, Begründung unten) |
| 5 | S004 Alias `AI` → intervention | **bestanden** |
| 6 | Unbekannter Alias → unresolved | **bestanden** |
| 7 | Gleiches Label, andere Rolle | **bestanden** (`AI` in S004 = intervention, in S999 = active_comparator) |

## Was das Register leistet

`arm_register.json` definiert je Studie Arme mit `arm_id`, `canonical_role`,
belegten Aliassen und Belegquelle. Es gibt **keine globale Regel**: `AI` ist in
S004 `intervention`, in der synthetischen Studie S999 `active_comparator` —
Kriterium 7 prüft genau das und besteht.

Die sechs Rollen sind umgesetzt. S002 Placebo ist `placebo` mit
`contrast_note`, kein `comparator`. Das ist der Fehler aus Phase 10, jetzt
strukturell ausgeschlossen statt per Prompt erhofft.

## Die offene Lücke: Kriterium 4

S002 bleibt bei 0/3. Die Ursache ist nicht der Resolver, sondern die
**Verschmelzung im Modelloutput**: Stufe A liefert
`["Chatbot vs. Human Coefficient"]`, `["SE"]`, `["p-value"]`. Der
Oberschlüssel steckt als Text im ersten Kopf und ist bei den beiden anderen
gar nicht vorhanden. Vererbung kann nur weitergeben, was als eigener Teil
existiert.

Warum ich es nicht „gelöst" habe: Die Spanne wäre aus der Textgeometrie
belegbar — aber pypdf liefert die ganze Kopfzeile als **ein** Stück
(`x=167.8`, „Category Chatbot vs. Human Coefficient SE p-value"). Eine
Aufteilung daraus wäre geraten. Nach der Projektregel „Unsicher heißt
abstinieren, nicht raten" bleibt es bei 0/3 und wird als offene Lücke
ausgewiesen, nicht durch eine Wortlisten-Heuristik geschlossen.

Der nächste belastbare Weg ist der Content-Stream (`Tj`/`TJ` mit Textmatrix),
wie in AGENTS.md für verschmolzene Layoutzeilen vorgesehen — nicht ein
weiterer Prompt-Versuch.

## Zwei Korrekturen an meinen eigenen Kriterien (offen ausgewiesen)

1. **Kriterium 6** war in der ersten Fassung falsch formuliert: Ich prüfte
   „Solo Quiz → unresolved", obwohl `Solo Quiz` **belegt** im Register steht
   und korrekt `none` bekommt. Geprüft wird jetzt ein Label, das in keinem
   Register vorkommt (`no treatment block`) — bestanden. Das System war
   richtig, das Kriterium war es nicht.
2. **Labelspalten-Erkennung** verschob bei S004 zunächst fälschlich um 1,
   weil die Strukturzeile `("Study 1", c=0)` den Wert `Study 1` trägt. Die
   Erkennung verlangt jetzt **mindestens zwei** solcher Treffer oder einen
   Kopf aus `Category`/`Condition`.

Zusätzlich wird ein gedrucktes Maßmuster am Kopfende (`M (SD)`, `M (SE)`)
deterministisch abgetrennt — nur dieses Muster, keine allgemeinen
Wortlisten. Ohne diesen Schritt blieb Kriterium 1 offen, weil der Kopf als
`claude m (sd)` verschmolzen ankommt.

## Abschlussprüfung gegen den unveränderten Goldstandard

Aus den aufgelösten Armen (S001_A1 intervention, S001_A2 comparator) und den
gedruckten Werten M 67,52 (20,21) / 59,91 (19,44), n 354/354:

| Größe | Wert |
|---|---|
| g aus aufgelösten Armen | **0,383379** |
| Goldstandard S001 (unverändert) | 0,0554 |
| Abweichung | **+0,327979** |

Der Goldstandard bleibt unangetastet. Der Resolver liefert die Armwerte, die
zu g = 0,3834 führen — der bereits belegte Goldfehler wird dadurch erneut
sichtbar, ohne dass an Gold etwas geändert wurde.

## Grenzen

* S999 ist synthetisch und prüft nur die Studienabhängigkeit, keine
  Extraktionsleistung.
* Das Register ist für drei echte Studien von Hand aus Phase-10-Belegen
  gebaut. Eine automatische Registererzeugung ist **nicht** getestet.
* Kriterium 4 offen; damit ist die Armzuordnung für mehrstufige Köpfe ohne
  Geometrie weiterhin nicht vollständig.
* Fallzahlen bleiben ungetestet.
* Kein Produktionspfad verändert; der Resolver liegt als Prototyp in
  `scripts/`, nicht in `research_agent/`.
