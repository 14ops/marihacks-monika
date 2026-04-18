"""Tests for the Voice pipeline."""

from unittest.mock import MagicMock, patch, AsyncMock
from dataclasses import dataclass

import pytest


class TestWhisperSTT:
    def test_transcribe(self):
        """Whisper transcribes audio file to text."""
        with patch("monika.voice.stt.WhisperSTT.__init__", return_value=None):
            from monika.voice.stt import WhisperSTT

            stt = WhisperSTT.__new__(WhisperSTT)

            @dataclass
            class MockSegment:
                text: str

            @dataclass
            class MockInfo:
                duration: float

            stt.model = MagicMock()
            stt.model.transcribe.return_value = (
                [MockSegment("Bonjour"), MockSegment("le monde")],
                MockInfo(duration=2.5),
            )
            stt.language = "fr"

            result = stt.transcribe("/fake/audio.wav")
            assert result == "Bonjour le monde"


class TestPiperTTS:
    def test_speak_subprocess(self):
        """Piper TTS synthesizes via subprocess."""
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0, stderr=b"")

            from monika.voice.tts import PiperTTS

            tts = PiperTTS.__new__(PiperTTS)
            tts.model_path = "/fake/model.onnx"
            tts.voice = "fr_FR-siwis-medium"
            tts._use_subprocess = True

            result = tts._speak_subprocess("Bonjour", "/tmp/test.wav")
            assert result == "/tmp/test.wav"
            mock_run.assert_called_once()

    def test_speak_empty_text(self):
        """Empty text returns None."""
        from monika.voice.tts import PiperTTS

        tts = PiperTTS.__new__(PiperTTS)
        tts.model_path = None
        tts.voice = "test"
        tts._use_subprocess = True

        result = tts.speak("")
        assert result is None


class TestVoicePipeline:
    @pytest.mark.asyncio
    async def test_listen_and_respond_flow(self):
        """Full voice flow: record → transcribe → respond → speak."""
        with patch("monika.voice.pipeline.record_audio", return_value="/tmp/test.wav"), \
             patch("monika.voice.pipeline.play_audio"), \
             patch("monika.voice.pipeline.Path") as MockPath:

            MockPath.return_value.unlink = MagicMock()

            from monika.voice.pipeline import VoicePipeline

            vp = VoicePipeline.__new__(VoicePipeline)

            # Mock STT
            vp.stt = MagicMock()
            vp.stt.transcribe.return_value = "Bonjour Monika"

            # Mock TTS
            vp.tts = MagicMock()
            vp.tts.speak.return_value = "/tmp/response.wav"

            # Mock pipeline
            mock_response = MagicMock()
            mock_response.text = "Salut ! Qu'as-tu essaye ?"
            mock_response.effort_score = 3
            mock_response.emotion = "curious"

            vp.pipeline = MagicMock()
            vp.pipeline.arespond = AsyncMock(return_value=mock_response)

            response = await vp.listen_and_respond()

            assert response is not None
            assert response.text == "Salut ! Qu'as-tu essaye ?"
            vp.stt.transcribe.assert_called_once()
            vp.tts.speak.assert_called_once_with("Salut ! Qu'as-tu essaye ?")


class TestVoiceAvailability:
    def test_voice_module_imports(self):
        """Voice __init__ exports VOICE_AVAILABLE flag."""
        # This tests the import mechanism — actual availability depends on deps
        from monika.voice import VOICE_AVAILABLE
        assert isinstance(VOICE_AVAILABLE, bool)
