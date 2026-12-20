"""VORSCHLAEGE einer KI fuer die Referenzwerte. Kein Goldstandard, von keinem Menschen geprueft.

Wer den Pruefbogen ausfuellt, darf diese Datei vorher nicht lesen.
Stellen: ("T2", 9, 6) ist Tabelle, Zeile, Spalte im XML-Leser; "P15" ist ein Absatz.
Arten der Verwechslung: gruppe, messzeitpunkt, variable, kennzahl, textfehler, fallzahl.
"""
NB, NA = "nicht berichtet", "nicht anwendbar"
SBP = "systolic blood pressure"


def k(rang, pmcid, a, r, stelle, art, art_beleg, n, n_beleg, instrument, richtung, andere, b=SBP, design="Querschnitt", strittig=""):
    return dict(gruppe="K", rang=rang, pmcid=pmcid, a=a, b=b, r=r, stelle=stelle, art=art, art_beleg=art_beleg, n=n, n_beleg=n_beleg,
                instrument=instrument, richtung=richtung, andere=andere, design=design, strittig=strittig)


def o(rang, pmcid, a, warum, instrument, richtung, andere, b=SBP, design="Querschnitt", strittig=""):
    return dict(gruppe="O", rang=rang, pmcid=pmcid, a=a, b=b, r=None, stelle=None, art=NB, art_beleg="", n=None, n_beleg="", warum=warum,
                instrument=instrument, richtung=richtung, andere=andere, design=design, strittig=strittig)


