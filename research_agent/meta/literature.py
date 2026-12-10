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

import json
import logging
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .reading import outcome_muster

logger = logging.getLogger(__name__)

EPMC_REST = "https://www.ebi.ac.uk/europepmc/webservices/rest"
USER_AGENT = "meta-harness/1.0 (autonome-metaanalyse)"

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


def abrufen(url: str, versuche: int = 3, timeout: int = 90) -> bytes:
    """HTTP-Abruf mit zwei Wiederholungen; scheitert sichtbar, nie still."""
    letzter: Optional[Exception] = None
    for i in range(max(1, versuche)):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as antwort:
                return antwort.read()
        except Exception as exc:  # Netzfehler: erneut, dann sichtbar scheitern
            letzter = exc
            time.sleep(1.5 * (i + 1))
    raise RuntimeError("Abruf fehlgeschlagen: %s (%r)" % (url, letzter))


def _begriffe_aus(text: str) -> List[str]:
    """Woerter eines PICO-Feldes, die in einer Abfrage etwas unterscheiden."""
    woerter: List[str] = []
    for roh in re.split(r"[,;/]| or | and ", str(text or ""), flags=re.I):
        for wort in re.findall(r"[A-Za-zÄÖÜäöüß][A-Za-zÄÖÜäöüß\-]{2,}",
                               roh or ""):
            if wort.lower() in STOPPWOERTER or len(wort) < 4:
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


def fallback_query(begriffe: Dict[str, List[str]],
                   mit_design: bool = True) -> str:
    """Suchabfrage aus den PICO-Woertern, ohne Modell.

    Intervention und Outcome werden je als ODER-Gruppe verbunden; die
    Population bleibt aussen vor, weil sie fast jede Studie matcht und die
    Trefferliste nur vergroessert. Das Design-Gate ist der RCT-Filter von
    Europe PMC - er gehoert zur Frage (dichotome Endpunkte aus randomisierten
    Studien), nicht zur Zahl.
    """
    def gruppe(feld: str) -> str:
        woerter = begriffe.get(feld) or []
        if not woerter:
            return ""
        # Titel/Abstract, nicht Volltext: sonst matcht jede Studie, die das
        # Wort irgendwo im Methodenteil nennt (Lauf autonom_e2e_20261210:
        # 42 Treffer, davon 3 mit der Intervention im Titel).
        return "(" + " OR ".join('TITLE_ABS:"%s"' % w for w in woerter[:8]) \
            + ")"

    teile = [t for t in (gruppe("intervention"), gruppe("outcome"),
                         gruppe("comparison")) if t]
    if not teile:
        return ""
    if mit_design:
        teile.append('PUB_TYPE:"Randomized Controlled Trial"')
    teile.append("OPEN_ACCESS:Y")
    teile.append("HAS_FT:Y")
    return " AND ".join(teile)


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
    begriffe = pico_begriffe(pico)
    ersatz = fallback_query(begriffe)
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
        roh = await llm.chat(messages, temperature=0.2, max_tokens=300)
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
    if gruende:
        return {"query": ersatz, "quelle": "regel",
                "hinweis": "Modellantwort verworfen: " + ", ".join(gruende),
                "modellantwort": query[:300]}
    return {"query": query, "quelle": "modell", "hinweis": ""}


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


def hole_volltext(pmcid: str, ordner: Path) -> Dict:
    """Volltext-XML holen und als Text ablegen (gecacht, mit Grund bei Fehler).

    Ein vorhandener Text ueber 5000 Zeichen wird nicht erneut geladen: der
    Lauf soll wiederholbar sein, ohne die Quelle ein zweites Mal zu belasten.
    """
    from ..coverage.manager import _xml_to_text

    ziel = Path(ordner)
    ziel.mkdir(parents=True, exist_ok=True)
    txt = ziel / ("%s.txt" % pmcid)
    xml_pfad = ziel / ("%s.xml" % pmcid)
    if txt.exists() and txt.stat().st_size > 5000:
        return {"pmcid": pmcid, "text": txt.read_text(encoding="utf-8"),
                "pfad": str(txt), "zeichen": txt.stat().st_size,
                "fehler": "", "aus_cache": True}
    try:
        if not xml_pfad.exists():
            xml_pfad.write_bytes(abrufen("%s/%s/fullTextXML" % (EPMC_REST,
                                                               pmcid)))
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
    return {"pmcid": pmcid, "text": text, "pfad": str(txt),
            "zeichen": len(text), "fehler": "", "aus_cache": False}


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
    "EPMC_REST", "abrufen", "pico_begriffe", "fallback_query",
    "baue_suchstring", "suche", "screening_regel", "hole_volltext",
    "kandidaten_dict",
]
