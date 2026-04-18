"""
Just Monika — Main Orchestrator

Coordinates voice I/O, NPU inference, display, LEDs, and personality.
Everything runs locally on Icarus. No cloud. No API. Just silicon.

Boot sequence:
  1. Initialize hardware (display, LEDs, audio)
  2. Load LLM onto NPU (direct RKLLM, ~5s for 1.8B model)
  3. Load emotion classifier onto CPU (ONNX, instant)
  4. Load semantic memory from disk
  5. Restore conversation history
  6. Greet Seth
  7. Enter voice interaction loop
"""

import asyncio
import signal
from pathlib import Path

from audio_io import AudioInput, AudioOutput
from stt import WhisperSTT
from tts import KokoroTTS
from llm import MonikaLLM
from display import OLEDDisplay
from leds import EmotionLEDs
from monika import MonikaPersonality


class Monika:
    """Main orchestrator for the Monika AI companion device."""

    def __init__(self):
        self.running = False

        # Hardware interfaces
        self.mic = AudioInput()
        self.speaker = AudioOutput()
        self.display = OLEDDisplay()
        self.leds = EmotionLEDs()

        # AI pipeline — ALL LOCAL
        self.stt = WhisperSTT()
        self.tts = KokoroTTS()
        self.llm = MonikaLLM(
            prompt_file=Path(__file__).parent.parent / "config" / "monika_prompt.txt"
        )

        # Personality layer (wraps LLM with memory, emotion, relationship)
        self.personality = MonikaPersonality(self.llm)

    async def start(self):
        """Initialize all subsystems and start the main loop."""
        self.running = True

        # Initialize hardware
        await self.display.init()
        await self.leds.init()
        await self.display.show_text("Waking up...")
        await self.leds.set_emotion("neutral")

        # Load AI models onto local hardware
        print("[Monika] Loading brain onto NPU...")
        await self.display.show_text("Loading brain...")
        await asyncio.to_thread(self.llm.load)

        print("[Monika] Loading voice recognition...")
        await self.stt.load()

        # Load conversation history
        self.personality.load_history()

        # System ready
        await self.display.show_text("Ready!")
        await self.leds.set_emotion("happy")

        level = self.personality.relationship.level
        streak = self.personality.relationship.streak_days
        mem_count = self.personality.memory.store.count
        print(f"[Monika] All systems local.")
        print(f"[Monika] Relationship: {level} | Streak: {streak}d | "
              f"Memories: {mem_count} vectors")

        # Greet Seth
        greeting, emotion = await self.personality.get_greeting()
        print(f"[Monika] {greeting}")
        await self.display.show_emotion(emotion)
        await self.leds.set_emotion(emotion)
        audio_data = await self.tts.synthesize(greeting, emotion)
        await self.speaker.play(audio_data)

        # Start idle commentary
        await self.personality.start_idle_loop(callback=self._on_idle_comment)

        # Main voice interaction loop
        await self.listen_loop()

    async def _on_idle_comment(self, text: str, emotion: str):
        """Callback when Monika speaks unprompted."""
        if self.speaker.is_playing:
            return

        print(f"[Monika] (idle) {text}")
        await self.display.show_emotion(emotion)
        await self.leds.set_emotion(emotion)
        audio_data = await self.tts.synthesize(text, emotion)
        await self.speaker.play(audio_data)
        await self.display.start_idle_animation()

    async def listen_loop(self):
        """Main voice interaction loop."""
        while self.running:
            try:
                # Listen
                await self.display.show_text("Listening...")
                await self.leds.set_emotion(self.personality.get_emotion())

                audio = await self.mic.listen()
                if audio is None:
                    continue

                # Transcribe (local Whisper)
                await self.display.show_text("Hearing you...")
                text = await self.stt.transcribe(audio)
                if not text or len(text.strip()) < 2:
                    continue

                print(f"[Seth] {text}")

                # Show empathetic feedback while thinking
                user_emotion, _ = self.personality.emotion.detect_user_emotion(text)
                if user_emotion in ("frustrated", "sad", "anxious"):
                    await self.leds.set_emotion("caring")
                else:
                    await self.leds.set_emotion("focused")

                # Think (NPU inference + personality layer)
                await self.display.show_text("Thinking...")
                response, emotion = await self.personality.chat(text)
                print(f"[Monika] {response}")

                # Express
                await self.display.show_emotion(emotion)
                await self.leds.set_emotion(emotion)

                # Speak (local Kokoro TTS)
                audio_data = await self.tts.synthesize(response, emotion)
                await self.speaker.play(audio_data)

                # Return to idle
                await self.display.start_idle_animation()

            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"[Error] {e}")
                await self.display.show_text("Error...")
                await self.leds.set_emotion("concerned")
                await asyncio.sleep(1)

    async def shutdown(self):
        """Graceful shutdown — save everything, say goodbye."""
        self.running = False
        self.personality.stop_idle_loop()
        self.personality.save_history()

        await self.display.show_text("Goodbye, Seth.")
        await self.leds.set_emotion("caring")

        goodbye, _ = await self.personality.chat(
            "I'm shutting down now. Say a brief, warm goodbye."
        )
        print(f"[Monika] {goodbye}")
        audio_data = await self.tts.synthesize(goodbye, "caring")
        await self.speaker.play(audio_data)

        # Release NPU
        self.llm.unload()

        await asyncio.sleep(1)
        await self.display.clear()
        await self.leds.off()
        print("[Monika] Shutdown complete. See you next time.")


async def main():
    monika = Monika()

    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, lambda: asyncio.create_task(monika.shutdown()))

    await monika.start()


if __name__ == "__main__":
    asyncio.run(main())
