"""Literaturbeschaffung fuer einen autonomen Metaanalyse-Lauf (10.12.2026).

Drei Aufgaben, alle themenunabhaengig:

* **Suchstring**: genau ein Modellaufruf. Das Modell formuliert die
  Europe-PMC-Abfrage aus Forschungsfrage und PICO. Faellt der Aufruf aus oder
  liefert er keine brauchbare Abfrage, wird die Abfrage deterministisch aus den
  PICO-Woertern gebaut (`fallback_query`) - nie aus den spaeteren Zahlen.
* **Suche**: Europe PMC REST, Open Access mit Volltext, erste Ergebnisseite.
* **Volltext**: XML holen, lokal als Text ablegen (gecacht, kein zweiter Abruf).

Die Titel-/Abstract-Vorpruefung ist ebenfalls deterministisch: sie prueft nur,
ob ein Interventions- und ein Outcome-Wort aus der PICO im Titel oder Abstract
stehen. Kein Themenwort ist in diesem Modul hartcodiert.
"""

from __future__ import annotations

import asyncio
import gzip
import json
import logging
import random
import re
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .reading import outcome_muster

logger = logging.getLogger(__name__)

EPMC_REST = "https://www.ebi.ac.uk/europepmc/webservices/rest"
USER_AGENT = "meta-harness/1.0 (autonome-metaanalyse)"

# Europe PMC antwortet traege und zeitweise gar nicht. Drei Grenzen gelten:
# je Lesevorgang 15 s, je Anfrage hart 60 s (auch gegen langsames Troepfeln) und
# hoechstens 5 Versuche mit wachsendem Abstand. Vier Volltexte laufen parallel.
SOCKET_SEKUNDEN = 15.0
GESAMT_SEKUNDEN = 60.0
MAX_VERSUCHE = 5
BACKOFF_SEKUNDEN = (2.0, 5.0, 12.0, 25.0)
PARALLEL = 4
# Nachlauf fuer gescheiterte Volltexte: nach einer Pause einzeln und mit
# laengeren Zeitlimits. Europe PMC faellt teils laenger aus, als die fuenf
# schnellen Versuche von `abrufen` abdecken (Lauf 20261215_103159: 45
# Volltexte mit Timeout/502).
NACHLAUF_PAUSE = 30.0
NACHLAUF_SOCKET = 30.0
NACHLAUF_GESAMT = 120.0
WIEDERHOLBAR = frozenset({429, 500, 502, 503, 504})

# Woerter, die in einer Suchabfrage nichts unterscheiden.
STOPPWOERTER = frozenset("""
a an and are as at be by for from in into is it of on or the to versus vs with
without under over after before during between among their this that these
those patients patient people participants adults children effect effects
efficacy efficiency effectiveness impact influence role reduction reducing
rate rates risk
""".split())

# Titel, die keine Ergebnisse drucken (Protokoll, Studiendesign).
_PROTOKOLL = re.compile(r"\bprotocol\b|study design|rationale and design|"
                        r"\bdesign of\b|\bstudy protocol\b", re.I)


def _retry_after(antwort) -> Optional[float]:
    """Sekunden aus dem `Retry-After`-Kopf (Zahl oder Datum), sonst None."""
    kopf = ""
    try:
        kopf = str(antwort.headers.get("Retry-After") or "").strip()
    except Exception:
        return None
    if not kopf:
        return None
    try:
        return max(0.0, float(kopf))
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(kopf).timestamp() - time.time())
    except Exception:
        return None


def _wartezeit(versuch: int, antwort=None) -> float:
    """Wartezeit vor dem naechsten Versuch: Backoff plus Streuung."""
    stelle = min(max(1, int(versuch)), len(BACKOFF_SEKUNDEN)) - 1
    basis = max(0.0, float(BACKOFF_SEKUNDEN[stelle]))
    gewuenscht = _retry_after(antwort) if antwort is not None else None
    if gewuenscht is not None:
        return max(basis, min(gewuenscht, 120.0))
    return basis + random.uniform(0.0, basis * 0.25)


# Zweite Quelle fuer denselben Artikel (PubMed Central bei NCBI). Anlass: Lauf
# 20261219_220240, Europe PMC antwortete auf Volltexte mit 503; NCBI lieferte
# 51 fehlende Artikel in 29 s. Vergleich an 8 Artikeln: keine Dezimalzahl aus
# Text oder Tabellen fehlt; Metadaten und vereinzelt Tabellen stehen woanders.
NCBI_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
NCBI_ABSTAND = 0.4                 # NCBI erlaubt ohne Schluessel 3 Abrufe je Sekunde
ERSTVERSUCH_SEKUNDEN = 20.0        # so lange darf Europe PMC brauchen, bevor NCBI einspringt
_NCBI_TAKT = threading.Lock()
_ncbi_zuletzt = 0.0

# Messwerte der letzten Abrufe bei Europe PMC fuer den Waechter: (Ende, Dauer, Bytes, Erfolg).
_NETZ: "deque" = deque(maxlen=500)


def _merke_abruf(url: str, start: float, menge: int, erfolg: bool) -> None:
    if not url.startswith(NCBI_EFETCH):
        _NETZ.append((time.time(), time.monotonic() - start, menge, erfolg))


def netz_lage(fenster: float = 300.0, jetzt: Optional[float] = None) -> Dict:
    """Abrufe, Fehlschlaege und mittleres Tempo je Abruf im Zeitfenster."""
    ab = (time.time() if jetzt is None else jetzt) - fenster
    letzte = [x for x in list(_NETZ) if x[0] >= ab]
    sekunden = sum(x[1] for x in letzte)
    return {"abrufe": len(letzte), "fehler": sum(1 for x in letzte if not x[3]),
            "kb_s": (sum(x[2] for x in letzte) / 1024 / sekunden) if sekunden else 0.0}


def abrufen(url: str, versuche: int = MAX_VERSUCHE,
            timeout: float = SOCKET_SEKUNDEN,
            gesamt_limit: float = GESAMT_SEKUNDEN) -> bytes:
    """HTTP-Abruf mit hartem Gesamtlimit und Wiederholung.

    Ein Zeitlimit nur je Lesevorgang reicht nicht: haelt der Server die
    Verbindung offen und schickt alle paar Sekunden ein Byte, laeuft jeder
    einzelne Lesevorgang durch und der Abruf haengt endlos (Lauf
    20261214_114809: 26 Minuten fuer eine 120-KB-Datei). Deshalb misst der
    Leseschleife die Uhrzeit seit dem Start und bricht nach `gesamt_limit` ab.
    Bei 429/5xx wird mit wachsendem Abstand erneut versucht.
    """
    letzter: Optional[BaseException] = None
    for i in range(max(1, int(versuche))):
        start = time.monotonic()
        antwort = None
        teile: List[bytes] = []
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
            with urllib.request.urlopen(req, timeout=timeout) as antwort:
                # `read1` liefert, was da ist, statt auf die volle Menge zu
                # warten; nur so greift die Uhr auch bei langsamen Troepfeln.
                lesen = getattr(antwort, "read1", antwort.read)
                while True:
                    vergangen = time.monotonic() - start
                    if vergangen > gesamt_limit:
                        raise TimeoutError(
                            "Gesamtlimit %.0f s ueberschritten (%.0f s)"
                            % (gesamt_limit, vergangen))
                    stueck = lesen(65536)
                    if not stueck:
                        break
                    teile.append(stueck)
                _merke_abruf(url, start, sum(map(len, teile)), True)
                roh = b"".join(teile)
                return gzip.decompress(roh) if roh[:2] == b"\x1f\x8b" else roh
        except urllib.error.HTTPError as exc:
            _merke_abruf(url, start, 0, False)
            letzter = exc
            if exc.code not in WIEDERHOLBAR or i + 1 >= versuche:
                break
            time.sleep(_wartezeit(i + 1, exc))
        except Exception as exc:  # Zeitueberschreitung, Netzfehler
            _merke_abruf(url, start, sum(map(len, teile)), False)
            letzter = exc
            if i + 1 >= versuche:
                break
            time.sleep(_wartezeit(i + 1, antwort))
    raise RuntimeError("Abruf fehlgeschlagen: %s (%r)" % (url, letzter))


