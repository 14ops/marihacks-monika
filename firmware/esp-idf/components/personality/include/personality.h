/*
 * Just Monika — Personality & Conversation Manager (ESP32-P4)
 *
 * Port of monika.py: wraps the LLM client with:
 * - Keyword emotion detection (ONNX not available on ESP32)
 * - Key-value memory (semantic vectors too heavy for ESP32, simplified)
 * - Relationship tracking that deepens over time
 * - Time-aware greetings and idle commentary
 */

#pragma once

#include "esp_err.h"
#include "emotion.h"
#include "relationship.h"
#include "memory_store.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Personality state (top-level handle) */
typedef struct {
    monika_relationship_t relationship;
    monika_memory_t       memory;
    monika_emotion_t      emotion;
    char current_emotion[32];
    int64_t emotion_timestamp;
    int64_t last_interaction;
    int conversation_count;
    char system_prompt[2048];
} monika_personality_t;

/* Initialize personality subsystem */
esp_err_t personality_init(monika_personality_t *p);

/* Load/save persistent state from NVS */
esp_err_t personality_load_state(monika_personality_t *p);
esp_err_t personality_save_state(monika_personality_t *p);

/* Main chat: user input → (response, emotion) */
esp_err_t personality_chat(monika_personality_t *p,
                            const char *user_input,
                            char *response, size_t response_size,
                            char *out_emotion, size_t emotion_size);

/* Generate time-aware greeting */
esp_err_t personality_get_greeting(monika_personality_t *p,
                                    char *greeting, size_t greeting_size,
                                    char *out_emotion, size_t emotion_size);

/* Generate idle commentary */
esp_err_t personality_generate_idle_comment(monika_personality_t *p,
                                             char *comment, size_t comment_size,
                                             char *out_emotion, size_t emotion_size);

/* Detect user emotion from text */
const char *personality_detect_user_emotion(monika_personality_t *p, const char *text);

/* Get current emotion (with decay to neutral) */
const char *personality_get_current_emotion(monika_personality_t *p);

/* Get relationship level string */
const char *personality_get_level(monika_personality_t *p);

#ifdef __cplusplus
}
#endif
