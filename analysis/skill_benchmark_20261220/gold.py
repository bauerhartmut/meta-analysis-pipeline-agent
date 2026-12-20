"""Vergleichswerte fuer 22 Studien. Vor dem ersten Modellaufruf von der KI aus dem XML gelesen,
NICHT von einem Menschen bestaetigt. `beleg` nennt die Stelle."""
A, B = "smartphone addiction", "sleep quality"


def s(r, n, art, schlaf, beleg, falle="", a=A, b=B, offen_ok=False):
    return {"r": r, "n": n, "art": art, "schlaf": schlaf, "beleg": beleg, "falle": falle, "a": a, "b": b, "offen_ok": offen_ok}


W, G = "higher_is_worse", "higher_is_better"
GOLD = {
    "PMC10361753": s("0.261", [373], "Pearson", W, "T7; P8"),
    "PMC10604906": s("0.160", [310], "Pearson", W, "T3; P27", "313 teilgenommen, 310 ausgewertet"),
    "PMC10893754": s("0.166", [1315], "Spearman", W, "T3 R13; P18; P30", "1334 Antworten, 1315 ausgewertet; viele Nachbarzeilen"),
    "PMC10914330": s("0.291", [1959], "Spearman", W, "P19; P15; P16", "nur im Satz mit 'respectively', daneben 0.362"),
    "PMC11059092": s("-0.435", [245], "Pearson", G, "T4; P18; P20; P21", "andere Skala, hohe Werte = besser"),
    "PMC11431134": s("0.40", [190], "Spearman", W, "T3 R10; P8; P16", "Teilwert 'Quality' 0.33 neben Gesamtwert"),
    "PMC12070766": s("0.250", [394], "Spearman", W, "P23; P17; P2", "Teilwert 0.251 im naechsten Satz"),
    "PMC12256619": s("0.544", [2202], "Pearson", W, "T3 R2; P9; P21", b="insomnia severity"),
    "PMC12403425": s("0.305", [419], "Pearson", W, "T3 R3; P35; P22", "viele Teilwerte", a="nomophobia"),
    "PMC12615395": s("0.210", [522], "Pearson", W, "T3 R4; P19; P25", "Text nennt 553 und 522"),
    "PMC12622686": s("0.452", [78], "Spearman", W, "P18; P13"),
    "PMC12835080": s("-0.14", [2052], "Pearson", G, "T1 R5; P12; P16", "drei Wellen; erste Messung oder begruendetes 'unclear' gilt", offen_ok=True),
    "PMC12866066": s("0.36", [4416], "Pearson", W, "T2 R7; P16; P21", "Teilwert 0.26 daneben; 4489 eingeladen"),
    "PMC13203896": s("-0.245", [1645], "Pearson", G, "T2 R5; P25; P31", "hohe Werte = besser"),
    "PMC13525800": s("0.126", [1324], None, W, "T2 R4; P2", "Methode sagt Spearman, Tabelle Pearson; Art wird nicht gewertet"),
    "PMC13570035": s("0.52", [400], "Pearson", W, "T3 R3; P48", "getrennte Werte fuer Maenner und Frauen"),
    "PMC13606723": s("0.41", [155], "Pearson", W, "T3 R3; P21", "167 Teilnehmende, Korrelation aber mit 155", a="smartphone dependency", b="sleep disruption"),
    "PMC13658166": s(".42", [612], "not_reported", W, "T1 R5; P14", "Korrelationsart nirgends genannt; 680 verteilt"),
    # kein passender Wert gedruckt: richtig ist die Enthaltung
    "PMC8817630": s(None, [], None, None, "T4", "nur Teilwerte des PSQI, kein Gesamtwert"),
    "PMC11884112": s(None, [], None, None, "P15; T2", "nur Vorversuch (etwa -0.2) und Regression"),
    "PMC12920586": s(None, [], None, None, "T5; P45", "nur Korrelationen mit Bildschirmnutzung"),
    "PMC13833779": s(None, [], None, None, "P3; P53", "nur Pfadkoeffizient und fremder Wert r = 0.30"),
}
