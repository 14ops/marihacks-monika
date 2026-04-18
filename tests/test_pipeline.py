"""Tests for the MonikaPipeline."""

import json
from unittest.mock import MagicMock, patch, AsyncMock

import pytest

from monika.core.context import ContextBudget
from monika.core.pipeline import MonikaPipeline, MonikaResponse
from monika.core.privacy import PrivacyLevel, PrivacyShield
from monika.core.swarm import SwarmResult, Agent
from monika.core.tracing import Tracer


@pytest.fixture
def pipeline():
    """Pipeline with mocked swarm — no Ollama needed."""
    with patch("monika.core.pipeline.MonikaSwarm") as MockSwarm, \
         patch("monika.core.pipeline.AsyncMonikaSwarm") as MockAsyncSwarm:
        p = MonikaPipeline.__new__(MonikaPipeline)
        p.swarm = MockSwarm.return_value
        p.async_swarm = MockAsyncSwarm.return_value
        p.persona = Agent(name="monika_persona", model="test", instructions="test")
        p.reasoning = Agent(name="reasoning_validator", model="test", instructions="test")
        p.emotion = Agent(name="emotion_classifier", model="test", instructions="test")
        p.conversation_history = []
        p.memory = None
        p.tracer = Tracer(enabled=False)
        p.context_budget = ContextBudget(max_tokens=4096)
        p.privacy = PrivacyShield(level=PrivacyLevel.OFF)
        return p


def _swarm_result(content: str, agent: Agent | None = None) -> SwarmResult:
    return SwarmResult(
        agent=agent or Agent(name="test", model="test", instructions="test"),
        messages=[],
        final_response=content,
    )


def test_respond_full_flow(pipeline):
    """Pipeline calls emotion → reasoning → persona in order."""
    call_order = []

    def mock_run(agent, messages, **kwargs):
        call_order.append(agent.name)
        if agent.name == "emotion_classifier":
            return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.9, "tone_suggestion": "enthousiaste"}))
        elif agent.name == "reasoning_validator":
            return _swarm_result(json.dumps({"effort_score": 7, "has_tried": True, "evidence": "shows code", "suggestions": []}))
        else:
            return _swarm_result("Bien joue ! Tu es sur la bonne piste.")

    pipeline.swarm.run = mock_run

    response = pipeline.respond("J'ai essaye X mais ca marche pas")

    assert isinstance(response, MonikaResponse)
    assert response.text == "Bien joue ! Tu es sur la bonne piste."
    assert response.effort_score == 7
    assert response.emotion == "curious"
    assert call_order == ["emotion_classifier", "reasoning_validator", "monika_persona"]


def test_respond_json_parse_failure(pipeline):
    """Emotion/reasoning returning invalid JSON falls back to defaults."""

    def mock_run(agent, messages, **kwargs):
        if agent.name in ("emotion_classifier", "reasoning_validator"):
            return _swarm_result("this is not json")
        return _swarm_result("Monika responds anyway.")

    pipeline.swarm.run = mock_run

    response = pipeline.respond("test")
    assert response.effort_score == 0
    assert response.emotion == "unknown"
    assert response.text == "Monika responds anyway."


def test_build_context(pipeline):
    """Context block includes emotion, effort, and memory results."""
    emotion = {"emotion": "frustrated", "confidence": 0.85, "tone_suggestion": "doux"}
    reasoning = {"effort_score": 4, "has_tried": False, "evidence": "aucune", "suggestions": ["Lis la doc"]}
    memory = ["Utilisateur travaille sur Python", "A eu du mal avec les decorators"]

    ctx = pipeline._build_context(emotion, reasoning, memory)

    assert "frustrated" in ctx
    assert "85%" in ctx
    assert "4/10" in ctx
    assert "Non" in ctx
    assert "Lis la doc" in ctx
    assert "Python" in ctx
    assert "decorators" in ctx


def test_build_context_no_memory(pipeline):
    """Context block works without memory results."""
    emotion = {"emotion": "curious", "confidence": 0.7}
    reasoning = {"effort_score": 6, "has_tried": True}

    ctx = pipeline._build_context(emotion, reasoning)
    assert "curious" in ctx
    assert "6/10" in ctx
    assert "Souvenirs" not in ctx


def test_conversation_history_updated(pipeline):
    """After respond(), conversation history has user + assistant messages."""

    def mock_run(agent, messages, **kwargs):
        if agent.name == "emotion_classifier":
            return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
        elif agent.name == "reasoning_validator":
            return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
        return _swarm_result("Response.")

    pipeline.swarm.run = mock_run

    pipeline.respond("Hello")

    assert len(pipeline.conversation_history) == 2
    assert pipeline.conversation_history[0]["role"] == "user"
    assert pipeline.conversation_history[0]["content"] == "Hello"
    assert pipeline.conversation_history[1]["role"] == "assistant"
    assert pipeline.conversation_history[1]["content"] == "Response."


@pytest.mark.asyncio
async def test_arespond_runs_parallel(pipeline):
    """Async pipeline runs emotion + reasoning concurrently."""
    call_times = []

    async def mock_async_run(agent, messages, **kwargs):
        call_times.append(agent.name)
        if agent.name == "emotion_classifier":
            return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.8, "tone_suggestion": ""}))
        elif agent.name == "reasoning_validator":
            return _swarm_result(json.dumps({"effort_score": 6, "has_tried": True, "suggestions": []}))
        return _swarm_result("Async response.")

    pipeline.async_swarm.run = mock_async_run

    response = await pipeline.arespond("Test async")

    assert response.text == "Async response."
    # Both classifiers should have been called before persona
    assert "emotion_classifier" in call_times
    assert "reasoning_validator" in call_times
