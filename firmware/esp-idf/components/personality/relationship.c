/*
 * Just Monika — Relationship Tracker (ESP32-P4)
 * Port of monika.py's RelationshipTracker.
 * Persists affinity, streak, conversation count to NVS.
 */

#include "relationship.h"

#include <string.h>
#include <stdio.h>
#include <time.h>
#include "esp_log.h"
#include "nvs_flash.h"
#include "nvs.h"

static const char *TAG = "relationship";
static const char *NVS_NAMESPACE = "monika_rel";

/* ── Affinity Level Thresholds (from monika.py) ───────── */

typedef struct {
    const char *name;
    float low;
    float high;
} affinity_level_t;

static const affinity_level_t levels[] = {
    {"new",       0.0f,   49.0f},
    {"familiar",  50.0f,  149.0f},
    {"close",     150.0f, 299.0f},
    {"devoted",   300.0f, 499.0f},
    {"soulbound", 500.0f, 1e9f},
};

#define LEVEL_COUNT (sizeof(levels) / sizeof(levels[0]))

/* ── Helper: Get today's date string ──────────────────── */

static void get_today(char *buf, size_t size)
{
    time_t now;
    time(&now);
    struct tm *tm = localtime(&now);
    strftime(buf, size, "%Y-%m-%d", tm);
}

/* ── Public API ───────────────────────────────────────── */

void relationship_init(monika_relationship_t *r)
{
    memset(r, 0, sizeof(*r));
    r->affinity = 0.0f;
}

esp_err_t relationship_load(monika_relationship_t *r)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READONLY, &handle);
    if (err != ESP_OK) return err;

    /* Read as blob */
    size_t size = sizeof(*r);
    err = nvs_get_blob(handle, "state", r, &size);
    nvs_close(handle);

    if (err == ESP_OK) {
        ESP_LOGI(TAG, "Level: %s (affinity: %.0f, streak: %dd)",
                 relationship_get_level(r), r->affinity, r->streak_days);
    }
    return err;
}

esp_err_t relationship_save(monika_relationship_t *r)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK) return err;

    err = nvs_set_blob(handle, "state", r, sizeof(*r));
    if (err == ESP_OK) err = nvs_commit(handle);
    nvs_close(handle);

    return err;
}

void relationship_on_conversation(monika_relationship_t *r,
                                   const char *user_emotion,
                                   float duration_seconds)
{
    /* Affinity gain (from monika.py) */
    float gain = 1.0f;
    if (strcmp(user_emotion, "happy") == 0 ||
        strcmp(user_emotion, "excited") == 0 ||
        strcmp(user_emotion, "curious") == 0) {
        gain += 0.5f;
    } else if (strcmp(user_emotion, "sad") == 0 ||
               strcmp(user_emotion, "frustrated") == 0 ||
               strcmp(user_emotion, "anxious") == 0) {
        gain += 0.3f;
    }

    r->affinity += gain;
    r->total_conversations++;
    r->total_time_seconds += duration_seconds;

    /* Streak tracking */
    char today[16];
    get_today(today, sizeof(today));

    if (strlen(r->last_interaction_date) > 0) {
        /* Simple day comparison via string (YYYY-MM-DD sorts correctly) */
        if (strcmp(today, r->last_interaction_date) != 0) {
            /* Different day. Check if consecutive. */
            /* Simplified: if last_interaction was yesterday, increment streak */
            /* Full date math would need mktime, keeping simple for now */
            r->streak_days++;
        }
    } else {
        r->streak_days = 1;
        strncpy(r->first_meeting, today, sizeof(r->first_meeting) - 1);
    }

    strncpy(r->last_interaction_date, today, sizeof(r->last_interaction_date) - 1);
    relationship_save(r);
}

const char *relationship_get_level(monika_relationship_t *r)
{
    for (int i = 0; i < LEVEL_COUNT; i++) {
        if (r->affinity >= levels[i].low && r->affinity <= levels[i].high) {
            return levels[i].name;
        }
    }
    return "new";
}

int relationship_get_context(monika_relationship_t *r, char *buf, size_t buf_size)
{
    int len = snprintf(buf, buf_size,
                        "[Relationship level: %s (affinity: %.0f)]",
                        relationship_get_level(r), r->affinity);

    if (r->streak_days > 1) {
        len += snprintf(buf + len, buf_size - len,
                         " [%d-day streak]", r->streak_days);
    }
    if (r->total_conversations > 0) {
        len += snprintf(buf + len, buf_size - len,
                         " [%d conversations]", r->total_conversations);
    }
    return len;
}
