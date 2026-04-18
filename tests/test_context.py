"""Tests for the Context Budget Manager."""

from monika.core.context import ContextBudget, estimate_tokens, estimate_messages_tokens


class TestTokenEstimation:
    def test_estimate_tokens_empty(self):
        assert estimate_tokens("") == 0

    def test_estimate_tokens_single_word(self):
        assert estimate_tokens("hello") >= 1

    def test_estimate_tokens_sentence(self):
        tokens = estimate_tokens("This is a test sentence with seven words")
        # ~7 words * 1.3 = ~9 tokens
        assert 7 <= tokens <= 15

    def test_estimate_messages_tokens(self):
        messages = [
            {"role": "user", "content": "Hello there"},
            {"role": "assistant", "content": "Hi how can I help"},
        ]
        tokens = estimate_messages_tokens(messages)
        # 2 messages * 4 overhead + word tokens
        assert tokens > 8


class TestContextBudget:
    def test_analyze(self):
        budget = ContextBudget(max_tokens=4096)
        bd = budget.analyze(
            system_prompt="You are a helpful assistant.",
            analysis_block="Emotion: curious. Effort: 7/10.",
            conversation_history=[
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"},
            ],
            user_message="How do decorators work?",
        )
        assert bd.total > 0
        assert bd.max_tokens == 4096
        assert 0 < bd.usage_percent < 100
        assert bd.system_prompt > 0
        assert bd.user_message > 0

    def test_needs_compression_false(self):
        budget = ContextBudget(max_tokens=4096)
        assert not budget.needs_compression(
            system_prompt="Short prompt.",
            analysis_block="Short analysis.",
            conversation_history=[{"role": "user", "content": "Hi"}],
            user_message="Hello",
        )

    def test_needs_compression_true(self):
        budget = ContextBudget(max_tokens=100)  # Very small budget
        long_history = [
            {"role": "user", "content": "word " * 50},
            {"role": "assistant", "content": "response " * 50},
        ] * 5
        assert budget.needs_compression(
            system_prompt="System prompt " * 10,
            analysis_block="Analysis " * 10,
            conversation_history=long_history,
            user_message="New question here",
        )

    def test_compress_history_no_compression_needed(self):
        budget = ContextBudget(max_tokens=4096)
        messages = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi!"},
        ]
        result = budget.compress_history(messages)
        assert result == messages  # No change needed

    def test_compress_history_reduces_messages(self):
        budget = ContextBudget(max_tokens=200, keep_recent_turns=2)

        # Create 10 turns of conversation (20 messages)
        messages = []
        for i in range(10):
            messages.append({"role": "user", "content": f"Question number {i} about Python programming and decorators"})
            messages.append({"role": "assistant", "content": f"Answer number {i} explaining the concept in detail"})

        result = budget.compress_history(messages, target_tokens=150)

        # Should be compressed: 1 summary + 4 recent messages (2 turns)
        assert len(result) < len(messages)
        # First message should be the summary
        assert "Previously" in result[0]["content"]
        # Last messages should be the most recent turns
        assert "Question number 9" in result[-2]["content"]

    def test_compress_history_empty(self):
        budget = ContextBudget(max_tokens=100)
        assert budget.compress_history([]) == []

    def test_compress_history_keeps_recent(self):
        budget = ContextBudget(max_tokens=100, keep_recent_turns=2)
        messages = [
            {"role": "user", "content": "Old question"},
            {"role": "assistant", "content": "Old answer"},
            {"role": "user", "content": "Recent question 1"},
            {"role": "assistant", "content": "Recent answer 1"},
            {"role": "user", "content": "Recent question 2"},
            {"role": "assistant", "content": "Recent answer 2"},
        ]
        result = budget.compress_history(messages, target_tokens=50)

        # Recent 2 turns (4 messages) should be preserved
        assert any("Recent question 2" in m.get("content", "") for m in result)
        assert any("Recent answer 2" in m.get("content", "") for m in result)

    def test_breakdown_as_dict(self):
        budget = ContextBudget(max_tokens=4096)
        bd = budget.analyze("prompt", "analysis", [], "message")
        d = bd.as_dict()
        assert "usage_percent" in d
        assert "total" in d
        assert "max_tokens" in d
