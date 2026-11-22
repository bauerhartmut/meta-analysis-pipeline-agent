"""Modellgestuetzte Kandidatenextraktion fuer den v3-Pfad (Varianten C-E).

Der Offline-Pfad von v3 endet bei der Tabellenheuristik. Dieses Modul macht
den einen Schritt, der bisher fehlte: es ruft ein Modell **einmal je Record**
und legt die Antwort als Datei ab. Danach laeuft die Pipeline deterministisch
ueber die gespeicherten Antworten weiter - dieselbe Verifikation, dieselbe
Endpunktpruefung, dieselben Regeln wie im Offline-Pfad.

Drei Eigenschaften sind Absicht:

1. **Kein Gold im Prompt.** Die Anfrage besteht aus ``context``,
   ``timepoint.target`` und woertlichen Belegstellen aus dem Evidenzindex.
   Goldwerte werden hier nirgends gelesen.
2. **Eine Antwort je Record, replaybar.** ``answers.jsonl`` traegt Antwort,
   Prompt-Hash, Beleg-IDs, Modellname, Tokens und Laufzeit. Ein zweiter Lauf
   ist damit nicht noetig, und jede Zahl der Auswertung ist nachrechenbar.
3. **Keine freie Zahl.** Ein Kandidat entsteht nur mit einer Beleg-ID, die im
   Index existiert. Ob der Wert dort woertlich steht, entscheidet danach die
   Verifikation - nicht dieses Modul.

Warum ein eigener Chat-Client statt ``LLMEngine``: die Engine ist ein
geschuetzter Kernbaustein (``.gitignore``, Abschnitt Kernbausteine). Sie setzt
für TUDaGPT fest ``reasoning_effort: "none"``, und GLM 5.3 denkt dabei weiter:
gemessen wurden 1 500 bis 6 000 Reasoning-Tokens, bis der Deckel erreicht war
und ``content`` leer blieb. Mit ``reasoning_effort: "low"`` liefert dasselbe
Modell 0 Reasoning-Tokens und die JSON-Antwort in 258 Tokens. Diese
Einstellung gehoert deshalb in den v3-Pfad, nicht in die geteilte Engine.

Der Lauf ist ausdruecklich eine Freigabeentscheidung (Kosten, Rate-Limit);
deshalb gibt es keinen Standardaufruf aus der Offline-CLI.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
from collections import Counter
from dataclasses import dataclass, field as dcfield
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .evaluation import (
    attribute_accuracy,
    document_split,
    evidence_metrics,
    score_cells,
)
from .evidence_index import EvidenceIndex
from .pipeline import load_document, run_pipeline
from .retrieval import retrieve_record
from .schema import (
    FIELDS,
    Candidate,
    CandidateState,
    UnitKind,
    number_value,
)

DEFAULT_MODEL = "gwdg/glm-5.3"
DEFAULT_REASONING_EFFORT = "low"

MAX_EVIDENCE_UNITS = 24
MAX_EVIDENCE_CHARS = 9000
HITS_PER_FIELD = 4
HITS_PER_QUERY = 10
# Belegauswahl: Zellen vor Zeilen vor Fussnoten vor Prosa. Das Retrieval
# bewertet Abschnitte hoch (viele Tokens, grosse Ueberlappung); ohne diese
# Ordnung bestand der Prompt gemessen zu 60 % aus Prosa, obwohl das Dokument
# hunderte numerische Zellen hat.
KIND_ORDER = {
    UnitKind.TABLE_CELL: 0,
    UnitKind.TABLE_ROW: 1,
    UnitKind.FOOTNOTE: 2,
    UnitKind.PARAGRAPH: 3,
    UnitKind.SECTION: 4,
}
# Mit ``reasoning_effort: "low"`` braucht eine Antwort rund 300 Tokens. Der
# Deckel ist eine NOTBREMSE, keine Zielgroesse: er verhindert, dass ein
# Ausreisser stundenlang laeuft.
MAX_ANSWER_TOKENS = 2000

FIELD_MEANING: Dict[str, str] = {
    "intervention_group_size": "Gruppengroesse des Interventionsarms (Anzahl Personen)",
    "intervention_events": "Ereignisse im Interventionsarm (Anzahl)",
    "intervention_mean": "Mittelwert des Endpunkts im Interventionsarm",
    "intervention_standard_deviation": "Standardabweichung im Interventionsarm",
    "comparator_group_size": "Gruppengroesse des Vergleichsarms (Anzahl Personen)",
    "comparator_events": "Ereignisse im Vergleichsarm (Anzahl)",
    "comparator_mean": "Mittelwert des Endpunkts im Vergleichsarm",
    "comparator_standard_deviation": "Standardabweichung im Vergleichsarm",
}

STATISTIC_CHOICES = (
    "arithmetic_mean", "median", "standard_deviation", "standard_error",
    "iqr", "confidence_interval", "event_count", "count", "percentage",
)

SYSTEM_PROMPT = (
    "Du extrahierst Zahlen aus klinischen Studienberichten. Es gelten vier Regeln:\n"
    "1. Lies einen Wert nur, wenn er in einer der Belegstellen woertlich steht. "
    "Rechne nicht, runde nicht, konvertiere keine Einheit.\n"
    "2. Jede Zelle nennt die Beleg-ID, aus der sie gelesen wurde. Nenne die "
    "genaueste Stelle (Zelle vor Zeile vor Tabelle).\n"
    "3. Passt keine Belegstelle, laesst du das Feld weg. Rate nicht, fuelle nicht auf.\n"
    "4. Antworte ausschliesslich mit dem JSON-Objekt, ohne Erklaerung und ohne Codeblock."
)


@dataclass
class PromptBundle:
    record_id: str
    document_id: str
    messages: List[Dict[str, str]]
    evidence_ids: List[str] = dcfield(default_factory=list)
    prompt_sha: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "record_id": self.record_id,
            "document_id": self.document_id,
            "prompt_sha": self.prompt_sha,
            "evidence_ids": self.evidence_ids,
            "messages": self.messages,
        }


def _label(index: EvidenceIndex, unit) -> str:
    from .endpoints import row_label_for

    return row_label_for(index, unit)


def _caption(index: EvidenceIndex, unit) -> str:
    from .endpoints import caption_for

    return caption_for(index, unit)


def evidence_bundle(
    index: EvidenceIndex,
    retrieval: Dict[str, Any],
    *,
    per_field: int = HITS_PER_FIELD,
    max_units: int = MAX_EVIDENCE_UNITS,
    max_chars: int = MAX_EVIDENCE_CHARS,
) -> Tuple[List[str], List[str]]:
    """Woertliche Belegstellen fuer den Prompt, ohne Gold.

    Genommen werden die besten Fundstellen je Feld, die eine Zahl tragen.
    Eine ganze Tabelle nennt weder Zeile noch Arm und taugt als Beleg nicht;
    sie wird uebersprungen. Doppelte Stellen erscheinen einmal, die Reihenfolge
    ist deterministisch.
    """
    lines: List[str] = []
    ids: List[str] = []
    total = 0
    for field_name in FIELDS:
        result = retrieval.get(field_name)
        if result is None:
            continue
        ranked = sorted(
            result.hits,
            key=lambda hit: (
                KIND_ORDER.get(
                    getattr(index.get(hit.evidence_id), "kind", UnitKind.SECTION), 9
                ),
                -hit.relevance,
                hit.evidence_id,
            ),
        )
        taken = 0
        for hit in ranked:
            if taken >= per_field or len(ids) >= max_units:
                break
            if hit.evidence_id in ids:
                continue
            unit = index.get(hit.evidence_id)
            if unit is None or number_value(unit.text) is None:
                continue
            if unit.kind is UnitKind.TABLE:
                continue
            line = (
                f"[{hit.evidence_id}] tabelle={_caption(index, unit)!r} "
                f"kopf={unit.header!r} zeile={_label(index, unit)!r} "
                f"text={unit.text!r}"
            )
            if total + len(line) > max_chars:
                break
            lines.append(line)
            ids.append(hit.evidence_id)
            total += len(line)
            taken += 1
    return lines, ids


def build_messages(
    record: Dict[str, Any],
    index: EvidenceIndex,
    retrieval: Dict[str, Any],
) -> PromptBundle:
    """Anfrage aus Record-Metadaten und Fundstellen. Liest kein Gold."""
    context = record.get("context") or {}
    target = str((record.get("timepoint") or {}).get("target") or "")
    if "not stated" in target.lower():
        target = ""
    lines, ids = evidence_bundle(index, retrieval)
    user_lines = [
        f"Endpunkt: {str(context.get('outcome') or '').strip() or 'nicht angegeben'}",
        f"Endpunkttyp: {str(context.get('outcome_type') or '').strip() or 'nicht angegeben'}",
        f"Interventionsarm: {str(context.get('intervention') or '').strip() or 'nicht angegeben'}",
        f"Vergleichsarm: {str(context.get('comparator') or '').strip() or 'nicht angegeben'}",
        f"Zeitpunkt: {target or 'nicht angegeben'}",
        "",
        "Felder (field = Bedeutung):",
    ]
    user_lines += [f"- {name} = {meaning}" for name, meaning in FIELD_MEANING.items()]
    user_lines += ["", "Belegstellen:"]
    if lines:
        user_lines += lines
    else:
        user_lines.append("(keine Fundstelle mit Zahl)")
    user_lines += [
        "",
        "Antworte genau in dieser Form:",
        '{"cells":[{"field":"intervention_mean","raw_value":"128.4",'
        '"evidence_id":"PMC123_table_02_cell_03_02",'
        '"statistic":"arithmetic_mean","timepoint":"week 12"}]}',
        "raw_value exakt wie im Text (Komma oder Punkt wie dort). statistic aus: "
        + ", ".join(STATISTIC_CHOICES) + ". timepoint nur, wenn er in Kopf, Zeile "
        'oder Tabellenbeschriftung steht, sonst "".',
    ]
    user = "\n".join(user_lines)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user},
    ]
    return PromptBundle(
        record_id=str(record.get("record_id") or ""),
        document_id=str((record.get("document") or {}).get("id") or ""),
        messages=messages,
        evidence_ids=ids,
        prompt_sha=hashlib.sha256(user.encode("utf-8")).hexdigest(),
    )


def candidates_from_answer(
    record: Dict[str, Any], answer: Any, index: EvidenceIndex
) -> List[Candidate]:
    """Modellantwort -> Kandidaten. Ohne gueltige Beleg-ID kein Kandidat."""
    entries = None
    if isinstance(answer, dict):
        entries = answer.get("cells")
        if entries is None and isinstance(answer.get("rows"), list):
            entries = answer.get("rows")
    elif isinstance(answer, list):
        entries = answer
    if not isinstance(entries, list):
        return []

    record_id = str(record.get("record_id") or "")
    document_id = str((record.get("document") or {}).get("id") or "")
    out: List[Candidate] = []
    for position, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        field_name = str(entry.get("field") or "").strip()
        if field_name not in FIELDS:
            continue
        evidence_id = str(entry.get("evidence_id") or "").strip()
        unit = index.get(evidence_id) if evidence_id else None
        if unit is None:
            continue
        raw = entry.get("raw_value")
        if raw is None:
            raw = entry.get("value")
        raw_text = "" if raw is None else str(raw).strip()
        value = number_value(raw_text)
        if value is None:
            continue
        statistic = str(entry.get("statistic") or "").strip()
        if statistic not in STATISTIC_CHOICES:
            statistic = ""
        arm = "intervention" if field_name.startswith("intervention") else "comparator"
        out.append(
            Candidate(
                candidate_id=f"{record_id}:{field_name}:model:{position:03d}",
                document_id=document_id,
                record_id=record_id,
                raw_value=raw_text,
                value=value,
                field=field_name,
                arm=arm,
                timepoint=str(entry.get("timepoint") or "").strip(),
                statistic=statistic,
                source_type="model",
                evidence_ids=[evidence_id],
                state=CandidateState.FOUND,
                note="modell",
            )
        )
    return out


class ReplayCandidateExtractor:
    """Liest gespeicherte Modellantworten und erzeugt daraus Kandidaten.

    Ein Modellaufruf je Record reicht: ``extract`` wird von der Pipeline achtmal
    (je Feld) aufgerufen, die Auswertung der Antwort passiert aber einmal.
    """

    name = "replay"

    def __init__(self, answers: Dict[str, Any]) -> None:
        self.answers = answers
        self._cache: Dict[str, List[Candidate]] = {}
        self.seen_records: List[str] = []

    def extract(self, record, field_name, hit_ids, index) -> List[Candidate]:  # noqa: ARG002
        record_id = str(record.get("record_id") or "")
        if record_id not in self._cache:
            self.seen_records.append(record_id)
            self._cache[record_id] = candidates_from_answer(
                record, self.answers.get(record_id), index
            )
        return [c for c in self._cache[record_id] if c.field == field_name]


def _strip_fence(text: str) -> str:
    value = (text or "").strip()
    if not value.startswith("```"):
        return value
    lines = value.splitlines()
    if lines and lines[0].lstrip().startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _close_truncated(text: str) -> Optional[str]:
    """Schliesst ein am Token-Deckel abgeschnittenes JSON-Objekt."""
    start = min([i for i in (text.find("{"), text.find("[")) if i >= 0], default=-1)
    if start < 0:
        return None
    body = text[start:]
    stack: List[str] = []
    in_string = escaped = False
    for char in body:
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
            continue
        if in_string:
            if char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char in "{[":
            stack.append(char)
        elif char in "}]" and stack:
            stack.pop()
    if not stack and not in_string:
        return None
    closers = "".join("}" if char == "{" else "]" for char in reversed(stack))
    attempt = body + ('"' if in_string else "") + closers
    try:
        json.loads(attempt)
        return attempt
    except json.JSONDecodeError:
        return None


def parse_json_reply(raw: str) -> Any:
    """JSON aus einer Modellantwort, ohne zweiten Netzaufruf."""
    if not raw or raw.startswith("[ERROR:"):
        return None
    text = _strip_fence(raw)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for pattern in (r"\{[\s\S]*\}", r"\[[\s\S]*\]"):
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    repaired = _close_truncated(text)
    if repaired is not None:
        try:
            return json.loads(repaired)
        except json.JSONDecodeError:
            pass
    return None


class TudaChatClient:
    """Minimaler Chat-Client fuer den TUDaGPT-Endpunkt (OpenAI-kompatibel).

    Bewusst klein: eine Anfrage, sichtbare Wiederholung, exakte Usage. Er
    ersetzt die geschuetzte ``LLMEngine`` nur in diesem Messpfad, damit
    ``reasoning_effort`` gesetzt werden kann, ohne den geteilten Kern zu
    veraendern.
    """

    MAX_ATTEMPTS = 3
    BASE_DELAY = 4.0

    def __init__(self) -> None:
        from ..config import get_config

        config = get_config()
        self.backend = getattr(config, "llm_backend", "")
        self.base = (getattr(config, "tudagpt_api_base", "") or "").rstrip("/")
        self.key = getattr(config, "tudagpt_api_key", "")
        self._session = None

    def _check(self) -> None:
        if self.backend != "tudagpt":
            raise RuntimeError(
                "Der v3-Modelllauf ist fuer den TUDaGPT-Backendpfad gebaut "
                f"(LLM_BACKEND={self.backend!r}). Kein Aufruf gestartet."
            )
        if not self.base or not self.key:
            raise RuntimeError("TUDAGPT_API_BASE oder TUDAGPT_API_KEY fehlt; kein Aufruf gestartet.")

    async def _ensure_session(self):
        import aiohttp

        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=300, connect=30)
            )
        return self._session

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()

    async def chat(
        self,
        messages: Sequence[Dict[str, str]],
        *,
        model: str,
        temperature: float = 0.0,
        max_tokens: int = MAX_ANSWER_TOKENS,
        reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    ) -> Dict[str, Any]:
        """Eine Chat-Antwort mit Usage. Wiederholt nur 429/5xx."""
        self._check()
        payload = {
            "model": model,
            "messages": list(messages),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
            "response_format": {"type": "json_object"},
            "reasoning_effort": reasoning_effort,
        }
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"}
        last_error = ""
        for attempt in range(self.MAX_ATTEMPTS):
            session = await self._ensure_session()
            started = time.perf_counter()
            try:
                async with session.post(
                    f"{self.base}/chat/completions", json=payload, headers=headers
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        choice = (data.get("choices") or [{}])[0]
                        message = choice.get("message") or {}
                        usage = data.get("usage") or {}
                        return {
                            "content": message.get("content") or "",
                            "finish_reason": choice.get("finish_reason") or "",
                            "prompt_tokens": int(usage.get("prompt_tokens") or 0),
                            "completion_tokens": int(usage.get("completion_tokens") or 0),
                            "reasoning_tokens": int(
                                (usage.get("completion_tokens_details") or {}).get(
                                    "reasoning_tokens"
                                ) or 0
                            ),
                            "seconds": round(time.perf_counter() - started, 3),
                        }
                    text = await response.text()
                    last_error = f"HTTP {response.status}: {text[:180]}"
                    if response.status in (401, 403) or response.status < 500 and response.status != 429:
                        break
            except Exception as exc:  # noqa: BLE001
                last_error = f"{type(exc).__name__}: {exc}"
            await asyncio.sleep(self.BASE_DELAY * (2 ** attempt))
        return {
            "content": "",
            "finish_reason": "error",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "reasoning_tokens": 0,
            "seconds": 0.0,
            "error": last_error,
        }


def load_answers(path: Path | str) -> Dict[str, Dict[str, Any]]:
    """``answers.jsonl`` -> ``{record_id: Zeile}`` (letzte Zeile gewinnt)."""
    out: Dict[str, Dict[str, Any]] = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        record_id = str(row.get("record_id") or "")
        if record_id:
            out[record_id] = row
    return out


def select_records(
    records: Sequence[Dict[str, Any]],
    split: str = "dev",
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Records eines Splits, deterministisch sortiert.

    Der Split wird nur ueber seinen Namen gewaehlt; der Holdout ist der
    Messsplit und bleibt Entwicklungssache (``assert_development``).
    """
    if split == "all":
        chosen = list(records)
    else:
        mapping = document_split(records)
        chosen = [
            record for record in records
            if mapping.get(str((record.get("document") or {}).get("id") or "")) == split
        ]
    chosen.sort(key=lambda record: str(record.get("record_id") or ""))
    if limit:
        chosen = chosen[:limit]
    return chosen


