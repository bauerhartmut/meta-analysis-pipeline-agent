"""Eigener Leser fuer Korrelationsmatrizen in JATS und ihr Abgleich mit Rohdaten. Kein Code der Version 1, 2, 3 oder v3s."""
import math
import re
import warnings
import xml.etree.ElementTree as ET

import numpy as np

ZAHL = re.compile(r"^\(?([-\u2212\u2013\u2010\u2011\u2012]?)\s*(0?[.,\u00b7]\d{1,4}|1[.,]0{1,4}|0[.,]\d{1,4})\)?\s*(?:[*\u2217\u2020\u2021\u00a7#^+]|\b(?:ns|n\.s\.|[a-d])\b|[a-d]$|\s)*(?:[(\[][^()\[\]]*[)\]]\s*[*\u2217]*)?$")
NEBEN = re.compile(r"(?i)^\W*(?:m|sd|s\.d\.?|mean|means|m \(sd\)|mean.*sd.*|std.*|standard dev.*|alpha|cronbach.*|\u03b1|n|range|min.*|max.*|skew.*|kurt.*|ave|cr|vif|tolerance|p|p[- ]?values?|t|f|omega|\u03c9|icc.*)\W*$")
VERSATZ = (0.07, 0.11, 0.13, -0.07)


def lokal(e):
    return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def text(e) -> str:
    return " ".join("".join(e.itertext()).split())


def zelltext(e) -> str:
    """Zellinhalt ohne hochgestellte Fussnoten."""
    def geh(x):
        yield x.text or ""
        for k in x:
            if lokal(k) not in ("sup", "xref"):
                yield from geh(k)
            yield k.tail or ""
    return " ".join("".join(geh(e)).split()) or text(e)


def gitter(tabelle) -> list:
    aus, offen = [], {}
    for tr in (x for x in tabelle.iter() if lokal(x) == "tr"):
        zeile, s = [], 0
        zellen = [z for z in tr if lokal(z) in ("td", "th")]
        while zellen or s in offen:
            if s in offen:
                t, n = offen.pop(s)
                if n > 1:
                    offen[s] = (t, n - 1)
                zeile.append(t)
                s += 1
                continue
            z = zellen.pop(0)
            t = zelltext(z)
            for _ in range(max(1, int(z.get("colspan") or 1) if (z.get("colspan") or "1").isdigit() else 1)):
                r = int(z.get("rowspan") or 1) if (z.get("rowspan") or "1").isdigit() else 1
                if r > 1:
                    offen[s] = (t, r - 1)
                zeile.append(t)
                s += 1
        aus.append(zeile)
    b = max(map(len, aus), default=0)
    return [z + [""] * (b - len(z)) for z in aus]


def koeffizient(t: str):
    """(Zahl, Nachkommastellen, gedruckt) oder None."""
    m = ZAHL.match(t.strip())
    if not m:
        return None
    z = re.sub(r"[,\u00b7]", ".", m[2])
    minus = bool(m[1])
    return (-1 if minus else 1) * float(z), len(z.partition(".")[2]), ("-" if minus else "") + z


def nummer(t: str):
    m = re.match(r"^\W*(?:x|v)?(\d{1,2})(?:\W|$)", t.strip(), re.I)
    return int(m[1]) if m else None


def norm(t: str) -> str:
    return re.sub(r"[^a-z]", "", re.sub(r"^\W*\d+\W*", "", t.lower()))


def matrizen(xml: str) -> list:
    """[{tabelle, titel, namen, zellen {(i, j): (Zahl, Stellen, gedruckt)}}] mit i > j ueber mindestens vier Variablen."""
    aus = []
    for w in (x for x in ET.fromstring(xml).iter() if lokal(x) == "table-wrap"):
        titel = " ".join(text(k) for k in w if lokal(k) in ("label", "caption"))
        fuss = " ".join(text(k) for k in w if lokal(k) == "table-wrap-foot")
        for t in (x for x in w.iter() if lokal(x) == "table"):
            g = gitter(t)
            if not re.search(r"(?i)correl|pearson|spearman|zero.order", titel + " " + fuss + " " + " ".join(" ".join(z) for z in g[:2])):
                continue
            koepfe = sum(1 for h in t.iter() if lokal(h) == "thead" for r in h.iter() if lokal(r) == "tr")
            m = eine(g, koepfe)
            if m:
                aus.append({"tabelle": w.get("id") or "", "titel": titel, "fuss": fuss, **m})
    return aus


UNTERZEILE = re.compile(r"(?i)^\W*(?:p|p[- ]?values?|sig\.?.*|n|df|95 ?%.*|.*confidence.*|.*\bci\b.*|upper|lower|bca.*|bootstrap.*)\W*$")


