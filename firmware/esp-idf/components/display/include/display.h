/*
 * Just Monika — E-Ink Display Driver (ESP32-P4)
 *
 * 2.9" e-paper (296x128) via SPI. Black/white.
 * Uses partial refresh (~300ms) for emotion face swaps.
 * Full refresh (~2s) only on boot or when ghosting builds up.
 *
 * Layout (296x128, landscape):
 *   Left zone  (128x128): Monika's emotion face (32x32 sprite, 4x scaled)
 *   Right zone (168x128): Status text, relationship info
 *
 * Zero power draw when static. Perfect for an always-on companion face.
 */

#pragma once

#include "esp_err.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Display dimensions */
#define EINK_WIDTH      296
#define EINK_HEIGHT     128
#define EINK_FB_SIZE    (EINK_WIDTH * EINK_HEIGHT / 8)

/* Layout zones */
#define FACE_X          0
#define FACE_Y          0
#define FACE_W          128
#define FACE_H          128
#define TEXT_X          136
#define TEXT_Y          0
#define TEXT_W          160
#define TEXT_H          128

/* Initialize e-ink display over SPI */
esp_err_t display_init(void);

/* Show centered text in the right text zone (partial refresh) */
esp_err_t display_show_text(const char *text);

/* Show emotion face in the left zone (partial refresh) */
esp_err_t display_show_emotion(const char *emotion);

/* Show both face and text at once (single partial refresh) */
esp_err_t display_show_emotion_with_text(const char *emotion, const char *text);

/* Full refresh (clears ghosting, use sparingly) */
esp_err_t display_full_refresh(void);

/* Start idle animation (subtle, periodic face swap or status update) */
esp_err_t display_start_idle_animation(void);

/* Stop idle animation */
esp_err_t display_stop_idle_animation(void);

/* Clear display to white */
esp_err_t display_clear(void);

/* Get current displayed emotion */
const char *display_get_current_emotion(void);

#ifdef __cplusplus
}
#endif
