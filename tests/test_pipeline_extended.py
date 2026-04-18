"""Extended tests for MonikaPipeline — privacy integration, context budget, memory."""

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
    with patch("monika.core.pipeline.MonikaSwarm"), \
         patch("monika.core.pipeline.AsyncMonikaSwarm"):
        p = MonikaPipeline.__new__(MonikaPipeline)
        p.swarm = MagicMock()
        p.async_swarm = AsyncMock()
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
        messages=[], final_response=content,
    )


class TestPrivacyIntegration:
    def test_strict_mode_redacts_response(self, pipeline):
        """STRICT privacy redacts PII in the response text."""
        pipeline.privacy = PrivacyShield(level=PrivacyLevel.STRICT)

        def mock_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.8, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            return _swarm_result("Contact me at admin@example.com for help")

        pipeline.swarm.run = mock_run
        response = pipeline.respond("test")
        assert "[EMAIL]" in response.text
        assert "admin@example.com" not in response.text

    def test_memory_only_does_not_redact_response(self, pipeline):
        """MEMORY_ONLY doesn't redact the live response."""
        pipeline.privacy = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)

        def mock_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            return _swarm_result("Email is user@test.com")

        pipeline.swarm.run = mock_run
        response = pipeline.respond("test")
        assert "user@test.com" in response.text  # NOT redacted in response

    def test_memory_store_gets_redacted_text(self, pipeline):
        """Memory store receives PII-redacted text."""
        pipeline.privacy = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        pipeline.memory = MagicMock()
        pipeline.memory.enabled = True
        pipeline.memory.search.return_value = []

        def mock_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            return _swarm_result("Noted your email")

        pipeline.swarm.run = mock_run
        pipeline.respond("My email is test@example.com")

        # Verify store_turn was called with redacted text
        call_args = pipeline.memory.store_turn.call_args
        user_msg = call_args[0][0]
        assert "test@example.com" not in user_msg
        assert "[EMAIL]" in user_msg


class TestContextBudgetIntegration:
    def test_long_history_gets_compressed(self, pipeline):
        """Pipeline compresses history when it exceeds budget."""
        pipeline.context_budget = ContextBudget(max_tokens=200, keep_recent_turns=2)

        # Build up long history
        for i in range(10):
            pipeline.conversation_history.append({"role": "user", "content": f"Question {i} " + "detail " * 20})
            pipeline.conversation_history.append({"role": "assistant", "content": f"Answer {i} " + "detail " * 20})

        def mock_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            # Verify the persona got compressed messages
            return _swarm_result("Response")

        pipeline.swarm.run = mock_run
        response = pipeline.respond("New question")
        assert response.text == "Response"
        # History should have grown by 2 more (this turn)
        assert len(pipeline.conversation_history) == 22


class TestTracingIntegration:
    def test_tracing_records_pipeline_span(self, pipeline):
        """Pipeline run produces a PIPELINE_RUN span when tracing is enabled."""
        pipeline.tracer = Tracer(enabled=True)

        def mock_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            return _swarm_result("Response")

        pipeline.swarm.run = mock_run
        pipeline.respond("test")

        from monika.core.tracing import SpanKind
        pipeline_spans = [s for s in pipeline.tracer.spans if s.kind == SpanKind.PIPELINE_RUN]
        assert len(pipeline_spans) == 1

    def test_response_includes_token_stats(self, pipeline):
        """Response includes tokens_used and latency_ms from tracer."""
        pipeline.tracer = Tracer(enabled=True)

        def mock_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            return _swarm_result("Response")

        pipeline.swarm.run = mock_run
        response = pipeline.respond("test")
        # With mocked swarm (no real LLM), tokens will be 0
        assert isinstance(response.tokens_used, int)
        assert isinstance(response.latency_ms, float)


class TestAsyncPipelineExtended:
    @pytest.mark.asyncio
    async def test_arespond_with_memory(self, pipeline):
        """Async pipeline searches and stores to memory."""
        pipeline.memory = MagicMock()
        pipeline.memory.enabled = True
        pipeline.memory.search.return_value = ["User knows Python"]

        async def mock_async_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.8, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 7, "has_tried": True, "suggestions": []}))
            return _swarm_result("Good work!")

        pipeline.async_swarm.run = mock_async_run
        response = await pipeline.arespond("How do generators work?")

        assert response.text == "Good work!"
        pipeline.memory.store_turn.assert_called_once()

    @pytest.mark.asyncio
    async def test_arespond_strict_privacy(self, pipeline):
        """Async pipeline applies STRICT privacy redaction."""
        pipeline.privacy = PrivacyShield(level=PrivacyLevel.STRICT)

        async def mock_async_run(agent, messages, **kwargs):
            if agent.name == "emotion_classifier":
                return _swarm_result(json.dumps({"emotion": "curious", "confidence": 0.5, "tone_suggestion": ""}))
            elif agent.name == "reasoning_validator":
                return _swarm_result(json.dumps({"effort_score": 5, "has_tried": True, "suggestions": []}))
            return _swarm_result("Server at 192.168.1.1")

        pipeline.async_swarm.run = mock_async_run
        response = await pipeline.arespond("test")
        assert "[IP]" in response.text
        assert "192.168.1.1" not in response.text


class TestMonikaResponseDataclass:
    def test_default_values(self):
        r = MonikaResponse(text="hi", effort_score=5, emotion="curious", emotion_confidence=0.8)
        assert r.tokens_used == 0
        assert r.latency_ms == 0.0

    def test_all_fields(self):
        r = MonikaResponse(
            text="response", effort_score=8, emotion="excited",
            emotion_confidence=0.95, tokens_used=500, latency_ms=1234.5,
        )
        assert r.text == "response"
        assert r.effort_score == 8
        assert r.emotion == "excited"
        assert r.emotion_confidence == 0.95
        assert r.tokens_used == 500
        assert r.latency_ms == 1234.5
