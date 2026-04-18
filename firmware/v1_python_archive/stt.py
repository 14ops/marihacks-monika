"""
Just Monika — Speech-to-Text Module
Uses faster-whisper for efficient local transcription.
NOTE: This module is from the v1 (Orange Pi 5) firmware. For Icarus v2.0,
STT will run on the Coral Edge TPU via TFLite (micro-whisper/wav2letter).
This file is retained as reference for the server-side STT pipeline.
"""

import asyncio
import io
import wave
import time
from typing import Optional

from audio_io import AudioInput, MIC_SAMPLE_RATE, MIC_CHANNELS, MIC_SAMPLE_WIDTH


# Model configuration
WHISPER_MODEL = "base"        # Options: tiny, base, small (base = best speed/accuracy tradeoff)
WHISPER_DEVICE = "cpu"        # "cpu" or "cuda" — Orange Pi 5 uses CPU (no CUDA)
WHISPER_COMPUTE_TYPE = "int8" # int8 quantization for speed on ARM
WHISPER_LANGUAGE = "en"       # Lock to English for faster decoding
WHISPER_BEAM_SIZE = 3         # Lower beam = faster, slightly less accurate
WHISPER_VAD_FILTER = True     # Filter out non-speech segments


class WhisperSTT:
    """Local speech-to-text using faster-whisper."""

    def __init__(self, model_size: str = WHISPER_MODEL, device: str = WHISPER_DEVICE,
                 compute_type: str = WHISPER_COMPUTE_TYPE):
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.model = None
        self._loaded = False

    async def load(self):
        """Load the Whisper model. Call once at startup."""
        print(f"[STT] Loading Whisper model: {self.model_size} ({self.compute_type})...")
        start = time.time()

        await asyncio.get_event_loop().run_in_executor(None, self._load_sync)

        elapsed = time.time() - start
        print(f"[STT] Model loaded in {elapsed:.1f}s")
        self._loaded = True

    def _load_sync(self):
        """Synchronous model loading."""
        try:
            from faster_whisper import WhisperModel
            self.model = WhisperModel(
                self.model_size,
                device=self.device,
                compute_type=self.compute_type
            )
        except ImportError:
            print("[STT] faster-whisper not installed, using mock transcription")
            self.model = None

    async def transcribe(self, audio_data: bytes, sample_rate: int = MIC_SAMPLE_RATE) -> Optional[str]:
        """
        Transcribe raw PCM audio bytes to text.

        Args:
            audio_data: Raw PCM 16-bit mono audio bytes
            sample_rate: Sample rate of the audio (default 16kHz)

        Returns:
            Transcribed text string, or None if nothing was detected
        """
        if not self._loaded:
            raise RuntimeError("Whisper model not loaded. Call load() first.")

        if not audio_data or len(audio_data) < sample_rate * 2 * 0.3:
            # Less than 0.3 seconds of audio — skip
            return None

        start = time.time()
        text = await asyncio.get_event_loop().run_in_executor(
            None, self._transcribe_sync, audio_data, sample_rate
        )
        elapsed = time.time() - start

        if text:
            audio_duration = len(audio_data) / (sample_rate * MIC_SAMPLE_WIDTH * MIC_CHANNELS)
            rtf = elapsed / audio_duration  # Real-time factor
            print(f"[STT] Transcribed in {elapsed:.2f}s (RTF: {rtf:.2f}x): \"{text}\"")

        return text

    def _transcribe_sync(self, audio_data: bytes, sample_rate: int) -> Optional[str]:
        """Synchronous transcription."""
        if self.model is None:
            # Mock transcription for testing
            return self._mock_transcribe()

        # Convert PCM to WAV in memory (faster-whisper accepts file paths or file objects)
        wav_buffer = self._pcm_to_wav_buffer(audio_data, sample_rate)

        segments, info = self.model.transcribe(
            wav_buffer,
            language=WHISPER_LANGUAGE,
            beam_size=WHISPER_BEAM_SIZE,
            vad_filter=WHISPER_VAD_FILTER,
            vad_parameters=dict(
                min_silence_duration_ms=500,
                speech_pad_ms=200,
            ),
            without_timestamps=True,
        )

        # Collect all segments into a single string
        texts = []
        for segment in segments:
            text = segment.text.strip()
            if text:
                texts.append(text)

        result = " ".join(texts).strip()

        # Filter out common Whisper hallucinations on silence
        hallucinations = {
            "thank you", "thanks for watching", "you", "bye",
            "the end", "thanks", "subscribe", "like and subscribe",
        }
        if result.lower() in hallucinations:
            return None

        return result if result else None

    def _pcm_to_wav_buffer(self, pcm_data: bytes, sample_rate: int) -> io.BytesIO:
        """Convert raw PCM bytes to a WAV file-like object."""
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(MIC_CHANNELS)
            wf.setsampwidth(MIC_SAMPLE_WIDTH)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_data)
        buf.seek(0)
        return buf

    def _mock_transcribe(self) -> Optional[str]:
        """Mock transcription for testing without the model."""
        import random
        mock_phrases = [
            "Hey Monika, what's the weather like today?",
            "Can you help me debug this Python script?",
            "Tell me something interesting.",
            "Good morning, how are you?",
            "What time is it?",
        ]
        return random.choice(mock_phrases)

    @property
    def is_loaded(self) -> bool:
        return self._loaded

    async def unload(self):
        """Unload the model to free memory."""
        self.model = None
        self._loaded = False
        print("[STT] Model unloaded")
