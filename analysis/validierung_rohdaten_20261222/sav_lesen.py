"""Liest SPSS-Dateien (.sav, .zsav) ohne Fremdpaket: Spaltennamen, Beschriftungen und Zahlenspalten. Texte werden uebersprungen."""
import struct
import zlib

import numpy as np


def lies(b: bytes):
    """(Namen, {Name: Beschriftung}, Matrix Faelle x Spalten). Fehlende Werte sind nan."""
    if b[:4] not in (b"$FL2", b"$FL3"):
        raise ValueError("keine SPSS-Datei")
    e = "<" if struct.unpack_from("<i", b, 64)[0] in (2, 3) else ">"
    _, _, komp, _, faelle = struct.unpack_from(e + "5i", b, 64)
    bias = struct.unpack_from(e + "d", b, 84)[0]
    p, felder, lang, kod = 176, [], {}, "utf-8"
    while True:
        art = struct.unpack_from(e + "i", b, p)[0]
        p += 4
        if art == 2:
            typ, hat, fehlt, _, _ = struct.unpack_from(e + "5i", b, p)
            name = b[p + 20:p + 28]
            p += 28
            text = b""
            if hat:
                n = struct.unpack_from(e + "i", b, p)[0]
                text = b[p + 4:p + 4 + n]
                p += 4 + (n + 3) // 4 * 4
            w = struct.unpack_from(e + f"{abs(fehlt)}d", b, p)
            p += 8 * abs(fehlt)
            felder.append((typ, name.decode("latin-1").strip(), text, fehlt, w))
        elif art == 3:
            n = struct.unpack_from(e + "i", b, p)[0]
            p += 4
            for _ in range(n):
                p += 8 + (b[p + 8] + 8) // 8 * 8
        elif art == 4:
            p += 4 + 4 * struct.unpack_from(e + "i", b, p)[0]
        elif art == 6:
            p += 4 + 80 * struct.unpack_from(e + "i", b, p)[0]
        elif art == 7:
            unter, g, n = struct.unpack_from(e + "3i", b, p)
            d = b[p + 12:p + 12 + g * n]
            p += 12 + g * n
            if unter == 13:
                lang = dict(x.split(b"=", 1) for x in d.split(b"\t") if b"=" in x)
            elif unter == 20:
                kod = d.decode("ascii", "replace")
        elif art == 999:
            p += 4
            break
        else:
            raise ValueError(f"unbekannter Satz {art}")
    if komp == 2:
        ende = struct.unpack_from(e + "3q", b, p)[1]
        n = struct.unpack_from(e + "2q2i", b, ende)[3]
        teile = [struct.unpack_from(e + "2q2i", b, ende + 24 + 24 * i) for i in range(n)]
        roh = b"".join(zlib.decompress(b[t[1]:t[1] + t[3]]) for t in teile)
    else:
        roh = b[p:]
    breite = len(felder)
    if komp == 0:
        n = len(roh) // 8 // breite
        werte = np.frombuffer(roh[:n * breite * 8], dtype=e + "f8").astype(float)
    else:
        aus, q, schluss = [], 0, False
        while q + 8 <= len(roh) and not schluss:
            befehle = roh[q:q + 8]
            q += 8
            for c in befehle:
                if c == 0:
                    continue
                if c == 252:
                    schluss = True
                    break
                if c == 253:
                    if q + 8 > len(roh):
                        schluss = True
                        break
                    aus.append(struct.unpack_from(e + "d", roh, q)[0])
                    q += 8
                else:
                    aus.append(np.nan if c >= 254 else c - bias)
        n = len(aus) // breite
        werte = np.array(aus[:n * breite], dtype=float)
    m = werte.reshape(-1, breite)
    if 0 < faelle < len(m):
        m = m[:faelle]
    try:
        "".encode(kod)
    except LookupError:
        kod = "latin-1"
    namen, texte, spalten = [], {}, []
    for i, (typ, name, text, fehlt, w) in enumerate(felder):
        if typ != 0:
            continue
        s = m[:, i].copy()
        s[np.abs(s) > 1e300] = np.nan
        if fehlt < 0:
            s[(s >= w[0]) & (s <= w[1])] = np.nan
        for x in (w if fehlt > 0 else w[2:]):
            s[s == x] = np.nan
        voll = lang.get(name.encode("latin-1"), name.encode("latin-1")).decode(kod, "replace").strip()
        namen.append(voll)
        texte[voll] = text.decode(kod, "replace").strip()
        spalten.append(s)
    return namen, texte, np.array(spalten).T if spalten else np.empty((len(m), 0))
