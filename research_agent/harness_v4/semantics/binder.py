"""Binder: Kandidat plus Dokumentkontext -> semantische Zuordnung.

Regeln, in dieser Reihenfolge und ohne Modell:

1. **Arm** aus Kopf/Zeile, sonst Satz, sonst Abschnittsueberschrift, sonst
   Tabellenunterschrift. Nennt eine Quelle beide Arme, ist die Zuordnung
   ``ambiguous`` - nicht die erste Zeile gewinnt.
2. **Statistik** aus der Zellrolle (``1/2`` Mittelwert, ``2/2`` Streuung bei
   ``SD``-Kopf), sonst aus dem expliziten Kopf, sonst aus den Hypothesen.
   Prozent ist keine Zielgroesse und bleibt ``unresolved``.
3. **Zeitpunkt** aus Kopf/Zeile/Satz (``baseline``, ``week 12``, ``follow-up``);
   Baseline und Follow-up werden getrennt, nicht zusammengefasst.
4. **Population** und **Einheit** nur, wenn sie woertlich dastehen.
5. **Endpunkt** ueber die Begriffe des Record-Kontexts; ein fehlender Treffer
   verhindert die Feldzuordnung nicht, wird aber ausgewiesen.

Feld = Arm + Statistik. Ohne Arm oder Statistik gibt es kein Feld.
"""

from __future__ import annotations

import re
from typing import Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple

from ...harness_v3.schema import FIELD_KIND, FIELDS
from ..candidates.models import Candidate
from ..models import DocumentModel
from ..retrieval.expansion import expand_query, tokens
from .models import Assignment

# Enger als das Retrieval-Lexikon und mit Wortgrenzen: "standard deviation"
# enthaelt "standard", "controlled" enthaelt "control" - beides darf keinen
# Arm vergeben. "active" und "usual" sind ohne "care" zu mehrdeutig.
BINDER_ARM_TERMS = {
    "intervention": {
        "intervention", "treatment", "treated", "experimental", "verum",
        "supplement", "supplemented", "drug", "cooling", "hypothermia",
    },
    "comparator": {
        "comparator", "comparison", "control", "placebo", "sham", "untreated",
        "usual care", "standard care", "no treatment",
    },
}

STATISTIC_TO_SUFFIX = {"group_size": "group_size", "events": "events",
                       "mean": "mean", "sd": "standard_deviation"}
STATISTIC_ALIASES = {"standard_deviation": "sd", "sd": "sd", "mean": "mean",
                     "events": "events", "group_size": "group_size"}

STATISTIC_RE = {
    "mean": re.compile(r"\b(?:mean|average)\b", re.I),
    "sd": re.compile(r"\b(?:sd|s\.d\.?|standard deviation)\b|±", re.I),
    "events": re.compile(r"\b(?:events?|cases?|deaths?|responders?)\b", re.I),
    "group_size": re.compile(r"(?<![a-z])n\s*(?:=|:|\()|\b(?:patients|participants|subjects)\b", re.I),
}

TIMEPOINT_RE = re.compile(
    r"\b(baseline|follow-?up|end\s+of\s+treatment|"
    r"(?:week|weeks|month|months|day|days|year|years|hour|hours)\s*\d+)\b",
    re.I,
)
TIMEPOINT_KIND_RE = {
    "change": re.compile(
        r"\b(change|changes|changed|difference|delta|mean change|"
        r"change from baseline)\b",
        re.I,
    ),
    "baseline": re.compile(
        r"\b(baseline|pre-?treatment|before treatment|week\s*0|day\s*0|"
        r"at entry|initial)\b",
        re.I,
    ),
    "follow_up": re.compile(
        r"\b(follow-?up|post-?treatment|after treatment|end\s+of\s+treatment|"
        r"(?:week|weeks|month|months|day|days|year|years|hour|hours)\s*\d+)\b",
        re.I,
    ),
}
POPULATION_RE = re.compile(
    r"\b(adults?|children|infants?|adolescents?|elderly|patients?|participants?|"
    r"women|men|subjects?)\b",
    re.I,
)
UNIT_RE = re.compile(
    r"(?<![\w.])(%|mg/dl|mg|kg/m2|kg/m²|kg|mmhg|cm|mmol/l|points?|units?|"
    r"weeks?|days?|hours?|years?)(?![\w])",
    re.I,
)