async def _run_answers_async(
    records: Sequence[Dict[str, Any]],
    out_path: Path,
    *,
    repo_root: Path | str = ".",
    model: str = DEFAULT_MODEL,
    temperature: float = 0.0,
    max_tokens: int = MAX_ANSWER_TOKENS,
    reasoning_effort: str = DEFAULT_REASONING_EFFORT,
    resume: bool = True,
    progress: Optional[Any] = None,
) -> List[Dict[str, Any]]:
    done: Dict[str, Any] = load_answers(out_path) if (resume and out_path.exists()) else {}
    written: List[Dict[str, Any]] = []
    client = TudaChatClient()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with out_path.open("a", encoding="utf-8") as handle:
            for position, record in enumerate(records, start=1):
                record_id = str(record.get("record_id") or "")
                if record_id in done:
                    continue
                text, key = load_document(record, repo_root)
                document_id = key.split("|")[0] if key else str(
                    (record.get("document") or {}).get("id") or ""
                )
                parser = key.split("|")[1] if "|" in key else "markdown"
                if not text.strip():
                    row = {
                        "record_id": record_id,
                        "document_id": document_id,
                        "status": "kein_dokument",
                        "answer": None,
                        "model": model,
                        "prompt_sha": "",
                        "evidence_ids": [],
                        "prompt_tokens": 0,
                        "completion_tokens": 0,
                        "reasoning_tokens": 0,
                        "elapsed_s": 0.0,
                        "finish_reason": "",
                        "reply_chars": 0,
                        "reply_head": "",
                    }
                else:
                    from .parsing import parse_document

                    index = EvidenceIndex.from_parsed(
                        parse_document(text, document_id, parser_source=parser)
                    )
                    retrieval = retrieve_record(index, record, limit=HITS_PER_QUERY)
                    bundle = build_messages(record, index, retrieval)
                    response = await client.chat(
                        bundle.messages, model=model, temperature=temperature,
                        max_tokens=max_tokens, reasoning_effort=reasoning_effort,
                    )
                    answer = parse_json_reply(response["content"])
                    row = {
                        "record_id": record_id,
                        "document_id": document_id,
                        "status": "ok" if answer is not None else (
                            "leere_antwort" if not response["content"] else "kein_json"
                        ),
                        "answer": answer,
                        "model": model,
                        "prompt_sha": bundle.prompt_sha,
                        "evidence_ids": bundle.evidence_ids,
                        "prompt_tokens": response["prompt_tokens"],
                        "completion_tokens": response["completion_tokens"],
                        "reasoning_tokens": response["reasoning_tokens"],
                        "elapsed_s": response["seconds"],
                        "finish_reason": response["finish_reason"],
                        "reply_chars": len(response["content"]),
                        "reply_head": response["content"][:400] if answer is None else "",
                    }
                    if response.get("error"):
                        row["error"] = response["error"]
                handle.write(json.dumps(row, ensure_ascii=False) + "\n")
                handle.flush()
                written.append(row)
                if progress:
                    cells = len(row["answer"].get("cells") or []) if isinstance(row.get("answer"), dict) else 0
                    progress(position, len(records), row, cells)
    finally:
        await client.close()
    return written


