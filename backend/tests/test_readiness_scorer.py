"""backend/tests/test_readiness_scorer.py"""

from services.readiness_scorer import compute_readiness_score


def test_well_equipped_repo_scores_100(sample_repo):
    result = compute_readiness_score(sample_repo)
    assert result["score"] == 100
    assert result["grade"] == "A - Excellent"
    assert all(check["passed"] for check in result["checks"])


def test_bare_repo_scores_low(bare_repo):
    result = compute_readiness_score(bare_repo)
    # Only README should pass; everything else should fail.
    passed_keys = {c["key"] for c in result["checks"] if c["passed"]}
    assert passed_keys == {"readme", "no_committed_secrets"}
    assert result["score"] == 10 + 15  # readme(10) + no_committed_secrets(15)
    assert result["grade"] == "D - Poor"


def test_failed_checks_include_recommendations(bare_repo):
    result = compute_readiness_score(bare_repo)
    for check in result["checks"]:
        if not check["passed"]:
            assert check["recommendation"] is not None
        else:
            assert check["recommendation"] is None