def _begriffe_aus(text: str) -> List[str]:
    """Woerter eines PICO-Feldes, die in einer Abfrage etwas unterscheiden.

    Abkuerzungen in Grossbuchstaben (2-5 Zeichen: `IQ`, `GPA`, `ADHD`)
    bleiben in jedem Feld. Sie sind oft das einzige Wort, das die Frage
    traegt: aus `early childhood IQ` blieben sonst nur `early` und
    `childhood`, und das Interventionstor pruefte nicht mehr auf IQ
    (Diagnose analysis/iq_schule_extraktion_20261214).
    """
    woerter: List[str] = []
    for roh in re.split(r"[,;/]| or | and ", str(text or ""), flags=re.I):
        for wort in re.findall(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß\-]*",
                               roh or ""):
            abkuerzung = wort.isupper() and 2 <= len(wort) <= 5
            if wort.lower() in STOPPWOERTER:
                continue
            if len(wort) < 4 and not abkuerzung:
                continue
            if wort not in woerter:
                woerter.append(wort)
    return woerter


def pico_begriffe(pico: Optional[Dict[str, str]]) -> Dict[str, List[str]]:
    """Die Woerter je PICO-Feld, die die Vorpruefung und die 2x2-Suche nutzen.

    `outcome` ist die wichtigste Gruppe: sie entscheidet, welche gedruckte
    Zeile als Outcome-Zeile gilt. Sie bleibt deshalb vollstaendig (auch kurze
    Abkuerzungen wie `AAD`, `TXA`).
    """
    felder = ("population", "intervention", "comparison", "outcome")
    aus: Dict[str, List[str]] = {}
    for feld in felder:
        aus[feld] = _begriffe_aus((pico or {}).get(feld) or "")
    # Das Outcome behaelt zusaetzlich die kurzen Abkuerzungen (Grossbuchstaben).
    kurz = [w for w in re.findall(r"\b[A-Z]{2,5}\b",
                                  str((pico or {}).get("outcome") or ""))]
    for wort in kurz:
        if wort not in aus["outcome"]:
            aus["outcome"].append(wort)
    return aus


def pico_phrasen(pico: Optional[Dict[str, str]]) -> Dict[str, List[str]]:
    """Begriffe je PICO-Feld als ganze Phrasen, fuer die Suchabfrage.

    Anders als `pico_begriffe` zerlegt diese Sicht die Eingabe nicht in
    Einzelwoerter: `early childhood IQ` bleibt eine Phrase. Einzelwoerter wie
    `early` oder `achievement` treffen fast jede randomisierte Studie (Lauf
    20261213_174346: 285 Treffer, ueberwiegend fachfremd).
    """
    felder = ("population", "intervention", "comparison", "outcome")
    aus: Dict[str, List[str]] = {}
    for feld in felder:
        roh = str((pico or {}).get(feld) or "")
        werte: List[str] = []
        for teil in re.split(r"[,;]", roh):
            sauber = re.sub(r"\s+", " ", teil).strip(" .")
            if len(sauber) < 4 or sauber.lower() in STOPPWOERTER:
                continue
            if sauber not in werte:
                werte.append(sauber)
        aus[feld] = werte
    return aus


# ------------------------------------------------ Englische PICO-Begriffe
# Der Lauf sucht auf Englisch, aber die Zielzeilen wurden nur mit den
# deutschen PICO-Woertern geprueft: Lauf 20261213_190602 las 188 Werte und
# warf jede Zeile still weg, weil `Schulleistung` nicht in
# `academic achievement` steht. Die Uebersetzung laeuft einmal je Lauf;
# danach gilt der Cache. Faellt der Modellaufruf aus, traegt die Wortliste
# unten, was sie kennt - ohne Modell ist die Pruefung zweisprachig, aber
# nicht vollstaendig.
UEBERSETZUNG_CACHE = "pico_englisch.json"
PICO_FELDER = ("population", "intervention", "comparison", "outcome")

ENGLISCH_OHNE_MODELL: Dict[str, List[str]] = {
    "schulleistung": ["academic achievement", "school achievement",
                      "academic performance", "school performance"],
    "schulnoten": ["school grades", "grade point average", "GPA"],
    "schulabschluss": ["educational attainment", "school completion",
                       "high school graduation"],
    "fruehkindlicher": ["early childhood"],
    "frühkindlicher": ["early childhood"],
    "kindheit": ["childhood"],
    "kognitive": ["cognitive"],
    "faehigkeiten": ["abilities"],
    "fähigkeiten": ["abilities"],
    "intelligenz": ["intelligence", "cognitive ability"],
    "gedaechtnis": ["memory"],
    "gedächtnis": ["memory"],
    "aufmerksamkeit": ["attention"],
    "depression": ["depression"],
    "angst": ["anxiety"],
    "schmerz": ["pain"],
    "uebelkeit": ["nausea"],
    "überlebensrate": ["survival"],
    "mortalitaet": ["mortality"],
    "mortalität": ["mortality"],
}


def _englisches_objekt(text: str) -> Dict[str, List[str]]:
    """Erstes JSON-Objekt der Modellantwort als Feld -> Woerter."""
    roh = str(text or "")
    start = roh.find("{")
    while start >= 0:
        tiefe = 0
        for i in range(start, len(roh)):
            if roh[i] == "{":
                tiefe += 1
            elif roh[i] == "}":
                tiefe -= 1
                if tiefe == 0:
                    try:
                        daten = json.loads(roh[start:i + 1])
                    except ValueError:
                        break
                    if not isinstance(daten, dict):
                        return {}
                    aus: Dict[str, List[str]] = {}
                    for feld in PICO_FELDER:
                        wert = daten.get(feld)
                        if isinstance(wert, str):
                            wert = [wert]
                        woerter = [str(w).strip() for w in wert or []
                                   if str(w).strip()]
                        if woerter:
                            aus[feld] = woerter
                    return aus
        start = roh.find("{", start + 1)
    return {}


# Woerter, die eine deutsche Formulierung verraten. Ein Suchlauf uebergibt die
# PICO schon englisch (`_strategie_fuer_lauf`); dann waere jede Uebersetzung
# ein bezahlter Aufruf ohne Wirkung.
DEUTSCHE_WOERTER = frozenset("""
der die das den dem des und oder mit ohne bei fuer für vom von zum zur
im in am an auf aus ist sind nicht keine kein hoher hohe hohes
kind kinder jugendliche schueler schüler schule schulleistung schulnoten
schulabschluss fruehkindlicher frühkindlicher kognitive faehigkeiten
fähigkeiten starke staerker stärker niedriger geringer patienten
behandlung therapie wirksamkeit""".split())


def sieht_deutsch_aus(text: str) -> bool:
    """Deutsche Formulierung? Umlaute oder ein deutsches Funktionswort."""
    roh = str(text or "").lower()
    if re.search(r"[äöüß]", roh):
        return True
    return any(wort in DEUTSCHE_WOERTER
               for wort in re.findall(r"[a-zäöüß]+", roh))


def _liste_englisch(begriffe: Sequence[str]) -> List[str]:
    """Englische Fassungen aus der Wortliste; unbekannte Woerter bleiben weg."""
    aus: List[str] = []
    for wort in begriffe or ():
        for englisch in ENGLISCH_OHNE_MODELL.get(str(wort).lower().strip("."),
                                                []):
            if englisch not in aus:
                aus.append(englisch)
    return aus


