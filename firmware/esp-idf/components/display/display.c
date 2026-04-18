/*
 * Just Monika — 2.9" E-Ink Display Driver (ESP32-P4)
 *
 * Controller: SSD1680 (common on Waveshare/Good Display 2.9" panels)
 * Resolution: 296x128, black/white
 * Interface: SPI (MOSI, SCLK, CS, DC, RST, BUSY)
 *
 * Layout:
 *   [  Monika's Face  |  Status Text  ]
 *   [    128x128      |    168x128    ]
 *
 * Uses partial refresh for emotion swaps (~300ms).
 * Full refresh every ~20 partial updates to clear ghosting.
 *
 * E-ink draws zero power when static. Monika's face stays visible
 * even when the device is sleeping or powered off.
 */

#include "display.h"
#include "../../main/hardware.h"

#include <string.h>
#include <stdio.h>
#include "esp_log.h"
#include "driver/spi_master.h"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "display";

/* ── SPI Pin Config ───────────────────────────────────── */

#ifndef CONFIG_MONIKA_EINK_MOSI
#define CONFIG_MONIKA_EINK_MOSI  SPI2_MOSI
#endif
#ifndef CONFIG_MONIKA_EINK_SCLK
#define CONFIG_MONIKA_EINK_SCLK  SPI2_SCLK
#endif
#ifndef CONFIG_MONIKA_EINK_CS
#define CONFIG_MONIKA_EINK_CS    EINK_SPI_CS
#endif
#ifndef CONFIG_MONIKA_EINK_DC
#define CONFIG_MONIKA_EINK_DC    EINK_DC
#endif
#ifndef CONFIG_MONIKA_EINK_RST
#define CONFIG_MONIKA_EINK_RST   EINK_RST
#endif
#ifndef CONFIG_MONIKA_EINK_BUSY
#define CONFIG_MONIKA_EINK_BUSY  EINK_BUSY
#endif

/* ── SSD1680 Commands ─────────────────────────────────── */

#define CMD_SW_RESET            0x12
#define CMD_DRIVER_OUTPUT       0x01
#define CMD_DATA_ENTRY_MODE     0x11
#define CMD_SET_RAM_X_RANGE     0x44
#define CMD_SET_RAM_Y_RANGE     0x45
#define CMD_SET_RAM_X_COUNTER   0x4E
#define CMD_SET_RAM_Y_COUNTER   0x4F
#define CMD_BORDER_WAVEFORM     0x3C
#define CMD_TEMP_SENSOR         0x18
#define CMD_DISPLAY_UPDATE_CTRL 0x22
#define CMD_MASTER_ACTIVATE     0x20
#define CMD_WRITE_RAM_BW        0x24
#define CMD_WRITE_RAM_RED       0x26
#define CMD_DEEP_SLEEP          0x10

/* Partial refresh LUT (fast update, ~300ms) */
static const uint8_t LUT_PARTIAL[] = {
    0x00, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x80, 0x80, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x40, 0x40, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x80, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x0A, 0x00, 0x00, 0x00, 0x00, 0x00, 0x02,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
    0x22, 0x22, 0x22, 0x22, 0x22, 0x22,
    0x00, 0x00, 0x00,
};

/* ── 32x32 Emotion Sprites (scaled up from 16x16 originals) ── */
/* Each row is a uint32_t bitmask. 1 = black pixel, 0 = white.
 * These get 4x scaled to fill the 128x128 face zone. */

