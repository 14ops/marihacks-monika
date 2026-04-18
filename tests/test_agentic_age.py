"""Tests for the built-in Agentic Age brief surface."""

from monika.agentic_age import AGENTIC_AGE_BRIEF, is_agentic_age_request


def test_agentic_age_brief_contains_tracks() -> None:
    assert "The Agentic Age" in AGENTIC_AGE_BRIEF
    assert "Track 1: Agent Builder" in AGENTIC_AGE_BRIEF
    assert "Track 2: Real-World AI" in AGENTIC_AGE_BRIEF
    assert "Track 3: Multi-Agent Systems" in AGENTIC_AGE_BRIEF


def test_is_agentic_age_request_detects_variants() -> None:
    assert is_agentic_age_request("show me the agentic age")
    assert is_agentic_age_request("Can you print the MariHacks brief?")
    assert not is_agentic_age_request("help me debug python")
