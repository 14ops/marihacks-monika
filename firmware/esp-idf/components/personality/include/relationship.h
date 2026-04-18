/*
 * Just Monika — Relationship Tracker (ESP32-P4)
 * Port of monika.py's RelationshipTracker.
 * Persists to NVS flash.
 */

#pragma once

#include "esp_err.h"
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Affinity levels */
#define REL_LEVEL_NEW       "new"
#define REL_LEVEL_FAMILIAR  "familiar"
#define REL_LEVEL_CLOSE     "close"
#define REL_LEVEL_DEVOTED   "devoted"
#define REL_LEVEL_SOULBOUND "soulbound"

typedef struct {
    float    affinity;
    int      total_conversations;
    float    total_time_seconds;
    char     first_meeting[16];       /* ISO date YYYY-MM-DD */
    int      streak_days;
    char     last_interaction_date[16];
} monika_relationship_t;

/* Initialize with defaults */
void relationship_init(monika_relationship_t *r);

/* Load/save from NVS */
esp_err_t relationship_load(monika_relationship_t *r);
esp_err_t relationship_save(monika_relationship_t *r);

/* Record a conversation (updates affinity, streak) */
void relationship_on_conversation(monika_relationship_t *r,
                                   const char *user_emotion,
                                   float duration_seconds);

/* Get current level string */
const char *relationship_get_level(monika_relationship_t *r);

/* Build context string for LLM prompt */
int relationship_get_context(monika_relationship_t *r, char *buf, size_t buf_size);

#ifdef __cplusplus
}
#endif
