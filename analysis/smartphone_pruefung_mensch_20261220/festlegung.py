"""Prioritaeten, offene Fragen und Prueffragen fuer die menschliche Pruefung."""
ZUR = "Runde 1: zur unabhängigen Prüfung"
HALT = "zurückgestellt"
UEBER = "mögliche Stichprobenüberschneidung"
KLAER = "erst klären, noch nicht in Runde 1"

# Alles, was nicht hier steht und in der Pruefliste zur Freigabe vorgeschlagen ist, gehoert zu Runde 1.
GRUPPE = {
    "PMC12450477": (HALT, "widersprüchliche Messwerte"),
    "PMC12937498": (HALT, "mathematisch unplausible Gesamtmittelwerte"),
    "PMC12003382": (HALT, "unmögliche Mittelwerte für beide Skalen (Vorgabe vom 2026-12-20)"),
    "PMC12522340": (UEBER, "gleicht PMC12008721 in Institut, n, Frauenanteil und Quoten"),
    "PMC10840536": (KLAER, "Korrelationsart als 'Person' gedruckt; Wert nur für die zweite Messung"),
    "PMC10900446": (KLAER, "Korrelationsart folgt nur aus der Fußnote"),
    "PMC11390167": (KLAER, "n steht nicht an der Tabelle; Text und Tabelle weichen bei einem anderen Paar ab"),
    "PMC12900322": (KLAER, "Methodenteil nennt fremde Variablen; Daten nicht normalverteilt"),
    "PMC8611562": (KLAER, "Richtung der Schlafskala nicht gedruckt; kleine Zählunterschiede"),
}

FRAGEN = {
    "PMC13291059": ["Ist Spalte 1 wirklich die Schlafqualität und Zeile 4 die Smartphone-Sucht?", "Table 2 nennt kleine Mittelwerte. Beziehen sich die Korrelationen auf die Gesamtskalen?", "Gilt n = 716 für genau diese Korrelation?"],
    "PMC13464903": ["Gilt n = 3400 für genau diese Korrelation?", "Ist der PSQI-Gesamtwert gemeint?"],
    "PMC11143986": ["Laut Text wurde eine Internet-Sucht-Skala angepasst. Misst sie Smartphone-Sucht?", "Im Text stehen zwei Werte in einem Satz. Welcher gehört zu Smartphone-Sucht und Schlaf?"],
    "PMC10294134": ["Gehört der Wert zum PSQI-Gesamtwert und nicht zur Teilskala?", "Der Text nennt für die Sucht-Skala 10 bis 70 Punkte. Ist die angepasste Fassung geeignet?", "Steht im Artikel, ob ein hoher Wert mehr Sucht bedeutet?"],
    "PMC8394437": ["Table 7 enthält einen Wert aus der Vorstudie. Gehört der Wert in Table 12 zur Hauptstudie?", "Gilt n = 323 für genau diese Korrelation?"],
    "PMC10690946": ["Die Arbeit enthält zwei Studien. Gehört Table 4 zu der Studie mit n = 2948?", "PMC13008961 nutzt dieselbe Stichprobe. Druckt diese Arbeit wirklich kein eigenes r?"],
    "PMC11583478": ["Der Satz nennt zwei Werte mit 'respectively'. Gehört der erste zum SAS-SV?", "Gibt es im PDF eine Tabelle oder Abbildung zum Gegenprüfen?"],
    "PMC12012957": ["2601 Bögen gingen ein, 1905 waren gültig. Beruht die Korrelation auf 1905?", "Misst die Skala zur Handy-Abhängigkeit Smartphone-Sucht?"],
    "PMC12220172": ["Ist Spalte 1 die Smartphone-Sucht und nicht die Internet-Sucht?", "Wie viele Personen wurden gefragt, ausgeschlossen und ausgewertet?", "Steht die Richtung des PSQI ausdrücklich im Artikel oder nur ein Grenzwert?"],
    "PMC12431251": ["Waren alle Teilnehmer Studierende?", "Steht im Artikel, dass ein hoher SABAS mehr Sucht bedeutet?"],
    "PMC12624815": ["Der Wert steht nur im Text. Stimmt er mit der Abbildung überein?", "Beziehen sich beide Werte auf die Gesamtskalen?"],
    "PMC13196963": ["Nennt Fig 1D Pearson und denselben Wert?", "Der Text schreibt 'sleep disorders', gemessen wurde mit dem PSQI. Ist das Schlafqualität?"],
    "PMC13438317": ["Die Arbeit nutzt zwei Handy-Skalen. Gehört der Wert zum SAS-SV?", "Beruht die Korrelation auf allen 387 Teilnehmern?", "Steht die Richtung beider Skalen ausdrücklich im Artikel?"],
    "PMC12450477": ["Welche Werte stimmen: Table 1 oder Table 3?", "Ist die Streuung 8.47 ein Druckfehler?", "Wurde r aus den richtigen Daten berechnet?"],
    "PMC12937498": ["Warum liegen Gesamtmittelwerte außerhalb der Werte von Männern und Frauen?", "Betrifft der Fehler auch die Korrelationen?"],
    "PMC12003382": ["Sind die Mittelwerte von Sucht und Schlaf vertauscht?", "Betrifft der Fehler auch die Korrelationen?"],
    "PMC12522340": ["Sind die 451 Personen dieselben wie in PMC12008721?", "Wann wurde erhoben: 2023 oder 2024?"],
    "PMC10840536": ["Ist 'Person product difference correlation' Pearson?", "Gibt es einen Wert für die erste Messung?"],
    "PMC10900446": ["Trägt 'PSQI scores' im PDF wirklich kein hochgestelltes a?"],
    "PMC11390167": ["Beruht Table 3 auf allen 142 Teilnehmern?", "Warum weichen Text und Table 3 bei BDI und PSQI voneinander ab?"],
    "PMC12900322": ["Gehört der Satz zu Pearson im Methodenteil zu dieser Studie?"],
    "PMC8611562": ["Steht im PDF, dass ein hoher PSQI schlechter Schlaf ist?", "Beruht die Korrelation auf 500 oder 499 Personen?"],
}

# Weitere Tabellen, auf die sich die offenen Fragen beziehen.
ZUSATZTABELLEN = {"PMC12450477": ["Table 1", "Table 3"], "PMC12937498": ["Table 2"], "PMC8394437": ["Table 7"]}

PRUEFFRAGEN = [
    ("population", "Ist die Population geeignet?", "Studierende an einer Hochschule, keine Schüler, keine allgemeine Bevölkerung."),
    ("smartphone", "Ist die Smartphone-Variable korrekt?", "Smartphone-Sucht oder problematische Nutzung als Gesamtwert, nicht Bildschirmzeit oder Internet-Sucht."),
    ("schlaf", "Ist die Schlafvariable korrekt?", "Schlafqualität als Gesamtwert, keine Teilskala und keine Einzelfrage."),
    ("wert", "Ist der Korrelationswert richtig zugeordnet?", "Er gehört zu genau diesen beiden Variablen, und das Vorzeichen stimmt."),
    ("art", "Ist die Korrelationsart bekannt?", "Pearson oder Spearman steht ausdrücklich im Artikel."),
    ("n", "Ist die Stichprobengröße korrekt?", "n gehört zu genau dieser Korrelation."),
    ("richtung", "Ist die Skalenrichtung eindeutig?", "Es ist klar, ob ein hoher Wert guten oder schlechten Schlaf bedeutet."),
    ("haupt", "Ist die Studie für die Hauptanalyse geeignet?", "Dein Gesamturteil."),
]
