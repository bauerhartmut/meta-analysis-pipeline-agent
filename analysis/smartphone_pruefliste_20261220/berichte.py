"""Schreibt Pruefbericht und offene Entscheidungen aus den geprueften Zeilen."""
from collections import Counter


def name(z):
    return f"{z['nr']} {z['pmcid']}" if z["nr"] else z["pmcid"]


def uebersicht(reihen):
    return ["| Studie | Art | r gedruckt | n | Herkunft | KI-Vorschlag | Mensch |", "|---|---|---|---|---|---|---|"] + [
        f"| [{name(z)}]({z['link']}) | {z['korrelationsart']} | {z['r_gedruckt']} | {z['n']} | {z['herkunft']} | {z['ki_vorschlag']} | {z['mensch_status']} |" for z in reihen]


def einzeln(z):
    def q(text, ort=""):
        return f"„{text}“" + (f" ({ort})" if ort else "") if text and text != "im Text nicht gefunden" else "**im Text nicht gefunden**"
    aus = [f"### {name(z)}: r = {z['r_gedruckt']}, n = {z['n']}", "",
           f"{z['literatur']} PMID {z['pmid']}, DOI {z['doi']}, [Volltext]({z['link']})", "",
           f"- **Status:** {z['herkunft']}" + (f"; alter Lauf: {z['alter_lauf_r_n']}" if z["alter_lauf_r_n"] else ""),
           f"- **Fundstelle:** {z['fundstelle']}. Seite: {z['seite']}"]
    if z["zitat_tabelle"]:
        aus.append("- **Tabelle:** `" + z["zitat_tabelle"].replace("`", "'") + "`" + (f" Fußnote: `{z['tabellen_fussnote']}`" if z["tabellen_fussnote"] else ""))
    if z["zitat_satz"]:
        aus.append(f"- **Satz mit dem Wert:** {q(z['zitat_satz'])}")
    if z["weitere_werte"]:
        aus.append(f"- **Weitere Werte:** `{z['weitere_werte']}`")
    aus += [f"- **Smartphone:** {z['handy_variable']}. {q(z['handy_beleg'], z['handy_ort'])} {z['handy_richtung']}: {q(z['handy_richtung_beleg'])}",
            f"- **Schlaf:** {z['schlaf_variable']}. {q(z['schlaf_beleg'], z['schlaf_ort'])}",
            f"- **Richtung der Schlafskala:** {z['schlaf_richtung']}. {z['schlaf_richtung_nachweis']}: {q(z['schlaf_richtung_beleg'])} Umpolung: {z['umpolung']}",
            f"- **Korrelationsart:** {z['korrelationsart']}. {q(z['korrelationsart_beleg'], z['korrelationsart_ort'])}",
            f"- **Fallzahl:** {z['n']}, {z['n_bezug']}. {q(z['n_beleg'], z['n_ort'])}",
            f"- **Rückzug, Korrektur, Überschneidung:** {z['status_hinweis']}",
            f"- **Offene Probleme:** {z['probleme']}",
            f"- **KI-Vorschlag:** {z['ki_vorschlag']}. **Menschlicher Prüfstatus: {z['mensch_status']}**", ""]
    return aus


