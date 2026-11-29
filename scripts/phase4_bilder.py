#!/usr/bin/env python3
"""Phase E4: Tabellenbilder fuer die unabhaengige visuelle Lesung.

Rastert die PDF-Seiten mit pypdfium2 und schreibt PNG-Ausschnitte mit einem
kleinen eigenen PNG-Encoder (kein Pillow noetig). Es wird **kein** Textlayer
und keine Extraktion verwendet.

Leitlinien: vier vertikale Linien an den x-Positionen der ``M (SD)``-Stuecke
der Kopfzeile (182,04 / 237,48 / 396,60 / 452,04). Sie treffen im Bild die
Kopfzeile selbst und machen die Spaltenzuordnung sichtbar; die Paarkoordinaten
der Extraktion werden dafuer nicht verwendet. Werte und Stichproben-IDs stehen
bewusst nicht im Bild.

Aufruf:
    PYTHONPATH=data/test_runs/pdfium .venv/bin/python.exe scripts/phase4_bilder.py
"""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431"
PDF = BASE / "primaerstudien" / "S004.pdf"
ZIEL = ROOT / "data" / "test_runs" / "phase4_bilder"

SKALA = 5.0
X0, X1 = 40.0, 712.0
ANKER = [182.04, 237.48, 396.60, 452.04]
FARBEN = [(230, 30, 30), (245, 150, 0), (30, 80, 220), (20, 150, 70)]

AUSSCHNITTE = [
    ("kopf_table2", 7, 485.0, 532.0),
    ("band_a", 7, 385.0, 486.0),
    ("band_b", 7, 200.0, 345.0),
    ("band_c", 7, 76.0, 190.0),
    ("table1_kopf", 5, 540.0, 600.0),
    ("table1_age", 5, 205.0, 265.0),
]


def png_schreiben(pfad: Path, breite: int, hoehe: int, zeilen) -> None:
    """RGB-PNG ohne externe Bibliothek schreiben."""
    roh = b"".join(b"\x00" + zeile for zeile in zeilen)

    def chunk(typ: bytes, daten: bytes) -> bytes:
        return (struct.pack(">I", len(daten)) + typ + daten
                + struct.pack(">I", zlib.crc32(typ + daten) & 0xFFFFFFFF))

    kopf = struct.pack(">IIBBBBB", breite, hoehe, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", kopf)
           + chunk(b"IDAT", zlib.compress(roh, 6)) + chunk(b"IEND", b""))
    pfad.write_bytes(png)


def ausschnitt(bitmap, seite_hoehe: float, y_min: float, y_max: float):
    """RGB-Zeilen eines PDF-Ausschnitts (y in pt, Ursprung unten links).

    ``y_max`` ist die obere Kante (groesseres PDF-y), ``y_min`` die untere.
    """
    stride = bitmap.stride
    puffer = bitmap.buffer
    links = int(X0 * SKALA)
    rechts = int(X1 * SKALA)
    oben = int((seite_hoehe - y_max) * SKALA)
    unten = int((seite_hoehe - y_min) * SKALA)
    breite = rechts - links
    zeilen = []
    for y in range(oben, unten):
        start = y * stride + links * 3
        roh = bytes(puffer[start:start + breite * 3])
        rgb = bytearray(len(roh))
        # pypdfium2 liefert BGR (format 2); PNG erwartet RGB.
        rgb[0::3] = roh[2::3]
        rgb[1::3] = roh[1::3]
        rgb[2::3] = roh[0::3]
        zeilen.append(bytes(rgb))
    return breite, len(zeilen), zeilen


def main() -> int:
    import pypdfium2 as pdfium

    ZIEL.mkdir(parents=True, exist_ok=True)
    pdf = pdfium.PdfDocument(str(PDF))
    for name, seite_nr, y_min, y_max in AUSSCHNITTE:
        seite = pdf[seite_nr - 1]
        hoehe = float(seite.get_height())
        bitmap = seite.render(scale=SKALA)
        if seite_nr == 7:
            for x, (r, g, b) in zip(ANKER, FARBEN):
                px = int(x * SKALA)
                # fill_rect(color, left, top, width, height), Ursprung oben links.
                bitmap.fill_rect((r, g, b, 255), px, 0, 3, bitmap.height)
        breite, zeilen_hoch, zeilen = ausschnitt(bitmap, hoehe, y_min, y_max)
        ziel = ZIEL / ("%s.png" % name)
        png_schreiben(ziel, breite, zeilen_hoch, zeilen)
        print("%-16s %4d x %4d  %6.1f KB  %s" % (
            name, breite, zeilen_hoch, ziel.stat().st_size / 1024.0, ziel.name))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