def lese_uebersetzung(pfad: Optional[Path], pico: Optional[Dict[str, str]]) -> Dict:
    """Cache lesen - nur fuer dieselbe PICO; sonst leer."""
    if not pfad:
        return {}
    try:
        daten = json.loads(Path(pfad).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(daten, dict):
        return {}
    if daten.get("pico") != {str(k): str(v) for k, v in (pico or {}).items()}:
        return {}
    felder = daten.get("felder")
    return {"felder": felder, "quelle": daten.get("quelle") or "cache",
            "hinweis": ""} if isinstance(felder, dict) else {}


def schreibe_uebersetzung(pfad: Optional[Path], pico: Optional[Dict[str, str]],
                          felder: Dict[str, List[str]], quelle: str) -> None:
    if not pfad:
        return
    try:
        Path(pfad).write_text(json.dumps({
            "pico": {str(k): str(v) for k, v in (pico or {}).items()},
            "felder": felder, "quelle": quelle}, ensure_ascii=False, indent=1),
            encoding="utf-8")
    except OSError as exc:
        logger.warning("Uebersetzung nicht gespeichert (%r)", exc)


async def englische_felder(pico: Optional[Dict[str, str]], llm=None,
                           cache_pfad=None) -> Dict:
    """Englische Fassung der PICO-Woerter: Cache, ein Modellaufruf, Wortliste.

    Rueckgabe: `felder` (Feld -> Woerter), `quelle` (`cache`, `modell`,
    `liste`, `kein-modell`) und ein `hinweis` fuer den Bericht. Der Aufruf
    kostet hoechstens einen Modellaufruf je Lauf; Fehler brechen nicht ab.
    """
    deutsch = pico_begriffe(pico)
    ersatz: Dict[str, List[str]] = {}
    for feld in PICO_FELDER:
        woerter = _liste_englisch(deutsch.get(feld) or [])
        if woerter:
            ersatz[feld] = woerter
    if not any(sieht_deutsch_aus((pico or {}).get(feld)) for feld in PICO_FELDER):
        return {"felder": {feld: list(deutsch.get(feld) or [])
                           for feld in PICO_FELDER},
                "quelle": "pico-englisch",
                "hinweis": "die PICO ist schon englisch"}
    gespeichert = lese_uebersetzung(cache_pfad, pico)
    if gespeichert:
        return gespeichert
    if llm is None:
        return {"felder": ersatz, "quelle": "kein-modell",
                "hinweis": "ohne Modell nur die Woerterliste"}
    pico_text = "\n".join("%s: %s" % (k, (pico or {}).get(k) or "-")
                          for k in PICO_FELDER)
    messages = [
        {"role": "system", "content": (
            "You translate the four fields of a review question into the "
            "English terms that study abstracts and result tables use.\n"
            "Give one to four short terms per field, no explanation.\n"
            "Answer with JSON only: "
            '{"population": [...], "intervention": [...], '
            '"comparison": [...], "outcome": [...]}')},
        {"role": "user", "content": pico_text + "\n\nTranslate."},
    ]
    quelle, felder = "liste", dict(ersatz)
    try:
        roh = await _chat_mit_wiederholung(llm, messages, temperature=0.1,
                                           max_tokens=300)
        aus_modell = _englisches_objekt(roh)
        if aus_modell:
            quelle = "modell"
            for feld, woerter in aus_modell.items():
                zusammen = list(felder.get(feld) or [])
                for wort in woerter:
                    if wort not in zusammen:
                        zusammen.append(wort)
                felder[feld] = zusammen
    except Exception as exc:
        logger.warning("Uebersetzung fehlgeschlagen (%r): Woerterliste", exc)
        return {"felder": ersatz, "quelle": "liste",
                "hinweis": "Modellaufruf fehlgeschlagen (%r)" % (exc,)}
    schreibe_uebersetzung(cache_pfad, pico, felder, quelle)
    return {"felder": felder, "quelle": quelle, "hinweis": ""}


def muster_englisch(begriffe: Sequence[str]) -> Optional[re.Pattern]:
    """Regex aus ganzen englischen Begriffen - ein Einzelwort trifft zu breit.

    `outcome_muster` zerlegt jeden Begriff in Woerter; fuer Englisch waere das
    `school` aus `school achievement` und traefe jeden Schulsatz. Hier zaehlt
    die ganze Phrase.
    """
    teile: List[str] = []
    for begriff in begriffe or ():
        woerter = [w for w in re.split(r"\W+", str(begriff or "")) if len(w) >= 2]
        if not woerter:
            continue
        # Abkuerzungen wie `GPA` oder `IQ` zaehlen ganz: `\bGPA\b`.
        kurz = len(woerter) == 1 and woerter[0].isupper() and len(woerter[0]) <= 5
        if not kurz and len(" ".join(woerter)) < 4:
            continue
        teile.append(r"\b" + r"\s+".join(re.escape(w) for w in woerter) + r"\b")
    if not teile:
        return None
    return re.compile("|".join(dict.fromkeys(teile)), re.I)


# ------------------------------------------------------- Outcome-Familien
# Studien benennen ihre Endpunkte nach dem Messinstrument, nicht nach dem
# Oberbegriff der Frage: die Frage sagt `academic achievement`, die Zeile
# heisst `Follow-up WIAT Math` oder `Key Stage 3 points`. Das Outcome-Tor
# suchte nur den Wortlaut der Frage und warf Lauf 20261213_203943 deshalb 86
# von 98 gelesenen Zeilen weg. Jede Familie oeffnet sich nur, wenn ihr
# Ausloeser in den Outcome-Begriffen der Frage steht - keine feste Liste fuer
# eine einzelne Frage.
OUTCOME_FAMILIEN: Dict[str, Dict[str, tuple]] = {
    "bildung": {
        "ausloeser": ("achievement", "attainment", "academic", "school",
                       "education", "grade", "schul", "bildung", "leistung",
                       "noten", "abschluss"),
        "begriffe": ("WIAT", "Key Stage", "GPA", "grade", "grades",
                     "grade point average", "math", "mathematics", "maths",
                     "reading", "spelling", "comprehension", "literacy",
                     "numeracy", "test score", "test scores", "exam",
                     "examination", "standard score", "percentile",
                     "curriculum", "school subject", "attainment"),
    },
    "kognition": {
        "ausloeser": ("cognition", "cognitive", "memory", "attention",
                       "intelligence", "iq", "kognition", "gedaechtnis",
                       "intelligenz", "aufmerksamkeit"),
        "begriffe": ("MMSE", "MoCA", "IQ", "verbal IQ", "performance IQ",
                     "cognitive score", "cognitive test", "memory test",
                     "attention test", "intelligence quotient"),
    },
    "psychiatrie": {
        "ausloeser": ("depression", "anxiety", "delir", "psychosis",
                       "depress", "angst", "delirium"),
        "begriffe": ("HAM-D", "HAMD", "MADRS", "PHQ-9", "PHQ", "GAD-7",
                     "GAD", "BDI", "CAM", "CAM-ICU", "ICDSC",
                     "response", "remission", "relapse", "Ansprechen"),
    },
    "schmerz": {
        "ausloeser": ("pain", "schmerz", "analges"),
        "begriffe": ("VAS", "NRS", "pain score", "pain intensity",
                     "analgesic consumption", "morphine equivalent"),
    },
    "uebelkeit": {
        "ausloeser": ("nausea", "vomiting", "ponv", "uebelkeit", "erbrechen"),
        "begriffe": ("PONV", "nausea", "vomiting", "emesis", "retching"),
    },
    "infektion": {
        "ausloeser": ("infection", "sepsis", "pneumonia", "wound",
                       "infektion"),
        "begriffe": ("SSI", "surgical site infection", "pneumonia",
                     "sepsis", "bacteraemia", "bloodstream infection"),
    },
}


def _enthaelt(text: str, wort: str) -> bool:
    """Steht das Wort als Wortanfang im Text? `iq` trifft nicht `equity`."""
    return re.search(r"(?<![a-z])" + re.escape(wort), text) is not None


def outcome_synonyme(outcome_begriffe: Sequence[str]) -> List[str]:
    """Messbegriffe, die zu den Outcome-Oberbegriffen der Frage gehoeren.

    Rueckgabe sind zusaetzliche Begriffe fuer das Outcome-Tor. Ohne Ausloeser
    bleibt die Liste leer: eine Frage nach Mortalitaet oeffnet nicht die
    Bildungsfamilie.
    """
    text = " ".join(str(b) for b in outcome_begriffe or ()).lower()
    if not text.strip():
        return []
    aus: List[str] = []
    for familie in OUTCOME_FAMILIEN.values():
        if not any(_enthaelt(text, a) for a in familie["ausloeser"]):
            continue
        for begriff in familie["begriffe"]:
            if begriff.lower() not in [b.lower() for b in aus]:
                aus.append(begriff)
    return aus


async def zweisprachige_begriffe(pico: Optional[Dict[str, str]], llm=None,
                                 cache_pfad=None) -> Dict[str, List[str]]:
    """`pico_begriffe` plus `*_englisch` je Feld - Grundlage der Zeilenpruefung."""
    begriffe = pico_begriffe(pico)
    uebersetzt = await englische_felder(pico, llm, cache_pfad)
    for feld, woerter in (uebersetzt.get("felder") or {}).items():
        if woerter:
            begriffe["%s_englisch" % feld] = list(woerter)
    begriffe["uebersetzung"] = [uebersetzt.get("quelle") or "",
                                uebersetzt.get("hinweis") or ""]
    begriffe["outcome_synonyme"] = outcome_synonyme(
        list(begriffe.get("outcome") or [])
        + list(begriffe.get("outcome_englisch") or []))
    return begriffe


# Richtungs- und Vergleichswoerter beschreiben eine Gruppe, kein Konzept.
# In einer Suchphrase sind sie tot: die Phrase `high early childhood IQ` gibt
# es in Europe PMC nicht (0 Treffer, Diagnose 20261213).
RICHTUNGSWOERTER = frozenset("""
high higher highest low lower lowest increased increase decreased decrease
reduced reduce elevated stronger weaker
hoch hohe hoher hohes hoehere hoeher hoeheres hoechste hoechster
niedrig niedrige niedriger niedriges niedrigerer niedrigeren niederiger
stark starke starker starkes staerker staerkere staerkeres starken
gering geringe geringer geringes geringere geringeren
gestiegen gesunken gesteigert verringert vermindert erhoeht
höher höhere höheres höchste höchster
stärker stärkere stärkeres erhöht erhöhte
""".split())

# Standard-Vergleiche: sie gehoeren nicht in die Suchabfrage. Placebo steht
# in fast jeder randomisierten Studie und unterscheidet nichts;
# `niedrigere ...-Gruppe` ist die andere Haelfte derselben Intervention.
_STANDARD_VERGLEICH = re.compile(
    r"\b(placebo|control|controlled|sham|no treatment|usual care|"
    r"standard care|waiting list|kontrolle|kontrollgruppe|scheinbehandlung|"
    r"standardtherapie|uebliche versorgung|übliche versorgung|nichts|"
    r"niedrig|niedrige|niedriger|low)\b", re.I)

# Design-Erkennung: prognostische Fragen brauchen keinen RCT-Filter.
_RANDOMISIERT = re.compile(r"(randomis|randomi[sz]ed|\brct\b|randomly)", re.I)
_BEOBACHTUNG = re.compile(
    r"(beeinfluss|einfluss|zusammenhang|korrel|prädikt|praedikt|vorhersag|"
    r"prognos|association|predict|correlat|risikofaktor|risk factor|"
    r"frühkindlich|fruehkindlich|kindheit|childhood|schulabschluss|"
    r"schulleistung|schulnoten|educational attainment|"
    # "haengt ... zusammen" (Projekt schlafqualitaet, 15.12.2026)
    r"h(?:\u00e4|ae)ng\w*\b[^.?!]{0,200}?\bzusammen\b|zusammenh(?:\u00e4|ae)ng)",
    re.I)


def ohne_richtungswoerter(text: str) -> str:
    """Begriff ohne Richtungswoerter (`high early childhood IQ` -> `early childhood IQ`).

    Die Richtung ist eine Aussage ueber den Vergleich, kein Suchbegriff.
    """
    woerter = [w for w in re.sub(r"\s+", " ", str(text or "")).split()
               if w.strip("(),.;:\"'").lower() not in RICHTUNGSWOERTER]
    return " ".join(woerter).strip(" .,;")


def begriff_varianten(term: str, mit_locker: bool = True) -> List[str]:
    """Suchvarianten eines Begriffs: Phrase und lockere Einzelwoerter.

    Bis drei Woerter: die Phrase. Laengere Begriffe werden in ihre Kernwoerter
    zerlegt, mit UND verbunden. `mit_locker` haengt zusaetzlich die lockere
    Variante an (alle Kernwoerter per UND): sie faengt Abstracts, die die
    Phrase anders formulieren - `"early childhood IQ"` hat 3 Treffer,
    `childhood` UND `IQ` 2953 (Diagnose 20261213).
    """
    sauber = ohne_richtungswoerter(term)
    woerter = [w for w in re.split(r"[\s\-]+", sauber)
               if len(w) > 1 and w.lower() not in STOPPWOERTER]
    if not woerter:
        return []
    if len(woerter) == 1:
        return ['TITLE_ABS:"%s"' % woerter[0]]
    aus: List[str] = []
    if len(woerter) <= 3:
        aus.append('TITLE_ABS:"%s"' % " ".join(woerter))
    if len(woerter) > 3 or mit_locker:
        aus.append("(" + " AND ".join("TITLE_ABS:%s" % w
                                       for w in woerter[:4]) + ")")
    return list(dict.fromkeys(aus))


def erkenne_design(frage: str, pico: Optional[Dict[str, str]] = None) -> Dict:
    """RCT-Frage oder Beobachtungs-/Prognosefrage?

    Randomisierte Studien liefern 2x2-Zahlen. Prognosefragen ("sagt ein hoher
    fruehkindlicher IQ den Schulabschluss voraus?") kommen aus Kohorten; ein
    harter RCT-Filter wuerde dort jede Studie entfernen.
    """
    text = " ".join([str(frage or "")]
                    + [str((pico or {}).get(f) or "")
                       for f in ("population", "intervention", "comparison",
                                 "outcome")])
    if _RANDOMISIERT.search(text):
        return {"design": "rct", "rct_filter": True,
                "grund": "Frage nennt Randomisierung"}
    if _BEOBACHTUNG.search(text):
        return {"design": "beobachtung", "rct_filter": False,
                "grund": "Prognose-/Beobachtungsfrage: kein RCT-Filter",
                "hinweis": ("Ohne RCT-Filter: die Frage liefert Kohorten- und "
                            "Zwillingsstudien. Dichotome 2x2-Zahlen sind dort "
                            "selten; das Pooling braucht meist Korrelationen.")}
    return {"design": "rct", "rct_filter": True,
            "grund": "klinische Intervention angenommen"}


def _gruppe(term_liste: List[str]) -> str:
    """ODER-Gruppe aus Begriffen.

    Der erste Begriff bringt auch die lockere Wortvariante mit; die Synonyme
    nur ihre Phrase. So bleibt die Abfrage kurz genug fuer Europe PMC.
    """
    teile: List[str] = []
    for nummer, term in enumerate(term_liste[:8]):
        for variante in begriff_varianten(term, mit_locker=(nummer == 0)):
            if variante not in teile:
                teile.append(variante)
    if not teile:
        return ""
    if len(teile) == 1:
        return teile[0]
    return "(" + " OR ".join(teile) + ")"


# Zeit- und Alterswoerter sagen, *wann* gemessen wird, nicht *was*. In der
# Beobachtungssuche verengen sie nur (`early childhood IQ`: 3 Treffer als
# Phrase), im Zieltor tragen sie falsche Zeilen (`early tracking`,
# PMC10850557). Diagnose analysis/iq_schule_extraktion_20261214.
ZEITWOERTER = frozenset("""
early late later earlier childhood infancy infant infants toddler toddlers
preschool kindergarten adolescence adolescent adolescents adult adulthood
baseline prenatal postnatal neonatal juvenile youth
frueh frueher fruehe frueheren fruehkindlich fruehkindliche fruehkindlicher
früh früher frühe frühkindlich frühkindliche frühkindlicher
kindheit kindlich kindliche kindlicher jugend jugendlich jugendliche
spaet spaeter spät später erwachsen erwachsene
""".split())


def ohne_zeitwoerter(text: str) -> str:
    """Begriff ohne Zeit-/Alterswoerter (`early childhood IQ` -> `IQ`)."""
    woerter = [w for w in re.sub(r"\s+", " ", str(text or "")).split()
               if w.strip("(),.;:\"'").lower() not in ZEITWOERTER]
    return " ".join(woerter).strip(" .,;")


# Such-Familien fuer beobachtende Fragen - bewusst getrennt von den
# Tor-Familien (`OUTCOME_FAMILIEN`): `math`, `reading`, `percentile` sind im
# Tor ein Messbegriff, in der Suche ziehen sie Dyskalkulie- und
# Testnormpapiere herein. Hier stehen nur Phrasen, die den Begriff selbst
# benennen. Ausgeloest wird ueber Woerter der Frage, nie fest verdrahtet.
EXPOSITIONS_SUCHFAMILIEN: Dict[str, Dict[str, tuple]] = {
    "intelligenz": {
        "ausloeser": ("iq", "intelligence", "intelligenz",
                       "cognitive ability", "kognitive faehigkeit",
                       "kognitive fähigkeit"),
        # Kein nacktes `intelligence`: es zieht `emotional intelligence` und
        # `artificial intelligence` herein (1110 statt ~100 Treffer,
        # Messung 14.12.2026 in analysis/iq_schule_extraktion_20261214).
        "begriffe": ("IQ", "intelligence quotient", "general intelligence",
                     "intelligence test", "cognitive ability",
                     "general cognitive ability"),
    },
}
OUTCOME_SUCHFAMILIEN: Dict[str, Dict[str, tuple]] = {
    "bildung": {
        "ausloeser": ("achievement", "attainment", "academic", "school",
                       "schul", "bildung", "noten", "abschluss", "grades"),
        "begriffe": ("academic achievement", "school achievement",
                     "academic performance", "school performance",
                     "educational attainment", "school grades",
                     "grade point average"),
    },
}


def _suchfamilie(begriffe: Sequence[str], familien: Dict) -> List[str]:
    """Phrasen der ausgeloesten Such-Familien (leer ohne Ausloeser)."""
    text = " ".join(str(b) for b in begriffe or ()).lower()
    aus: List[str] = []
    for familie in familien.values():
        if any(_enthaelt(text, a) for a in familie["ausloeser"]):
            aus += [b for b in familie["begriffe"] if b not in aus]
    return aus


def fallback_query(begriffe: Dict[str, List[str]],
                   mit_design: bool = True, design: str = "",
                   synonyme: bool = False,
                   population: Optional[Sequence[str]] = None) -> str:
    """Suchabfrage aus den PICO-Woertern, ohne Modell.

    `population` (Liste, Standard None) haengt einen eigenen UND-Block mit
    allen Populationsbegriffen an. Nur wenn die Strategie es verlangt
    (`population_in_query`); ohne Angabe bleibt die Abfrage byte-gleich.

    Intervention und Outcome werden je als ODER-Gruppe verbunden; die
    Population bleibt aussen vor, weil sie fast jede Studie matcht und die
    Trefferliste nur vergroessert.

    Die **Vergleichsgruppe ist kein eigener UND-Block**: ein Abstract enthaelt
    nicht gleichzeitig "hoher IQ" und "niedriger IQ" (Lauf 20261213_181805:
    0 Treffer). Ein Standard-Vergleich (Placebo, Kontrolle) faellt ganz aus der
    Abfrage; ein fachlicher Vergleich wird als ODER-Variante der Intervention
    angehaengt. Geprueft wird er im Komparator-Gate, nicht in der Suche.

    `mit_design` setzt den RCT-Filter von Europe PMC - nur wenn die Frage
    randomisierte Evidenz verlangt (`erkenne_design`).

    `design='beobachtung'` schaerft die Suche fuer Zusammenhangsfragen:
    Zeitwoerter fallen aus dem Expositionsblock (`early childhood IQ` ->
    `IQ`), und mit `synonyme` kommen die Such-Familien von Exposition und
    Outcome dazu (`intelligence`, `school achievement`, ...). Ohne
    `design` bleibt die Abfrage byte-gleich.
    """
    def als_liste(wert) -> List[str]:
        if isinstance(wert, str):
            return [wert]
        return [str(t) for t in (wert or [])]

    intervention = als_liste(begriffe.get("intervention"))
    vergleich = als_liste(begriffe.get("comparison"))
    intervention_woerter = {w.lower() for i in intervention
                            for w in ohne_richtungswoerter(i).split()}

    def nur_teilmenge(term: str) -> bool:
        """Steht der Vergleich schon in der Intervention? `IQ` gegen
        `early childhood IQ` ist keine zweite Gruppe, sondern dasselbe Wort."""
        eigene = [w.lower() for w in ohne_richtungswoerter(term).split()
                  if len(w) > 1]
        return bool(eigene) and all(w in intervention_woerter for w in eigene)

    zusatz = [t for t in vergleich
              if ohne_richtungswoerter(t)
              and not _STANDARD_VERGLEICH.search(t)
              and not nur_teilmenge(t)]
    outcome = als_liste(begriffe.get("outcome"))
    if design == "beobachtung":
        exposition = [k for k in (ohne_zeitwoerter(ohne_richtungswoerter(t))
                                  for t in intervention + zusatz) if k]
        exposition = list(dict.fromkeys(exposition or intervention))
        if synonyme:
            exposition += [b for b in _suchfamilie(exposition,
                                                   EXPOSITIONS_SUCHFAMILIEN)
                           if b.lower() not in {e.lower() for e in exposition}]
            outcome = outcome + [b for b in _suchfamilie(
                outcome, OUTCOME_SUCHFAMILIEN)
                if b.lower() not in {o.lower() for o in outcome}]
        intervention, zusatz = exposition, []
    gruppen = [g for g in (_gruppe(intervention + zusatz),
                           _gruppe(outcome)) if g]
    if not gruppen:
        return ""
    if population:
        block = _gruppe([str(p) for p in population if str(p).strip()])
        if block:
            gruppen.append(block)
    if mit_design:
        gruppen.append('PUB_TYPE:"Randomized Controlled Trial"')
    gruppen.append("OPEN_ACCESS:Y")
    gruppen.append("HAS_FT:Y")
    return " AND ".join(gruppen)


_UND = re.compile(r"\band\b", re.I)
_ODER = re.compile(r"\bor\b", re.I)


async def _chat_mit_wiederholung(llm, messages, *, temperature: float,
                                 max_tokens: int, versuche: int = 2,
                                 pause: float = 2.0):
    """Ein Modellaufruf; bei Zeitueberschreitung folgt ein zweiter Versuch.

    Der Anbieter bricht selten, aber wenn, dann als Zeitueberschreitung. Ein
    einzelner Ausfall soll nicht die ganze Uebersetzung auf das Woerterbuch
    umschalten (Lauf 20261213_180856).
    """
    for versuch in range(1, max(1, versuche) + 1):
        try:
            return await llm.chat(messages, temperature=temperature,
                                  max_tokens=max_tokens)
        except (asyncio.TimeoutError, TimeoutError) as exc:
            if versuch >= max(1, versuche):
                raise
            logger.warning("Modellaufruf in Zeitueberschreitung (%r): "
                           "zweiter Versuch in %.0f s", exc, pause)
            await asyncio.sleep(pause)


def query_problem(query: str) -> str:
    """Warum eine Abfrage unbrauchbar ist (leer heisst: in Ordnung).

    Ohne Klammern bindet Europe PMC UND und ODER in eigener Reihenfolge:
    `A AND B OR C` ist nicht `(A AND B) OR C`, und der Filter OPEN_ACCESS
    haengt dann womoeglich nur am letzten ODER-Zweig. Lauf 20261213_180856
    bekam so eine Abfrage und fand 0 Treffer.
    """
    text = str(query or "")
    if not text.strip():
        return "Abfrage ist leer"
    if text.count("(") != text.count(")"):
        return "Klammern nicht ausgeglichen"
    ohne_klammern = text
    while True:                     # alle Klammergruppen entfernen, innen zuerst
        rest = re.sub(r"\([^()]*\)", " ", ohne_klammern)
        if rest == ohne_klammern:
            break
        ohne_klammern = rest
    if _UND.search(ohne_klammern) and _ODER.search(ohne_klammern):
        return "UND und ODER ohne Klammern"
    for phrase in re.findall(r'"[^"]*"', text):
        if any(w.strip(".,;:\"'").lower() in RICHTUNGSWOERTER
               for w in phrase.split()):
            return "Richtungswort in der Phrase"
    return ""


# Alter Name (Tests und Aufrufer): bleibt als Alias bestehen.
_klammergrund = query_problem


def _und_teile(query: str) -> List[str]:
    """Die Bloecke einer Abfrage auf oberster AND-Ebene (Klammern bleiben ganz)."""
    text = str(query or "")
    teile: List[str] = []
    tiefe, start = 0, 0
    for i, zeichen in enumerate(text):
        if zeichen == "(":
            tiefe += 1
        elif zeichen == ")":
            tiefe -= 1
        elif tiefe == 0 and text[i:i + 5].upper() == " AND ":
            teile.append(text[start:i].strip())
            start = i + 5
    teile.append(text[start:].strip())
    return [t for t in teile if t]


def entferne_population(query: str, pico: Optional[Dict[str, str]]) -> Tuple[str, str]:
    """Ein UND-Block, der nur die Population sucht, faellt aus der Abfrage.

    Die Population matcht fast jede Studie und schneidet alles andere weg:
    Lauf 20261213_190602 fand mit `TITLE_ABS:"school-age children"` in der
    Kette 0 Treffer, waehrend die Synonymabfrage ohne diesen Block 52 fand.
    Entfernt wird nur ein Block, der **ausschliesslich** aus Woertern der
    Population besteht.
    """
    pop = " ".join(str((pico or {}).get("population") or "").lower().split())
    if not pop:
        return query, ""
    teile = _und_teile(query)
    if len(teile) < 3:
        return query, ""
    behalten, weg = [], []
    for teil in teile:
        roh = re.sub(r'["()]', " ", teil.lower().replace("title_abs:", " "))
        woerter = [w for w in re.split(r"[\s\-]+", roh) if len(w) > 1]
        if woerter and all(w in pop for w in woerter):
            weg.append(teil)
            continue
        behalten.append(teil)
    if not weg:
        return query, ""
    return " AND ".join(behalten), "Population aus der Abfrage entfernt"


def _saeubere_query(roh: str) -> str:
    """Modellantwort auf eine Zeile bringen (Codezaun, Anfuehrungszeichen)."""
    text = str(roh or "")
    text = re.sub(r"```[a-z]*", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = text.strip('"').strip("'").strip()
    text = text.strip("`").strip()
    return text


async def baue_suchstring(llm, forschungsfrage: str,
                          pico: Optional[Dict[str, str]] = None) -> Dict:
    """Die Europe-PMC-Abfrage: ein Modellaufruf, sonst die PICO-Regel.

    Der Aufruf sieht nur Frage und PICO, keine Suchtreffer und keine Zahlen.
    Eine Antwort ohne `OPEN_ACCESS` wird verworfen: der Lauf braucht freie
    Volltexte, sonst ist jede Extrahierung ein Abbruch.
    """
    # Die Abfrage behaelt Phrasen zusammen; die Vorpruefung arbeitet weiter
    # mit Einzelwoertern (`pico_begriffe`). Der RCT-Filter richtet sich nach
    # der Frage: eine Prognosefrage hat keine randomisierten Studien.
    design = erkenne_design(forschungsfrage, pico)
    ersatz = fallback_query(pico_phrasen(pico),
                            mit_design=bool(design.get("rct_filter")))
    if llm is None:
        return {"query": ersatz, "quelle": "regel",
                "hinweis": "kein Modell im Lauf: Abfrage aus den PICO-Woertern"}
    pico_text = "\n".join("%s: %s" % (k, (pico or {}).get(k) or "-")
                          for k in ("population", "intervention",
                                    "comparison", "outcome"))
    messages = [
        {"role": "system", "content": (
            "You write ONE Europe PMC search query for a quantitative "
            "synthesis of randomized trials.\n"
            "Use Europe PMC field syntax. Requirements:\n"
            "- free full texts only: include OPEN_ACCESS:Y and HAS_FT:Y\n"
            "- randomized trials: include PUB_TYPE:\"Randomized Controlled "
            "Trial\" when the question asks for trial evidence\n"
            "- search the TITLE AND ABSTRACT, never the full text: prefix every "
            "term group with TITLE_ABS:, e.g. TITLE_ABS:\"ondansetron\"\n"
            "- a separate group for the intervention, for the comparison and "
            "for the outcome; group synonyms with OR, join the groups with AND\n"
            "- quote multi-word phrases\n"
            "Answer with the query only, on one line, no explanation, no "
            "code fence.")},
        {"role": "user", "content": (
            "Research question: %s\n%s\n\nWrite the query."
            % (forschungsfrage, pico_text))},
    ]
    try:
        roh = await _chat_mit_wiederholung(llm, messages, temperature=0.2,
                                           max_tokens=300)
    except Exception as exc:
        logger.warning("Suchstring-Aufruf fehlgeschlagen: %r", exc)
        return {"query": ersatz, "quelle": "regel",
                "hinweis": "Modellaufruf fehlgeschlagen (%r)" % (exc,)}
    query = _saeubere_query(roh)
    gruende = []
    if len(query) < 10:
        gruende.append("Antwort zu kurz")
    if "OPEN_ACCESS" not in query.upper():
        gruende.append("kein OPEN_ACCESS in der Abfrage")
    klammer = query_problem(query)
    if klammer:
        gruende.append(klammer)
    if gruende:
        return {"query": ersatz, "quelle": "regel",
                "hinweis": "Modellantwort verworfen: " + ", ".join(gruende),
                "modellantwort": query[:300]}
    query, hinweis = entferne_population(query, pico)
    return {"query": query, "quelle": "modell", "hinweis": hinweis}


async def baue_synonym_suchstring(llm, forschungsfrage: str,
                                  pico: Optional[Dict[str, str]] = None
                                  ) -> Dict:
    """Die zweite, synonymbasierte Abfrage: ein Modellaufruf.

    Die Primaerabfrage sucht die Worte der PICO. Sie verliert Studien, die
    dieselbe Frage mit anderen Namen stellen (Wirkstoffklasse, INN, Handelsname,
    Abkuerzung). Diese Abfrage sucht genau diese Namen.

    Ohne Modell oder ohne brauchbare Antwort gibt es **keine** zweite Abfrage:
    eine erfundene Synonymliste waere eine Behauptung ueber die Literatur.
    """
    if llm is None:
        return {"query": "", "quelle": "keine",
                "hinweis": "kein Modell im Lauf: keine zweite Abfrage"}
    pico_text = "\n".join("%s: %s" % (k, (pico or {}).get(k) or "-")
                          for k in ("population", "intervention",
                                    "comparison", "outcome"))
    messages = [
        {"role": "system", "content": (
            "You write a SECOND Europe PMC search query that finds the same "
            "review question through SYNONYMS.\n"
            "Use the drug class, other INN/generic names, common trade names, "
            "spelling variants, abbreviation expansions and outcome synonyms. "
            "Do not repeat the exact primary terms only.\n"
            "Same rules: TITLE_ABS: for every term group, OPEN_ACCESS:Y and "
            "HAS_FT:Y, PUB_TYPE:\"Randomized Controlled Trial\" when the "
            "question asks for trials, groups joined with AND, synonyms "
            "within a group with OR.\n"
            "Answer with the query only, one line, no explanation, no fence.")},
        {"role": "user", "content": (
            "Research question: %s\n%s\n\nWrite the synonym query."
            % (forschungsfrage, pico_text))},
    ]
    try:
        roh = await _chat_mit_wiederholung(llm, messages, temperature=0.3,
                                           max_tokens=300)
    except Exception as exc:
        logger.warning("Synonym-Abfrage fehlgeschlagen: %r", exc)
        return {"query": "", "quelle": "keine",
                "hinweis": "Modellaufruf fehlgeschlagen (%r)" % (exc,)}
    query = _saeubere_query(roh)
    gruende = []
    if len(query) < 10:
        gruende.append("Antwort zu kurz")
    if "OPEN_ACCESS" not in query.upper():
        gruende.append("kein OPEN_ACCESS in der Abfrage")
    klammer = query_problem(query)
    if klammer:
        gruende.append(klammer)
    if gruende:
        return {"query": "", "quelle": "keine",
                "hinweis": "Synonymantwort verworfen: " + ", ".join(gruende),
                "modellantwort": query[:300]}
    return {"query": query, "quelle": "modell", "hinweis": ""}


# Schluessel, unter denen zwei Datensaetze dieselbe Publikation sind.
def _kennungen(kandidat: dict) -> List[str]:
    """PMCID, DOI und PMID eines Datensatzes als Vergleichsschluessel."""
    aus: List[str] = []
    pmcid = str(kandidat.get("pmcid") or "").strip().upper()
    if pmcid:
        aus.append("pmcid:" + pmcid)
    doi = str(kandidat.get("doi") or "").strip().lower()
    if doi:
        aus.append("doi:" + doi)
    pmid = str(kandidat.get("pmid") or "").strip()
    if pmid:
        aus.append("pmid:" + pmid)
    if not aus:
        titel = " ".join(str(kandidat.get("title") or "").lower().split())
        if titel:
            aus.append("titel:" + str(abs(hash(titel))))
    return aus


def suche_zweistufig(primaer: Optional[Dict],
                     zweit: Optional[Dict]) -> Dict:
    """Zwei Suchergebnisse zusammenfuehren und per PMCID/DOI deduplizieren.

    Jeder Datensatz behaelt seine Herkunft (`q1`, `q2` oder `q1+q2`), damit
    der PRISMA-Fluss zeigen kann, wie viele Treffer aus welcher Abfrage
    stammen und wie viele davon dieselbe Publikation waren.

    Dedupliziert wird ueber **alle** Kennungen, nicht nur ueber den PMCID:
    eine Abfrage findet einen Datensatz mit DOI und ohne PMCID, die andere
    mit PMCID. Beide sind dieselbe Publikation.
    """
    primaer = primaer or {}
    zweit = zweit or {}
    kandidaten: List[dict] = []
    index: Dict[str, int] = {}
    zaehler = {"q1": 0, "q2": 0, "ueberschneidung": 0}
    for herkunft, ergebnis in (("q1", primaer), ("q2", zweit)):
        for roh in ergebnis.get("kandidaten") or []:
            eintrag = dict(roh)
            treffer = [index[k] for k in _kennungen(eintrag) if k in index]
            if treffer:
                stelle = treffer[0]
                vorhanden = kandidaten[stelle]
                # Fehlende Felder aus der zweiten Quelle ergaenzen.
                for feld, wert in eintrag.items():
                    if wert and not vorhanden.get(feld):
                        vorhanden[feld] = wert
                quellen = set(str(vorhanden.get("herkunft") or "").split("+"))
                quellen.discard("")
                if herkunft in quellen:
                    zaehler[herkunft] += 1
                else:
                    quellen.add(herkunft)
                    vorhanden["herkunft"] = "+".join(sorted(quellen))
                    zaehler[herkunft] += 0
                zaehler["ueberschneidung"] += 1
                for kennung in _kennungen(vorhanden):
                    index.setdefault(kennung, stelle)
                continue
            eintrag["herkunft"] = herkunft
            kandidaten.append(eintrag)
            zaehler[herkunft] += 1
            for kennung in _kennungen(eintrag):
                index.setdefault(kennung, len(kandidaten) - 1)
    q1 = {"query": primaer.get("query", ""),
          "treffer_gesamt": int(primaer.get("treffer_gesamt") or 0),
          "exportiert": len(primaer.get("kandidaten") or []),
          "uebernommen": zaehler["q1"]}
    q2 = {"query": zweit.get("query", ""),
          "treffer_gesamt": int(zweit.get("treffer_gesamt") or 0),
          "exportiert": len(zweit.get("kandidaten") or []),
          "uebernommen": zaehler["q2"],
          "hinweis": zweit.get("hinweis") or ""}
    return {
        "kandidaten": kandidaten,
        "q1": q1, "q2": q2,
        "ueberschneidung": zaehler["ueberschneidung"],
        "nach_deduplizierung": len(kandidaten),
        "treffer_gesamt": q1["treffer_gesamt"] + q2["treffer_gesamt"],
        "datenbank": primaer.get("datenbank") or zweit.get("datenbank") or "",
        "abgerufen": primaer.get("abgerufen") or zweit.get("abgerufen") or "",
    }


def suche(query: str, page_size: int = 100) -> Dict:
    """Europe-PMC-Suche; liefert die Kandidaten mit ihren Metadaten."""
    if not (query or "").strip():
        return {"query": "", "treffer_gesamt": 0, "kandidaten": [],
                "fehler": "leere Abfrage"}
    url = ("%s/search?query=%s&format=json&pageSize=%d&resultType=core"
           % (EPMC_REST, urllib.parse.quote(query), max(1, int(page_size))))
    roh = json.loads(abrufen(url))
    treffer = roh.get("resultList", {}).get("result", []) or []
    kandidaten = []
    for t in treffer:
        kandidaten.append({
            "pmcid": t.get("pmcid") or "",
            "pmid": t.get("pmid") or "",
            "doi": t.get("doi") or "",
            "title": " ".join(str(t.get("title") or "").split()),
            "abstract": " ".join(str(t.get("abstractText") or "").split()),
            "year": int(t.get("pubYear") or 0),
            "journal": ((t.get("journalInfo") or {}).get("journal") or {})
            .get("title") or "",
            "authors": t.get("authorString") or "",
        })
    return {"query": query, "treffer_gesamt": int(roh.get("hitCount") or 0),
            "exportiert": len(kandidaten), "kandidaten": kandidaten,
            "abgerufen": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "datenbank": "Europe PMC REST (search, resultType=core)"}


def screening_regel(kandidat: dict, begriffe: Dict[str, List[str]]
                    ) -> Tuple[str, str]:
    """Titel-/Abstract-Entscheidung, deterministisch und in fester Reihenfolge.

    Rueckgabe: (status, grund) mit status `pruefen`, `ausgeschlossen` oder
    `kein_volltext`. Geprueft wird nur die Anwesenheit der PICO-Woerter -
    welche Zahl im Volltext steht, entscheidet danach der Gatekeeper.
    """
    titel = kandidat.get("title") or ""
    text = "%s %s" % (titel, kandidat.get("abstract") or "")
    if not kandidat.get("pmcid"):
        return "kein_volltext", "kein PMCID: kein freier Volltext in Europe PMC"
    if _PROTOKOLL.search(titel):
        return "ausgeschlossen", ("Titel: Protokoll/Studiendesign ohne "
                                  "Ergebnisdaten")
    intervention = outcome_muster(begriffe.get("intervention") or [])
    outcome = outcome_muster(begriffe.get("outcome") or [])
    if intervention is None or outcome is None:
        return "pruefen", ""
    if not outcome.search(text):
        return "ausgeschlossen", "Titel/Abstract: Outcome nicht genannt"
    if not intervention.search(text):
        # Die Suchabfrage traegt die Intervention bereits (Volltextsuche).
        # Fehlt sie im Abstract, ist das kein Ausschlussgrund, sondern ein
        # Hinweis: der Volltext entscheidet. Ob der Vergleich passt, prueft
        # danach das Analyse-Gate.
        return "pruefen", ("Intervention nicht im Titel/Abstract genannt "
                            "(Suchabfrage traegt sie) - Volltext pruefen")
    return "pruefen", ""


def _aus_fremdem_cache(pmcid: str, ziel: Path,
                       cache_ordner: Sequence[Path]) -> bool:
    """Volltext aus einem anderen Lauf desselben Projekts uebernehmen.

    Kopiert wird nur ein Text ueber 5000 Zeichen (dieselbe Schwelle wie der
    eigene Cache), dazu das XML, wenn vorhanden. Der Artikel ist derselbe;
    der Lauf spart den Abruf und haengt nicht an der Verfuegbarkeit der API.
    """
    for ordner in cache_ordner or []:
        quelle = Path(ordner)
        if quelle.resolve() == ziel.resolve():
            continue
        txt = quelle / ("%s.txt" % pmcid)
        if txt.exists() and txt.stat().st_size > 5000:
            shutil.copy2(txt, ziel / txt.name)
            xml = quelle / ("%s.xml" % pmcid)
            if xml.exists():
                shutil.copy2(xml, ziel / xml.name)
            return True
    return False


def _europe_pmc_gestoert() -> bool:
    """Scheiterten in den letzten 2 Minuten die meisten Abrufe bei Europe PMC?"""
    n = netz_lage(120.0)
    return n["abrufe"] >= 3 and n["fehler"] >= 0.5 * n["abrufe"]


def _von_ncbi(pmcid: str) -> bytes:
    """Dasselbe Artikel-XML von NCBI; Fehler, wenn dort kein Volltext liegt."""
    global _ncbi_zuletzt
    with _NCBI_TAKT:                                   # Startabstand ueber alle Threads
        warten = _ncbi_zuletzt + NCBI_ABSTAND - time.monotonic()
        if warten > 0:
            time.sleep(warten)
        _ncbi_zuletzt = time.monotonic()
    roh = abrufen("%s?db=pmc&id=%s" % (NCBI_EFETCH, pmcid[3:]), versuche=2)
    if b"<body" not in roh:
        raise ValueError("NCBI: kein Volltext freigegeben")
    return roh


def _volltext_xml(pmcid: str, socket: float, gesamt: float) -> Tuple[bytes, str]:
    """(XML, Herkunft): kurz Europe PMC, dann NCBI, zuletzt Europe PMC mit allen Versuchen."""
    url = "%s/%s/fullTextXML" % (EPMC_REST, pmcid)
    if not _europe_pmc_gestoert():
        try:
            return abrufen(url, versuche=1, timeout=socket,
                           gesamt_limit=min(gesamt, ERSTVERSUCH_SEKUNDEN)), ""
        except Exception:                              # noqa: BLE001 - Grund steht in `_NETZ`
            pass
    try:
        return _von_ncbi(pmcid), "ncbi"
    except Exception as exc:                           # noqa: BLE001 - dann bleibt Europe PMC
        try:
            return abrufen(url, versuche=2, timeout=socket, gesamt_limit=gesamt), ""
        except Exception as letzter:
            raise RuntimeError("%s; NCBI: %r" % (letzter, exc)) from letzter


def hole_volltext(pmcid: str, ordner: Path,
                  cache_ordner: Sequence[Path] = (),
                  socket: float = SOCKET_SEKUNDEN,
                  gesamt: float = GESAMT_SEKUNDEN) -> Dict:
    """Volltext-XML holen und als Text ablegen (gecacht, mit Grund bei Fehler).

    Ein vorhandener Text ueber 5000 Zeichen wird nicht erneut geladen: der
    Lauf soll wiederholbar sein, ohne die Quelle ein zweites Mal zu belasten.
    `cache_ordner` sind die Volltextordner anderer Laeufe; ein Treffer dort
    ersetzt den Abruf.
    """
    from ..coverage.manager import _xml_to_text

    ziel = Path(ordner)
    ziel.mkdir(parents=True, exist_ok=True)
    txt = ziel / ("%s.txt" % pmcid)
    xml_pfad = ziel / ("%s.xml" % pmcid)
    uebernommen = False
    if not (txt.exists() and txt.stat().st_size > 5000):
        uebernommen = _aus_fremdem_cache(pmcid, ziel, cache_ordner)
    if txt.exists() and txt.stat().st_size > 5000:
        return {"pmcid": pmcid, "text": txt.read_text(encoding="utf-8"),
                "pfad": str(txt), "zeichen": txt.stat().st_size,
                "fehler": "", "aus_cache": True,
                "herkunft": "anderer_lauf" if uebernommen else "cache"}
    quelle = ""
    try:
        if not xml_pfad.exists():
            roh, quelle = _volltext_xml(pmcid, socket, gesamt)
            xml_pfad.write_bytes(roh)
        text = _xml_to_text(xml_pfad.read_text(encoding="utf-8",
                                               errors="replace"))
    except Exception as exc:
        return {"pmcid": pmcid, "text": "", "pfad": "", "zeichen": 0,
                "fehler": repr(exc), "aus_cache": False}
    if len(text) < 5000:
        return {"pmcid": pmcid, "text": "", "pfad": "", "zeichen": len(text),
                "fehler": "Volltext im XML leer oder zu kurz",
                "aus_cache": False}
    txt.write_text(text, encoding="utf-8")
    ergebnis = {"pmcid": pmcid, "text": text, "pfad": str(txt),
                "zeichen": len(text), "fehler": "", "aus_cache": False}
    if quelle:
        ergebnis["herkunft"] = quelle
    return ergebnis


def hole_volltexte(pmcids: Sequence[str], ordner: Path,
                    max_workers: int = PARALLEL,
                    cache_ordner: Sequence[Path] = (),
                    nachlauf_pause: float = NACHLAUF_PAUSE,
                    log=None, fortschritt=None) -> Dict[str, Dict]:
    """Volltexte holen; gescheiterte Abrufe bekommen einen Nachlauf.

    Nach der parallelen Runde werden Fehlschlaege nach `nachlauf_pause`
    Sekunden einzeln und mit laengeren Zeitlimits erneut geholt. Das
    Ergebnis traegt dann `nachlauf: True`. `fortschritt(pmcid, ergebnis)`
    meldet jeden fertigen Abruf (fuer die Live-Anzeige); Fehler darin
    stoeren den Abruf nicht.
    """
    def melde(pmcid: str, wert: Dict) -> None:
        if fortschritt is None:
            return
        try:
            fortschritt(pmcid, wert)
        except Exception:
            pass

    ergebnis = _hole_volltexte_runde(pmcids, ordner, max_workers, cache_ordner,
                                     fortschritt=fortschritt)
    offen = [k for k, v in ergebnis.items() if v.get("fehler")
             and "zu kurz" not in str(v.get("fehler"))]
    if offen:
        if log:
            log("Volltext-Nachlauf: %d Abrufe nach %.0f s erneut"
                % (len(offen), nachlauf_pause))
        if nachlauf_pause > 0:
            time.sleep(nachlauf_pause)
        for pmcid in offen:
            neu = hole_volltext(pmcid, ordner, cache_ordner,
                                socket=NACHLAUF_SOCKET, gesamt=NACHLAUF_GESAMT)
            neu["nachlauf"] = True
            if neu.get("fehler"):
                neu["fehler"] = "%s; Nachlauf: %s" % (
                    ergebnis[pmcid].get("fehler"), neu["fehler"])
            ergebnis[pmcid] = neu
            melde(pmcid, neu)
    return ergebnis


def _hole_volltexte_runde(pmcids: Sequence[str], ordner: Path,
                          max_workers: int = PARALLEL,
                          cache_ordner: Sequence[Path] = (),
                          fortschritt=None) -> Dict[str, Dict]:
    """Mehrere Volltexte holen, bis zu `max_workers` gleichzeitig.

    Jeder Abruf oeffnet seine eigene Verbindung, deshalb braucht kein Thread
    eine eigene Sitzung. Geschrieben wird nur in die eigene Datei je PMCID
    (`PMC1.txt`, `PMC1.xml`), also gibt es keine gemeinsame Datei und keinen
    Sperrbedarf. Die Datenbank fasst diese Funktion nicht an: die Auswertung
    laeuft danach im aufrufenden Thread.
    """
    def melde(pmcid: str, wert: Dict) -> None:
        if fortschritt is None:
            return
        try:
            fortschritt(pmcid, wert)
        except Exception:
            pass

    kennungen = [k for k in dict.fromkeys(pmcids or []) if k]
    ergebnis: Dict[str, Dict] = {}
    if not kennungen:
        return ergebnis
    if max_workers <= 1 or len(kennungen) == 1:
        for pmcid in kennungen:
            ergebnis[pmcid] = hole_volltext(pmcid, ordner, cache_ordner)
            melde(pmcid, ergebnis[pmcid])
        return ergebnis
    with ThreadPoolExecutor(max_workers=min(int(max_workers), len(kennungen))) \
            as pool:
        auftraege = {pool.submit(hole_volltext, pmcid, ordner, cache_ordner):
                     pmcid
                     for pmcid in kennungen}
        for auftrag in as_completed(auftraege):
            pmcid = auftraege[auftrag]
            try:
                ergebnis[pmcid] = auftrag.result()
            except Exception as exc:  # ein Fehler stoppt die anderen nicht
                ergebnis[pmcid] = {"pmcid": pmcid, "text": "", "pfad": "",
                                   "zeichen": 0, "fehler": repr(exc),
                                   "aus_cache": False}
            melde(pmcid, ergebnis[pmcid])
    return ergebnis


def kandidaten_dict(response: Sequence[dict]) -> Dict[str, dict]:
    """Kandidaten nach PMCID, plus Schreibweise ohne Praefix."""
    aus: Dict[str, dict] = {}
    for eintrag in response or []:
        pmcid = str(eintrag.get("pmcid") or "")
        if not pmcid:
            continue
        aus[pmcid] = eintrag
        aus.setdefault(pmcid.split(":")[-1], eintrag)
    return aus


__all__ = [
    "EPMC_REST", "abrufen", "pico_begriffe", "pico_phrasen", "fallback_query",
    "baue_suchstring", "baue_synonym_suchstring", "suche_zweistufig",
    "suche", "screening_regel", "hole_volltext", "hole_volltexte",
    "kandidaten_dict",
]
