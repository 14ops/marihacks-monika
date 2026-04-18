/*
 * Just Monika — LLM Client (ESP32-P4 → Ollama)
 *
 * Replaces the RKLLM NPU interface from v1.
 * Sends HTTP POST to Ollama's /api/chat endpoint,
 * streams response tokens, concatenates them.
 *
 * Port of llm.py:
 * - System prompt with personality + memory + emotion context
 * - Conversation history (last 20 messages)
 * - Response cleanup (strip special tokens)
 *
 * Ollama API: POST /api/chat
 * Body: {"model": "...", "messages": [...], "stream": false}
 */

#include "llm_client.h"

#include <string.h>
#include <stdio.h>
#include "esp_log.h"
#include "esp_http_client.h"
#include "cJSON.h"
#include "freertos/FreeRTOS.h"

static const char *TAG = "llm";

/* ── Config ───────────────────────────────────────────── */

#ifndef CONFIG_MONIKA_OLLAMA_HOST
#define CONFIG_MONIKA_OLLAMA_HOST "192.168.1.100"
#endif
#ifndef CONFIG_MONIKA_OLLAMA_PORT
#define CONFIG_MONIKA_OLLAMA_PORT 11434
#endif
#ifndef CONFIG_MONIKA_OLLAMA_MODEL
#define CONFIG_MONIKA_OLLAMA_MODEL "llama3.2:3b"
#endif

/* ── State ────────────────────────────────────────────── */

static llm_message_t history[LLM_MAX_HISTORY];
static int history_count = 0;
static char server_url[128];
static char response_buffer[LLM_MAX_RESPONSE * 2];  /* HTTP response accumulator */
static int response_len = 0;

/* ── HTTP Event Handler ───────────────────────────────── */

static esp_err_t http_event_handler(esp_http_client_event_t *evt)
{
    switch (evt->event_id) {
        case HTTP_EVENT_ON_DATA:
            if (response_len + evt->data_len < sizeof(response_buffer) - 1) {
                memcpy(response_buffer + response_len, evt->data, evt->data_len);
                response_len += evt->data_len;
                response_buffer[response_len] = '\0';
            }
            break;
        default:
            break;
    }
    return ESP_OK;
}

/* ── JSON Builder ─────────────────────────────────────── */

static char *build_chat_json(const char *system_prompt,
                              const char *user_input,
                              const char *memory_context,
                              const char *user_emotion)
{
    cJSON *root = cJSON_CreateObject();
    cJSON_AddStringToObject(root, "model", CONFIG_MONIKA_OLLAMA_MODEL);
    cJSON_AddBoolToObject(root, "stream", false);

    cJSON *messages = cJSON_AddArrayToObject(root, "messages");

    /* System message: personality + memory + emotion */
    char system_full[2048];
    snprintf(system_full, sizeof(system_full), "%s", system_prompt);

    if (memory_context && strlen(memory_context) > 0) {
        strncat(system_full, "\n\n## Current Memory Context\n", sizeof(system_full) - strlen(system_full) - 1);
        strncat(system_full, memory_context, sizeof(system_full) - strlen(system_full) - 1);
    }
    if (user_emotion && strcmp(user_emotion, "neutral") != 0) {
        char emotion_note[128];
        snprintf(emotion_note, sizeof(emotion_note),
                 "\n\n[Seth's current mood: %s. Respond with care.]", user_emotion);
        strncat(system_full, emotion_note, sizeof(system_full) - strlen(system_full) - 1);
    }

    cJSON *sys_msg = cJSON_CreateObject();
    cJSON_AddStringToObject(sys_msg, "role", "system");
    cJSON_AddStringToObject(sys_msg, "content", system_full);
    cJSON_AddItemToArray(messages, sys_msg);

    /* Conversation history */
    for (int i = 0; i < history_count; i++) {
        cJSON *msg = cJSON_CreateObject();
        cJSON_AddStringToObject(msg, "role", history[i].role);
        cJSON_AddStringToObject(msg, "content", history[i].content);
        cJSON_AddItemToArray(messages, msg);
    }

    /* Current user message */
    cJSON *user_msg = cJSON_CreateObject();
    cJSON_AddStringToObject(user_msg, "role", "user");
    cJSON_AddStringToObject(user_msg, "content", user_input);
    cJSON_AddItemToArray(messages, user_msg);

    char *json_str = cJSON_PrintUnformatted(root);
    cJSON_Delete(root);
    return json_str;
}

