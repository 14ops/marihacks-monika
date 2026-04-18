/*
 * Just Monika — WiFi Station (ESP32-P4 via ESP32-C6 coprocessor)
 * Connects to home network for Ollama server access.
 */

#pragma once

#include "esp_err.h"
#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Initialize WiFi in station mode and start connection */
esp_err_t wifi_init_sta(void);

/* Block until connected or timeout_ms expires. Returns true if connected. */
bool wifi_wait_connected(uint32_t timeout_ms);

/* Check if currently connected */
bool wifi_is_connected(void);

/* Get IP address string (valid only when connected) */
const char *wifi_get_ip(void);

#ifdef __cplusplus
}
#endif
