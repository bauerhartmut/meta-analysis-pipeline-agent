"""Datensaetze des neuen Testsatzes nach REGELN.md: aufgenommene mit Spalten und Suchwoertern, abgelehnte mit Grund.
Festgelegt nach Ansicht der Datendateien und vor dem Abruf der Volltexte. Ausgegeben werden nie Werte."""
import importlib.util
import re
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path[:0] = [str(HIER), str(HIER.parent / "validierung_offene_meta_20261221")]
import auswahl_erweitert as erweitert
import gruppen

_plan = importlib.util.spec_from_file_location("suche_v3", HIER / "suche.py")      # eigener Name: im Blutdruck-Ordner liegt eine andere suche.py
suche = importlib.util.module_from_spec(_plan)
_plan.loader.exec_module(suche)

regeln, KEINS = gruppen.regeln, erweitert.KEINS
OUTCOME = {"1": "organizational identification", "2": "work engagement", "4": "organizational citizenship behavior", "5": "organizational commitment", "6": "job satisfaction"}
GEHTEST = {"stair_down": "stair descent time", "stair_up": "stair ascent time", "chair_rise": "chair rise time", "TUG": "timed up and go", "walk_6MWT": "six-minute walk distance",
           "walk_10m": "10 m walking time", "walk_preferred_10m": "10 m preferred walking speed", "walk_400m": "400 m walking time"}
BOTENSTOFF = {"IL-10": "interleukin 10", "IL-6": "interleukin 6", "TNF-a": "tumor necrosis factor alpha", "IFN-y": "interferon gamma"}
SPORT = {"Motivation": ("motivation", r"(?i)motivation"), "Self-Efficacy": ("self-efficacy", r"(?i)self[- ]?efficacy"), "Self Confidence": ("self-confidence", r"(?i)self[- ]?confidence"),
         "Conscientiousness": ("conscientiousness", r"(?i)conscientious"), "Neuroticism": ("neuroticism", r"(?i)neurotic"), "Extraversion": ("extraversion", r"(?i)extr[ao]ver"),
         "Agreeableness": ("agreeableness", r"(?i)agreeabl"), "Openness to experience": ("openness to experience", r"(?i)openness"), "Goal Setting": ("goal setting", r"(?i)goal[- ]?setting"),
         "Emotional Intelligence": ("emotional intelligence", r"(?i)emotional intelligence|\bEI\b"), "Anxiety": ("anxiety", r"(?i)anxi"), "Attention": ("attention", r"(?i)attention"),
         "Stress Management": ("stress management", r"(?i)stress management")}
STEADY = r"(?i)steadi|force (?:fluct|variab|control)|coefficient of variation|\bCV\b"
MUSIK_B = ("Perception", "Production", "Pronunciation", "Proficiency", "Grammar/Syntax", "Vocabulary", "Comprehension", "Discrimination")
VON_AUTOREN = r"(?i)upon request"


def zitat_titel(z):
    """Titel aus einer APA-Angabe: der Satz nach der Jahreszahl in Klammern."""
    m = re.search(r"\((?:19|20)\d\d[a-z]?\)\.\s*(.+?)[.?!…](?:\s|$)", z)
    return m[1] if m else ""


def emp(wort, a, muster):
    return dict(meta="PMC6525137", sha="b7baa546", a=a, muster=muster, r="Correlation", n="Final sample size", autor="Authors", jahr="Year of printed publication", teil=KEINS,
                b=lambda z: f"{z['Type parent peer']} {re.sub(r'[(]low[)] ', '', z['Index RQ'])}".strip(), filter=lambda z: z["empathy in article"].lower() == wort and float(erweitert.zahl(z["Correlation"]) or 0) != 0)


