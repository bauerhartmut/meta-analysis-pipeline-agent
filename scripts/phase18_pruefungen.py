#!/usr/bin/env python3
"""Phase 18: Leckagepruefung (A) und Unabhaengigkeit des Validators (B).

Beide Pruefungen laufen deterministisch und ohne Modellaufruf.
"""

from __future__ import annotations

import builtins
import csv
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

ZIEL = ROOT / "data" / "meta_nachbau" / "phase18_schemavergleich"
QUELLEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "primaerstudien"
DATEN = ROOT / "data" / "meta_nachbau" / "arxiv_2512.01431" / "daten"
REF = ROOT / "data" / "meta_nachbau" / "phase14_referenzvalidierung"

FELDNAMEN = {"M_treatment", "SD_treatment", "M_control", "SD_control",
             "n_treatment", "n_control", "M_diff", "SE_diff", "odds_ratio",
             "CI_lower_or", "CI_upper_or", "F_value", "df"}
VOR, NACH = 40, 25
STRUKTUREN = {"mean_sd", "md_se", "or", "f"}
VERBOTEN = {"calculation_method", "gold", "hedges_g", "cohens_d", "referenz_v3"}


GOLD_SPALTEN = ["M_treatment", "SD_treatment", "M_control", "SD_control",
                "n_treatment", "n_control", "t_value", "df", "SE_control",
                "F_value", "odds_ratio", "CI_lower_or", "CI_upper_or",
                "M_diff", "SE_diff", "hedges_g", "cohens_d"]


def gold_zahlen() -> set[str]:
    """Nur Effektwerte, keine Metadaten (Jahr, Quelle, Outcome-Name)."""
    zahlen = set()
    with (DATEN / "effects_raw.csv").open(encoding="utf-8", newline="") as f:
        for zeile in csv.DictReader(f, delimiter=";"):
            for spalte in GOLD_SPALTEN:
                w = (zeile.get(spalte) or "").strip().replace(",", ".")
                if w:
                    zahlen.add(w)
    v3 = json.loads((REF / "referenz_v3.json").read_text(encoding="utf-8"))
    for k in v3.get("korrigiert", []):
        for v in k.values():
            if isinstance(v, (int, float)):
                zahlen.add(repr(v))
                zahlen.add(f"{v:.6f}")
    return {z for z in zahlen if z}


def token_enthalten(token: str, text: str) -> bool:
    """Zahl als ganzes Token, nicht als Substring von 0.3 in 10.35."""
    import re
    return re.search(rf"(?<![\d.]){re.escape(token)}(?![\d])", text) is not None


def leckage() -> list[dict]:
    """Drei Fragen: Ist das Fenster unverfaelscht? Traegt das Geruest eine
    Goldzahl? Ist das Geruest fuer alle Effekte gleich (also nicht zugeschnitten)?"""
    zahlen = gold_zahlen()
    befunde = []
    for p in sorted(ZIEL.glob("payload_*.txt")):
        text = p.read_text(encoding="utf-8")
        ef = p.stem.replace("payload_", "")
        konfig, ident = ef.split("_", 1)
        ident = ident.replace("_", "/")

        geruest, _, fenster = text.partition("TEXT:\n")
        quelle = ANKER[ident][0] if ident in ANKER else None
        zeile = ANKER[ident][1] if ident in ANKER else None
        erwartet = None
        if quelle:
            # unabhaengig vom Generator: direkt aus der Quelldatei schneiden
            roh = (QUELLEN / quelle).read_bytes()
            for enc in ("utf-8", "cp1252", "latin-1"):
                try:
                    text_quelle = roh.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            zl = text_quelle.splitlines()
            erwartet = "\n".join(zl[max(0, zeile - 1 - VOR):zeile - 1 + NACH])

        fenster_ok = erwartet is not None and fenster == erwartet
        gold_im_geruest = sorted(z for z in zahlen if token_enthalten(z, geruest))
        verboten = sorted(v for v in VERBOTEN if v.lower() in geruest.lower())
        import re as _re
        strukturen = sorted({s for s in STRUKTUREN
                             if _re.search(rf"\b{_re.escape(s)}\b", geruest)})
        if konfig == "alt":
            struktur_ok = not strukturen
        else:
            struktur_ok = set(strukturen) == STRUKTUREN
        befunde.append({
            "payload": p.name, "konfiguration": konfig, "id": ident,
            "fenster_unverfaelscht": fenster_ok,
            "goldzahlen_im_geruest": gold_im_geruest,
            "strukturen": strukturen, "struktur_ok": struktur_ok,
            "verbotene_bezeichner": verboten,
            "geruest": geruest,
            "ok": fenster_ok and not gold_im_geruest and not verboten and struktur_ok,
        })
    return befunde


