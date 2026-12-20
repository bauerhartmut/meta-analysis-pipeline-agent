"""Lesehilfe: laedt Arbeiten nach Rang (nur bei Bedarf) und zeigt die Stellen zu Aktivitaet, Blutdruck und Korrelation.
`python lesen.py 1 10` Uebersicht, `python lesen.py PMC123 T2` ganze Tabelle, `python lesen.py PMC123 P12` Absatz. Entscheidet nichts."""
import hashlib
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parents[1]))
from research_agent.meta.extraktion_skills import dokument

VOLL, MANIFEST = HIER / "volltexte", HIER / "manifest.json"
LISTE = json.loads((HIER / "suche.json").read_text(encoding="utf-8"))["liste"]
DRUCK = r"(?i)blood pressure|\bS?BP\b|systolic|\bSBP"
AKTIV = r"(?i)physical(?:ly)? activ|\bPA\b|MVPA|\bsteps?\b|\bMETs?\b|IPAQ|GPAQ|exercise|acceleromet"
KORR = r"(?i)correlat|pearson|spearman|\br\s?=|\brho\b|ρ"


def hole(p):
    ziel = VOLL / f"{p}.xml"
    if not ziel.exists():
        VOLL.mkdir(exist_ok=True)
        roh = None
        for url in (f"https://www.ebi.ac.uk/europepmc/webservices/rest/{p}/fullTextXML", f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pmc&id={p[3:]}"):
            try:
                roh = urllib.request.urlopen(url, timeout=60).read()
                time.sleep(0.5)
                if b"<body" in roh:
                    break
                roh = None
            except OSError:
                time.sleep(2)
        if roh is None:
            return None
        ziel.write_bytes(roh)
        m = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
        m[p] = {"url": url, "abgerufen": time.strftime("%Y-%m-%d"), "sha256": hashlib.sha256(roh).hexdigest(), "bytes": len(roh)}
        MANIFEST.write_text(json.dumps(dict(sorted(m.items())), indent=1), encoding="utf-8", newline="\n")
    return dokument.lade(ziel.read_text(encoding="utf-8"))


def tabelle(t):
    print(f"[{t.kennung}] {t.label} {t.titel} | Kopfzeilen {t.kopfzeilen}")
    for i, z in enumerate(t.gitter, 1):
        print(f"  R{i}: " + " | ".join(z))
    print("  Fuss:", t.fuss)


def uebersicht(z):
    """Nur Stellen, an denen Aktivitaet und Blutdruck zusammen vorkommen. Ohne solche Stelle: eine Zeile."""
    d = hole(z["pmcid"])
    print(f"\n== {z['rang']} {z['pmcid']} {z['pubYear']} {z['title'][:170]}")
    if d is None:
        return print("KEIN VOLLTEXT")
    tab = []
    for k, t in d.tabellen.items():
        alles = " ".join([t.titel, t.fuss] + [" ".join(r) for r in t.gitter])
        if re.search(DRUCK, alles) and re.search(AKTIV, alles):
            tab.append(f"{k}{'*KORR*' if re.search(KORR, alles) else ''} {len(t.gitter)}x{len(t.gitter[0]) if t.gitter else 0} {t.titel[:110]}")
    saetze = [(k, s) for k, (o, t) in d.absaetze.items() if not re.search(r"(?i)introduction|background", o) for s in re.split(r"(?<=[.!?])\s+", t)
              if re.search(DRUCK, s) and re.search(AKTIV, s) and re.search(r"(?i)correlat|associat|relat|\\br\\s?=|β|regress|lower|higher|predict", s)]
    if not tab and not saetze:
        return print("  KEINE GEMEINSAME STELLE")
    alter = re.findall(r"(?i)[^.]{0,50}\b(?:aged?|years old|years of age)\b[^.]{0,40}", " ".join(x for _, x in d.absaetze.values()))[:1]
    print("  Alter:", *alter)
    for x in tab[:6]:
        print("  ", x)
    saetze.sort(key=lambda x: not re.search(KORR, x[1]))
    for k, s in saetze[:4]:
        print(f"   {k}: {s[:230]}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0].startswith("PMC"):
        d = hole(a[0])
        for k in a[1:]:
            if k in d.tabellen:
                tabelle(d.tabellen[k])
            elif k in d.absaetze:
                print(k, d.absaetze[k])
            else:
                for p, (o, t) in d.absaetze.items():
                    for s in re.split(r"(?<=[.!?])\s+", t):
                        if re.search(k, s):
                            print(f"  {p}: {s[:400]}")
    else:
        for z in LISTE[int(a[0]) - 1:int(a[1])]:
            uebersicht(z)
