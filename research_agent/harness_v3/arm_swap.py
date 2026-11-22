"""Stufe 7c: Armplatz einer Gruppengroesse (Befund aus der R2-Messung).

Die Verifikation prueft bisher, ob der **Spaltenkopf** den richtigen Arm nennt.
Das reicht nicht: im R2-Lauf stammen 8 der 20 FP aus ``yun2024``, wo die
Gruppengroessen in einer Prosa-Aufzaehlung stehen ("basic (...; n=456), plus
(...; n=459), and control (...; n=434)") und das Modell die Zahl des einen Arms
dem anderen zuordnet. Ein Kopf, der den Arm nennt, existiert dort gar nicht.

Diese Pruefung beantwortet deshalb die Frage, die der Kopf offenlaesst:
**Steht diese Zahl im Dokument beim eigenen Arm oder beim anderen?**

Drei deterministische Quellen, in dieser Rangfolge:

1. **Basistabelle** - Spaltenkoepfe, die den Arm und die Gruppengroesse nennen
   ("Control n=434", "Basic n=459") oder eine Zeile "N" mit Zahlen je Spalte.
   Die Tabelle ist der Standardort fuer "n" (dieselbe Entscheidung wie in
   ``endpoints.check_endpoint``).
2. **Prosa** - klammergebundene Angaben "METFORMIN (...; n = 17)".
3. **Aufzaehlung** - "50, 49, and 50 patients in groups H0, H1, and H2".

Befund je Kandidat:

* ``eigener_arm``       - die Zahl ist im Dokument an den eigenen Arm gebunden.
* ``anderer_arm``       - die Zahl steht bei der Gruppengroesse des anderen Arms.
* ``dritter_arm``       - die Zahl gehoert zu einem dritten Arm (z. B. Plus,
                          wenn gefragt ist Intervention=Plus gegen Control).
* ``widerspruch``       - der eigene Arm ist gebunden, aber an eine andere Zahl.
* ``stumm``             - kein Arm ist an eine Gruppengroesse gebunden; dann
                          entscheidet diese Pruefung nicht (kein Freibrief,
                          nur keine Aussage). Ebenso stumm, wenn beide Arme auf
                          dasselbe Schild aufloesen - dann unterscheidet das
                          Dokument sie nicht.

Gebunden wird nur ueber tragende Woerter (>= 4 Zeichen, ohne Fuellwoerter aus
``endpoints.GENERIC``). Ein Kuerzel wie "PE" traegt nicht; ohne diese Grenze
band der Vergleichsarm "Usual PE and sport programmes" ein Methodenfragment
("... intervention group PE teachers (n=35)") und die echten Gruppengroessen
galten als Widerspruch (Holdout ``yun2024:158``-``163``).

Widersprechen sich Tabelle und Prosa, gewinnt die Tabelle; der Widerspruch
steht als ``quelle_konflikt`` im Befund. Genau dieser Fall ist im Korpus
gemessen: ``PMC4319071`` nennt in der Prosa basic=456/plus=459, in Tabelle 1
aber "Basic n=459"/"Plus n=456".

Die Pruefung liest kein Gold und kein Modell. Sie urteilt nur, wenn der eigene
Arm gebunden ist - lieber stumm als ein falscher Verwerfungsgrund.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dcfield
from typing import Dict, List, Optional, Sequence, Tuple

from .endpoints import GENERIC

WORD_RE = re.compile(r"[a-z0-9\u00e4\u00f6\u00fc\u00df]+")
TOLERANCE = 1e-6
# Armnamen werden ueber tragende Woerter gebunden. Ein Kuerzel wie "PE" traegt
# nicht: gemessen in ``PMC5056957``, wo "Usual PE and sport programmes" ueber
# "PE" an ein Methodenfragment gebunden wurde ("... the majority of intervention
# group PE teachers (n=35)") und die echten 459/425 dann als Widerspruch galten.
MIN_LABEL_TOKEN = 4

# Klammerbindung: "plus (basic intervention ...; n=459)".
PAREN_BINDING = re.compile(
    r"(?P<label>[^,;()\n]{1,90}?)\(\s*(?P<inner>[^()]{0,240}?)\bn\s*=\s*(?P<num>\d{1,6})\b[^()]{0,60}?\)",
    re.I,
)
# Aufzaehlung: "50, 49, and 50 patients in groups H0, H1, and H2".
# Zahlen und Armnamen werden getrennt gesucht: ein erster Treffer mit falscher
# Laenge ("149 patients, consisting of 50, ...") darf den richtigen nicht
# verschlucken.
COUNT_HEAD = re.compile(
    r"(?P<counts>\d{1,6}(?:\s*,\s*\d{1,6})*(?:\s*,?\s*and\s*\d{1,6})?)\s+"
    r"(?:patients|participants|subjects|women|men|children|infants|cases|volunteers)\b",
    re.I,
)
# Armnamen in einer Aufzaehlung sind Kurzschilder ("H0", "Group A"). Ein
# kleingeschriebenes Wort nach dem Komma ist Satzfortsetzung, kein Armname -
# deshalb ohne re.IGNORECASE und mit Grossbuchstaben/Ziffer am Wortanfang.
GROUP_TAIL = re.compile(
    r"[^.;]{0,80}?\b(?:[Gg]roups?|[Aa]rms?)\s+"
    r"(?P<labels>[A-Z0-9][A-Za-z0-9\-]{0,14}"
    r"(?:\s*(?:,\s*(?:and\s+)?|\s+and\s+)[A-Z0-9][A-Za-z0-9\-]{0,14})*)"
)
LIST_SEPARATOR = re.compile(r"\s*,\s*(?:and\s+)?|\s+and\s+", re.I)
# Spaltenkopf mit eingebetteter Groesse: "Control n=434".
HEADER_BINDING = re.compile(r"\bn\s*=\s*(?P<num>\d{1,6})", re.I)
# Zeilenschild einer Gruppengroessen-Zeile: "N", "No.", "Patients".
GROUP_ROW = re.compile(
    r"^(?:n|no\.?|number|numbers|patients|participants|subjects|women|men|"
    r"children|infants|cases|volunteers|randomi[sz]ed)$",
    re.I,
)
INTEGER_CELL = re.compile(r"^\d{1,6}$")
CLAUSE_SPLIT = re.compile(
    r"[,;:]|\b(?:and|to|with|into|assigned|randomi[sz]ed|allocated)\b", re.I
)
LEADING_ARTICLES = re.compile(r"^(?:a|an|the|and|of|to)\s+", re.I)

SOURCE_TABLE = "tabelle"
SOURCE_PROSE = "prosa"
SOURCE_LIST = "liste"


@dataclass
class ArmSize:
    """Eine im Dokument belegte Bindung Arm -> Gruppengroesse."""

    label: str
    value: float
    source: str
    descriptor: str = ""

    @property
    def key(self) -> str:
        return normalize_label(self.label)

    def to_dict(self) -> Dict[str, object]:
        return {
            "label": self.label,
            "value": self.value,
            "source": self.source,
            "descriptor": self.descriptor,
        }


@dataclass
class ArmPlacement:
    """Befund: wo im Dokument steht diese Gruppengroesse?"""

    state: str = "stumm"
    reason: str = ""
    arm: str = ""
    own_label: str = ""
    own_value: Optional[float] = None
    other_label: str = ""
    other_value: Optional[float] = None
    matched_label: str = ""
    source: str = ""
    conflict: bool = False
    candidates: List[Dict[str, object]] = dcfield(default_factory=list)

    @property
    def rejected(self) -> bool:
        return self.state in ("anderer_arm", "dritter_arm", "widerspruch")

    def to_dict(self) -> Dict[str, object]:
        return {
            "state": self.state,
            "reason": self.reason,
            "arm": self.arm,
            "own_label": self.own_label,
            "own_value": self.own_value,
            "other_label": self.other_label,
            "other_value": self.other_value,
            "matched_label": self.matched_label,
            "source": self.source,
            "conflict": self.conflict,
        }


def normalize_label(text: str) -> str:
    return " ".join(WORD_RE.findall((text or "").lower()))


def _tail_clause(text: str) -> str:
    parts = [part for part in CLAUSE_SPLIT.split(text or "") if part and part.strip()]
    tail = parts[-1].strip() if parts else (text or "").strip()
    tail = LEADING_ARTICLES.sub("", tail)
    return tail.strip(" -(")


def prose_bindings(text: str) -> List[ArmSize]:
    """Klammergebundene Gruppengroessen der Prosa, in Textreihenfolge."""
    out: List[ArmSize] = []
    for match in PAREN_BINDING.finditer(text or ""):
        label = _tail_clause(match.group("label"))
        # Tabellenzeilen stehen im Dokumenttext mit "|", Zellreste sind kein
        # Armname. Ein Schild ohne Buchstaben ("50%") bindet ebenfalls nichts.
        if not label or "|" in label or not re.search(r"[A-Za-z\u00e4\u00f6\u00fc\u00df]", label):
            continue
        inner = " ".join(match.group("inner").split())
        out.append(
            ArmSize(
                label=label,
                value=float(match.group("num")),
                source=SOURCE_PROSE,
                descriptor=f"{label} {inner}".strip(),
            )
        )
    return out


def list_bindings(text: str) -> List[ArmSize]:
    """Aufzaehlung "50, 49, and 50 patients in groups H0, H1, and H2".

    Nur wenn Zahlen und Armnamen gleich viele sind; sonst lieber nichts
    binden als falsch zuordnen.
    """
    out: List[ArmSize] = []
    haystack = text or ""
    for match in COUNT_HEAD.finditer(haystack):
        tail = GROUP_TAIL.match(haystack, match.end())
        if tail is None:
            continue
        counts = re.findall(r"\d{1,6}", match.group("counts"))
        labels = [part for part in LIST_SEPARATOR.split(tail.group("labels")) if part]
        if len(counts) != len(labels) or len(counts) < 2:
            continue
        for label, count in zip(labels, counts):
            # Bewusst ohne Satz: der Satz nennt *alle* Schilder der
            # Aufzaehlung und wuerde jede Armzuordnung gleich gut treffen.
            out.append(
                ArmSize(
                    label=label,
                    value=float(count),
                    source=SOURCE_LIST,
                    descriptor=f"{label} group",
                )
            )
    return out


def table_bindings(index) -> List[ArmSize]:
    """Gruppengroessen aus Tabellen: Kopf "Arm n=Zahl" oder Zeile "N" je Spalte."""
    out: List[ArmSize] = []
    for table in getattr(index, "table_objects", {}).values():
        header = list(table.header or [])
        if not header and table.header_rows:
            header = list(table.header_rows[-1])
        for col, text in enumerate(header):
            match = HEADER_BINDING.search(text or "")
            if not match:
                continue
            label = HEADER_BINDING.sub(" ", text or "").strip(" -|")
            if not label or "total" in label.lower():
                continue
            out.append(
                ArmSize(
                    label=label,
                    value=float(match.group("num")),
                    source=SOURCE_TABLE,
                    descriptor=f"{label} {text}".strip(),
                )
            )
        for row in table.rows:
            texts = [cell.text for cell in row]
            label_at = next(
                (position for position, text in enumerate(texts) if GROUP_ROW.match(text or "")),
                None,
            )
            if label_at is None:
                continue
            for col in range(label_at + 1, len(texts)):
                text = (texts[col] or "").strip()
                if not INTEGER_CELL.match(text):
                    continue
                head = header[col] if col < len(header) else ""
                if not head or "total" in head.lower():
                    continue
                out.append(
                    ArmSize(
                        label=head,
                        value=float(text),
                        source=SOURCE_TABLE,
                        descriptor=f"{head} {texts[label_at]} {text}",
                    )
                )
    return out


def collect_bindings(index) -> List[ArmSize]:
    """Alle Bindungen eines Dokuments, Tabelle vor Prosa vor Aufzaehlung."""
    cached = getattr(index, "_arm_size_bindings", None)
    if cached is not None:
        return cached
    bindings: List[ArmSize] = []
    bindings += table_bindings(index)
    text = getattr(index, "text", "") or ""
    bindings += prose_bindings(text)
    bindings += list_bindings(text)
    try:
        index._arm_size_bindings = bindings  # noqa: SLF001  (Cache am Index)
    except Exception:  # pragma: no cover - nur falls der Index das nicht zulaesst
        pass
    return bindings


def _strong_tokens(text: str) -> set:
    words = WORD_RE.findall((text or "").lower())
    return {
        word for word in words
        if word not in GENERIC and len(word) >= MIN_LABEL_TOKEN and not word.isdigit()
    }


def _raw_words(text: str) -> set:
    return {word for word in WORD_RE.findall((text or "").lower()) if len(word) > 1}


def resolve_label(arm_name: str, bindings: Sequence[ArmSize]) -> str:
    """Welche Bindung im Dokument ist dieser Arm?

    Zwei Wege, in dieser Reihenfolge: Wortueberlappung mit der Beschreibung
    (``plus`` -> "targeting environmental-level factors"), dann Gleichheit des
    Armnamens mit dem Kurzschild ("Control" -> ``control``). Nur ein
    eindeutiger bester Treffer zaehlt; Woerter unter ``MIN_LABEL_TOKEN`` Zeichen
    zaehlen nicht als Ueberlappung.
    """
    name = (arm_name or "").strip()
    if not name or not bindings:
        return ""
    strong_name = _strong_tokens(name)
    scores: Dict[str, int] = {}
    for binding in bindings:
        if binding.source == SOURCE_TABLE:
            continue
        shared = strong_name & _strong_tokens(f"{binding.descriptor} {binding.label}")
        if shared:
            scores[binding.key] = max(scores.get(binding.key, 0), len(shared))
    if scores:
        best = max(scores.values())
        winners = [key for key, score in scores.items() if score == best]
        if len(winners) == 1:
            return winners[0]
        return ""
    words = _raw_words(name)
    for binding in bindings:
        if binding.key and binding.key in words:
            return binding.key
    return ""


def _for_key(bindings: Sequence[ArmSize], key: str, source: str) -> Optional[ArmSize]:
    for binding in bindings:
        if binding.key == key and binding.source == source:
            return binding
    return None


def _key_counts(bindings: Sequence[ArmSize], key: str) -> List[ArmSize]:
    return [binding for binding in bindings if binding.key == key]


def check_arm_placement(
    value: Optional[float],
    arm: str,
    context: Optional[Dict[str, object]],
    index,
    *,
    field_kind: str = "group_size",
    tolerance: float = TOLERANCE,
) -> ArmPlacement:
    """Steht diese Gruppengroesse im Dokument beim eigenen Arm?"""
    if field_kind != "group_size":
        return ArmPlacement(state="stumm", reason="kein_gruppengroessenfeld", arm=arm)
    if value is None:
        return ArmPlacement(state="stumm", reason="kein_zahlenwert", arm=arm)

    context = context or {}
    bindings = collect_bindings(index)
    if not bindings:
        return ArmPlacement(state="stumm", reason="keine_gruppengroesse_im_dokument", arm=arm)

    other_arm = "comparator" if arm == "intervention" else "intervention"
    own_key = resolve_label(str(context.get(arm) or ""), bindings)
    other_key = resolve_label(str(context.get(other_arm) or ""), bindings)
    if own_key and own_key == other_key:
        # Beide Arme loesen auf dasselbe Schild auf (gemessen in ``PMC5976949``:
        # beide wurden "GDM1", weil der Vergleichsarm "normal glucose tolerance"
        # heisst). Dann unterscheidet das Dokument die Arme fuer diese Pruefung
        # nicht - und ein Urteil waere geraten.
        return ArmPlacement(
            state="stumm", reason="arme_im_dokument_nicht_unterscheidbar", arm=arm,
            own_label=own_key, candidates=[binding.to_dict() for binding in bindings[:8]],
        )
    if not own_key:
        return ArmPlacement(
            state="stumm", reason="eigener_arm_nicht_gebunden", arm=arm,
            candidates=[binding.to_dict() for binding in bindings[:8]],
        )

    own_table = _for_key(bindings, own_key, SOURCE_TABLE)
    own_prose = _for_key(bindings, own_key, SOURCE_PROSE) or _for_key(
        bindings, own_key, SOURCE_LIST
    )
    expected = own_table or own_prose
    if expected is None:
        return ArmPlacement(
            state="stumm", reason="keine_gruppengroesse_fuer_diesen_arm", arm=arm,
            own_label=own_key,
        )
    conflict = bool(
        own_table is not None and own_prose is not None
        and abs(own_table.value - own_prose.value) > tolerance
    )
    other_binding = (
        _for_key(bindings, other_key, SOURCE_TABLE) or _for_key(bindings, other_key, SOURCE_PROSE)
        or _for_key(bindings, other_key, SOURCE_LIST)
    ) if other_key else None

    placement = ArmPlacement(
        state="eigener_arm",
        reason="gruppengroesse_beim_eigenen_arm",
        arm=arm,
        own_label=expected.label,
        own_value=expected.value,
        other_label=other_binding.label if other_binding else "",
        other_value=other_binding.value if other_binding else None,
        source=expected.source,
        conflict=conflict,
        candidates=[binding.to_dict() for binding in bindings[:8]],
    )
    if abs(value - expected.value) <= tolerance:
        return placement

    # Die Zahl gehoert nicht zu diesem Arm. Wem dann?
    for binding in bindings:
        if binding.key == own_key or abs(binding.value - value) > tolerance:
            continue
        if binding.source == SOURCE_PROSE and own_table is not None:
            continue  # die Tabelle hat Vorrang; Prosa-Rest nicht als Beleg nutzen
        placement.matched_label = binding.label
        placement.source = binding.source
        if binding.key == other_key:
            placement.state = "anderer_arm"
            placement.reason = "gruppengroesse_steht_beim_anderen_arm"
        else:
            placement.state = "dritter_arm"
            placement.reason = f"gruppengroesse_gehoert_zu_drittem_arm:{binding.label}"
        return placement

    placement.state = "widerspruch"
    placement.reason = (
        "gruppengroesse_widerspricht_der_basistabelle"
        if expected.source == SOURCE_TABLE
        else "gruppengroesse_widerspricht_der_prosa"
    )
    return placement
