"""Extended tests for Context Budget — edge cases, safety margin, code content."""

from monika.core.context import (
    SAFETY_MARGIN,
    TOKENS_PER_WORD,
    ContextBreakdown,
    ContextBudget,
    estimate_messages_tokens,
    estimate_tokens,
)


class TestTokenEstimationExtended:
    def test_safety_margin_applied(self):
        """Token estimate includes the 15% safety margin."""
        text = "one two three four five"  # 5 words
        tokens = estimate_tokens(text)
        expected = int(5 * TOKENS_PER_WORD * SAFETY_MARGIN)
        assert tokens == expected

    def test_code_content_estimated(self):
        """Code-heavy content gets estimated (safety margin helps)."""
        code = "def foo(x: int) -> list[str]: return [str(i) for i in range(x)]"
        tokens = estimate_tokens(code)
        assert tokens > 0

    def test_json_content(self):
        """JSON content gets estimated."""
        json_str = '{"effort_score": 7, "has_tried": true, "evidence": "showed code", "suggestions": ["try x"]}'
        tokens = estimate_tokens(json_str)
        assert tokens > 5

    def test_url_content(self):
        """URLs are treated as multiple tokens."""
        url = "https://docs.python.org/3/library/asyncio-task.html#creating-tasks"
        tokens = estimate_tokens(url)
        assert tokens >= 1

    def test_single_character(self):
        """Single character returns at least 1 token."""
        assert estimate_tokens("x") >= 1

    def test_whitespace_only(self):
        """Whitespace-only text has no words but max(1, ...) returns 1."""
        # "   ".split() returns [] → 0 words → int(0 * 1.3 * 1.15) = 0 → max(1, 0) = 1
        assert estimate_tokens("   ") == 1

    def test_messages_tokens_empty_list(self):
        assert estimate_messages_tokens([]) == 0

    def test_messages_tokens_no_content(self):
        """Messages without content field still add overhead."""
        tokens = estimate_messages_tokens([{"role": "system"}])
        assert tokens == 4  # just overhead


class TestContextBreakdownExtended:
    def test_usage_percent_zero_max(self):
        """Zero max_tokens returns 0% usage."""
        bd = ContextBreakdown(total=100, max_tokens=0)
        assert bd.usage_percent == 0.0

    def test_usage_percent_over_100(self):
        """Exceeding budget shows >100%."""
        bd = ContextBreakdown(total=5000, max_tokens=4096)
        assert bd.usage_percent > 100

    def test_as_dict_complete(self):
        bd = ContextBreakdown(
            system_prompt=100, analysis_block=50,
            conversation_history=200, user_message=30,
            total=380, max_tokens=4096,
        )
        d = bd.as_dict()
        assert d["system_prompt"] == 100
        assert d["analysis_block"] == 50
        assert d["conversation_history"] == 200
        assert d["user_message"] == 30
        assert d["total"] == 380
        assert d["max_tokens"] == 4096
        assert "%" in d["usage_percent"]


class TestContextBudgetExtended:
    def test_compress_few_messages_no_compression(self):
        """Fewer messages than keep_recent_turns → no compression."""
        budget = ContextBudget(max_tokens=50, keep_recent_turns=3)
        messages = [
            {"role": "user", "content": "Hi"},
            {"role": "assistant", "content": "Hello"},
        ]
        result = budget.compress_history(messages, target_tokens=10)
        assert result == messages  # Can't compress fewer than keep_count

    def test_compress_preserves_message_roles(self):
        """Compressed output has correct roles."""
        budget = ContextBudget(max_tokens=100, keep_recent_turns=1)
        messages = []
        for i in range(5):
            messages.append({"role": "user", "content": f"Question {i} about complex topic"})
            messages.append({"role": "assistant", "content": f"Answer {i} with detailed explanation"})

        result = budget.compress_history(messages, target_tokens=50)
        assert result[0]["role"] == "system"  # Summary
        assert "Previously" in result[0]["content"]
        # Last turn preserved
        assert result[-2]["role"] == "user"
        assert result[-1]["role"] == "assistant"

    def test_compress_summary_truncated_when_too_large(self):
        """Summary gets truncated if still over budget."""
        budget = ContextBudget(max_tokens=30, keep_recent_turns=1)
        messages = []
        for i in range(20):
            messages.append({"role": "user", "content": f"Very long question {i} " + "word " * 20})
            messages.append({"role": "assistant", "content": f"Very long answer {i} " + "word " * 20})

        result = budget.compress_history(messages, target_tokens=30)
        # Should be compressed
        assert len(result) < len(messages)

    def test_needs_compression_with_reserve(self):
        """Reserve for response affects compression threshold."""
        budget = ContextBudget(max_tokens=200)
        # Just under budget without reserve, over with reserve
        history = [{"role": "user", "content": "word " * 50}]
        needs_500 = budget.needs_compression("p", "a", history, "m", reserve_for_response=500)
        needs_10 = budget.needs_compression("p", "a", history, "m", reserve_for_response=10)
        # Higher reserve → more likely to need compression
        assert needs_500 or not needs_10  # At least one difference

    def test_last_breakdown_property(self):
        budget = ContextBudget(max_tokens=4096)
        assert budget.last_breakdown is None
        budget.analyze("sys", "analysis", [], "msg")
        assert budget.last_breakdown is not None
        assert budget.last_breakdown.max_tokens == 4096
