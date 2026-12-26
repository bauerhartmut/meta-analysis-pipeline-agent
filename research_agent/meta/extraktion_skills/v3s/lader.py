"""Prompt der Version 3 mit Skill und die eine Rueckfrage. Standard: aus; dann kommen die bisherigen Nachrichten als dasselbe Objekt zurueck."""
from __future__ import annotations

import copy
import dataclasses
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Sequence

from ..dokument import Dokument
from ..v2 import pruefung as v2
from ..v3 import ablesen, auswertung
from ..v3 import lader as v3
from . import aufbau, zuordnung

SKILL = Path(__file__).with_name("finden.md")


@dataclass(frozen=True)
class Einstellung:
    """Nur ein ausdrueckliches `aktiv=True` im Code schaltet Version 3 mit Skill ein."""
    aktiv: bool = False


def anweisung() -> str:
    return v3.anweisung() + "\n\n" + SKILL.read_text(encoding="utf-8").replace("\r\n", "\n").strip()


def pruefsumme() -> str:
    return hashlib.sha256(anweisung().encode("utf-8")).hexdigest()


def nachrichten(bisher: Sequence[Dict], dokument: Dokument, variable_a: str, variable_b: str, welle: str = "",
                einstellung: Einstellung = Einstellung()) -> Sequence[Dict]:
    if einstellung.aktiv is not True:
        return bisher
    erste = v3.nachrichten([], dokument, variable_a, variable_b, welle, einstellung=v3.Einstellung(aktiv=True))
    return [{"role": "system", "content": anweisung()}, *erste[1:]]


# Gruende des Codes, in Saetze fuer das Modell uebersetzt. Kein Satz nennt einen Wert, eine Zeile oder eine Spalte.
# Ohne Satz und damit ohne Rueckfrage bleiben: leere Zelle, unlesbare Zelle, verschiedene Haelften, Fussnotenziffer,
# ungefragt anderer Wert. Dort hat das Modell die Stelle getroffen; eine Rueckfrage wuerde nur zum Raten draengen.
VERDACHT = "eine andere gedruckte Beschriftung passt besser zur Frage"
FEHLT = "die gefragte Variable kommt in der Arbeit nicht vor"      # ohne Rueckfrage
RUECKFRAGE = [
    ("so nicht in der Tabelle gedruckt", "At least one of your labels is not printed in table {t} in this form: {x}. Copy each label character by character from the row or column, including abbreviations and footnote letters."),
    ("die Beschriftungen kreuzen sich in keiner Zelle", "No cell of table {t} belongs to both of your labels. Check whether the two variables are correlated with each other in this table, or only with other variables."),
    ("die Beschriftungen passen zu mehreren Zellen", "Your labels fit several cells of table {t}. Add the printed label that selects exactly one of them, such as a group or a measurement time, or answer \"unclear\" if the task does not say which one."),
    ("passt nur ohne die weitere Beschriftung", "With your other_labels no cell of table {t} fits. Give in other_labels only labels printed directly at the row or column of the cell."),
    ("beide Beschriftungen stehen nur in der Überschrift", "Both of your labels are only in the caption of table {t}. Give the label of the row or column for at least one variable."),
    ("die Tabelle ist nicht als Korrelationstabelle erkennbar", "Table {t} is not a correlation table the program can read. If the coefficient is printed in the text, give paragraph, quote and coefficient."),
    ("vielleicht nur ein Teilwert", "The cell at your labels may be a subscale or part score. The task asks for total scores."),
    (VERDACHT, "Table {t} also prints the label {x}, which is closer to a variable of the task than one of your labels. Check in the methods which label is the variable the task names."),
    ("keine Beschriftung genannt", "For table {t} you gave no label. Give the printed label of each variable, or null only for a variable named in the caption."),
    ("beide Beschriftungen sind gleich", "Both of your labels are the same. Give a different printed label for each variable."),
    ("Tabelle ", "The table you named does not exist. Use the table numbers of the document view."),
    ("Beschriftungen haben nicht die verlangte Form", "label_a and label_b must be text or null, other_labels a list of texts."),
    ("keine Fundstelle genannt", "Your answer \"found\" names no location."),
    ("Koeffizient fehlt", "Your quote or coefficient was not found at that paragraph. Copy the quote word for word and give the coefficient exactly as printed in it."),
    ("Status fehlt", "The field status is missing or unknown."),
]
SCHLUSS = ("Search once more following the steps above. \"not_reported\" and \"unclear\" are correct answers if the paper does not print exactly this coefficient. "
           "Answer with the complete JSON object again.")


