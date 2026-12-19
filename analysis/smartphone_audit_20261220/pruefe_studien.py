"""Audit der 30 gelesenen Studien: schreibt 02_studien.csv.

Jeder Wert wird gegen den lokalen Volltext geprueft (Belegstellen muessen
woertlich vorkommen, Leerraum normalisiert). Nur lesend, poolt nichts.
Aufruf: python analysis/smartphone_audit_20261220/pruefe_studien.py
"""
import csv
import glob
import re
from pathlib import Path

LAUF = glob.glob("data/projekte/smartphone-sucht-und-schlafqualitaet/laeufe/20261219_231601")[0]
ZIEL = Path(__file__).parent / "02_studien.csv"
FELDER = ("nr pmcid doi im_pool population land zeitraum alter geschlecht design sucht_skala schlaf_skala "
          "hoher_wert korrelationsart r_original n_bericht n_geprueft beleg_ort urteil begruendung").split()


def s(nr, pmcid, pool, pop, beleg, urteil, grund, **k):
    return dict(nr=nr, pmcid=pmcid, im_pool="ja" if pool else "nein", population=pop,
                belege=beleg, urteil=urteil, begruendung=grund, **k)


SCHLECHT = "schlechterer Schlaf"
Q = "Querschnitt"
ST = "Studierende"
STUDIEN = [
    s("S02", "PMC12937498", 1, ST + " (Gesundheitsfächer)", ["|7. Sleep quality (B-PSQI)|0.17*|0.31*", "447 Medicine, Nursing, and Pharmacy students"],
      "belegt", "Zeile 7 x Spalte 1. Das Zitat enthält den Wert am Ende, der Bericht schneidet es vorher ab.",
      land="Vietnam", design=Q, sucht_skala="SAS-SV", schlaf_skala="B-PSQI", hoher_wert=SCHLECHT, korrelationsart="Pearson",
      r_original="0.17", n_bericht=447, n_geprueft=447, beleg_ort="Korrelationsmatrix"),
    s("S03", "PMC13018123", 1, ST + " (Medizin)", ["RETRACTED: Physical activity motivation"],
      "ausschluss", "Zurückgezogen am 08.09.2026 (PMC13595562): fehlende Nutzungserlaubnis für den Schlaffragebogen, kein genannter Datenfehler.",
      land="China", zeitraum="2025-12", design=Q, sucht_skala="SAS-SV", schlaf_skala="SQQ-9", hoher_wert=SCHLECHT, korrelationsart="Pearson",
      r_original="0.235", n_bericht=1276, beleg_ort="Text und Table 1"),
    s("S04", "PMC13291059", 1, ST + " (Medizin)", ["|4Smartphone addiction|2.38 ± 0.77|0.447**", "716 valid questionnaires were obtained"],
      "belegt", "Zeile 4 x Spalte 1 (Sleep quality). Auch der Zusammenfassungssatz nennt das Paar, der Bericht schneidet ihn ab.",
      land="China", geschlecht="364 m, 352 w", design=Q, sucht_skala="MPAI", schlaf_skala="PSQI", hoher_wert=SCHLECHT, korrelationsart="Pearson",
      r_original="0.447", n_bericht=716, n_geprueft=716, beleg_ort="Table 2"),
    s("S05", "PMC13438317", 1, ST + " (Medizin)", ["PSQI global scores correlated positively with SAS-SV scores (ρ = 0.22, p < 0.001)", "A total of 387 students participated"],
      "belegt", "Spearman, gehört nicht in die Pearson-Primäranalyse.",
      land="Sudan", zeitraum="2025-09 bis 2025-11", alter="22,1 ± 2,3", geschlecht="69 % w", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Spearman", r_original="0.22", n_bericht=387, n_geprueft=387, beleg_ort="Text"),
    s("S06", "PMC13464903", 1, ST, ["|Sleep Quality|0.396 ***|1|", "Total (N = 3400)"],
      "belegt", "Zeile Sleep Quality x Spalte Smartphone Addiction.",
      land="China", zeitraum="2024-09 bis 2024-10", alter="18 bis 22", geschlecht="1216 m, 2184 w", design=Q, sucht_skala="MPAI", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.396", n_bericht=3400, n_geprueft=3400, beleg_ort="Korrelationsmatrix"),
    s("S11", "PMC12003382", 1, ST, ["|Sleep quality|25.40 ± 7.03|−0.04|0.40 **", "a total of 527 valid questionnaires were collected"],
      "belegt", "r stimmt, n im Bericht ist falsch: 719 wurden angesprochen, 527 ausgewertet. Gedruckte Mittelwerte von Sucht und Schlaf liegen außerhalb der Skalen, vermutlich vertauscht; r bleibt davon unberührt.",
      land="China", zeitraum="2023-09", alter="18 bis 22", geschlecht="178 m, 349 w", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.40", n_bericht=719, n_geprueft=527, beleg_ort="Korrelationsmatrix"),
    s("S15", "PMC12522340", 1, ST + " (Pflege)", ["the SA score is positively correlated with the SQ score (rₛ = 0.597", "involving 451 nursing students"],
      "belegt", "Spearman, gehört nicht in die Pearson-Primäranalyse. Korrektur PMC12621403 gelesen: betrifft nur einen Autorennamen.",
      land="Marokko", zeitraum="2024-01 bis 2024-07", alter="18 bis 23", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Spearman", r_original="0.597", n_bericht=451, n_geprueft=451, beleg_ort="Text zu Table 1"),
    s("S19", "PMC10840536", 1, ST, ["|5.Sleep quality (T2)|5.98±2.90|0.42|0.13|–0.06|0.12**|0.01|0.39***|1", "|4.Smartphone addiction (T2)|", "653 students participated in the subsequent measurement (T2)"],
      "belegt", "Zeile 5 x Spalte 4, beide Größen zu T2 gemessen. Die Spalten davor sind Schiefe und Kurtosis. Art im Text als 'Person product difference' gedruckt, gelesen als Pearson.",
      land="China", zeitraum="2023-04 (T2)", alter="18,56 ± 0,65", geschlecht="171 m, 482 w", design="zwei Wellen, Korrelation innerhalb T2", sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.39", n_bericht=653, n_geprueft=653, beleg_ort="Table 2"),
    s("S22", "PMC11143986", 1, ST, ["|3. Sleep quality|6.91|3.29|0.419***", "(N=274)"],
      "belegt", "Zeile 3 x Spalte 1.",
      land="China", zeitraum="2022-05", alter="20,31 ± 1,29", geschlecht="146 m, 128 w", design=Q, sucht_skala="SAS", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.419", n_bericht=274, n_geprueft=274, beleg_ort="Korrelationsmatrix"),
    s("S23", "PMC11280214", 1, ST, ["|PSQI total score|0.255 **|0.284 **|0.255 **|0.283 **|0.287 **", "receiving 4,670 valid questionnaires", "All the variables involved in Table 4 are categorical variables"],
      "unsicher", "Die Zelle stimmt (PSQI gesamt x Sucht gesamt). Offen ist die Korrelationsart: nicht genannt, und der Text nennt alle Variablen der Tabelle kategorial.",
      land="China", zeitraum="2022-09", geschlecht="1714 m, 2956 w", design=Q, sucht_skala="MPATS", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="nicht genannt", r_original="0.287", n_bericht=4670, n_geprueft=4670, beleg_ort="Table 4"),
    s("S25", "PMC10294134", 1, ST + " (Ingenieurwesen)", ["|3|Pittsburgh Sleep Quality Index|0.503 a|0.250 a|1.000", "|2|Smartphone addiction|0.330 a|1.000"],
      "belegt", "Zeile 3 x Spalte 2. Die Bezeichnung 'Depression' im Bericht ist falsch, der Wert gehört zum PSQI.",
      land="China", zeitraum="2021-12", alter="20,8 ± 1,1", geschlecht="539 m, 153 w", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.250", n_bericht=692, n_geprueft=692, beleg_ort="Table 2"),
    s("S29", "PMC8394437", 1, ST, ["Smartphone addiction and sleep quality showed a positive correlation (r = 0.49, p < 0.05)", "among the 323 respondents"],
      "belegt", "Satz nennt beide Variablen; die Tabelle selbst fehlt im Volltextauszug.",
      land="Malaysia", geschlecht="161 m, 162 w", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.49", n_bericht=323, n_geprueft=323, beleg_ort="Text zu Table 12"),
    # vom System nicht gepoolt, aber Studierende oder strittig
    s("S13", "PMC12450477", 0, ST + " (Medizin)", ["|PSQI score|0.248***|1|", "A total of 391 medical students completed the study"],
      "belegt", "Zu Unrecht verworfen: das Zieltor kannte 'PSQI score' nicht als Schlafqualität.",
      land="Indien", zeitraum="2025-03 bis 2025-06", alter="20,4 ± 1,4", geschlecht="171 m, 220 w", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.248", n_geprueft=391, beleg_ort="Korrelationsmatrix"),
    s("S14", "PMC12513410", 0, ST + " (Medizin)", ["(r = 0.126, p = 0.254)", "(r = 0.023, p = 0.829)"],
      "unsicher", "Die Arbeit widerspricht sich: Zusammenfassung r = 0,126, Ergebnisteil r = 0,023. Beide nicht signifikant. Klärung nur durch die Autoren.",
      land="Indien", geschlecht="40 m, 49 w", design=Q, sucht_skala="SAS-SV", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Pearson", r_original="0.126 oder 0.023", n_geprueft=89, beleg_ort="Abstract und Text zu Table 8"),
    s("S27", "PMC10624267", 0, ST, ["|Mobile phone use|0.355 ※※", "5,075 questionnaires were effective"],
      "unsicher", "Zu Unrecht verworfen: das Titel-Tor erkannte 'smartphone use' nicht. Offen ist die Korrelationsart (nicht genannt).",
      land="China", zeitraum="2022-09", geschlecht="2031 m, 3044 w", design=Q, sucht_skala="MPATS", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="nicht genannt", r_original="0.355", n_geprueft=5075, beleg_ort="Table 3"),
    s("S30", "PMC8611562", 0, ST + " (Medizin)", ["|Correlation coefficient|0.098*|0.109*|1.000|−0.251**|0.388**", "A total number of 500 medical students"],
      "belegt", "Nicht ausgelesen. Spearman, gehört nicht in die Pearson-Primäranalyse.",
      land="Indien", design=Q, sucht_skala="SAS", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="Spearman", r_original="0.388", n_geprueft=500, beleg_ort="Table 6"),
    s("S07", "PMC13525800", 0, "gemischt", ["|Sleep quality|0.113**|0.126**", "72.4% were college students", "and the general public were voluntarily recruited"],
      "ausschluss", "Gemischte Stichprobe, nur 72,4 % Studierende, keine getrennte Auswertung.",
      land="Taiwan", zeitraum="2022-11 bis 2023-12", alter="24,3 ± 4,7", geschlecht="399 m, 925 w", design=Q, sucht_skala="SABAS", schlaf_skala="PSQI",
      hoher_wert=SCHLECHT, korrelationsart="unklar", r_original="0.126", beleg_ort="Table 2"),
    s("S18", "PMC12835322", 0, ST, ["sleep parameters of the Actigraph"],
      "ausschluss", "Schlaf nur per Aktigraphie und je Risikogruppe, kein Gesamtwert einer Schlafqualitätsskala.", land="Saudi-Arabien", design=Q),
    s("S20", "PMC10893754", 0, ST, ["Do you usually use a smartphone while lying in bed before sleep?"],
      "ausschluss", "Misst Nutzung im Bett, keine Skala problematischer Nutzung.", land="China", design=Q),
    s("S26", "PMC10604906", 0, "allgemeine Erwachsene", ["313 participants, aged 18–60"], "ausschluss", "Erwachsene von 18 bis 60.", land="Spanien", design=Q),
    s("S01", "PMC12866066", 0, "Schüler", ["across Grades 10 to 12"], "ausschluss", "Falsche Population."),
    s("S08", "PMC13570035", 0, "Schüler", ["Secondary School Students"], "ausschluss", "Falsche Population.", land="Ägypten"),
    s("S09", "PMC13658166", 0, "Schüler", ["612 adolescents"], "ausschluss", "Falsche Population. Vom Menschen bereits ausgeschlossen.", land="China"),
    s("S10", "PMC13701268", 0, "Jugendliche", ["Across Adolescence"], "ausschluss", "Falsche Population."),
    s("S12", "PMC12256619", 0, "Schüler", ["2202 high school students"], "ausschluss", "Falsche Population.", land="Marokko"),
    s("S16", "PMC12615395", 0, "Jugendliche", ["522 adolescents"], "ausschluss", "Falsche Population.", land="China"),
    s("S17", "PMC12835080", 0, "Jugendliche", ["Korean adolescents"], "ausschluss", "Falsche Population.", land="Südkorea"),
    s("S21", "PMC11059092", 0, "Jugendliche", ["Problematic Smartphone Use in Adolescents"], "ausschluss", "Falsche Population.", land="Türkei"),
    s("S24", "PMC11431134", 0, "Schüler", ["High School Students in Mexico City"], "ausschluss", "Falsche Population.", land="Mexiko"),
    s("S28", "PMC8817630", 0, "Jugendliche", ["poor sleep quality in adolescents"], "ausschluss", "Falsche Population.", land="Türkei"),
]


def glatt(t):
    return re.sub(r"\s+", " ", t)


def main():
    fehler = 0
    with ZIEL.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, FELDER, restval="nicht erhoben", lineterminator="\n")
        w.writeheader()
        for z in sorted(STUDIEN, key=lambda z: z["nr"]):
            text = glatt(Path(LAUF, "fulltext", z["pmcid"] + ".txt").read_text(encoding="utf-8"))
            for b in z.pop("belege"):
                if glatt(b) not in text:
                    print("BELEG FEHLT", z["nr"], b)
                    fehler += 1
            m = re.search(r"10\.\d{4,9}/\S+", text[:1500])
            z["doi"] = m.group() if m else "nicht im Auszug"
            w.writerow(z)
    nr = [z["nr"] for z in STUDIEN]
    assert len(set(nr)) == 30, len(set(nr))
    for pool in ("ja", "nein"):
        teil = [z for z in STUDIEN if z["im_pool"] == pool]
        print("im Pool", pool, len(teil), {u: sum(z["urteil"] == u for z in teil) for u in ("belegt", "unsicher", "ausschluss")})
    b = [z for z in STUDIEN if z["urteil"] == "belegt"]
    for art in ("Pearson", "Spearman"):
        print(art, [z["nr"] for z in b if z.get("korrelationsart") == art])
    print("fehlende Belege:", fehler)
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
