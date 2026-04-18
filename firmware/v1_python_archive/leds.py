"""
Just Monika — LED Emotion System
Controls WS2812B LED ring for ambient mood lighting.
NOTE: v1 used 12-LED ring on Orange Pi 5 GPIO18. Icarus v2.0 uses 16-LED ring
on ESP32-P4 GPIO2 via RMT peripheral. Pin/count configs below need updating for v2.
"""

import asyncio
import math
import time
from typing import Tuple, Optional


# Hardware configuration
LED_COUNT = 12            # Number of LEDs in the ring
LED_PIN = 18              # GPIO pin (PWM0 on Orange Pi 5)
LED_BRIGHTNESS = 80       # Default brightness (0-255)
LED_FREQ_HZ = 800000     # WS2812B signal frequency
LED_DMA = 10              # DMA channel
LED_INVERT = False        # Invert signal (for level shifter)
LED_CHANNEL = 0           # PWM channel

# Brightness presets
BRIGHTNESS_DAY = 80
BRIGHTNESS_NIGHT = 30
BRIGHTNESS_OFF = 0


# Emotion → color + animation mapping
# Colors are (R, G, B) tuples
EMOTION_COLORS = {
    "happy":     {"primary": (50, 200, 50),   "secondary": (100, 255, 100), "animation": "pulse"},
    "caring":    {"primary": (200, 80, 120),  "secondary": (255, 150, 180), "animation": "breathe"},
    "playful":   {"primary": (255, 100, 0),   "secondary": (0, 200, 255),   "animation": "rainbow_chase"},
    "curious":   {"primary": (30, 100, 220),  "secondary": (80, 160, 255),  "animation": "spin"},
    "concerned": {"primary": (220, 160, 30),  "secondary": (255, 200, 80),  "animation": "pulse"},
    "focused":   {"primary": (200, 200, 220), "secondary": (255, 255, 255), "animation": "steady"},
    "proud":     {"primary": (220, 180, 30),  "secondary": (255, 220, 80),  "animation": "sparkle"},
    "amused":    {"primary": (180, 100, 220), "secondary": (220, 150, 255), "animation": "pulse"},
    "neutral":   {"primary": (100, 100, 120), "secondary": (150, 150, 170), "animation": "breathe"},
}


