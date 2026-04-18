"""
Just Monika — OLED Display Driver
Controls SSD1306 128x64 I2C OLED for status display.
NOTE: v1 used OLED as primary display on Orange Pi 5 I2C-1. Icarus v2.0 uses
ST7789 TFT (240x280, MIPI-DSI/SPI) as primary display for Monika's face,
with SSD1306 OLED as secondary status display on ESP32-P4 I2C0 (GPIO6/7).
"""

import asyncio
import time
from typing import Optional

# Display configuration
DISPLAY_WIDTH = 128
DISPLAY_HEIGHT = 64
I2C_PORT = 1          # /dev/i2c-1 on Orange Pi 5
I2C_ADDRESS = 0x3C    # Default SSD1306 address


# Emotion pixel art sprites (16x16 simplified, scaled to 64x64 for display)
# Each sprite is a list of strings where '#' = pixel on, '.' = pixel off
EMOTION_SPRITES = {
    "happy": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#....####....#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#....####....#.#",
        "#..............#",
        ".#..#......#..#.",
        ".#...#....#...#.",
        "..#...####...#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "caring": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#....####....#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#....####....#.#",
        "#..............#",
        ".#............#.",
        ".#...######...#.",
        "..#..........#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "playful": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#....####....#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#....####..#.#.#",
        "#..........#.#.#",
        ".#..#......#..#.",
        ".#...#....#...#.",
        "..#...####...#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "curious": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#...######...#.#",
        "#...#....#...#.#",
        "#...#.##.#..##.#",
        "#...#....#...#.#",
        "#...######...#.#",
        "#..............#",
        ".#............#.",
        ".#....####....#.",
        "..#...#..#...#..",
        "...#..####..#...",
        "....########....",
        "................",
    ],
    "concerned": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#....####....#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#....####....#.#",
        "#..............#",
        ".#....####....#.",
        ".#...#....#...#.",
        "..#..........#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "focused": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#..##....##..#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#..##....##..#.#",
        "#..............#",
        ".#............#.",
        ".#...######...#.",
        "..#..........#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "proud": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#....####....#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#....####....#.#",
        "#..............#",
        ".#..#......#..#.",
        ".#..#.####.#..#.",
        "..#...####...#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "amused": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#...#....#...#.#",
        "#....#..#....#.#",
        "#.....##.....#.#",
        "#....#..#....#.#",
        "#...#....#...#.#",
        "#..............#",
        ".#..#......#..#.",
        ".#...#....#...#.",
        "..#...####...#..",
        "...#........#...",
        "....########....",
        "................",
    ],
    "neutral": [
        "................",
        "....########....",
        "..##........##..",
        ".#..........#..#",
        "#....####....#.#",
        "#...#....#...#.#",
        "#...#.##.#...#.#",
        "#...#....#...#.#",
        "#....####....#.#",
        "#..............#",
        ".#............#.",
        ".#...######...#.",
        "..#..........#..",
        "...#........#...",
        "....########....",
        "................",
    ],
}


class OLEDDisplay:
    """Controls the SSD1306 OLED display for showing emotions and status text."""

    def __init__(self, port: int = I2C_PORT, address: int = I2C_ADDRESS):
        self.port = port
        self.address = address
        self.width = DISPLAY_WIDTH
        self.height = DISPLAY_HEIGHT
        self.device = None
        self._current_emotion = "neutral"
        self._idle_task: Optional[asyncio.Task] = None
        self._initialized = False

    async def init(self):
        """Initialize the OLED display hardware."""
        try:
            from luma.core.interface.serial import i2c
            from luma.oled.device import ssd1306

            serial = i2c(port=self.port, address=self.address)
            self.device = ssd1306(serial, width=self.width, height=self.height)
            self.device.contrast(200)  # Bright but not max (saves OLED life)
            self._initialized = True
            print(f"[Display] SSD1306 initialized on I2C port {self.port}, addr 0x{self.address:02X}")

        except (ImportError, OSError) as e:
            print(f"[Display] Hardware not available, using mock display: {e}")
            self.device = None
            self._initialized = True

    async def show_text(self, text: str, font_size: int = 14):
        """Display centered text on the OLED."""
        if not self._initialized:
            await self.init()

        self._cancel_idle()

        if self.device is None:
            print(f"[Display] {text}")
            return

        try:
            from luma.core.render import canvas
            from PIL import ImageFont

            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", font_size)
            except OSError:
                font = ImageFont.load_default()

            with canvas(self.device) as draw:
                # Calculate text position for centering
                bbox = draw.textbbox((0, 0), text, font=font)
                text_width = bbox[2] - bbox[0]
                text_height = bbox[3] - bbox[1]
                x = (self.width - text_width) // 2
                y = (self.height - text_height) // 2
                draw.text((x, y), text, fill="white", font=font)

        except ImportError:
            print(f"[Display] {text}")

    async def show_emotion(self, emotion: str):
        """Display an emotion sprite on the OLED."""
        if not self._initialized:
            await self.init()

        self._cancel_idle()
        self._current_emotion = emotion

        sprite = EMOTION_SPRITES.get(emotion, EMOTION_SPRITES["neutral"])

        if self.device is None:
            print(f"[Display] Emotion: {emotion}")
            return

        try:
            from luma.core.render import canvas

            with canvas(self.device) as draw:
                # Scale 16x16 sprite to fill display (4x scale = 64x64, centered)
                scale = 4
                offset_x = (self.width - 16 * scale) // 2
                offset_y = (self.height - 16 * scale) // 2

                for row_idx, row in enumerate(sprite):
                    for col_idx, pixel in enumerate(row):
                        if pixel == '#':
                            x = offset_x + col_idx * scale
                            y = offset_y + row_idx * scale
                            draw.rectangle(
                                [x, y, x + scale - 1, y + scale - 1],
                                fill="white"
                            )

        except ImportError:
            print(f"[Display] Emotion: {emotion}")

    async def show_thinking_animation(self):
        """Show a thinking animation (dots cycling)."""
        dots = [".", "..", "...", ""]
        for dot_str in dots:
            await self.show_text(f"Thinking{dot_str}")
            await asyncio.sleep(0.3)

    async def start_idle_animation(self):
        """Start a subtle idle animation (breathing effect on current emotion)."""
        self._idle_task = asyncio.create_task(self._idle_loop())

    async def _idle_loop(self):
        """Idle animation loop — subtle brightness breathing."""
        if self.device is None:
            return

        try:
            brightness_levels = [180, 190, 200, 210, 220, 210, 200, 190]
            idx = 0
            while True:
                self.device.contrast(brightness_levels[idx % len(brightness_levels)])
                idx += 1
                await asyncio.sleep(0.5)
        except asyncio.CancelledError:
            self.device.contrast(200)

    def _cancel_idle(self):
        """Cancel the idle animation if running."""
        if self._idle_task and not self._idle_task.done():
            self._idle_task.cancel()
            self._idle_task = None

    async def clear(self):
        """Clear the display."""
        self._cancel_idle()
        if self.device is None:
            print("[Display] Cleared")
            return

        try:
            from luma.core.render import canvas
            with canvas(self.device) as draw:
                draw.rectangle(
                    [0, 0, self.width - 1, self.height - 1],
                    fill="black"
                )
        except ImportError:
            print("[Display] Cleared")

    @property
    def current_emotion(self) -> str:
        return self._current_emotion
