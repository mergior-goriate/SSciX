"""Offline ranking metrics for evaluating researcher recommendations."""
from collections.abc import Iterable, Mapping, Sequence
from math import log2
from typing import Any


def evaluate_rankings(
    cases: Iterable[Mapping[str, Any]], *, k: int = 10
) -> dict[str, float | int]:
    """Compute macro-averaged Precision@k, Recall@k, MRR and binary nDCG@k."""
    if isinstance(k, bool) or not isinstance(k, int) or k < 1:
        raise ValueError("k must be a positive integer")

    totals = {"precision": 0.0, "recall": 0.0, "mrr": 0.0, "ndcg": 0.0}
    count = 0
    for index, case in enumerate(cases):
        if not isinstance(case, Mapping):
            raise ValueError(f"case {index} must be a mapping")
        relevant_value = case.get("relevant")
        ranked_value = case.get("ranked")
        if isinstance(relevant_value, (str, bytes)) or not isinstance(relevant_value, Iterable):
            raise ValueError(f"case {index} relevant must be a collection")
        if isinstance(ranked_value, (str, bytes)) or not isinstance(ranked_value, Sequence):
            raise ValueError(f"case {index} ranked must be an ordered sequence")
        relevant = {item for item in relevant_value if isinstance(item, str) and item}
        if not relevant:
            raise ValueError(f"case {index} must contain at least one relevant identifier")
        if any(not isinstance(item, str) or not item for item in ranked_value):
            raise ValueError(f"case {index} ranked identifiers must be non-empty strings")

        ranked: list[str] = []
        seen: set[str] = set()
        for item in ranked_value:
            if item not in seen:
                ranked.append(item)
                seen.add(item)
        hits = [position for position, item in enumerate(ranked[:k], start=1) if item in relevant]
        totals["precision"] += len(hits) / k
        totals["recall"] += len(hits) / len(relevant)
        totals["mrr"] += 1.0 / hits[0] if hits else 0.0
        dcg = sum(1.0 / log2(position + 1) for position in hits)
        ideal_hits = min(len(relevant), k)
        idcg = sum(1.0 / log2(position + 1) for position in range(1, ideal_hits + 1))
        totals["ndcg"] += dcg / idcg if idcg else 0.0
        count += 1

    if count == 0:
        raise ValueError("at least one evaluation case is required")
    return {
        "queries": count,
        "k": k,
        "precision_at_k": round(totals["precision"] / count, 6),
        "recall_at_k": round(totals["recall"] / count, 6),
        "mrr": round(totals["mrr"] / count, 6),
        "ndcg_at_k": round(totals["ndcg"] / count, 6),
    }
