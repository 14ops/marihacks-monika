/*
 * Just Monika — LLM Client (ESP32-P4 → Ollama via WiFi)
 *
 * v2 architecture: deep inference runs on the home server.
 * ESP32-P4 sends text queries over HTTP and receives streaming tokens.
 * Port of llm.py's MonikaLLM chat interface, but HTTP instead of NPU.
 */

#pragma once

#include "esp_err.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Max sizes */
#define LLM_MAX_RESPONSE    2048
#define LLM_MAX_PROMPT      4096
#define LLM_MAX_HISTORY     20   /* Last 20 messages (10 exchanges) */

/* Single chat message */
typedef struct {
    char role[16];       /* "system", "user", "assistant" */
    char content[512];
} llm_message_t;

/* Initialize the Ollama HTTP client */
esp_err_t llm_client_init(void);

/* Ping the Ollama server. Returns true if reachable. */
bool llm_client_ping(void);

/* Send a chat request and receive the response (blocking).
 * system_prompt: personality prompt
 * user_input: what Seth said
 * memory_context: semantic memory context string
 * user_emotion: detected emotion string
 * response: output buffer for Monika's response
 * response_size: size of response buffer
 */
esp_err_t llm_client_chat(const char *system_prompt,
                           const char *user_input,
                           const char *memory_context,
                           const char *user_emotion,
                           char *response, size_t response_size);

/* Conversation history management */
void llm_client_add_history(const char *role, const char *content);
void llm_client_clear_history(void);
int  llm_client_get_history_count(void);

/* Get/set the model name */
const char *llm_client_get_model(void);

#ifdef __cplusplus
}
#endif
