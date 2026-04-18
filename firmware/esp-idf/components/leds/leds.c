/*
 * Just Monika — LED Emotion System (ESP32-P4)
 * WS2812B ring driven by RMT peripheral.
 *
 * Direct port of leds.py:
 * - 9 emotion states with unique color/animation combos
 * - Animations: pulse, breathe, rainbow_chase, spin, sparkle, steady
 * - Background FreeRTOS task for animations
 */

#include "leds.h"

#include <math.h>
#include <string.h>
#include "esp_log.h"
#include "esp_random.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "led_strip.h"

static const char *TAG = "leds";

/* ── Config ───────────────────────────────────────────── */

#ifndef CONFIG_MONIKA_LED_COUNT
#define CONFIG_MONIKA_LED_COUNT 16
#endif
#ifndef CONFIG_MONIKA_LED_GPIO
#define CONFIG_MONIKA_LED_GPIO 2
#endif

#define LED_COUNT       CONFIG_MONIKA_LED_COUNT
#define LED_GPIO        CONFIG_MONIKA_LED_GPIO
#define BRIGHTNESS_DAY  80
#define BRIGHTNESS_NIGHT 30

/* ── Emotion Color Map (from leds.py) ─────────────────── */

static const struct {
    const char *name;
    emotion_led_config_t config;
} emotion_map[] = {
    {"happy",     {{50, 200, 50},   {100, 255, 100}, "pulse"}},
    {"caring",    {{200, 80, 120},  {255, 150, 180}, "breathe"}},
    {"playful",   {{255, 100, 0},   {0, 200, 255},   "rainbow_chase"}},
    {"curious",   {{30, 100, 220},  {80, 160, 255},  "spin"}},
    {"concerned", {{220, 160, 30},  {255, 200, 80},  "pulse"}},
    {"focused",   {{200, 200, 220}, {255, 255, 255}, "steady"}},
    {"proud",     {{220, 180, 30},  {255, 220, 80},  "sparkle"}},
    {"amused",    {{180, 100, 220}, {220, 150, 255}, "pulse"}},
    {"neutral",   {{100, 100, 120}, {150, 150, 170}, "breathe"}},
};

#define EMOTION_COUNT (sizeof(emotion_map) / sizeof(emotion_map[0]))

/* ── State ────────────────────────────────────────────── */

static led_strip_handle_t strip = NULL;
static TaskHandle_t animation_task_handle = NULL;
static volatile bool animation_running = false;
static char current_emotion[32] = "neutral";
static uint8_t global_brightness = BRIGHTNESS_DAY;

/* ── Color Helpers ────────────────────────────────────── */

static led_color_t scale_color(led_color_t c, float factor)
{
    return (led_color_t){
        .r = (uint8_t)(c.r * factor),
        .g = (uint8_t)(c.g * factor),
        .b = (uint8_t)(c.b * factor),
    };
}

static led_color_t lerp_color(led_color_t c1, led_color_t c2, float t)
{
    return (led_color_t){
        .r = (uint8_t)(c1.r + (c2.r - c1.r) * t),
        .g = (uint8_t)(c1.g + (c2.g - c1.g) * t),
        .b = (uint8_t)(c1.b + (c2.b - c1.b) * t),
    };
}

static led_color_t wheel(uint8_t pos)
{
    pos = pos % 256;
    if (pos < 85) {
        return (led_color_t){pos * 3, 255 - pos * 3, 0};
    } else if (pos < 170) {
        pos -= 85;
        return (led_color_t){255 - pos * 3, 0, pos * 3};
    } else {
        pos -= 170;
        return (led_color_t){0, pos * 3, 255 - pos * 3};
    }
}

static void set_pixel(int idx, led_color_t c)
{
    if (!strip) return;
    float bf = global_brightness / 255.0f;
    led_strip_set_pixel(strip, idx % LED_COUNT,
                        (uint8_t)(c.r * bf),
                        (uint8_t)(c.g * bf),
                        (uint8_t)(c.b * bf));
}

static void set_all(led_color_t c)
{
    for (int i = 0; i < LED_COUNT; i++) {
        set_pixel(i, c);
    }
    led_strip_refresh(strip);
}

/* ── Animations ───────────────────────────────────────── */

