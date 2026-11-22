"""Stufe 1: Document Ingestion (Auftrag §4).

Was hier passiert und was ausdruecklich nicht:

* Identitaet aus **stabilen Kennungen**: PMC-ID, DOI, PMID, Dateihash.
  Aehnelnde Titel oder gleiche Zahlen sind **kein** Identitaetsbeweis; genau
  dieser Kurzschluss hat im v2-Lauf `wert_anderer_record` erzeugt.
* Duplikate nur bei identischer Kennung oder identischem Dateihash.
  Zwei verschiedene Records duerfen auf dasselbe Dokument zeigen (mehrere
  Outcomes je Paper) — das ist keine Dublette, sondern eine 1:n-Beziehung.
* Ist keine Kennung vorhanden, wird der Status ``IDENTITY_UNRESOLVED``
  gesetzt und der Grund benannt. Ein Dokument ohne Identitaet wird nicht
  stillschweigend weiterverarbeitet.
* Supplemente werden ueber den Dateipfad verknuepft (gleicher Ordner,
  ``supp``/``appendix``/``_s1`` im Namen), nicht ueber inhaltliche Naehe.

Read-only: es wird nichts geschrieben, nur gelesen und gehasht.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

from .schema import DocumentRef, DocumentStatus

SUPPLEMENT_HINTS = ("supp", "supplement", "appendix", "anhang", "table_s", "_s1", "_s2")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8", errors="replace"))


def sha256_file(path: Path) -> str:
    """Hash der Datei; leer, wenn sie fehlt (das ist ein Befund, kein Fehler)."""
    try:
        return sha256_bytes(path.read_bytes())
    except OSError:
        return ""


def _clean_id(value: Any) -> str:
    return str(value or "").strip()


def _looks_like_supplement(path: str) -> bool:
    name = Path(path).name.lower()
    return any(hint in name for hint in SUPPLEMENT_HINTS)


def document_id_for(record: Dict[str, Any]) -> str:
    """Stabile Dokument-ID aus der vorhandenen Record-Struktur.

    Reihenfolge: PMC-ID, DOI, PMID, Dateipfad. Der Pfad ist der letzte
    Ausweg, weil zwei Records mit demselben Pfad dasselbe Dokument lesen.
    """
    doc = record.get("document") or {}
    for key in ("pmcid", "pmc", "id"):
        value = _clean_id(doc.get(key))
        if value.upper().startswith("PMC"):
            return value.upper()
    doi = _clean_id(doc.get("doi"))
    if doi:
        return "doi:" + doi.lower().replace("https://doi.org/", "")
    pmid = _clean_id(doc.get("pmid"))
    if pmid:
        return "pmid:" + pmid
    path = _clean_id(doc.get("path"))
    if path:
        return "path:" + Path(path).as_posix()
    return ""


def ingest(
    records: Iterable[Dict[str, Any]],
    repo_root: Path | str = ".",
) -> Tuple[List[DocumentRef], List[str]]:
    """Baut je Dokument genau eine Referenz und meldet Identitaetsprobleme.

    Rueckgabe: (Dokumente, Hinweise). Die Hinweise sind Befunde fuer den
    Bericht (z. B. zwei Records mit verschiedener PMC-ID, aber identischem
    Dateihash) — sie werden nicht automatisch zusammengelegt.
    """
    root = Path(repo_root)
    documents: Dict[str, DocumentRef] = {}
    notes: List[str] = []
    hashes: Dict[str, str] = {}

    for record in records:
        record_id = _clean_id(record.get("record_id"))
        doc = record.get("document") or {}
        doc_id = document_id_for(record)
        path = _clean_id(doc.get("path"))
        file_hash = sha256_file(root / path) if path else ""
        if not doc_id:
            doc_id = f"unresolved:{record_id or 'record'}"
            status = DocumentStatus.IDENTITY_UNRESOLVED
            reason = "keine PMC-ID, DOI, PMID und kein Pfad"
        else:
            status = DocumentStatus.RESOLVED
            reason = ""

        existing = documents.get(doc_id)
        if existing is not None:
            if file_hash and existing.file_hash and file_hash != existing.file_hash:
                notes.append(
                    f"{doc_id}: zwei verschiedene Dateien unter derselben "
                    "Kennung - Dokumentversion pruefen"
                )
            if record_id and record_id not in existing.record_ids:
                existing.record_ids.append(record_id)
            continue

        if file_hash:
            other = hashes.get(file_hash)
            if other and other != doc_id:
                # Gleicher Inhalt, verschiedene Kennung: das kann eine
                # Doppelveroeffentlichung sein, ist aber kein Beweis.
                notes.append(
                    f"{doc_id}: identischer Dateihash wie {other} - "
                    "keine automatische Zusammenlegung"
                )
            hashes.setdefault(file_hash, doc_id)

        documents[doc_id] = DocumentRef(
            document_id=doc_id,
            path=path,
            doi=_clean_id(doc.get("doi")),
            pmid=_clean_id(doc.get("pmid")),
            pmcid=_clean_id(doc.get("pmcid")),
            file_hash=file_hash,
            version=_clean_id(doc.get("version")) or _clean_id(doc.get("kind")),
            source=_clean_id(doc.get("source")) or "record",
            record_ids=[record_id] if record_id else [],
            status=status,
            unresolved_reason=reason,
        )

    # Supplemente: gleicher Ordner, Namenshinweis. Keine Zuordnung ueber
    # inhaltliche Naehe (Auftrag §4).
    by_folder: Dict[str, List[DocumentRef]] = {}
    for ref in documents.values():
        folder = str(Path(ref.path).parent.as_posix()) if ref.path else ""
        by_folder.setdefault(folder, []).append(ref)
    for ref in documents.values():
        if not ref.path or _looks_like_supplement(ref.path):
            continue
        folder = str(Path(ref.path).parent.as_posix())
        for other in by_folder.get(folder, []):
            if other.document_id == ref.document_id:
                continue
            if _looks_like_supplement(other.path):
                ref.supplements.append(other.path)

    return list(documents.values()), notes


def duplicate_report(documents: Iterable[DocumentRef]) -> Dict[str, Any]:
    """Zaehlt Kennungen und Dateihashes, ohne etwas zu veraendern."""
    docs = list(documents)
    ids = [d.document_id for d in docs]
    hashes = [d.file_hash for d in docs if d.file_hash]
    unresolved = [d for d in docs if d.status is DocumentStatus.IDENTITY_UNRESOLVED]
    return {
        "documents": len(docs),
        "records": sum(len(d.record_ids) for d in docs),
        "unique_ids": len(set(ids)),
        "unique_hashes": len(set(hashes)),
        "shared_hashes": len(hashes) - len(set(hashes)),
        "unresolved": [d.document_id for d in unresolved],
        "unresolved_reasons": {d.document_id: d.unresolved_reason for d in unresolved},
        "with_supplements": sum(1 for d in docs if d.supplements),
    }


def normalize_doi(value: str) -> str:
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", (value or "").strip().lower())
