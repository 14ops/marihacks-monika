/*
 * Just Monika — Memory Store (ESP32-P4)
 *
 * Simplified port of memory.py.
 * No vector embeddings (too heavy for ESP32). Uses:
 * - Key-value facts (persisted to NVS)
 * - Recent exchange log (RAM only, last 10)
 * - Pattern-based fact extraction from user text
 */

#include "memory_store.h"

#include <string.h>
#include <stdio.h>
#include <ctype.h>
#include <time.h>
#include "esp_log.h"
#include "nvs_flash.h"
#include "nvs.h"

static const char *TAG = "memory";
static const char *NVS_NAMESPACE = "monika_mem";

/* ── Fact Extraction Patterns (from memory.py) ────────── */

typedef struct {
    const char *key;
    const char *triggers[4];
} fact_pattern_t;

static const fact_pattern_t fact_patterns[] = {
    {"name",     {"my name is", "call me", "i'm called", NULL}},
    {"work",     {"i work at", "i work for", "my job is", "i'm a "}},
    {"location", {"i live in", "i'm from", "i'm based in", NULL}},
    {"studies",  {"i'm studying", "i study", "i'm majoring in", NULL}},
    {"birthday", {"my birthday is", "born on", NULL, NULL}},
    {"hobby",    {"i enjoy", "my hobby is", "i spend time", NULL}},
};

#define PATTERN_COUNT (sizeof(fact_patterns) / sizeof(fact_patterns[0]))

/* ── Case-insensitive strstr ──────────────────────────── */

static const char *strcasestr_local(const char *haystack, const char *needle)
{
    size_t nlen = strlen(needle);
    if (nlen == 0) return haystack;
    for (; *haystack; haystack++) {
        if (strncasecmp(haystack, needle, nlen) == 0) return haystack;
    }
    return NULL;
}

/* ── Public API ───────────────────────────────────────── */

void memory_init(monika_memory_t *m)
{
    memset(m, 0, sizeof(*m));
}

esp_err_t memory_load(monika_memory_t *m)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READONLY, &handle);
    if (err != ESP_OK) return err;

    /* Load facts as blob */
    size_t size = sizeof(m->facts);
    err = nvs_get_blob(handle, "facts", m->facts, &size);
    if (err == ESP_OK) {
        int32_t count = 0;
        nvs_get_i32(handle, "fact_count", &count);
        m->fact_count = (int)count;
        m->count = m->fact_count;
        ESP_LOGI(TAG, "Loaded %d facts from NVS", m->fact_count);
    }

    nvs_close(handle);
    return ESP_OK;
}

esp_err_t memory_save(monika_memory_t *m)
{
    nvs_handle_t handle;
    esp_err_t err = nvs_open(NVS_NAMESPACE, NVS_READWRITE, &handle);
    if (err != ESP_OK) return err;

    nvs_set_blob(handle, "facts", m->facts, sizeof(memory_fact_t) * m->fact_count);
    nvs_set_i32(handle, "fact_count", m->fact_count);
    nvs_commit(handle);
    nvs_close(handle);

    ESP_LOGI(TAG, "Saved %d facts to NVS", m->fact_count);
    return ESP_OK;
}

void memory_remember_fact(monika_memory_t *m, const char *key, const char *value)
{
    /* Check if key already exists, update it */
    for (int i = 0; i < m->fact_count; i++) {
        if (strcasecmp(m->facts[i].key, key) == 0) {
            strncpy(m->facts[i].value, value, MEMORY_MAX_VAL_LEN - 1);
            memory_save(m);
            return;
        }
    }

    /* Add new fact */
    if (m->fact_count < MEMORY_MAX_FACTS) {
        strncpy(m->facts[m->fact_count].key, key, MEMORY_MAX_KEY_LEN - 1);
        strncpy(m->facts[m->fact_count].value, value, MEMORY_MAX_VAL_LEN - 1);
        m->fact_count++;
        m->count = m->fact_count + m->exchange_count;
        memory_save(m);
    }
}

void memory_remember_exchange(monika_memory_t *m,
                               const char *user_text,
                               const char *monika_text)
{
    /* Circular buffer for exchanges */
    int idx = m->exchange_count % MEMORY_MAX_EXCHANGES;

    strncpy(m->exchanges[idx].user_text, user_text, sizeof(m->exchanges[0].user_text) - 1);
    strncpy(m->exchanges[idx].monika_text, monika_text, sizeof(m->exchanges[0].monika_text) - 1);

    time_t now;
    time(&now);
    m->exchanges[idx].timestamp = (int64_t)now;

    if (m->exchange_count < MEMORY_MAX_EXCHANGES) {
        m->exchange_count++;
    }
    m->count = m->fact_count + m->exchange_count;
}

void memory_extract_facts(monika_memory_t *m, const char *user_text)
{
    for (int p = 0; p < PATTERN_COUNT; p++) {
        for (int t = 0; t < 4 && fact_patterns[p].triggers[t]; t++) {
            if (strcasestr_local(user_text, fact_patterns[p].triggers[t])) {
                memory_remember_fact(m, fact_patterns[p].key, user_text);
                break;  /* One match per category is enough */
            }
        }
    }
}

int memory_recall(monika_memory_t *m, const char *query, char *buf, size_t buf_size)
{
    int len = 0;

    /* Include known facts */
    if (m->fact_count > 0) {
        len += snprintf(buf + len, buf_size - len, "Known facts: ");
        int start = m->fact_count > 5 ? m->fact_count - 5 : 0;
        for (int i = start; i < m->fact_count; i++) {
            if (i > start) len += snprintf(buf + len, buf_size - len, "; ");
            len += snprintf(buf + len, buf_size - len, "%s: %s",
                             m->facts[i].key, m->facts[i].value);
        }
    }

    /* Include recent exchanges (simple keyword match on query) */
    if (m->exchange_count > 0 && query && strlen(query) > 0) {
        /* Just include the last 2 exchanges as context */
        int start = m->exchange_count > 2 ? m->exchange_count - 2 : 0;
        for (int i = start; i < m->exchange_count; i++) {
            int idx = i % MEMORY_MAX_EXCHANGES;
            if (len > 0) len += snprintf(buf + len, buf_size - len, "\n");
            len += snprintf(buf + len, buf_size - len,
                             "Recent: Seth said \"%s\"",
                             m->exchanges[idx].user_text);
        }
    }

    return len;
}