static void animate_pulse(led_color_t primary, led_color_t secondary)
{
    int step = 0;
    while (animation_running) {
        float t = (sinf(step * 0.1f) + 1.0f) / 2.0f;
        led_color_t c = lerp_color(primary, secondary, t);
        set_all(c);
        step++;
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

static void animate_breathe(led_color_t color)
{
    int step = 0;
    while (animation_running) {
        float factor = 0.15f + 0.85f * ((sinf(step * 0.05f) + 1.0f) / 2.0f);
        led_color_t scaled = scale_color(color, factor);
        set_all(scaled);
        step++;
        vTaskDelay(pdMS_TO_TICKS(40));
    }
}

static void animate_rainbow_chase(void)
{
    int offset = 0;
    while (animation_running) {
        for (int i = 0; i < LED_COUNT; i++) {
            uint8_t hue = ((i * 256 / LED_COUNT) + offset) % 256;
            set_pixel(i, wheel(hue));
        }
        led_strip_refresh(strip);
        offset = (offset + 5) % 256;
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}

static void animate_spin(led_color_t primary, led_color_t secondary)
{
    int pos = 0;
    while (animation_running) {
        for (int i = 0; i < LED_COUNT; i++) {
            if (i == pos) {
                set_pixel(i, secondary);
            } else if (i == ((pos - 1 + LED_COUNT) % LED_COUNT)) {
                set_pixel(i, scale_color(secondary, 0.4f));
            } else {
                set_pixel(i, scale_color(primary, 0.2f));
            }
        }
        led_strip_refresh(strip);
        pos = (pos + 1) % LED_COUNT;
        vTaskDelay(pdMS_TO_TICKS(80));
    }
}

static void animate_sparkle(led_color_t primary, led_color_t secondary)
{
    while (animation_running) {
        for (int i = 0; i < LED_COUNT; i++) {
            if ((esp_random() % 100) < 15) {
                set_pixel(i, secondary);
            } else {
                set_pixel(i, primary);
            }
        }
        led_strip_refresh(strip);
        vTaskDelay(pdMS_TO_TICKS(100));
    }
}

/* ── Animation Task ───────────────────────────────────── */

typedef struct {
    emotion_led_config_t config;
} animation_args_t;

static animation_args_t anim_args;

static void animation_task(void *arg)
{
    animation_args_t *a = (animation_args_t *)arg;
    const char *anim = a->config.animation;

    if (strcmp(anim, "pulse") == 0) {
        animate_pulse(a->config.primary, a->config.secondary);
    } else if (strcmp(anim, "breathe") == 0) {
        animate_breathe(a->config.primary);
    } else if (strcmp(anim, "rainbow_chase") == 0) {
        animate_rainbow_chase();
    } else if (strcmp(anim, "spin") == 0) {
        animate_spin(a->config.primary, a->config.secondary);
    } else if (strcmp(anim, "sparkle") == 0) {
        animate_sparkle(a->config.primary, a->config.secondary);
    } else {
        /* steady */
        set_all(a->config.primary);
        while (animation_running) {
            vTaskDelay(pdMS_TO_TICKS(500));
        }
    }

    vTaskDelete(NULL);
}

static void stop_animation(void)
{
    animation_running = false;
    if (animation_task_handle) {
        vTaskDelay(pdMS_TO_TICKS(60));  /* let animation loop exit */
        animation_task_handle = NULL;
    }
}

/* ── Public API ───────────────────────────────────────── */

esp_err_t leds_init(void)
{
    led_strip_config_t strip_config = {
        .strip_gpio_num = LED_GPIO,
        .max_leds = LED_COUNT,
        .led_pixel_format = LED_PIXEL_FORMAT_GRB,
        .led_model = LED_MODEL_WS2812,
    };

    led_strip_rmt_config_t rmt_config = {
        .resolution_hz = 10 * 1000 * 1000,  /* 10 MHz */
        .flags.with_dma = false,
    };

    esp_err_t ret = led_strip_new_rmt_device(&strip_config, &rmt_config, &strip);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "LED strip init failed: %s", esp_err_to_name(ret));
        return ret;
    }

    led_strip_clear(strip);
    ESP_LOGI(TAG, "WS2812B ring initialized (%d LEDs on GPIO %d)", LED_COUNT, LED_GPIO);
    return ESP_OK;
}

esp_err_t leds_set_emotion(const char *emotion)
{
    stop_animation();

    /* Find emotion config */
    const emotion_led_config_t *config = NULL;
    for (int i = 0; i < EMOTION_COUNT; i++) {
        if (strcmp(emotion_map[i].name, emotion) == 0) {
            config = &emotion_map[i].config;
            break;
        }
    }
    if (!config) {
        config = &emotion_map[EMOTION_COUNT - 1].config;  /* neutral fallback */
    }

    strncpy(current_emotion, emotion, sizeof(current_emotion) - 1);

    if (!strip) {
        ESP_LOGI(TAG, "Emotion: %s (%s)", emotion, config->animation);
        return ESP_OK;
    }

    /* Start animation in background task */
    anim_args.config = *config;
    animation_running = true;
    xTaskCreate(animation_task, "led_anim", 2048, &anim_args, 2, &animation_task_handle);

    return ESP_OK;
}

esp_err_t leds_set_brightness(uint8_t brightness)
{
    global_brightness = brightness;
    return ESP_OK;
}

esp_err_t leds_off(void)
{
    stop_animation();
    if (strip) {
        led_strip_clear(strip);
        led_strip_refresh(strip);
    }
    ESP_LOGI(TAG, "Off");
    return ESP_OK;
}

esp_err_t leds_set_day_mode(void)
{
    return leds_set_brightness(BRIGHTNESS_DAY);
}

esp_err_t leds_set_night_mode(void)
{
    return leds_set_brightness(BRIGHTNESS_NIGHT);
}

const char *leds_get_current_emotion(void)
{
    return current_emotion;
}
