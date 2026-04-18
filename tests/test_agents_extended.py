"""Extended tests for agents — tool registration edge cases, instruction validation."""

from monika.agents.emotion import create_emotion_classifier
from monika.agents.persona import create_monika_agent
from monika.agents.reasoning import create_reasoning_validator
from monika.core.swarm import Agent


class TestAgentDefaults:
    def test_monika_default_model(self):
        agent = create_monika_agent()
        assert agent.model  # has a default
        assert agent.name == "monika_persona"

    def test_reasoning_default_model(self):
        agent = create_reasoning_validator()
        assert agent.model
        assert agent.name == "reasoning_validator"

    def test_emotion_default_model(self):
        agent = create_emotion_classifier()
        assert agent.model
        assert agent.name == "emotion_classifier"


class TestAgentInstructionQuality:
    def test_persona_effort_tiers(self):
        """Persona instructions cover all effort score tiers."""
        agent = create_monika_agent()
        # Should reference different effort levels
        assert "0" in agent.instructions
        assert "10" in agent.instructions

    def test_reasoning_scoring_rubric(self):
        """Reasoning instructions have a scoring rubric."""
        agent = create_reasoning_validator()
        inst = agent.instructions
        assert "0" in inst
        assert "10" in inst
        assert "effort_score" in inst

    def test_emotion_all_emotions_listed(self):
        """All 7 emotions are in the instructions."""
        agent = create_emotion_classifier()
        expected = ["frustrated", "lazy", "curious", "confident", "confused", "excited", "anxious"]
        for emotion in expected:
            assert emotion in agent.instructions, f"Missing emotion: {emotion}"


class TestToolRegistration:
    def test_register_multiple_tools(self):
        agent = Agent(name="test", model="test", instructions="test")

        def tool_a(x: str) -> str:
            return x

        def tool_b(y: int) -> str:
            return str(y)

        agent.register_tool(tool_a, "Tool A", {"type": "object", "properties": {"x": {"type": "string"}}})
        agent.register_tool(tool_b, "Tool B", {"type": "object", "properties": {"y": {"type": "integer"}}})

        assert len(agent.tools) == 2
        assert len(agent.tool_map) == 2
        assert "tool_a" in agent.tool_map
        assert "tool_b" in agent.tool_map

    def test_tool_definition_format(self):
        agent = Agent(name="test", model="test", instructions="test")

        def search(query: str) -> str:
            return query

        agent.register_tool(
            search, "Search for something",
            {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
        )

        tool = agent.tools[0]
        assert tool["type"] == "function"
        assert tool["function"]["name"] == "search"
        assert tool["function"]["description"] == "Search for something"
        assert "query" in tool["function"]["parameters"]["properties"]

    def test_agent_no_tools_by_default(self):
        agent = Agent(name="test", model="test", instructions="test")
        assert agent.tools == []
        assert agent.tool_map == {}

    def test_tool_overwrites_same_name(self):
        """Registering a tool with the same function name adds duplicate entries."""
        agent = Agent(name="test", model="test", instructions="test")

        def my_tool() -> str:
            return "v1"

        agent.register_tool(my_tool, "V1", {"type": "object", "properties": {}})

        def my_tool() -> str:
            return "v2"

        agent.register_tool(my_tool, "V2", {"type": "object", "properties": {}})

        # tool_map has the latest (same key)
        assert agent.tool_map["my_tool"]() == "v2"
        # But tools list has both definitions
        assert len(agent.tools) == 2
