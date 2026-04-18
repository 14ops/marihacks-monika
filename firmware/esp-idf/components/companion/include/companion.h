#pragma once

#include "esp_err.h"
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ── Wire protocol ────────────────────────────────────────
 * Every frame:  [0xC6][0xC6][cmd:1][len:1][payload:len]
 * Companion MCU (ESP32-C6) responds in the same transaction.
 */
#define COMPANION_MAGIC_0  0xC6u
#define COMPANION_MAGIC_1  0xC6u

/* Command bytes */
#define COMPANION_CMD_WIFI_RESULT  0x01u  /**< P4 → C6: push scan/connect result */
#define COMPANION_CMD_STATUS_REQ   0x02u  /**< P4 → C6: request status word       */
#define COMPANION_CMD_STATUS_RESP  0x82u  /**< C6 → P4: status response           */
#define COMPANION_CMD_NOP          0x00u  /**< filler / padding                   */

/** Status word returned by companion_get_status(). */
typedef struct {
    uint8_t wifi_connected;   /**< 1 = C6 reports WiFi link up  */
    uint8_t ip[4];            /**< IPv4 address from C6         */
    uint8_t rssi;             /**< 2's-complement RSSI (cast to int8_t) */
    uint8_t reserved;
} companion_status_t;

/**
 * @brief Initialize the SPI3 bus for ESP32-C6 companion communication.
 *
 * Safe to call multiple times; subsequent calls return ESP_OK immediately.
 */
esp_err_t companion_spi_init(void);

/**
 * @brief Full-duplex SPI exchange with the ESP32-C6 companion.
 *
 * @param tx_data  Bytes to transmit (must be DMA-capable memory, or NULL for
 *                 zero-fill).
 * @param rx_data  Buffer to receive into (must be DMA-capable memory, or NULL
 *                 to discard).
 * @param length   Number of bytes to transfer.
 */
esp_err_t companion_exchange_data(const uint8_t *tx_data, uint8_t *rx_data,
                                  size_t length);

/**
 * @brief Send a WiFi connect/scan result to the companion.
 *
 * Frames:  MAGIC CMD_WIFI_RESULT ssid_len[1] ssid[ssid_len] status[1]
 *
 * @param ssid    NUL-terminated network SSID (max 32 chars).
 * @param status  0 = connected, non-zero = error code.
 */
esp_err_t companion_send_wifi_result(const char *ssid, uint8_t status);

/**
 * @brief Query the companion for its current status.
 *
 * @param[out] out  Filled with status fields on success.
 */
esp_err_t companion_get_status(companion_status_t *out);

#ifdef __cplusplus
}
#endif
