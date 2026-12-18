import json
from pathlib import Path

from app.neuromatch import _jaccard, _tokens
from app.neuromatch_evaluation import compare_methods
from app.neuromatch_semantic import cosine_similarity, hybrid_similarity


FIXTURE = Path(__file__).parent / "fixtures" / "neuromatch_synthetic_profiles.json"


def _lexical_score(reference, candidate):
    keyword = _jaccard(_tokens(reference["keywords"]), _tokens(candidate["keywords"]))
    specialization = _jaccard(
        _tokens([reference["specialization"]]),
        _tokens([candidate["specialization"]]),
    )
    interests = _jaccard(
        _tokens([reference["interests"]]),
        _tokens([candidate["interests"]]),
    )
    return 0.55 * keyword + 0.30 * specialization + 0.15 * interests


def _ranked_cases(dataset, method):
    cases = []
    for query in dataset["queries"]:
        reference = query["query"]
        scored = []
        for candidate in query["candidates"]:
            lexical = _lexical_score(reference, candidate)
            semantic = cosine_similarity(reference["embedding"], candidate["embedding"])
            if method == "lexical":
                score = lexical
            elif method == "semantic":
                score = semantic
            elif method == "hybrid":
                score = hybrid_similarity(lexical, semantic, lexical_weight=0.4)
            else:
                raise AssertionError(f"unknown method: {method}")
            scored.append((score, candidate["slug"]))

        # The production lexical endpoint omits candidates with zero overlap.
        if method == "lexical":
            scored = [item for item in scored if item[0] > 0]
        ranked = [
            slug for _, slug in sorted(scored, key=lambda item: (-item[0], item[1]))
        ]
        cases.append({
            "case_id": query["case_id"],
            "relevant": query["relevant"],
            "ranked": ranked,
        })
    return cases


def test_synthetic_multilingual_benchmark_runs_all_three_methods():
    dataset = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert dataset["version"] == "1.0.0"
    assert "não representa desempenho real" in dataset["warning"].casefold()

    results = compare_methods(
        {
            "lexical": _ranked_cases(dataset, "lexical"),
            "semantic": _ranked_cases(dataset, "semantic"),
            "hybrid": _ranked_cases(dataset, "hybrid"),
        },
        k=3,
    )

    assert set(results) == {"lexical", "semantic", "hybrid"}
    for metrics in results.values():
        assert metrics["queries"] == len(dataset["queries"])
        assert 0.0 <= metrics["precision_at_k"] <= 1.0
        assert 0.0 <= metrics["recall_at_k"] <= 1.0
        assert 0.0 <= metrics["mrr"] <= 1.0
        assert 0.0 <= metrics["ndcg_at_k"] <= 1.0


def test_synthetic_cross_language_cases_expose_lexical_coverage_limit():
    dataset = json.loads(FIXTURE.read_text(encoding="utf-8"))
    lexical = _ranked_cases(dataset, "lexical")
    semantic = _ranked_cases(dataset, "semantic")

    # The first two cases are cross-language and intentionally have no
    # direct lexical overlap; toy vectors model the expected semantic match.
    assert lexical[0]["ranked"] == []
    assert lexical[1]["ranked"] == []
    assert semantic[0]["ranked"][0] == "c-en-1"
    assert semantic[1]["ranked"][0] == "c-pt-4"