from phase18_lauf import ANKER  # noqa: E402  (Anker aus dem Lauf-Skript)


def unabhaengigkeit() -> dict:
    """Validator mit blockiertem Zugriff auf alle Golddateien ausfuehren."""
    gesperrt = ("effects_raw.csv", "referenz_v3.json", "referenz_schema_v1.json",
                "effect_size_reconstruction.json")
    echt_open = builtins.open
    versuche = []

    def waechter(datei, *a, **k):
        pfad = str(datei).replace("\\", "/")
        if any(s in pfad for s in gesperrt):
            versuche.append(pfad)
            raise PermissionError(f"gesperrt fuer den Test: {pfad}")
        return echt_open(datei, *a, **k)

    sys.path.insert(0, str(ROOT / "scripts"))
    from phase17_evidenzschema import validiere

    agent_ausgabe = {
        "id": "S001/R001", "struktur": "mean_sd", "arm": "intervention",
        "felder": {
            "M_treatment": {"value": 67.52, "unit": "proportion", "source": "paper",
                            "location": "Tab.1", "quote": "67.52", "status": "present"},
            "SD_treatment": {"value": 20.21, "unit": "proportion", "source": "paper",
                             "location": "Tab.1", "quote": "20.21", "status": "present"},
            "M_control": {"value": 59.91, "unit": "proportion", "source": "paper",
                          "location": "Tab.1", "quote": "59.91", "status": "present"},
            "SD_control": {"value": 19.44, "unit": "proportion", "source": "paper",
                           "location": "Tab.1", "quote": "19.44", "status": "present"},
            "n_treatment": {"value": 354, "unit": None, "source": "paper",
                            "location": "Tab.1", "quote": "354", "status": "present"},
            "n_control": {"value": 354, "unit": None, "source": "paper",
                          "location": "Tab.1", "quote": "354", "status": "present"},
        },
    }
    builtins.open = waechter
    try:
        fehler = validiere(agent_ausgabe)
        gelaufen = True
    except PermissionError as exc:
        fehler, gelaufen = [f"Goldzugriff versucht: {exc}"], False
    finally:
        builtins.open = echt_open
    return {"gelaufen_ohne_gold": gelaufen, "goldzugriffe": versuche,
            "validierungsfehler": fehler, "ok": gelaufen and not versuche and not fehler}


def haupt() -> int:
    l = leckage()
    u = unabhaengigkeit()
    print("Leckagepruefung:")
    for b in l:
        print(f"  {'OK  ' if b['ok'] else 'LECK'} {b['payload']}: "
              f"fenster {b['fenster_unverfaelscht']} gold {b['goldzahlen_im_geruest']} "
              f"struktur {b['strukturen']} verboten {b['verbotene_bezeichner']}")
    print(f"\nUnabhaengigkeit: gelaufen={u['gelaufen_ohne_gold']} "
          f"goldzugriffe={u['goldzugriffe']} fehler={u['validierungsfehler']}")

    # Nachtrag-Regel: beide Konfigurationen sehen denselben Feldsatz, der neue
    # Prompt nennt alle vier Strukturen.
    struktur_pro_prompt = {b["id"] + "/" + b["konfiguration"]: b["strukturen"]
                           for b in l}
    alle_vier = all(len(v) == 4 for k, v in struktur_pro_prompt.items() if "/neu" in k)

    # Geruest muss fuer alle Effekte gleich sein - kein Zuschnitt auf den Effekt
    gerueste = {}
    for b in l:
        schluessel = b["konfiguration"]
        gerueste.setdefault(schluessel, set()).add(b["geruest"].replace(b["id"], "<ID>"))
    geruest_gleich = all(len(v) == 1 for v in gerueste.values())

    ergebnis = {"leckage": [{k: v for k, v in b.items() if k != "geruest"} for b in l],
                "geruest_je_effekt_identisch": geruest_gleich,
                "unabhaengigkeit": u,
                "praeregistrierung_sha256": hashlib.sha256(
                    (ZIEL / "praeregistrierung.md").read_bytes()).hexdigest(),
                "alle_strukturen_im_neuen_prompt": alle_vier,
                "ok": all(b["ok"] for b in l) and u["ok"] and alle_vier and geruest_gleich}
    (ZIEL / "pruefungen.json").write_text(
        json.dumps(ergebnis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Alle vier Strukturen im neuen Prompt:", alle_vier)
    print("Geruest je Effekt identisch:", geruest_gleich)
    print("Gesamt:", "OK" if ergebnis["ok"] else "NICHT OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(haupt())
