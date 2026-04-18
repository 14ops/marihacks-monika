/*
 * Just Monika — LED Emotion System (ESP32-P4)
 * WS2812B ring via RMT peripheral.
 * Port of leds.py: emotion colors + animations (pulse, breathe, rainbow, spin, sparkle).
 */

#pragma once

#include "esp_err.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* RGB color */
typedef struct {
    uint8_t r, g, b;
} led_color_t;

/* Emotion color config */
typedef struct {
    led_color_t primary;
    led_color_t secondary;
    const char *animation;  /* "steady", "pulse", "breathe", "rainbow_chase", "spin", "sparkle" */
} emotion_led_config_t;

/* Initialize WS2812B strip via RMT on configured GPIO */
esp_err_t leds_init(void);

/* Set emotion (starts corresponding animation) */
esp_err_t leds_set_emotion(const char *emotion);

/* Set global brightness (0-255) */
esp_err_t leds_set_brightness(uint8_t brightness);

/* Turn off all LEDs */
esp_err_t leds_off(void);

/* Day/night brightness presets */
esp_err_t leds_set_day_mode(void);
esp_err_t leds_set_night_mode(void);

/* Get current emotion string */
const char *leds_get_current_emotion(void);

#ifdef __cplusplus
}
#endif
