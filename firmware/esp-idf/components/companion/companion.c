/*
 * Just Monika — ESP32-C6 Companion SPI Driver (ESP32-P4)
 *
 * Manages the SPI3 link between the P4 host and the C6 companion MCU.
 * The C6 handles WiFi; the P4 offloads network work via this channel.
 *
 * Frame format (P4 → C6, full-duplex):
 *   [0xC6][0xC6][cmd:1][len:1][payload:len]
 *
 * When CONFIG_MONIKA_COMPANION_MOCK is set the driver skips real SPI
 * initialisation and returns canned responses, which is useful for
 * builds that run on the host or without the companion attached.
 */

#include "companion.h"

#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include "esp_log.h"
#include "driver/spi_master.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

/* hardware.h lives one level above components/ inside main/ */
#include "../../main/hardware.h"

static const char *TAG = "c6_companion";

/* ── Config fallbacks ─────────────────────────────────────
 * All pins come from hardware.h; nothing is hard-coded here.
 */
#ifndef CONFIG_MONIKA_C6_SPI_CLK_HZ
#define CONFIG_MONIKA_C6_SPI_CLK_HZ  (20 * 1000 * 1000)  /* 20 MHz */
#endif

/* Maximum payload bytes in a single framed message */
#define COMPANION_MAX_PAYLOAD  64u

/* Full frame: 2 magic + 1 cmd + 1 len + payload */
#define COMPANION_FRAME_HDR    4u
#define COMPANION_MAX_FRAME    (COMPANION_FRAME_HDR + COMPANION_MAX_PAYLOAD)

/* ── State ────────────────────────────────────────────────
 * spi3_handle is set once in companion_spi_init() and never cleared.
 * A FreeRTOS mutex serialises concurrent callers.
 */
static spi_device_handle_t  spi3_handle   = NULL;
static SemaphoreHandle_t    spi3_mutex    = NULL;
static bool                 initialized   = false;

/* ── Helpers ──────────────────────────────────────────────*/

/**
 * Build a framed packet into @p buf (caller supplies COMPANION_MAX_FRAME
 * bytes of space).  Returns the total frame length.
 */
static size_t build_frame(uint8_t *buf, uint8_t cmd,
                          const uint8_t *payload, uint8_t plen)
{
    buf[0] = COMPANION_MAGIC_0;
    buf[1] = COMPANION_MAGIC_1;
    buf[2] = cmd;
    buf[3] = plen;
    if (plen && payload) {
        memcpy(buf + COMPANION_FRAME_HDR, payload, plen);
    }
    return (size_t)(COMPANION_FRAME_HDR + plen);
}

/* ── Public API ───────────────────────────────────────────*/

esp_err_t companion_spi_init(void)
{
    if (initialized) {
        return ESP_OK;
    }

#ifdef CONFIG_MONIKA_COMPANION_MOCK
    ESP_LOGW(TAG, "Mock mode — SPI3 init skipped");
    initialized = true;
    return ESP_OK;
#endif

    ESP_LOGI(TAG, "Initializing SPI3 for ESP32-C6 companion...");

    spi_bus_config_t bus_cfg = {
        /* TODO: C6_SPI_MISO not yet assigned in hardware.h — using -1 (TX-only
         *       for now).  Once the MISO line is wired and the GPIO is confirmed,
         *       replace -1 with C6_SPI_MISO and add the define to hardware.h. */
        .miso_io_num   = -1,
        .mosi_io_num   = EINK_SPI_MOSI,   /* shared SPI3 bus */
        .sclk_io_num   = EINK_SPI_SCLK,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = COMPANION_MAX_FRAME,
    };

    esp_err_t err = spi_bus_initialize(C6_SPI_HOST, &bus_cfg, SPI_DMA_CH_AUTO);
    if (err == ESP_ERR_INVALID_STATE) {
        /* Bus already initialised by the display driver — that is expected on
         * SPI3 (shared bus).  Skip re-init and go straight to add_device. */
        ESP_LOGD(TAG, "SPI3 bus already initialized (display), skipping bus init");
    } else if (err != ESP_OK) {
        ESP_LOGE(TAG, "spi_bus_initialize failed: %s", esp_err_to_name(err));
        return err;
    }

    spi_device_interface_config_t dev_cfg = {
        .clock_speed_hz = CONFIG_MONIKA_C6_SPI_CLK_HZ,
        .mode           = 0,              /* CPOL=0, CPHA=0 */
        .spics_io_num   = C6_SPI_CS,
        .queue_size     = 4,
        .pre_cb         = NULL,
        .post_cb        = NULL,
    };

    err = spi_bus_add_device(C6_SPI_HOST, &dev_cfg, &spi3_handle);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "spi_bus_add_device failed: %s", esp_err_to_name(err));
        return err;
    }

    spi3_mutex = xSemaphoreCreateMutex();
    if (!spi3_mutex) {
        ESP_LOGE(TAG, "Failed to create SPI mutex");
        return ESP_ERR_NO_MEM;
    }

    initialized = true;
    ESP_LOGI(TAG, "SPI3 companion ready (CS=GPIO%d, CLK=%d Hz)",
             C6_SPI_CS, CONFIG_MONIKA_C6_SPI_CLK_HZ);
    return ESP_OK;
}

