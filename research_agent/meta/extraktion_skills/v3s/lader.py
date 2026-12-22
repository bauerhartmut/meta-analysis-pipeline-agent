"""Prompt der Version 3 mit Skill und die eine Rueckfrage. Standard: aus; dann kommen die bisherigen Nachrichten als dasselbe Objekt zurueck."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Sequence

from ..dokument import Dokument
from ..v2 import pruefung as v2
from ..v3 import auswertung
from ..v3 import lader as v3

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
RUECKFRAGE = [
    ("so nicht in der Tabelle gedruckt", "At least one of your labels is not printed in table {t} in this form: {x}. Copy each label character by character from the row or column, including abbreviations and footnote letters."),
    ("die Beschriftungen kreuzen sich in keiner Zelle", "No cell of table {t} belongs to both of your labels. Check whether the two variables are correlated with each other in this table, or only with other variables."),
    ("die Beschriftungen passen zu mehreren Zellen", "Your labels fit several cells of table {t}. Add the printed label that selects exactly one of them, such as a group or a measurement time, or answer \"unclear\" if the task does not say which one."),
    ("passt nur ohne die weitere Beschriftung", "With your other_labels no cell of table {t} fits. Give in other_labels only labels printed directly at the row or column of the cell."),
    ("beide Beschriftungen stehen nur in der Überschrift", "Both of your labels are only in the caption of table {t}. Give the label of the row or column for at least one variable."),
    ("die Tabelle ist nicht als Korrelationstabelle erkennbar", "Table {t} is not a correlation table the program can read. If the coefficient is printed in the text, give paragraph, quote and coefficient."),
    ("vielleicht nur ein Teilwert", "The cell at your labels may be a subscale or part score. The task asks for total scores."),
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


def rueckfrage(ergebnis: Dict, antwort: str) -> Optional[str]:
    """Text der einen Rueckfrage, nur bei `offen`, sonst None. Nennt den Grund des Codes, nie einen Wert oder eine Zelle."""
    if ergebnis.get("zustand") != "offen":
        return None
    grund = str(ergebnis.get("grund") or "")
    k = (v2.lies(antwort) or {}).get("correlation")
    ort = k.get("location") if isinstance(k, dict) else None
    tabelle = str(ort.get("table") or "") if isinstance(ort, dict) else ""
    for anfang, satz in RUECKFRAGE:
        if grund.startswith(anfang):
            return satz.format(t=tabelle or "you named", x=_genannt(ort, grund)) + "\n\n" + SCHLUSS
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
    e1 = auswertung.lies(d, erste, variable_a, variable_b)
    if zweite_antwort is None or rueckfrage(e1, erste) is None:
        return {**e1, "runde": 1}
    e2 = auswertung.lies(d, zweite_antwort, variable_a, variable_b)
    return {**e1, "runde": 1, "zweite_technisch": True} if e2["zustand"] == "technisch" else {**e2, "runde": 2, "erster_grund": e1["grund"]}
