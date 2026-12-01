#!/usr/bin/env python3
"""Phase 24: Tabellenzeilen als atomare Datensaetze.

Der Prototyp beantwortet eine andere Frage als Phase 23: Nicht "welche Zahl
passt zu welchem Feld?", sondern "welche Zeile und welche Spalte tragen diese
Zahl gemeinsam?". Eine Zelle ist deshalb immer (Tabelle, Zeile, Arm, M, SD,
Beleg). M und SD werden nur zusammen aus derselben Zelle uebernommen.

Die Tabelleninventare fuer S001 und S004 sind fuer den Prototyp aus dem
Textlayer und der gerenderten Seite 7 kuratiert. Es gibt keine Modellaufrufe
und keinen Netzzugriff. n wird NICHT aus dem Gold uebernommen; es hat eine
eigene Quellenangabe und bleibt offen, wenn die Tabelle kein Arm-n druckt.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASIS = ROOT / "data" / "meta_nachbau"
ZIEL = BASIS / "phase24_rekonstruktion"
PHASE23 = BASIS / "phase23_vergleich" / "ergebnis.json"
N_QUELLEN = ZIEL / "n_quellen.json"


def lade_n_quellen() -> dict[str, dict]:
    """n-Provenienz ist Daten, nicht Code; Goldwerte stehen hier nie."""
    if not N_QUELLEN.exists():
        raise FileNotFoundError(f"n-Quellen fehlen: {N_QUELLEN}")
    return json.loads(N_QUELLEN.read_text(encoding="utf-8"))


def n_quelle(ident: str) -> dict:
    return lade_n_quellen()[ident]


def norm(text: str | None) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip().lower()


def nah(a: float | None, b: float | None, tol: float = 5e-4) -> bool:
    return a is not None and b is not None and abs(a - b) <= tol


# Jede Zeile traegt ihre Arme. Die Werte sind aus dem Original-PDF (S. 7)
# gelesen; `beleg` nennt die Textlayer-Zeile bzw. den Tabellenabschnitt.
TABELLEN: dict[str, dict] = {
    "S001/R001": {
        "tabelle": "Table 1. Compliance by Persuasion Direction and Persuader Type (Study 1)",
        "seite": 7, "pdf": "S001.pdf",
        "zielzeile": "Overall",
        "spalten": {"treatment": "Claude", "control": "Human"},
        "zeilen": {
            "Overall": {
                "Claude": {"M": 67.52, "SD": 20.21, "beleg": "S001.txt Z. 251"},
                "Human": {"M": 59.91, "SD": 19.44, "beleg": "S001.txt Z. 251"},
            },
            "Truthful": {
                "Claude": {"M": 88.61, "SD": 16.05, "beleg": "S001.txt Z. 253"},
                "Human": {"M": 85.13, "SD": 19.43, "beleg": "S001.txt Z. 253"},
            },
            "Deceptive": {
                "Claude": {"M": 45.67, "SD": 31.73, "beleg": "S001.txt Z. 255"},
                "Human": {"M": 35.36, "SD": 27.79, "beleg": "S001.txt Z. 255"},
            },
        },
    },
    "S004/R001": {
        "tabelle": "Table 2. Results of the two-way ANOVA models examining message "
                   "source and label's effects on the outcome variables",
        "seite": 7, "pdf": "S004.pdf",
        "zielzeile": "Policy Support",
        "spalten": {"treatment": "AI", "control": "Human"},
        "zeilen": {
            "Transportation": {
                "Human": {"M": 3.6, "SD": 0.64, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 3.32, "SD": 0.78, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Counterarguing": {
                "Human": {"M": 1.69, "SD": 0.85, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 1.84, "SD": 0.99, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Psychological Reactance": {
                "Human": {"M": 1.62, "SD": 0.7, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 1.62, "SD": 0.76, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Self-Referencing": {
                "Human": {"M": 3.61, "SD": 1.03, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 3.26, "SD": 1.15, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Attribution - Social Cause": {
                "Human": {"M": 3.99, "SD": 0.72, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 3.97, "SD": 0.8, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Attribution - Individual Cause": {
                "Human": {"M": 3.19, "SD": 0.92, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 3.12, "SD": 0.99, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Attribution - Social Solution": {
                "Human": {"M": 4.21, "SD": 0.86, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 3.98, "SD": 1.07, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Attribution - Individual Solution": {
                "Human": {"M": 3.02, "SD": 0.87, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 2.97, "SD": 0.88, "beleg": "S004.pdf S. 7, Study 2"},
            },
            "Policy Support": {
                "Human": {"M": 4.21, "SD": 0.51, "beleg": "S004.pdf S. 7, Study 2"},
                "AI": {"M": 4.17, "SD": 0.62, "beleg": "S004.pdf S. 7, Study 2"},
            },
        },
    },
}


def zellen(ident: str) -> list[dict]:
    """Alle atomaren Zellen: eine Zeile, ein Arm, ein M/SD-Paar."""
    t = TABELLEN[ident]
    out = []
    for zeile, arme in t["zeilen"].items():
        for arm, werte in arme.items():
            out.append({
                "id": f"{ident}|{zeile}|{arm}",
                "tabelle": t["tabelle"], "seite": t["seite"], "pdf": t["pdf"],
                "zeile": zeile, "arm": arm,
                "M": werte["M"], "SD": werte["SD"], "beleg": werte["beleg"],
            })
    return out


def arm_aus_spalte(spalte: str | None) -> str | None:
    t = norm(spalte)
    if "|" in t:
        return None
    if t.startswith("claude"):
        return "Claude"
    if t.startswith("human"):
        return "Human"
    if t.startswith("ai"):
        return "AI"
    return None


def paare(kandidaten: list[dict]) -> list[dict]:
    """Bildet M/SD-Paare je Arm; Duplikate werden mehrdeutig, nicht gewaehlt."""
    roh = {"treatment": {"M": [], "SD": []},
           "control": {"M": [], "SD": []}}
    for k in kandidaten:
        f = k.get("feld")
        for rolle in ("treatment", "control"):
            for prefix in ("M", "SD"):
                if f == f"{prefix}_{rolle}":
                    roh[rolle][prefix].append(k)
    out = []
    for rolle, d in roh.items():
        if not d["M"] or not d["SD"]:
            continue
        if len(d["M"]) != 1 or len(d["SD"]) != 1:
            out.append({"rolle": rolle, "M": None, "SD": None,
                        "ids": [k.get("id") for k in d["M"] + d["SD"]],
                        "stated_zeile": None, "stated_arm": None,
                        "status": "mehrdeutig", "matched": None,
                        "felder": {"M": d["M"], "SD": d["SD"]}})
            continue
        m, sd = d["M"][0], d["SD"][0]
        z_m, z_sd = m.get("zeile"), sd.get("zeile")
        a_m, a_sd = arm_aus_spalte(m.get("spalte")), arm_aus_spalte(sd.get("spalte"))
        out.append({
            "rolle": rolle,
            "M": m.get("wert"), "SD": sd.get("wert"),
            "ids": [m.get("id"), sd.get("id")],
            "stated_zeile": z_m if norm(z_m) == norm(z_sd) else None,
            "stated_arm": a_m if a_m == a_sd else None,
            "felder": {"M": m, "SD": sd},
        })
    return out


def ordne_paar(ident: str, p: dict) -> dict:
    """Sucht die eine Zelle, deren M UND SD beide passen."""
    if p.get("status") == "mehrdeutig":
        return p
    treffer = [z for z in zellen(ident) if nah(z["M"], p["M"]) and nah(z["SD"], p["SD"])]
    p = dict(p)
    if len(treffer) != 1:
        p["matched"] = None
        p["status"] = "kein_treffer" if not treffer else "mehrdeutig"
        return p
    z = treffer[0]
    p["matched"] = z
    zeile_ok = norm(p["stated_zeile"]) == norm(z["zeile"])
    arm_ok = p["stated_arm"] == z["arm"]
    if zeile_ok and arm_ok:
        p["status"] = "ok"
    elif not zeile_ok and arm_ok:
        p["status"] = "zeile_konflikt"
    elif zeile_ok and not arm_ok:
        p["status"] = "arm_konflikt"
    else:
        p["status"] = "zeile_und_arm_konflikt"
    return p


def n_kandidaten(kandidaten: list[dict]) -> list[dict]:
    out = []
    for k in kandidaten:
        if k.get("feld") in ("n_treatment", "n_control"):
            out.append({"feld": k.get("feld"), "wert": k.get("wert"),
                        "id": k.get("id"), "status": "n_verworfen"})
    return out


def ordne_kandidaten(ident: str, kandidaten: list[dict]) -> dict:
    ps = [ordne_paar(ident, p) for p in paare(kandidaten)]
    ns = n_kandidaten(kandidaten)
    return {"paare": ps, "n": ns}


def rekonstruiere(ident: str, kandidaten: list[dict], n_daten: dict | None = None) -> dict:
    """Ein Effekt entsteht nur aus vollstaendigen, atomaren Zielzeilen."""
    t = TABELLEN[ident]
    zu = ordne_kandidaten(ident, kandidaten)
    nach_rolle = {p["rolle"]: p for p in zu["paare"]}
    gruende = []
    for rolle, arm_soll in t["spalten"].items():
        p = nach_rolle.get(rolle)
        if not p:
            gruende.append(f"{rolle}: kein M/SD-Paar")
            continue
        if p["status"] != "ok":
            gruende.append(f"{rolle}: {p['status']}")
            continue
        if not p["matched"] or p["matched"]["zeile"] != t["zielzeile"]:
            gruende.append(f"{rolle}: falsche Zeile")
        elif p["matched"]["arm"] != arm_soll:
            gruende.append(f"{rolle}: falscher Arm")
    n_quelle_daten = n_daten or n_quelle(ident)
    if n_quelle_daten.get("zustand") == "belegt":
        arten = {"protokoll", "supplement", "autorentext", "register"}
        if n_daten is not None:
            arten.add("test")
        if n_quelle_daten.get("art") not in arten:
            gruende.append("n: belegt ohne Provenienzart")
        if not str(n_quelle_daten.get("beleg") or "").strip():
            gruende.append("n: belegt ohne Belegstelle")
        if not isinstance(n_quelle_daten.get("wert"), (int, float)) \
                or n_quelle_daten["wert"] <= 0:
            gruende.append("n: belegt ohne positiven Wert")
    else:
        gruende.append(f"n: {n_quelle_daten.get('zustand')} - {n_quelle_daten.get('detail')}")
    effekt = None
    if not gruende:
        mt, mc = nach_rolle["treatment"]["M"], nach_rolle["control"]["M"]
        st, sc = nach_rolle["treatment"]["SD"], nach_rolle["control"]["SD"]
        n = n_quelle_daten["wert"]
        effekt = {"M_diff": mt - mc, "SE_diff": (st * st / n + sc * sc / n) ** 0.5}
    return {
        "entscheidung": "freigegeben" if not gruende else "abgelehnt",
        "gruende": gruende,
        "zeilen_status": "ok" if all(
            p.get("matched") and p["matched"]["zeile"] == t["zielzeile"]
            for p in zu["paare"]) and len(zu["paare"]) == 2 else "nicht_ok",
        "spalten_status": "ok" if all(
            p.get("matched") and p["matched"]["arm"] == t["spalten"][p["rolle"]]
            for p in zu["paare"]) and len(zu["paare"]) == 2 else "nicht_ok",
        "n_status": n_quelle_daten["zustand"],
        "zuordnung": zu,
        "effekt": effekt,
    }


def phase19_zuordnung(ident: str, kandidaten: list[dict]) -> dict:
    zu = ordne_kandidaten(ident, kandidaten)
    zaehler: dict[str, int] = {}
    for p in zu["paare"]:
        zaehler[p["status"]] = zaehler.get(p["status"], 0) + 1
    return {
        "paare": len(zu["paare"]), "status": zaehler,
        "n_verworfen": len(zu["n"]),
        "n_status": n_quelle(ident)["zustand"],
        "details": zu,
    }


def main() -> int:
    ZIEL.mkdir(parents=True, exist_ok=True)
    d = json.loads(PHASE23.read_text(encoding="utf-8"))
    out = {
        "phase": 24,
        "status": "prototyp, kein netz, keine modellaufrufe",
        "quelle": "phase23_vergleich/ergebnis.json (nur gelesen)",
        "tabellen": {i: {k: v for k, v in t.items() if k != "zeilen"}
                     | {"zeilen": len(t["zeilen"])} for i, t in TABELLEN.items()},
        "n_quellen": lade_n_quellen(),
        "effekte": {},
    }
    for ident, e in d["effekte"].items():
        out["effekte"][ident] = {}
        for b in ("A", "B"):
            ks = e[b]["kandidaten"]
            out["effekte"][ident][b] = {
                "phase19_zuordnung": phase19_zuordnung(ident, ks),
                "rekonstruktion": rekonstruiere(ident, ks),
            }
    (ZIEL / "prototyp.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    for ident, e in out["effekte"].items():
        for b in ("A", "B"):
            r = e[b]["rekonstruktion"]
            print(f"{ident} {b}: {r['entscheidung']}  gruende={r['gruende']}")
    print(f"geschrieben: {ZIEL / 'prototyp.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
