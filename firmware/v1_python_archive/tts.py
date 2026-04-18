"""
Just Monika — Text-to-Speech Module

Local Kokoro TTS running directly on-device via the kokoro Python library.
No HTTP server. No API. No cloud. Direct inference on CPU/GPU.

Kokoro is an 82M parameter TTS model that runs in <300ms on ARM.
The model lives on disk, loads into memory once, and synthesizes
speech directly from text — no network calls, no external process.

If Kokoro isn't installed, falls back to espeak-ng (also fully local).
"""

import asyncio
import io
import re
import struct
import time
import wave
from typing import Optional


# Emotion-to-prosody mapping for expressive speech
EMOTION_PROSODY = {
    "happy":     {"speed": 1.1, "pitch_shift": 1.05},
    "caring":    {"speed": 0.95, "pitch_shift": 0.98},
    "playful":   {"speed": 1.15, "pitch_shift": 1.08},
    "curious":   {"speed": 1.0, "pitch_shift": 1.02},
    "concerned": {"speed": 0.9, "pitch_shift": 0.97},
    "focused":   {"speed": 1.05, "pitch_shift": 1.0},
    "proud":     {"speed": 1.05, "pitch_shift": 1.03},
    "amused":    {"speed": 1.1, "pitch_shift": 1.05},
    "neutral":   {"speed": 1.0, "pitch_shift": 1.0},
}


class KokoroTTS:
    """
    Local Kokoro TTS — direct Python inference, no server needed.

    Uses the kokoro Python package which wraps the 82M param model.
    Runs entirely on CPU (Cortex-A76), ~200-300ms per sentence.
    NPU stays free for the LLM.

    Install: pip install kokoro soundfile
    Model auto-downloads on first use (~160MB) and caches locally.
    """

    def __init__(self, voice: str = "af_heart"):
        self.voice = voice
        self._pipeline = None
        self._loaded = False
        self._load()

    def _load(self):
        """Load the Kokoro TTS model into memory."""
        try:
            from kokoro import KPipeline

            self._pipeline = KPipeline(lang_code="a")  # American English
            self._loaded = True
            print(f"[TTS] Kokoro loaded locally. Voice: {self.voice}")
            print(f"[TTS] No server. No API. Direct inference.")
        except ImportError:
            print("[TTS] Kokoro not installed. pip install kokoro soundfile")
            print("[TTS] Falling back to espeak-ng")
            self._loaded = False
        except Exception as e:
            print(f"[TTS] Kokoro load failed: {e}")
            self._loaded = False

    async def synthesize(self, text: str, emotion: str = "neutral") -> bytes:
        """
        Convert text to speech audio bytes. Fully local.

        Returns: WAV audio bytes (mono, 22050Hz, 16-bit PCM)
        """
        if not text or not text.strip():
            return b""

        start = time.time()
        clean_text = self._prepare_text(text)

        if self._loaded:
            audio_data = await asyncio.to_thread(
                self._synthesize_kokoro, clean_text, emotion
            )
        else:
            audio_data = await self._synthesize_espeak(clean_text, emotion)

        elapsed = time.time() - start
        print(f"[TTS] Synthesized {len(clean_text)} chars in {elapsed:.2f}s")
        return audio_data

    def _synthesize_kokoro(self, text: str, emotion: str) -> bytes:
        """Run Kokoro TTS inference directly. No network."""
        import numpy as np
        import soundfile as sf

        prosody = EMOTION_PROSODY.get(emotion, EMOTION_PROSODY["neutral"])
        speed = prosody["speed"]

        # Generate audio using Kokoro pipeline
        audio_segments = []
        for _, _, audio in self._pipeline(text, voice=self.voice, speed=speed):
            audio_segments.append(audio)

        if not audio_segments:
            return self._generate_silence()

        # Concatenate all segments
        import numpy as np
        full_audio = np.concatenate(audio_segments)

        # Convert to WAV bytes
        buf = io.BytesIO()
        sf.write(buf, full_audio, 24000, format="WAV", subtype="PCM_16")
        buf.seek(0)

        # Resample to 22050Hz for I2S DAC output
        return self._resample_to_22050(buf.getvalue())

    async def _synthesize_espeak(self, text: str, emotion: str) -> bytes:
        """Fallback: use espeak-ng (preinstalled on most Linux)."""
        prosody = EMOTION_PROSODY.get(emotion, EMOTION_PROSODY["neutral"])
        speed_wpm = int(175 * prosody["speed"])
        pitch = int(50 * prosody["pitch_shift"])

        proc = await asyncio.create_subprocess_exec(
            "espeak-ng",
            "-v", "en-us+f3",   # Female American English voice
            "-s", str(speed_wpm),
            "-p", str(pitch),
            "--stdout",
            text,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()

        if proc.returncode != 0:
            print(f"[TTS] espeak-ng error: {stderr.decode()}")
            return self._generate_silence()

        return self._resample_to_22050(stdout)

    def _prepare_text(self, text: str) -> str:
        """Clean text for speech synthesis."""
        text = re.sub(r'<\|.*?\|>', '', text)
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
        text = re.sub(r'\*(.*?)\*', r'\1', text)
        text = re.sub(r'`(.*?)`', r'\1', text)
        text = re.sub(r'\s+', ' ', text).strip()
        text = text.replace("—", "... ")
        text = text.replace(" - ", "... ")
        return text

    def _resample_to_22050(self, wav_data: bytes) -> bytes:
        """Resample WAV to 22050Hz mono for I2S DAC output."""
        try:
            from pydub import AudioSegment
            audio = AudioSegment.from_file(io.BytesIO(wav_data))
            audio = audio.set_channels(1).set_frame_rate(22050).set_sample_width(2)
            buf = io.BytesIO()
            audio.export(buf, format="wav")
            return buf.getvalue()
        except ImportError:
            # If pydub not available, return as-is (DAC may handle it)
            return wav_data

    def _generate_silence(self, duration: float = 1.0, sample_rate: int = 22050) -> bytes:
        """Generate silent WAV audio."""
        num_samples = int(sample_rate * duration)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(sample_rate)
            wf.writeframes(struct.pack(f"<{num_samples}h", *([0] * num_samples)))
        return buf.getvalue()
