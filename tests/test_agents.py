"""Tests for agent creation and configuration."""

from monika.agents.emotion import create_emotion_classifier
from monika.agents.persona import create_monika_agent
from monika.agents.reasoning import create_reasoning_validator
from monika.core.swarm import Agent


def test_monika_agent_creation():
    agent = create_monika_agent(model="llama3.1:8b")
    assert agent.name == "monika_persona"
    assert agent.model == "llama3.1:8b"
    assert len(agent.instructions) > 100


def test_monika_agent_custom_model():
    agent = create_monika_agent(model="mistral:7b")
    assert agent.model == "mistral:7b"


def test_monika_instructions_contain_effort_rules():
    agent = create_monika_agent()
    assert "effort_score" in agent.instructions
    assert "NEVER" in agent.instructions
    assert "socratic" in agent.instructions.lower() or "question" in agent.instructions.lower()


def test_reasoning_agent_creation():
    agent = create_reasoning_validator(model="phi3:mini")
    assert agent.name == "reasoning_validator"
    assert agent.model == "phi3:mini"
    assert "effort_score" in agent.instructions


def test_reasoning_instructions_json_format():
    agent = create_reasoning_validator()
    assert "JSON" in agent.instructions
    assert "has_tried" in agent.instructions
    assert "suggestions" in agent.instructions


def test_emotion_agent_creation():
    agent = create_emotion_classifier(model="phi3:mini")
    assert agent.name == "emotion_classifier"
    assert agent.model == "phi3:mini"


def test_emotion_instructions_emotions_list():
    agent = create_emotion_classifier()
    for emotion in ["frustrated", "lazy", "curious", "confident", "confused"]:
        assert emotion in agent.instructions


def test_emotion_instructions_json_format():
    agent = create_emotion_classifier()
    assert "JSON" in agent.instructions
    assert "confidence" in agent.instructions
    assert "tone_suggestion" in agent.instructions


def test_agent_register_tool():
    agent = Agent(name="test", model="test", instructions="test")

    def my_tool(query: str) -> str:
        return f"result: {query}"

    agent.register_tool(
        func=my_tool,
        description="A test tool",
        parameters={
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    )

    assert len(agent.tools) == 1
    assert agent.tools[0]["function"]["name"] == "my_tool"
    assert "my_tool" in agent.tool_map
    assert agent.tool_map["my_tool"]("hello") == "result: hello"
