#!/usr/bin/env python3
"""Phase 12A: Kopfzeilen-Geometrie aus dem PDF-Content-Stream.

Der pypdf-Textlayer fasst die Kopfzeile zu EINEM Stueck zusammen
("Category Chatbot vs. Human Coefficient SE p-value", x=167.8). Damit ist
keine Spanne belegbar. Der Content-Stream (`Tj`/`TJ` mit Textmatrix) erhaelt
die einzelnen Textoperationen und ihre Position - genau die Sicht, die
AGENTS.md fuer verschmolzene Layoutzeilen vorsieht.

Kein Modellaufruf. Keine Wortlistenheuristik: Die Spanne wird aus
x-Positionen abgeleitet, und zwar nur dann, wenn ein Kopfstueck mindestens
zwei Subschluessel-Stuecke ueberdeckt.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
ZIEL = ROOT / "data" / "meta_nachbau" / "phase12_geometrie"


def form_strom(reader, page):
    """Der Text dieser Seite liegt in einem Form-XObject, nicht im Seitenstrom.

    Beleg: die Seite hat 16 Operationen (nur `Do` auf `/Im14`) und keinen
    Font; `/Im14` ist Subtype `/Form`. Der Textlayer von pypdf kommt aus
    genau diesem Formular.
    """
    from pypdf.generic import ContentStream

    ressourcen = page.get("/Resources") or {}
    for _, verweis in (ressourcen.get("/XObject") or {}).items():
        objekt = verweis.get_object()
        if objekt.get("/Subtype") == "/Form":
            return ContentStream(objekt, reader), objekt
    return ContentStream(page.get_contents(), reader), None


def stuecke(pdf: Path, seite: int) -> list[dict]:
    """Textoperationen mit Textmatrix und Fontgroesse."""
    from pypdf import PdfReader

    reader = PdfReader(str(pdf))
    page = reader.pages[seite - 1]
    strom, _ = form_strom(reader, page)
    tm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
    lm = list(tm)
    groesse = 10.0
    fuehrend = 12.0
    aus: list[dict] = []

    def text_von(op) -> str:
        """pypdf liefert TextStringObject/ByteStringObject, keine bytes."""
        if isinstance(op, list):
            return "".join(text_von(e) for e in op)
        if isinstance(op, (bytes, bytearray)):
            return op.decode("latin-1", "ignore")
        return str(op)

    for operanden, op in strom.operations:
        try:
            if op == b"BT":
                tm = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]
                lm = list(tm)
            elif op == b"Tf" and len(operanden) >= 2:
                groesse = float(operanden[1])
            elif op == b"TL" and operanden:
                fuehrend = float(operanden[0])
            elif op == b"Tm" and len(operanden) >= 6:
                tm = [float(v) for v in operanden[:6]]
                lm = list(tm)
            elif op == b"Td" and len(operanden) >= 2:
                lm = [lm[0], lm[1], lm[2], lm[3],
                      lm[4] + float(operanden[0]), lm[5] + float(operanden[1])]
                tm = list(lm)
            elif op == b"TD" and len(operanden) >= 2:
                fuehrend = -float(operanden[1])
                lm = [lm[0], lm[1], lm[2], lm[3],
                      lm[4] + float(operanden[0]), lm[5] + float(operanden[1])]
                tm = list(lm)
            elif op == b"T*":
                lm = [lm[0], lm[1], lm[2], lm[3], lm[4], lm[5] - fuehrend]
                tm = list(lm)
            elif op in (b"Tj", b"'", b'"') and operanden:
                if op != b"Tj":
                    lm = [lm[0], lm[1], lm[2], lm[3], lm[4], lm[5] - fuehrend]
                    tm = list(lm)
                text = text_von(operanden[-1])
                if text.strip():
                    breite = len(text) * groesse * 0.5
                    aus.append({"x": round(tm[4], 2), "y": round(tm[5], 2),
                                "size": round(groesse, 2), "text": text,
                                "x2": round(tm[4] + breite, 2)})
            elif op == b"TJ" and operanden:
                text = text_von(operanden[0])
                if text.strip():
                    breite = len(text) * groesse * 0.5
                    aus.append({"x": round(tm[4], 2), "y": round(tm[5], 2),
                                "size": round(groesse, 2), "text": text,
                                "x2": round(tm[4] + breite, 2)})
        except Exception:
            continue
    return aus


def kopfzeile_bauen(zeile: list[dict]) -> dict:
    """Oberschluessel aus x-Ueberdeckung ableiten - nur bei ≥2 Subschluesseln."""
    zeile = sorted(zeile, key=lambda s: s["x"])
    if not zeile:
        return {"spalten": [], "beleg": "keine Stuecke"}
    # Das breiteste Stueck, das mindestens zwei andere ueberdeckt, ist der Ober.
    ober = None
    for kandidat in zeile:
        ueberdeckt = [s for s in zeile if s is not kandidat
                      and kandidat["x"] <= s["x"] and s["x2"] <= kandidat["x2"] + 1]
        if len(ueberdeckt) >= 2 and (ober is None or len(ueberdeckt) > ober[1]):
            ober = (kandidat, len(ueberdeckt), ueberdeckt)
    if ober is None:
        return {"ober": None, "spalten": [], "beleg": "keine Ueberdeckung"}
    kandidat, _, ueberdeckt = ober
    return {"ober": kandidat["text"].strip(),
            "ober_x": [kandidat["x"], kandidat["x2"]],
            "spalten": [{"index": i, "sub": s["text"].strip(),
                         "x": [s["x"], s["x2"]]} for i, s in enumerate(ueberdeckt)],
            "beleg": "x-Ueberdeckung"}


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    alle = stuecke(QUELLEN / "S002.pdf", 28)
    # Kopfzeile: Band um die Zeile mit "Category"
    kopf_y = [s["y"] for s in alle if "Category" in s["text"]]
    if not kopf_y:
        print("Kopfzeile nicht gefunden"); return 1
    y = kopf_y[0]
    zeile = [s for s in alle if abs(s["y"] - y) < 3]
    print("Stuecke der Kopfzeile (y=%.1f):" % y)
    for s in sorted(zeile, key=lambda s: s["x"]):
        print(f"  x={s['x']:7.1f}..{s['x2']:7.1f} size={s['size']:4.1f} | {s['text']!r}")
    bau = kopfzeile_bauen(zeile)
    print("\nRekonstruktion:", json.dumps(bau, ensure_ascii=False, indent=1))

    ergebnis = {"seite": 28, "y": y, "stuecke": zeile, "rekonstruktion": bau}
    (ZIEL / "kopfzeile_s002.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\ngeschrieben:", ZIEL / "kopfzeile_s002.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
