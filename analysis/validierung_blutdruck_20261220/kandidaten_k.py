"""Nach voller Gruppe O: nur noch Arbeiten zeigen, die ein einfaches r zwischen Aktivitaet und Blutdruck drucken koennten.
Gezeigt wird eine Arbeit, wenn eine Tabelle oder ein Satz Aktivitaet, Blutdruck und einen Korrelationshinweis enthaelt."""
from lesen import AKTIV, DRUCK, HIER, KORR, LISTE, hole, json, re, sys

ZAHL = r"^[-−–+]?\s?0?\.\d+\s?[*a-z†‡∗]{0,4}$"


def spuren(p):
    d = hole(p)
    if d is None:
        return None
    aus = []
    for k, t in d.tabellen.items():
        zellen = [c for r in t.gitter for c in r]
        alles = " ".join([t.titel, t.fuss] + zellen)
        if re.search(DRUCK, alles) and re.search(AKTIV, alles) and (re.search(KORR, t.titel + t.fuss + " ".join(" ".join(r) for r in t.gitter[:3])) or sum(bool(re.match(ZAHL, c)) for c in zellen) > 15 and not re.search(r"(?i)baseline|characteristics|odds|regression|hazard", t.titel)):
            aus.append(f"{k} {len(t.gitter)}x{len(t.gitter[0])} {t.titel[:150]}")
    for k, (o, t) in d.absaetze.items():
        if not re.search(r"(?i)introduction|background", o):
            for s in re.split(r"(?<=[.!?])\s+", t):
                if re.search(DRUCK, s) and re.search(AKTIV, s) and re.search(KORR, s) and not re.search(r"\[\d+[^\]]*\]", s):
                    aus.append(f"{k}: {s[:210]}")
    return aus


if __name__ == "__main__":
    for z in LISTE[int(sys.argv[1]) - 1:int(sys.argv[2])]:
        x = spuren(z["pmcid"])
        if x is None:
            print("\n==", z["rang"], z["pmcid"], "KEIN VOLLTEXT")
        elif x:
            print("\n==", z["rang"], z["pmcid"], z["pubYear"], z["title"][:150], *["\n   " + s for s in x[:5]])
