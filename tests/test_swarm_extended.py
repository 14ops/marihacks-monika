"""Extended tests for Swarm — inspect-based context injection, tracing, edge cases."""

import asyncio
import json

import pytest

from monika.core.swarm import Agent, AsyncMonikaSwarm, MonikaSwarm, SwarmResult
from monika.core.tracing import SpanKind, Tracer
from tests.conftest import make_completion, make_tool_call


class TestContextInjection:
    """Tests for the inspect.signature-based context injection."""

    def test_tool_with_context_receives_shared_context(self, mock_swarm, sample_agent):
        """Tool with 'context' param gets shared_context injected."""

        def ctx_tool(msg: str, context: dict) -> str:
            context["seen"] = msg
            return f"got: {msg}"

        sample_agent.register_tool(
            func=ctx_tool,
            description="Uses context",
            parameters={"type": "object", "properties": {"msg": {"type": "string"}}, "required": ["msg"]},
        )

        mock_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("ctx_tool", json.dumps({"msg": "hello"}))]),
            make_completion("Done"),
        ]

        result = mock_swarm.run(sample_agent, [{"role": "user", "content": "test"}])
        assert mock_swarm.shared_context["seen"] == "hello"

    def test_tool_without_context_works(self, mock_swarm, sample_agent):
        """Tool without 'context' param works without injection."""

        def simple_tool(x: int) -> str:
            return str(x * 2)

        sample_agent.register_tool(
            func=simple_tool,
            description="Doubles a number",
            parameters={"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"]},
        )

        mock_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("simple_tool", json.dumps({"x": 5}))]),
            make_completion("Result is 10"),
        ]

        result = mock_swarm.run(sample_agent, [{"role": "user", "content": "test"}])
        assert "10" in str(result.messages)

    def test_tool_with_kwargs_and_context(self, mock_swarm, sample_agent):
        """Tool with **kwargs and context param."""

        def flexible_tool(query: str, context: dict, **kwargs) -> str:
            return f"{query} with context"

        sample_agent.register_tool(
            func=flexible_tool,
            description="Flexible",
            parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        )

        mock_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("flexible_tool", json.dumps({"query": "test"}))]),
            make_completion("Done"),
        ]

        result = mock_swarm.run(sample_agent, [{"role": "user", "content": "test"}])
        assert result.final_response == "Done"


class TestSwarmTracing:
    """Tests that swarm operations are correctly traced."""

    def test_llm_call_traced(self, sample_agent):
        """LLM calls produce LLM_CALL spans."""
        tracer = Tracer(enabled=True)
        swarm = MonikaSwarm.__new__(MonikaSwarm)
        from unittest.mock import MagicMock
        swarm.client = MagicMock()
        swarm.shared_context = {}
        swarm.tracer = tracer

        swarm.client.chat.completions.create.return_value = make_completion("Hello!")
        swarm.run(sample_agent, [{"role": "user", "content": "hi"}])

        llm_spans = [s for s in tracer.spans if s.kind == SpanKind.LLM_CALL]
        assert len(llm_spans) == 1
        assert llm_spans[0].agent_name == "test_agent"

    def test_tool_call_traced(self, sample_agent):
        """Tool calls produce TOOL_CALL spans."""
        tracer = Tracer(enabled=True)
        swarm = MonikaSwarm.__new__(MonikaSwarm)
        from unittest.mock import MagicMock
        swarm.client = MagicMock()
        swarm.shared_context = {}
        swarm.tracer = tracer

        def my_tool() -> str:
            return "result"

        sample_agent.register_tool(
            func=my_tool,
            description="Test",
            parameters={"type": "object", "properties": {}},
        )

        swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("my_tool", "{}")]),
            make_completion("Done"),
        ]
        swarm.run(sample_agent, [{"role": "user", "content": "test"}])

        tool_spans = [s for s in tracer.spans if s.kind == SpanKind.TOOL_CALL]
        assert len(tool_spans) == 1
        assert tool_spans[0].name == "tool:my_tool"

    def test_handoff_traced(self, sample_agent):
        """Agent handoffs produce AGENT_HANDOFF spans."""
        tracer = Tracer(enabled=True)
        swarm = MonikaSwarm.__new__(MonikaSwarm)
        from unittest.mock import MagicMock
        swarm.client = MagicMock()
        swarm.shared_context = {}
        swarm.tracer = tracer

        other = Agent(name="other", model="test", instructions="other agent")

        def handoff_tool() -> Agent:
            return other

        sample_agent.register_tool(
            func=handoff_tool,
            description="Handoff",
            parameters={"type": "object", "properties": {}},
        )

        swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("handoff_tool", "{}")]),
            make_completion("I'm the other agent"),
        ]
        result = swarm.run(sample_agent, [{"role": "user", "content": "transfer"}])

        handoff_spans = [s for s in tracer.spans if s.kind == SpanKind.AGENT_HANDOFF]
        assert len(handoff_spans) == 1
        assert "other" in handoff_spans[0].name
        assert result.agent is other

    def test_llm_error_traced(self, sample_agent):
        """LLM call errors are recorded in span."""
        tracer = Tracer(enabled=True)
        swarm = MonikaSwarm.__new__(MonikaSwarm)
        from unittest.mock import MagicMock
        swarm.client = MagicMock()
        swarm.shared_context = {}
        swarm.tracer = tracer

        swarm.client.chat.completions.create.side_effect = ConnectionError("refused")

        with pytest.raises(ConnectionError):
            swarm.run(sample_agent, [{"role": "user", "content": "hi"}])

        error_spans = [s for s in tracer.spans if s.error]
        assert len(error_spans) == 1
        assert "refused" in error_spans[0].error


