"""
Just Monika — Audio I/O Module
Handles I2S microphone input (INMP441) and speaker output (MAX98357A) via ALSA.
"""

import asyncio
import wave
import struct
import io
import numpy as np
from pathlib import Path
from typing import Optional


# Audio configuration
MIC_SAMPLE_RATE = 16000       # 16kHz for Whisper compatibility
MIC_CHANNELS = 1              # Mono
MIC_SAMPLE_WIDTH = 2          # 16-bit
MIC_CHUNK_SIZE = 1024         # Frames per read

SPEAKER_SAMPLE_RATE = 22050   # Match Edge TTS output
SPEAKER_CHANNELS = 1
SPEAKER_SAMPLE_WIDTH = 2

# Voice Activity Detection thresholds
VAD_ENERGY_THRESHOLD = 500    # RMS energy threshold to detect speech
VAD_SILENCE_DURATION = 1.5    # Seconds of silence before stopping capture
VAD_MIN_SPEECH_DURATION = 0.5 # Minimum speech duration to be valid
VAD_MAX_SPEECH_DURATION = 30  # Maximum recording length in seconds

# ALSA device names (configured via /etc/asound.conf or device tree)
MIC_DEVICE = "plughw:1,0"     # I2S INMP441 — adjust card/device index as needed
SPEAKER_DEVICE = "plughw:2,0" # I2S MAX98357A — adjust card/device index as needed


class AudioInput:
    """Captures speech audio from I2S MEMS microphone with voice activity detection."""

    def __init__(self, device: str = MIC_DEVICE, sample_rate: int = MIC_SAMPLE_RATE,
                 energy_threshold: int = VAD_ENERGY_THRESHOLD):
        self.device = device
        self.sample_rate = sample_rate
        self.channels = MIC_CHANNELS
        self.sample_width = MIC_SAMPLE_WIDTH
        self.chunk_size = MIC_CHUNK_SIZE
        self.energy_threshold = energy_threshold
        self._stream = None

    async def listen(self) -> Optional[bytes]:
        """
        Listen for speech using voice activity detection.
        Returns raw PCM audio bytes when speech is detected and followed by silence.
        Returns None if no valid speech was captured.
        """
        return await asyncio.get_event_loop().run_in_executor(None, self._listen_sync)

    def _listen_sync(self) -> Optional[bytes]:
        """Synchronous listen implementation with VAD."""
        try:
            import alsaaudio
        except ImportError:
            print("[AudioInput] alsaaudio not available, using simulated input")
            return self._simulate_listen()

        pcm = alsaaudio.PCM(
            alsaaudio.PCM_CAPTURE,
            alsaaudio.PCM_NORMAL,
            device=self.device,
            channels=self.channels,
            rate=self.sample_rate,
            format=alsaaudio.PCM_FORMAT_S16_LE,
            periodsize=self.chunk_size
        )

        frames = []
        speech_started = False
        silence_frames = 0
        max_silence_frames = int(VAD_SILENCE_DURATION * self.sample_rate / self.chunk_size)
        max_total_frames = int(VAD_MAX_SPEECH_DURATION * self.sample_rate / self.chunk_size)
        min_speech_frames = int(VAD_MIN_SPEECH_DURATION * self.sample_rate / self.chunk_size)

        try:
            for _ in range(max_total_frames):
                length, data = pcm.read()
                if length <= 0:
                    continue

                rms = self._calculate_rms(data)

                if rms > self.energy_threshold:
                    if not speech_started:
                        speech_started = True
                        print("[AudioInput] Speech detected")
                    silence_frames = 0
                    frames.append(data)
                elif speech_started:
                    silence_frames += 1
                    frames.append(data)

                    if silence_frames >= max_silence_frames:
                        print("[AudioInput] End of speech")
                        break
        finally:
            pcm.close()

        if len(frames) < min_speech_frames:
            return None

        return b"".join(frames)

    def _calculate_rms(self, data: bytes) -> float:
        """Calculate RMS energy of an audio chunk."""
        if len(data) == 0:
            return 0.0
        samples = np.frombuffer(data, dtype=np.int16)
        return float(np.sqrt(np.mean(samples.astype(np.float64) ** 2)))

    def _simulate_listen(self) -> Optional[bytes]:
        """Simulate microphone input for testing without hardware."""
        import time
        print("[AudioInput] Simulated: waiting for input...")
        time.sleep(0.5)
        # Generate 2 seconds of silence (simulates no speech)
        duration = 2.0
        num_samples = int(self.sample_rate * duration)
        silence = struct.pack(f"<{num_samples}h", *([0] * num_samples))
        return silence

    @staticmethod
    def pcm_to_wav(pcm_data: bytes, sample_rate: int = MIC_SAMPLE_RATE,
                   channels: int = MIC_CHANNELS, sample_width: int = MIC_SAMPLE_WIDTH) -> bytes:
        """Convert raw PCM bytes to WAV format (needed for Whisper input)."""
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(channels)
            wf.setsampwidth(sample_width)
            wf.setframerate(sample_rate)
            wf.writeframes(pcm_data)
        return buf.getvalue()


class AudioOutput:
    """Plays audio through I2S DAC + speaker (MAX98357A)."""

    def __init__(self, device: str = SPEAKER_DEVICE, sample_rate: int = SPEAKER_SAMPLE_RATE):
        self.device = device
        self.sample_rate = sample_rate
        self.channels = SPEAKER_CHANNELS
        self.sample_width = SPEAKER_SAMPLE_WIDTH
        self._playing = False

    async def play(self, audio_data: bytes, sample_rate: int = None):
        """
        Play audio data through the speaker.
        Accepts raw PCM bytes or WAV-formatted bytes.
        """
        if sample_rate is None:
            sample_rate = self.sample_rate

        self._playing = True
        try:
            await asyncio.get_event_loop().run_in_executor(
                None, self._play_sync, audio_data, sample_rate
            )
        finally:
            self._playing = False

    def _play_sync(self, audio_data: bytes, sample_rate: int):
        """Synchronous playback implementation."""
        # Detect WAV header and extract PCM if needed
        pcm_data = audio_data
        actual_rate = sample_rate

        if audio_data[:4] == b"RIFF":
            pcm_data, actual_rate = self._extract_wav_pcm(audio_data)

        try:
            import alsaaudio
            pcm = alsaaudio.PCM(
                alsaaudio.PCM_PLAYBACK,
                alsaaudio.PCM_NORMAL,
                device=self.device,
                channels=self.channels,
                rate=actual_rate,
                format=alsaaudio.PCM_FORMAT_S16_LE,
                periodsize=1024
            )

            chunk_size = 1024 * self.sample_width * self.channels
            for i in range(0, len(pcm_data), chunk_size):
                if not self._playing:
                    break
                chunk = pcm_data[i:i + chunk_size]
                pcm.write(chunk)

            pcm.close()

        except ImportError:
            # Fallback: estimate duration and sleep
            duration = len(pcm_data) / (actual_rate * self.sample_width * self.channels)
            print(f"[AudioOutput] Simulated playback ({duration:.1f}s)")
            import time
            time.sleep(duration)

    def _extract_wav_pcm(self, wav_data: bytes) -> tuple:
        """Extract raw PCM data and sample rate from WAV bytes."""
        buf = io.BytesIO(wav_data)
        with wave.open(buf, "rb") as wf:
            sample_rate = wf.getframerate()
            pcm_data = wf.readframes(wf.getnframes())
        return pcm_data, sample_rate

    async def stop(self):
        """Stop current playback."""
        self._playing = False

    @property
    def is_playing(self) -> bool:
        return self._playing
