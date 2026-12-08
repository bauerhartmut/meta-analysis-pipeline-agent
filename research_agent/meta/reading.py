"""Deterministische Mehrfenster-Lesung und Fallzahl-Verknuepfung (Teil B).

Der Effekt-Extraktor liest heute **ein** Fenster von 24.000 Zeichen
(`extraction.TEXT_BUDGET`), gefuellt aus dem ganzen Dokument. Zwei Folgen, die
sich messen lassen (Bericht `05_mehrfenster.md`):

* Ein Dokument ueber dem Budget wird irgendwo gekuerzt. Bei S003 liegen
  Methoden (35.738-41.856) und Ergebnisse (14.516-25.479) so weit auseinander,
  dass ein Fenster nicht beide enthaelt.
* Fallzahlen stehen im Methodenteil, Effekte im Ergebnisteil. Ohne Fallzahl je
  Arm bleibt eine Effektzeile auf ihrer Rohskala (`standardize` konvertiert
  nur, was belegbar ist).

Dieses Modul schneidet deshalb nach **Abschnittsgrenzen** und liefert zwei
Fenster: Studien-Kontext (Methods/Participants) und Ergebnis. Es liest nur.

Zwei Regeln, die hier gelten und nicht verhandelbar sind:

1. **Keine Schaetzung.** Was nicht gedruckt ist, fehlt. Eine einzelne Zahl
   "300 participants per condition" wird als solche gespeichert und **nicht**
   in zwei Armzahlen zerlegt: das waere eine Annahme ueber den Vergleich.
2. **Unsicher heisst abstinieren.** Zwei verschiedene Gesamtzahlen im selben
   Dokument (S002: 10.417 und 5.198) ergeben keine Stichprobe, sondern einen
   Grund. Die Zeile bleibt NULL.

Jedes Zitat wird gegen den Text geprueft: `fulltext[start:end] == quote`.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

logger = logging.getLogger(__name__)

# Budget wie im Extraktor; die Aufteilung ist eine Leseordnung, keine Messung.
DEFAULT_BUDGET = 24000
KONTEXT_ANTEIL = 0.45

# Abschnittsschluessel, die den Studien-Kontext tragen. `participants` steht
# bei einigen Verlagen als eigener Abschnitt, `front_matter`/`introduction`
# sind der Ersatz, wenn die Abschnittskarte keinen Methodenteil kennt (S005).
KONTEXT_SCHLUESSEL = ("methods", "method", "materials_and_methods",
                      "participants", "study_design", "design")
KONTEXT_ERSATZ = ("front_matter", "introduction")

# Ergebnis-Abschnitte. Tabellen liegen bei den XML-Volltexten im Ergebnis.
ERGEBNIS_SCHLUESSEL = ("results", "results_and_discussion", "outcome_measures")

# Anzahl-Token wie im Textlayer gedruckt: "5, 198", "3, 412", "1203".
# Der Leerraum nach dem Komma kommt aus dem PDF-Textlayer, nicht aus dem
# Original - ohne ihn waeren "5, 198" zwei Zahlen (5 und 198).
_ANZAHL = r"(\d{1,3}(?:[,\s]+\d{3})+|\d+)"

# Schwach: die Zahl steht neben einem N oder einem Teilnehmerwort, ist aber
# nicht als **die** Stichprobe formuliert ("from 5 participants is missing",
# "N = 8122 observations"). Wird gelesen und als Zitat gefuehrt, aber nicht
# uebernommen.
_TOTAL_N = re.compile(r"\b[Nn]\s*=\s*" + _ANZAHL)
_TEILNEHMER = re.compile(_ANZAHL + r"\s+(?:US\s+)?(?:unique\s+)?participants\b",
                         re.I)

# Stark: die Formulierung sagt selbst, dass hier die Stichprobe steht. Nur
# diese Zahlen duerfen eine Gesamtzahl begruenden.
_STARK = (
    re.compile(r"final sample\s*(?:\(|was|of)?\s*(?:[Nn]\s*=\s*)?" + _ANZAHL,
               re.I),
    re.compile(r"sample size of\s+" + _ANZAHL, re.I),
    re.compile(r"a total of\s+" + _ANZAHL +
               r"\s+(?:[A-Za-z]+\s+){0,2}(?:participants?|respondents?)", re.I),
    re.compile(r"(?:we|authors?)\s+(?:recruited|randomi[sz]ed|enrolled)"
               r"\s+(?:a total of\s+)?" + _ANZAHL + r"\s+participants", re.I),
    re.compile(r"participants?\s*\(\s*[Nn]\s*=\s*" + _ANZAHL + r"\s*\)?", re.I),
    re.compile(r"[Nn]\s*=\s*" + _ANZAHL +
               r"\s+(?:unique\s+)?(?:participants?|respondents?)\b", re.I),
)
_PRO_ARM = re.compile(
    _ANZAHL + r"\s+(?:participants?\s+)?(?:per\s+(?:condition|arm|group)"
              r"|in\s+each\s+(?:condition|arm|group))", re.I)
# Ausdrueckliche Aufteilung auf zwei Arme ("1300 vs. 1300 participants").
_AUFTEILUNG = re.compile(
    _ANZAHL + r"\s*(?:vs\.?|versus|and)\s*" + _ANZAHL +
    r"\s*(?:participants?|per\s+(?:arm|condition|group))", re.I)


@dataclass
class Fenster:
    """Ein Lesebereich, der genau auf `text[start:end]` liegt."""

    key: str
    start: int
    end: int
    text: str
    roh_laenge: int = 0
    abgeschnitten: bool = False
    grund: str = ""

    def als_dict(self) -> dict:
        return {"key": self.key, "start": self.start, "end": self.end,
                "zeichen": len(self.text), "roh_laenge": self.roh_laenge,
                "abgeschnitten": self.abgeschnitten, "grund": self.grund}


@dataclass
class Stichprobe:
    """Eine gedruckte Fallzahl mit Belegspan."""

    art: str                 # total | per_condition | split
    n_total: Optional[int] = None
    n_treatment: Optional[int] = None
    n_control: Optional[int] = None
    quote: str = ""
    start: int = -1
    end: int = -1
    # True, wenn die Zahl an ein Teilnehmer- oder Stichprobenwort gebunden ist
    # ("5198 participants", "final sample was 1203", "sample size of 1200").
    # Eine blosse "N ="-Angabe ist schwach: sie kann jede gezaehlte Menge
    # sein und begruendet fuer sich keine Stichprobe.
    stark: bool = False

    def als_dict(self) -> dict:
        return {"art": self.art, "n_total": self.n_total,
                "n_treatment": self.n_treatment, "n_control": self.n_control,
                "quote": self.quote, "start": self.start, "end": self.end,
                "stark": self.stark}


def _zahl(token: str) -> Optional[int]:
    """'5, 198' -> 5198; alles andere -> None (nicht raten)."""
    roh = re.sub(r"[,\s]", "", token or "")
    if not roh.isdigit():
        return None
    wert = int(roh)
    return wert if 0 < wert <= 10_000_000 else None


def _schnitt_bis_absatz(text: str, start: int, ende: int) -> int:
    """Ende eines Fensters auf eine Absatzgrenze legen (nie mitten im Satz)."""
    if ende >= len(text):
        return len(text)
    rest = text[start:ende]
    grenze = max(rest.rfind("\n\n"), rest.rfind(". "), rest.rfind(".\n"))
    if grenze <= 0:
        return ende
    versatz = 2 if rest[grenze:grenze + 2] == "\n\n" else 1
    return start + grenze + versatz


def _rollen(sections: Sequence[dict]) -> Tuple[List[dict], List[dict], bool]:
    """(Kontext-Abschnitte, Ergebnis-Abschnitte, Ersatz verwendet?)."""
    if not sections:
        return [], [], False
    ergebnis = [s for s in sections
                if str(s.get("key") or "") in ERGEBNIS_SCHLUESSEL
                and not s.get("is_references")]
    kontext = [s for s in sections
               if str(s.get("key") or "") in KONTEXT_SCHLUESSEL]
    ersatz = False
    if not kontext and ergebnis:
        kontext = [s for s in sections
                   if str(s.get("key") or "") in KONTEXT_ERSATZ
                   and not s.get("is_references")]
        ersatz = bool(kontext)
    if not ergebnis:
        # Ohne Ergebnisabschnitt traegt die Karte keine Fenster: dann bleibt
        # es beim ganzen Dokument. Ein Kopfbereich-Fenster waere hier eine
        # Kuerzung ohne Grund (S002: Karte kennt nur abstract/conclusion).
        return [], [], False
    return kontext, ergebnis, ersatz


def fenster(text: str, sections: Optional[Sequence[dict]] = None,
            budget: int = DEFAULT_BUDGET) -> List[Fenster]:
    """Zwei Lesebereiche: Studien-Kontext und Ergebnis.

    Ohne Abschnittskarte bleibt es bei einem Fenster ueber das ganze Dokument
    (altes Verhalten) - mit `grund`, damit der Bericht den Unterschied
    ausweisen kann.
    """
    body = text or ""
    if budget <= 0:
        budget = DEFAULT_BUDGET
    kontext, ergebnis, ersatz = _rollen(list(sections or []))
    if not kontext and not ergebnis:
        return [Fenster(key="full_text", start=0, end=min(len(body), budget),
                        text=body[:budget], roh_laenge=len(body),
                        abgeschnitten=len(body) > budget,
                        grund="keine Abschnittskarte: ein Fenster ueber das "
                              "ganze Dokument")]

    aus: List[Fenster] = []
    for key, gruppe, anteil, grund in (
            ("context", kontext, KONTEXT_ANTEIL,
             "Ersatz: kein Methodenabschnitt, Kopfbereich gelesen" if ersatz
             else ""),
            ("results", ergebnis, 1.0 - KONTEXT_ANTEIL, "")):
        if not gruppe:
            continue
        start = min(int(s.get("start", 0)) for s in gruppe)
        ende = max(int(s.get("end", 0)) for s in gruppe)
        roh = max(0, ende - start)
        soll = int(budget * anteil)
        if roh > soll:
            stelle = _schnitt_bis_absatz(body, start, start + soll)
            aus.append(Fenster(key=key, start=start, end=stelle,
                               text=body[start:stelle], roh_laenge=roh,
                               abgeschnitten=True,
                               grund=grund + ("; " if grund else "") +
                               "Budget %d von %d Zeichen" % (soll, roh)))
        else:
            aus.append(Fenster(key=key, start=start, end=ende,
                               text=body[start:ende], roh_laenge=roh,
                               abgeschnitten=False, grund=grund))
    return aus


def kontext_fenster(text: str, sections: Optional[Sequence[dict]] = None,
                    budget: int = DEFAULT_BUDGET) -> Optional[Fenster]:
    for f in fenster(text, sections, budget):
        if f.key in ("context", "full_text"):
            return f
    return None


def _satz_span(text: str, stelle: int) -> Tuple[str, int, int]:
    """Der Satz um `stelle`, mit einem Span, der genau auf das Zitat passt."""
    from .arm_text import split_sentences

    for start, ende, satz in split_sentences(text):
        if start <= stelle < ende:
            roh = text[start:ende]
            links = len(roh) - len(roh.lstrip())
            rechts = len(roh.rstrip())
            if rechts <= links:
                return "", -1, -1
            return roh.strip(), start + links, start + rechts
    return "", -1, -1


def read_sample_mentions(text: str, start: int = 0,
                         end: Optional[int] = None) -> List[Stichprobe]:
    """Alle gedruckten Fallzahlen im Bereich, jede mit verifiziertem Zitat.

    Reihenfolge im Text, Dubletten (gleiche Stelle, gleiche Zahl) entfernt.
    Eine Zahl ausserhalb des Bereichs zaehlt nicht: gelesen wird das Fenster.
    """
    body = text or ""
    von = max(0, int(start))
    bis = len(body) if end is None else min(len(body), int(end))
    ausschnitt = body[von:bis]
    gefunden: Dict[Tuple[int, str], Stichprobe] = {}

    def merke(art: str, treffer, gruppen: Sequence[int], stark: bool):
        tokens = [_zahl(treffer.group(i)) for i in gruppen]
        if not tokens or tokens[0] is None:
            return
        stelle = von + treffer.start()
        quote, q_start, q_ende = _satz_span(body, stelle)
        if not quote or body[q_start:q_ende] != quote:
            return
        schluessel = (q_start, art + ":" + ",".join(str(t) for t in tokens))
        if schluessel in gefunden:
            # Ein schwacher Treffer macht einen starken nicht schwaecher.
            gefunden[schluessel].stark = gefunden[schluessel].stark or stark
            return
        if art == "split":
            if len(tokens) < 2 or tokens[1] is None:
                return
            gefunden[schluessel] = Stichprobe(
                art=art, n_treatment=tokens[0], n_control=tokens[1],
                n_total=(tokens[0] + tokens[1]), quote=quote,
                start=q_start, end=q_ende, stark=stark)
        else:
            gefunden[schluessel] = Stichprobe(
                art=art, n_total=tokens[0], quote=quote,
                start=q_start, end=q_ende, stark=stark)

    for treffer in _AUFTEILUNG.finditer(ausschnitt):
        merke("split", treffer, (1, 2), True)
    for treffer in _PRO_ARM.finditer(ausschnitt):
        merke("per_condition", treffer, (1,), True)
    for muster in _STARK:
        for treffer in muster.finditer(ausschnitt):
            merke("total", treffer, (1,), True)
    for treffer in _TOTAL_N.finditer(ausschnitt):
        merke("total", treffer, (1,), False)
    for treffer in _TEILNEHMER.finditer(ausschnitt):
        merke("total", treffer, (1,), False)

    return sorted(gefunden.values(), key=lambda s: (s.start, s.art))


def study_sample(text: str, sections: Optional[Sequence[dict]] = None,
                 budget: int = DEFAULT_BUDGET) -> dict:
    """Was das Kontextfenster ueber die Stichprobe sagt - oder warum nichts.

    Ergebnis ist immer ein Dict mit `n_total`, `n_treatment`, `n_control`,
    `n_per_condition`, den Zitaten und einem `grund`, wenn abgestanden wird.
    `n_per_condition` ist **keine** Armzahl: aus einer Zahl pro Bedingung zwei
    Arme zu machen, waere eine Annahme ueber den Vergleich.
    """
    f = kontext_fenster(text, sections, budget)
    if f is None:
        return {"n_total": None, "n_treatment": None, "n_control": None,
                "n_per_condition": None, "zitate": [], "fenster": None,
                "grund": "kein Kontextfenster"}
    treffer = read_sample_mentions(text, f.start, f.end)
    # Nur an Teilnehmer-/Stichprobenwort gebundene Zahlen begruenden eine
    # Gesamtzahl. Eine blosse "N ="-Angabe ist eine gezaehlte Menge, keine
    # Stichprobe - sie wird als Zitat gefuehrt, aber nicht uebernommen.
    totals = {t.n_total for t in treffer
              if t.art == "total" and t.n_total and t.stark}
    schwach = {t.n_total for t in treffer
               if t.art == "total" and t.n_total and not t.stark}
    pro_arm = [t for t in treffer if t.art == "per_condition"]
    splits = [t for t in treffer if t.art == "split"]
    gruende: List[str] = []

    n_total = None
    if len(totals) == 1:
        n_total = totals.pop()
    elif len(totals) > 1:
        gruende.append(
            "mehrere Gesamtzahlen im Kontextfenster (%s)"
            % ", ".join(str(v) for v in sorted(totals)))
    elif schwach:
        gruende.append(
            "nur schwache N-Angaben ohne Teilnehmerwort (%s)"
            % ", ".join(str(v) for v in sorted(schwach))
            if len(schwach) > 1 else
            "nur eine schwache N-Angabe ohne Teilnehmerwort (%s)"
            % ", ".join(str(v) for v in sorted(schwach)))
    if not treffer:
        gruende.append("keine Fallzahl im Kontextfenster")

    n_treatment = n_control = None
    if len(splits) == 1:
        n_treatment, n_control = splits[0].n_treatment, splits[0].n_control
    elif len(splits) > 1:
        gruende.append("mehrere Armaufteilungen (%d)" % len(splits))

    n_pro_arm = None
    if len(pro_arm) == 1:
        n_pro_arm = pro_arm[0].n_total
    elif len(pro_arm) > 1:
        werte = {p.n_total for p in pro_arm}
        if len(werte) == 1:
            n_pro_arm = werte.pop()
        else:
            gruende.append("mehrere Zahlen pro Bedingung (%s)"
                           % ", ".join(str(v) for v in sorted(werte)))

    return {
        "n_total": n_total, "n_treatment": n_treatment,
        "n_control": n_control, "n_per_condition": n_pro_arm,
        "zitate": [t.als_dict() for t in treffer],
        "fenster": f.als_dict(),
        "grund": "; ".join(gruende),
    }


def vererbungs_gate(studie: dict, zeilen: Sequence[dict],
                    studien_pro_quelle: int = 1,
                    quellen_der_studie: int = 1) -> dict:
    """Darf die Stichprobe dieser Studie auf ihre Effektzeilen?

    Erlaubt nur, wenn **alle** Bedingungen belegt sind:

    * genau eine Studie fuer die Quelle und genau eine Quelle fuer die Studie -
      sonst ist "die Stichprobe dieser Zeile" nicht bestimmt;
    * beide Armzahlen gedruckt (`n_treatment` und `n_control`, aus einer
      ausdruecklichen Aufteilung, nicht aus einer Zahl pro Bedingung);
    * ein verifiziertes Zitat als Beleg;
    * keine Zeile traegt schon eine andere Armzahl (Widerspruch = abstinieren).
    """
    gruende: List[str] = []
    if studien_pro_quelle > 1:
        gruende.append("%d Studien teilen sich diese Quelle" % studien_pro_quelle)
    if quellen_der_studie > 1:
        gruende.append("%d Quellen gehoeren zu dieser Studie"
                       % quellen_der_studie)
    nt, nc = studie.get("n_treatment"), studie.get("n_control")
    if not nt or not nc:
        gruende.append("keine gedruckte Armaufteilung")
    quote = str(studie.get("n_quote") or "")
    if not quote:
        gruende.append("kein Zitatbeleg fuer die Fallzahl")
    for zeile in zeilen:
        alt_t = zeile.get("n_treatment")
        alt_c = zeile.get("n_control")
        if alt_t or alt_c:
            if nt and alt_t and int(alt_t) != int(nt):
                gruende.append("Zeile %s traegt schon n_treatment=%s"
                               % (zeile.get("id", "?"), alt_t))
                break
            if nc and alt_c and int(alt_c) != int(nc):
                gruende.append("Zeile %s traegt schon n_control=%s"
                               % (zeile.get("id", "?"), alt_c))
                break
    return {"erlaubt": not gruende, "gruende": gruende,
            "n_treatment": nt if not gruende else None,
            "n_control": nc if not gruende else None,
            "zeilen": [z.get("id") for z in zeilen]}


def inherit_arm_counts(db, study_id: str, dry_run: bool = True) -> dict:
    """Verebt die Stichprobe einer Studie an ihre Effektzeilen (mit Gate).

    Schreibt nur, was `vererbungs_gate` erlaubt, und nur in Zeilen ohne
    Armzahl. Die Herkunft steht in `meta_studies` (`n_quote` +
    `n_quote_start`/`n_quote_end`), nicht als Zahl ohne Beleg: die Studie ist
    die Eigentuemerin der Stichprobe, die Effektzeile erbt sie.
    """
    from .studies import get_study_sample

    studie = get_study_sample(db, study_id) or {}
    source_id = str(studie.get("source_id") or "")
    zeilen = [dict(r) for r in db.get_study_effects(source_id=source_id)] \
        if source_id else []
    with db._conn() as conn:
        studien = conn.execute(
            "SELECT COUNT(*) FROM meta_publications WHERE source_id = ?",
            (source_id,)).fetchone()[0] if source_id else 0
        quellen = conn.execute(
            "SELECT COUNT(DISTINCT source_id) FROM meta_publications "
            "WHERE study_id = ?", (study_id,)).fetchone()[0]
    gate = vererbungs_gate(studie, zeilen, int(studien or 1),
                           int(quellen or 1))
    geschrieben = 0
    if gate["erlaubt"] and not dry_run:
        with db._conn() as conn:
            for zeile in zeilen:
                if zeile.get("n_treatment") or zeile.get("n_control"):
                    continue
                conn.execute(
                    "UPDATE study_effects SET n_treatment = ?, n_control = ? "
                    "WHERE id = ? AND COALESCE(n_treatment, 0) = 0 "
                    "AND COALESCE(n_control, 0) = 0",
                    (gate["n_treatment"], gate["n_control"], zeile["id"]))
                geschrieben += 1
    return {"studie": study_id, "quelle": source_id,
            "zeilen": len(zeilen), "gate": gate, "geschrieben": geschrieben,
            "dry_run": bool(dry_run)}