def _diagonale(zeilen: list, spalten: list) -> dict:
    """Spalte -> Zeile, wenn (fast) jede Spalte genau eine 1 oder einen Strich hat und diese Stellen von links nach rechts absteigen."""
    d = {}
    for s in spalten:
        z = [i for i, r in enumerate(zeilen) if re.fullmatch(r"1(?:[.,]0+)?|[-\u2212\u2013\u2014]+", r[s].strip())]
        if len(z) == 1:
            d[s] = z[0]
    folge = [d[s] for s in sorted(d)]
    return d if len(d) >= 4 and len(d) >= len(spalten) - 1 and all(b == a + 1 for a, b in zip(folge, folge[1:])) else {}


def eine(g: list, koepfe: int = 0):
    if len(g) < 4:
        return None
    erste = next((i for i, z in enumerate(g) if sum(koeffizient(c) is not None for c in z[1:]) >= 1), None)
    if not erste:
        return None
    # Die Zeile mit der ersten Variable hat oft nur "1" oder Striche.
    while erste > 1 and g[erste - 1][0] and not norm(g[erste - 1][0]) in ("", "variable", "variables") and any(re.match(r"^(1|[-\u2013\u2014\u2212]+)$", c) for c in g[erste - 1][1:]):
        erste -= 1
    if 0 < koepfe < erste:                                         # was im Tabellenkoerper steht, ist kein Kopf
        erste = koepfe
    kopf = [" ".join(dict.fromkeys(z[s] for z in g[:erste] if z[s])) for s in range(len(g[0]))]
    letzter = [next((z[s] for z in reversed(g[:erste]) if z[s]), "") for s in range(len(g[0]))]
    # Die erste Variable eines unteren Dreiecks hat oft eine leere Zeile. Sie zaehlt nur, wenn ihre Nummer oder ihr Name auch eine Spalte benennt.
    leere = next((z for z in reversed(g[max(1, erste - 2):erste + 1]) if z[0] and not any(z[1:])), None)
    if leere is not None and not (nummer(leere[0]) == 1 and any(nummer(c) == 1 for c in letzter[1:] + kopf[1:]) or norm(leere[0]) and norm(leere[0]) in {norm(c) for c in letzter[1:]}):
        leere = None
    if leere is not None and not any(z is leere for z in g[erste:]):
        erste = next(i for i, z in enumerate(g) if z is leere)
        kopf = [" ".join(dict.fromkeys(z[s] for z in g[:erste] if z[s])) for s in range(len(g[0]))]
    zeilen = [z for z in g[erste:] if (z is leere or any(c for c in z[1:])) and not UNTERZEILE.match(z[1]) and not (len(set(z)) == 1)]
    namensspalte = 0
    if zeilen and all(re.fullmatch(r"\W*\d{0,2}\W*", z[0]) for z in zeilen) and any(re.search(r"[A-Za-z]{2}", z[1]) for z in zeilen):
        namensspalte = 1
    namen = [z[namensspalte] if namensspalte == 0 else (z[0] + " " + z[1]).strip() for z in zeilen]
    spalten = [s for s in range(namensspalte + 1, len(kopf)) if not NEBEN.match(re.sub(r"^\W*\d+\W*", "", kopf[s]) or "x") and any(koeffizient(z[s]) for z in zeilen)]
    leer = [s for s in range(namensspalte + 1, len(kopf)) if s not in spalten and not NEBEN.match(kopf[s] or "x") and (nummer(kopf[s]) or norm(kopf[s]))]
    alle = sorted(spalten + leer)
    nummern = {nummer(n): i for i, n in reversed(list(enumerate(namen))) if nummer(n)}
    nach_name = {norm(n): i for i, n in reversed(list(enumerate(namen))) if norm(n)}
    zuord, diagonal = {}, _diagonale(zeilen, alle)
    for k, s in enumerate(alle):
        n = nummer(letzter[s]) or nummer(kopf[s])
        if n in nummern:
            zuord[s] = nummern[n]
        elif norm(letzter[s]) in nach_name or norm(kopf[s]) in nach_name:
            zuord[s] = nach_name.get(norm(letzter[s]), nach_name.get(norm(kopf[s])))
        elif s in diagonal:
            zuord[s] = diagonal[s]
        elif nummern and n or norm(letzter[s]) and any(norm(c) in nach_name for c in letzter[1:]):
            # Andere Spalten sind benannt, diese hat keine Zeile: eigene Variable, wenn sie einen Namen hat, sonst keine Zuordnung.
            zuord[s] = None
            if norm(letzter[s]) and not NEBEN.match(letzter[s]):
                zuord[s] = len(namen)
                namen.append(letzter[s])
        elif n and 1 <= n <= len(namen):
            zuord[s] = n - 1
        else:
            zuord[s] = k if k < len(namen) else None
    if any(zuord[s] is not None and zuord[s] != i for s, i in diagonal.items()):
        return None                                                 # Name oder Nummer widerspricht der Diagonale
    zellen, zweierlei = {}, set()
    for i, z in enumerate(zeilen):
        for s in spalten:
            j, k = zuord[s], koeffizient(z[s])
            if k and j is not None and i != j and abs(k[0]) < 1:
                p = (max(i, j), min(i, j))
                if zellen.setdefault(p, k)[0] != k[0]:
                    zweierlei.add(p)
    beteiligt = {x for p in zellen for x in p}
    return {"namen": namen, "zellen": zellen, "zweierlei": zweierlei} if len(beteiligt) >= 4 and len(zellen) >= 6 else None