class Binder:
    """Bindet Kandidaten eines Dokuments an den Record-Kontext."""

    def __init__(self, document: DocumentModel, record: Dict[str, Any]) -> None:
        self.document = document
        self.record = record
        context = record.get("context") or {}
        self.outcome = str(context.get("outcome") or "")
        self.outcome_terms = set(expand_query(self.outcome).terms) if self.outcome else set()
        self.outcome_type = str(context.get("outcome_type") or "")
        self.arm_names = {
            "intervention": str(context.get("intervention") or "").lower(),
            "comparator": str(context.get("comparator") or "").lower(),
        }
        self.arm_aliases = self._build_arm_aliases()

    # ------------------------------------------------------------- Aliasse
    _GENERIC_ARM_WORDS = {
        "intervention", "interventions", "comparator", "comparison", "control",
        "treatment", "treated", "therapy", "group", "groups", "patients",
        "participants", "subjects", "study", "trial", "randomised",
        "randomized", "versus", "against", "plus", "with", "without",
        "targeting", "factors", "processes", "level", "levels", "care",
        "standard", "usual", "dose", "daily", "placebo", "sham",
    }

    def _build_arm_aliases(self) -> Dict[str, Set[str]]:
        """Unterscheidende Woerter aus den Armnamen des Records.

        Nur Begriffe, die im Namen eines Arms vorkommen und im anderen nicht.
        Generische Woerter (``intervention``, ``control``, ``group`` ...) sind
        ausgeschlossen, damit "intervention group" keinen Arm vergibt. Volle
        Namen mit Sonderzeichen werden nicht woertlich gematcht, nur ihre
        unterscheidenden Bestandteile.
        """
        aliases: Dict[str, Set[str]] = {"intervention": set(), "comparator": set()}
        for arm, name in self.arm_names.items():
            if not name:
                continue
            tokens = re.findall(r"[a-z][a-z\-]{3,}", name)
            aliases[arm] |= {
                token for token in tokens
                if token not in self._GENERIC_ARM_WORDS
            }
        shared = aliases["intervention"] & aliases["comparator"]
        aliases["intervention"] -= shared
        aliases["comparator"] -= shared
        return aliases

    # -------------------------------------------------------------- Quellen
    _LABEL_STOPWORDS = {
        "mean", "median", "sd", "se", "ci", "value", "values", "score",
        "scores", "change", "baseline", "follow", "up", "week", "weeks",
        "month", "months", "day", "days", "year", "years", "total", "n",
        "no", "not", "and", "or", "of", "the", "in", "at", "to", "for",
        "with", "without", "per", "group", "groups", "patients", "participants",
    }

    def _is_arm_label(self, text: str) -> bool:
        """Kurze, benennende Beschriftung - keine Beschreibung.

        Aliasse duerfen nur greifen, wenn der Kopf/die Zeile wie eine
        Armbezeichnung aussieht: hoechstens sechs Inhaltswoerter, keine
        Satzzeichen-Kette und keine Zahlen. Fliesstext und lange
        Beschreibungen bleiben beim allgemeinen Lexikon.
        """
        lowered = (text or "").lower()
        if not lowered.strip() or len(lowered) > 80:
            return False
        if re.search(r"[.;:!?]", lowered):
            return False
        words = [
            word for word in re.findall(r"[a-z][a-z\-]*", lowered)
            if word not in self._LABEL_STOPWORDS and len(word) > 2
        ]
        return 0 < len(words) <= 6

    def _arms_in(self, text: str, use_alias: bool = False) -> Set[str]:
        lowered = (text or "").lower()
        # Ein unterscheidender Record-Alias schlaegt das allgemeine Lexikon:
        # "Mild-cooling" ist der Comparator, auch wenn "cooling" allein im
        # Lexikon als Intervention steht. Aliasse gelten nur fuer kurze,
        # benennende Kopf-/Zeilenbeschriftungen, nicht fuer Beschreibungen.
        if use_alias and self._is_arm_label(text):
            aliased: Set[str] = set()
            for arm, aliases in self.arm_aliases.items():
                if any(re.search(rf"\b{re.escape(alias)}\b", lowered) for alias in aliases):
                    aliased.add(arm)
            if aliased:
                return aliased
        found: Set[str] = set()
        for arm, terms in BINDER_ARM_TERMS.items():
            if any(re.search(rf"\b{re.escape(term)}\b", lowered) for term in terms):
                found.add(arm)
        return found

    def _texts(self, candidate: Candidate) -> List[Tuple[str, str]]:
        context = candidate.context
        texts = [
            # Kopf und Zeile getrennt: "Completed treatment" in der Zeile ist
            # kein Arm, wenn der Kopf die Gruppe schon nennt.
            ("kopf", str(context.get("header") or "")),
            ("zeile", str(context.get("row_label") or "")),
            ("satz", str(context.get("sentence") or "")),
            ("abschnitt", str(context.get("section") or "")),
            ("bildunterschrift", str(context.get("caption") or "")),
        ]
        return [(label, text) for label, text in texts if text]

    def _arm(self, candidate: Candidate) -> Tuple[str, str, List[str]]:
        """(Arm, Regel, Alternativen)."""
        for label, text in self._texts(candidate):
            arms = self._arms_in(text, use_alias=label in ("kopf", "zeile"))
            if len(arms) == 1:
                return next(iter(arms)), f"arm_aus_{label}", []
            if len(arms) > 1:
                return "", f"mehrere_arme_im_{label}", sorted(arms)
        table_arm = self._n_over_n_arm(candidate)
        if table_arm:
            return table_arm, "arm_aus_tabellenkontext", []
        hypothesis_arms = {
            hypothesis.arm for hypothesis in candidate.hypotheses if hypothesis.arm
        }
        if len(hypothesis_arms) == 1:
            return next(iter(hypothesis_arms)), "arm_aus_hypothese", []
        if len(hypothesis_arms) > 1:
            return "", "mehrere_arme_in_hypothesen", sorted(hypothesis_arms)
        return "", "arm_fehlt", []

    # ----------------------------------------------------------- Statistik
    def _n_over_n_arm(self, candidate: Candidate) -> str:
        """Arm aus Caption oder einer separaten Kopfzeile bei n/N-Tabellen.

        Der spaltenspezifische Kopfpfad enthaelt oft nur Zeitpunkt und
        Groessenart ("SD48W, n/N (%)"). Nennt die Caption oder eine andere
        Kopfzeile genau einen Arm, ist das eine lokale, belegte Quelle; nennt
        sie beide, bleibt die Zuordnung offen.
        """
        header = str(candidate.context.get("header") or "")
        is_n_over_n = (
            str(candidate.context.get("value_type") or "") == "n_over_N"
            or "n/n" in header.lower()
        )
        if not is_n_over_n:
            return ""
        table_id = str(candidate.context.get("table_id") or "")
        table = self.document.table(table_id) if table_id else None
        if table is None:
            return ""
        texts = [str(candidate.context.get("caption") or ""), table.caption]
        texts += [" | ".join(str(cell) for cell in row) for row in table.header_rows]
        found: Set[str] = set()
        for text in texts:
            if text.strip():
                found |= self._arms_in(text, use_alias=True)
        return next(iter(found)) if len(found) == 1 else ""

    def _statistic(self, candidate: Candidate) -> Tuple[str, str, List[str]]:
        declared = str(candidate.context.get("declared") or "")
        if declared == "group_size":
            # Aus dem Tabellenkopf ausgewiesene Gruppengroesse ("N = 40").
            return "group_size", "kopfangabe_gruppengroesse", []
        value_type = str(candidate.context.get("value_type") or "")
        if value_type in ("n_over_N", "count"):
            return "events", "werttyp_zaehler", []
        if value_type == "derived_count":
            return "events", "werttyp_abgeleiteter_zaehler", []
        if value_type in ("percentage", "proportion", "rate"):
            return "percentage", "werttyp_prozent", []
        header = str(candidate.context.get("header") or "")
        if re.search(r"\bp\s*[-\u2010\u2011 ]?value\b|\bp\s*[=<>]", header, re.I):
            # p-Werte sind keine Zielgroesse, auch wenn "value" im Kopf steht.
            return "p_value", "kopf_nennt_p_wert", []
        row_label = str(candidate.context.get("row_label") or "")
        sentence = str(candidate.context.get("sentence") or "")
        role = str(candidate.context.get("cell_number") or "")
        header_stats = {kind for kind, pattern in STATISTIC_RE.items() if pattern.search(header)}
        if re.search(r"n\s*=\s*\d+", header, re.I):
            # "Intervention (N = 40)" ist eine Gruppenangabe im Kopf, keine
            # Zellbedeutung. Die Zahl 40 steht im Kopf, nicht in der Zelle.
            header_stats.discard("group_size")
        row_stats = {kind for kind, pattern in STATISTIC_RE.items() if pattern.search(row_label)}

        index = 0
        if role and "/" in role:
            try:
                index = int(role.split("/")[0])
            except ValueError:
                index = 0
        # Zellrolle entscheidet vor Text: "68.3 (23.4)" in einer SD-Spalte.
        if index == 2 and "sd" in (header_stats | row_stats):
            return "sd", "zellrolle_zweite_zahl", []
        if (
            index in (0, 1)
            and (header_stats | row_stats) == {"mean", "sd"}
            and re.search(r"mean\s*\(|\(\s*s\.?d|±", f"{header} {row_label}", re.I)
        ):
            # "Mean (SD)" mit einer Zahl oder als erste von zwei: Mittelwert.
            # Getrennte Spalten "Mean / SD" bleiben mehrdeutig.
            return "mean", "mittelwert_mit_streuung", []
        if len(row_stats) == 1:
            # Die Zeile benennt die Groesse ("Mean change", "n", "Events"),
            # der Kopf oft nur die Gruppe ("Intervention (N = 40)").
            return next(iter(row_stats)), "zeile_nennt_genau_eine_art", []
        percent_header = "%" in header or "percent" in header.lower()
        if index == 2 and percent_header:
            return "percentage", "zellrolle_prozent", []
        if index in (0, 1) and percent_header and "sd" in header_stats and "mean" not in header_stats:
            # "Intervention (N = 40) % (SD)": die Zelle ist der Mittelwert in
            # Prozent, nicht die Gruppengroesse aus dem Kopf - auch wenn die
            # Zelle nur eine Zahl enthaelt und keine Rolle traegt.
            return "mean", "prozentkopf_mittelwert", []
        if index == 1 and header_stats:
            if "mean" in header_stats:
                return "mean", "kopf_nennt_mittelwert", []
            if "events" in header_stats:
                return "events", "kopf_nennt_ereignisse", []
            if "group_size" in header_stats:
                return "group_size", "kopf_nennt_gruppengroesse", []
            if "sd" in header_stats:
                return "sd", "kopf_nennt_streuung", []
        if index == 1 and percent_header and re.search(r"(?<![a-z])n\s*\(", header):
            # "n (%)": erste Zahl ist die Anzahl, zweite der Anteil.
            if self.outcome_type == "binary":
                return "events", "kopf_n_mit_prozent_ereignisse", []
            return "group_size", "kopf_n_mit_prozent_anzahl", []

        explicit = {kind for kind, pattern in STATISTIC_RE.items() if pattern.search(header)}
        if len(explicit) == 1:
            return next(iter(explicit)), "kopf_nennt_genau_eine_art", []
        if explicit == {"mean", "sd"} and re.search(r"mean\s*\(\s*s\.?d\.?\s*\)", header, re.I):
            # "Mean (SD)": der Wert ist der Mittelwert, die Streuung steht in
            # Klammern - bei nur einer Zahl ist das die einzige Lesart.
            return "mean", "kopf_mittelwert_mit_streuung", []
        if len(explicit) > 1:
            return "", "mehrere_arten_im_kopf", sorted(explicit)

        sentence_stats = {kind for kind, pattern in STATISTIC_RE.items() if pattern.search(sentence)}
        if len(sentence_stats) == 1:
            return next(iter(sentence_stats)), "satz_nennt_genau_eine_art", []
        if len(sentence_stats) > 1:
            return "", "mehrere_arten_im_satz", sorted(sentence_stats)

        hypothesis_stats = {
            STATISTIC_ALIASES.get(hypothesis.statistic, hypothesis.statistic)
            for hypothesis in candidate.hypotheses if hypothesis.statistic
        }
        if len(hypothesis_stats) == 1:
            return next(iter(hypothesis_stats)), "statistik_aus_hypothese", []
        if len(hypothesis_stats) > 1:
            return "", "mehrere_statistiken", sorted(hypothesis_stats)
        if "%" in str(candidate.value_raw):
            return "percentage", "wert_ist_prozent", []
        return "", "statistik_fehlt", []

    # ------------------------------------------------------------ Kontext
    def _timepoint(self, candidate: Candidate) -> str:
        for hypothesis in candidate.hypotheses:
            if hypothesis.timepoint:
                return hypothesis.timepoint.lower()
        joined = " ".join(text for _, text in self._texts(candidate))
        match = TIMEPOINT_RE.search(joined)
        return match.group(1).lower().replace("-", " ") if match else ""

    def _timepoint_kind(self, candidate: Candidate) -> str:
        """Baseline, Follow-up und Change getrennt - nie zusammengefasst."""
        parts = [
            str(candidate.context.get("row_label") or ""),
            str(candidate.context.get("header") or ""),
            str(candidate.context.get("caption") or ""),
            str(candidate.context.get("sentence") or ""),
        ]
        joined = " ".join(part for part in parts if part)
        for kind in ("change", "baseline", "follow_up"):
            if TIMEPOINT_KIND_RE[kind].search(joined):
                return kind
        return ""

    def _population(self, candidate: Candidate) -> str:
        joined = " ".join(text for _, text in self._texts(candidate))
        match = POPULATION_RE.search(joined)
        return match.group(1).lower() if match else ""

    def _unit(self, candidate: Candidate) -> str:
        header = str(candidate.context.get("header") or "")
        match = UNIT_RE.search(header)
        if match:
            return match.group(1).lower()
        match = UNIT_RE.search(str(candidate.unit_raw or ""))
        if match:
            return match.group(1).lower()
        match = UNIT_RE.search(str(candidate.context.get("sentence") or ""))
        return match.group(1).lower() if match else ""

    def _endpoint_texts(self, candidate: Candidate) -> List[Tuple[str, str]]:
        """Lokale Endpunktstellen - Zeile vor Kopf, keine globale Sektion.

        Fuer Tabellen zaehlt die Zeile selbst (inklusive eingerueckter
        Unterzeilen), die Caption und der spaltenspezifische Kopfpfad. Die
        Abschnittsueberschrift ist keine lokale Aussage und darf eine
        Zeilenbezeichnung nicht ueberschreiben.
        """
        context = candidate.context
        row = str(context.get("row_label") or "")
        if context.get("table_id"):
            texts = [
                ("zeile", row),
                ("bildunterschrift", str(context.get("caption") or "")),
                ("kopf", str(context.get("header") or "")),
            ]
            if not row.strip():
                # Ohne lokale Zeilenbezeichnung ist die Abschnittsueberschrift
                # die einzige Stelle; sie darf aber keine Zeile ueberschreiben.
                texts.append(("abschnitt", str(context.get("section") or "")))
        else:
            texts = [(label, text) for label, text in self._texts(candidate)
                     if label in ("satz", "zeile", "bildunterschrift")]
            if not any(text.strip() for _, text in texts):
                texts.append(("abschnitt", str(context.get("section") or "")))
        return [(label, text) for label, text in texts if text]

    def _terms_in(self, text: str) -> Set[str]:
        return self.outcome_terms & {token.lower() for token in tokens(text)}

    def _endpoint_match(self, candidate: Candidate) -> bool:
        if not self.outcome_terms:
            return False
        return any(self._terms_in(text) for _, text in self._endpoint_texts(candidate))

    def _outcome_overlap(self, candidate: Candidate) -> int:
        """Wie viele Endpunktbegriffe stehen in der lokalen Tabellenzeile?

        Nur Tabellenkandidaten zaehlen: Die Belegschwelle der Aufloesung stuetzt
        sich auf Zeile plus Caption plus spaltenspezifischen Kopfpfad. Fuer
        Prosa bleibt der satzinterne Nachweis die Evidenz, nicht der
        Abschnittskontext.
        """
        if not self.outcome_terms or not candidate.context.get("table_id"):
            return 0
        found: Set[str] = set()
        for _, text in self._endpoint_texts(candidate):
            found |= self._terms_in(text)
        return len(found)

    # --------------------------------------------------------------- binden
    def bind(self, candidate: Candidate) -> Assignment:
        arm, arm_rule, arm_alternatives = self._arm(candidate)
        statistic, stat_rule, stat_alternatives = self._statistic(candidate)
        endpoint_match = self._endpoint_match(candidate)
        timepoint = self._timepoint(candidate)
        population = self._population(candidate)
        unit = self._unit(candidate)

        assignment = Assignment(
            candidate_id=candidate.candidate_id,
            document_id=candidate.document_id,
            record_id=candidate.record_id,
            value=candidate.value_normalized,
            arm=arm,
            endpoint=self.outcome if endpoint_match else "",
            endpoint_match=endpoint_match,
            outcome_overlap=self._outcome_overlap(candidate),
            outcome_terms_count=len(self.outcome_terms),
            declared=str(candidate.context.get("declared") or ""),
            timepoint=timepoint,
            timepoint_kind=self._timepoint_kind(candidate),
            population=population,
            statistic=statistic,
            unit=unit,
            source_refs=list(candidate.source_refs),
            generation_paths=list(candidate.generation_paths or [candidate.generation_path]),
        )

        if statistic == "events" and self.outcome_type and self.outcome_type != "binary":
            # Ein Zaehler ist nur bei einem binären Endpunkt eine Zielgroesse.
            # Sonst wuerde jeder Prozentwert einer kontinuierlichen Studie als
            # Ereignis ausgegeben.
            assignment.status = "ambiguous"
            assignment.reason = "ereignis_ohne_binaeren_endpunkt"
            assignment.rule = stat_rule
            return assignment
        if statistic in ("percentage", "p_value"):
            assignment.status = "unresolved"
            assignment.reason = (
                "prozent_ist_keine_zielgroesse"
                if statistic == "percentage" else "p_wert_ist_keine_zielgroesse"
            )
            assignment.rule = stat_rule
            return assignment
        if not statistic:
            assignment.status = "ambiguous" if stat_alternatives else "unresolved"
            assignment.reason = stat_rule
            assignment.alternatives = [
                f"{candidate_arm}_{STATISTIC_TO_SUFFIX[stat]}"
                for stat in stat_alternatives
                for candidate_arm in ([arm] if arm else ["intervention", "comparator"])
                if stat in STATISTIC_TO_SUFFIX
            ]
            assignment.rule = stat_rule
            return assignment
        if not arm:
            assignment.status = "ambiguous" if arm_alternatives else "unresolved"
            assignment.reason = arm_rule
            assignment.alternatives = [
                f"{candidate_arm}_{STATISTIC_TO_SUFFIX[statistic]}"
                for candidate_arm in arm_alternatives
            ] if arm_alternatives else []
            assignment.rule = f"{arm_rule}+{stat_rule}"
            return assignment

        assignment.field = f"{arm}_{STATISTIC_TO_SUFFIX[statistic]}"
        assignment.status = "resolved"
        assignment.rule = f"{arm_rule}+{stat_rule}"
        reasons = [] if endpoint_match else ["endpunkt_unbekannt"]
        if not timepoint:
            reasons.append("zeitpunkt_unbekannt")
        if not population:
            reasons.append("population_unbekannt")
        assignment.reason = ",".join(reasons)
        return assignment


def bind_candidates(
    document: DocumentModel, record: Dict[str, Any], candidates: Sequence[Candidate]
) -> List[Assignment]:
    binder = Binder(document, record)
    return [binder.bind(candidate) for candidate in candidates]