# Je Eintrag: Metaanalyse, Datei (Anfang der SHA-256), a = Wortlaut, muster = Beschriftung von A, b = Wortlaut aus der Zeile, teil = Teilmass-Woerter, Zuordnung ueber titel oder autor + jahr
SAETZE = {
    "verantwortung": dict(meta="PMC8295475", sha="938d6b4b", a="corporate social responsibility", muster=r"(?i)\bCSR\b|social(?:ly)? responsib|corporate citizenship", r="r", n="N", autor="authors", jahr="year",
                          b=lambda z: OUTCOME.get(z["outcm"], ""), filter=lambda z: z["esa"] == "1" and not re.search(r"(?i)continuance|normative|&.*(?:satisf|commit|OCB)|composite", z["opcritf"]),
                          teil=KEINS + r"|environment|communit|employee|customer|philanthrop|ethic|legal|economic|internal|external|stakeholder|discretion"),
    "empathie_gesamt": emp("empathy", "empathy", r"(?i)empath"),
    "empathie_mitgefuehl": emp("empathic concern", "empathic concern", r"(?i)empathic concern|empathetic concern"),
    "empathie_perspektive": emp("perspective taking", "perspective taking", r"(?i)perspective[- ]?taking"),
    "identitaet": dict(meta="PMC8008126", sha="4fe531fd", a="identity", muster=r"(?i)identit|identif", b=lambda z: "pro-environmental behavior", r="r", n="Sample size", titel=lambda z: zitat_titel(z["Article full citation"]),
                       filter=lambda z: z["ID: Individual or Group or Both"] == "I" and len(z["r"].partition(".")[2]) <= 3, teil=KEINS),
    **{f"sport_{k.split()[0].lower()}": dict(meta="PMC12380335", sha="222295fa", a=a, muster=m, b=lambda z: "sport performance", r="r", n="N", titel=lambda z: z["Study Title"],
                                              filter=lambda z, k=k: z["IDV"] == k and z["Inclusion in the research"] == "Y",
                                              teil=KEINS + r"|intrinsic|extrinsic|amotiv|introject|identified|external|cognitive|somatic|state|trait") for k, (a, m) in SPORT.items()},
    "medien": dict(meta="PMC10491482", sha="ed0e7902", a="social media use", muster=r"(?i)social media|social network|\bSNSs?\b|\bSMU\b", b=lambda z: "depression", r="ri", n="ni", titel=lambda z: z["title"],
                   filter=lambda z: not re.search(VON_AUTOREN, z["contact"]) and not re.search(r"(?i)\bT2\b|youtube|instagram|snapchat|facebook|twitter|google|tumblr|qzone|SDQ|average", z["description"]),
                   teil=KEINS + r"|addict|problematic|passive|active|comparison"),
    "schlaf": dict(meta="PMC7139193", sha="83dc563a", a="loneliness", muster=regeln.EINSAM, b=lambda z: {"Quality": "sleep quality", "Insomnia": "insomnia"}[z["Quality/Insomnia"]], r="ri", n="ni",
                   titel=lambda z: z["title"], filter=lambda z: not z["r assumptions"] and not re.search(r"time in bed|social & emotional", z["authors"]), teil=regeln.TEILMASS),
    "interpersonal": dict(meta="PMC12360870", sha="b0a0a60d", a="interpersonal problems", muster=r"(?i)interpersonal (?:problem|distress|difficult)|\bIIP\b", r="r", n="N", autor="Author,Year", jahr="Author,Year",
                          b=lambda z: re.sub(r"(?i)\s*severity|\s*\(.*", "", z["Outcome (meaure or sample size)"]).strip().lower(),
                          filter=lambda z: re.match(r"r\s*=", z["reported_ES"]) and not re.search(r"(?i)treatment|\bmid\b|\bpre\b|comparison", z["Outcome (meaure or sample size)"]),
                          teil=KEINS + r"|cold|domin|vindict|avoid|assert|exploit|nurtur|intrus|affiliat|agency|communion"),
    "musik": dict(meta="PMC11732395", sha="da72b6c3", a="musical ability", muster=r"(?i)music|\bAMMA\b|\bPROMS\b|seashore", r="r", n="N", autor="Study", jahr="Study",
                  b=lambda z: f"second language {z['Language Test'].lower()}" if z["Language Test"] in MUSIK_B else "",
                  filter=lambda z: z["OrigTest"] == "cor" and z["Musical Ability/Training/Intervention"] == "Ability" and z["Musical Measure"] == "Aggregate", teil=KEINS + r"|rhythm|pitch|melod|training|experience"),
    "kraft_bein": dict(meta="PMC12881927", sha="572f24c0", a="force steadiness", muster=STEADY, r="correlation", n="n", autor="authors", jahr="authors", b=lambda z: GEHTEST.get(z["test_funcionalidad"], ""),
                       filter=lambda z: z["variable"] == "CV", teil=KEINS),
    "kraft_hand": dict(meta="PMC12881927", sha="3f4eb860", a="force steadiness", muster=STEADY, r="correlation", n="n", autor="authors", jahr="authors", b=lambda z: "pegboard time",
                       filter=lambda z: z["funcionalidad"] == "Pegboard", teil=KEINS),
    "botenstoffe": dict(meta="PMC11758135", sha="5fece33d", a="depression", muster=r"(?i)depress|\bBDI\b|\bHADS\b|MADRS", r="ri", n="ni", autor="author", jahr="year", b=lambda z: BOTENSTOFF.get(z["cytokine"], ""), teil=KEINS),
    "gruppenleistung": dict(meta="PMC8019454", sha="8c213f52", a="collective intelligence", muster=r"(?i)collective intelligence|\bc[- ]factor\b", r="Effect Size, r", n="n groups", autor="Author_Year", jahr="Author_Year",
                            b=lambda z: "group performance", teil=KEINS),
}
ABGELEHNT = {
    "PMC12975761": "schon benutzt: dieselben 24 Arbeiten wie im Datensatz flow (PMC12988346)",
    "PMC12824080": "Zeilen sind gemittelte Korrelationen je Arbeit, keine einzelnen",
    "PMC7074036": "Datei ist ein Beispiel aus einem fremden Programmpaket und gehört nicht zu dieser Metaanalyse",
    "PMC13184086": "Korrelationen aus Rohdaten neu berechnet, nicht aus den Arbeiten übernommen (Ökologie)",
    "PMC12818966": "r überwiegend aus anderen Kennwerten umgerechnet; Variable A ist je Zeile eine Art oder Gruppe von Schädlingen",
    "PMC11617328": "Effekte aus Tests umgerechnet; die Dateien mit r sind von den Autoren als veraltet abgelegt",
    "PMC7815657": "Effekte aus Gruppenvergleichen umgerechnet, Variablen nicht in der Datei",
    "PMC10831234": "Variable B fehlt, die Datei nennt nur persönlich oder beruflich",
    "PMC11433033": "Datei behandelt ein anderes Thema (Genlänge und Fingerlängen) als die Metaanalyse, Arbeiten nicht zuordenbar",
    "PMC12713896": "Datei nennt Mittelwerte zweier Bedingungen; r ist deren Zusammenhang, kein Variablenpaar",
    "PMC9387777": "r aus Mittelwerten zweier Gruppen umgerechnet",
}


