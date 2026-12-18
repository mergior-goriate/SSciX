import pytest

from app.neuromatch_semantic import cosine_similarity, hybrid_similarity, rerank_with_embeddings


def test_cosine_similarity_maps_identical_and_opposite_vectors():
    assert cosine_similarity([1, 0], [1, 0]) == 1.0
    assert cosine_similarity([1, 0], [-1, 0]) == 0.0
    assert cosine_similarity([1, 0], [0, 1]) == 0.5


def test_cosine_similarity_handles_zero_vectors():
    assert cosine_similarity([0, 0], [1, 2]) == 0.0


@pytest.mark.parametrize(
    "left,right",
    [([], []), ([1], [1, 2]), ([float("nan")], [1]), ([float("inf")], [1]), ("abc", [1, 2, 3])],
)
def test_cosine_similarity_rejects_invalid_vectors(left, right):
    with pytest.raises(ValueError):
        cosine_similarity(left, right)


def test_hybrid_similarity_uses_explicit_weight():
    assert hybrid_similarity(0.8, 0.5, lexical_weight=0.4) == 0.62


@pytest.mark.parametrize("score", [-0.1, 1.1, float("nan")])
def test_hybrid_similarity_rejects_invalid_scores(score):
    with pytest.raises(ValueError):
        hybrid_similarity(score, 0.5)


def test_rerank_with_embeddings_orders_candidates_and_does_not_return_vectors():
    result = rerank_with_embeddings(
        [1, 0],
        [
            {"slug": "lexical", "lexical_score": 0.8, "embedding": [0, 1]},
            {"slug": "semantic", "lexical_score": 0.2, "embedding": [1, 0]},
        ],
        lexical_weight=0.4,
    )
    assert [item["slug"] for item in result] == ["semantic", "lexical"]
    assert result[0]["semantic_score"] == 1.0
    assert "embedding" not in result[0]


def test_rerank_rejects_missing_candidate_scoring_data():
    with pytest.raises(ValueError, match="missing scoring data"):
        rerank_with_embeddings([1, 0], [{"slug": "broken"}])
