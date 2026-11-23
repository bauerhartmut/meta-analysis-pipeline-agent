"""Harness v4 - Hybrid Evidence Extraction Engine.

Eigenstaendiges Paket neben ``harness_v3``. v3 bleibt eingefroren; v4 importiert
dessen Parser und Index, schreibt aber nie in v3-Artefakte.

Phase 1: Dokument- und Quellenmodell (``models``, ``document``).
"""

from .models import SCHEMA_VERSION, DocumentModel

__all__ = ["SCHEMA_VERSION", "DocumentModel"]
