"""Prueft SPSS-Leser, Matrixleser und Abgleich an erfundenen Daten. `python test_rohdaten.py`"""
import struct
import sys
import zlib
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import matrix
import sav_lesen


def sav(spalten, komp):
    """Kleine SPSS-Datei: Zahlenspalten und eine Textspalte, Fehlwert 99 bei der ersten."""
    n = len(next(iter(spalten.values())))
    b = b"$FL3" if komp == 2 else b"$FL2"
    b += b" " * 60 + struct.pack("<5i", 2, len(spalten) + 1, komp, 0, n) + struct.pack("<d", 100.0) + b" " * (9 + 8 + 64 + 3)
    for i, name in enumerate(spalten):
        text = f"Text {name}".encode()
        b += struct.pack("<6i", 2, 0, 1, 1 if i == 0 else 0, 0, 0) + f"V{i}".encode().ljust(8) + struct.pack("<i", len(text)) + text.ljust((len(text) + 3) // 4 * 4)
        b += struct.pack("<d", 99.0) if i == 0 else b""
    b += struct.pack("<6i", 2, 8, 0, 0, 0, 0) + b"WORT    "
    b += struct.pack("<2i", 3, 1) + struct.pack("<d", 1.0) + b"\x03abc" + b" " * 4 + struct.pack("<3i", 4, 1, 1)
    lang = "\t".join(f"V{i}={name}" for i, name in enumerate(spalten)).encode()
    b += struct.pack("<4i", 7, 13, 1, len(lang)) + lang + struct.pack("<2i", 999, 0)
    werte = []
    for z in range(n):
        werte += [float(s[z]) for s in spalten.values()] + [b"wort    "]
    if komp == 0:
        return b + b"".join(w if isinstance(w, bytes) else struct.pack("<d", -sys.float_info.max if np.isnan(w) else w) for w in werte)
    d = b""
    for i in range(0, len(werte), 8):
        bef, roh = [], b""
        for w in werte[i:i + 8]:
            if isinstance(w, bytes):
                bef.append(253)
                roh += w
            elif np.isnan(w):
                bef.append(255)
            elif w == int(w) and 1 <= w + 100 <= 251:
                bef.append(int(w) + 100)
            else:
                bef.append(253)
                roh += struct.pack("<d", w)
        d += bytes(bef + [0] * (8 - len(bef))) + roh
    if komp == 1:
        return b + d
    z = zlib.compress(d)
    a = len(b)
    return b + struct.pack("<3q", a, a + 24 + len(z), 48) + z + struct.pack("<2q2i", -100, 0, 0x3FF000, 1) + struct.pack("<2q2i", a, a + 24, len(d), len(z))


def test_sav():
    s = {"Alter_lang": [20, 99, 31], "Skala": [1.25, np.nan, 3.5], "GrosseZahl": [500, -3, 0]}
    for komp in (0, 1, 2):
        namen, texte, m = sav_lesen.lies(sav(s, komp))
        assert namen == list(s) and texte["Skala"] == "Text Skala", (komp, namen)
        np.testing.assert_array_equal(m, [[20, 1.25, 500], [np.nan, np.nan, -3], [31, 3.5, 0]])


KOPF = '<article xmlns:xlink="x"><table-wrap id="t1"><label>Table 1</label><caption>Correlations</caption><table>'


def xml(zeilen):
    return KOPF + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in z) + "</tr>" for z in zeilen) + "</table></table-wrap></article>"


def daten(n=200, k=40):
    r = np.random.default_rng(3)
    return r.normal(size=(n, 3)) @ r.normal(size=(3, k)) + r.normal(size=(n, k))


def gedruckt(x, stellen=2):
    t = f"{abs(x):.{stellen}f}".lstrip("0")
    return ("\u2212" if x < 0 else "") + t + "**"


def baue(R, sp, oben=False, nebenspalten=True):
    zz = [["Variable"] + (["M", "SD"] if nebenspalten else []) + [str(i + 1) for i in range(len(sp))]]
    for i, a in enumerate(sp):
        zz.append([f"{i + 1}. Skala {'abcdefgh'[i]}"] + (["3.10", "0.55"] if nebenspalten else [])
                  + ["1" if i == j else gedruckt(R[a, b]) if (j > i if oben else j < i) else "" for j, b in enumerate(sp)])
    return zz


def test_abgleich_findet_spalten():
    R = np.corrcoef(daten().T)
    sp = [4, 11, 30, 7, 22]
    for oben in (False, True):
        t = matrix.matrizen(xml(baue(R, sp, oben)))
        assert len(t) == 1 and len(t[0]["zellen"]) == 10, t
        e = matrix.abgleich(t[0]["zellen"], R)
        assert matrix.bestaetigt(e) and e["zuordnung"] == dict(enumerate(sp)), e
        assert not any(matrix.bestaetigt(matrix.abgleich(t[0]["zellen"], R, v)) for v in matrix.VERSATZ)


def test_fremde_daten_bestaetigen_nichts():
    R = np.corrcoef(daten().T)
    fremd = np.corrcoef(np.random.default_rng(9).normal(size=(200, 300)).T)
    t = matrix.matrizen(xml(baue(R, [4, 11, 30, 7, 22])))
    assert not matrix.bestaetigt(matrix.abgleich(t[0]["zellen"], fremd))


def test_viele_spalten_reichen_nicht_als_beweis():
    """Pilot: Bei 250 aehnlichen Spalten passen sechs Zellen auch zufaellig."""
    R = np.corrcoef(daten(150, 250).T)
    zellen = {(i, j): (round(float(np.random.default_rng(10 * i + j).uniform(.1, .4)), 2), 2, "") for i in range(12) for j in range(i)}
    assert not matrix.bestaetigt(matrix.abgleich(zellen, R))


def test_zwei_dreiecke():
    zz = baue(np.corrcoef(daten().T), [4, 11, 30, 7, 22])
    zz[1][4] = ".77"
    assert matrix.matrizen(xml(zz))[0]["zweierlei"] == {(1, 0)}


def test_fehlende_variable_stoert_nicht():
    R = np.corrcoef(daten().T)
    sp = [4, 11, 30, 7, 22, 9]
    t = matrix.matrizen(xml(baue(R, sp)))
    ohne = np.delete(np.delete(R, 9, 0), 9, 1)
    e = matrix.abgleich(t[0]["zellen"], ohne)
    assert matrix.bestaetigt(e) and 5 not in e["zuordnung"] and len(e["zuordnung"]) == 5, e


def test_koeffizient():
    assert matrix.koeffizient("\u2212.34**") == (-0.34, 2, "-.34")
    assert matrix.koeffizient("0,125*") == (0.125, 3, "0.125")
    assert matrix.koeffizient("(0.81)") == (0.81, 2, "0.81")
    assert all(matrix.koeffizient(x) is None for x in ("3.10", "", "\u2014", "12"))
    assert matrix.koeffizient("\u22120.145 (0.461)") == (-0.145, 3, "-0.145") and matrix.koeffizient("3.10 (0.55)") is None


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
