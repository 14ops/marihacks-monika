/*
 * Just Monika — Memory Store (ESP32-P4)
 *
 * Simplified port of memory.py. No vector embeddings on ESP32.
 * Uses key-value fact storage + recent exchange log.
 * Facts persist to NVS, exchanges kept in RAM (last N).
 */

#pragma once

#include "esp_err.h"
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define MEMORY_MAX_FACTS    32
#define MEMORY_MAX_EXCHANGES 10
#define MEMORY_MAX_KEY_LEN  32
#define MEMORY_MAX_VAL_LEN  256

/* Single fact entry */
typedef struct {
    char key[MEMORY_MAX_KEY_LEN];
    char value[MEMORY_MAX_VAL_LEN];
} memory_fact_t;

/* Single exchange entry */
typedef struct {
    char user_text[256];
    char monika_text[512];
    int64_t timestamp;
} memory_exchange_t;

/* Memory store */
typedef struct {
    memory_fact_t facts[MEMORY_MAX_FACTS];
    int fact_count;
    memory_exchange_t exchanges[MEMORY_MAX_EXCHANGES];
    int exchange_count;
    int count;  /* total memories (facts + exchanges) */
} monika_memory_t;

/* Initialize memory store */
void memory_init(monika_memory_t *m);

/* Load/save facts from NVS */
esp_err_t memory_load(monika_memory_t *m);
esp_err_t memory_save(monika_memory_t *m);

/* Store a fact */
void memory_remember_fact(monika_memory_t *m, const char *key, const char *value);

/* Store a conversation exchange */
void memory_remember_exchange(monika_memory_t *m,
                               const char *user_text,
                               const char *monika_text);

/* Extract facts from user text (pattern matching) */
void memory_extract_facts(monika_memory_t *m, const char *user_text);

/* Build recall context string for a query */
int memory_recall(monika_memory_t *m, const char *query, char *buf, size_t buf_size);

#ifdef __cplusplus
}
#endif