static const uint32_t sprite_happy[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x18F00F30, 0x19F81F30, 0x19F81F30,
    0x18F00F30, 0x18000030, 0x18000030, 0x18000030,
    0x18000030, 0x0C000060, 0x0C200460, 0x0E1008C0,
    0x070C3180, 0x0307C700, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_caring[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x18F00F30, 0x19F81F30, 0x19F81F30,
    0x18F00F30, 0x18000030, 0x18000030, 0x18000030,
    0x18000030, 0x0C000060, 0x0C000060, 0x0E07E0C0,
    0x071FF180, 0x03FFFF00, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_playful[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x18F00F30, 0x19F81F30, 0x19F81F30,
    0x18F00F30, 0x18000070, 0x180000F0, 0x18000070,
    0x18000030, 0x0C000060, 0x0C200460, 0x0E1008C0,
    0x070C3180, 0x0307C700, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_curious[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E000180, 0x0C000060,
    0x18000030, 0x19F80F30, 0x19F81F30, 0x19FC3F30,
    0x19F81F30, 0x19F80F30, 0x18000030, 0x18000030,
    0x18000030, 0x0C000060, 0x0C03C060, 0x0E0660C0,
    0x070FF180, 0x030FF700, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_concerned[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x18F00F30, 0x19F81F30, 0x19F81F30,
    0x18F00F30, 0x18000030, 0x18000030, 0x18000030,
    0x18000030, 0x0C000060, 0x0C07E060, 0x0E1818C0,
    0x07200480, 0x03000300, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_focused[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x19F01F30, 0x19F81F30, 0x19F81F30,
    0x19F01F30, 0x18000030, 0x18000030, 0x18000030,
    0x18000030, 0x0C000060, 0x0C000060, 0x0E07E0C0,
    0x0707E180, 0x03000300, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_proud[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x18F00F30, 0x19F81F30, 0x19F81F30,
    0x18F00F30, 0x18000030, 0x18000030, 0x18000030,
    0x18000030, 0x0C200460, 0x0C2FE460, 0x0E1FF8C0,
    0x070FF180, 0x0307C700, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_amused[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18100830, 0x18200430, 0x18600630, 0x18C00330,
    0x18600630, 0x18200430, 0x18100830, 0x18000030,
    0x18000030, 0x0C000060, 0x0C200460, 0x0E1008C0,
    0x070C3180, 0x0307C700, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

static const uint32_t sprite_neutral[32] = {
    0x00000000, 0x00000000, 0x003FFC00, 0x00FFFF00,
    0x03C00F00, 0x07000380, 0x0E0001C0, 0x0C000060,
    0x18000030, 0x18F00F30, 0x19F81F30, 0x19F81F30,
    0x18F00F30, 0x18000030, 0x18000030, 0x18000030,
    0x18000030, 0x0C000060, 0x0C000060, 0x0E07E0C0,
    0x0707E180, 0x03000300, 0x01FFFE00, 0x00FFFC00,
    0x003FF000, 0x00000000, 0x00000000, 0x00000000,
    0x00000000, 0x00000000, 0x00000000, 0x00000000,
};

/* Sprite lookup */
static const struct {
    const char *name;
    const uint32_t *data;
} sprites[] = {
    {"happy",     sprite_happy},
    {"caring",    sprite_caring},
    {"playful",   sprite_playful},
    {"curious",   sprite_curious},
    {"concerned", sprite_concerned},
    {"focused",   sprite_focused},
    {"proud",     sprite_proud},
    {"amused",    sprite_amused},
    {"neutral",   sprite_neutral},
};
#define SPRITE_COUNT (sizeof(sprites) / sizeof(sprites[0]))

/* ── 5x7 Font (basic ASCII 32-126) ───────────────────── */
/* Each char is 5 columns of 7 vertical bits. Minimal but functional. */

static const uint8_t font_5x7[][5] = {
    {0x00,0x00,0x00,0x00,0x00}, /* space */
    {0x00,0x00,0x5F,0x00,0x00}, /* ! */
    {0x00,0x07,0x00,0x07,0x00}, /* " */
    {0x14,0x7F,0x14,0x7F,0x14}, /* # */
    {0x24,0x2A,0x7F,0x2A,0x12}, /* $ */
    {0x23,0x13,0x08,0x64,0x62}, /* % */
    {0x36,0x49,0x56,0x20,0x50}, /* & */
    {0x00,0x08,0x07,0x03,0x00}, /* ' */
    {0x00,0x1C,0x22,0x41,0x00}, /* ( */
    {0x00,0x41,0x22,0x1C,0x00}, /* ) */
    {0x2A,0x1C,0x7F,0x1C,0x2A}, /* * */
    {0x08,0x08,0x3E,0x08,0x08}, /* + */
    {0x00,0x80,0x70,0x30,0x00}, /* , */
    {0x08,0x08,0x08,0x08,0x08}, /* - */
    {0x00,0x00,0x60,0x60,0x00}, /* . */
    {0x20,0x10,0x08,0x04,0x02}, /* / */
    {0x3E,0x51,0x49,0x45,0x3E}, /* 0 */
    {0x00,0x42,0x7F,0x40,0x00}, /* 1 */
    {0x72,0x49,0x49,0x49,0x46}, /* 2 */
    {0x21,0x41,0x49,0x4D,0x33}, /* 3 */
    {0x18,0x14,0x12,0x7F,0x10}, /* 4 */
    {0x27,0x45,0x45,0x45,0x39}, /* 5 */
    {0x3C,0x4A,0x49,0x49,0x31}, /* 6 */
    {0x41,0x21,0x11,0x09,0x07}, /* 7 */
    {0x36,0x49,0x49,0x49,0x36}, /* 8 */
    {0x46,0x49,0x49,0x29,0x1E}, /* 9 */
    {0x00,0x00,0x14,0x00,0x00}, /* : */
    {0x00,0x40,0x34,0x00,0x00}, /* ; */
    {0x00,0x08,0x14,0x22,0x41}, /* < */
    {0x14,0x14,0x14,0x14,0x14}, /* = */
    {0x00,0x41,0x22,0x14,0x08}, /* > */
    {0x02,0x01,0x59,0x09,0x06}, /* ? */
    {0x3E,0x41,0x5D,0x59,0x4E}, /* @ */
    {0x7C,0x12,0x11,0x12,0x7C}, /* A */
    {0x7F,0x49,0x49,0x49,0x36}, /* B */
    {0x3E,0x41,0x41,0x41,0x22}, /* C */
    {0x7F,0x41,0x41,0x41,0x3E}, /* D */
    {0x7F,0x49,0x49,0x49,0x41}, /* E */
    {0x7F,0x09,0x09,0x09,0x01}, /* F */
    {0x3E,0x41,0x41,0x51,0x73}, /* G */
    {0x7F,0x08,0x08,0x08,0x7F}, /* H */
    {0x00,0x41,0x7F,0x41,0x00}, /* I */
    {0x20,0x40,0x41,0x3F,0x01}, /* J */
    {0x7F,0x08,0x14,0x22,0x41}, /* K */
    {0x7F,0x40,0x40,0x40,0x40}, /* L */
    {0x7F,0x02,0x1C,0x02,0x7F}, /* M */
    {0x7F,0x04,0x08,0x10,0x7F}, /* N */
    {0x3E,0x41,0x41,0x41,0x3E}, /* O */
    {0x7F,0x09,0x09,0x09,0x06}, /* P */
    {0x3E,0x41,0x51,0x21,0x5E}, /* Q */
    {0x7F,0x09,0x19,0x29,0x46}, /* R */
    {0x26,0x49,0x49,0x49,0x32}, /* S */
    {0x03,0x01,0x7F,0x01,0x03}, /* T */
    {0x3F,0x40,0x40,0x40,0x3F}, /* U */
    {0x1F,0x20,0x40,0x20,0x1F}, /* V */
    {0x3F,0x40,0x38,0x40,0x3F}, /* W */
    {0x63,0x14,0x08,0x14,0x63}, /* X */
    {0x03,0x04,0x78,0x04,0x03}, /* Y */
    {0x61,0x59,0x49,0x4D,0x43}, /* Z */
    {0x00,0x7F,0x41,0x41,0x41}, /* [ */
    {0x02,0x04,0x08,0x10,0x20}, /* \ */
    {0x00,0x41,0x41,0x41,0x7F}, /* ] */
    {0x04,0x02,0x01,0x02,0x04}, /* ^ */
    {0x40,0x40,0x40,0x40,0x40}, /* _ */
    {0x00,0x03,0x07,0x08,0x00}, /* ` */
    {0x20,0x54,0x54,0x78,0x40}, /* a */
    {0x7F,0x28,0x44,0x44,0x38}, /* b */
    {0x38,0x44,0x44,0x44,0x28}, /* c */
    {0x38,0x44,0x44,0x28,0x7F}, /* d */
    {0x38,0x54,0x54,0x54,0x18}, /* e */
    {0x00,0x08,0x7E,0x09,0x02}, /* f */
    {0x18,0xA4,0xA4,0x9C,0x78}, /* g */
    {0x7F,0x08,0x04,0x04,0x78}, /* h */
    {0x00,0x44,0x7D,0x40,0x00}, /* i */
    {0x20,0x40,0x40,0x3D,0x00}, /* j */
    {0x7F,0x10,0x28,0x44,0x00}, /* k */
    {0x00,0x41,0x7F,0x40,0x00}, /* l */
    {0x7C,0x04,0x78,0x04,0x78}, /* m */
    {0x7C,0x08,0x04,0x04,0x78}, /* n */
    {0x38,0x44,0x44,0x44,0x38}, /* o */
    {0xFC,0x18,0x24,0x24,0x18}, /* p */
    {0x18,0x24,0x24,0x18,0xFC}, /* q */
    {0x7C,0x08,0x04,0x04,0x08}, /* r */
    {0x48,0x54,0x54,0x54,0x24}, /* s */
    {0x04,0x04,0x3F,0x44,0x24}, /* t */
    {0x3C,0x40,0x40,0x20,0x7C}, /* u */
    {0x1C,0x20,0x40,0x20,0x1C}, /* v */
    {0x3C,0x40,0x30,0x40,0x3C}, /* w */
    {0x44,0x28,0x10,0x28,0x44}, /* x */
    {0x4C,0x90,0x90,0x90,0x7C}, /* y */
    {0x44,0x64,0x54,0x4C,0x44}, /* z */
};

#define FONT_FIRST_CHAR  32
#define FONT_CHAR_COUNT  (sizeof(font_5x7) / sizeof(font_5x7[0]))

/* ── State ────────────────────────────────────────────── */

static spi_device_handle_t spi_dev = NULL;
static bool initialized = false;
static char current_emotion[32] = "neutral";
static TaskHandle_t idle_task_handle = NULL;
static volatile bool idle_running = false;
static int partial_refresh_count = 0;
static uint8_t framebuffer[EINK_FB_SIZE];  /* 1 bit per pixel, 0=black 1=white */

/* ── SPI Helpers ──────────────────────────────────────── */

static void eink_dc_cmd(void)  { gpio_set_level(CONFIG_MONIKA_EINK_DC, 0); }
static void eink_dc_data(void) { gpio_set_level(CONFIG_MONIKA_EINK_DC, 1); }

static void eink_wait_busy(void)
{
    int timeout = 5000;
    while (gpio_get_level(CONFIG_MONIKA_EINK_BUSY) == 1 && timeout > 0) {
        vTaskDelay(pdMS_TO_TICKS(10));
        timeout -= 10;
    }
}

static void eink_reset(void)
{
    gpio_set_level(CONFIG_MONIKA_EINK_RST, 0);
    vTaskDelay(pdMS_TO_TICKS(10));
    gpio_set_level(CONFIG_MONIKA_EINK_RST, 1);
    vTaskDelay(pdMS_TO_TICKS(10));
    eink_wait_busy();
}

static esp_err_t eink_send_cmd(uint8_t cmd)
{
    eink_dc_cmd();
    spi_transaction_t t = { .length = 8, .tx_buffer = &cmd };
    return spi_device_transmit(spi_dev, &t);
}

static esp_err_t eink_send_data(const uint8_t *data, size_t len)
{
    eink_dc_data();
    spi_transaction_t t = { .length = len * 8, .tx_buffer = data };
    return spi_device_transmit(spi_dev, &t);
}

static esp_err_t eink_send_data_byte(uint8_t byte)
{
    return eink_send_data(&byte, 1);
}

/* ── Framebuffer Helpers ──────────────────────────────── */

static void fb_clear(void)
{
    memset(framebuffer, 0xFF, sizeof(framebuffer));  /* All white */
}

static void fb_set_pixel(int x, int y, bool black)
{
    if (x < 0 || x >= EINK_WIDTH || y < 0 || y >= EINK_HEIGHT) return;

    /* E-ink framebuffer: MSB first, 8 pixels per byte, horizontal */
    int byte_idx = (y * EINK_WIDTH + x) / 8;
    int bit_idx = 7 - (x % 8);

    if (black) {
        framebuffer[byte_idx] &= ~(1 << bit_idx);
    } else {
        framebuffer[byte_idx] |= (1 << bit_idx);
    }
}

/* ── Sprite Rendering (32x32 → 128x128 via 4x scale) ── */

static void render_sprite_to_fb(const uint32_t *sprite)
{
    /* Clear face zone to white */
    for (int y = FACE_Y; y < FACE_Y + FACE_H; y++) {
        for (int x = FACE_X; x < FACE_X + FACE_W; x++) {
            fb_set_pixel(x, y, false);
        }
    }

    /* Render 32x32 sprite at 4x scale into 128x128 face zone */
    int scale = 4;
    for (int row = 0; row < 32; row++) {
        for (int col = 0; col < 32; col++) {
            if (sprite[row] & (1U << (31 - col))) {
                for (int sy = 0; sy < scale; sy++) {
                    for (int sx = 0; sx < scale; sx++) {
                        fb_set_pixel(FACE_X + col * scale + sx,
                                     FACE_Y + row * scale + sy, true);
                    }
                }
            }
        }
    }
}

/* ── Text Rendering ───────────────────────────────────── */

static void render_char(int x, int y, char c, int scale)
{
    int idx = (int)c - FONT_FIRST_CHAR;
    if (idx < 0 || idx >= FONT_CHAR_COUNT) return;

    for (int col = 0; col < 5; col++) {
        uint8_t column = font_5x7[idx][col];
        for (int row = 0; row < 7; row++) {
            if (column & (1 << row)) {
                for (int sy = 0; sy < scale; sy++) {
                    for (int sx = 0; sx < scale; sx++) {
                        fb_set_pixel(x + col * scale + sx,
                                     y + row * scale + sy, true);
                    }
                }
            }
        }
    }
}

static void render_text_in_zone(const char *text, int zone_x, int zone_y,
                                 int zone_w, int zone_h, int scale)
{
    /* Clear text zone to white */
    for (int y = zone_y; y < zone_y + zone_h; y++) {
        for (int x = zone_x; x < zone_x + zone_w; x++) {
            fb_set_pixel(x, y, false);
        }
    }

    int char_w = 6 * scale;  /* 5 pixels + 1 gap */
    int char_h = 8 * scale;  /* 7 pixels + 1 gap */

    /* Word wrap within zone */
    int cx = zone_x + 4;
    int cy = zone_y + 4;

    for (const char *p = text; *p; p++) {
        if (*p == '\n' || (cx + char_w > zone_x + zone_w)) {
            cx = zone_x + 4;
            cy += char_h;
            if (*p == '\n') continue;
        }
        if (cy + char_h > zone_y + zone_h) break;

        render_char(cx, cy, *p, scale);
        cx += char_w;
    }
}

/* ── Display Update ───────────────────────────────────── */

static esp_err_t eink_update_full(void)
{
    /* Set RAM window to full display */
    eink_send_cmd(CMD_SET_RAM_X_RANGE);
    eink_send_data_byte(0x00);
    eink_send_data_byte((EINK_WIDTH / 8) - 1);

    eink_send_cmd(CMD_SET_RAM_Y_RANGE);
    eink_send_data_byte(0x00); eink_send_data_byte(0x00);
    eink_send_data_byte((EINK_HEIGHT - 1) & 0xFF);
    eink_send_data_byte(((EINK_HEIGHT - 1) >> 8) & 0xFF);

    eink_send_cmd(CMD_SET_RAM_X_COUNTER);
    eink_send_data_byte(0x00);
    eink_send_cmd(CMD_SET_RAM_Y_COUNTER);
    eink_send_data_byte(0x00); eink_send_data_byte(0x00);

    /* Write framebuffer to RAM */
    eink_send_cmd(CMD_WRITE_RAM_BW);
    eink_send_data(framebuffer, sizeof(framebuffer));

    /* Trigger full refresh */
    eink_send_cmd(CMD_DISPLAY_UPDATE_CTRL);
    eink_send_data_byte(0xF7);
    eink_send_cmd(CMD_MASTER_ACTIVATE);
    eink_wait_busy();

    partial_refresh_count = 0;
    return ESP_OK;
}

static esp_err_t eink_update_partial(void)
{
    /* Load partial refresh LUT */
    eink_send_cmd(0x32);
    eink_send_data(LUT_PARTIAL, sizeof(LUT_PARTIAL));

    /* Write framebuffer */
    eink_send_cmd(CMD_SET_RAM_X_COUNTER);
    eink_send_data_byte(0x00);
    eink_send_cmd(CMD_SET_RAM_Y_COUNTER);
    eink_send_data_byte(0x00); eink_send_data_byte(0x00);

    eink_send_cmd(CMD_WRITE_RAM_BW);
    eink_send_data(framebuffer, sizeof(framebuffer));

    /* Trigger partial refresh */
    eink_send_cmd(CMD_DISPLAY_UPDATE_CTRL);
    eink_send_data_byte(0xCF);
    eink_send_cmd(CMD_MASTER_ACTIVATE);
    eink_wait_busy();

    partial_refresh_count++;

    /* Full refresh every 20 partials to clear ghosting */
    if (partial_refresh_count >= 20) {
        eink_update_full();
    }

    return ESP_OK;
}

/* ── Idle Animation ───────────────────────────────────── */

static void idle_animation_task(void *arg)
{
    /* E-ink idle: periodically update status text area
     * (e.g., show time, relationship status) */
    while (idle_running) {
        /* Sleep 60 seconds between idle updates (e-ink is slow) */
        for (int i = 0; i < 600 && idle_running; i++) {
            vTaskDelay(pdMS_TO_TICKS(100));
        }
        if (!idle_running) break;

        /* Update time in text zone */
        /* TODO: show clock, relationship stats */
        ESP_LOGD(TAG, "Idle update tick");
    }
    vTaskDelete(NULL);
}

/* ── Public API ───────────────────────────────────────── */

esp_err_t display_init(void)
{
    /* Configure GPIO pins */
    gpio_config_t io_conf = {
        .pin_bit_mask = (1ULL << CONFIG_MONIKA_EINK_DC) |
                        (1ULL << CONFIG_MONIKA_EINK_RST),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
    };
    gpio_config(&io_conf);

    gpio_config_t busy_conf = {
        .pin_bit_mask = (1ULL << CONFIG_MONIKA_EINK_BUSY),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE,
    };
    gpio_config(&busy_conf);

    /* Initialize SPI bus */
    spi_bus_config_t bus_cfg = {
        .mosi_io_num = CONFIG_MONIKA_EINK_MOSI,
        .miso_io_num = -1,  /* E-ink is write-only */
        .sclk_io_num = CONFIG_MONIKA_EINK_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = EINK_FB_SIZE + 64,
    };

    esp_err_t ret = spi_bus_initialize(SPI2_HOST, &bus_cfg, SPI_DMA_CH_AUTO);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "SPI bus init failed: %s", esp_err_to_name(ret));
        initialized = true;  /* mock mode */
        return ESP_OK;
    }

    spi_device_interface_config_t dev_cfg = {
        .clock_speed_hz = 4 * 1000 * 1000,  /* 4 MHz */
        .mode = 0,
        .spics_io_num = CONFIG_MONIKA_EINK_CS,
        .queue_size = 3,
    };

    ret = spi_bus_add_device(SPI2_HOST, &dev_cfg, &spi_dev);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "SPI device add failed: %s", esp_err_to_name(ret));
        initialized = true;
        return ESP_OK;
    }

    /* Reset and init e-ink controller */
    eink_reset();

    eink_send_cmd(CMD_SW_RESET);
    eink_wait_busy();

    /* Driver output control: 128 lines */
    eink_send_cmd(CMD_DRIVER_OUTPUT);
    eink_send_data_byte((EINK_HEIGHT - 1) & 0xFF);
    eink_send_data_byte(((EINK_HEIGHT - 1) >> 8) & 0xFF);
    eink_send_data_byte(0x00);

    /* Data entry mode: X increment, Y increment */
    eink_send_cmd(CMD_DATA_ENTRY_MODE);
    eink_send_data_byte(0x03);

    /* RAM window */
    eink_send_cmd(CMD_SET_RAM_X_RANGE);
    eink_send_data_byte(0x00);
    eink_send_data_byte((EINK_WIDTH / 8) - 1);

    eink_send_cmd(CMD_SET_RAM_Y_RANGE);
    eink_send_data_byte(0x00); eink_send_data_byte(0x00);
    eink_send_data_byte((EINK_HEIGHT - 1) & 0xFF);
    eink_send_data_byte(((EINK_HEIGHT - 1) >> 8) & 0xFF);

    /* Border waveform: follow LUT */
    eink_send_cmd(CMD_BORDER_WAVEFORM);
    eink_send_data_byte(0x05);

    /* Use internal temp sensor */
    eink_send_cmd(CMD_TEMP_SENSOR);
    eink_send_data_byte(0x80);

    /* Clear to white */
    fb_clear();
    eink_update_full();

    initialized = true;
    ESP_LOGI(TAG, "2.9\" e-ink initialized (296x128, SSD1680, SPI)");
    ESP_LOGI(TAG, "Layout: face 128x128 | text 168x128");
    ESP_LOGI(TAG, "Zero power when static. Monika's face persists.");

    return ESP_OK;
}

esp_err_t display_show_text(const char *text)
{
    if (!initialized) display_init();

    render_text_in_zone(text, TEXT_X, TEXT_Y, TEXT_W, TEXT_H, 2);

    if (spi_dev) {
        eink_update_partial();
    }

    ESP_LOGI(TAG, "Text: %s", text);
    return ESP_OK;
}

esp_err_t display_show_emotion(const char *emotion)
{
    if (!initialized) display_init();
    strncpy(current_emotion, emotion, sizeof(current_emotion) - 1);

    /* Find sprite */
    const uint32_t *sprite = sprite_neutral;
    for (int i = 0; i < SPRITE_COUNT; i++) {
        if (strcmp(sprites[i].name, emotion) == 0) {
            sprite = sprites[i].data;
            break;
        }
    }

    render_sprite_to_fb(sprite);

    if (spi_dev) {
        eink_update_partial();
    }

    ESP_LOGI(TAG, "Emotion: %s", emotion);
    return ESP_OK;
}

esp_err_t display_show_emotion_with_text(const char *emotion, const char *text)
{
    if (!initialized) display_init();
    strncpy(current_emotion, emotion, sizeof(current_emotion) - 1);

    /* Find and render sprite */
    const uint32_t *sprite = sprite_neutral;
    for (int i = 0; i < SPRITE_COUNT; i++) {
        if (strcmp(sprites[i].name, emotion) == 0) {
            sprite = sprites[i].data;
            break;
        }
    }
    render_sprite_to_fb(sprite);

    /* Render text */
    render_text_in_zone(text, TEXT_X, TEXT_Y, TEXT_W, TEXT_H, 2);

    /* Single partial refresh for both zones */
    if (spi_dev) {
        eink_update_partial();
    }

    return ESP_OK;
}

esp_err_t display_full_refresh(void)
{
    if (spi_dev) {
        eink_update_full();
    }
    return ESP_OK;
}

esp_err_t display_start_idle_animation(void)
{
    if (idle_running) return ESP_OK;
    idle_running = true;
    xTaskCreate(idle_animation_task, "eink_idle", 2048, NULL, 1, &idle_task_handle);
    return ESP_OK;
}

esp_err_t display_stop_idle_animation(void)
{
    idle_running = false;
    if (idle_task_handle) {
        vTaskDelay(pdMS_TO_TICKS(120));
        idle_task_handle = NULL;
    }
    return ESP_OK;
}

esp_err_t display_clear(void)
{
    display_stop_idle_animation();
    fb_clear();
    if (spi_dev) eink_update_full();
    ESP_LOGI(TAG, "Cleared");
    return ESP_OK;
}

const char *display_get_current_emotion(void)
{
    return current_emotion;
}