def run_answers(
    records: Sequence[Dict[str, Any]],
    out_path: Path | str,
    **kwargs: Any,
) -> List[Dict[str, Any]]:
    """Synchroner Einstieg fuer die CLI (ein Ereignisloop, ein Aufruf je Record)."""
    return asyncio.run(_run_answers_async(records, Path(out_path), **kwargs))


def predictions_from_results(results: Sequence[Any]) -> Dict[str, Dict[str, Any]]:
    """Pipeline-Ergebnisse in die Form, die ``evaluation.score_cells`` erwartet."""
    out: Dict[str, Dict[str, Any]] = {}
    for result in results:
        cells: List[Dict[str, Any]] = []
        for cell in result.cells:
            if cell.state != CandidateState.FOUND.value:
                continue
            cells.append({
                "field": cell.field,
                "arm": cell.arm,
                "value": cell.value,
                "raw": cell.raw_value,
                "timepoint": None,
                "evidence_ids": list(cell.evidence_ids),
                "verification": cell.verification,
            })
        out[result.record_id] = {
            "record_id": result.record_id,
            "predicted": {"cells": cells},
        }
    return out


def _cost(rows: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(rows)
    answered = [row for row in rows if row.get("status") == "ok"]
    prompt_tokens = sum(int(row.get("prompt_tokens") or 0) for row in rows)
    completion_tokens = sum(int(row.get("completion_tokens") or 0) for row in rows)
    reasoning_tokens = sum(int(row.get("reasoning_tokens") or 0) for row in rows)
    seconds = sum(float(row.get("elapsed_s") or 0.0) for row in rows)
    count = len(rows)
    return {
        "records": count,
        "records_mit_antwort": len(answered),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "reasoning_tokens": reasoning_tokens,
        "total_tokens": prompt_tokens + completion_tokens,
        "prompt_tokens_per_record": round(prompt_tokens / count, 1) if count else None,
        "completion_tokens_per_record": round(completion_tokens / count, 1) if count else None,
        "total_tokens_per_record": round((prompt_tokens + completion_tokens) / count, 1) if count else None,
        "seconds": round(seconds, 1),
        "seconds_per_record": round(seconds / count, 2) if count else None,
        "note": "Usage je Anfrage; eine Anfrage je Record, Wiederholungen bei 429/5xx inklusive",
    }


def evaluate_answers(
    records: Sequence[Dict[str, Any]],
    answers_path: Path | str,
    *,
    repo_root: Path | str = ".",
    endpoint_check: bool = True,
    arm_check: bool = True,
    percent_check: bool = True,
    baseline_check: bool = True,
) -> Dict[str, Any]:
    """Gespeicherte Antworten durch die volle v3-Pipeline und gegen Gold messen."""
    answers = load_answers(answers_path)
    usable = [
        record for record in records
        if str(record.get("record_id") or "") in answers
        and answers[str(record.get("record_id") or "")].get("answer") is not None
    ]
    extractor = ReplayCandidateExtractor(
        {record_id: row.get("answer") for record_id, row in answers.items()
         if row.get("answer") is not None}
    )
    results = run_pipeline(
        usable, repo_root=repo_root, extractor=extractor,
        endpoint_check=endpoint_check, arm_check=arm_check,
        percent_check=percent_check, baseline_check=baseline_check,
    )
    predictions = predictions_from_results(results)
    metrics = score_cells(usable, predictions)
    evidence = evidence_metrics(usable, predictions)
    attributes = attribute_accuracy(usable, predictions)

    verification = Counter()
    verification_by_source = Counter()
    endpoint_rejected: List[Dict[str, Any]] = []
    arm_rejected: List[Dict[str, Any]] = []
    percent_rejected: List[Dict[str, Any]] = []
    baseline_rejected: List[Dict[str, Any]] = []
    for result in results:
        candidates = {c.candidate_id: c for c in result.candidates}
        for item in result.verifications:
            verification[item.outcome.value] += 1
            source = (candidates.get(item.candidate_id).source_type
                      if candidates.get(item.candidate_id) else "")
            verification_by_source[f"{source or 'unbekannt'}:{item.outcome.value}"] += 1
            if "tabelle_beschreibt_anderen_endpunkt" in item.reasons:
                candidate = candidates.get(item.candidate_id)
                endpoint_rejected.append({
                    "record_id": result.record_id,
                    "field": candidate.field if candidate else "",
                    "value": candidate.value if candidate else None,
                    "source": candidate.source_type if candidate else "",
                    "evidence_ids": list(item.evidence_ids),
                    "reasons": list(item.reasons),
                })
            if "gruppengroesse_falscher_arm" in item.reasons:
                candidate = candidates.get(item.candidate_id)
                arm_rejected.append({
                    "record_id": result.record_id,
                    "field": candidate.field if candidate else "",
                    "value": candidate.value if candidate else None,
                    "source": candidate.source_type if candidate else "",
                    "armplatz": item.checks.get("armplatz", ""),
                    "evidence_ids": list(item.evidence_ids),
                    "reasons": list(item.reasons),
                })
            if "prozentwert_ist_kein_mittelwert" in item.reasons:
                candidate = candidates.get(item.candidate_id)
                percent_rejected.append({
                    "record_id": result.record_id,
                    "field": candidate.field if candidate else "",
                    "value": candidate.value if candidate else None,
                    "raw": candidate.raw_value if candidate else "",
                    "source": candidate.source_type if candidate else "",
                    "prozent": item.checks.get("prozent", ""),
                    "evidence_ids": list(item.evidence_ids),
                    "reasons": list(item.reasons),
                })
            if "zeile_beschreibt_baseline_eigenschaft" in item.reasons:
                candidate = candidates.get(item.candidate_id)
                baseline_rejected.append({
                    "record_id": result.record_id,
                    "field": candidate.field if candidate else "",
                    "value": candidate.value if candidate else None,
                    "raw": candidate.raw_value if candidate else "",
                    "source": candidate.source_type if candidate else "",
                    "baseline": item.checks.get("baseline", ""),
                    "evidence_ids": list(item.evidence_ids),
                    "reasons": list(item.reasons),
                })

    per_record = []
    for result in results:
        row = answers.get(result.record_id, {})
        found = [cell for cell in result.cells if cell.state == CandidateState.FOUND.value]
        per_record.append({
            "record_id": result.record_id,
            "found_cells": len(found),
            "verified_cells": sum(
                1 for cell in found if cell.verification == "VERIFIED"
            ),
            "prompt_tokens": int(row.get("prompt_tokens") or 0),
            "completion_tokens": int(row.get("completion_tokens") or 0),
            "seconds": float(row.get("elapsed_s") or 0.0),
            "notes": list(result.notes),
        })

    return {
        "answers_file": str(answers_path),
        "model": next((row.get("model") for row in answers.values() if row.get("model")), ""),
        "endpoint_check": endpoint_check,
        "arm_check": arm_check,
        "percent_check": percent_check,
        "baseline_check": baseline_check,
        "records": len(usable),
        "metrics": metrics,
        "coverage": {
            "cell_coverage": metrics.get("coverage", {}).get("cell_coverage"),
            "record_coverage": metrics.get("coverage", {}).get("record_coverage"),
            "evidence_coverage": evidence.get("evidence_coverage"),
            "verified_share": evidence.get("verified_share"),
            "disputed_share": evidence.get("disputed_share"),
            "cells_with_evidence": evidence.get("cells"),
        },
        "attributes": attributes,
        "verification": dict(verification),
        "verification_by_source": dict(verification_by_source),
        "endpoint": {
            "rejected_cells": len(endpoint_rejected),
            "by_source": dict(Counter(item["source"] or "unbekannt" for item in endpoint_rejected)),
            "examples": endpoint_rejected[:10],
        },
        "arm": {
            "rejected_cells": len(arm_rejected),
            "by_reason": dict(Counter(item["armplatz"] or "unbekannt" for item in arm_rejected)),
            "examples": arm_rejected[:10],
        },
        "percent": {
            "rejected_cells": len(percent_rejected),
            "by_field": dict(Counter(item["field"] for item in percent_rejected)),
            "examples": percent_rejected[:10],
        },
        "baseline": {
            "rejected_cells": len(baseline_rejected),
            "by_field": dict(Counter(item["field"] for item in baseline_rejected)),
            "examples": baseline_rejected[:10],
        },
        "cost": _cost(answers.values()),
        "per_record": per_record,
    }


def comparison_row(label: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    block = payload["metrics"]["end_to_end"]
    conditional = payload["metrics"]["conditional"]
    return {
        "variant": label,
        "tp": block["tp"],
        "fp": block["fp"],
        "fn": block["fn"],
        "precision": block["precision"],
        "recall": block["recall"],
        "f1": block["f1"],
        "conditional_f1": conditional["f1"],
        "evidence_coverage": payload["coverage"]["evidence_coverage"],
        "endpoint_rejected": payload["endpoint"]["rejected_cells"],
        "arm_rejected": payload.get("arm", {}).get("rejected_cells"),
        "percent_rejected": payload.get("percent", {}).get("rejected_cells"),
        "baseline_rejected": payload.get("baseline", {}).get("rejected_cells"),
        "tokens_per_record": payload["cost"]["total_tokens_per_record"],
        "seconds_per_record": payload["cost"]["seconds_per_record"],
    }


def render_markdown(
    labels: Sequence[str],
    payloads: Sequence[Dict[str, Any]],
    *,
    split: str,
) -> str:
    lines = ["# Harness v3 - Modelllauf (gemessen)", ""]
    first = payloads[0] if payloads else {}
    lines.append(
        f"Split: **{split}** · Records: {first.get('records')} · Modell: "
        f"`{first.get('model') or 'unbekannt'}`"
    )
    lines.append("")
    lines.append("| Variante | TP | FP | FN | Precision | Recall | F1 | Conditional F1 | Evidenzabdeckung | Arm verworfen | Prozent verworfen | Baseline verworfen | Endpunkt verworfen | Tokens/Record | s/Record |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, payload in zip(labels, payloads):
        row = comparison_row(label, payload)
        def f(value, digits=4):
            return "—" if value is None else f"{value:.{digits}f}"
        lines.append(
            f"| {row['variant']} | {row['tp']} | {row['fp']} | {row['fn']} | "
            f"{f(row['precision'])} | {f(row['recall'])} | {f(row['f1'])} | "
            f"{f(row['conditional_f1'])} | {f(row['evidence_coverage'])} | "
            f"{row['arm_rejected']} | {row['percent_rejected']} | "
            f"{row['baseline_rejected']} | {row['endpoint_rejected']} | "
            f"{row['tokens_per_record']} | "
            f"{row['seconds_per_record']} |"
        )
    lines.append("")
    for label, payload in zip(labels, payloads):
        lines.append(f"## {label}")
        lines.append("")
        lines.append(f"- Verifikation: {payload['verification']}")
        arm = payload.get("arm") or {}
        if arm.get("rejected_cells"):
            lines.append(
                f"- Armplatz verworfen: {arm['rejected_cells']} "
                f"({arm.get('by_reason')})"
            )
            for example in (arm.get("examples") or [])[:3]:
                lines.append(
                    f"  - `{example['record_id']}` {example['field']} = "
                    f"{example['value']} ({example['armplatz']})"
                )
        percent = payload.get("percent") or {}
        if percent.get("rejected_cells"):
            lines.append(
                f"- Prozentwert verworfen: {percent['rejected_cells']} "
                f"({percent.get('by_field')})"
            )
            for example in (percent.get("examples") or [])[:3]:
                lines.append(
                    f"  - `{example['record_id']}` {example['field']} = "
                    f"{example['raw'] or example['value']}"
                )
        baseline = payload.get("baseline") or {}
        if baseline.get("rejected_cells"):
            lines.append(
                f"- Baseline-Zeile verworfen: {baseline['rejected_cells']} "
                f"({baseline.get('by_field')})"
            )
            for example in (baseline.get("examples") or [])[:3]:
                lines.append(
                    f"  - `{example['record_id']}` {example['field']} = "
                    f"{example['raw'] or example['value']}"
                )
        lines.append(
            f"- Zellen mit Beleg: {payload['coverage']['cells_with_evidence']} · "
            f"Evidenzabdeckung {payload['coverage']['evidence_coverage']}"
        )
        cost = payload["cost"]
        lines.append(
            f"- Kosten: {cost['total_tokens']} Tokens gesamt "
            f"({cost['prompt_tokens']} Prompt, {cost['completion_tokens']} Antwort, "
            f"davon {cost['reasoning_tokens']} Reasoning), {cost['seconds']} s Laufzeit"
        )
        lines.append(
            f"- Feldgenauigkeit {payload['attributes']['field_accuracy']} · "
            f"Armgenauigkeit {payload['attributes']['arm_accuracy']}"
        )
        examples = payload["endpoint"]["examples"]
        if examples:
            lines.append("- Beispiele der Endpunktpruefung:")
            for example in examples[:5]:
                lines.append(
                    f"  - `{example['record_id']}` {example['field']} = "
                    f"{example['value']} (Beleg {example['evidence_ids'][:1]})"
                )
        lines.append("")
    return "\n".join(lines)