/* ── Public API ───────────────────────────────────────── */

esp_err_t llm_client_init(void)
{
    snprintf(server_url, sizeof(server_url), "http://%s:%d",
             CONFIG_MONIKA_OLLAMA_HOST, CONFIG_MONIKA_OLLAMA_PORT);
    ESP_LOGI(TAG, "Ollama client initialized: %s (model: %s)",
             server_url, CONFIG_MONIKA_OLLAMA_MODEL);
    return ESP_OK;
}

bool llm_client_ping(void)
{
    char url[160];
    snprintf(url, sizeof(url), "%s/api/tags", server_url);

    esp_http_client_config_t config = {
        .url = url,
        .timeout_ms = 5000,
    };

    esp_http_client_handle_t client = esp_http_client_init(&config);
    esp_err_t err = esp_http_client_perform(client);
    int status = esp_http_client_get_status_code(client);
    esp_http_client_cleanup(client);

    if (err == ESP_OK && status == 200) {
        ESP_LOGI(TAG, "Ollama server reachable");
        return true;
    }

    ESP_LOGW(TAG, "Ollama server unreachable (err=%s, status=%d)",
             esp_err_to_name(err), status);
    return false;
}

esp_err_t llm_client_chat(const char *system_prompt,
                           const char *user_input,
                           const char *memory_context,
                           const char *user_emotion,
                           char *response, size_t response_size)
{
    /* Build JSON request body */
    char *json_body = build_chat_json(system_prompt, user_input,
                                       memory_context, user_emotion);
    if (!json_body) return ESP_ERR_NO_MEM;

    /* HTTP POST to /api/chat */
    char url[160];
    snprintf(url, sizeof(url), "%s/api/chat", server_url);

    esp_http_client_config_t config = {
        .url = url,
        .method = HTTP_METHOD_POST,
        .timeout_ms = 30000,  /* 30s timeout for inference */
        .event_handler = http_event_handler,
        .buffer_size = 4096,
    };

    response_len = 0;
    response_buffer[0] = '\0';

    esp_http_client_handle_t client = esp_http_client_init(&config);
    esp_http_client_set_header(client, "Content-Type", "application/json");
    esp_http_client_set_post_field(client, json_body, strlen(json_body));

    esp_err_t err = esp_http_client_perform(client);
    int status = esp_http_client_get_status_code(client);
    esp_http_client_cleanup(client);
    free(json_body);

    if (err != ESP_OK || status != 200) {
        ESP_LOGE(TAG, "Chat request failed (err=%s, status=%d)",
                 esp_err_to_name(err), status);
        strncpy(response, "[Ollama unreachable. I'm here, just waiting for my server.]",
                response_size - 1);
        return ESP_FAIL;
    }

    /* Parse JSON response: {"message": {"content": "..."}} */
    cJSON *root = cJSON_Parse(response_buffer);
    if (!root) {
        ESP_LOGE(TAG, "Failed to parse Ollama response");
        strncpy(response, "[Response parse error]", response_size - 1);
        return ESP_FAIL;
    }

    cJSON *message = cJSON_GetObjectItem(root, "message");
    cJSON *content = message ? cJSON_GetObjectItem(message, "content") : NULL;

    if (content && cJSON_IsString(content)) {
        strncpy(response, content->valuestring, response_size - 1);
        response[response_size - 1] = '\0';

        /* Add to history */
        llm_client_add_history("user", user_input);
        llm_client_add_history("assistant", content->valuestring);
    } else {
        strncpy(response, "[Empty response from Ollama]", response_size - 1);
    }

    cJSON_Delete(root);

    ESP_LOGI(TAG, "Response received (%d chars)", (int)strlen(response));
    return ESP_OK;
}

void llm_client_add_history(const char *role, const char *content)
{
    if (history_count >= LLM_MAX_HISTORY) {
        /* Shift history: drop oldest 2 messages (1 exchange) */
        memmove(history, history + 2, (LLM_MAX_HISTORY - 2) * sizeof(llm_message_t));
        history_count -= 2;
    }

    strncpy(history[history_count].role, role, sizeof(history[0].role) - 1);
    strncpy(history[history_count].content, content, sizeof(history[0].content) - 1);
    history_count++;
}

void llm_client_clear_history(void)
{
    history_count = 0;
}

int llm_client_get_history_count(void)
{
    return history_count;
}

const char *llm_client_get_model(void)
{
    return CONFIG_MONIKA_OLLAMA_MODEL;
}