# Nur bei diesen Gruenden wird noch einmal gelesen. Was Version 3 schon liest, bleibt unberuehrt.
UEBER_AUFBAU = ("so nicht in der Tabelle gedruckt", "die Beschriftungen kreuzen sich in keiner Zelle", "die Zelle ist leer",
                "in der Zelle steht kein eindeutiger Koeffizient", "ungewöhnlich viele Nachkommastellen")


def _ueber_aufbau(d: Dokument, t, x: Dict, variable_a: str, variable_b: str):
    """(Dokument, Ergebnis, Weg), wenn genau eine gefuellte Zelle passt, sonst None. Zwei Wege: dieselbe Tabelle ohne Intervalle und ohne blosse
    Nummern als weitere Beschriftung; dann mit Spalten, die der Aufbau der Matrix benennt. Jede Nummer muss zur gefundenen Zelle passen."""
    x = copy.deepcopy(x)
    ort, nummern = x["correlation"]["location"], []
    if isinstance(ort.get("other_labels"), list) and all(isinstance(y, str) for y in ort["other_labels"]):
        ort["other_labels"], nummern = aufbau.nummern_trennen(ort["other_labels"])
    kurz = aufbau.ohne_intervalle(t)
    zu = aufbau.zuordnung(kurz)

    def versuch(tabelle, weg):
        neu = dataclasses.replace(d, tabellen={**d.tabellen, t.kennung: tabelle})
        e = auswertung.lies(neu, json.dumps(x, ensure_ascii=False), variable_a, variable_b)
        passt = e["zustand"] == "gelesen" and (e.get("stelle") or {}).get("tabelle") and all(aufbau.nummern_passen(t, zu, z, nummern) for z in e["stelle"]["zellen"][:1])
        return (neu, e, weg) if passt else None
    if (nummern or kurz.gitter != t.gitter) and (r := versuch(kurz, "ohne Intervall oder bloße Nummer gelesen")):
        return r
    if not zu:
        return None
    for n in ("label_a", "label_b"):
        ort[n] = aufbau.als_zeile(kurz, zu, ort.get(n))
    if isinstance(ort.get("other_labels"), list):
        ort["other_labels"] = [aufbau.als_zeile(kurz, zu, y) for y in ort["other_labels"]]
    return versuch(aufbau.benenne(kurz, zu), "Spalte über den Aufbau der Matrix benannt")


def lies(d: Dokument, antwort: str, variable_a: str, variable_b: str) -> Dict:
    """Wie `auswertung.lies` der Version 3, dazu drei Schritte: gekuerzte Beschriftungen eindeutig ergaenzen, Spalten einer
    Matrix ueber ihren Aufbau benennen, wenn Version 3 keine gefuellte Zelle findet, und pruefen, ob die gelesene Zelle zur Frage passt. Ist eine andere Beschriftung naeher an der Frage
    oder kommt eine gefragte Variable bei unbelegter Zuordnung in der Arbeit gar nicht vor, wird aus `gelesen` `offen`.
    `zuordnung`: "belegt", "unbelegt" (kein gemeinsames Wort, auch nicht ueber ein erklaertes Kuerzel) oder None."""
    x = v2.lies(antwort)
    k = x.get("correlation") if x else None
    ort = k.get("location") if isinstance(k, dict) else None
    t = d.tabellen.get(str(ort.get("table") or "")) if isinstance(ort, dict) else None
    if t:
        x = copy.deepcopy(x)
        ort = x["correlation"]["location"]
        for n in ("label_a", "label_b"):
            if isinstance(ort.get(n), str):
                ort[n] = zuordnung.ergaenze(t, ort[n])
        antwort = json.dumps(x, ensure_ascii=False)
    e = {**auswertung.lies(d, antwort, variable_a, variable_b), "zuordnung": None}
    if t and e["zustand"] == "offen" and str(e["grund"]).startswith(UEBER_AUFBAU) and (r := _ueber_aufbau(d, t, x, variable_a, variable_b)):
        d, neu, weg = r
        e.update(neu, grund=f"{neu['grund']}; {weg}")
    stelle = e.get("stelle") or {}
    if e["zustand"] == "gelesen" and stelle.get("tabelle"):
        lesung = ablesen.Lesung(ablesen.GELESEN, "", stelle["tabelle"], e["wert"], [tuple(z) for z in stelle["zellen"]])
        naeher, belegt = zuordnung.besser(d, lesung, variable_a, variable_b)
        e["zuordnung"] = "belegt" if belegt else "unbelegt"
        fehlt = [v for v in (variable_a, variable_b) if zuordnung.fehlt_ganz(v, d)] if not naeher and not belegt else []
        if naeher or fehlt:
            form = copy.deepcopy(e["form_v2"])
            form["correlation"].update(status="unclear", coefficient=None, location=None)
            e.update(zustand="offen", wert=None, stelle=None, grund=f"{VERDACHT}: {naeher}" if naeher else f"{FEHLT}: {'; '.join(fehlt)}", form_v2=form)
    return e


