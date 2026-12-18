"""Provider-agnostic semantic scoring primitives for NeuroMatch.

This module accepts vectors produced by an explicitly configured embedding
provider. It does not generate embeddings, persist profile text, or call a
third-party service. Those operations require a separately reviewed provider
integration and an explicit data-governance decision.
"""
from collections.abc import Mapping, Sequence
from math import isfinite, sqrt
from typing import Any


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    """Return cosine similarity mapped from [-1, 1] to [0, 1]."""
    if isinstance(left, (str, bytes)) or isinstance(right, (str, bytes)):
        raise ValueError("vectors must be numeric sequences")
    if not left or not right or len(left) != len(right):
        raise ValueError("vectors must have the same non-zero dimension")
    try:
        a = [float(value) for value in left]
        b = [float(value) for value in right]
    except (TypeError, ValueError):
        raise ValueError("vectors must contain finite numbers") from None
    if any(not isfinite(value) for value in a + b):
        raise ValueError("vectors must contain finite numbers")
    norm_a = sqrt(sum(value * value for value in a))
    norm_b = sqrt(sum(value * value for value in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    cosine = sum(x * y for x, y in zip(a, b)) / (norm_a * norm_b)
    return round(max(0.0, min(1.0, (cosine + 1.0) / 2.0)), 6)


def hybrid_similarity(
    lexical_score: float,
    semantic_score: float,
    *,
    lexical_weight: float = 0.4,
) -> float:
    """Combine normalised lexical and semantic scores without implying probability."""
    values = (lexical_score, semantic_score, lexical_weight)
    if any(not isfinite(value) for value in values):
        raise ValueError("scores and weights must be finite")
    if not 0.0 <= lexical_score <= 1.0 or not 0.0 <= semantic_score <= 1.0:
        raise ValueError("similarity scores must be between 0 and 1")
    if not 0.0 <= lexical_weight <= 1.0:
        raise ValueError("lexical_weight must be between 0 and 1")
    return round(lexical_weight * lexical_score + (1.0 - lexical_weight) * semantic_score, 6)


def rerank_with_embeddings(
    query_vector: Sequence[float],
    candidates: Sequence[Mapping[str, Any]],
    *,
    lexical_weight: float = 0.4,
) -> list[dict[str, Any]]:
    """Rerank candidates carrying an internal embedding and lexical score.

    Returned records intentionally omit the embedding vector.
    """
    ranked: list[dict[str, Any]] = []
    for index, candidate in enumerate(candidates):
        if "embedding" not in candidate or "lexical_score" not in candidate:
            raise ValueError(f"candidate {index} is missing scoring data")
        semantic_score = cosine_similarity(query_vector, candidate["embedding"])
        combined = hybrid_similarity(candidate["lexical_score"], semantic_score, lexical_weight=lexical_weight)
        ranked.append({
            key: value for key, value in candidate.items() if key != "embedding"
        } | {"semantic_score": semantic_score, "hybrid_score": combined})
    return sorted(ranked, key=lambda item: (-item["hybrid_score"], str(item.get("slug", ""))))
