"""Extended tests for Privacy Shield — false positives, edge cases, coverage gaps."""

from monika.core.privacy import PrivacyLevel, PrivacyShield


class TestPrivacyFalsePositives:
    def test_short_hex_not_matched(self):
        """Short hex strings (< 32 chars) should NOT be caught as tokens."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        # Git short SHA
        result = shield.redact("Commit abc123f is good")
        assert "abc123f" in result  # NOT redacted

    def test_normal_numbers_not_matched_as_ssn(self):
        """Regular numbers that happen to start with 1/2 shouldn't be SSN."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        # Short number
        result = shield.redact("Port 1234 is open")
        assert "1234" in result

    def test_ip_like_version_numbers(self):
        """Version numbers like 3.11.0 should NOT match IP pattern."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("Python 3.11.0 is great")
        assert "3.11.0" in result

    def test_card_pattern_requires_separators(self):
        """16 digits without separators should NOT match CARD pattern."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        # CARD pattern requires separators (dash or space)
        result = shield.redact("Number: 4111111111111111")
        # This is a 16-digit number — won't match CARD (needs separators)
        # But may match SSN if starts with 1 or 2
        assert "[CARD]" not in result


class TestPrivacyPatternOrdering:
    def test_card_before_phone(self):
        """Credit card numbers should be caught as CARD, not PHONE."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("Card: 4111-1111-1111-1111")
        assert "[CARD]" in result
        assert "[PHONE]" not in result

    def test_ssn_before_phone(self):
        """French SSN should be caught as SSN, not PHONE."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("SSN: 185127510804219")
        assert "[SSN]" in result


class TestPrivacyTokenPatterns:
    def test_gitlab_token(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("Token: glpat-abcdefghijklmnopqrstuvwx")
        assert "[TOKEN]" in result

    def test_slack_token(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("Slack: xoxb-abcdefghijklmnopqrstuvwx")
        assert "[TOKEN]" in result

    def test_aws_key(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("AWS: AKIAIOSFODNN7EXAMPLE1234")
        assert "[TOKEN]" in result


class TestPrivacyURLAuth:
    def test_password_in_url(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("url: https://host.com?password=secret123")
        assert "[URL_AUTH]" in result
        assert "secret123" not in result

    def test_access_token_in_url(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("https://api.com?access_token=abc123xyz")
        assert "[URL_AUTH]" in result

    def test_case_insensitive_url_auth(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        result = shield.redact("API_KEY=MySecretKey123")
        assert "[URL_AUTH]" in result


class TestPrivacyLevels:
    def test_memory_only_redacts(self):
        """MEMORY_ONLY level redacts."""
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        assert shield.enabled is True
        assert "[EMAIL]" in shield.redact("user@test.com")

    def test_strict_redacts(self):
        """STRICT level redacts."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        assert shield.enabled is True
        assert "[EMAIL]" in shield.redact("user@test.com")

    def test_off_does_not_redact(self):
        """OFF level passes through."""
        shield = PrivacyShield(level=PrivacyLevel.OFF)
        assert shield.enabled is False
        assert shield.redact("user@test.com") == "user@test.com"

    def test_redact_messages_off(self):
        """OFF level passes messages through unchanged."""
        shield = PrivacyShield(level=PrivacyLevel.OFF)
        msgs = [{"role": "user", "content": "user@test.com"}]
        assert shield.redact_messages(msgs) is msgs  # same object

    def test_redact_messages_preserves_structure(self):
        """Redacted messages keep all original keys."""
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        msgs = [
            {"role": "user", "content": "my email is a@b.com", "name": "human"},
            {"role": "assistant", "content": None},  # no content
        ]
        result = shield.redact_messages(msgs)
        assert result[0]["role"] == "user"
        assert result[0]["name"] == "human"
        assert "[EMAIL]" in result[0]["content"]
        # Message without content passes through
        assert result[1]["content"] is None


class TestPrivacyScan:
    def test_scan_returns_positions(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        findings = shield.scan("Email: test@example.com here")
        assert len(findings) >= 1
        f = findings[0]
        assert f["type"] == "EMAIL"
        assert f["start"] >= 0
        assert f["end"] > f["start"]
        assert f["match"] == "test@example.com"

    def test_scan_multiple_types(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        text = "Email test@x.com and IP 10.0.0.1 and card 4111-2222-3333-4444"
        findings = shield.scan(text)
        types = {f["type"] for f in findings}
        assert "EMAIL" in types
        assert "IP" in types
        assert "CARD" in types
