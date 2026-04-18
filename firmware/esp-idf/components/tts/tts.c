/*
 * Just Monika — Text-to-Speech (ESP32-P4 → ECP5 FPGA)
 *
 * The ECP5-25F FPGA runs a Kokoro TTS DSP pipeline in Verilog.
 * ESP32-P4 sends text + emotion over SPI; FPGA streams PCM back.
 *
 * SPI framing protocol (FPGA is slave, ESP32 is master):
 *   TX frame: [CMD:1][EMOTION:1][LEN_HI:1][LEN_LO:1][TEXT:LEN]
 *   CMD 0x01 = SPEAK
 *   ACK byte: 0xAC (FPGA ready to stream PCM)
 *
 * Mock mode (CONFIG_MONIKA_TTS_MOCK=y):
 *   Skips all SPI activity; logs text + emotion to console.
 *   Default-enabled so the firmware boots without hardware.
 */

#include "tts.h"

#include <string.h>
#include <stdbool.h>
#include <stdlib.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/spi_master.h"

#include "hardware.h"

static const char *TAG = "tts";

/* ── Protocol constants ───────────────────────────────────── */

#define TTS_CMD_SPEAK       0x01u
#define TTS_ACK             0xACu
#define TTS_MAX_TEXT        512       /* bytes, FPGA FIFO limit      */
#define TTS_ACK_TIMEOUT_MS  2000      /* ms to wait for FPGA ACK     */
#define TTS_SPI_CLOCK_HZ    (8 * 1000 * 1000)  /* 8 MHz, ECP5 rated >40 MHz   */

/* ── Emotion byte encoding ────────────────────────────────── */

typedef enum {
    EMOTION_NEUTRAL   = 0x00,
    EMOTION_HAPPY     = 0x01,
    EMOTION_CARING    = 0x02,
    EMOTION_PLAYFUL   = 0x03,
    EMOTION_CURIOUS   = 0x04,
    EMOTION_CONCERNED = 0x05,
    EMOTION_FOCUSED   = 0x06,
    EMOTION_PROUD     = 0x07,
    EMOTION_AMUSED    = 0x08,
} tts_emotion_byte_t;

/* ── State ────────────────────────────────────────────────── */

static bool s_ready       = false;
static bool s_mock_mode   = false;
static spi_device_handle_t s_spi = NULL;

/* ── Private helpers ──────────────────────────────────────── */

static tts_emotion_byte_t emotion_to_byte(const char *emotion)
{
    if (!emotion) return EMOTION_NEUTRAL;
    if (strcmp(emotion, "happy")     == 0) return EMOTION_HAPPY;
    if (strcmp(emotion, "caring")    == 0) return EMOTION_CARING;
    if (strcmp(emotion, "playful")   == 0) return EMOTION_PLAYFUL;
    if (strcmp(emotion, "curious")   == 0) return EMOTION_CURIOUS;
    if (strcmp(emotion, "concerned") == 0) return EMOTION_CONCERNED;
    if (strcmp(emotion, "focused")   == 0) return EMOTION_FOCUSED;
    if (strcmp(emotion, "proud")     == 0) return EMOTION_PROUD;
    if (strcmp(emotion, "amused")    == 0) return EMOTION_AMUSED;
    return EMOTION_NEUTRAL;
}

/*
 * Poll for an ACK byte from the FPGA.
 * The FPGA holds MISO low until the DSP pipeline is loaded and ready,
 * then sends 0xAC.  We read single bytes until we see it or time out.
 */
static esp_err_t wait_for_ack(void)
{
    uint8_t dummy_tx = 0x00;
    uint8_t rx_byte  = 0x00;

    spi_transaction_t t = {
        .length    = 8,
        .tx_buffer = &dummy_tx,
        .rx_buffer = &rx_byte,
    };

    TickType_t deadline = xTaskGetTickCount() +
                          pdMS_TO_TICKS(TTS_ACK_TIMEOUT_MS);

    while (xTaskGetTickCount() < deadline) {
        esp_err_t err = spi_device_transmit(s_spi, &t);
        if (err != ESP_OK) return err;
        if (rx_byte == TTS_ACK) return ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(5));
    }

    ESP_LOGE(TAG, "Timeout waiting for FPGA ACK (0xAC)");
    return ESP_ERR_TIMEOUT;
}

/* ── Public API ───────────────────────────────────────────── */

