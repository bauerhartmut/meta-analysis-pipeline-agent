"""Messung des Lesefensters (lesefenster_vorregistrierung.md).

    python analysis/schlaf_regeln_20261216/lesefenster_messung.py KOPIE_ORDNER

KOPIE_ORDNER: Kopie von Lauf 20261216_120450 (fulltext/, berichte/).
Kein Modell, kein Netz. Ausgabe: lesefenster_messung.json neben diesem Skript.
"""
import json
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
ROOT = HIER.parents[1]
sys.path.insert(0, str(ROOT))
from research_agent.meta import orchestrator as O  # noqa: E402
from research_agent.meta.reading import ergebnisfenster  # noqa: E402

BUDGET_V1 = 32000
S = re.compile(r"sleep quality|PSQI|Pittsburgh", re.I)
P = re.compile(r"perceived stress|\bPSS\b", re.I)
WERT = re.compile(r"(?<![A-Za-z])(?:r|ρ|rho)\s*[=:]\s*[-−–]?\s*0?\.\d+", re.I)
DEZ = re.compile(r"[-−–]?\d?\.\d+")
MARKER = re.compile(r"(?<![A-Za-z])(?:r|ρ|rho)\s*[=:]|correlat", re.I)


def zielstellen(text: str, sperre=()) -> list:
    """Positionen (start, ende, art) der Zielstellen; `sperre` = Literatur."""
    aus = []
    pos = 0
    for satz in re.split(r"(?<=[.!?])\s+|\n", text):
        i = text.find(satz, pos)
        pos = max(pos, i)
        if i < 0 or any(a <= i < e for a, e in sperre):
            continue
        if "|" in satz:
            label = S.search(satz) or P.search(satz)
            if label and len(DEZ.findall(satz)) >= 2:
                umfeld = text[max(0, i - 4000): i + len(satz) + 4000]
                anderes = P if S.search(satz) else S
                if anderes.search(umfeld):
                    aus.append((i, i + len(satz), "tabelle"))
            continue
        if WERT.search(satz) and S.search(satz) and P.search(satz):
            aus.append((i, i + len(satz), "satz"))
    return aus


def bereiche_v2(text: str, abschnitte: list, sperre) -> list:
    """Absaetze mit Korrelationsmarker und S oder P, in Textreihenfolge."""
    aus, pos = [], 0
    for absatz in re.split(r"\n\s*\n|\n(?=\|)|(?<=\|)\n(?!\|)", text):
        i = text.find(absatz, pos)
        if i < 0:
            continue
        pos = i + len(absatz)
        if any(a <= i < e for a, e in sperre):
            continue
        if MARKER.search(absatz) and (S.search(absatz) or P.search(absatz)):
            aus.append((i, i + len(absatz)))
    return aus


def enthalten(stellen, bereiche) -> int:
    return sum(1 for s, e, _ in stellen
               if any(a <= s < b for a, b in bereiche))


def rauschen(text, abschnitte, bereiche) -> int:
    fremd = [(int(x["start"]), int(x["end"])) for x in abschnitte
             if str(x.get("key")) in ("introduction", "discussion")]
    n = 0
    for m in WERT.finditer(text):
        if (any(a <= m.start() < b for a, b in bereiche)
                and any(a <= m.start() < b for a, b in fremd)):
            n += 1
    return n


def main(kopie: str) -> None:
    ordner = Path(kopie)
    gate = (ordner / "berichte/03_gatekeeper.md").read_text(encoding="utf-8")
    ids = [z.split("|")[1].strip() for z in gate.splitlines()
           if z.startswith("| PMC") and ("eingeschlossen" in z
                                         or "Korrelationen gedruckt" in z)]
    studien = []
    for pmcid in ids:
        datei = ordner / "fulltext" / ("%s.txt" % pmcid)
        if not datei.exists():
            studien.append({"pmcid": pmcid, "fehlt": True})
            continue
        text = O._normalisiere(datei.read_text(encoding="utf-8"))
        ab = O._abschnitte(text)
        sperre = [(int(x["start"]), int(x["end"])) for x in ab
                  if x.get("is_references")]
        ziel = zielstellen(text, sperre)
        fenster = ergebnisfenster(text, ab)
        f_start = int(fenster.get("start", -1))
        f_text = fenster.get("text") or ""
        if f_start < 0 or not f_text:
            v0 = [(0, O.LESE_BUDGET)]
            ef = []
        else:
            ef = [(f_start, f_start + len(f_text))]
            v0 = [(f_start, f_start + min(len(f_text), O.LESE_BUDGET))]
        v1 = ([(ef[0][0], ef[0][0] + min(ef[0][1] - ef[0][0], BUDGET_V1))]
              if ef else [(0, BUDGET_V1)])
        # V2
        stufe, rest = 1, 0
        if ef and ef[0][1] - ef[0][0] <= BUDGET_V1 and enthalten(ziel, ef):
            v2 = list(ef)
        else:
            stufe = 2
            v2, summe = [], 0
            for a, b in bereiche_v2(text, ab, sperre):
                if summe + (b - a) <= BUDGET_V1:
                    v2.append((a, b))
                    summe += b - a
                else:
                    rest += b - a
        eintrag = {"pmcid": pmcid, "zeichen": len(text),
                   "ergebnisfenster": (ef[0][1] - ef[0][0]) if ef else 0,
                   "zielstellen": len(ziel),
                   "zielarten": sorted({z[2] for z in ziel}),
                   "v2_stufe": stufe, "v2_rest": rest}
        for name, ber in (("v0", v0), ("v1", v1), ("v2", v2)):
            eintrag[name] = {"laenge": sum(b - a for a, b in ber),
                             "ziel": enthalten(ziel, ber),
                             "rauschen": rauschen(text, ab, ber)}
        if ziel and not eintrag["v0"]["ziel"]:
            eintrag["v0_ursache"] = ("abgeschnitten" if ef and enthalten(ziel, ef)
                                     else "ausserhalb")
        studien.append(eintrag)
    da = [s for s in studien if not s.get("fehlt")]
    mit_ziel = [s for s in da if s["zielstellen"]]
    zusammen = {"studien": len(ids), "volltext": len(da),
                "mit_ziel": len(mit_ziel)}
    for name in ("v0", "v1", "v2"):
        laengen = [s[name]["laenge"] for s in da]
        zusammen[name] = {
            "abdeckung": sum(1 for s in mit_ziel if s[name]["ziel"]),
            "rauschen": sum(s[name]["rauschen"] for s in da),
            "laenge_mittel": round(sum(laengen) / max(1, len(laengen))),
            "laenge_max": max(laengen or [0])}
    zusammen["v0_ursachen"] = {u: sum(1 for s in mit_ziel
                                      if s.get("v0_ursache") == u)
                               for u in ("abgeschnitten", "ausserhalb")}
    zusammen["v2_zweiter_abschnitt"] = sum(1 for s in da if s["v2_rest"])
    zusammen["v2_stufe2"] = sum(1 for s in da if s["v2_stufe"] == 2)
    (HIER / "lesefenster_messung.json").write_text(json.dumps(
        {"zusammenfassung": zusammen, "studien": studien}, ensure_ascii=False,
        indent=2), encoding="utf-8")
    print(json.dumps(zusammen, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
