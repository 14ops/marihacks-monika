"""Tests for the Swarm orchestrator."""

import json
import pytest

from monika.core.swarm import Agent, SwarmResult
from tests.conftest import make_completion, make_tool_call


def test_run_simple_response(mock_swarm, sample_agent):
    """Agent returns text with no tool calls."""
    mock_swarm.client.chat.completions.create.return_value = make_completion("Hello!")

    result = mock_swarm.run(sample_agent, [{"role": "user", "content": "Hi"}])

    assert isinstance(result, SwarmResult)
    assert result.final_response == "Hello!"
    assert result.agent is sample_agent


def test_run_with_tool_call(mock_swarm, sample_agent):
    """Agent calls a tool, then produces a final response."""

    def greet(name: str) -> str:
        return f"Bonjour {name}"

    sample_agent.register_tool(
        func=greet,
        description="Greet someone",
        parameters={"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
    )

    # First call: tool call. Second call: final response.
    mock_swarm.client.chat.completions.create.side_effect = [
        make_completion(None, tool_calls=[make_tool_call("greet", json.dumps({"name": "Alice"}))]),
        make_completion("I greeted Alice for you!"),
    ]

    result = mock_swarm.run(sample_agent, [{"role": "user", "content": "Say hi to Alice"}])

    assert result.final_response == "I greeted Alice for you!"
    assert any("Bonjour Alice" in str(m.get("content", "")) for m in result.messages)


def test_run_with_agent_handoff(mock_swarm, sample_agent):
    """Tool returns an Agent → handoff occurs."""
    other_agent = Agent(name="other", model="test", instructions="I am other.")

    def handoff() -> Agent:
        return other_agent

    sample_agent.register_tool(
        func=handoff,
        description="Hand off to other agent",
        parameters={"type": "object", "properties": {}},
    )

    mock_swarm.client.chat.completions.create.side_effect = [
        make_completion(None, tool_calls=[make_tool_call("handoff", "{}")]),
        make_completion("I am the other agent now!"),
    ]

    result = mock_swarm.run(sample_agent, [{"role": "user", "content": "transfer"}])

    assert result.agent is other_agent
    assert result.final_response == "I am the other agent now!"


def test_run_max_turns(mock_swarm, sample_agent):
    """Swarm stops after max_turns even if agent keeps calling tools."""

    def loop_tool() -> str:
        return "again"

    sample_agent.register_tool(
        func=loop_tool,
        description="Loops forever",
        parameters={"type": "object", "properties": {}},
    )

    # Always return tool calls, never a final response
    mock_swarm.client.chat.completions.create.return_value = make_completion(
        None, tool_calls=[make_tool_call("loop_tool", "{}")]
    )

    result = mock_swarm.run(sample_agent, [{"role": "user", "content": "loop"}], max_turns=3)

    assert result.final_response == "[Max turns reached]"


def test_execute_tool_unknown(mock_swarm, sample_agent):
    """Unknown tool name returns an error string."""
    mock_swarm.client.chat.completions.create.side_effect = [
        make_completion(None, tool_calls=[make_tool_call("nonexistent", "{}")]),
        make_completion("Handled error."),
    ]

    result = mock_swarm.run(sample_agent, [{"role": "user", "content": "test"}])
    assert any("unknown tool" in str(m.get("content", "")).lower() for m in result.messages)


def test_execute_tool_with_shared_context(mock_swarm, sample_agent):
    """Tool receives shared_context when it accepts a context parameter."""

    def context_tool(query: str, context: dict) -> str:
        context["last_query"] = query
        return f"stored: {query}"

    sample_agent.register_tool(
        func=context_tool,
        description="Uses context",
        parameters={"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
    )

    mock_swarm.client.chat.completions.create.side_effect = [
        make_completion(None, tool_calls=[make_tool_call("context_tool", json.dumps({"query": "test"}))]),
        make_completion("Done."),
    ]

    result = mock_swarm.run(sample_agent, [{"role": "user", "content": "test"}])
    assert mock_swarm.shared_context["last_query"] == "test"


@pytest.mark.asyncio
async def test_async_run_simple_response(mock_async_swarm, sample_agent):
    """Async swarm returns a simple response."""
    mock_async_swarm.client.chat.completions.create.return_value = make_completion("Async hello!")

    result = await mock_async_swarm.run(sample_agent, [{"role": "user", "content": "Hi"}])

    assert result.final_response == "Async hello!"
    assert result.agent is sample_agent
