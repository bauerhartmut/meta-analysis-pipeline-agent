"""Gemeinsame Utilities fuer den Benchmark-v2-Aufbau.

Grundsaetze:
- Jede Netzantwort wird mit URL, Zeitstempel und SHA-256 protokolliert.
- Gzip-Schreibvorgaenge sind deterministisch (mtime=0), damit Pruefsummen
  bei gleichem Inhalt stabil bleiben.
- Zahlen werden als gedruckte Zeichenkette erhalten; gerundet wird nie.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import sys
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

import requests

ROOT = Path(__file__).resolve().parents[1]

DIRS = {
    "ctgov_search": ROOT / "sources" / "ctgov" / "search",
    "ctgov_cache": ROOT / "sources" / "ctgov" / "cache",
    "ctgov_raw": ROOT / "sources" / "ctgov" / "raw",
    "pmc": ROOT / "sources" / "pmc" / "fulltext",
    "candidates": ROOT / "candidate_studies",
    "clean": ROOT / "clean_gold",
    "challenge": ROOT / "challenge_set",
    "schemas": ROOT / "schemas",
    "audits": ROOT / "audits",
    "reports": ROOT / "reports",
    "splits": ROOT / "splits",
}

CTG_BASE = "https://clinicaltrials.gov/api/v2"
NCBI_IDCONV = "https://www.ncbi.nlm.nih.gov/pmc/utils/idconv/v1.0/"
NCBI_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
NCBI_TOOL = "benchmark_v2"
NCBI_EMAIL = "local@example.invalid"

USER_AGENT = "benchmark-v2/0.1 (research benchmark; contact: local)"

_HOST_LAST: dict[str, float] = {}
_HOST_INTERVAL = {
    "clinicaltrials.gov": 0.15,
    "www.ncbi.nlm.nih.gov": 0.35,
    "eutils.ncbi.nlm.nih.gov": 0.35,
}

NUMBER_RE = re.compile(r"(?<![\w.,])(?:[-−])?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?")


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ensure_dirs() -> None:
    for path in DIRS.values():
        path.mkdir(parents=True, exist_ok=True)


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"User-Agent": USER_AGENT, "Accept": "application/json, application/xml;q=0.9"})
    return s


def http_get(
    s: requests.Session,
    url: str,
    params: dict[str, Any] | None = None,
    *,
    timeout: int = 120,
    attempts: int = 4,
    allow_status: tuple[int, ...] = (),
) -> requests.Response:
    """GET mit Retry, Host-Drosselung und klaren Fehlermeldungen."""
    host = url.split("/")[2]
    interval = _HOST_INTERVAL.get(host, 0.2)
    last_error: Exception | None = None
    for attempt in range(attempts):
        wait = interval - (time.monotonic() - _HOST_LAST.get(host, 0.0))
        if wait > 0:
            time.sleep(wait)
        try:
            r = s.get(url, params=params, timeout=timeout)
            _HOST_LAST[host] = time.monotonic()
            if r.status_code in allow_status:
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                raise requests.HTTPError(f"HTTP {r.status_code}")
            r.raise_for_status()
            return r
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            if attempt + 1 < attempts:
                time.sleep(min(20.0, 2.0 ** attempt))
    raise RuntimeError(f"GET fehlgeschlagen: {url} params={params}: {last_error}")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_gz_json(path: Path, obj: Any) -> str:
    data = json.dumps(obj, ensure_ascii=False, indent=1, sort_keys=False).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
    return sha256_bytes(data)


def read_gz_json(path: Path) -> Any:
    return json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))


def write_gz_bytes(path: Path, data: bytes) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data, compresslevel=9, mtime=0))
    return sha256_bytes(data)


def read_gz_bytes(path: Path) -> bytes:
    return gzip.decompress(path.read_bytes())


def read_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def write_jsonl(path: Path, rows: Iterator[dict[str, Any]] | list[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False, sort_keys=False) + "\n")
            n += 1
    return n


def append_jsonl(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, sort_keys=False) + "\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def norm_label(text: str | None) -> str:
    """Normalisiert Labels fuer den exakten Vergleich (ohne Fuzzy-Matching)."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("µ", "u").replace("μ", "u")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def canonical_unit(text: str | None) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("µ", "u").replace("μ", "u").replace("×", "x")
    text = re.sub(r"\s+", " ", text).strip()
    return text.rstrip(".")


def number_tokens(text: str) -> list[tuple[str, str]]:
    """Liefert (Token, Vorzeichen-bereinigte Ziffernfolge) je Zahl im Text.

    Zahlen in Bezeichnern wie 'IL-6' werden verworfen, wenn dem Bindestrich
    ein Buchstabe vorausgeht.
    """
    out: list[tuple[str, str]] = []
    for m in NUMBER_RE.finditer(text):
        token = m.group(0)
        start = m.start()
        if token.startswith(("-", "−")) and start >= 2 and text[start - 2].isalpha():
            continue
        out.append((token, token.replace("−", "-").replace(",", "")))
    return out


def decimals_of(token: str) -> int:
    raw = token.replace(",", "")
    if "." not in raw:
        return 0
    return len(raw.split(".", 1)[1])


def token_value(token: str):
    from decimal import Decimal

    raw = token.replace("−", "-").replace(",", "")
    try:
        return Decimal(raw)
    except Exception:  # noqa: BLE001
        return None


def printed(dec) -> str:
    """Kanonische gedruckte Form einer Dezimalzahl (ohne Exponent)."""
    text = format(dec, "f")
    return text


def fail(message: str) -> None:
    print(f"FEHLER: {message}", file=sys.stderr)
    raise SystemExit(1)


def progress(message: str) -> None:
    print(message, flush=True)
