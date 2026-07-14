"""Tests for deterministic graph routing; these make no Bedrock calls."""

from src.app import initial_state, route_after_review, route_by_category


def test_routes_billing_category() -> None:
    state = initial_state("Duplicate charge")
    state["category"] = "billing"
    assert route_by_category(state) == "billing"


def test_approved_response_finalizes() -> None:
    state = initial_state("Question")
    state["approved"] = True
    assert route_after_review(state) == "finalize"


def test_unapproved_response_is_revised() -> None:
    state = initial_state("Question")
    state["approved"] = False
    state["revision_count"] = 0
    assert route_after_review(state) == "revise"


def test_revision_limit_finalizes() -> None:
    state = initial_state("Question")
    state["approved"] = False
    state["revision_count"] = 1
    assert route_after_review(state) == "finalize"