esp_err_t tts_init(void)
{
#ifdef CONFIG_MONIKA_TTS_MOCK
    ESP_LOGW(TAG, "TTS mock mode enabled (CONFIG_MONIKA_TTS_MOCK)");
    s_mock_mode = true;
    s_ready     = true;
    return ESP_OK;
#endif

    ESP_LOGI(TAG, "Initializing TTS SPI → Lattice ECP5 FPGA");

    /*
     * The FPGA SPI bus (SPI2_HOST / FPGA_SPI_HOST) is initialised by
     * fpga_spi_init() before this function is called.  We register the
     * TTS DSP pipeline as a second device on the same bus, using its own
     * CS line (shared physical CS for TTS commands vs bitstream load).
     */
    spi_device_interface_config_t dev_cfg = {
        .command_bits     = 0,
        .address_bits     = 0,
        .clock_speed_hz   = TTS_SPI_CLOCK_HZ,
        .mode             = 0,
        .spics_io_num     = FPGA_SPI_CS,
        .queue_size       = 4,
        .flags            = 0,
    };

    esp_err_t err = spi_bus_add_device(FPGA_SPI_HOST, &dev_cfg, &s_spi);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "SPI device add failed: %s — falling back to mock",
                 esp_err_to_name(err));
        s_mock_mode = true;
        s_ready     = true;
        return ESP_OK;   /* non-fatal: mock keeps the pipeline running */
    }

    /*
     * Verify the FPGA TTS DSP pipeline is loaded and responding.
     * Send a no-op status byte (0x00) and expect ACK (0xAC).
     * If the FPGA bitstream isn't loaded yet this will time out.
     */
    uint8_t status_tx = 0x00;
    uint8_t status_rx = 0x00;
    spi_transaction_t probe = {
        .length    = 8,
        .tx_buffer = &status_tx,
        .rx_buffer = &status_rx,
    };

    err = spi_device_transmit(s_spi, &probe);
    if (err != ESP_OK || status_rx != TTS_ACK) {
        ESP_LOGW(TAG, "FPGA TTS DSP not ready (rx=0x%02X) — mock mode",
                 status_rx);
        spi_bus_remove_device(s_spi);
        s_spi       = NULL;
        s_mock_mode = true;
        s_ready     = true;
        return ESP_OK;
    }

    ESP_LOGI(TAG, "FPGA TTS DSP pipeline ready");
    s_mock_mode = false;
    s_ready     = true;
    return ESP_OK;
}

esp_err_t tts_speak(const char *text, const char *emotion)
{
    if (!s_ready)              return ESP_ERR_INVALID_STATE;
    if (!text || text[0] == '\0') return ESP_OK;

    size_t text_len = strlen(text);
    if (text_len > TTS_MAX_TEXT) {
        ESP_LOGW(TAG, "Text truncated to %d bytes", TTS_MAX_TEXT);
        text_len = TTS_MAX_TEXT;
    }

    /* ── Mock path ── */
    if (s_mock_mode) {
        ESP_LOGI(TAG, "[TTS MOCK] Speaking: %s (emotion: %s)",
                 text, emotion ? emotion : "neutral");
        return ESP_OK;
    }

    /* ── Real SPI path ── */

    /*
     * Frame layout (big-endian length field):
     *   Byte 0:   CMD   (0x01 = SPEAK)
     *   Byte 1:   EMOTION byte
     *   Byte 2:   LEN high byte
     *   Byte 3:   LEN low byte
     *   Bytes 4…: TEXT (not null-terminated)
     */
    size_t frame_len = 4 + text_len;
    uint8_t *frame = malloc(frame_len);
    if (!frame) {
        ESP_LOGE(TAG, "Out of memory building SPI frame");
        return ESP_ERR_NO_MEM;
    }

    frame[0] = TTS_CMD_SPEAK;
    frame[1] = (uint8_t)emotion_to_byte(emotion);
    frame[2] = (uint8_t)((text_len >> 8) & 0xFF);
    frame[3] = (uint8_t)(text_len & 0xFF);
    memcpy(&frame[4], text, text_len);

    spi_transaction_t tx = {
        .length    = frame_len * 8,
        .tx_buffer = frame,
        .rx_buffer = NULL,
    };

    esp_err_t err = spi_device_transmit(s_spi, &tx);
    free(frame);

    if (err != ESP_OK) {
        ESP_LOGE(TAG, "SPI TX failed: %s", esp_err_to_name(err));
        return err;
    }

    /* Wait for FPGA to acknowledge it received the frame */
    err = wait_for_ack();
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "speak(%s): no ACK from FPGA", emotion);
        return err;
    }

    ESP_LOGD(TAG, "Speak dispatched to FPGA [%s]: %.*s",
             emotion ? emotion : "neutral", (int)text_len, text);
    return ESP_OK;
}

bool tts_is_ready(void)
{
    return s_ready;
}