def lies(s) -> list:
    datei = next(next((HIER / "kandidaten").glob(s["sha"] + "*")).glob("datei.*"))
    _, kopf, zeilen = next(iter(suche.tabellen(datei)))
    return [{k: z.get(c, "") for c, k in kopf.items()} for z in zeilen]


def schluessel(s, z) -> str:
    return erweitert.norm(s["titel"](z)) if "titel" in s else erweitert.schluessel(s, z)


def zeilen(name, s, roh=None) -> dict:
    """{Schluessel der Arbeit: [Zeile im Format der alten Pruefung]}; Kennung ist Datensatz und Zeilennummer der Datei."""
    aus = defaultdict(list)
    for nr, z in enumerate(lies(s) if roh is None else roh, 2):
        r = erweitert.zahl(z[s["r"]])
        if not r or abs(Decimal(r)) > 1 or not s.get("filter", lambda z: True)(z):
            continue
        b, k = s["b"](z), schluessel(s, z)
        if regeln.mass_ok(b) and k.strip("|"):
            aus[k].append({"effect_id": f"{name}:{nr}", "ri": r, "ni": erweitert.zahl(z[s["n"]]), "Columna1": b})
    return aus


if __name__ == "__main__":
    for n, s in SAETZE.items():
        x = zeilen(n, s)
        print(f"{n:24} Arbeiten {len(x):4}  Zeilen {sum(map(len, x.values())):4}")
