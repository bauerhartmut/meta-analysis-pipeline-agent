"""Multi-Channel-Retrieval (Phase 2)."""

from .expansion import LEXICON_VERSION, QueryPlan, expand_query
from .index import (
    CHANNELS,
    ChannelHit,
    ChannelResult,
    DocumentRetrievalIndex,
    retrieve_field,
    retrieve_record,
)
from .metrics import retrieval_metrics

__all__ = [
    "LEXICON_VERSION",
    "QueryPlan",
    "expand_query",
    "CHANNELS",
    "ChannelHit",
    "ChannelResult",
    "DocumentRetrievalIndex",
    "retrieve_field",
    "retrieve_record",
    "retrieval_metrics",
]
