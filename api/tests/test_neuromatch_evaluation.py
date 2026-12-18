import pytest

from app.neuromatch_evaluation import evaluate_rankings


def test_evaluate_rankings_computes_macro_metrics_and_ignores_duplicates():
    result = evaluate_rankings(
        [
            {"relevant": ["a", "b"], "ranked": ["x", "b", "b", "a"]},
            {"relevant": ["c"], "ranked": ["c"]},
        ],
        k=2,
    )
    assert result == {
        "queries": 2, "k": 2, "precision_at_k": 0.5,
        "recall_at_k": 0.75, "mrr": 0.75, "ndcg_at_k": 0.693426,
    }


def test_evaluate_rankings_handles_no_hits():
    result = evaluate_rankings(
        [{"relevant": ["researcher-a"], "ranked": ["researcher-b"]}], k=5
    )
    assert result["precision_at_k"] == 0.0
    assert result["recall_at_k"] == 0.0
    assert result["mrr"] == 0.0
    assert result["ndcg_at_k"] == 0.0


@pytest.mark.parametrize("k", [0, -1, True, 1.5])
def test_evaluate_rankings_rejects_invalid_k(k):
    with pytest.raises(ValueError, match="k must be"):
        evaluate_rankings([{"relevant": ["a"], "ranked": ["a"]}], k=k)


def test_evaluate_rankings_rejects_missing_ground_truth():
    with pytest.raises(ValueError, match="at least one relevant"):
        evaluate_rankings([{"relevant": [], "ranked": ["a"]}])


def test_evaluate_rankings_rejects_empty_dataset():
    with pytest.raises(ValueError, match="at least one evaluation case"):
        evaluate_rankings([])