def _stellen(d: Dokument, kandidaten: Sequence[Dict]) -> str:
    """Tabelle und Beschriftungen der Stellen, die der Code bei einer Enthaltung sieht. Ohne Wert, ohne Koordinaten."""
    aus = []
    for k in kandidaten:
        t = d.tabellen[k["tabelle"]]
        z, s = k["zellen"][0]
        aus.append(f'table {k["tabelle"]}: "{" / ".join(v2.zeilenname(t, z))}" and "{" / ".join(ablesen.spalten(t)[0][s])}"')
    return "; ".join(dict.fromkeys(aus))


def rueckfrage(d: Dokument, ergebnis: Dict, antwort: str) -> Optional[str]:
    """Text der einen Rueckfrage bei `offen` und `fraglich`, sonst None. Nennt gedruckte Beschriftungen, nie einen Wert oder eine Zelle."""
    if ergebnis.get("zustand") == "fraglich" and ergebnis.get("kandidaten"):
        return (f"You abstained, but the program sees labels that may be the two variables: {_stellen(d, ergebnis['kandidaten'])}. "
                "Check in the methods whether they are the measures the task names. If they are not, keep your answer.\n\n" + SCHLUSS)
    if ergebnis.get("zustand") != "offen":
        return None
    grund = str(ergebnis.get("grund") or "")
    k = (v2.lies(antwort) or {}).get("correlation")
    ort = k.get("location") if isinstance(k, dict) else None
    tabelle = str(ort.get("table") or "") if isinstance(ort, dict) else ""
    for anfang, satz in RUECKFRAGE:
        if grund.startswith(anfang):
            return satz.format(t=tabelle or "you named", x='"' + grund.split(": ", 1)[1] + '"' if anfang == VERDACHT else _genannt(ort, grund)) + "\n\n" + SCHLUSS
    return None


def _genannt(ort, grund: str) -> str:
    """Die Beschriftungen aus der Antwort selbst, die der Grund nennt, vollstaendig und in Anfuehrungszeichen. Nie aus dem Grund herausgeschnitten."""
    if not isinstance(ort, dict):
        return ""
    weitere = ort.get("other_labels") if isinstance(ort.get("other_labels"), list) else []
    namen = [x for x in (ort.get("label_a"), ort.get("label_b"), *weitere) if isinstance(x, str) and x.strip()]
    rest = grund.split(":", 1)[1] if ":" in grund else ""
    return ", ".join(f'"{x.strip()}"' for x in dict.fromkeys(namen) if x.strip() in rest)


def zweite(erste: Sequence[Dict], antwort: str, frage: str) -> list:
    """Nachrichten der Rueckfrage: das erste Gespraech, die erste Antwort unveraendert, dann die Rueckfrage."""
    return [*erste, {"role": "assistant", "content": antwort}, {"role": "user", "content": frage}]


def ergebnis(d: Dokument, variable_a: str, variable_b: str, erste: str, zweite_antwort: Optional[str] = None) -> Dict:
    """Ergebnis nach hoechstens einer Rueckfrage. Gilt die zweite Antwort nicht (technisch), bleibt das erste Ergebnis.
    Beide Antworten bleiben unveraendert; `runde` sagt, welche zaehlt."""
    e1 = lies(d, erste, variable_a, variable_b)
    if zweite_antwort is None or rueckfrage(d, e1, erste) is None:
        return {**e1, "runde": 1}
    e2 = lies(d, zweite_antwort, variable_a, variable_b)
    return {**e1, "runde": 1, "zweite_technisch": True} if e2["zustand"] == "technisch" else {**e2, "runde": 2, "erster_grund": e1["grund"]}