class EmotionLEDs:
    """Controls WS2812B LED ring for emotion-based ambient lighting."""

    def __init__(self, led_count: int = LED_COUNT, pin: int = LED_PIN,
                 brightness: int = LED_BRIGHTNESS):
        self.led_count = led_count
        self.pin = pin
        self.brightness = brightness
        self.strip = None
        self._current_emotion = "neutral"
        self._animation_task: Optional[asyncio.Task] = None
        self._running = False
        self._initialized = False

    async def init(self):
        """Initialize the LED strip hardware."""
        try:
            from rpi_ws281x import PixelStrip

            self.strip = PixelStrip(
                self.led_count, self.pin, LED_FREQ_HZ,
                LED_DMA, LED_INVERT, self.brightness, LED_CHANNEL
            )
            self.strip.begin()
            self._initialized = True
            print(f"[LEDs] WS2812B ring initialized ({self.led_count} LEDs on GPIO {self.pin})")

        except (ImportError, RuntimeError) as e:
            print(f"[LEDs] Hardware not available, using mock LEDs: {e}")
            self.strip = None
            self._initialized = True

    async def set_emotion(self, emotion: str):
        """Set the LED ring to display an emotion's color and animation."""
        if not self._initialized:
            await self.init()

        self._current_emotion = emotion
        self._stop_animation()

        config = EMOTION_COLORS.get(emotion, EMOTION_COLORS["neutral"])
        animation = config["animation"]

        if self.strip is None:
            print(f"[LEDs] Emotion: {emotion} ({animation})")
            return

        self._running = True

        if animation == "steady":
            await self._set_all(config["primary"])
        elif animation == "pulse":
            self._animation_task = asyncio.create_task(
                self._animate_pulse(config["primary"], config["secondary"])
            )
        elif animation == "breathe":
            self._animation_task = asyncio.create_task(
                self._animate_breathe(config["primary"])
            )
        elif animation == "rainbow_chase":
            self._animation_task = asyncio.create_task(
                self._animate_rainbow_chase()
            )
        elif animation == "spin":
            self._animation_task = asyncio.create_task(
                self._animate_spin(config["primary"], config["secondary"])
            )
        elif animation == "sparkle":
            self._animation_task = asyncio.create_task(
                self._animate_sparkle(config["primary"], config["secondary"])
            )
        else:
            await self._set_all(config["primary"])

    async def _set_all(self, color: Tuple[int, int, int]):
        """Set all LEDs to a single color."""
        if self.strip is None:
            return
        from rpi_ws281x import Color
        for i in range(self.led_count):
            self.strip.setPixelColor(i, Color(*color))
        self.strip.show()

    async def _set_pixel(self, index: int, color: Tuple[int, int, int]):
        """Set a single LED to a color."""
        if self.strip is None:
            return
        from rpi_ws281x import Color
        self.strip.setPixelColor(index % self.led_count, Color(*color))

    def _scale_color(self, color: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
        """Scale a color's brightness by a factor (0.0 to 1.0)."""
        return (
            int(color[0] * factor),
            int(color[1] * factor),
            int(color[2] * factor),
        )

    def _lerp_color(self, c1: Tuple[int, int, int], c2: Tuple[int, int, int],
                    t: float) -> Tuple[int, int, int]:
        """Linear interpolation between two colors."""
        return (
            int(c1[0] + (c2[0] - c1[0]) * t),
            int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t),
        )

    # --- Animation loops ---

    async def _animate_pulse(self, primary: Tuple, secondary: Tuple):
        """Pulsing between primary and secondary colors."""
        try:
            step = 0
            while self._running:
                t = (math.sin(step * 0.1) + 1) / 2  # 0.0 to 1.0 sine wave
                color = self._lerp_color(primary, secondary, t)
                await self._set_all(color)
                self.strip.show()
                step += 1
                await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            pass

    async def _animate_breathe(self, color: Tuple):
        """Slow breathing effect — brightness fades in and out."""
        try:
            step = 0
            while self._running:
                # Sine wave from 0.15 to 1.0 for gentle breathing
                factor = 0.15 + 0.85 * ((math.sin(step * 0.05) + 1) / 2)
                scaled = self._scale_color(color, factor)
                await self._set_all(scaled)
                self.strip.show()
                step += 1
                await asyncio.sleep(0.04)
        except asyncio.CancelledError:
            pass

    async def _animate_rainbow_chase(self):
        """Rainbow colors chasing around the ring."""
        try:
            offset = 0
            while self._running:
                for i in range(self.led_count):
                    hue = ((i * 256 // self.led_count) + offset) % 256
                    color = self._wheel(hue)
                    await self._set_pixel(i, color)
                self.strip.show()
                offset = (offset + 5) % 256
                await asyncio.sleep(0.05)
        except asyncio.CancelledError:
            pass

    async def _animate_spin(self, primary: Tuple, secondary: Tuple):
        """A bright dot spinning around the ring on a dim background."""
        try:
            pos = 0
            while self._running:
                for i in range(self.led_count):
                    if i == pos:
                        await self._set_pixel(i, secondary)
                    elif i == (pos - 1) % self.led_count:
                        await self._set_pixel(i, self._scale_color(secondary, 0.4))
                    else:
                        await self._set_pixel(i, self._scale_color(primary, 0.2))
                self.strip.show()
                pos = (pos + 1) % self.led_count
                await asyncio.sleep(0.08)
        except asyncio.CancelledError:
            pass

    async def _animate_sparkle(self, primary: Tuple, secondary: Tuple):
        """Random sparkle effect on a warm base."""
        import random
        try:
            while self._running:
                for i in range(self.led_count):
                    if random.random() < 0.15:
                        await self._set_pixel(i, secondary)
                    else:
                        await self._set_pixel(i, primary)
                self.strip.show()
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            pass

    def _wheel(self, pos: int) -> Tuple[int, int, int]:
        """Generate rainbow colors across 0-255 positions."""
        pos = pos % 256
        if pos < 85:
            return (pos * 3, 255 - pos * 3, 0)
        elif pos < 170:
            pos -= 85
            return (255 - pos * 3, 0, pos * 3)
        else:
            pos -= 170
            return (0, pos * 3, 255 - pos * 3)

    # --- Controls ---

    def _stop_animation(self):
        """Stop any running animation."""
        self._running = False
        if self._animation_task and not self._animation_task.done():
            self._animation_task.cancel()
            self._animation_task = None

    async def set_brightness(self, brightness: int):
        """Set global brightness (0-255)."""
        self.brightness = max(0, min(255, brightness))
        if self.strip:
            self.strip.setBrightness(self.brightness)
            self.strip.show()

    async def set_day_mode(self):
        """Switch to daytime brightness."""
        await self.set_brightness(BRIGHTNESS_DAY)

    async def set_night_mode(self):
        """Switch to nighttime brightness."""
        await self.set_brightness(BRIGHTNESS_NIGHT)

    async def off(self):
        """Turn off all LEDs."""
        self._stop_animation()
        if self.strip:
            from rpi_ws281x import Color
            for i in range(self.led_count):
                self.strip.setPixelColor(i, Color(0, 0, 0))
            self.strip.show()
        print("[LEDs] Off")

    @property
    def current_emotion(self) -> str:
        return self._current_emotion
