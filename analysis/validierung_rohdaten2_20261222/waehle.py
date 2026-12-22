"""Auswahl nach REGELN.md. `python waehle.py kandidaten NAME ..` schreibt Kandidaten ohne Werte fuer den Wortlaut der Fragen (lokal);
der Wert steht getrennt in zwischenspeicher/werte.json. Kein Code der Version 1, 2, 3 oder v3s."""
import difflib
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import numpy as np

import matrix
import pruefen

ZW = HIER / "zwischenspeicher"
WELLE = re.compile(r"(?i)\b(?:t ?\d|time ?\d|wave|waves|baseline|pre|post|pre-?test|post-?test|follow-?up|w\d|males?|females?|boys?|girls?|men|women|groups?|sample|study ?\d|day ?\d|week ?\d)\b|(?<=[a-z])_?[tw]\d\b")
DEMO = re.compile(r"(?i)\b(?:age|sex|gender|education\w*|income|marital|married|ethnic\w*|race|nationality|employment|years?|tenure|height|weight|residence|grade|children|ses|socio\w*)\b")
ALTER = r"(?i)\b(?:age|ages|aged|older|younger|elderly)\b"
ERHOBEN = r"(?i)\b(?:mean|average|median) age\b|\bM ?age\b|\bage ?(?:range|\(M|\(mean|M ?=)|\baged? (?:between|from)\b"
ZUSAMMENHANG = r"(?i)correlat|associat|relat|predict|covari|control|adjust|regress|effect|differ|influenc|interact|moderat|\u03b2|\br ?="
FREMD = ("gratitude", "body mass index", "hand grip strength", "perfectionism", "religiosity", "blood pressure", "impulsivity", "chronotype", "empathy", "working memory", "humor", "creativity")
AUCH = {"gratitude": "grateful", "body mass index": r"\bbmi\b|obes", "hand grip strength": r"\bgrip", "perfectionism": "perfectionis", "humor": r"humou?r", "religiosity": r"religio|spiritu", "blood pressure": r"hypertens|systol", "impulsivity": r"impulsiv", "chronotype": r"morningness|circadian|chronotyp",
        "empathy": r"empath", "working memory": r"\bmemory", "creativity": r"creativ"}


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()


def sauber(n):
    return re.sub(r"\s+", " ", re.sub(r"^\W*\d{1,2}[.)\s:]+", "", n)).strip(" .*")


def volltext(p):
    for d in (HIER / "volltexte" / f"{p}.xml", ZW / "ncbi" / f"{p}.xml"):
        if d.exists():
            return d.read_text(encoding="utf-8", errors="replace")
    return ""


def saetze(xml):
    r = ET.fromstring(xml)
    aus = []
    for b in (x for x in r.iter() if matrix.lokal(x) in ("abstract", "body")):
        for p in (x for x in b.iter() if matrix.lokal(x) in ("p", "title")):
            aus += re.split(r"(?<=[.;!?])\s+(?=[A-Z(])", matrix.text(p))
    return aus


def stellen(namen, xml):
    """Saetze ohne Ziffern, in denen die Namen oder ihre Abkuerzungen vorkommen. Zahlen sind verdeckt."""
    aus, ss = {}, saetze(xml)
    for n in namen:
        worte = [w for w in re.findall(r"[A-Za-z][A-Za-z-]{2,}|[A-Z]{2,}", n)]
        punkte = sorted(((sum(bool(re.search(rf"\b{re.escape(w)}", s, 0 if w.isupper() else re.I)) for w in set(worte)) + 0.5 * bool(re.search(r"(?i)measur|assess|scale|questionnaire|inventory|items", s)), -i) for i, s in enumerate(ss)), reverse=True)[:3]
        aus[n] = [re.sub(r"\d[\d.,]*", "#", ss[-i])[:260] for q, i in punkte if q >= 1]
    return aus


def _kern(t):
    return re.sub(r"[^a-z]", "", re.sub(r"\(.*?\)", "", t.lower())) or re.sub(r"[^a-z0-9]", "", t.lower())


def aehnlich(a, b):
    """Derselbe Name, auch mit Tippfehler."""
    a, b = _kern(a), _kern(b)
    return bool(a and b) and (a == b or min(len(a), len(b)) > 4 and difflib.SequenceMatcher(None, a, b).ratio() > .85)


