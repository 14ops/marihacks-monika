/*
 * Just Monika — Main Orchestrator (ESP32-P4)
 *
 * Coordinates voice I/O, LLM inference (via WiFi to Ollama),
 * display, LEDs, and personality. Everything runs through this chip.
 *
 * Boot sequence:
 *   1. Initialize NVS + WiFi (connect to home server)
 *   2. Initialize hardware (display, LEDs, audio I2S)
 *   3. Connect to Ollama server (verify LLM is reachable)
 *   4. Load personality state from flash (relationship, memory, history)
 *   5. Greet Seth
 *   6. Enter voice interaction loop
 *
 * Three-brain architecture:
 *   ESP32-P4  — Orchestrator (this firmware)
 *   Coral TPU — On-device STT/intent (USB host)
 *   ECP5 FPGA — Audio DSP (TTS synthesis, filters)
 */

#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/event_groups.h"
#include "esp_log.h"
#include "esp_system.h"
#include "nvs_flash.h"

#include "wifi.h"
#include "audio.h"
#include "display.h"
#include "leds.h"
#include "llm_client.h"
#include "personality.h"
#include "stt.h"
#include "tts.h"

static const char *TAG = "monika";

/* Subsystem handles */
static monika_personality_t personality;
static bool running = true;

/* ── Forward declarations ─────────────────────────────── */
static void listen_loop_task(void *arg);
static void idle_comment_task(void *arg);
static void on_idle_comment(const char *text, const char *emotion);

/* ── Boot Sequence ────────────────────────────────────── */

void app_main(void)
{
    ESP_LOGI(TAG, "=== Icarus v2.0 — Just Monika ===");
    ESP_LOGI(TAG, "Booting...");

    /* 1. NVS (required for WiFi + persistent storage) */
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    /* 2. Initialize display first (show boot progress) */
    ESP_LOGI(TAG, "Initializing display...");
    display_init();
    display_show_text("Waking up...");

    /* 3. Initialize LEDs */
    ESP_LOGI(TAG, "Initializing LEDs...");
    leds_init();
    leds_set_emotion("neutral");

    /* 4. Connect WiFi (needed for Ollama) */
    display_show_text("Connecting WiFi...");
    ESP_LOGI(TAG, "Connecting to WiFi...");
    wifi_init_sta();
    wifi_wait_connected(10000);  /* 10s timeout */

    if (!wifi_is_connected()) {
        ESP_LOGW(TAG, "WiFi not connected. LLM will be unavailable.");
        display_show_text("No WiFi!");
        leds_set_emotion("concerned");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }

    /* 5. Initialize audio I2S (mic + speaker) */
    ESP_LOGI(TAG, "Initializing audio...");
    display_show_text("Audio init...");
    audio_init();

    /* 6. Connect to Ollama server */
    display_show_text("Loading brain...");
    ESP_LOGI(TAG, "Connecting to Ollama...");
    llm_client_init();

    if (llm_client_ping()) {
        ESP_LOGI(TAG, "Ollama server reachable. Model: %s", CONFIG_MONIKA_OLLAMA_MODEL);
    } else {
        ESP_LOGW(TAG, "Ollama server unreachable. Running in offline mode.");
        display_show_text("Brain offline!");
        leds_set_emotion("concerned");
        vTaskDelay(pdMS_TO_TICKS(2000));
    }

    /* 7. Initialize STT (Coral Edge TPU) */
    ESP_LOGI(TAG, "Initializing STT...");
    stt_init();

    /* 8. Initialize TTS (ECP5 FPGA) */
    ESP_LOGI(TAG, "Initializing TTS...");
    tts_init();

    /* 9. Load personality state from flash */
    ESP_LOGI(TAG, "Loading personality...");
    personality_init(&personality);
    personality_load_state(&personality);

    ESP_LOGI(TAG, "Relationship: %s | Streak: %dd | Memories: %d",
             personality_get_level(&personality),
             personality.relationship.streak_days,
             personality.memory.count);

    /* 10. System ready — greet Seth */
    display_show_text("Ready!");
    leds_set_emotion("happy");

    char greeting[512];
    char greeting_emotion[32];
    personality_get_greeting(&personality, greeting, sizeof(greeting),
                            greeting_emotion, sizeof(greeting_emotion));

    ESP_LOGI(TAG, "Monika: %s", greeting);
    display_show_emotion(greeting_emotion);
    leds_set_emotion(greeting_emotion);
    tts_speak(greeting, greeting_emotion);

    ESP_LOGI(TAG, "All systems local. Entering voice loop.");

    /* 11. Start background tasks */
    xTaskCreate(idle_comment_task, "idle_comment", 4096, NULL, 3, NULL);
    xTaskCreate(listen_loop_task, "listen_loop", 8192, NULL, 5, NULL);
}

