"""Gleicht jede gedruckte Matrix mit den Rohdaten ab. `python -I pruefen.py pilot|haupt`. Ohne Netz, ohne Modell."""
import csv
import io
import json
import os
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
CODE = Path(__file__).resolve().parent
HIER = Path(os.environ.get("SATZ_ORDNER", CODE))                  # nur fuer die Probe am alten Satz
sys.path[:0] = [str(CODE), str(CODE.parent / "validierung_offene_meta_20261221")]
import numpy as np

import matrix
import sav_lesen
from xlsx_lesen import blaetter

MAX_SPALTEN, MAX_ZEILEN = 700, 60000


def zahl(t):
    t = str(t).strip().replace("\u2212", "-")
    if re.fullmatch(r"-?\d+,\d+", t):
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return np.nan


def aus_zeilen(zz):
    """Tabelle mit Kopf in einer der ersten vier Zeilen -> (Namen, Texte, Matrix)."""
    k = next((i for i in range(min(4, len(zz))) if sum(bool(re.search(r"[A-Za-z]", c)) for c in zz[i]) >= max(3, 0.5 * sum(bool(c) for c in zz[i]))), 0)
    b = max(map(len, zz))
    m = np.array([[zahl(c) for c in z + [""] * (b - len(z))] for z in zz[k + 1:k + 1 + MAX_ZEILEN]], dtype=float)
    kopf = zz[k] + [""] * (b - len(zz[k]))
    return kopf, {}, m


def lies(p: Path):
    b = p.read_bytes()
    if p.suffix in (".sav", ".zsav"):
        yield "", *sav_lesen.lies(b)
        return
    if p.suffix == ".dta":
        import pandas as pd
        with pd.io.stata.StataReader(io.BytesIO(b), convert_categoricals=False, convert_dates=False) as r:
            d, texte = r.read(), r.variable_labels()
        d = d.select_dtypes("number")
        yield "", list(d.columns), texte, d.to_numpy(dtype=float)
        return
    if p.suffix == ".xlsx":
        for name, zz in blaetter(b):
            zz = list(zz)
            if len(zz) < 21:
                continue
            sp = sorted({c for z in zz for c in z}, key=lambda c: (isinstance(c, str), len(str(c)), c))
            yield str(name), *aus_zeilen([[str(z.get(c, "")).strip() for c in sp] for z in zz])
        return
    try:
        t = b.decode("utf-8-sig")
    except UnicodeDecodeError:
        t = b.decode("cp1252", "replace")
    csv.field_size_limit(10 ** 7)
    trenner = max("\t;,", key=t.split("\n", 1)[0].count)
    zz = [z for z in csv.reader(io.StringIO(t, newline=""), delimiter=trenner) if z]
    if len(zz) > 20:
        yield "", *aus_zeilen(zz)


def eine(pmcid):
    aus = {"pmcid": pmcid, "stufe": "Daten nicht lesbar", "gegenproben": 0, "gegentreffer": 0}
    try:
        mm = matrix.matrizen(next(d for d in (HIER / "volltexte" / f"{pmcid}.xml", HIER / "zwischenspeicher" / "ncbi" / f"{pmcid}.xml") if d.exists()).read_text(encoding="utf-8", errors="replace"))
        liste = json.loads((HIER / "zusatz" / pmcid / "liste.json").read_text(encoding="utf-8"))
    except Exception as e:
        return {**aus, "stufe": "Fehler", "fehler": repr(e)[:150]}
    fehler, bestes = [], None
    for x in liste:
        if "datei" not in x:
            continue
        try:
            for blatt, namen, texte, m in lies(HIER / "zusatz" / pmcid / x["datei"]):
                if m.ndim != 2 or m.shape[1] < 4:
                    continue
                gut = matrix.brauchbar(m)[:MAX_SPALTEN]
                if len(gut) < 4:
                    continue
                if aus["stufe"] == "Daten nicht lesbar":
                    aus["stufe"] = "nicht bestaetigt"
                aus["groesste"] = max(aus.get("groesste", [0, 0]), [int(m.shape[0]), int(len(gut))])
                for art, R in matrix.korrelationen(m[:, gut]).items():
                    for k, t in enumerate(mm):
                        e = matrix.abgleich(t["zellen"], R)
                        if bestes is None or e["bit"] > bestes["bit"]:
                            bestes = {**e, "art": art, "matrix": k, "tabelle": t["tabelle"], "zellen": len(t["zellen"]), "variablen": len({v for p in t["zellen"] for v in p}), "datei": x["datei"], "sha256": x["sha256"], "blatt": blatt,
                                      "spalten": {v: namen[gut[s]] for v, s in e["zuordnung"].items()}, "texte": {v: texte.get(namen[gut[s]], "") for v, s in e["zuordnung"].items()}, "namen": t["namen"]}
                        for v in matrix.VERSATZ:
                            aus["gegenproben"] += 1
                            aus["gegentreffer"] += matrix.bestaetigt(matrix.abgleich(t["zellen"], R, v))
        except Exception as e:
            fehler.append(f"{x['datei'].rsplit('.', 1)[-1]}: {type(e).__name__}: {e}"[:120])
    if bestes:
        aus["bestes"] = bestes
        if matrix.bestaetigt(bestes):
            aus["stufe"] = "bestaetigt"
    if fehler:
        aus["fehler"] = fehler
    return aus


def main(name):
    abruf = json.loads((HIER / f"abruf_{name}.json").read_text())
    ids = [p for p, x in abruf.items() if x["stufe"] == "Datendatei"]
    with ProcessPoolExecutor(6) as e:
        x = list(e.map(eine, ids))
    (CODE / "zwischenspeicher" / f"abgleich_{name}.json").write_text(json.dumps(x, ensure_ascii=False, indent=0), encoding="utf-8")
    print(Counter(y["stufe"] for y in x), "| Gegenproben:", sum(y["gegentreffer"] for y in x), "von", sum(y["gegenproben"] for y in x))
    for y in x:
        b = y.get("bestes", {})
        print(y["pmcid"], y["stufe"], y.get("groesste"), {k: b.get(k) for k in ("gleich", "verglichen", "bit", "zellen", "variablen", "art")} if b else "", y.get("fehler", "")[:2])


if __name__ == "__main__":
    main(sys.argv[1])