def doppelt_gedruckt(xml, tabelle, a, b):
    """Kennungen anderer Tabellen (oder "mehrfach" in derselben), die beide Namen und Korrelationen drucken."""
    aus = []
    for w in (x for x in ET.fromstring(xml).iter() if matrix.lokal(x) == "table-wrap"):
        g = [z for t in w.iter() if matrix.lokal(t) == "table" for z in matrix.gitter(t)]
        if not re.search(r"(?i)correl|pearson|spearman|zero.order", matrix.text(w)):
            continue
        za, zb = [sum(any(aehnlich(sauber(c), n) for c in z[:2]) for z in g) for n in (a, b)]
        ka, kb = [any(aehnlich(sauber(c), n) for z in g[:3] for c in z) for n in (a, b)]
        if (w.get("id") or "") != tabelle:
            if (za or ka) and (zb or kb) and sum(matrix.koeffizient(c) is not None for z in g for c in z) >= 6:
                aus.append(w.get("id") or "?")
        elif za > 1 or zb > 1:
            aus.append("mehrfach")
    return aus


def anmerkung(xml, tabelle):
    for w in (x for x in ET.fromstring(xml).iter() if matrix.lokal(x) == "table-wrap" and (x.get("id") or "") == tabelle):
        return re.sub(r"\d*\.\d+", "#", " ".join(matrix.text(k) for k in w if matrix.lokal(k) == "table-wrap-foot"))[:700]
    return ""


def k1(x):
    p, b = x["pmcid"], x["bestes"]
    aus = {"pmcid": p, "gruppe": "K1", "grund": ""}
    xml = volltext(p)
    mm = matrix.matrizen(xml)
    t = mm[b["matrix"]]
    if t["zweierlei"]:
        return {**aus, "grund": "zwei Dreiecke mit verschiedenen Werten"}
    R = namen = None
    for blatt, namen, _, m in pruefen.lies(HIER / "zusatz" / p / b["datei"]):
        if blatt == b["blatt"]:
            gut = matrix.brauchbar(m)[:pruefen.MAX_SPALTEN]
            R = matrix.korrelationen(m[:, gut])[b["art"]]
            break
    zu = {int(v): int(s) for v, s in b["zuordnung"].items()}
    np.fill_diagonal(R, np.nan)
    eindeutig = set()
    for v, s in zu.items():
        paare = [(k, zu[q[0] if q[1] == v else q[1]]) for q, k in t["zellen"].items() if v in q and q[0] in zu and q[1] in zu]
        treffer = sum(matrix.passt(R[:, u], k).astype(int) for k, u in paare)
        gleich = [c for c in np.where(treffer >= treffer[s])[0] if c != s and not np.allclose(np.nan_to_num(R[c]), np.nan_to_num(R[s]), atol=1e-3)]
        if not gleich:
            eindeutig.add(v)
    n = {v: sauber(t["namen"][v]) for v in zu}
    doppelt = Counter(matrix.norm(y) for y in map(sauber, t["namen"]))
    anderswo = [{matrix.norm(y) for y in a["namen"]} for i, a in enumerate(mm) if i != b["matrix"]]
    paare = []
    for (i, j), k in t["zellen"].items():
        if i in eindeutig and j in eindeutig and matrix.passt(R, k)[zu[i], zu[j]]:
            a, c = n[i], n[j]
            if any(WELLE.search(y) or len(matrix.norm(y)) < 3 or doppelt[matrix.norm(y)] > 1 for y in (a, c)) or (DEMO.search(a) and DEMO.search(c)):
                continue
            if any({matrix.norm(a), matrix.norm(c)} <= w for w in anderswo):
                continue
            paare.append((sha(f"{p}:{i}:{j}"), i, j, k[2]))
    if not paare:
        return {**aus, "grund": "kein zulaessiges Paar"}
    _, i, j, wert = min(paare)
    zweit = doppelt_gedruckt(xml, t["tabelle"], n[i], n[j])
    if "mehrfach" in zweit:
        return {**aus, "grund": "Name steht mehrfach in der Tabelle"}
    sp = {v: (namen[gut[zu[v]]], b["texte"].get(str(v), "")) for v in (i, j)}
    return {**aus, "a": n[i], "b": n[j], "daten_a": sp[i], "daten_b": sp[j], "titel_tabelle": t["titel"][:200], "tabelle": t["tabelle"], "stellen": stellen((n[i], n[j]), xml), "alle": [sauber(y)[:50] for y in t["namen"]],
            "zweite_tabelle": zweit, "anmerkung": anmerkung(xml, t["tabelle"]), "spalten": [[n[v], str(namen[gut[zu[v]]])[:40], str(b["texte"].get(str(v), ""))[:40]] for v in sorted(zu)],
            "wert": wert, "bit": b["bit"], "art": b["art"], "sha256": b["sha256"], "paare": len(paare)}