/* ── Voice Interaction Loop ───────────────────────────── */

static void listen_loop_task(void *arg)
{
    char transcript[1024];
    char response[2048];
    char emotion[32];

    while (running) {
        display_show_text("Listening...");
        leds_set_emotion(personality_get_current_emotion(&personality));

        /* Capture audio from I2S mic with VAD */
        audio_capture_t capture = {0};
        esp_err_t ret = audio_listen(&capture);
        if (ret != ESP_OK || capture.len == 0) {
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }

        /* Transcribe via Coral Edge TPU */
        display_show_text("Hearing you...");
        ret = stt_transcribe(capture.data, capture.len, transcript, sizeof(transcript));
        audio_capture_free(&capture);

        if (ret != ESP_OK || strlen(transcript) < 2) {
            continue;
        }

        ESP_LOGI(TAG, "Seth: %s", transcript);

        /* Show empathetic feedback while thinking */
        const char *user_emotion = personality_detect_user_emotion(&personality, transcript);
        if (strcmp(user_emotion, "frustrated") == 0 ||
            strcmp(user_emotion, "sad") == 0 ||
            strcmp(user_emotion, "anxious") == 0) {
            leds_set_emotion("caring");
        } else {
            leds_set_emotion("focused");
        }

        /* Think: send to Ollama via WiFi, get response */
        display_show_text("Thinking...");
        ret = personality_chat(&personality, transcript, response, sizeof(response),
                               emotion, sizeof(emotion));
        if (ret != ESP_OK) {
            ESP_LOGE(TAG, "Chat failed");
            display_show_text("Error...");
            leds_set_emotion("concerned");
            vTaskDelay(pdMS_TO_TICKS(1000));
            continue;
        }

        ESP_LOGI(TAG, "Monika: %s", response);

        /* Express */
        display_show_emotion(emotion);
        leds_set_emotion(emotion);

        /* Speak via FPGA TTS */
        tts_speak(response, emotion);

        /* Return to idle display */
        display_start_idle_animation();
    }

    vTaskDelete(NULL);
}

/* ── Idle Commentary ──────────────────────────────────── */

static void idle_comment_task(void *arg)
{
    while (running) {
        /* Wait 2-10 minutes between idle checks */
        uint32_t interval_ms = 120000 + (esp_random() % 480000);
        vTaskDelay(pdMS_TO_TICKS(interval_ms));

        if (!running) break;

        /* 30% chance of commenting */
        if ((esp_random() % 100) >= 30) continue;

        char comment[512];
        char emotion[32];
        esp_err_t ret = personality_generate_idle_comment(&personality,
                                                          comment, sizeof(comment),
                                                          emotion, sizeof(emotion));
        if (ret == ESP_OK && strlen(comment) > 0) {
            on_idle_comment(comment, emotion);
        }
    }

    vTaskDelete(NULL);
}

static void on_idle_comment(const char *text, const char *emotion)
{
    if (audio_is_playing()) return;

    ESP_LOGI(TAG, "Monika (idle): %s", text);
    display_show_emotion(emotion);
    leds_set_emotion(emotion);
    tts_speak(text, emotion);
    display_start_idle_animation();
}