def korrelationen(m: np.ndarray) -> dict:
    """Pearson paarweise und listenweise, Spearman paarweise."""
    import pandas as pd
    d = pd.DataFrame(m)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        aus = {"pearson": d.corr(min_periods=10).to_numpy(), "spearman": d.rank().corr(min_periods=10).to_numpy()}
    return aus


def brauchbar(m: np.ndarray) -> np.ndarray:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return np.where((np.isfinite(m).sum(0) >= 20) & (np.nanstd(m, 0) > 0))[0]


def passt(R: np.ndarray, k, v=0.0) -> np.ndarray:
    return np.abs(R - (k[0] + v)) <= 0.5 * 10 ** -k[1] + 1e-9


def abgleich(zellen: dict, R: np.ndarray, versatz=0.0) -> dict:
    """Beste Zuordnung Variable -> Datenspalte. {"zuordnung", "gleich", "verglichen"}"""
    bestes = {"zuordnung": {}, "gleich": 0, "verglichen": 0}
    variablen = sorted({x for p in zellen for x in p})
    hole = lambda a, b: zellen.get((max(a, b), min(a, b)))
    R = R.copy()
    np.fill_diagonal(R, np.nan)
    P = {p: passt(R, k, versatz) for p, k in zellen.items()}
    drei = [(a, b, c) for x, a in enumerate(variablen) for y, b in enumerate(variablen[x + 1:], x + 1) for c in variablen[y + 1:] if hole(a, b) and hole(a, c) and hole(b, c)]
    # Aussagekraeftige Anker zuerst: grosse Betraege und viele Stellen treffen selten zufaellig.
    drei.sort(key=lambda t: sum(int(P[(max(p), min(p))].sum()) for p in ((t[0], t[1]), (t[0], t[2]), (t[1], t[2]))))
    for a, b, c in drei[:25]:
        A, B, C = P[(b, a)], P[(c, a)], P[(c, b)]
        paare = np.argwhere(A)
        if len(paare) > 6000:
            continue
        kandidaten = []
        for x, y in paare:
            for z in np.where(B[x] & C[y])[0]:
                if len({x, y, z}) == 3:
                    kandidaten.append((x, y, z))
            if len(kandidaten) > 4000:
                break
        for x, y, z in kandidaten:
            zu = {a: x, b: y, c: z}
            for v in variablen:
                if v in zu:
                    continue
                paar = [(P[(max(v, u), min(v, u))][s]) for u, s in zu.items() if hole(v, u)]
                if len(paar) < 2:
                    continue
                treffer = np.sum(paar, 0)
                treffer[list(zu.values())] = -1
                s = int(np.argmax(treffer))
                if treffer[s] >= max(2, 0.9 * len(paar)):
                    zu[v] = s
            vergl = [(p, P[p][zu[p[0]], zu[p[1]]]) for p in zellen if p[0] in zu and p[1] in zu]
            g = sum(bool(t) for _, t in vergl)
            if (g, -len(vergl)) > (bestes["gleich"], -bestes["verglichen"]):
                bestes = {"zuordnung": {int(q): int(s) for q, s in zu.items()}, "gleich": g, "verglichen": len(vergl)}
        if bestes["gleich"] and len(bestes["zuordnung"]) >= 0.8 * len(variablen):
            break
    bestes["bit"] = beweis(zellen, R, bestes, versatz)
    return bestes


def beweis(zellen: dict, R: np.ndarray, e: dict, versatz=0.0) -> float:
    """Beweiskraft in Bit: Seltenheit der getroffenen Zellen minus Suchaufwand fuer Spalten und Auswahl der Variablen."""
    n, zu = len(R), e["zuordnung"]
    if len(zu) < 4:
        return -99.0
    R = R.copy()
    np.fill_diagonal(R, np.nan)
    s = 0.0
    for p, k in zellen.items():
        if p[0] in zu and p[1] in zu:
            t = passt(R, k, versatz)
            s += -math.log2(max(t.sum(), 1) / n ** 2) if t[zu[p[0]], zu[p[1]]] else -math.log2(20)
    return round(s - len(zu) * math.log2(n) - math.log2(math.comb(len({x for p in zellen for x in p}), len(zu))), 1)


def bestaetigt(e: dict) -> bool:
    """Mindestens 4 Variablen, 6 gleiche Werte, 90 % Gleichheit und 20 Bit Beweiskraft."""
    return len(e["zuordnung"]) >= 4 and e["gleich"] >= 6 and e["gleich"] >= 0.9 * e["verglichen"] and e.get("bit", -99) >= 20