class TestSwarmEdgeCases:
    def test_empty_messages(self, mock_swarm, sample_agent):
        """Running with empty messages list."""
        mock_swarm.client.chat.completions.create.return_value = make_completion("OK")
        result = mock_swarm.run(sample_agent, [])
        assert result.final_response == "OK"

    def test_none_content_response(self, mock_swarm, sample_agent):
        """Agent returns None content (e.g., tool-only response with no text)."""
        mock_swarm.client.chat.completions.create.return_value = make_completion(None)
        result = mock_swarm.run(sample_agent, [{"role": "user", "content": "test"}])
        assert result.final_response == ""

    def test_max_turns_one(self, mock_swarm, sample_agent):
        """Single turn with tool call hits max_turns."""
        def loop() -> str:
            return "loop"

        sample_agent.register_tool(
            func=loop, description="Loop", parameters={"type": "object", "properties": {}},
        )
        mock_swarm.client.chat.completions.create.return_value = make_completion(
            None, tool_calls=[make_tool_call("loop", "{}")]
        )

        result = mock_swarm.run(sample_agent, [{"role": "user", "content": "x"}], max_turns=1)
        assert result.final_response == "[Max turns reached]"

    @pytest.mark.asyncio
    async def test_async_tool_call(self, mock_async_swarm, sample_agent):
        """Async swarm handles tool calls."""
        def greet(name: str) -> str:
            return f"Hi {name}"

        sample_agent.register_tool(
            func=greet, description="Greet",
            parameters={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
        )

        mock_async_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("greet", json.dumps({"name": "Bob"}))]),
            make_completion("Greeted Bob!"),
        ]

        result = await mock_async_swarm.run(sample_agent, [{"role": "user", "content": "hi"}])
        assert result.final_response == "Greeted Bob!"

    @pytest.mark.asyncio
    async def test_async_agent_handoff(self, mock_async_swarm, sample_agent):
        """Async swarm handles agent handoffs."""
        other = Agent(name="specialist", model="test", instructions="specialist agent")

        def transfer() -> Agent:
            return other

        sample_agent.register_tool(
            func=transfer, description="Transfer",
            parameters={"type": "object", "properties": {}},
        )

        mock_async_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("transfer", "{}")]),
            make_completion("Specialist here."),
        ]

        result = await mock_async_swarm.run(sample_agent, [{"role": "user", "content": "help"}])
        assert result.agent is other
        assert result.final_response == "Specialist here."

    def test_tool_dict_result_is_serialized(self, mock_swarm, sample_agent):
        """Structured tool outputs are serialized as JSON strings."""

        def stats_tool(topic: str) -> dict:
            return {"topic": topic, "count": 3}

        sample_agent.register_tool(
            func=stats_tool,
            description="Return stats",
            parameters={"type": "object", "properties": {"topic": {"type": "string"}}, "required": ["topic"]},
        )

        mock_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("stats_tool", json.dumps({"topic": "python"}))]),
            make_completion("Done"),
        ]

        result = mock_swarm.run(sample_agent, [{"role": "user", "content": "stats"}])
        assert result.final_response == "Done"
        assert any('"topic": "python"' in str(m.get("content", "")) for m in result.messages)

    def test_async_tool_function_is_awaited(self, mock_async_swarm, sample_agent):
        """Async tool functions are awaited by the async swarm."""

        async def async_greet(name: str) -> str:
            return f"Hello {name}"

        sample_agent.register_tool(
            func=async_greet,
            description="Greet asynchronously",
            parameters={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
        )

        mock_async_swarm.client.chat.completions.create.side_effect = [
            make_completion(None, tool_calls=[make_tool_call("async_greet", json.dumps({"name": "Monika"}))]),
            make_completion("All done"),
        ]

        result = asyncio.run(mock_async_swarm.run(sample_agent, [{"role": "user", "content": "hello"}]))
        assert result.final_response == "All done"
        assert any("Hello Monika" in str(m.get("content", "")) for m in result.messages)