esp_err_t companion_exchange_data(const uint8_t *tx_data, uint8_t *rx_data,
                                  size_t length)
{
    if (length == 0) {
        return ESP_OK;
    }

#ifdef CONFIG_MONIKA_COMPANION_MOCK
    /* In mock mode zero-fill rx and pretend the transfer succeeded. */
    if (rx_data) {
        memset(rx_data, 0, length);
    }
    return ESP_OK;
#endif

    if (!initialized || !spi3_handle) {
        ESP_LOGE(TAG, "companion_exchange_data called before init");
        return ESP_ERR_INVALID_STATE;
    }

    spi_transaction_t t = {
        .length    = length * 8u,  /* spi_transaction_t.length is in bits */
        .tx_buffer = tx_data,
        .rx_buffer = rx_data,
    };

    if (xSemaphoreTake(spi3_mutex, pdMS_TO_TICKS(100)) != pdTRUE) {
        ESP_LOGE(TAG, "Timeout waiting for SPI mutex");
        return ESP_ERR_TIMEOUT;
    }

    esp_err_t err = spi_device_transmit(spi3_handle, &t);
    xSemaphoreGive(spi3_mutex);

    if (err != ESP_OK) {
        ESP_LOGE(TAG, "spi_device_transmit failed: %s", esp_err_to_name(err));
    }
    return err;
}

esp_err_t companion_send_wifi_result(const char *ssid, uint8_t status)
{
    if (!ssid) {
        return ESP_ERR_INVALID_ARG;
    }

    /* Payload: ssid_len(1) + ssid(≤32) + status(1) */
    size_t ssid_len = strnlen(ssid, 32);
    uint8_t payload[34];          /* 1 + 32 + 1 */
    payload[0] = (uint8_t)ssid_len;
    memcpy(payload + 1, ssid, ssid_len);
    payload[1 + ssid_len] = status;
    uint8_t plen = (uint8_t)(1u + ssid_len + 1u);

    uint8_t frame[COMPANION_MAX_FRAME];
    size_t  frame_len = build_frame(frame, COMPANION_CMD_WIFI_RESULT,
                                    payload, plen);

    ESP_LOGD(TAG, "Sending WiFi result: ssid='%.*s' status=%u",
             (int)ssid_len, ssid, status);

    return companion_exchange_data(frame, NULL, frame_len);
}

esp_err_t companion_get_status(companion_status_t *out)
{
    if (!out) {
        return ESP_ERR_INVALID_ARG;
    }

#ifdef CONFIG_MONIKA_COMPANION_MOCK
    /* Return a plausible mock status: WiFi connected, 192.168.1.200, -60 dBm */
    out->wifi_connected = 1;
    out->ip[0] = 192; out->ip[1] = 168; out->ip[2] = 1; out->ip[3] = 200;
    out->rssi     = (uint8_t)(-60);   /* cast: 0xC4 → -60 when read as int8_t */
    out->reserved = 0;
    return ESP_OK;
#endif

    /* Send a status-request frame (no payload). */
    uint8_t tx[COMPANION_MAX_FRAME];
    uint8_t rx[COMPANION_MAX_FRAME];
    memset(tx, 0, sizeof(tx));
    memset(rx, 0, sizeof(rx));

    size_t frame_len = build_frame(tx, COMPANION_CMD_STATUS_REQ, NULL, 0);

    /* The response is full-duplex: C6 shifts out its status in the same
     * transaction.  We expect MAGIC + CMD_STATUS_RESP + len(6) + payload. */
    esp_err_t err = companion_exchange_data(tx, rx, frame_len);
    if (err != ESP_OK) {
        return err;
    }

    /* Validate response magic and command byte. */
    if (rx[0] != COMPANION_MAGIC_0 || rx[1] != COMPANION_MAGIC_1) {
        ESP_LOGW(TAG, "Bad response magic: 0x%02X 0x%02X", rx[0], rx[1]);
        return ESP_ERR_INVALID_RESPONSE;
    }
    if (rx[2] != COMPANION_CMD_STATUS_RESP) {
        ESP_LOGW(TAG, "Unexpected response cmd: 0x%02X", rx[2]);
        return ESP_ERR_INVALID_RESPONSE;
    }

    uint8_t plen = rx[3];
    if (plen < sizeof(companion_status_t)) {
        ESP_LOGW(TAG, "Status payload too short: %u", plen);
        return ESP_ERR_INVALID_SIZE;
    }

    memcpy(out, rx + COMPANION_FRAME_HDR, sizeof(companion_status_t));
    return ESP_OK;
}
