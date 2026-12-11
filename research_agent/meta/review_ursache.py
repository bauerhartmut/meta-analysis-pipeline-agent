"""Warum eine Studie ohne Zeile blieb - Einordnung einer Abstinenz.

Der Lauf speichert fuer fast jede Abstinenz denselben Satz ("keine
Tabellenzeile mit zwei Ereigniszellen ..."). Fuer den Menschen sind das sehr
verschiedene Faelle: ein Review ohne eigene Daten braucht keine Arbeit, eine
Studie mit gedruckter, ungelesener Delirium-Zeile braucht genau eine.

Die Einordnung ist deterministisch, liest nur den Volltext und raet nicht:

* `keine_primaerstudie` - Review/Metaanalyse, Protokoll, Beobachtungsstudie
  (POD gegen kein POD) oder nur Abstract im Cache.
* `zahlen_ungelesen` - eine Outcome-Zeile mit Ereigniszahlen steht in einer
  Tabelle, deren Kopf die Intervention nennt; mit Kandidat, wenn zwei Arme
  aufloesbar sind, sonst mit dem Grund (drei Arme, Total-Spalte, Kopf ohne n).
* `andere_frage` - Armkoepfe vorhanden, keiner nennt die Intervention.
* `nur_fliesstext` - Outcome-Zahlen nur im Text.
* `nichts_gefunden` - nichts davon.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from . import review_pruefung

KEINE_PRIMAER = "keine_primaerstudie"
ZAHLEN = "zahlen_ungelesen"
ANDERE_FRAGE = "andere_frage"
FLIESSTEXT = "nur_fliesstext"
NICHTS = "nichts_gefunden"

# Reihenfolge in der Liste: zuerst, wo sich Arbeit lohnt.
RANG = {ZAHLEN: 0, FLIESSTEXT: 1, NICHTS: 2, ANDERE_FRAGE: 3, KEINE_PRIMAER: 4}
TITEL = {
    ZAHLEN: "Zahlen vorhanden, nicht gelesen",
    FLIESSTEXT: "Zahlen nur im Fließtext",
    NICHTS: "Keine Outcome-Zahlen gefunden",
    ANDERE_FRAGE: "Andere Fragestellung",
    KEINE_PRIMAER: "Keine Primärstudie",
}

_REVIEW_KOPF = re.compile(
    r"included (studies|trials|randomi)|summary of findings|\bgrade\b|"
    r"search strateg|meta-analys|indirect comparison|risk of bias|"
    r"pico framework|recommendations for", re.I)
_REVIEW_TEXT = re.compile(r"systematic review|meta-analys", re.I)
_PROTOKOLL = re.compile(r"\bspirit\b|schedule of (enrol|process)|study period", re.I)
_PROTOKOLL_TEXT = re.compile(
    r"\bwe will\b|\bwill be (randomi[sz]ed|enrolled|recruited|assessed)", re.I)
# Tabellenzeilen, die mit "Autor, Jahr" beginnen: Studienuebersicht.
_STUDIEN_ZEILE = re.compile(
    r"^\|\s*[A-Z][A-Za-z'-]+(?:\s+et\s+al\.?)?,?\s*\(?(?:19|20)\d\d", re.M)
_BEOBACHTUNG = re.compile(r"\b(without|non)[- ]?(pod|delirium)\b", re.I)
# Woerter, die in fast jedem Text dieser Frage stehen und darum keine
# Outcome-Zeile kennzeichnen.
_ALLGEMEIN = {"after", "surgery", "surgical", "postoperative", "operative",
              "patients", "incidence", "rate", "risk", "adults", "older",
              "elderly", "undergoing"}
_NICHT_OUTCOME = re.compile(r"pre-?operative|baseline|history|emergence", re.I)


def kern_muster(pico: dict) -> Optional[re.Pattern]:
    """Die Outcome-Woerter ohne Allgemeinwoerter (`delirium`, `POD`)."""
    roh = str((pico or {}).get("outcome") or "")
    woerter = []
    for wort in re.split(r"\W+", roh):
        if len(wort) < 3 or wort.lower() in _ALLGEMEIN:
            continue
        if wort.isupper() and len(wort) <= 5:
            woerter.append(r"\b" + re.escape(wort) + r"\b")
        elif len(wort) >= 4:
            woerter.append(r"\b" + re.escape(wort))
    if not woerter:
        return None
    return re.compile("|".join(dict.fromkeys(woerter)), re.I)


def _intervention_im_kopf(zelle: str, pico: dict) -> bool:
    """Armkopf nennt die Intervention - auch abgekuerzt (`DEX`, `Dex`)."""
    ziel = [w.lower() for w in re.split(r"\W+", str((pico or {}).get(
        "intervention") or "")) if len(w) >= 4]
    for wort in re.findall(r"[A-Za-z]{3,}", zelle or ""):
        w = wort.lower()
        if any(z == w or z.startswith(w) for z in ziel):
            return True
    return False


def _armkoepfe(text: str) -> List[List[str]]:
    koepfe = []
    for zeile in text.splitlines():
        zellen = review_pruefung._zellen(zeile)
        if len(zellen) >= 3 and sum(
                1 for z in zellen if review_pruefung._N_IM_KOPF.search(z)) >= 2:
            koepfe.append(zellen)
    return koepfe


def _outcome_zeilen(text: str, kern: re.Pattern) -> List[dict]:
    """Tabellenzeilen, deren Label das Outcome nennt, mit Ereigniszellen."""
    aus = []
    for zeile, offset in review_pruefung._zeilen_offsets(text):
        zellen = review_pruefung._zellen(zeile)
        if len(zellen) < 3:
            continue
        label = zellen[0]
        if not kern.search(label) or review_pruefung._NICHT_EREIGNIS.search(label) \
                or _NICHT_OUTCOME.search(label):
            continue
        ereignisse = review_pruefung._ereignis_zellen(zellen)
        if len(ereignisse) >= 2:
            aus.append({"zeile": zeile.strip(), "start": offset,
                        "label": label, "zellen": len(ereignisse)})
    return aus


def ordne_ein(text: str, pico: dict, kandidaten: Optional[List[dict]] = None) -> dict:
    """Ursache einer Abstinenz: `art`, `titel`, `text` und ggf. `kandidat`.

    `kandidaten` sind die Kandidaten der Review-Oberflaeche fuer diesen Text
    (Tabellenzeilen unter einem aufgeloesten Armkopf). Ohne Text: `nichts`.
    """
    text = text or ""
    kopf_text = " | ".join(re.findall(r"^(?:Table|TABLE)\s*\d+\.?\s*(.{0,120})",
                                      text, re.M))

    def ergebnis(art: str, erklaerung: str, **mehr) -> dict:
        aus = {"art": art, "titel": TITEL[art], "text": erklaerung}
        aus.update(mehr)
        return aus

    if len(text) < 4000:
        return ergebnis(KEINE_PRIMAER, "Nur Abstract oder Kurztext im Cache "
                        "(%d Zeichen) - kein Volltext zum Lesen." % len(text))
    # Protokoll vor Review: die SPIRIT-Ueberschrift enthaelt
    # "recommendations for", und Protokolle zitieren Reviews.
    if _PROTOKOLL.search(kopf_text) or len(_PROTOKOLL_TEXT.findall(text)) >= 4:
        return ergebnis(KEINE_PRIMAER, "Studienprotokoll: beschreibt eine geplante "
                        "Studie, es gibt noch keine Ergebnisse.")
    studien_zeilen = len(_STUDIEN_ZEILE.findall(text))
    if _REVIEW_KOPF.search(kopf_text) or studien_zeilen >= 3 or (
            not kopf_text and len(_REVIEW_TEXT.findall(text)) >= 2):
        return ergebnis(KEINE_PRIMAER, "Review oder Metaanalyse: die Zahlen "
                        "gehören zu den eingeschlossenen Studien, nicht zu dieser Arbeit.")
    koepfe = _armkoepfe(text)
    if any(_BEOBACHTUNG.search(" ".join(k)) for k in koepfe):
        return ergebnis(KEINE_PRIMAER, "Beobachtungsstudie: Gruppen sind "
                        "'mit' gegen 'ohne' Delir, keine randomisierten Arme.")
    kern = kern_muster(pico)
    mit_intervention = [k for k in koepfe
                        if any(_intervention_im_kopf(z, pico) for z in k[1:])]
    if kern is not None:
        passende = [k for k in (kandidaten or [])
                    if kern.search(k.get("label") or "")
                    and not review_pruefung._NICHT_EREIGNIS.search(k.get("label") or "")
                    and not _NICHT_OUTCOME.search(k.get("label") or "")]
        if passende:
            k = passende[0]
            zusatz = (" (%d passende Zeilen - die erste wird vorgeschlagen)"
                      % len(passende)) if len(passende) > 1 else ""
            return ergebnis(
                ZAHLEN, "Die Tabelle druckt '%s' mit %s/%s gegen %s/%s - die "
                "Lesung des Laufs hat die Zeile nicht gewählt%s."
                % (k["label"], k["e1"], k["n1"], k["e2"], k["n2"], zusatz),
                kandidat=k)
        zeilen = _outcome_zeilen(text, kern)
        if zeilen and mit_intervention:
            z = zeilen[0]
            if z["zellen"] >= 3:
                grund = ("drei oder mehr Zahlen in der Zeile (mehrarmige Studie "
                         "oder Total-Spalte)")
            else:
                grund = ("Armnamen oder Fallzahlen stehen nicht im Kopf dieser "
                         "Tabelle (n oft nur in Table 1)")
            return ergebnis(ZAHLEN, "Die Tabelle druckt '%s', aber automatisch "
                            "nicht lesbar: %s. Zeile von Hand markieren."
                            % (z["label"][:80], grund),
                            zeile={"start": z["start"],
                                   "ende": z["start"] + len(z["zeile"])})
    if koepfe and not mit_intervention:
        namen = ", ".join(review_pruefung._armname(z) for z in koepfe[0][1:]
                          if review_pruefung._N_IM_KOPF.search(z))
        return ergebnis(ANDERE_FRAGE, "Die Arme heißen %s - keiner nennt "
                        "'%s'." % (namen or "?", (pico or {}).get("intervention")))
    if kern is not None:
        fliesstext = "\n".join(
            z for z in text.splitlines()
            if not z.lstrip().startswith("|") and not re.match(r"\s*table\b", z, re.I))
        for satz in re.split(r"(?<=[.!?])\s+|\n+", fliesstext):
            if kern.search(satz) and re.search(
                    r"\b\d+\s*(?:of\b|/|\(|patients|participants|cases|%)", satz) \
                    and re.search(r"\bgroups?\b|\barm\b|placebo|control|versus|\bvs\b",
                                  satz, re.I):
                start = text.find(satz.strip()[:80])
                return ergebnis(FLIESSTEXT, "Outcome-Zahlen stehen nur im Text: "
                                "'%s'" % " ".join(satz.split())[:180],
                                zeile=({"start": start,
                                        "ende": start + len(satz.strip())}
                                       if start >= 0 else None))
    return ergebnis(NICHTS, "Weder Tabellenzeile noch Textstelle mit "
                    "Outcome-Zahlen gefunden.")


__all__ = ["KEINE_PRIMAER", "ZAHLEN", "ANDERE_FRAGE", "FLIESSTEXT", "NICHTS",
           "RANG", "TITEL", "kern_muster", "ordne_ein"]
