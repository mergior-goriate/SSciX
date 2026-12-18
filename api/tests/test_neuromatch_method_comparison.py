import pytest

from app.neuromatch_evaluation import compare_methods


def test_compare_methods_uses_identical_cases_and_returns_metrics_per_method():
    cases = [
        {"case_id": "q1", "relevant": ["a"], "ranked": ["a", "b"]},
        {"case_id": "q2", "relevant": ["c"], "ranked": ["d", "c"]},
    ]
    semantic = [
        {"case_id": "q1", "relevant": ["a"], "ranked": ["b", "a"]},
        {"case_id": "q2", "relevant": ["c"], "ranked": ["c", "d"]},
    ]

    result = compare_methods({"lexical": cases, "semantic": semantic}, k=2)

    assert result["lexical"]["queries"] == 2
    assert result["semantic"]["queries"] == 2
    assert result["lexical"]["mrr"] == 0.75
    assert result["semantic"]["mrr"] == 0.75
    assert result["semantic"]["ndcg_at_k"] > result["lexical"]["ndcg_at_k"]


def test_compare_methods_rejects_different_case_order():
    lexical = [{"case_id": "q1", "relevant": ["a"], "ranked": ["a"]}]
    semantic = [{"case_id": "q2", "relevant": ["a"], "ranked": ["a"]}]

    with pytest.raises(ValueError, match="identical case order"):
        compare_methods({"lexical": lexical, "semantic": semantic})


def test_compare_methods_rejects_different_ground_truth():
    lexical = [{"case_id": "q1", "relevant": ["a"], "ranked": ["a"]}]
    semantic = [{"case_id": "q1", "relevant": ["b"], "ranked": ["b"]}]

    with pytest.raises(ValueError, match="identical case order"):
        compare_methods({"lexical": lexical, "semantic": semantic})


def test_compare_methods_rejects_duplicate_case_ids():
    cases = [
        {"case_id": "q1", "relevant": ["a"], "ranked": ["a"]},
        {"case_id": "q1", "relevant": ["b"], "ranked": ["b"]},
    ]

    with pytest.raises(ValueError, match="duplicate case_id"):
        compare_methods({"lexical": cases})


def test_compare_methods_requires_case_ids():
    with pytest.raises(ValueError, match="case_id"):
        compare_methods({"lexical": [{"relevant": ["a"], "ranked": ["a"]}]})
