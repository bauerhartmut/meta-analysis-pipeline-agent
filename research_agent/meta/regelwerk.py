"""Regelwerk fuer Einschluss, Zuordnung und Fallzahl (Schattenbetrieb).

Prueft einen Volltext (JATS-XML) nach festen Regeln und liefert je Regel ein
Urteil mit Fundstelle und Grund. Das Modul

- schreibt nichts, oeffnet keine Datenbank und ruft kein Netz auf,
- ist an keiner Stelle in den Ablauf eingebunden,
- gibt nie etwas frei: jedes Ergebnis ist ein Vorschlag fuer einen Menschen.

Grundlage: analysis/smartphone_regelwerk_20261220/00_protokollaenderung_v2.md.
Ohne klaren Nachweis lautet das Urteil `unsicher`.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from itertools import combinations
from typing import Dict, List, Optional, Sequence, Tuple

VERSION = "0.2-schatten"

AUSSCHLUSS, UNSICHER, KEINER = "ausschluss", "unsicher", "kein_kandidat"
PEARSON, SPEARMAN = "kandidat_pearson", "kandidat_spearman"


@dataclass
class Konstrukt:
    """Woran eine Groesse in Tabellen und Saetzen erkannt wird."""
    ja: str                 # Bezeichnung des Gesamtwerts
    nein: str               # schliesst eine Bezeichnung aus
    kuerzel_von: str        # Langform, deren Kuerzel im Text definiert wird
    gesamt: str = r"$^"     # schlaegt andere Treffer derselben Tabelle
    schwach: str = r"$^"    # zaehlt nur, wenn die Studie eine Skala nennt
    skala: str = r"$^"
    skalen: Dict[str, Tuple[float, float]] = field(default_factory=dict)


SUCHT = Konstrukt(
    ja=r"(smart\s?phone|mobile( |-)?phone|cell( |-)?phone|\bphone\b|\bmobile addiction).{0,30}"
       r"(addict|depend|overuse|over-use|abuse|problem)|(problematic|excessive|compulsive)"
       r".{0,12}(smart\s?phone|mobile|phone)|\bPSU\b|\bPSPU\b|\bPMPU\b|\bSAS[- ]?SV\b|\bMPAI\b"
       r"|\bMPATS\b|\bSABAS\b|\bSAPS\b",
    nein=r"internet|gam(e|ing)|social media|nomophobi|duration|hours|screen|time|onset|first"
         r"|withdrawal|salience|tolerance|interference|daily[- ]life|escap|craving|control"
         r"|parent|risk group|low-risk|high-risk",
    kuerzel_von=r"(smart\s?phone|mobile phone|cell phone)[- ](addiction|dependence|overuse|dependency)"
                r"( scale)?( symptoms)?|problematic (smart\s?phone|mobile phone) use",
    gesamt=r"total|overall|SAS|MPAI|MPATS",
    schwach=r"^(\d+\.?\s*)?(smart\s?phone|mobile( |-)?phone) (use|usage)$",
    skala=r"Smartphone Addiction Scale|\bSAS[- ]?SV\b|Mobile Phone Addiction|\bMPAI\b|\bMPATS\b",
    skalen={"SAS-SV": (10, 60)},
)
SCHLAF = Konstrukt(
    ja=r"sleep(ing)? quality|quality of sleep|\bB?-?PSQI\b|Pittsburgh Sleep",
    nein=r"latency|duration|efficiency|medication|daytime|hygiene|procrast|component|hours"
         r"|subjective sleep|\bgood sleep|stress|anxiety|depress|fatigue",
    kuerzel_von=r"(poor )?sleep quality( index| questionnaire)?( scale)?",
    gesamt=r"PSQI|Pittsburgh|total|global|overall",
    skala=r"\bPSQI\b|Pittsburgh Sleep Quality|Sleep Quality (Questionnaire|Scale|Index)",
    skalen={"PSQI": (0, 21)},
)
NEBEN_OUTCOME = r"insomnia|sleep (disturbance|disorder|problem)"


def glatt(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


_BLOCK = {"p", "title", "sec", "td", "th", "tr", "label", "caption", "list-item", "break", "abstract"}


def _stuecke(knoten):
    yield knoten.text or ""
    for kind in knoten:
        yield from _stuecke(kind)
        if kind.tag in _BLOCK:
            yield " "           # sonst klebt "depression.Methods" zusammen
        yield kind.tail or ""


def _text(knoten) -> str:
    return glatt("".join(_stuecke(knoten))) if knoten is not None else ""


def _befund(regel: str, urteil: str, grund: str, stelle: str = "", **mehr) -> Dict:
    return {"regel": regel, "urteil": urteil, "grund": grund, "stelle": stelle[:400], **mehr}


def lies(xml: str):
    """Das <article>-Element eines PMC- oder Europe-PMC-Volltexts."""
    wurzel = ET.fromstring(xml)
    return wurzel if wurzel.tag == "article" else wurzel.find(".//article")


def _saetze(text: str) -> List[str]:
    teile = re.split(r"(?<=[.!?])\s+(?=[A-Z(*])", text)
    return [t for t in teile if t]


# --- 1. Status ---------------------------------------------------------------

def status(artikel, pubmed: Optional[Dict] = None) -> Dict:
    """Rueckzug, Expression of Concern, Korrektur.

    Nur der eigene Artikelkopf zaehlt: dieselbe Markierung steht auch an
    zitierten Arbeiten im Literaturverzeichnis. `pubmed` ist ein zuvor
    abgerufener Eintrag {arten: [...], verweise: [...], quelle, abgerufen}.
    """
    kopf = artikel.find("front")
    titel = _text(artikel.find("front/article-meta/title-group/article-title"))
    funde = []
    if re.match(r"(?i)\W*(retracted|withdrawn|retraction|removed)\b", titel):
        funde.append(("rueckzug", "Titel", titel))
    if artikel.get("article-type") in ("retraction", "correction", "expression-of-concern"):
        funde.append(("mitteilung", "Artikelart", artikel.get("article-type")))
    if kopf is not None:
        fremd = {id(x) for sub in kopf.iter("sub-article") for x in sub.iter("related-article")}
        for v in kopf.iter("related-article"):
            art = v.get("related-article-type", "")
            ziel = v.get("{http://www.w3.org/1999/xlink}href") or _text(v)[:80]
            if id(v) in fremd:
                continue
            if re.search(r"retraction|withdraw|removal", art):
                funde.append(("rueckzug", "Artikelkopf", f"{art} {ziel}"))
            elif "concern" in art:
                funde.append(("bedenken", "Artikelkopf", f"{art} {ziel}"))
            elif re.search(r"correction|erratum|corrigendum", art):
                funde.append(("korrektur", "Artikelkopf", f"{art} {ziel}"))
    for art in (pubmed or {}).get("arten", []):
        if re.search(r"(?i)retracted publication", art):
            funde.append(("rueckzug", "PubMed", art))
    for v in (pubmed or {}).get("verweise", []):
        typ = v.get("typ", "")
        if re.search(r"(?i)^retraction\s?in|^Retracted\w*In$", typ):
            funde.append(("rueckzug", "PubMed", f"{typ} {v.get('ziel', '')}"))
        elif re.search(r"(?i)concernin", typ):
            funde.append(("bedenken", "PubMed", f"{typ} {v.get('ziel', '')}"))
        elif re.search(r"(?i)^(erratum|corrected\w*)in", typ):
            funde.append(("korrektur", "PubMed", f"{typ} {v.get('ziel', '')}"))
    arten = {f[0] for f in funde}
    stelle = "; ".join(f"{q}: {t}" for _, q, t in funde)
    quellen = ["Artikelkopf"] + ([f"PubMed {pubmed.get('abgerufen', '')}"] if pubmed else [])
    if "rueckzug" in arten:
        return _befund("status", AUSSCHLUSS, "zurückgezogen", stelle, status="zurueckgezogen", quellen=quellen)
    if "mitteilung" in arten:
        return _befund("status", AUSSCHLUSS, "keine Studie, sondern eine Mitteilung", stelle,
                       status="mitteilung", quellen=quellen)
    if "bedenken" in arten:
        return _befund("status", UNSICHER, "Expression of Concern, Hinweis lesen", stelle,
                       status="bedenken", quellen=quellen)
    if "korrektur" in arten:
        return _befund("status", UNSICHER, "Korrektur vorhanden, Hinweis lesen", stelle,
                       status="korrektur", quellen=quellen)
    return _befund("status", "ok", "kein Vermerk gefunden", "", status="ohne Vermerk", quellen=quellen)


# --- 2. Population -----------------------------------------------------------

_HOCHSCHULE = (r"universit(y|ies)|undergraduate|freshm[ae]n|college|medical students?|nursing students?"
               r"|mbbs|higher education|engineering students?|postgraduate|dental students?|pharmacy students?"
               r"|health(care| care| science)? students?|medical undergraduates?")
_SCHULE = r"(high|middle|secondary|junior|primary|elementary|vocational)[- ]school|grades? \d|school students|pupils"
_JUGEND = r"adolescen|teenager|children"
_ANDERE = (r"patients?\b|schizophreni|older adults|elderly|middle-aged|workers|employees|nurses\b|teachers"
           r"|general (public|population)|soldiers|pregnan|couples|parents of|residents\b")
_PERSONEN = r"students?|participants?|undergraduates?|respondents?|adolescents?|adults?|individuals|freshm[ae]n|patients?|workers|teenagers|pupils|children|people|women"


def population(artikel) -> Dict:
    titel = _text(artikel.find("front/article-meta/title-group/article-title"))
    abstrakt = " ".join(_text(a) for a in artikel.findall("front/article-meta/abstract"))
    art = artikel.get("article-type", "")
    if art in ("review-article", "systematic-review", "meta-analysis") or \
            re.search(r"(?i)systematic review|meta-analys|scoping review|narrative review|umbrella review", titel):
        return _befund("population", AUSSCHLUSS, "Übersichtsarbeit", titel, population="andere")

    methoden = []
    for sec in artikel.findall("body//sec"):
        kopfzeile = _text(sec.find("title"))
        if re.search(r"(?i)particip|sample|setting|population|subjects|procedure|recruit|study design|object\b|data"
                     r"|eligib|inclusion|method", kopfzeile):
            methoden += [_text(p) for p in sec.findall("p")]
    # Stichprobensaetze: Zahl plus Personenwort. Sie beschreiben, wer gemessen
    # wurde; Hintergrundsaetze ueber Jugendliche tun das nicht.
    def stichprobe(text):
        return [s for s in _saetze(text)
                if re.search(rf"(?i)\d[\d,.]*\D{{0,60}}\b({_PERSONEN})\b|\b({_PERSONEN})\b.{{0,60}}"
                             r"\b(recruited|enrolled|selected|surveyed|participated|included|aged)", s)
                and not re.search(r"(?i)meta-analys|previous|worldwide|globally|prevalence of .* (was|is) (estimated|reported) ", s)]
    kern = [titel] + stichprobe(abstrakt)
    lang = kern + [s for m in methoden for s in stichprobe(m)]
    k, m = " ".join(kern), " ".join(lang)

    def hat(muster, text):
        t = re.search(rf"(?i)({muster})", text)
        return t.group(0) if t else ""

    def zeig(muster):
        for s in lang:
            if re.search(rf"(?i)({muster})", s):
                return s
        return k[:300]

    hoch = hat(_HOCHSCHULE, k) or hat(_HOCHSCHULE, m)
    schule, jugend, andere = hat(_SCHULE, k), hat(_JUGEND, k), hat(_ANDERE, k)
    if schule and not hat(_HOCHSCHULE, k):
        return _befund("population", AUSSCHLUSS, f"Schüler ({schule})", zeig(_SCHULE), population="schueler")
    if jugend and not hat(_HOCHSCHULE, k):
        return _befund("population", AUSSCHLUSS, f"Jugendliche ({jugend})", zeig(_JUGEND), population="jugendliche")
    if not hoch:
        if andere:
            return _befund("population", AUSSCHLUSS, f"andere Population ({andere})", zeig(_ANDERE), population="andere")
        if hat(r"\badults?\b", k):
            return _befund("population", AUSSCHLUSS, "allgemeine Erwachsene", zeig(r"\badults?\b"), population="erwachsene")
        return _befund("population", UNSICHER, "keine Stichprobe erkannt", k, population="unklar")
    student = hat(r"students?|undergraduate|freshm[ae]n", k)
    if andere and not student:
        return _befund("population", AUSSCHLUSS, f"andere Population ({andere})", zeig(_ANDERE), population="andere")
    if not student:
        wort = "erwachsene" if hat(r"\badults?\b|aged 18", m) else "unklar"
        return _befund("population", UNSICHER, "Hochschule genannt, aber keine Studierenden als Stichprobe",
                       zeig(_HOCHSCHULE), population=wort)
    ganz = " ".join(methoden)
    misch = hat(r"general public|and workers|workers and|and (staff|employees|faculty)|students? and (the )?(public|teachers|nurses)", m) \
        or hat(r"general public|the public (were|was|through)", ganz) or schule or jugend
    if misch:
        return _befund("population", UNSICHER, f"gemischte Stichprobe möglich ({misch})",
                       next((s for s in _saetze(abstrakt + " " + ganz) if misch in s), zeig(_HOCHSCHULE)),
                       population="gemischt")
    jung = re.search(r"(?i)aged?( between| from)? (1[0-7]) ?(to|and|[-–−]|years)", m) or \
        re.search(r"(?i)parental consent|minor participants|consent (of|from) (their )?parents", ganz)
    if jung:
        return _befund("population", UNSICHER, "Minderjährige in der Stichprobe", jung.group(0), population="unklar")
    return _befund("population", "ok", "Studierende an Hochschulen", zeig(_HOCHSCHULE), population="studierende")


# --- 3. Korrelation ----------------------------------------------------------

_ZAHL = re.compile(r"^[^\d\-−–.]{0,2}\s*([-−–]?)\s*([01]?[.,]\d{1,4})(?!\d)")


def _zahl(zelle: str) -> Optional[str]:
    """Der Korrelationswert einer Zelle, wie gedruckt (Minus vereinheitlicht)."""
    t = _ZAHL.match(zelle or "")
    if not t or re.search(r"±|\(\s*\d+(\.\d+)?\s*%?\s*\)|%", zelle):
        return None
    wert = t.group(2).replace(",", ".")
    if wert.startswith("."):
        wert = "0" + wert
    return ("-" if t.group(1) else "") + wert if abs(float(wert)) < 1 else None


def _gitter(tabelle) -> List[List[str]]:
    """Tabellenzellen mit aufgeloesten colspan/rowspan."""
    offen: Dict[int, Tuple[int, str]] = {}
    zeilen = []
    for tr in tabelle.iter("tr"):
        zeile: List[str] = []

        def nachziehen():
            while len(zeile) in offen:
                s = len(zeile)
                rest, wert = offen[s]
                zeile.append(wert)
                if rest > 1:
                    offen[s] = (rest - 1, wert)
                else:
                    del offen[s]
        for zelle in tr:
            if zelle.tag not in ("td", "th"):
                continue
            nachziehen()
            wert = _text(zelle)
            for _ in range(int(zelle.get("colspan") or 1)):
                if int(zelle.get("rowspan") or 1) > 1:
                    offen[len(zeile)] = (int(zelle.get("rowspan")) - 1, wert)
                zeile.append(wert)
        nachziehen()
        zeilen.append(zeile)
    return zeilen


def _kuerzel(text: str, langform: str) -> List[str]:
    """Kuerzel, die der Text selbst fuer die Langform einfuehrt: `... (SA)`."""
    funde = re.findall(rf"(?i:{langform})\s*\(([A-Z][A-Za-z-]{{1,6}})\)", text)
    namen = [f[-1] if isinstance(f, tuple) else f for f in funde]
    return sorted({n for n in namen if sum(c.isupper() for c in n) >= 2})


class _Erkenner:
    def __init__(self, konstrukt: Konstrukt, text: str):
        self.k = konstrukt
        # SAS heisst in manchen Arbeiten Self-Rating Anxiety Scale.
        fremd = {"SAS"} if re.search(r"(?i)anxiety scale \(SAS\)", text) else set()
        kz = [re.escape(x) for x in _kuerzel(text, konstrukt.kuerzel_von) if x not in fremd]
        if konstrukt is SUCHT and not fremd and re.search(r"Smart\s?phone [Aa]ddiction [Ss]cale", text):
            kz.append("SAS")
        self.kurz = re.compile(rf"(?<![\w-])({'|'.join(kz)})(?![\w-])") if kz else None
        self.mit_skala = bool(re.search(konstrukt.skala, text))

    def satzteil(self, text: str) -> bool:
        return bool(re.search(self.k.ja, text, re.I) or (self.kurz and self.kurz.search(text)))

    def label(self, text: str) -> str:
        """'' | 'ja' | 'schwach' | 'gesamt' fuer eine Zeilen- oder Spaltenbezeichnung."""
        if not text or len(text) > 120 or re.search(self.k.nein, text, re.I):
            return ""
        if self.satzteil(text):
            return "gesamt" if re.search(self.k.gesamt, text) else "ja"
        return "schwach" if self.mit_skala and re.search(self.k.schwach, text, re.I) else ""


_NR = re.compile(r"^\(?(\d{1,2})\)?[.):]?\s*")


def _aus_tabelle(tw, sucht: _Erkenner, schlaf: _Erkenner) -> List[Dict]:
    titel = glatt(_text(tw.find("label")) + " " + _text(tw.find("caption")))
    fuss = _text(tw.find("table-wrap-foot"))
    tabelle = tw.find(".//table")
    if tabelle is None:
        return []
    gitter = _gitter(tabelle)
    alles = titel + " " + fuss + " " + " ".join(" ".join(z) for z in gitter[:3])
    if re.search(r"(?i)regression|mediat|path coeff|indirect effect|moderat|fit ind|goodness|partial corr|validity|pilot", titel):
        return []
    if not re.search(r"(?i)correl|pearson|spearman|\br\b|rₛ|ρ|relationship", alles):
        return []
    # Kopf: Zeilen bis zur ersten Zeile mit Zahlenwerten oder Diagonale.
    def datenzeile(z):
        return any(_zahl(c) or re.fullmatch(r"1(\.0+)?|[-–—−‒]", c) for c in z[1:])
    kopf_ende = next((i for i, z in enumerate(gitter) if i and datenzeile(z)), None)
    if kopf_ende is None:
        return []
    while kopf_ende > 1 and gitter[kopf_ende - 1] and gitter[kopf_ende - 1][0] and \
            not any(gitter[kopf_ende - 1][1:]):
        kopf_ende -= 1          # Zwischenzeile mit dem Namen gehoert zu den Daten
    breite = max(len(z) for z in gitter)
    spalten = []
    for s in range(breite):
        teile = []
        for z in gitter[:kopf_ende]:
            if s < len(z) and z[s] and z[s] not in teile:
                teile.append(z[s])
        spalten.append(teile)
    # Zeilen mit Nummer und Bezeichnung
    zeilen, name = [], ""
    for z in gitter[kopf_ende:]:
        if not z or not any(z):
            continue
        erst = z[0]
        if re.fullmatch(r"\(?\d{1,2}\)?\.?", erst) and len(z) > 1:
            nr, name, start = int(re.sub(r"\D", "", erst)), z[1], 2
        else:
            n = _NR.match(erst)
            nr = int(n.group(1)) if n and len(erst) > n.end() else None
            statistik = re.match(r"(?i)(pearson|spearman|correlation|r$|rho|ρ|coefficient)", erst)
            if re.match(r"(?i)(p\b|p[- ]?value|sig|n$|95)", erst):
                continue
            if not (statistik or not erst):
                name = erst
            elif statistik and not name:
                continue
            start = 1
        # SPSS-Form: "R Pearson" oder "p" in der zweiten Spalte
        if len(z) > start and re.match(r"(?i)(p$|p[- ]?value|sig|n$)", z[start]):
            continue
        zeilen.append((nr, name, start, z))
    namen, reihe = {}, []
    for nr, nm, _, _ in zeilen:
        if nm not in reihe:
            reihe.append(nm)
        if nr is not None:
            namen.setdefault(nr, nm)
    if not namen:
        namen = {i + 1: nm for i, nm in enumerate(reihe)}

    def spaltenname(s):
        for t in reversed(spalten[s]):
            n = re.fullmatch(r"\(?(\d{1,2})\)?\.?", t)
            if n:
                return namen.get(int(n.group(1)), "")
            if not re.fullmatch(r"(?i)r|p|ρ|rho|pearson.*|spearman.*|correlation.*", t):
                return t
        return ""

    funde = []
    for nr, nm, start, z in zeilen:
        for s in range(start, len(z)):
            wert = _zahl(z[s])
            if wert is None:
                continue
            sp = spaltenname(s)
            if re.fullmatch(r"(?i)p|p[- ]?value|sig.*", " ".join(spalten[s][-1:])):
                continue
            for a, b in ((nm, sp), (sp, nm)):
                la, lb = sucht.label(a), schlaf.label(b)
                neben = not lb and re.search(NEBEN_OUTCOME, b, re.I) and not re.search(schlaf.k.nein, b, re.I)
                if la and (lb or neben):
                    funde.append({"r": wert, "ort": titel[:160], "zeile": nm, "spalte": sp, "zelle": z[s],
                                  "sucht": la, "schlaf": lb or "neben", "quelle": "tabelle",
                                  "umfeld": glatt(titel + " | " + fuss + " | " + " ".join(sum(spalten, []))
                                                  + " | " + " ".join(z[:3]))})
                    break
    return funde


_R_TEXT = re.compile(r"(?<![\w.])(r ?ₛ|r ?s|rho|ρ|r|R)(?:\s*\(\d+\))?\s*(=|of|:)\s*([-−–]?\s*[01]?\.\d{1,4})")


def _aus_saetzen(artikel, sucht: _Erkenner, schlaf: _Erkenner) -> List[Dict]:
    funde = []
    quellen = [("Zusammenfassung", a) for a in artikel.findall("front/article-meta/abstract")]
    for sec in artikel.findall("body/sec"):
        kopf = _text(sec.find("title"))
        if re.search(r"(?i)introduc|background|discuss|conclu|limitation|hypothes|literature", kopf) and \
                not re.search(r"(?i)result", kopf):
            continue
        quellen.append((kopf or "Text", sec))
    for ort, knoten in quellen:
        absaetze = [p for p in knoten.iter("p")] or [knoten]
        for p in absaetze:
            zitiert = {glatt(x.text) for x in p.iter("xref") if x.get("ref-type") == "bibr"}
            for satz in _saetze(_text(p)):
                treffer = list(_R_TEXT.finditer(satz))
                if not treffer or re.search(r"(?i)et al|previous|meta-analys|reported by|sample size", satz):
                    continue
                if zitiert and re.search(r"\[\s*\d+|\(\s*\d+\s*\)", satz):
                    continue
                vorn = 0
                erster = satz[:treffer[0].start()]
                verb = re.search(r"(?i)correlat|associat|relat(ed|ionship)", erster)
                subjekt = erster[:verb.start()] if verb else ""
                for t in treffer:
                    teil = satz[vorn:t.start()]
                    vorn = t.end()
                    a, b = sucht.satzteil(teil), schlaf.satzteil(teil)
                    mit = re.split(r"(?i)\bwith\b", teil)
                    # "X korreliert mit A und B": beide Groessen hinter "with"
                    # heisst, dass der Wert zu X gehoert; keine dahinter ebenso.
                    if a and b and len(mit) > 1 and not re.search(r"(?i)\bbetween\b", teil) and \
                            sucht.satzteil(mit[-1]) == schlaf.satzteil(mit[-1]):
                        continue
                    # Aufzaehlung: das Subjekt am Satzanfang, das Gegenstueck
                    # unmittelbar vor dem Wert.
                    if not (a and b):
                        ende = re.split(r"[;,]|\band\b", teil)[-1] or teil
                        if not ((b and schlaf.satzteil(ende) and sucht.satzteil(subjekt) and not schlaf.satzteil(subjekt)) or
                                (a and sucht.satzteil(ende) and schlaf.satzteil(subjekt) and not sucht.satzteil(subjekt))):
                            continue
                    if re.search(r"(?i)" + schlaf.k.nein.replace("stress|anxiety|depress|fatigue", "subjective sleep"), teil):
                        continue
                    # "(r = a; r = b)" zaehlt mehrere Werte parallel auf: nicht zuordnen.
                    if re.search(r"^[^)]*;\s*(r|ρ|rho)\s*=", satz[t.end():]) or \
                            re.search(r"(r|ρ|rho)\s*=[^()]*;[^()]*$", satz[:t.start()]):
                        continue
                    wert = re.sub(r"\s", "", t.group(3)).replace("−", "-").replace("–", "-")
                    wert = wert.replace("-.", "-0.") if wert.startswith("-.") else ("0" + wert if wert.startswith(".") else wert)
                    funde.append({"r": wert, "ort": ort, "satz": satz[:500], "quelle": "satz",
                                  "zeichen": t.group(1), "umfeld": satz})
    return funde


_R_LOSE = re.compile(r"(?<![\w.])(r ?ₛ|r ?s|rho|ρ|r|R|coefficients?)\s*(\(\d+\)|=|of|:|was)?\s*[-−–]?\s*[01]?[.,]\d{2,4}(?!\d)")


def _hinweise(artikel, sucht: _Erkenner, schlaf: _Erkenner) -> List[str]:
    """Stellen, die nach einer Korrelation des Paares aussehen, aber nicht zuzuordnen sind."""
    stellen = []
    # Hier zaehlt jede Spur: Kuerzel auch mit Anhaengsel (PSQIP2, SAS-SF), und
    # eine Matrix mit der Sucht genuegt, wenn die Arbeit vom Schlaf handelt.
    kurz = re.compile("|".join([r"SAS(?=[- ]?[A-Z]|P?\d|\b)", r"MPAI", r"PSU"] +
                               ([sucht.kurz.pattern] if sucht.kurz else [])))

    def spur(text):
        return sucht.satzteil(text) or bool(kurz.search(text))
    kopf = " ".join(_text(x) for x in artikel.findall("front/article-meta/title-group") + artikel.findall("front/article-meta/abstract"))
    vom_schlaf = bool(re.search(r"(?i)sleep", kopf))
    for tw in artikel.iter("table-wrap"):
        titel = glatt(_text(tw.find("label")) + " " + _text(tw.find("caption")))
        ganz = _text(tw)
        if re.search(r"(?i)regression|mediat|path coeff|indirect effect|moderat|fit ind|hypothes", titel):
            continue
        diagonale = sum(any(re.fullmatch(r"1(\.0+)?|[-–—−]", _text(c)) for c in tr) for tr in tw.iter("tr")) >= 2
        if (diagonale or re.search(r"(?i)correl|pearson|spearman", titel)) and \
                spur(ganz) and vom_schlaf and re.search(r"0?\.\d\d", ganz):
            stellen.append(titel[:200])
    for sec in artikel.findall("front/article-meta/abstract") + artikel.findall("body/sec"):
        if re.search(r"(?i)introduc|background|discuss|conclu|literature", _text(sec.find("title"))) and \
                not re.search(r"(?i)result", _text(sec.find("title"))):
            continue
        for knoten in [*sec.iter("p"), *sec.iter("caption")]:
            for satz in _saetze(_text(knoten)):
                if _R_LOSE.search(satz) and spur(satz) and re.search(r"(?i)sleep|PSQI", satz) and \
                        not re.search(r"(?i)et al|previous|\[\s*\d+", satz):
                    stellen.append(satz[:300])
    return stellen


def korrelation(artikel, sucht: Konstrukt = SUCHT, schlaf: Konstrukt = SCHLAF) -> Dict:
    text = _text(artikel)
    es, el = _Erkenner(sucht, text), _Erkenner(schlaf, text)
    tab = [f for tw in artikel.iter("table-wrap") for f in _aus_tabelle(tw, es, el)]
    haupt = [f for f in tab if f["schlaf"] != "neben"]
    # Steht ein Gesamtwert in der Tabelle, sind die uebrigen Treffer Teilwerte.
    for seite in ("schlaf", "sucht"):
        if any(f[seite] == "gesamt" for f in haupt):
            haupt = [f for f in haupt if f[seite] == "gesamt"]
    satz = _aus_saetzen(artikel, es, el)
    funde = haupt or satz

    def zahl(f):
        return round(float(f["r"]), 2)
    if not funde:
        neben = sorted({f["r"] for f in tab})
        if neben:
            return _befund("korrelation", UNSICHER, "nur Schlafstörung oder Insomnie, kein Schlafqualitätswert",
                           tab[0]["ort"], werte=neben, funde=tab[:6])
        hinweise = _hinweise(artikel, es, el)
        if hinweise:
            return _befund("korrelation", UNSICHER, "Korrelation angedeutet, Zuordnung nicht gelungen",
                           hinweise[0], werte=[], funde=[], hinweise=hinweise[:6])
        return _befund("korrelation", KEINER, "keine Korrelation dieses Paares gefunden", "", werte=[], funde=[])
    werte = sorted({f["r"] for f in funde}, key=lambda w: (-len(w), w))
    eindeutig = len({zahl(f) for f in funde}) == 1
    stelle = (f"{funde[0]['ort']} | Zeile '{funde[0]['zeile']}' x Spalte '{funde[0]['spalte']}' = {funde[0]['zelle']}"
              if funde[0]["quelle"] == "tabelle" else funde[0]["satz"])
    if not eindeutig:
        return _befund("korrelation", UNSICHER, "mehrere verschiedene Werte: " + ", ".join(werte), stelle,
                       werte=werte, funde=funde[:8])
    fremd = sorted({f["r"] for f in satz if zahl(f) != zahl(funde[0])}) if haupt else []
    if fremd:
        return _befund("korrelation", UNSICHER, f"Tabelle {werte[0]}, Text {', '.join(fremd)}", stelle,
                       werte=werte + fremd, funde=(funde + satz)[:8])
    if any(re.search(r"(?i)\bestimated (r\b|correl)", x) for x in
           [f["umfeld"] for f in tab + satz] + [_text(tw) for tw in artikel.iter("table-wrap")]):
        return _befund("korrelation", UNSICHER, "Wert ist als geschätzt bezeichnet", stelle, werte=werte[:1], funde=funde[:4])
    schwach = all(f.get("sucht") == "schwach" for f in funde)
    return _befund("korrelation", "ok", "Zeile und Spalte eindeutig" if haupt else "Satz nennt beide Größen",
                   stelle, werte=werte[:1], funde=funde[:4], schwaches_label=schwach)


# --- 4. Korrelationsart --------------------------------------------------------

_PEARSON = r"pearson(?!['’]?s? (chi|χ))|person product|product[- ]moment"
# ρ und rs zaehlen nur mit Wert: "ρ" steht auch fuer andere Groessen.
_SPEARMAN = r"spearman|rank[- ]order corr|r ?ₛ|(?-i:\brs|ρ)\s*=|\brho\b"


def korrelationsart(artikel, korr: Dict) -> Dict:
    umfeld = " ".join(f["umfeld"] for f in korr.get("funde", [])[:4])
    ganz = " ".join(_text(p) for p in artikel.iter("p"))
    for ort, text in (("Fundstelle", umfeld), ("Text", ganz)):
        p, s = re.search(_PEARSON, text, re.I), re.search(_SPEARMAN, text, re.I)
        if p and not s:
            return _befund("korrelationsart", "ok", f"Pearson ({ort})", text[max(0, p.start() - 100):p.end() + 100], art="Pearson")
        if s and not p:
            return _befund("korrelationsart", "ok", f"Spearman ({ort})", text[max(0, s.start() - 100):s.end() + 100], art="Spearman")
        if p and s:
            return _befund("korrelationsart", UNSICHER, f"Pearson und Spearman genannt ({ort})",
                           text[max(0, p.start() - 60):p.end() + 60] + " … " + text[max(0, s.start() - 60):s.end() + 60], art="unklar")
    return _befund("korrelationsart", UNSICHER, "Korrelationsart nicht genannt", "", art="unklar")


# --- 5. Fallzahl ---------------------------------------------------------------

_N = r"(?<![\d.,])(\d{1,3}(?:[, ]\d{3})+|\d{2,6})"
_LEUTE = rf"(?:(?!fe?males?)[\w-]+,? ){{0,6}}(?:{_PERSONEN}|questionnaires|responses|surveys|valid)"
_AUSGEWERTET = [
    rf"{_N} (?:valid|effective|usable|complete[d]?)\b", rf"valid (?:questionnaires|responses|samples?)[^.]{{0,25}}?\b(?:was|were|of|:) {_N}",
    rf"{_N} (?:questionnaires|responses) (?:were|was) (?:valid|effective|returned|retained)",
    rf"final (?:\w+ )?sample[^.]{{0,40}}?{_N}", rf"{_N} (?:\w+ ){{0,3}}(?:were|was) (?:included in|retained|analy[sz]ed)",
]
_GESAMT = [
    rf"(?:total(?: number)? of|sample of|among|included|involving|with|on|comprised|from) {_N} {_LEUTE}",
    rf"{_N} {_LEUTE} (?:participated|completed|were included|were recruited|took part|were enrolled)",
    rf"(?:study|survey|participants) included {_N}",
]
_NICHT_N = r"(?i)distributed|approach|invited|minimum|required|estimated|initially|calculated|population of|target|eligible|excluded|pilot|prevalence|meta-analys|initial measurement|[Tt]1\)"


def _n_zahl(roh: str) -> int:
    return int(re.sub(r"\D", "", roh))


def fallzahl(artikel, korr: Dict) -> Dict:
    umfeld = " ".join(f["umfeld"] for f in korr.get("funde", []) if f["quelle"] == "tabelle")
    tab = {_n_zahl(x) for x in re.findall(rf"\b[Nn] ?= ?{_N}", umfeld)}
    absaetze = [_text(a) for a in artikel.findall("front/article-meta/abstract")]
    for sec in artikel.findall("body/sec"):
        if not re.search(r"(?i)introduc|background|discuss|conclu|literature", _text(sec.find("title"))):
            absaetze += [_text(p) for p in sec.iter("p")]
    stufen: Dict[str, Dict[int, str]] = {"ausgewertet": {}, "gesamt": {}}
    verworfen: Dict[int, str] = {}
    for text in absaetze:
        for satz in _saetze(text):
            for stufe, muster in (("ausgewertet", _AUSGEWERTET), ("gesamt", _GESAMT)):
                for mu in muster:
                    for t in re.finditer(mu, satz, re.I):
                        n = _n_zahl(t.group(1))
                        # Teilgruppen (nach Geschlecht) sind nicht die Stichprobe.
                        if re.match(r"\s?%", satz[t.end(1):]) or re.match(r"\W{0,3}(\(\S+\) )?(fe)?males?\b|\W{0,3}(wo)?men\b", satz[t.end(1):]):
                            continue
                        if n < 20 or 1900 <= n <= 2035 and "," not in t.group(1) and not re.search(_LEUTE, satz[t.start():t.end() + 30]):
                            continue
                        davor = satz[max(0, t.start() - 45):t.end() + 35] if stufe == "gesamt" else satz[max(0, t.start() - 5):t.end()]
                        (verworfen if re.search(_NICHT_N, davor) else stufen[stufe]).setdefault(n, satz[:300])
    if len(tab) == 1:
        n = next(iter(tab))
        fest = stufen["ausgewertet"]
        if fest and n not in fest and n > max(fest):
            return _befund("fallzahl", UNSICHER, f"Tabelle N = {n}, ausgewertet {sorted(fest)}", next(iter(fest.values())), n=None, kandidaten=sorted({n, *fest}))
        return _befund("fallzahl", "ok", "N steht an der Tabelle", umfeld, n=n, kandidaten=sorted({n, *stufen['ausgewertet'], *stufen['gesamt']}))
    alle = sorted({*stufen["ausgewertet"], *stufen["gesamt"]})
    for stufe in ("ausgewertet", "gesamt"):
        k = {n: s for n, s in stufen[stufe].items() if n not in verworfen or stufe == "ausgewertet"}
        if len(k) == 1:
            n, satz = next(iter(k.items()))
            return _befund("fallzahl", "ok", f"Stichprobe ({stufe})", satz, n=n, kandidaten=alle, nicht_gezaehlt=sorted(verworfen))
        if len(k) > 1:
            return _befund("fallzahl", UNSICHER, f"mehrere Fallzahlen ({stufe}): {sorted(k)}", next(iter(k.values())), n=None,
                           kandidaten=alle, nicht_gezaehlt=sorted(verworfen))
    return _befund("fallzahl", UNSICHER, "keine Fallzahl erkannt", "", n=None, kandidaten=alle, nicht_gezaehlt=sorted(verworfen))


# --- 6. Richtung und Skalengrenzen ----------------------------------------------

def richtung(artikel, korr: Dict) -> Dict:
    ganz = " ".join(_text(p) for p in artikel.iter("p"))
    schlecht = gut = ""
    for s in _saetze(ganz):
        if not re.search(r"(?i)sleep|PSQI", s) or not re.search(r"(?i)scor|item|scale|value", s):
            continue
        if re.search(r"(?i)higher[^.;]{0,90}(poor|worse|lower sleep|lower quality|more severe|greater sleep d)|lower[^.;]{0,40}better"
                     r"|increase[^.;]{0,60}decrease|>\s?[57][^.;]{0,60}(poor|bad)|poor sleep[^.;]{0,40}>\s?[57]|5 or (more|higher|above)[^.;]{0,60}poor", s):
            schlecht = schlecht or s
        if re.search(r"(?i)higher[^.;]{0,90}(better|good)|very poor\W{1,3}to \d", s) and not re.search(r"(?i)lower[^.;]{0,40}better", s):
            gut = gut or s
    if re.search(r"(?i)sleep quality[^.]{0,80}single[- ](item|question)|single[- ](item|question)[^.]{0,80}sleep", ganz):
        return _befund("richtung", UNSICHER, "Schlafqualität nur mit einer Einzelfrage gemessen", gut or schlecht, hoch="unklar")
    hoch = "gut" if gut and not schlecht else "schlecht" if schlecht and not gut else ""
    if not hoch and not gut and re.search(r"\bPSQI\b|Pittsburgh Sleep", ganz):
        hoch, schlecht = "schlecht", "PSQI, übliche Auswertung; im Text nicht ausdrücklich genannt"
    werte = [float(w) for w in korr.get("werte", [])[:1]]
    if werte and werte[0] < 0:
        return _befund("richtung", UNSICHER, f"negativer Wert, Skalenrichtung laut Text: hoch = {hoch or 'unklar'}", gut or schlecht, hoch=hoch or "unklar")
    if hoch == "schlecht":
        return _befund("richtung", "ok", "hoher Wert = schlechterer Schlaf", schlecht, hoch=hoch)
    return _befund("richtung", UNSICHER, "Skalenrichtung nicht eindeutig", gut or schlecht, hoch=hoch or "unklar")


def skalengrenzen(artikel) -> Dict:
    """Meldet Mittelwerte, die auf der genannten Skala nicht vorkommen koennen."""
    ganz = _text(artikel)
    es, el = _Erkenner(SUCHT, ganz), _Erkenner(SCHLAF, ganz)
    meldungen = []
    for tw in artikel.iter("table-wrap"):
        for tr in tw.iter("tr"):
            z = [_text(c) for c in tr if c.tag in ("td", "th")]
            for i, zelle in enumerate(z):
                m = re.match(r"(\d+(?:\.\d+)?)\s*(±|\()\s*\d", zelle)
                if not m or not z[0] or re.search(r"n\s?\(%\)|%", " ".join(z[:2]) + zelle):
                    continue
                name = z[1] if re.fullmatch(r"\d{1,2}\.?", z[0]) and len(z) > 1 else z[0]
                wert = float(m.group(1))
                if el.label(name) and re.search(r"\bPSQI\b", ganz) and wert > 21:
                    meldungen.append(f"{name}: Mittelwert {wert} über dem PSQI-Höchstwert 21")
                if es.label(name) and re.search(r"SAS[- ]?SV", ganz) and (wert > 60 or 6 < wert < 10):
                    meldungen.append(f"{name}: Mittelwert {wert} außerhalb von SAS-SV 10 bis 60")
                break
    meldungen = sorted(set(meldungen))
    return _befund("skalengrenzen", "meldung" if meldungen else "ok", "; ".join(meldungen) or "keine Auffälligkeit", "")


# --- 7. Ueberschneidung -----------------------------------------------------------

def merkmale(artikel) -> Dict:
    meta = artikel.find("front/article-meta")
    autoren = set()
    for c in (meta.iter("contrib") if meta is not None else []):
        if c.get("contrib-type") in (None, "author") and c.find(".//surname") is not None:
            autoren.add(_text(c.find(".//surname")).lower() + " " + _text(c.find(".//given-names")).lower())
    methode = " ".join(_text(p) for sec in artikel.findall("body/sec")
                       if re.search(r"(?i)method|material|particip", _text(sec.find("title"))) for p in sec.iter("p"))
    quelle = " ".join(_text(a) for a in artikel.findall("front/article-meta/abstract")) + " " + methode
    orte = {glatt(o).lower() for o in re.findall(r"((?:[A-Z][\w-]+ ){1,4}(?:University|College|Institute))", quelle)}
    orte = {o for o in orte if not re.search(r"ethics|sleep|review|^the (university|college)$|chinese college|medical college$", o)}
    monate = "January|February|March|April|May|June|July|August|September|October|November|December"
    zeiten = {f"{m} {j}" for m, j in re.findall(rf"({monate})(?: \d{{1,2}},?)?,? (20\d\d)", methode)}
    return {"autoren": sorted(autoren), "orte": sorted(orte), "zeiten": sorted(zeiten)}


def ueberschneidungen(studien: Dict[str, Dict]) -> List[Dict]:
    """Paare mit moeglicherweise gleichen Teilnehmern. Nur Meldung.

    `studien`: pmcid -> merkmale() plus `n`.
    """
    paare = []
    for a, b in combinations(sorted(studien), 2):
        x, y = studien[a], studien[b]
        autoren = sorted(set(x["autoren"]) & set(y["autoren"]))
        orte = sorted(set(x["orte"]) & set(y["orte"]))
        zeiten = sorted(set(x["zeiten"]) & set(y["zeiten"]))
        gleich_n = bool(x.get("n")) and x.get("n") == y.get("n")
        if len(autoren) >= 2 or (orte and (zeiten or gleich_n)) or (gleich_n and (autoren or zeiten)):
            paare.append({"a": a, "b": b, "autoren": autoren, "orte": orte, "zeiten": zeiten, "gleiches_n": gleich_n})
    return paare


# --- Gesamturteil -------------------------------------------------------------------

def beurteile(xml: str, pubmed: Optional[Dict] = None) -> Dict:
    """Alle Regeln auf einen Volltext. Ergebnis ist ein Vorschlag, keine Freigabe."""
    artikel = lies(xml)
    st, pop = status(artikel, pubmed), population(artikel)
    korr = korrelation(artikel)
    befunde = [st, pop, korr]
    if korr["urteil"] != KEINER:
        befunde += [korrelationsart(artikel, korr), fallzahl(artikel, korr), richtung(artikel, korr)]
        if korr.get("schwaches_label"):
            befunde.append(_befund("bezeichnung", UNSICHER, "Tabelle nennt nur Smartphone-Nutzung, Skala steht im Text", korr["stelle"]))
    befunde.append(skalengrenzen(artikel))
    je = {b["regel"]: b for b in befunde}
    art = je.get("korrelationsart", {}).get("art", "")
    raus = [b for b in befunde if b["urteil"] == AUSSCHLUSS]
    offen = [b for b in befunde if b["urteil"] == UNSICHER]
    if raus:
        urteil, gruende = AUSSCHLUSS, raus
    elif korr["urteil"] == KEINER:
        urteil, gruende = KEINER, [korr]
    elif offen:
        urteil, gruende = UNSICHER, offen
    else:
        urteil, gruende = (PEARSON if art == "Pearson" else SPEARMAN), [korr]
    return {"version": VERSION, "urteil": urteil, "gruende": [f"{b['regel']}: {b['grund']}" for b in gruende],
            "population": pop.get("population"), "status": st.get("status"), "r": korr.get("werte", []), "art": art,
            "n": je.get("fallzahl", {}).get("n"), "hoch": je.get("richtung", {}).get("hoch", ""),
            "menschliche_freigabe": "nötig", "befunde": befunde, "merkmale": merkmale(artikel)}
