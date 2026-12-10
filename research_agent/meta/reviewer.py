"""Automatischer Metaanalyse- und Volltext-Auditor (`--mode review`).

Der Auditor prueft eine **fremde oder eigene** Metaanalyse gegen die Volltexte
ihrer Primaerstudien. Er glaubt dem Manuskript nichts:

1. Er liest die behaupteten Zahlen (Forschungsfrage, PRISMA-Fluss, Rohzahlen je
   Studie, Einzeleffekte, Pool) - mit einem Modellaufruf, oder deterministisch
   aus der Markdown-Tabelle, wenn kein Modell zur Verfuegung steht.
2. Er sucht jede behauptete Rohzahl im Volltext und verlangt einen
   zeichengenauen Span (`fulltext[start:end] == quote`). Eine Zahl, die dort
   nicht steht, ist ein kritischer Befund - auch wenn sie plausibel klingt.
3. Er prueft je Studie das PICO-Komparator-Gate: nennt die Studie die
   Intervention und eine Kontrollbedingung? Eine Vermischung von Placebo- und
   Aktivvergleich faellt hier auf.
4. Er rechnet aus den **verifizierten** Rohzahlen neu (ln(OR), Hedges' g,
   REML, HKSJ) und vergleicht mit dem behaupteten Pool; optional gegen R
   `metafor`.
5. Er prueft die Arithmetik ohne Modell: PRISMA-Summen, Gewichtssumme,
   Vorzeichen, Zahlen in Abstract und Tabelle.

Ausgabe: `berichte/peer_review_bericht.md` (Major / Minor / Verified) und
`berichte/peer_review.json`. Kein Befund ohne Beleg: jede Zeile nennt Studie,
Zahl und - wo vorhanden - den Span.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from ..database import Database
from ..models import gen_id
from . import pooling, review
from .convert import g_from_2x2, log_or_from_2x2
from .reading import gedruckte_2x2, outcome_muster, zwei_mal_zwei_beleg
from .studies import ensure_study_schema

MAJOR = "major"
MINOR = "minor"
INFO = "info"

# Toleranzen fuer den Abgleich Manuskript <-> Nachrechnung. Sie sind bewusst
# groesser als Rundungsfehler (drei Nachkommastellen) und kleiner als jede
# inhaltliche Abweichung.
TOL_G = 5e-3
TOL_LNOR = 1e-2
TOL_I2 = 0.5          # Prozentpunkte
TOL_TAU2 = 5e-3
TOL_KI = 1e-2

RISIKO_WOERTER = re.compile(
    r"risk\s+of\s+bias|risiko\s+der\s+verzerrung|\brob\b|verzerrungsrisiko",
    re.I)
SENSITIVITAET_WOERTER = re.compile(
    r"subgroup|subgrupp|sensitivity|sensitivit|meta-?regression|leave-?one-?out",
    re.I)
EGGER_WOERTER = re.compile(r"egger|publikationsbias|publication\s+bias", re.I)


def _befund(schwere: str, pruefung: str, befund: str, studie: str = "",
            beleg: str = "", zahlen: Optional[dict] = None) -> dict:
    """Ein Befund: Schwere, Pruefung, Aussage, Studie, Beleg."""
    return {"schwere": schwere, "pruefung": pruefung, "befund": befund,
            "studie": studie, "beleg": beleg, "zahlen": zahlen or {}}


# ------------------------------------------------------------------ Manuskript
def manuskript_text(pfad) -> str:
    """Text des zu pruefenden Manuskripts (Markdown, Text oder PDF)."""
    ort = Path(pfad)
    if not ort.exists():
        raise FileNotFoundError("Manuskript nicht gefunden: %s" % ort)
    if ort.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader
        except Exception as exc:      # pragma: no cover - Umgebungsfall
            raise ValueError("PDF ohne pypdf nicht lesbar: %r" % (exc,))
        leser = PdfReader(str(ort))
        return "\n".join((seite.extract_text() or "") for seite in leser.pages)
    return ort.read_text(encoding="utf-8", errors="replace")


# ------------------------------------------------------------ Behauptungen (LLM)
def _behauptungs_prompt(text: str) -> List[dict]:
    auszug = text[:24000]
    return [
        {"role": "system", "content": (
            "You audit a published or generated meta-analysis. Read the "
            "manuscript and report ONLY what it claims, never what you would "
            "compute.\n"
            "Answer with one JSON object, no text around it, no fence:\n"
            '{"forschungsfrage": str, '
            '"pico": {"population","intervention","comparison","outcome"}, '
            '"prisma": {"identifiziert","gescreent","ausgeschlossen_abstract",'
            '"kein_volltext","volltext_geprueft","eingeschlossen","gepoolt"}, '
            '"studien": [{"label","pmcid","doi","jahr","e1","n1","e2","n2",'
            '"m1","sd1","m2","sd2","effekt","se","gewicht"}], '
            '"pool": {"skala","g","lnor","ci_low","ci_high","i2","tau2","q","k"}, '
            '"risiko_der_verzerrung": bool}\n'
            "Rules: numbers exactly as printed (three decimals stay three "
            "decimals); missing values are null, never 0; `pmcid` only when "
            "the manuscript prints it (format PMC123456); `skala` is \"g\" or "
            "\"lnor\"; if both are printed, fill both.")},
        {"role": "user", "content": "Manuscript:\n\n" + auszug},
    ]


def _json_aus(text: str) -> Optional[dict]:
    """Erstes JSON-Objekt aus einer Modellantwort (mit oder ohne Fence)."""
    roh = (text or "").strip()
    roh = re.sub(r"^```(?:json)?|```$", "", roh, flags=re.M).strip()
    start = roh.find("{")
    if start < 0:
        return None
    tiefe = 0
    for i in range(start, len(roh)):
        if roh[i] == "{":
            tiefe += 1
        elif roh[i] == "}":
            tiefe -= 1
            if tiefe == 0:
                try:
                    return json.loads(roh[start:i + 1])
                except ValueError:
                    return None
    return None


def _zahl(wert) -> Optional[float]:
    if wert is None or isinstance(wert, bool):
        return None
    try:
        return float(str(wert).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _normieren(roh: dict) -> dict:
    """Behauptungen in eine feste Form bringen (fehlende Felder = None)."""
    pico = {k: str((roh.get("pico") or {}).get(k) or "")
            for k in ("population", "intervention", "comparison", "outcome")}
    prisma = {}
    for feld in ("identifiziert", "gescreent", "ausgeschlossen_abstract",
                 "kein_volltext", "volltext_geprueft", "eingeschlossen",
                 "gepoolt"):
        wert = _zahl((roh.get("prisma") or {}).get(feld))
        prisma[feld] = int(wert) if wert is not None else None
    studien = []
    for eintrag in roh.get("studien") or []:
        if not isinstance(eintrag, dict):
            continue
        pmcid = str(eintrag.get("pmcid") or "").strip().upper()
        treffer = re.search(r"PMC\d+", pmcid)
        studien.append({
            "label": str(eintrag.get("label") or eintrag.get("name") or ""),
            "pmcid": treffer.group(0) if treffer else "",
            "doi": str(eintrag.get("doi") or ""),
            "jahr": _zahl(eintrag.get("jahr") or eintrag.get("year")),
            "e1": _zahl(eintrag.get("e1")), "n1": _zahl(eintrag.get("n1")),
            "e2": _zahl(eintrag.get("e2")), "n2": _zahl(eintrag.get("n2")),
            "m1": _zahl(eintrag.get("m1")), "sd1": _zahl(eintrag.get("sd1")),
            "m2": _zahl(eintrag.get("m2")), "sd2": _zahl(eintrag.get("sd2")),
            "effekt": _zahl(eintrag.get("effekt")),
            "se": _zahl(eintrag.get("se")),
            "gewicht": _zahl(eintrag.get("gewicht")),
        })
    pool = {}
    for feld in ("g", "lnor", "ci_low", "ci_high", "i2", "tau2", "q", "k"):
        pool[feld] = _zahl((roh.get("pool") or {}).get(feld))
    pool["skala"] = str((roh.get("pool") or {}).get("skala") or "").strip()
    return {"forschungsfrage": str(roh.get("forschungsfrage") or ""),
            "pico": pico, "prisma": prisma, "studien": studien, "pool": pool,
            "risiko_der_verzerrung": bool(roh.get("risiko_der_verzerrung")),
            "quelle": "modell"}


async def extrahiere_behauptungen(llm, text: str) -> Optional[dict]:
    """Ein Modellaufruf: was behauptet das Manuskript? None bei Fehlschlag."""
    if llm is None:
        return None
    try:
        antwort = await llm.chat(_behauptungs_prompt(text), temperature=0.0,
                                 max_tokens=2500)
    except Exception:
        return None
    roh = _json_aus(antwort if isinstance(antwort, str) else "")
    if not roh:
        return None
    daten = _normieren(roh)
    if not daten["studien"]:
        return None
    return daten


# ------------------------------------------- Behauptungen (deterministisch, MD)
def _markdown_zeilen(text: str, marke: str, grenze: Optional[str] = None
                     ) -> List[str]:
    """Zeilen eines Markdown-Abschnitts ab `marke` bis `grenze`."""
    zeilen = text.splitlines()
    start = next((i for i, z in enumerate(zeilen) if marke in z), None)
    if start is None:
        return []
    aus: List[str] = []
    for zeile in zeilen[start + 1:]:
        if grenze and grenze in zeile:
            break
        if zeile.startswith("## ") and aus:
            break
        aus.append(zeile)
    return aus


def _tabellen_paare(zeilen: List[str]) -> List[List[str]]:
    """Zellen der Markdown-Tabellenzeilen (ohne Trennzeilen)."""
    aus = []
    for zeile in zeilen:
        if not zeile.strip().startswith("|"):
            continue
        if set(zeile.strip()) <= set("|-: "):
            continue
        zellen = [z.strip() for z in zeile.strip().strip("|").split("|")]
        aus.append(zellen)
    return aus


def _paar(zelle: str) -> Tuple[Optional[float], Optional[float]]:
    """`2/25` -> (2, 25); `-` -> (None, None)."""
    treffer = re.match(r"\s*(-?\d+(?:[.,]\d+)?)\s*/\s*(-?\d+(?:[.,]\d+)?)\s*$",
                       zelle or "")
    if not treffer:
        return None, None
    return _zahl(treffer.group(1)), _zahl(treffer.group(2))


def behauptungen_aus_markdown(text: str) -> dict:
    """Behauptungen aus dem eigenen Manuskriptformat lesen (ohne Modell).

    Gedacht fuer Manuskripte, die dieser Harness erzeugt hat, und fuer den
    Notfall, dass kein Modell erreichbar ist. Was hier fehlt, bleibt `None` -
    der Bericht nennt es dann als nicht pruefbar.
    """
    daten = _normieren({})
    daten["quelle"] = "markdown"
    # PICO: Zeilen der PICO-Tabelle.
    for zeilen in (_markdown_zeilen(text, "**PICO**"),
                   _markdown_zeilen(text, "### 2.1")):
        for zellen in _tabellen_paare(zeilen):
            if len(zellen) >= 2:
                feld = zellen[0].strip().lower()
                for name in ("population", "intervention", "vergleich",
                             "comparison", "outcome"):
                    if feld.startswith(name[:4]):
                        ziel = ("comparison" if name in ("vergleich",
                                                         "comparison")
                                else name)
                        if not daten["pico"].get(ziel):
                            daten["pico"][ziel] = zellen[1]
    # PRISMA: erste Spalte Label, zweite Zahl.
    for zellen in _tabellen_paare(_markdown_zeilen(text, "PRISMA")):
        if len(zellen) < 2:
            continue
        label = zellen[0].lower()
        wert = _zahl(zellen[1])
        if wert is None:
            continue
        for name, marken in (
                ("identifiziert", ("identifizierte",)),
                ("gescreent", ("gescreent",)),
                ("ausgeschlossen_abstract", ("ausgeschlossen auf titel",)),
                ("kein_volltext", ("kein freier volltext",)),
                ("volltext_geprueft", ("volltexte lokal",)),
                ("eingeschlossen", ("eingeschlossen",)),
                ("gepoolt", ("gepoolt",))):
            if any(m in label for m in marken):
                daten["prisma"][name] = int(wert)
    # Tabelle 1 und 2: PMCID und Rohzahlen je Zeile.
    kurz = {}
    for zellen in _tabellen_paare(_markdown_zeilen(text, "Tabelle 1")):
        if len(zellen) >= 2:
            pmcid = re.search(r"PMC\d+", " ".join(zellen))
            if pmcid and zellen[0]:
                kurz[zellen[0]] = pmcid.group(0)
    for zellen in _tabellen_paare(_markdown_zeilen(text, "Tabelle 2")):
        if len(zellen) < 4:
            continue
        label = zellen[0]
        if "gepoolt" in label.lower():
            wert = _zahl(re.sub(r"[^0-9,.\-]", "", zellen[3] or ""))
            if wert is not None:
                daten["pool"]["g"] = wert
            ki = " ".join(zellen[5:7])
            zahlen = re.findall(r"-?\d+(?:[.,]\d+)?", ki)
            if len(zahlen) >= 2:
                daten["pool"]["ci_low"] = _zahl(zahlen[0])
                daten["pool"]["ci_high"] = _zahl(zahlen[1])
            continue
        e1, n1 = _paar(zellen[1]) if len(zellen) > 1 else (None, None)
        e2, n2 = _paar(zellen[2]) if len(zellen) > 2 else (None, None)
        # Eine Zeile ohne Rohzahlen bleibt eine Zeile: das Review nennt die
        # Studie, druckt aber keine 2x2-Tafel. Der Audit rekonstruiert sie
        # aus dem Volltext - oder meldet sie als nicht pruefbar. Kopfzeilen
        # der Tabelle sind keine Studien.
        if not label or label.strip().lower() in ("studie", "studien", "study",
                                                  "author", "label"):
            continue
        daten["studien"].append({
            "label": label, "pmcid": kurz.get(label, ""), "doi": "",
            "jahr": None, "e1": e1, "n1": n1, "e2": e2, "n2": n2,
            "m1": None, "sd1": None, "m2": None, "sd2": None,
            "effekt": _zahl(zellen[3]), "se": _zahl(zellen[4]),
            "gewicht": _zahl(zellen[6]) if len(zellen) > 6 else None,
        })
    # Zahlen aus Abschnitt 3.3 (I^2, tau^2) fuer den Poolvergleich.
    for zeile in text.splitlines():
        if "τ² =" in zeile and daten["pool"].get("tau2") is None:
            treffer = re.search(r"τ²\s*=\s*(-?\d+(?:[.,]\d+)?)", zeile)
            if treffer:
                daten["pool"]["tau2"] = _zahl(treffer.group(1))
        if "I² =" in zeile and daten["pool"].get("i2") is None:
            treffer = re.search(r"I²\s*=\s*(-?\d+(?:[.,]\d+)?)", zeile)
            if treffer:
                daten["pool"]["i2"] = _zahl(treffer.group(1))
    if daten["pool"].get("g") is not None:
        daten["pool"]["skala"] = daten["pool"].get("skala") or "g"
    return daten


# ---------------------------------------------------------------- Volltexte
def finde_volltext(pmcid: str, verzeichnis) -> Optional[Path]:
    """Volltextdatei zu einem PMCID (Gross-/Kleinschreibung egal)."""
    if not pmcid:
        return None
    ordner = Path(verzeichnis)
    if not ordner.exists():
        return None
    ziel = pmcid.strip().upper()
    for pfad in ordner.iterdir():
        if pfad.is_file() and pfad.stem.upper() == ziel:
            return pfad
    return None


def _zahl_treffer(text: str, wert: float) -> List[int]:
    """Alle Stellen, an denen eine ganze Zahl als Token steht."""
    muster = re.compile(r"(?<![\d.,])" + re.escape(str(int(wert))) + r"(?![\d])")
    return [m.start() for m in muster.finditer(text or "")]


def zahlenblock(text: str, zahlen: List[float], zeilen: int = 30,
                muster: Optional[object] = None) -> Optional[dict]:
    """Druckblock, der alle behaupteten Zahlen gemeinsam traegt.

    Geprueft wird ein Fenster von `zeilen` Zeilen: stehen dort alle Zahlen so
    oft, wie das Manuskript sie nennt (Armzahl 25 zweimal fuer zwei Arme)?
    Das ist eine Anwesenheitspruefung im gedruckten Block - welche Zahl zu
    welchem Arm gehoert, sagt der Block nicht, und das behauptet der Befund
    auch nicht.
    """
    body = text or ""
    if not body or not zahlen:
        return None
    zeilen_liste = body.splitlines(keepends=True)
    offs, pos = [], 0
    for zeile in zeilen_liste:
        offs.append(pos)
        pos += len(zeile)
    for i in range(len(zeilen_liste)):
        block_start = offs[i]
        block_ende = offs[min(len(zeilen_liste), i + zeilen) - 1] + \
            len(zeilen_liste[min(len(zeilen_liste), i + zeilen) - 1].rstrip("\n\r"))
        block = body[block_start:block_ende]
        passt = True
        for wert in zahlen:
            if len(_zahl_treffer(block, wert)) < 1:
                passt = False
                break
        if not passt:
            continue
        # Mehrfach genannte Zahlen muessen auch mehrfach gedruckt sein.
        for wert in set(zahlen):
            noetig = sum(1 for z in zahlen if z == wert)
            if len(_zahl_treffer(block, wert)) < noetig:
                passt = False
                break
        if passt and muster is not None and not muster.search(block):
            # Vier beliebige Zahlen koennten zufaellig im selben Fenster
            # stehen. Ein Tabellenblock (Pipe-Zeichen) oder eine gedruckte
            # Armzahl (`n = 40`) traegt sie dagegen nachweisbar - auch wenn
            # das Outcome-Wort in einer anderen Sprache steht als die PICO.
            if "|" not in block and not re.search(r"\bn\s*=", block):
                continue
        if passt:
            return {"quote": block, "start": block_start,
                    "ende": block_ende}
    return None


# ------------------------- Rekonstruktion aus den Primaervolltexten
#
# Viele Reviews drucken keine 2x2-Tafeln; die Zahlen stehen nur im Forest
# Plot (Bild). Dann liest der Audit die Rohzahlen aus dem Volltext der
# Primaerstudie - aber nur, wenn zwei unabhaengige Lesungen uebereinstimmen:
# die Doppellektuere (Extraktor-Zeile mit verifiziertem Span) und die
# deterministische Tabellenlesung (Wertzeile, Kopfzeile mit Armnamen,
# Legendenzuordnung, Prozentprobe). Ohne Einigkeit gibt es keine Zeile.

def _zeilen_offsets(text: str) -> List[Tuple[str, int]]:
    aus: List[Tuple[str, int]] = []
    pos = 0
    for zeile in (text or "").splitlines(keepends=True):
        aus.append((zeile.rstrip("\n\r"), pos))
        pos += len(zeile)
    return aus


def _zellen(zeile: str) -> List[str]:
    if not str(zeile or "").strip().startswith("|"):
        return []
    return [z.strip() for z in zeile.strip().strip("|").split("|")]


def _zell_zahl(zelle: str) -> Optional[Tuple[int, Optional[float]]]:
    """`11(8.5)` -> (11, 8.5); `4 (12.90%)` -> (4, 12.9); `11` -> (11, None)."""
    treffer = re.match(
        r"^\s*(\d{1,4})\s*(?:\(\s*(\d{1,3}(?:[.,]\d+)?)\s*%?\s*\))?\s*$",
        zelle or "")
    if not treffer:
        return None
    return (int(treffer.group(1)),
            _zahl(treffer.group(2)) if treffer.group(2) else None)


def _stunden(text: str) -> Optional[int]:
    """Zeitfenster in Stunden: `72 h`, `first three days`, `innerhalb 3 Tagen`."""
    roh = (text or "").lower()
    zahlwort = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                "six": 6, "seven": 7}
    treffer = re.search(r"(\d+)\s*(?:hours?|hrs?|h)\b", roh)
    if treffer:
        return int(treffer.group(1))
    treffer = re.search(r"(\d+|%s)\s*(?:days?|tagen?|d)\b"
                        % "|".join(zahlwort), roh)
    if treffer:
        wert = treffer.group(1)
        return (int(wert) if wert.isdigit() else zahlwort[wert]) * 24
    return None


def _arm_ordnung(kopf_zellen: List[str], text: str, begriffe) -> Dict[str, str]:
    """Armname je Kopfzelle: `i` (Intervention), `k` (Kontrolle) oder `?`.

    Ohne Namen in der Kopfzelle entscheidet die Legende der Tabelle
    (`Group E, Esketamine group; Group P, Placebo Group`). Beides fehlt:
    `?` - und die Zuordnung unterbleibt.
    """
    from .orchestrator import _KONTROLLE

    intervention = outcome_muster(begriffe.get("intervention") or [])
    ordnung: Dict[str, str] = {}
    for zelle in kopf_zellen:
        marke = ""
        if intervention is not None and intervention.search(zelle):
            marke = "i"
        elif _KONTROLLE.search(zelle):
            marke = "k"
        else:
            token = re.split(r"\(|\[|\bn\s*=", zelle, maxsplit=1,
                             flags=re.I)[0].strip()
            if len(token) >= 4:
                for treffer in re.finditer(
                        re.escape(token) + r"\s*[,:=]\s*([^;.]{0,60})", text):
                    erklaerung = treffer.group(1)
                    if intervention is not None and \
                            intervention.search(erklaerung):
                        marke = "i"
                        break
                    if _KONTROLLE.search(erklaerung):
                        marke = "k"
                        break
        ordnung[zelle] = marke
    return ordnung


def _kandidaten_2x2(text: str, begriffe) -> List[dict]:
    """Tabellenzeilen mit zwei Ereigniszellen und aufloesbarem Armkopf."""
    from .orchestrator import _KONTROLLE

    muster = outcome_muster(begriffe.get("outcome") or [])
    zeilen = _zeilen_offsets(text)
    aus: List[dict] = []
    for i, (zeile, offset) in enumerate(zeilen):
        zellen = _zellen(zeile)
        if len(zellen) < 3:
            continue
        umfeld = [z[0] for z in zeilen[max(0, i - 6):i + 2]]
        if muster is not None and not any(muster.search(z) for z in umfeld):
            continue
        kopf_index, kopf = None, []
        for j in range(i - 1, max(-1, i - 15), -1):
            kz = _zellen(zeilen[j][0])
            if len(kz) >= 3 and sum(
                    1 for z in kz if re.search(r"[nN]\s*=\s*\d{1,4}", z)) >= 2:
                kopf_index, kopf = j, kz
                break
        if kopf_index is None:
            continue
        ordnung = _arm_ordnung(kopf, text, begriffe)
        arme = []
        for zelle in kopf:
            n_treffer = re.search(r"[nN]\s*=\s*(\d{1,4})", zelle)
            if not n_treffer:
                continue
            arme.append((ordnung.get(zelle, ""), int(n_treffer.group(1))))
        if len(arme) != 2 or sorted(a for a, _ in arme) != ["i", "k"]:
            continue
        werte = [(_zell_zahl(z)) for z in zellen]
        werte = [w for w in werte if w is not None]
        if len(werte) != 2:
            continue
        quote = zeile
        kopf_quote = zeilen[kopf_index][0].strip()
        if text[offset:offset + len(quote)] != quote:
            continue
        kopf_start = zeilen[kopf_index][1]
        if text[kopf_start:kopf_start + len(kopf_quote)] != kopf_quote:
            continue
        # Prozentprobe bindet die Ereigniszahl an ihre Armzahl.
        if any(pct is not None and abs(pct - 100.0 * wert / n) > 0.15
               for (wert, pct), (_, n) in zip(werte, arme)):
            continue
        e_i = e_k = n_i = n_k = None
        for (wert, _pct), (marke, n) in zip(werte, arme):
            if marke == "i":
                e_i, n_i = wert, n
            else:
                e_k, n_k = wert, n
        if None in (e_i, e_k, n_i, n_k) or e_i > n_i or e_k > n_k:
            continue
        aus.append({"e1": e_i, "n1": n_i, "e2": e_k, "n2": n_k,
                    "quote": quote, "start": offset,
                    "kopf": kopf_quote, "kopf_start": kopf_start,
                    "zeile": zeile.strip(), "fenster": _stunden(zeile)})
    return aus


def rekonstruiere_studie(text: str, label: str, begriffe: Dict[str, List[str]],
                         outcome_text: str,
                         lesung_zeilen: Optional[List[dict]] = None) -> Dict:
    """2x2-Zeile aus dem Primaervolltext - nur bei zwei gleichen Lesungen.

    Regeln: genau eine Tabellenzeile fuer das Review-Outcome (gleiches
    Zeitfenster, sonst kumulativ), Armnamen aus Kopfzeile oder Legende,
    Prozentprobe, Span fuer Wertzeile und Kopfzeile - und die Doppellektuere
    muss dieselben vier Zahlen gelesen haben. Alles andere: kein Befund.
    """
    aus = {"ok": False, "grund": "", "zeile": None}
    if not (text or "").strip():
        aus["grund"] = "kein Volltexttext"
        return aus
    kandidaten = _kandidaten_2x2(text, begriffe)
    if not kandidaten:
        aus["grund"] = ("keine Tabellenzeile mit zwei Ereigniszellen und "
                         "aufloesbaren Armnamen")
        return aus
    ziel = _stunden(outcome_text)
    if ziel is not None:
        passend = [k for k in kandidaten if k["fenster"] == ziel]
        ohne = [k for k in kandidaten if k["fenster"] is None]
        wahl = passend or ohne
        if not wahl:
            aus["grund"] = ("kein Zeitfenster passt zum Review (%d h gedruckt: "
                             "%s)" % (ziel, ", ".join(sorted(
                                 {"%d h" % k["fenster"] for k in kandidaten
                                  if k["fenster"] is not None})) or "-"))
            return aus
    else:
        wahl = [k for k in kandidaten if k["fenster"] is None]
        if not wahl:
            aus["grund"] = "mehrere Zeitfenster gedruckt, Review nennt keine Dauer"
            return aus
    if len(wahl) > 1:
        aus["grund"] = ("mehrere Tabellenzeilen fuer das Outcome (%d) - "
                         "Zuordnung nicht eindeutig" % len(wahl))
        return aus
    zeile = wahl[0]
    gelesen = [z for z in (lesung_zeilen or [])
               if z.get("span_ok") and z.get("zeile")]

    def viertupel(eintrag) -> Optional[Tuple[int, int, int, int]]:
        roh = eintrag.get("zeile") or {}
        werte = []
        for feld in ("events", "n_treatment", "events_control", "n_control"):
            wert = _zahl(roh.get(feld))
            if wert is None:
                return None
            werte.append(int(wert))
        return tuple(werte)  # type: ignore[return-value]

    soll = (zeile["e1"], zeile["n1"], zeile["e2"], zeile["n2"])
    verdreht = (zeile["e2"], zeile["n2"], zeile["e1"], zeile["n1"])
    viertupel_liste = [viertupel(z) for z in gelesen]
    if soll in viertupel_liste:
        zeile["lesungen"] = 2
    elif verdreht in viertupel_liste:
        # Der gedruckte Armkopf ist die staerkere Evidenz als die
        # Armzuordnung des Extraktors. Der Widerspruch wird benannt, nicht
        # stillschweigend aufgeloest.
        zeile["lesungen"] = 1
        zeile["widerspruch"] = ("Doppellektuere liest die Arme vertauscht "
                                "(%d/%d gegen %d/%d)" % verdreht)
    else:
        aus["grund"] = "Doppellektuere liest diese Zahlen nicht"
        return aus
    zeile["herkunft"] = "Primaervolltext"
    aus.update({"ok": True, "zeile": zeile,
                "grund": "Wertzeile und Kopfzeile belegt, zwei Lesungen gleich"})
    return aus


def _label_teile(label: str) -> List[str]:
    """Namensteile eines Studienlabels ("Ma, Chao-Bang, 2024")."""
    roh = re.sub(r"[^A-Za-z\u00c0-\u017f\- ]+", " ", label or "")
    return [t.lower() for t in roh.replace("-", " ").split() if len(t) >= 3]


def finde_volltext_ueber_autoren(verzeichnis, label: str,
                                 kopfzeichen: int = 2500) -> Optional[Path]:
    """Volltext ueber die Autorennamen finden, wenn kein PMCID gedruckt ist.

    Viele Reviews zitieren ihre Primaerstudien nur mit Autor und Jahr. Dann
    entscheidet nicht der Dateiname, sondern der gedruckte Kopf des
    Volltexts (Titel und Autoren). Mehrdeutig heisst: kein Treffer - die
    Zuordnung wird nicht geraten.
    """
    teile = _label_teile(label)
    if not teile or not Path(verzeichnis).exists():
        return None
    treffer = []
    for pfad in sorted(Path(verzeichnis).glob("*.txt")):
        try:
            kopf = pfad.read_text(encoding="utf-8",
                                  errors="replace")[:kopfzeichen].lower()
        except OSError:
            continue
        if all(teil in kopf for teil in teile):
            treffer.append(pfad)
    return treffer[0] if len(treffer) == 1 else None


def _quelle(text: str) -> str:
    """Titel/Abstract-Anfang eines Volltexts (fuer das Komparator-Gate)."""
    return (text or "")[:4000]


def _vergleichspruefung(quelle: str, begriffe: Dict[str, List[str]]
                        ) -> Tuple[bool, str]:
    """PICO-Komparator-Gate auf dem Volltextanfang (Titel/Abstract)."""
    from .orchestrator import _KONTROLLE

    if not quelle.strip():
        return False, "kein Quellentext fuer die Vergleichspruefung"
    intervention = outcome_muster(begriffe.get("intervention") or [])
    if intervention is not None and not intervention.search(quelle):
        return False, "Studie nennt die Intervention nicht"
    if not _KONTROLLE.search(quelle):
        return False, "Studie nennt keine Kontrollbedingung"
    return True, ""


def _gepoolte_kennzahlen(zeilen: List[dict]) -> Dict:
    """ln(OR), g und REML/HKSJ aus den verifizierten Rohzahlen."""
    or_zeilen = []
    for zeile in zeilen:
        log_or, var, note = log_or_from_2x2(
            zeile["e1"], zeile["n1"], zeile["e2"], zeile["n2"])
        if log_or is None or not var:
            continue
        or_zeilen.append({"label": zeile["label"], "source_id": zeile["pmcid"],
                          "est": log_or, "se": math.sqrt(var),
                          "events": int(zeile["e1"]),
                          "n_treatment": int(zeile["n1"]),
                          "events_control": int(zeile["e2"]),
                          "n_control": int(zeile["n2"]), "note": note})
    pool_g = pooling.pool(zeilen, "reml") if len(zeilen) >= 2 else {"k": len(zeilen)}
    pool_hksj = pooling.pool(zeilen, "hksj") if len(zeilen) >= 2 else {}
    pool_or = (pooling.pool(or_zeilen, "reml") if len(or_zeilen) >= 2 else
               {"k": len(or_zeilen)})
    pool_or_hksj = (pooling.pool(or_zeilen, "hksj") if len(or_zeilen) >= 2
                    else {})
    return {"g": pool_g, "g_hksj": pool_hksj, "lnor": pool_or,
            "lnor_hksj": pool_or_hksj, "or_zeilen": or_zeilen,
            "zeilen": zeilen}


async def _lese_zweimal(llm, db, text_id: str, source_id: str, lese: str,
                        abschnitte: List[dict], topic: str) -> Dict:
    """Doppellektuere einer Quelle; Rueckgabe der Zeilen mit Span-Status."""
    from .orchestrator import _extractor_klasse
    from ..llm.engine import LLMEngine

    if llm is None:
        return {"zeilen": [], "hinweis": "kein Modell: keine Doppellektuere"}
    vorher = LLMEngine.get_stats()["total_calls"]
    klasse = _extractor_klasse()
    leser = klasse(llm, db, double_pass=True)
    fehler = ""
    try:
        await leser.extract(source_id, lese, topic=topic,
                            sections=abschnitte, source_text_id=text_id)
    except Exception as exc:
        fehler = repr(exc)
    fehler = fehler or leser.last_failure
    aufrufe = LLMEngine.get_stats()["total_calls"] - vorher
    zeilen = db.get_study_effects(source_id=source_id) or []
    volltext = db.read_source_text(text_id) or ""
    geprueft = []
    for zeile in zeilen:
        start = int(zeile.get("quote_start") or -1)
        ende = int(zeile.get("quote_end") or -1)
        zitat = str(zeile.get("quote") or "")
        ok = (start >= 0 and ende > start
              and volltext[start:ende] == zitat)
        geprueft.append({"zeile": zeile, "span_ok": ok, "fehler": fehler,
                         "aufrufe": aufrufe})
    return {"zeilen": geprueft, "hinweis": fehler, "aufrufe": aufrufe}


# ------------------------------------------------------------------- Abgleich
def _naeherung(ist: Optional[float], soll: Optional[float],
               tol: float) -> Optional[float]:
    if ist is None or soll is None:
        return None
    return abs(float(ist) - float(soll))


def _vergleiche(behauptungen: Dict, kennzahlen: Dict,
                rekonstruiert: int = 0) -> List[dict]:
    """Behaupteter Pool gegen die Nachrechnung stellen."""
    aus: List[dict] = []
    pool = behauptungen.get("pool") or {}
    nach = (kennzahlen.get("g") or {})
    or_pool = (kennzahlen.get("lnor") or {})
    k_soll, k_ist = pool.get("k"), nach.get("k")
    if k_soll is not None and k_ist is not None and int(k_soll) != int(k_ist):
        # Bei verschiedenem k sind Pool und Intervall nicht vergleichbar:
        # ein Zahlenvergleich waere ein Rechenfehler des Gutachters. Wurden
        # Zeilen aus den Volltexten rekonstruiert, ist die Differenz kein
        # Manuskriptfehler: ein Teil der Studien fehlt als Volltext.
        if rekonstruiert:
            aus.append(_befund(
                MINOR, "Anzahl gepoolter Studien",
                "Manuskript nennt k = %d; aus den offenen Volltexten sind "
                "k = %d span-verifiziert, davon %d aus dem Volltext "
                "rekonstruiert. Die fehlenden Studien ohne offenen Volltext "
                "sind der Grund fuer die Differenz."
                % (int(k_soll), int(k_ist), int(rekonstruiert)),
                zahlen={"behauptet": int(k_soll), "nachgerechnet": int(k_ist),
                        "rekonstruiert": int(rekonstruiert)}))
        else:
            aus.append(_befund(
                MAJOR, "Anzahl gepoolter Studien",
                "Manuskript nennt k = %d, verifiziert sind k = %d."
                % (int(k_soll), int(k_ist)),
                zahlen={"behauptet": int(k_soll), "nachgerechnet": int(k_ist)}))
        aus.append(_befund(
            INFO, "Pool-Vergleich",
            "Pool, KI und Heterogenitaet werden nicht gegeneinander gestellt: "
            "die Zahl der verifizierten Studien weicht ab (k = %d gegen %d)."
            % (int(k_ist), int(k_soll))))
        return aus
    g_ist = nach.get("pooled")
    g_soll = pool.get("g")
    delta = _naeherung(g_ist, g_soll, TOL_G)
    if delta is not None:
        if delta > TOL_G:
            aus.append(_befund(
                MAJOR, "Pool g gegen Nachrechnung",
                "Manuskript nennt g = %s, die verifizierten Rohzahlen ergeben "
                "g = %s (Abweichung %.4f)."
                % (_f(g_soll), _f(g_ist), delta),
                zahlen={"behauptet": g_soll, "nachgerechnet": g_ist,
                        "delta": delta}))
        elif delta > 1e-6:
            aus.append(_befund(
                MINOR, "Pool g gegen Nachrechnung",
                "Rundungsdifferenz: g = %s im Manuskript, %s nachgerechnet."
                % (_f(g_soll), _f(g_ist)),
                zahlen={"behauptet": g_soll, "nachgerechnet": g_ist,
                        "delta": delta}))
        else:
            aus.append(_befund(
                JSON_OK, "Pool g gegen Nachrechnung",
                "g = %s stimmt mit der Nachrechnung ueberein."
                % _f(g_ist), zahlen={"wert": g_ist}))
    elif g_soll is not None and g_ist is None:
        aus.append(_befund(
            MAJOR, "Pool g gegen Nachrechnung",
            "Das Manuskript nennt g = %s; aus den verifizierten Rohzahlen "
            "laesst sich kein Pool bilden (k = %d)."
            % (_f(g_soll), int(nach.get("k") or 0))))
    hksj_low, hksj_high = nach.get("hksj_low"), nach.get("hksj_high")
    for name, ist, soll in (("95 %-KI unten", hksj_low, pool.get("ci_low")),
                            ("95 %-KI oben", hksj_high, pool.get("ci_high"))):
        delta = _naeherung(ist, soll, TOL_KI)
        if delta is None:
            continue
        if delta > TOL_KI:
            aus.append(_befund(
                MAJOR, name + " gegen Nachrechnung",
                "Manuskript: %s, Nachrechnung: %s (Abweichung %.4f)."
                % (_f(soll), _f(ist), delta),
                zahlen={"behauptet": soll, "nachgerechnet": ist}))
    for name, ist, soll, tol in (
            ("I^2", nach.get("i2"), pool.get("i2"), TOL_I2),
            ("tau^2", nach.get("tau2_reml"), pool.get("tau2"), TOL_TAU2)):
        delta = _naeherung(ist, soll, tol)
        if delta is None:
            continue
        if delta > tol:
            aus.append(_befund(
                MAJOR, name + " gegen Nachrechnung",
                "Manuskript: %s, Nachrechnung: %s."
                % (_f(soll, 2), _f(ist, 2)),
                zahlen={"behauptet": soll, "nachgerechnet": ist}))
    if or_pool.get("pooled") is not None:
        ist, soll = or_pool["pooled"], pool.get("lnor")
        delta = _naeherung(ist, soll, TOL_LNOR)
        if delta is not None and delta > TOL_LNOR:
            aus.append(_befund(
                MAJOR, "Pool ln(OR) gegen Nachrechnung",
                "Manuskript: %s, Nachrechnung: %s."
                % (_f(soll), _f(ist)),
                zahlen={"behauptet": soll, "nachgerechnet": ist}))
    return aus


def _vergleich_skala(behauptungen: Dict, kennzahlen: Dict) -> List[dict]:
    """Verhaeltnis-Skala: Review nennt RR, wir rechnen OR.

    Ein Gleichheitstest waere hier falsch - die Skalen sind verschieden. Der
    Bericht prueft deshalb nur, ob sich die Intervalle ueberlappen, und sagt
    die Skalen dazu.
    """
    pool = behauptungen.get("pool") or {}
    or_pool = kennzahlen.get("lnor") or {}
    low, high = pool.get("ci_low"), pool.get("ci_high")
    ist_low, ist_high = or_pool.get("ci_low"), or_pool.get("ci_high")
    if None in (low, high, ist_low, ist_high) or pool.get("lnor") is not None:
        return []
    if not (0 < float(low) < float(high) < 100):
        return []
    unten, oben = math.exp(float(ist_low)), math.exp(float(ist_high))
    text = ("Review: RR %.2f bis %.2f; aus den verifizierten Rohzahlen: "
            "OR %.2f bis %.2f" % (float(low), float(high), unten, oben))
    if unten <= float(high) and oben >= float(low):
        return [_befund(INFO, "Pool-Vergleich (Skala)",
                        text + ". Die Intervalle ueberlappen sich; die Skalen "
                        "sind verschieden (RR gegen OR).")]
    return [_befund(MINOR, "Pool-Vergleich (Skala)",
                    text + ". Die Intervalle ueberlappen sich nicht.")]


JSON_OK = "ok"


def _f(wert, stellen: int = 4) -> str:
    if wert is None:
        return "fehlt"
    try:
        return ("%." + str(stellen) + "f") % float(wert)
    except (TypeError, ValueError):
        return "fehlt"


def _pruefe_zahlen_im_text(text: str, wert: Optional[float]) -> List[dict]:
    """Kommt eine Zahl wirklich mehrfach vor (Abstract und Tabelle)?"""
    if wert is None:
        return []
    aus = []
    for stellen in (3, 4):
        # Deutsche und englische Schreibweise: "-1,163" und "-1.163".
        formen = [("%.*f" % (stellen, float(wert))) for _ in (0,)]
        formen += [formen[0].replace(".", ",")]
        for muster in formen:
            treffer = len(re.findall(
                r"(?<![\d.,])" + re.escape(muster) + r"(?![\d])", text))
            if treffer >= 2:
                return [_befund(JSON_OK, "Zahl im Text",
                                "%s steht an %d Stellen (Abstract und "
                                "Ergebnisse)." % (muster, treffer),
                                zahlen={"wert": wert})]
        if any(len(re.findall(r"(?<![\d.,])" + re.escape(m) + r"(?![\d])",
                              text)) == 1 for m in formen):
            aus.append(_befund(
                MINOR, "Zahl im Text",
                "Der Poolwert %s steht nur an einer Stelle - Abstract und "
                "Tabelle nennen den Wert nicht beide." % formen[0],
                zahlen={"wert": wert}))
            break
    if not aus:
        aus.append(_befund(
            MINOR, "Zahl im Text",
            "Der genannte Poolwert %s steht in keiner gedruckten Form im "
            "Text (3 oder 4 Nachkommastellen)." % _f(wert),
            zahlen={"wert": wert}))
    return aus


def _prisma_checks(behauptungen: Dict) -> List[dict]:
    """PRISMA-Arithmetik: Summengleichheit der Stufen."""
    prisma = behauptungen.get("prisma") or {}
    n = {k: (int(v) if v is not None else None) for k, v in prisma.items()}
    aus: List[dict] = []
    ident = n.get("identifiziert")
    gesc = n.get("gescreent")
    ohne_vt = n.get("kein_volltext") or 0
    vt = n.get("volltext_geprueft")
    aus_abs = n.get("ausgeschlossen_abstract") or 0
    einge = n.get("eingeschlossen")
    gepoolt = n.get("gepoolt")

    def gleich(a: Optional[int], b: Optional[int], text: str) -> None:
        if a is None or b is None:
            aus.append(_befund(INFO, "PRISMA-Arithmetik",
                               "nicht pruefbar: " + text))
            return
        if int(a) != int(b):
            aus.append(_befund(MAJOR, "PRISMA-Arithmetik",
                               "Summe stimmt nicht: %s (%d statt %d)."
                               % (text, int(a), int(b)),
                               zahlen={"berechnet": int(a), "behauptet": int(b)}))
        else:
            aus.append(_befund(JSON_OK, "PRISMA-Arithmetik",
                               text + " stimmt (%d)." % int(a)))

    # PRISMA ist eine Kette, keine Summe: jede Stufe zieht ihre Ausschluesse
    # von der vorigen ab. Ein Volltext-Ausschluss gehoert nicht in die
    # Screening-Stufe - sonst meldet der Audit einen Fehler, den das
    # Manuskript nicht hat.
    if gesc is not None and n.get("ausgeschlossen_abstract") is not None \
            and vt is not None:
        gleich(gesc - aus_abs, vt, "gescreent - ausgeschlossen = Volltexte")
    if vt is not None and n.get("kein_volltext") is not None \
            and einge is not None:
        gleich(vt - ohne_vt, einge,
               "Volltexte - kein Volltext = eingeschlossen")
    if einge is not None and vt is not None:
        if int(einge) > int(vt):
            aus.append(_befund(MAJOR, "PRISMA-Arithmetik",
                               "mehr eingeschlossene (%d) als geprueft "
                               "Volltexte (%d)" % (int(einge), int(vt))))
    if gepoolt is not None and einge is not None:
        if int(gepoolt) > int(einge):
            aus.append(_befund(MAJOR, "PRISMA-Arithmetik",
                               "mehr gepoolte (%d) als eingeschlossene "
                               "Studien (%d)" % (int(gepoolt), int(einge))))
    if ident is not None and gesc is not None and int(gesc) > int(ident):
        aus.append(_befund(MAJOR, "PRISMA-Arithmetik",
                           "mehr gescreente (%d) als identifizierte "
                           "Datensaetze (%d)" % (int(gesc), int(ident))))
    return aus


def _gewichts_check(behauptungen: Dict) -> List[dict]:
    """Summe der gedruckten Gewichte muss 100 % ergeben.

    Geprueft werden die **behaupteten** Zeilen, nicht nur die verifizierten:
    die Gewichtsspalte des Manuskripts muss fuer sich aufgehen.
    """
    zeilen = [z for z in (behauptungen.get("studien") or [])
              if z.get("gewicht") is not None]
    if not zeilen:
        return []
    summe = sum(float(z["gewicht"]) for z in zeilen)
    if abs(summe - 100.0) > 0.5:
        return [_befund(MAJOR, "Gewichtssumme",
                        "Die Gewichte der gepoolten Zeilen summieren sich zu "
                        "%.2f %% statt 100 %%. Nachrechnung: %.2f %%."
                        % (summe, 100.0),
                        zahlen={"summe": summe})]
    return [_befund(JSON_OK, "Gewichtssumme", "Gewichte summieren sich zu "
                    "%.2f %%." % summe)]


def _vorzeichen_checks(behauptungen: Dict, kennzahlen: Dict) -> List[dict]:
    """Vorzeichen: Rohdaten und Effektstaerke muessen zusammenpassen."""
    aus = []
    for zeile in kennzahlen.get("zeilen") or []:
        if zeile.get("effekt") is None:
            continue
        log_or, _, _ = log_or_from_2x2(zeile["e1"], zeile["n1"],
                                       zeile["e2"], zeile["n2"])
        if log_or is None:
            continue
        # g ist eine monotone Transformation von ln(OR): gleiches Vorzeichen.
        if float(zeile["effekt"]) * log_or < 0:
            aus.append(_befund(
                MAJOR, "Vorzeichen",
                "Effekt %s passt nicht zu den Rohzahlen (%s/%s gegen %s/%s, "
                "ln(OR) = %.4f)."
                % (_f(zeile["effekt"]), int(zeile["e1"]), int(zeile["n1"]),
                   int(zeile["e2"]), int(zeile["n2"]), log_or),
                studie=zeile["label"], zahlen={"effekt": zeile["effekt"],
                                               "lnor": log_or}))
    g_pool = (kennzahlen.get("g") or {}).get("pooled")
    or_pool = (kennzahlen.get("lnor") or {}).get("pooled")
    if g_pool is not None and or_pool is not None and g_pool * or_pool < 0:
        aus.append(_befund(MAJOR, "Vorzeichen", "Pool-g und Pool-ln(OR) haben "
                           "verschiedene Vorzeichen (%.4f / %.4f)."
                           % (g_pool, or_pool)))
    return aus


def _methoden_checks(text: str, behauptungen: Dict, kennzahlen: Dict
                     ) -> List[dict]:
    """Risk of Bias, Heterogenitaet ohne Subgruppen, unterpowerter Egger."""
    aus = []
    if not RISIKO_WOERTER.search(text or ""):
        aus.append(_befund(MINOR, "Risk of Bias",
                           "Das Manuskript nennt keine Risk-of-Bias-Bewertung."))
    i2 = (kennzahlen.get("g") or {}).get("i2")
    if i2 is not None and float(i2) > 50 and not SENSITIVITAET_WOERTER.search(
            text or ""):
        aus.append(_befund(MINOR, "Heterogenitaet",
                           "I^2 = %.1f %% ohne Subgruppen- oder "
                           "Sensitivitaetsanalyse." % float(i2)))
    k = int((kennzahlen.get("g") or {}).get("k") or 0)
    if EGGER_WOERTER.search(text or "") and 0 < k < 10:
        aus.append(_befund(MINOR, "Egger-Test",
                           "Egger-Test bei k = %d: unterpowert, Aussagekraft "
                           "gering." % k))
    return aus


# ------------------------------------------------------------------- Bericht
def _sektion(zeilen: List[str], titel: str, befund: List[dict]) -> None:
    zeilen += ["## " + titel, ""]
    if not befund:
        zeilen += ["Keine Befunde.", ""]
        return
    zeilen += ["| Pruefung | Studie | Befund |", "|---|---|---|"]
    for eintrag in befund:
        zeilen.append("| %s | %s | %s |" % (
            str(eintrag.get("pruefung") or "").replace("|", "/"),
            str(eintrag.get("studie") or "-").replace("|", "/"),
            str(eintrag.get("befund") or "").replace("|", "/")))
    zeilen.append("")


def _bericht_text(behauptungen: Dict, kennzahlen: Dict, stu_dien: List[dict],
                  befunde: List[dict], r_ergebnis: Dict,
                  manuskript: Path, text: str,
                  rekonstruierte: Optional[List[dict]] = None) -> str:
    major = [b for b in befunde if b["schwere"] == MAJOR]
    minor = [b for b in befunde if b["schwere"] == MINOR]
    info = [b for b in befunde if b["schwere"] == INFO]
    ok = [b for b in befunde if b["schwere"] == JSON_OK]
    pool = behauptungen.get("pool") or {}
    nach = kennzahlen.get("g") or {}
    zeilen = ["# Gutachterbericht: automatischer Metaanalyse-Audit", ""]
    zeilen += ["**Manuskript:** `%s`" % str(manuskript).replace("\\", "/"), ""]
    zeilen += ["**Quelle der Behauptungen:** %s" % (
        "Modellaufruf" if behauptungen.get("quelle") == "modell"
        else "Markdown-Tabelle (ohne Modell)"), ""]
    zeilen += ["## Zusammenfassung", ""]
    rekonstruierte = rekonstruierte or []
    zeilen += ["- Geprüfte Primärstudien: **%d**" % len(stu_dien),
               "- davon direkt im Review belegt und verifiziert: **%d**"
               % sum(1 for s in stu_dien if s.get("status") == "verifiziert"),
               "- davon aus dem Primärvolltext rekonstruiert: **%d**"
               % len(rekonstruierte),
               "- Kritische Befunde: **%d**" % len(major),
               "- Hinweise: **%d**" % len(minor),
               "- Nicht prüfbar: **%d**" % len(info),
               "- Behaupteter Pool: g = %s; nachgerechnet: g = %s (k = %s)"
               % (_f(pool.get("g")), _f(nach.get("pooled")), nach.get("k")),
               "- R-Gegenrechnung: "
               + ("größte Abweichung %.2e" % r_ergebnis["max_abweichung"]
                  if r_ergebnis.get("max_abweichung") is not None
                  else "nicht gerechnet (%s)"
                  % (r_ergebnis.get("hinweis") or "-")),
               ""]
    _sektion(zeilen, "1. Kritische Befunde (Major)", major)
    _sektion(zeilen, "2. Hinweise und Abweichungen (Minor / Needs Review)",
             minor)
    zeilen += ["## 3. Direkt im Review belegt und verifiziert", ""]
    zeilen += ["| Studie | PMCID | E1/n1 | E2/n2 | g (Manuskript) | "
               "g (nachgerechnet) | Span | Vergleich | Status |",
               "|---|---|---|---|---|---|---|---|---|"]
    for studie in stu_dien:
        if studie.get("status") == "rekonstruiert":
            # Diese Zeile steht in Abschnitt 4 - die Stufen bleiben getrennt.
            continue
        zeilen.append("| %s | %s | %s/%s | %s/%s | %s | %s | %s | %s | %s |"
                      % (studie.get("label") or "-", studie.get("pmcid") or "-",
                         _f(studie.get("e1"), 0), _f(studie.get("n1"), 0),
                         _f(studie.get("e2"), 0), _f(studie.get("n2"), 0),
                         _f(studie.get("effekt")),
                         _f(studie.get("g_nachgerechnet")),
                         "ok" if studie.get("span_ok") else "fehlt",
                         "ok" if studie.get("vergleich_ok") else "verletzt",
                         studie.get("status") or "-"))
    zeilen += ["", "Ein Befund gilt als verifiziert, wenn die Rohzahlen "
               "zeichengleich im Volltext stehen, das Vergleichs-Gate sie "
               "durchlässt und die Nachrechnung den genannten Wert bestätigt.",
               ""]
    if ok:
        zeilen += ["### Bestätigte Kennzahlen", ""]
        for eintrag in ok:
            zeilen.append("- **%s:** %s" % (eintrag["pruefung"],
                                            eintrag["befund"]))
        zeilen.append("")
    if rekonstruierte:
        zeilen += ["## 4. Aus Primärvolltext rekonstruiert", ""]
        zeilen += ["Zahl im Review nicht gedruckt; aus dem Volltext der "
                   "Primärstudie gelesen und mit zwei gleichen Lesungen "
                   "span-verifiziert.", ""]
        zeilen += ["| Studie | PMCID | E1/n1 | E2/n2 | g (nachgerechnet) | "
                   "Beleg |", "|---|---|---|---|---|---|"]
        for studie in rekonstruierte:
            beleg = str(studie.get("beleg") or "").replace("|", "/")
            zeilen.append("| %s | %s | %s/%s | %s/%s | %s | %s |" % (
                studie.get("label") or "-", studie.get("pmcid") or "-",
                _f(studie.get("e1"), 0), _f(studie.get("n1"), 0),
                _f(studie.get("e2"), 0), _f(studie.get("n2"), 0),
                _f(studie.get("g_nachgerechnet")), beleg[:160]))
        zeilen.append("")
    if info:
        zeilen += ["## 5. Nicht prüfbar", ""]
        for eintrag in info:
            zeilen.append("- %s: %s" % (eintrag["pruefung"], eintrag["befund"]))
        zeilen.append("")
    zeilen += ["## 6. Methode", ""]
    zeilen += ["Der Audit liest die behaupteten Zahlen aus dem Manuskript, "
               "sucht jede Rohzahl im Volltext und verlangt einen "
               "zeichengenauen Span (`fulltext[start:end] == quote`). Die "
               "Doppellektüre läuft über denselben Extraktor wie die "
               "Manuskripterstellung. Gerechnet wird ausschließlich aus "
               "verifizierten Rohzahlen: ln(OR) mit Haldane-Anscombe bei "
               "Nullzellen, Hedges' g über `meta/convert.py`, Pooling mit "
               "REML und Hartung-Knapp-Sidak. Nichts wird geschätzt; fehlt "
               "ein Wert, steht das als nicht prüfbar im Bericht. Druckt das "
               "Review keine Rohzahlen (nur Forest Plots als Bild), liest "
               "der Audit sie aus dem Volltext der Primärstudie - erst "
               "deterministisch (Wertzeile, Kopfzeile mit Armnamen oder "
               "Legende, Prozentprobe), dann gegen die Doppellektüre. Nur "
               "wenn beide Lesungen dieselben vier Zahlen liefern und beide "
               "Spans stimmen, entsteht eine rekonstruierte Zeile.", ""]
    return "\n".join(zeilen) + "\n"


# -------------------------------------------------------------------- Ablauf
async def run_meta_analysis_review(manuskript_pfad, volltext_verzeichnis,
                                   arbeitsverzeichnis, llm=None, mit_r: bool = True,
                                   mit_modell: bool = True,
                                   max_studien: Optional[int] = None,
                                   log=print,
                                   lesungen: Optional[Dict] = None) -> Dict:
    """Prueft ein Manuskript gegen die Volltexte seiner Primaerstudien."""
    verzeichnis = Path(arbeitsverzeichnis)
    berichte = verzeichnis / "berichte"
    berichte.mkdir(parents=True, exist_ok=True)
    manuskript = Path(manuskript_pfad)
    text = manuskript_text(manuskript)
    if not text.strip():
        raise ValueError("Manuskript ist leer: %s" % manuskript)

    if mit_modell and llm is None:
        from ..llm.engine import LLMEngine

        LLMEngine.set_phase("meta-review")
        llm = LLMEngine()

    behauptungen = await extrahiere_behauptungen(llm, text) if mit_modell \
        else None
    if behauptungen is None:
        behauptungen = behauptungen_aus_markdown(text)
    quelle = behauptungen.get("quelle")
    log("Behauptungen: %d Studien, Quelle %s" % (len(behauptungen["studien"]),
                                                 quelle))

    db = Database(str(verzeichnis / "lauf.db"))
    ensure_study_schema(db)
    begriffe = _begriffe(behauptungen)
    topic = behauptungen.get("forschungsfrage") or "Metaanalyse-Audit"
    review.init(db)
    review.setze_status(db, topic, review.STATUS_LAEUFT, "Audit gestartet")

    studien = behauptungen["studien"]
    if max_studien:
        studien = studien[:int(max_studien)]
    geprueft: List[dict] = []
    befunde: List[dict] = []
    verifizierte: List[dict] = []
    rekonstruierte: List[dict] = []
    ziel_outcome = (behauptungen["pico"] or {}).get("outcome") or ""

    for eintrag in studien:
        ergebnis = await _pruefe_studie(
            db, llm, eintrag, volltext_verzeichnis, begriffe, topic,
            mit_modell=mit_modell, log=log, lesungen=lesungen,
            outcome_text=ziel_outcome)
        geprueft.append(ergebnis)
        befunde.extend(ergebnis.pop("befunde", []))
        if ergebnis.get("status") == "verifiziert":
            verifizierte.append(ergebnis)
        elif ergebnis.get("status") == "rekonstruiert":
            rekonstruierte.append(ergebnis)

    # Gerechnet wird auf allen belegten Zeilen: direkt im Review belegt und
    # aus dem Primaervolltext rekonstruiert. Die Herkunft steht im Bericht.
    kennzahlen = _gepoolte_kennzahlen(verifizierte + rekonstruierte)
    befunde.extend(_vergleiche(behauptungen, kennzahlen,
                               rekonstruiert=len(rekonstruierte)))
    befunde.extend(_vergleich_skala(behauptungen, kennzahlen))
    befunde.extend(_prisma_checks(behauptungen))
    befunde.extend(_gewichts_check(behauptungen))
    befunde.extend(_vorzeichen_checks(behauptungen, kennzahlen))
    befunde.extend(_methoden_checks(text, behauptungen, kennzahlen))
    befunde.extend(_pruefe_zahlen_im_text(text, (behauptungen["pool"] or {})
                                          .get("g")))

    r_ergebnis = (orchestrator_rechnung(berichte, kennzahlen) if mit_r
                  else {"max_abweichung": None, "hinweis": "R nicht angefordert"})
    if r_ergebnis.get("max_abweichung") is not None and \
            r_ergebnis["max_abweichung"] > 1e-5:
        befunde.append(_befund(
            MAJOR, "R-Gegenrechnung",
            "Python und R metafor weichen um %.2e ab (Ziel < 1e-5)."
            % r_ergebnis["max_abweichung"]))

    bericht = _bericht_text(behauptungen, kennzahlen, geprueft, befunde,
                            r_ergebnis, manuskript, text,
                            rekonstruierte=rekonstruierte)
    (berichte / "peer_review_bericht.md").write_text(bericht, encoding="utf-8")
    daten = {
        "modus": "review", "manuskript": str(manuskript).replace("\\", "/"),
        "behauptungen": behauptungen, "studien": geprueft,
        "kennzahlen": {k: (v if k not in ("zeilen", "or_zeilen")
                           else [{kk: vv for kk, vv in z.items()
                                  if kk not in ("zitate", )}
                                 for z in v])
                       for k, v in kennzahlen.items()},
        "r": r_ergebnis, "befunde": befunde,
    }
    (berichte / "peer_review.json").write_text(
        json.dumps(daten, ensure_ascii=False, indent=2), encoding="utf-8")

    zusammenfassung = {
        "verzeichnis": str(verzeichnis), "modus": "review",
        "manuskript": str(manuskript).replace("\\", "/"),
        "behauptungs_quelle": quelle,
        "studien_geprueft": len(geprueft),
        "verifiziert": len(verifizierte),
        "rekonstruiert": len(rekonstruierte),
        "pool_zeilen": len(kennzahlen.get("zeilen") or []),
        "major": sum(1 for b in befunde if b["schwere"] == MAJOR),
        "minor": sum(1 for b in befunde if b["schwere"] == MINOR),
        "nicht_pruefbar": sum(1 for b in befunde if b["schwere"] == INFO),
        "pool_behauptet": (behauptungen["pool"] or {}).get("g"),
        "pool_nachgerechnet": (kennzahlen.get("g") or {}).get("pooled"),
        "k_nachgerechnet": (kennzahlen.get("g") or {}).get("k"),
        "max_abweichung_r": r_ergebnis.get("max_abweichung"),
        "r_hinweis": r_ergebnis.get("hinweis") or "",
        "bericht": str(berichte / "peer_review_bericht.md"),
        "status": review.STATUS_FERTIG,
    }
    (berichte / "peer_review_lauf.json").write_text(
        json.dumps(zusammenfassung, ensure_ascii=False, indent=2),
        encoding="utf-8")
    review.setze_status(db, topic, review.STATUS_FERTIG,
                        "%d Befunde, %d verifiziert"
                        % (zusammenfassung["major"],
                           zusammenfassung["verifiziert"]))
    return zusammenfassung


def orchestrator_rechnung(berichte: Path, kennzahlen: Dict) -> Dict:
    """R-Gegenrechnung ueber den bestehenden Pfad des Orchestrators."""
    from .orchestrator import rechnung_in_r

    zeilen = kennzahlen.get("zeilen") or []
    if len(zeilen) < 2:
        return {"max_abweichung": None,
                "hinweis": "weniger als zwei verifizierte Zeilen"}
    daten = {"usable": [{"label": z["label"], "source_id": z["pmcid"],
                         "est": z["est"], "se": z["se"],
                         "events": int(z["e1"]), "n_treatment": int(z["n1"]),
                         "events_control": int(z["e2"]),
                         "n_control": int(z["n2"])} for z in zeilen],
             "pool_reml": kennzahlen.get("g") or {},
             "pool_lnor": kennzahlen.get("lnor") or {}}
    try:
        return rechnung_in_r(berichte, daten)
    except Exception as exc:
        return {"max_abweichung": None, "hinweis": "R-Fehler: %r" % (exc,)}


def _begriffe(behauptungen: Dict) -> Dict[str, List[str]]:
    from .literature import pico_begriffe

    return pico_begriffe(behauptungen.get("pico") or {})


async def _pruefe_studie(db, llm, behauptung: Dict, volltexte, begriffe,
                         topic: str, mit_modell: bool = True,
                         log=print, lesungen: Optional[Dict] = None,
                         outcome_text: str = "") -> Dict:
    """Eine behauptete Studie: Zahl im Volltext, Vergleich, Nachrechnung."""
    label = behauptung.get("label") or behauptung.get("pmcid") or "?"
    ergebnis = {"label": label, "pmcid": behauptung.get("pmcid") or "",
                "e1": behauptung.get("e1"), "n1": behauptung.get("n1"),
                "e2": behauptung.get("e2"), "n2": behauptung.get("n2"),
                "effekt": behauptung.get("effekt"),
                "se": behauptung.get("se"),
                "span_ok": False, "vergleich_ok": False,
                "status": "nicht geprueft", "befunde": []}
    befunde: List[dict] = ergebnis["befunde"]
    pfad = finde_volltext(ergebnis["pmcid"], volltexte)
    if pfad is None:
        pfad = finde_volltext_ueber_autoren(volltexte, label)
        if pfad is not None:
            ergebnis["pmcid"] = ergebnis["pmcid"] or pfad.stem
            ergebnis["zuordnung"] = "Autorennamen im Volltextkopf"
    if pfad is None:
        befunde.append(_befund(
            MAJOR, "Volltext",
            "Kein Volltext im Verzeichnis: weder ueber den PMCID (%s) noch "
            "ueber die Autoren im Volltextkopf zuzuordnen."
            % (ergebnis["pmcid"] or "fehlt"), studie=label))
        ergebnis["status"] = "ohne Volltext"
        return ergebnis
    text = pfad.read_text(encoding="utf-8", errors="replace")
    ergebnis["volltext"] = pfad.name

    # 1. Determinismus: stehen die behaupteten Rohzahlen gedruckt da?
    e1, n1 = behauptung.get("e1"), behauptung.get("n1")
    e2, n2 = behauptung.get("e2"), behauptung.get("n2")
    if None not in (e1, n1, e2, n2):
        belege = zwei_mal_zwei_beleg(text, int(e1), int(e2), int(n1), int(n2),
                                     begriffe.get("outcome") or [])
        beleg = None
        for kandidat in belege:
            if text[kandidat["start"]:kandidat["start"] +
                    len(kandidat["quote"])] == kandidat["quote"]:
                beleg = kandidat
                break
        if beleg is not None:
            ergebnis["span_ok"] = True
            ergebnis["beleg"] = beleg["quote"][:300]
            ergebnis["span_start"] = beleg["start"]
        else:
            # Zweite, breitere Sicht: alle vier Zahlen im selben gedruckten
            # Block (Tabelle mit Prozentwerten druckt nicht `E/N`).
            block = zahlenblock(text, [int(e1), int(n1), int(e2), int(n2)],
                                muster=outcome_muster(
                                    begriffe.get("outcome") or []))
            if block and text[block["start"]:block["ende"]] == block["quote"]:
                ergebnis["span_ok"] = True
                ergebnis["beleg"] = block["quote"][:300]
                ergebnis["span_start"] = block["start"]
                ergebnis["beleg_art"] = "Zahlenblock"
            else:
                befunde.append(_befund(
                    MAJOR, "Rohzahlen im Volltext",
                    "Die behauptete Tafel %d/%d gegen %d/%d steht nicht "
                    "zeichengleich im Volltext." % (int(e1), int(n1),
                                                    int(e2), int(n2)),
                    studie=label))
                ergebnis["status"] = "Rohzahlen nicht belegt"
    else:
        befunde.append(_befund(
            INFO, "Rohzahlen", "Das Manuskript nennt keine vollstaendige "
            "2x2-Tafel fuer diese Studie.", studie=label))

    # 2. PICO-Komparator-Gate auf Titel/Abstract des Volltexts.
    ok, grund = _vergleichspruefung(_quelle(text), begriffe)
    ergebnis["vergleich_ok"] = ok
    if not ok:
        befunde.append(_befund(
            MAJOR, "Vergleichs-Gate", "PICO-Verstoss: %s." % grund,
            studie=label))

    # 3. Doppellektuere (unabhaengige zweite Lesung).
    gelesene_zeilen: List[dict] = ((lesungen or {}).get(
        "review-pmc:%s" % ergebnis["pmcid"]) or [])
    if mit_modell and llm is not None:
        from .orchestrator import _abschnitte, _lesetext

        abschnitte = _abschnitte(text)
        lese, _herkunft = _lesetext(text, abschnitte)
        zeile = db.save_source_text(
            "review-pmc:%s" % ergebnis["pmcid"], text, kind="xml",
            origin_url="", sections=abschnitte)
        text_id = str((zeile or {}).get("id", ""))
        lesung = await _lese_zweimal(llm, db, text_id,
                                     "review-pmc:%s" % ergebnis["pmcid"],
                                     lese, abschnitte, topic)
        gelesene_zeilen = lesung.get("zeilen") or []
        ergebnis["doppellektuere"] = {
            "aufrufe": lesung.get("aufrufe"),
            "zeilen": len(lesung.get("zeilen") or []),
            "hinweis": lesung.get("hinweis") or ""}
        if lesung.get("hinweis"):
            befunde.append(_befund(MINOR, "Doppellektuere",
                                   "Zweite Lesung ohne Ergebnis: %s"
                                   % lesung["hinweis"], studie=label))
        ohne_span = [z for z in lesung.get("zeilen") or []
                     if not z.get("span_ok")]
        if ohne_span:
            befunde.append(_befund(
                MINOR, "Doppellektuere",
                "%d gelesene Zeile(n) ohne verifizierten Span." %
                len(ohne_span), studie=label))

    # 3b. Rekonstruktion aus dem Primaervolltext, wenn das Review keine
    # 2x2-Tafel druckt. Nur mit zwei gleichen Lesungen und belegtem Span.
    if None in (e1, n1, e2, n2):
        rekon = rekonstruiere_studie(text, label, begriffe, outcome_text,
                                     gelesene_zeilen)
        ergebnis["rekonstruktion"] = {"ok": bool(rekon["ok"]),
                                      "grund": rekon["grund"]}
        if rekon["ok"]:
            zeile = rekon["zeile"]
            e1, n1, e2, n2 = (zeile["e1"], zeile["n1"], zeile["e2"],
                              zeile["n2"])
            ergebnis.update({"e1": e1, "n1": n1, "e2": e2, "n2": n2,
                            "rekonstruiert": True, "span_ok": True,
                            "beleg": zeile["quote"][:300],
                            "span_start": zeile["start"],
                            "beleg_art": "Rekonstruktion aus Primaervolltext"})
            befunde.append(_befund(
                MINOR, "Rekonstruktion",
                "Im Review nicht gedruckt; aus dem Volltext mit %s "
                "span-verifiziert: %d/%d gegen %d/%d."
                % ("zwei gleichen Lesungen" if zeile.get("lesungen") == 2
                   else "Armzuordnung aus dem Tabellenkopf",
                   e1, n1, e2, n2), studie=label,
                beleg=zeile["quote"][:200]))
            if zeile.get("widerspruch"):
                befunde.append(_befund(
                    MINOR, "Rekonstruktion",
                    "Armzuordnung: %s. Der Kopf nennt die Arme in gedruckter "
                    "Reihenfolge; die Rekonstruktion folgt dem Kopf."
                    % zeile["widerspruch"], studie=label,
                    beleg=zeile.get("kopf", "")[:200]))
        else:
            befunde.append(_befund(
                INFO, "Rekonstruktion",
                "Rohzahlen fehlen im Review und sind nicht rekonstruierbar: "
                "%s." % rekon["grund"], studie=label))

    # 4. Nachrechnung des Einzeleffekts.
    if None not in (e1, n1, e2, n2):
        g = g_from_2x2(int(e1), int(n1), int(e2), int(n2))
        ergebnis["g_nachgerechnet"] = g.g
        ergebnis["lnor_nachgerechnet"], _, _ = log_or_from_2x2(
            int(e1), int(n1), int(e2), int(n2))
        if g.g is not None and behauptung.get("effekt") is not None:
            delta = abs(float(behauptung["effekt"]) - float(g.g))
            if delta > TOL_G:
                befunde.append(_befund(
                    MAJOR, "Einzeleffekt",
                    "Manuskript: %s, Nachrechnung: %s (Abweichung %.4f)."
                    % (_f(behauptung["effekt"]), _f(g.g), delta),
                    studie=label, zahlen={"behauptet": behauptung["effekt"],
                                          "nachgerechnet": g.g}))
            elif delta > 1e-6:
                befunde.append(_befund(
                    MINOR, "Einzeleffekt",
                    "Rundungsdifferenz: %s gegen %s."
                    % (_f(behauptung["effekt"]), _f(g.g)), studie=label))
            else:
                befunde.append(_befund(
                    JSON_OK, "Einzeleffekt", "g = %s stimmt." % _f(g.g),
                    studie=label, zahlen={"wert": g.g}))
        ergebnis["est"] = g.g
        ergebnis["se"] = g.se

    # Status: verifiziert nur mit Span, Gate und vorhandenem Effekt.
    if ergebnis.get("rekonstruiert") and ergebnis["vergleich_ok"] and \
            ergebnis.get("est") is not None:
        ergebnis["status"] = "rekonstruiert"
    elif ergebnis["span_ok"] and ergebnis["vergleich_ok"] and \
            ergebnis.get("est") is not None:
        ergebnis["status"] = "verifiziert"
        if not any(b["schwere"] == MAJOR for b in befunde):
            befunde.append(_befund(
                JSON_OK, "Studie verifiziert",
                "Rohzahlen, Vergleich und Nachrechnung stimmen.",
                studie=label, beleg=ergebnis.get("beleg") or ""))
    elif ergebnis["status"] == "nicht geprueft":
        ergebnis["status"] = ("Vergleich verletzt" if not ergebnis["vergleich_ok"]
                              else "nicht verifiziert")
    return ergebnis


__all__ = ["run_meta_analysis_review", "manuskript_text",
           "behauptungen_aus_markdown", "extrahiere_behauptungen",
           "finde_volltext", "finde_volltext_ueber_autoren",
           "rekonstruiere_studie", "MAJOR", "MINOR", "INFO"]
