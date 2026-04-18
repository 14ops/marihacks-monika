"""Tests for the Privacy Shield."""

from monika.core.privacy import PrivacyLevel, PrivacyShield


class TestPrivacyShield:
    def test_redact_email(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Contact me at john.doe@example.com please")
        assert "[EMAIL]" in result
        assert "john.doe@example.com" not in result

    def test_redact_phone_french(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Mon numero est 06 12 34 56 78")
        assert "[PHONE]" in result
        assert "06 12 34 56 78" not in result

    def test_redact_phone_international(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Call me at +33 6 12 34 56 78")
        assert "[PHONE]" in result

    def test_redact_ip_address(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Server is at 192.168.1.100")
        assert "[IP]" in result
        assert "192.168.1.100" not in result

    def test_redact_credit_card(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("My card is 4111-1111-1111-1111")
        assert "[CARD]" in result
        assert "4111-1111" not in result

    def test_redact_api_key_openai(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("My key is sk-abc123def456ghi789jkl012mno345")
        assert "[TOKEN]" in result
        assert "sk-abc123" not in result

    def test_redact_github_token(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Use ghp_abcdefghijklmnopqrstuvwxyz1234")
        assert "[TOKEN]" in result

    def test_redact_long_hex_string(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        hex_str = "a" * 32
        result = shield.redact(f"Secret: {hex_str}")
        assert "[TOKEN]" in result

    def test_redact_url_auth_params(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Visit https://api.example.com?api_key=secret123&other=ok")
        assert "[URL_AUTH]" in result

    def test_redact_french_ssn(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        result = shield.redact("Mon numero de secu est 185127510804219")
        assert "[SSN]" in result

    def test_no_redaction_when_off(self):
        shield = PrivacyShield(level=PrivacyLevel.OFF)
        text = "Email: test@test.com, IP: 10.0.0.1"
        assert shield.redact(text) == text

    def test_enabled_property(self):
        assert PrivacyShield(level=PrivacyLevel.OFF).enabled is False
        assert PrivacyShield(level=PrivacyLevel.MEMORY_ONLY).enabled is True
        assert PrivacyShield(level=PrivacyLevel.STRICT).enabled is True

    def test_redact_empty_string(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        assert shield.redact("") == ""

    def test_redact_no_pii(self):
        shield = PrivacyShield(level=PrivacyLevel.STRICT)
        text = "Comment fonctionnent les decorateurs en Python ?"
        assert shield.redact(text) == text

    def test_redact_multiple_pii(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        text = "Mon email est alice@test.fr et mon IP est 10.0.0.5"
        result = shield.redact(text)
        assert "[EMAIL]" in result
        assert "[IP]" in result
        assert "alice@test.fr" not in result
        assert "10.0.0.5" not in result

    def test_redact_messages(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        messages = [
            {"role": "user", "content": "My email is test@test.com"},
            {"role": "assistant", "content": "I noted your email."},
            {"role": "system", "content": "System prompt"},
        ]
        result = shield.redact_messages(messages)
        assert "[EMAIL]" in result[0]["content"]
        assert result[1]["content"] == "I noted your email."  # no PII, unchanged
        assert len(result) == 3

    def test_scan_finds_pii(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        findings = shield.scan("Contact test@example.com or 192.168.0.1")
        types = {f["type"] for f in findings}
        assert "EMAIL" in types
        assert "IP" in types

    def test_scan_no_pii(self):
        shield = PrivacyShield(level=PrivacyLevel.MEMORY_ONLY)
        findings = shield.scan("Just a normal sentence about Python.")
        assert len(findings) == 0
