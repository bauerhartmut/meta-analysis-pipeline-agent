"""Stufe 6: Evidence Verification (Auftrag §9).

Die Frage ist nicht "liest das Modell die Zahl richtig?", sondern "belegt
**diese** Quelle **diese** Zuordnung?". Geprueft wird deshalb:

1. **Woertlichkeit** — steht der Rohwert an der gespeicherten Position der
   Belegstelle? (Zelltext und Dokumenttext muessen zustimmen.)
2. **Arm** — nennt der Spaltenkopf oder das Zeilenschild diesen Arm und nicht
   den anderen?
3. **Statistik** — sagt der Kopf SD, waehrend der Kandidat SE behauptet?
4. **Zeitpunkt** — steht der behauptete Zeitpunkt in Kopf, Zeile oder Caption?
5. **Endpunkt** — beschreibt die Zeile eine Baseline-Eigenschaft (Alter,
   Geschlecht, BMI) statt des Endpunkts?
6. **Widerspruch** — gibt es mehrere belegte Stellen mit verschiedenen Werten?

Ergebnisse: ``VERIFIED``, ``REJECTED``, ``DISPUTED``,
``INSUFFICIENT_EVIDENCE`` — jeweils mit Begruendung und Beleg-IDs.

Wichtig (Auftrag §9): Ein zweiter Aufruf desselben Modells ist **kein**
unabhaengiger Nachweis. ``CombinedVerifier`` verlangt deshalb fuer ein
``VERIFIED`` sowohl den deterministischen Befund als auch — falls
konfiguriert — einen Modellbefund; laeuft kein Modell, steht das ausdruecklich
in ``checks["unabhaengigkeit"]``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Protocol

from .arm_swap import check_arm_placement
from .baseline_row import check_baseline_row
from .endpoints import caption_for, check_endpoint, row_label_for
from .evidence_index import EvidenceIndex
from .percent_mean import check_percent_mean
from .schema import FIELD_KIND, Candidate, VerificationOutcome, VerificationResult
from .semantic import classify_statistic, is_non_endpoint_row, percent_in_cell


class ModelVerifier(Protocol):
    """Modellpruefer. Bekommt Kandidat und Belegtext, gibt Begruendung."""

    name: str

    def check(self, candidate: Candidate, evidence_text: str, header: str) -> str:
        """``VERIFIED``, ``REJECTED`` oder ``INSUFFICIENT_EVIDENCE``."""


class NullModelVerifier:
    """Kein Modell konfiguriert. Wird als fehlende Unabhaengigkeit gemeldet."""

    name = "null"

    def check(self, candidate: Candidate, evidence_text: str, header: str) -> str:  # noqa: ARG002
        return VerificationOutcome.INSUFFICIENT_EVIDENCE.value


def verify(
    candidate: Candidate,
    index: EvidenceIndex,
    *,
    context: Optional[Dict[str, Any]] = None,
    endpoint_check: bool = True,
    arm_check: bool = True,
    percent_check: bool = True,
    baseline_check: bool = True,
) -> VerificationResult:
    """Deterministische Verifikation eines Kandidaten.

    ``endpoint_check`` schaltet die Endpunktpruefung (``endpoints.py``). Sie
    ist Teil der Verifikation, weil sie eine harte Entscheidung trifft: ein
    woertlich belegter Wert aus der falschen Tabelle ist kein ``FOUND``.
    ``arm_check`` schaltet die Armplatzpruefung fuer Gruppengroessen
    (``arm_swap.py``): sie fragt, ob die Zahl im Dokument beim eigenen oder
    beim anderen Arm steht. ``percent_check`` schaltet die Prozentpruefung fuer
    Mittelfelder (``percent_mean.py``): sie fragt, ob der Beleg einen Anteil
    nennt, wo das Feld einen Mittelwert verlangt. ``baseline_check`` schaltet
    die Baselinepruefung (``baseline_row.py``): sie fragt, ob die Zeile eine
    Baseline-Eigenschaft (Alter, Geschlecht, BMI) statt des Endpunkts
    beschreibt - mit dem echten Zeilenschild aus der Tabelle.
    """
    context = context or {}
    if candidate.value is None:
        return VerificationResult(
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            candidate_id=candidate.candidate_id,
            reasons=["kein_zahlenwert"],
            evidence_ids=list(candidate.evidence_ids),
        )
    if not candidate.evidence_ids:
        return VerificationResult(
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            candidate_id=candidate.candidate_id,
            reasons=["keine_belegstelle"],
            checks={"evidenz": "fehlt"},
        )

    checks: Dict[str, str] = {}
    reasons: List[str] = []
    verbatim_ids: List[str] = []
    for evidence_id in candidate.evidence_ids:
        ok, _pos = index.verbatim_ok(evidence_id, candidate.raw_value)
        if ok:
            verbatim_ids.append(evidence_id)
    if not verbatim_ids:
        return VerificationResult(
            outcome=VerificationOutcome.REJECTED,
            candidate_id=candidate.candidate_id,
            reasons=["wert_nicht_woertlich_in_der_quelle"],
            evidence_ids=list(candidate.evidence_ids),
            checks={"woertlichkeit": "fehlt"},
        )
    checks["woertlichkeit"] = "ok"
    reasons.append("woertlich")

    units = [index.get(eid) for eid in verbatim_ids]
    units = [u for u in units if u is not None]
    header_text = " ".join(u.header for u in units if u.header)
    label_text = " ".join(u.row_label for u in units if u.row_label)
    candidate.arm  # noqa: B018  (Arm bleibt Teil des Schluessels)

    own_name = str(context.get(candidate.arm) or "").strip()
    other_arm = "comparator" if candidate.arm == "intervention" else "intervention"
    other_name = str(context.get(other_arm) or "").strip()

    arm_text = f"{header_text} {label_text}".strip()
    if not arm_text:
        # Beleg aus Prosa (Methods/Results): dort steht der Arm im Satz, nicht
        # in einem Spaltenkopf. Ohne diesen Fall waere jede Gruppengroesse aus
        # "456 participants were randomised to the intervention group"
        # arm-nicht-belegt.
        arm_text = " ".join(unit.text for unit in units)
    own_match = _name_in(arm_text, own_name) or _generic_arm(arm_text, candidate.arm)
    other_match = _name_in(arm_text, other_name) or _generic_arm(arm_text, other_arm)
    if other_match and not own_match:
        return VerificationResult(
            outcome=VerificationOutcome.REJECTED,
            candidate_id=candidate.candidate_id,
            reasons=[f"spaltenkopf_gehoert_zu_{other_arm}"],
            evidence_ids=verbatim_ids,
            checks={**checks, "arm": "falscher_arm"},
        )
    if not own_match:
        checks["arm"] = "nicht_belegt"
        reasons.append("arm_nicht_belegt")
    else:
        checks["arm"] = "ok"
        reasons.append("arm")

    if arm_check and FIELD_KIND.get(candidate.field) == "group_size":
        # Der Spaltenkopf belegt den Arm nur, wenn es einen gibt. Stehen die
        # Gruppengroessen in der Prosa oder in einer Aufzaehlung, entscheidet
        # die Bindung im Dokument - und zwar gegen den eigenen Arm, wenn die
        # Zahl dort beim anderen (oder einem dritten) Arm steht.
        placement = check_arm_placement(
            candidate.value, candidate.arm, context, index,
            field_kind=FIELD_KIND.get(candidate.field, ""),
        )
        checks["armplatz"] = placement.state
        if placement.rejected:
            return VerificationResult(
                outcome=VerificationOutcome.REJECTED,
                candidate_id=candidate.candidate_id,
                reasons=["gruppengroesse_falscher_arm", placement.reason],
                evidence_ids=verbatim_ids,
                checks=checks,
            )

    if percent_check and FIELD_KIND.get(candidate.field) == "mean":
        # Ein Anteil ist kein Mittelwert. Die Pruefung urteilt nur bei einer
        # belegten Prozentbindung im Zelltext und ohne Mittelwertkennzeichnung
        # im Umfeld; sonst bleibt sie stumm.
        judgement = check_percent_mean(
            candidate.value,
            field_kind=FIELD_KIND.get(candidate.field, ""),
            text=" ".join(unit.text for unit in units),
            headers=[unit.header for unit in units],
            labels=[unit.row_label for unit in units],
            captions=[
                (index.table_objects.get(unit.table_id).caption
                 if index.table_objects.get(unit.table_id) else "")
                for unit in units
            ],
        )
        checks["prozent"] = judgement.state
        if judgement.rejected:
            return VerificationResult(
                outcome=VerificationOutcome.REJECTED,
                candidate_id=candidate.candidate_id,
                reasons=["prozentwert_ist_kein_mittelwert", judgement.reason],
                evidence_ids=verbatim_ids,
                checks=checks,
            )

    if baseline_check:
        # Die Zelle traegt als ``row_label`` oft nur das Gruppenschild der
        # Tabelle; das echte Zeilenschild steht in der Tabellenzeile. Deshalb
        # je Belegstelle pruefen und nur verwerfen, wenn **alle** Belege eine
        # Baseline-Eigenschaft beschreiben - eine passende Stelle genuegt.
        verdicts = [
            check_baseline_row(
                candidate.value,
                field_kind=FIELD_KIND.get(candidate.field, ""),
                outcome=str(context.get("outcome") or ""),
                label=row_label_for(index, unit),
            )
            for unit in units
        ]
        rejected = [verdict for verdict in verdicts if verdict.rejected]
        checks["baseline"] = (
            "baseline_eigenschaft" if verdicts and len(rejected) == len(verdicts)
            else "gemischt" if rejected
            else "endpunktzeile" if verdicts
            else "stumm"
        )
        if verdicts and len(rejected) == len(verdicts):
            return VerificationResult(
                outcome=VerificationOutcome.REJECTED,
                candidate_id=candidate.candidate_id,
                reasons=["zeile_beschreibt_baseline_eigenschaft", rejected[0].reason],
                evidence_ids=verbatim_ids,
                checks=checks,
            )

    header_stat = classify_statistic(header_text)
    if candidate.statistic == "standard_deviation" and header_stat in (
        "standard_error",
        "iqr",
        "confidence_interval",
    ):
        return VerificationResult(
            outcome=VerificationOutcome.REJECTED,
            candidate_id=candidate.candidate_id,
            reasons=[f"kopf_nennt_{header_stat}_statt_sd"],
            evidence_ids=verbatim_ids,
            checks={**checks, "statistik": "widerspruch"},
        )
    if candidate.statistic == "percentage" and not percent_in_cell(" ".join(u.text for u in units)):
        return VerificationResult(
            outcome=VerificationOutcome.REJECTED,
            candidate_id=candidate.candidate_id,
            reasons=["prozent_behauptet_ohne_prozentzeichen"],
            evidence_ids=verbatim_ids,
            checks={**checks, "statistik": "widerspruch"},
        )
    checks["statistik"] = "ok"
    reasons.append("statistik")

    if endpoint_check:
        # Urteil **je Belegstelle**, nicht ueber die Vereinigung: derselbe Wert
        # kann in einer passenden und einer unpassenden Tabelle stehen. Eine
        # Vereinigung wuerde die passende Stelle von der unpassenden
        # ueberschreiben lassen (im Pilot gemessen).
        verdicts = []
        for unit in units:
            label = row_label_for(index, unit)
            if is_non_endpoint_row(label):
                # Baseline-Zeile: eigene Fehlerklasse, unten als
                # INSUFFICIENT_EVIDENCE gefuehrt.
                continue
            verdicts.append(
                check_endpoint(
                    str(context.get("outcome") or ""),
                    caption=caption_for(index, unit),
                    row_label=label,
                    header=unit.header,
                    arm_names=(str(context.get("intervention") or ""),
                               str(context.get("comparator") or "")),
                    field_kind=FIELD_KIND.get(candidate.field, ""),
                )
            )
        if any(verdict.state == "match" for verdict in verdicts):
            checks["endpunkt"] = "match"
            reasons.append("endpunkt_belegt")
        elif any(verdict.state == "mismatch" for verdict in verdicts):
            verdict = next(v for v in verdicts if v.state == "mismatch")
            checks["endpunkt"] = "anderer_endpunkt"
            return VerificationResult(
                outcome=VerificationOutcome.REJECTED,
                candidate_id=candidate.candidate_id,
                reasons=["tabelle_beschreibt_anderen_endpunkt", verdict.reason],
                evidence_ids=verbatim_ids,
                checks=checks,
            )
        else:
            checks["endpunkt"] = "silent"

    if candidate.timepoint:
        haystack = " ".join(
            [header_text, label_text] + [u.text for u in units]
        ).lower()
        for unit in units:
            table = index.table_objects.get(unit.table_id)
            if table and table.caption:
                haystack += " " + table.caption.lower()
        if candidate.timepoint.lower() not in haystack:
            checks["zeitpunkt"] = "nicht_belegt"
            reasons.append("zeitpunkt_nicht_belegt")
        else:
            checks["zeitpunkt"] = "ok"
            reasons.append("zeitpunkt")

    values = []
    for unit in units:
        from .schema import number_value

        text = unit.text
        if candidate.arm in ("intervention", "comparator") and "(" in text:
            text = text.split("(")[0]
        value = number_value(text)
        if value is not None:
            values.append(round(value, 6))
    if len(set(values)) > 1:
        return VerificationResult(
            outcome=VerificationOutcome.DISPUTED,
            candidate_id=candidate.candidate_id,
            reasons=["mehrere_belegte_werte_verschieden"],
            evidence_ids=verbatim_ids,
            checks={**checks, "widerspruch": "disputed"},
        )
    checks["widerspruch"] = "keiner"

    if checks.get("arm") == "nicht_belegt" or checks.get("zeitpunkt") == "nicht_belegt":
        return VerificationResult(
            outcome=VerificationOutcome.INSUFFICIENT_EVIDENCE,
            candidate_id=candidate.candidate_id,
            reasons=reasons,
            evidence_ids=verbatim_ids,
            checks=checks,
        )

    return VerificationResult(
        outcome=VerificationOutcome.VERIFIED,
        candidate_id=candidate.candidate_id,
        reasons=reasons,
        evidence_ids=verbatim_ids,
        checks=checks,
    )


@dataclass
class CombinedVerifier:
    """Deterministischer Befund plus optionaler Modellbefund.

    ``VERIFIED`` nur, wenn beide zustimmen. Ohne Modell bleibt der Befund
    ``VERIFIED`` (``checks["unabhaengigkeit"] = "kein_modell"``), aber der
    Bericht kann ihn nicht als unabhaengig bestaetigt ausweisen.
    """

    model: Optional[ModelVerifier] = None

    def verify(
        self,
        candidate: Candidate,
        index: EvidenceIndex,
        context: Optional[Dict[str, Any]] = None,
        endpoint_check: bool = True,
        arm_check: bool = True,
        percent_check: bool = True,
        baseline_check: bool = True,
    ) -> VerificationResult:
        result = verify(
            candidate, index, context=context,
            endpoint_check=endpoint_check, arm_check=arm_check,
            percent_check=percent_check, baseline_check=baseline_check,
        )
        if self.model is None or result.outcome is not VerificationOutcome.VERIFIED:
            result.checks.setdefault("unabhaengigkeit", "kein_modell" if self.model is None else "nicht_geprueft")
            return result
        unit = index.get(result.evidence_ids[0]) if result.evidence_ids else None
        text = unit.text if unit else ""
        header = unit.header if unit else ""
        model_outcome = self.model.check(candidate, text, header)
        result.checks["unabhaengigkeit"] = "modell:" + model_outcome
        if model_outcome != VerificationOutcome.VERIFIED.value:
            result.outcome = VerificationOutcome(
                model_outcome if model_outcome in VerificationOutcome._value2member_map_
                else VerificationOutcome.INSUFFICIENT_EVIDENCE.value
            )
            result.reasons.append("modell_widerspricht")
        return result


def verify_all(
    candidates: Iterable[Candidate],
    index: EvidenceIndex,
    context: Optional[Dict[str, Any]] = None,
    verifier: Optional[CombinedVerifier] = None,
    endpoint_check: bool = True,
    arm_check: bool = True,
    percent_check: bool = True,
    baseline_check: bool = True,
) -> List[VerificationResult]:
    checker = verifier or CombinedVerifier()
    return [
        checker.verify(
            candidate, index, context=context,
            endpoint_check=endpoint_check, arm_check=arm_check,
            percent_check=percent_check, baseline_check=baseline_check,
        )
        for candidate in candidates
        if candidate.value is not None
    ]


def _generic_arm(text: str, arm: str) -> bool:
    """Generische Armbezeichnung im Kopf ("Intervention"/"Control")."""
    import re

    lowered = (text or "").lower()
    if arm == "intervention":
        return bool(re.search(r"\b(intervention|treatment|treated|experimental|active)\b", lowered))
    if arm == "comparator":
        return bool(re.search(r"\b(comparator|control|placebo|usual care|sham|untreated)\b", lowered))
    return False


GENERIC_ARM_WORDS = {
    "drug", "drugs", "group", "groups", "arm", "arms", "therapy",
    "treatment", "dose", "tablet", "plus", "care", "study", "trial",
}


def _name_in(text: str, name: str) -> bool:
    """Wie in ``candidates``: kein Armnachweis ueber generische Woerter."""
    import re

    lowered = (text or "").lower()
    needle = (name or "").lower().strip()
    if not needle:
        return False
    if needle in lowered:
        return True
    words = [
        word for word in re.findall(r"[a-zäöüß0-9-]+", needle)
        if len(word) >= 4 and word not in GENERIC_ARM_WORDS
    ]
    if not words:
        words = [
            word for word in re.findall(r"[a-zäöüß0-9-]+", needle)
            if len(word) >= 2 and word not in GENERIC_ARM_WORDS
        ]
    for word in words:
        if re.search(r"\b" + re.escape(word) + r"\b", lowered):
            return True
        if len(word) >= 6 and word[:6] in lowered:
            return True
    return False