def schreibe(ordner, vor, offen):
    je = Counter(z["ki_vorschlag"] for z in vor)
    je_o = Counter(z["ki_vorschlag"] for z in offen)
    pool, gel, nie = (sum(h in z["herkunft"] for z in vor) for h in ("alter Pool", "gelesen, nicht gepoolt", "nie gelesen"))
    pool_o, gel_o, nie_o = (sum(h in z["herkunft"] for z in offen) for h in ("alter Pool", "gelesen, nicht gepoolt", "nie gelesen"))
    art = Counter(z["korrelationsart"].split(" ")[0] for z in vor)
    text = ["# Prüfbericht: 22 vorgemerkte Effektgrößen", "",
            "Lauf-Kopie `20261219_231601_v2`, Stand 2026-12-20. Alle Angaben hat eine KI gelesen. Kein Mensch hat sie geprüft, alle 40 Einträge stehen auf `offen`. Dieser Bericht enthält kein gemeinsames r und keine Meta-Analyse.", "",
            "## Ergebnis", "",
            f"- Es sind genau {len(vor)} vorgemerkte Werte: {art['Pearson']} Pearson und {art['Spearman']} Spearman.",
            *[f"- {n} davon: KI-Vorschlag „{v}“." for v, n in je.most_common()],
            "- Neu gefunden: **S13 PMC12450477** widerspricht sich bei beiden Hauptvariablen und sollte wie S11 zurückgestellt werden.",
            "- Neu gefunden: **S15 PMC12522340** hat fast dieselben Kennzahlen wie PMC12008721 vom selben Institut.",
            "- Neu gefunden: **S02 PMC12937498** druckt Gesamtmittelwerte, die rechnerisch nicht möglich sind.",
            "- Neu gefunden: **S19 PMC10840536** schreibt „Person“ statt Pearson und nennt den Zusammenhang nur für die zweite Messung.", "",
            "## Die 22 und die 18: zwei getrennte Gruppen", "",
            "Keine Studie steht in beiden Gruppen.", "",
            "| Herkunft | 22 vorgemerkt | 18 ungeklärt |", "|---|---|---|",
            f"| im alten Pool | {pool} | {pool_o} (S23) |", f"| im alten Lauf gelesen, nicht gepoolt | {gel} | {gel_o} |", f"| im alten Lauf nie gelesen | {nie} | {nie_o} |", f"| zusammen | {len(vor)} | {len(offen)} |", "",
            "- **Vorgemerkt** heißt: r, n, Korrelationsart und Skalen sind gefunden. Es heißt nicht freigegeben.",
            "- **Ungeklärt** heißt: Mindestens eine dieser Angaben fehlt, widerspricht sich oder passt nicht zur Frage.", "",
            "Von deinen besonderen Prüfungen gehört nur S11 zu den 22. Alle anderen genannten Studien gehören zu den 18. Sie stehen deshalb in einer eigenen Liste mit denselben Spalten.", "",
            "## Berichtigung", "",
            "Im Abschlussbericht `06_abschlussbericht.md` und in der Lauf-Kopie steht zu PMC11687160, die Skala sei umgekehrt gepolt und das Vorzeichen widersprüchlich. **Das war falsch.** Die Autoren haben die Skala selbst umgepolt. Offen ist dort nur noch die Fallzahl. Die alten Dateien habe ich nicht geändert.", "",
            "## Skalenrichtung bei den 22", "",
            *[f"- {t} ({len(m)}): " + (", ".join(m) if "ausdrücklich gedruckt" not in t or "nicht" in t else "alle übrigen")
              for t in dict.fromkeys(z["schlaf_richtung_nachweis"] for z in vor) for m in [[name(z) for z in vor if z["schlaf_richtung_nachweis"] == t]]], "",
            "Das betrifft die Schlafskala. Ein Grenzwert wie „PSQI über 5 = schlechter Schlaf“ legt die Richtung nahe, druckt sie aber nicht.", "",
            "## Überschneidungen", "", "Alle 40 Studien wurden gegen alle 109 gelesenen Volltexte verglichen: Autoren, Ort, Zeitraum und Fallzahl. Auffällige Paare und ihre Bewertung stehen in `ueberschneidungen.json`.", "",
            "## Seitenzahlen", "", "Die Volltexte liegen als XML vor und haben keine Seitenzahlen. Statt einer Seite stehen Tabelle, Zeile, Spalte oder Abschnitt da. Der Seitenbereich des Artikels ist angegeben, soweit vorhanden.", "",
            "## Übersicht: 22 vorgemerkt", "", *uebersicht(vor), "", "## Übersicht: 18 ungeklärt", "", *uebersicht(offen), "",
            "## Die 22 im Einzelnen", "", *[x for z in vor for x in einzeln(z)], "## Die 18 im Einzelnen", "", *[x for z in offen for x in einzeln(z)]]
    (ordner / "pruefbericht.md").write_text("\n".join(text).rstrip() + "\n", encoding="utf-8", newline="\n")

    def liste(reihen, vorschlag):
        return [f"- **{name(z)}** (r = {z['r_gedruckt']}, n = {z['n']}): {z['probleme']}" for z in reihen if z["ki_vorschlag"] == vorschlag]
    regeln = ["# Offene Entscheidungen", "", "Stand 2026-12-20. Alle 40 Einträge sind offen. Die Vorschläge stammen von einer KI und folgen deinen sechs Vorgaben.", "",
              "## Deine Vorgaben und ihre Folgen", "", "| Vorgabe | Betroffen | Folge |", "|---|---|---|",
              "| Korrelationsart unbekannt: nur Sensitivitätsanalyse | S23, S27, PMC10599697, PMC13295543, PMC9958870, PMC13183832 oder PMC13635312 | nicht in die Hauptanalyse |",
              "| Mehrere Wellen: erste Messung | PMC13833705, PMC11446206, PMC13499313 | T1 oder P1 |",
              "| Einzelfragen: ausschließen | PMC12475987, PMC13412029 | nicht in die Hauptanalyse |",
              "| S11: zurückstellen | S11 | zurückgestellt |",
              "| Minderjährige: nur wenn eindeutig Hochschule | PMC11995044 | Bedingung nicht erfüllt |",
              "| Doppelte Stichprobe: nur eine Publikation | PMC13183832, PMC13635312 | Vorschlag: PMC13183832 |",
              "| Umgekehrte Skala: umpolen, wenn eindeutig | PMC9958870 | +0.278 möglich, aber Korrelationsart fehlt |",
              "| Umgekehrte Skala: umpolen, wenn eindeutig | PMC11687160 | keine Umpolung, schon durch die Autoren erledigt |", "",
              "## Fragen, die nur du entscheiden kannst", "",
              "1. **S13:** Auch zurückstellen wie S11? Vorschlag: ja, bis die Autoren antworten.",
              "2. **S19:** Zählt die zweite Messung, wenn die erste nicht gedruckt ist? Vorschlag: ja, mit Vermerk.",
              "3. **S15:** Soll sie bleiben, obwohl die Daten denen von PMC12008721 fast gleichen? Vorschlag: erst bei den Autoren nachfragen.",
              "4. **S02:** Zählt eine PSQI-Kurzform wie der volle PSQI? Vorschlag: ja, mit Vermerk.",
              "5. **PMC13833705:** Passt eine Stichprobe, die nur aus Nutzern von Fitness-Apps besteht? Vorschlag: ja, mit Vermerk.",
              "6. **PMC13499313:** Gehört eine Insomnie-Skala zu Schlafqualität? Vorschlag: nein.",
              "7. **PMC7794119:** Reicht das Wort „rho“ als Nachweis für Spearman? Vorschlag: nur Sensitivitätsanalyse.", "",
              "## Offen bei den 22", ""]
    for v in ("zurückstellen", "vor Freigabe klären"):
        regeln += [f"### {v} ({je[v]})", "", *liste(vor, v), ""]
    frei = "zur Freigabe vorgeschlagen"
    regeln += [f"### {frei} ({je[frei]})", "", "Hier fehlt nur die Prüfung durch einen Menschen.", "", *liste(vor, frei), "", "## Offen bei den 18", ""]
    for v in ("vor Freigabe klären", "zurückstellen", "nicht in die Hauptanalyse"):
        regeln += [f"### {v} ({je_o[v]})", "", *liste(offen, v), ""]
    (ordner / "offene_entscheidungen.md").write_text("\n".join(regeln).rstrip() + "\n", encoding="utf-8", newline="\n")