def ohne_wert(p):
    """O oder F fuer eine Arbeit mit Matrix. F zuerst nur, wenn O nicht geht."""
    xml = volltext(p)
    aus = {"pmcid": p, "gruppe": "", "grund": ""}
    t = max(matrix.matrizen(xml), key=lambda m: len(m["zellen"]))
    doppelt = Counter(matrix.norm(sauber(y)) for y in t["namen"])
    dabei = {v for q in t["zellen"] for v in q}
    var = [sauber(y) for v, y in enumerate(t["namen"]) if v in dabei and len(matrix.norm(y)) >= 3 and doppelt[matrix.norm(sauber(y))] == 1 and not WELLE.search(y) and not DEMO.search(y)]
    if not var:
        return {**aus, "grund": "keine brauchbare Variable"}
    a = min(var, key=lambda y: sha(f"{p}:{y}"))
    r, ss = ET.fromstring(xml), saetze(xml)
    tabellen = [w for w in r.iter() if matrix.lokal(w) == "table-wrap"]
    in_tabelle = any(re.search(ALTER, matrix.text(w)) and (re.search(r"(?i)correl|regress|\u03b2|beta|path|model", matrix.text(w))) for w in tabellen)
    ohne_alter = not in_tabelle and not any(re.search(ALTER, s) and re.search(ZUSAMMENHANG, s) for s in ss)
    g = {**aus, "a": a, "stellen": stellen((a,), xml), "titel_tabelle": t["titel"][:200], "alle": [sauber(y)[:50] for y in t["namen"]]}
    if ohne_alter and any(re.search(ERHOBEN, s) for s in ss):
        return {**g, "gruppe": "O", "b": "age"}
    text = " ".join(r.itertext()).lower()
    for m in sorted(FREMD, key=lambda m: sha(f"{p}:{m}")):
        if not re.search(re.escape(m) + "|" + AUCH.get(m, "$^"), text):
            return {**g, "gruppe": "F", "b": m}
    return {**aus, "grund": "alle Vergleichsmasse kommen vor"}


def sicher(f, x):
    try:
        return f(x)
    except Exception as e:
        return {"pmcid": x if isinstance(x, str) else x["pmcid"], "gruppe": "", "grund": f"Fehler {e!r}"[:120]}


def k1_sicher(x):
    return sicher(k1, x)


def ohne_sicher(x):
    return sicher(ohne_wert, x)


def kandidaten(*namen):
    ab = [x for n in namen for x in json.loads((ZW / f"abgleich_{n}.json").read_text(encoding="utf-8"))]
    ruf = {p: x for n in namen for p, x in json.loads((HIER / f"abruf_{n}.json").read_text()).items()}
    best = {x["pmcid"] for x in ab if x["stufe"] == "bestaetigt"}
    rest = sorted((p for p, x in ruf.items() if x["stufe"] in ("Datendatei", "keine Datendatei", "keine Datendatei verlinkt") and p not in best), key=lambda p: sha("satz2:" + p))[:400]
    with ProcessPoolExecutor(6) as e:
        k = list(e.map(k1_sicher, [x for x in ab if x["pmcid"] in best]))
        o = list(e.map(ohne_sicher, rest, chunksize=8))
    k.sort(key=lambda x: sha("satz2:" + x["pmcid"]))
    werte = {x["pmcid"]: {f: x.pop(f) for f in ("wert", "bit", "art", "sha256", "paare")} for x in k if x.get("wert")}
    (ZW / "kandidaten.json").write_text(json.dumps({"K1": k, "OF": o}, ensure_ascii=False, indent=0), encoding="utf-8")
    (ZW / "werte.json").write_text(json.dumps(werte, indent=0), encoding="utf-8")
    print("bestaetigt:", len(k), "| K1 brauchbar:", len(werte), "|", Counter(x["grund"] for x in k if x["grund"]))
    print("ohne Wert:", Counter(x["gruppe"] or x["grund"] for x in o))


if __name__ == "__main__":
    kandidaten(*sys.argv[2:])