REFERENZ = [
    k(6, "PMC7551167", "moderate-to-vigorous physical activity (MVPA)", "−0.040", ("T2", 9, 6), "Pearson", "P22", 62, "P11", "GPAQ", NB,
      [("−0.111", ("T2", 10, 6), "variable"), ("0.005", ("T2", 9, 5), "variable"), ("−0.107", ("T2", 9, 4), "variable"), ("−0.417", ("T2", 9, 7), "variable")]),
    k(27, "PMC5606041", "daily step count", "−0.122", "P15", "Pearson", "P12", 151, "P14", "Schrittzähler", NA,
      [("−0.186", "P15", "variable"), ("−0.198", "P15", "variable"), ("0.192", "P15", "variable"), ("6.40", "P19", "kennzahl")], b="office systolic blood pressure"),
    k(103, "PMC6231816", "moderate physical activity (daily diary, days)", "−0.24", ("T1", 32, 4), "Pearson", "T1 Fuss", 32, ("T1", 32, 3), "Tagebuch per App", NB,
      [("−0.34", ("T1", 33, 4), "variable"), ("−0.25", ("T1", 38, 4), "variable"), ("−0.32", ("T1", 8, 4), "variable"), ("0.06", ("T1", 32, 6), "kennzahl")],
      design="Längsschnitt", strittig="Werte aus wiederholten Messungen zusammengefasst: Es gibt keinen Wert nur für die erste Messung, und offen ist, ob n = 32 Personen oder Beobachtungen zählt."),
    k(158, "PMC7386627", "moderate-to-vigorous physical activity (MVPA)", "-.21", ("T3", 8, 2), NB, "nur „bivariate correlations“, P14", 85, ("T3", 9, 2), "Beschleunigungsmesser", NA,
      [("-.13", ("T3", 24, 2), "messzeitpunkt"), ("-.18", ("T3", 8, 3), "variable"), ("-.21", ("T3", 10, 2), "variable")], design="Längsschnitt",
      strittig="Gleicher Wert auch für den diastolischen Blutdruck. Mindestalter nur indirekt belegt (Polizeibedienstete)."),
    k(161, "PMC10126246", "total physical activity (TPA)", "-0.41", ("T3", 9, 8), "Pearson", "P19", 122, "P2", "Beschleunigungsmesser", NA,
      [("-0.37", ("T3", 9, 7), "variable"), ("-0.12", ("T3", 10, 8), "variable"), ("-0.41", ("T3", 9, 6), "variable")],
      strittig="Gleicher Wert auch für Milchprodukte. Mindestalter nur indirekt belegt (Studentinnen, 20,4 ± 1,4 Jahre)."),
    k(196, "PMC5545202", "physical activity (kcal/day)", "0.030", ("T5", 13, 2), "Pearson", "P15", 6457, "P8", "GPAQ", NB,
      [("0.025", ("T5", 13, 3), "gruppe"), ("0.021", ("T5", 13, 4), "gruppe"), ("-0.014", ("T5", 13, 5), "gruppe"), ("2,611", "P8", "fallzahl"), ("-0.030", ("T5", 14, 2), "variable")],
      b="systolic blood pressure in men aged 19-39 years", strittig="Fallzahl dieser Altersgruppe ist nicht gedruckt; nach der Regel gilt die ganze Stichprobe (6.457). Alle Männer: 2.611."),
    k(266, "PMC12299693", "intensive physical effort (minutes/week)", "−0.1750", ("T5", 3, 2), "Spearman", "P33", 56, ("T5", 1, 1), "IPAQ-SF", NB,
      [("−0.0733", ("T6", 3, 2), "gruppe"), ("−0.0639", ("T5", 3, 3), "variable"), ("−0.1821", ("T5", 4, 2), "variable"), ("0.0561", ("T5", 3, 4), "variable")],
      b="systolic blood pressure in women with lower physical activity (Group A)", strittig="Zelle enthält r und p zusammen."),
    k(317, "PMC11861477", "total physical activity (IPAQ, MET-minutes/week)", "0.022", ("T4", 4, 2), "Spearman", ("T4", 1, 1), 429, "P29", "IPAQ, lange Form", NB,
      [("0.030", ("T4", 4, 4), "variable"), ("0.045", ("T4", 4, 8), "variable"), ("0.026", ("T4", 5, 2), "variable"), ("0.646", ("T4", 4, 3), "kennzahl")]),
    k(321, "PMC10792009", "average MVPA per day", "0.130", ("T2", 14, 2), "Spearman", ("T2", 1, 2), 109, "P15", "Beschleunigungsmesser", NA,
      [("0.125", ("T2", 14, 4), "gruppe"), ("0.108", ("T2", 14, 6), "gruppe"), ("0.038", ("T2", 15, 2), "variable"), ("0.109", ("T2", 11, 2), "variable")],
      b="systolic blood pressure, total sample"),
    k(342, "PMC9914767", "physical activity score (IPAQ, MET-min/week)", "−0.079", ("T4", 11, 2), "Pearson", "P22", 160, ("T4", 2, 2), "IPAQ-SF", NB,
      [("−0.016", ("T4", 11, 4), "gruppe"), ("−0.001", ("T4", 12, 2), "variable"), ("0.318", ("T4", 11, 3), "kennzahl")],
      b="systolic blood pressure in perimenopausal women"),
    k(409, "PMC3283018", "physical activity energy expenditure (kcal/week)", "−0.20", ("T5", 5, 2), "Pearson", "T5 Titel", 97, "P2", "Sub-Saharan Africa Activity Questionnaire", NB,
      [("0.20", "P20", "textfehler"), ("−0.13", ("T5", 6, 2), "variable")],
      strittig="Tabelle druckt −0.20 (p 0.05), der Text 0.20 (p 0.04), nennt ihn aber „inverse“."),
    k(413, "PMC8513823", "moderate-to-vigorous physical activity (MVPA)", "-.014", ("T5", 2, 3), "Pearson", "T5 Titel", 36987, "T5 Titel", "IPAQ, kurze Form", NB,
      [("-.040", ("T5", 2, 4), "variable"), ("-.050", ("T5", 2, 2), "variable")]),
    k(429, "PMC13027997", "physical activity (GPAQ, MET-min/week)", "−0.02", ("T2", 9, 3), "Spearman", "P34", 165, "P38", "GPAQ", NB,
      [("−0.14", ("T3", 9, 3), "gruppe"), ("0.07", ("T2", 9, 6), "variable"), ("0.846", ("T2", 9, 2), "kennzahl")], b="systolic blood pressure in men"),
    k(434, "PMC10341426", "physical activity", "0.14", ("T2", 2, 8), "unklar", "P20", 124, "P1", "IPAQ, lange Form", NB,
      [("0.05", ("T2", 2, 9), "variable"), ("−0.30", "P23", "kennzahl")], strittig="Methode nennt Pearson und Spearman je nach Variable; die Tabelle sagt nicht, was hier gilt."),

    o(28, "PMC13429174", "physical activity (MET-min/week)", "nur Korrelation mit der Veränderung des Blutdrucks über 12 Wochen", "IPAQ-SF", NB,
      [("−0.38", ("T2", 5, 2), "messzeitpunkt"), ("−0.31", ("T2", 7, 2), "messzeitpunkt")], design="Längsschnitt"),
    o(44, "PMC11999803", "physical activity (self-reported)", "Korrelation nur mit „blood pressure“, systolisch oder diastolisch nicht genannt", "Fragebogen", NB,
      [("−0.12", "P22", "variable"), ("−0.18", "P22", "variable")], design="Intervention", strittig="Darf „blood pressure“ als systolisch gelten? Vorschlag: nein."),
    o(56, "PMC11189183", "physical activity (GPAQ)", "Korrelation nur mit „blood pressure“, systolisch oder diastolisch nicht genannt", "GPAQ", NB,
      [("0.06", ("T4", 3, 3), "variable"), ("0.15", ("T4", 4, 3), "variable"), ("0.067", "P25", "variable"), ("0.157", "P25", "variable")],
      strittig="Darf „Blood pressure“ als systolisch gelten? Vorschlag: nein. Tabelle 0.06 und Text 0.067 weichen ab."),
    o(57, "PMC5789015", "weekly aerobic exercise", "nur Mittelwerte nach Aktivitätsgruppe und Varianzanalyse", "Befragung in drei Gruppen", NB,
      [("19.445", ("T1", 5, 4), "kennzahl")]),
    o(63, "PMC11537630", "physical activity (active or inactive)", "nur Regression; der Text nennt sie „negative correlation“", "Fragebogen", NB,
      [("2.46", ("T2", 4, 2), "kennzahl"), ("1.30", ("T2", 4, 7), "kennzahl")]),
    o(84, "PMC13806279", "moderate-to-vigorous physical activity (MVPA)", "nur adjustiertes standardisiertes Beta", "RPAQ, angepasst", NB,
      [("−0.118", ("T2", 2, 3), "kennzahl"), ("−1.62", ("T2", 2, 6), "kennzahl")]),
]
