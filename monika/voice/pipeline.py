"""
Voice Pipeline — Orchestrates STT → Monika Pipeline → TTS.

Provides a voice-based interaction loop as an alternative to text input.
"""

from __future__ import annotations

import logging
from pathlib import Path

from monika.voice.stt import WhisperSTT, record_audio
from monika.voice.tts import PiperTTS, play_audio

logger = logging.getLogger(__name__)


class VoicePipeline:
    """
    Full voice interaction: listen → transcribe → think → speak.

    Wraps the MonikaPipeline with audio I/O.
    """

    def __init__(
        self,
        monika_pipeline,
        stt_model: str = "base",
        tts_model_path: str | None = None,
        language: str = "fr",
    ):
        self.pipeline = monika_pipeline
        self.stt = WhisperSTT(model_size=stt_model, language=language)
        self.tts = PiperTTS(model_path=tts_model_path)

    async def listen_and_respond(self):
        """Record audio, transcribe, get Monika's response, and speak it."""
        import asyncio

        # Record audio (blocking I/O, run in thread)
        audio_path = await asyncio.to_thread(record_audio)

        try:
            # Transcribe
            text = await asyncio.to_thread(self.stt.transcribe, audio_path)
            if not text.strip():
                logger.info("No speech detected")
                return None

            print(f"  [Tu as dit : {text}]")

            # Get Monika's response
            response = await self.pipeline.arespond(text)

            # Speak the response
            wav_path = await asyncio.to_thread(self.tts.speak, response.text)
            if wav_path:
                await asyncio.to_thread(play_audio, wav_path)
                Path(wav_path).unlink(missing_ok=True)

            return response
        finally:
            Path(audio_path).unlink(missing_ok=True)

    def listen_and_respond_sync(self):
        """Synchronous version of listen_and_respond."""
        audio_path = record_audio()

        try:
            text = self.stt.transcribe(audio_path)
            if not text.strip():
                logger.info("No speech detected")
                return None

            print(f"  [Tu as dit : {text}]")
            response = self.pipeline.respond(text)

            wav_path = self.tts.speak(response.text)
            if wav_path:
                play_audio(wav_path)
                Path(wav_path).unlink(missing_ok=True)

            return response
        finally:
            Path(audio_path).unlink(missing_ok=True)
