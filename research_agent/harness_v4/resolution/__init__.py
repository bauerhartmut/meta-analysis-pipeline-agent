"""Stufe 6: Konflikte belegen und eine Zelle je Feld entscheiden."""

from .metrics import resolution_metrics  # noqa: F401
from .models import Conflict, ResolvedCell  # noqa: F401
from .resolve import resolve_record  # noqa: F401

__all__ = ["Conflict", "ResolvedCell", "resolution_metrics", "resolve_record"]
