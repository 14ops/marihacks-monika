/*
 * Just Monika — FPGA Driver (ESP32-P4 → Lattice ECP5-25F)
 *
 * Responsibilities:
 *  1. fpga_spi_init()        — bring up SPI2 bus (master, DMA)
 *  2. fpga_load_bitstream()  — configure ECP5 via SPI slave programming
 *  3. fpga_exchange_data()   — generic SPI read/write (used by TTS, audio DSP)
 *
 * ECP5 SPI slave programming sequence (from Lattice TN1283):
 *   1. Assert PROGRAMN (active-low) to reset the FPGA config logic.
 *   2. Release PROGRAMN; wait for INITN to go high (config cleared).
 *   3. Assert SPI CS.
 *   4. Clock bitstream bytes MSB-first in 4 KB chunks at ≤25 MHz.
 *   5. Deassert CS; poll DONE pin until high (config accepted).
 *
 * Mock mode (CONFIG_MONIKA_FPGA_MOCK=y):
 *   All functions return ESP_OK immediately; no SPI activity.
 *   Default-enabled so the firmware boots without physical hardware.
 */

#include "fpga.h"

#include <string.h>
#include <stdlib.h>
#include "esp_log.h"
#include "driver/spi_master.h"
#include "driver/gpio.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "../../main/hardware.h"

static const char *TAG = "fpga";

/* ── Config / pin fallbacks ───────────────────────────────── */

/*
 * FPGA control pins (not in hardware.h yet — define here so the
 * driver compiles while hardware is still being finalised).
 * Override by adding #define FPGA_PROGRAMN / FPGA_INITN / FPGA_DONE
 * to hardware.h when the physical pin assignment is confirmed.
 */
#ifndef FPGA_PROGRAMN
#define FPGA_PROGRAMN  GPIO_NUM_NC   /* tie to NC = skip PROGRAMN toggle */
#endif
#ifndef FPGA_INITN
#define FPGA_INITN     GPIO_NUM_NC
#endif
#ifndef FPGA_DONE
#define FPGA_DONE      GPIO_NUM_NC
#endif

#define FPGA_CHUNK_SIZE       (32u * 1024u) /* 32 KB per SPI transaction */
#define FPGA_SPI_MAX_XFER     65536u        /* DMA max_transfer_sz       */
#define FPGA_DONE_TIMEOUT_MS  2000u         /* wait up to 2 s for DONE   */
#define FPGA_INITN_TIMEOUT_MS 500u
#define FPGA_SPI_CLOCK_HZ     (10 * 1000 * 1000)  /* 10 MHz (ECP5 ≤ 25 MHz)    */

/* ── State ────────────────────────────────────────────────── */

static spi_device_handle_t s_fpga_spi = NULL;
static bool s_initialized = false;

/* ── Private helpers ──────────────────────────────────────── */

/* Toggle PROGRAMN to reset the ECP5 config FSM.
 * If the pin is not wired (GPIO_NUM_NC == -1), skip silently. */
static void fpga_assert_programn(bool assert_low)
{
    if ((int)FPGA_PROGRAMN < 0) return;
    gpio_set_level(FPGA_PROGRAMN, assert_low ? 0 : 1);
}

/* Wait until a GPIO reaches the expected level, or timeout.
 * Returns ESP_OK on success, ESP_ERR_TIMEOUT otherwise. */
static esp_err_t wait_gpio_level(gpio_num_t pin, int expected, uint32_t timeout_ms)
{
    if ((int)pin < 0) {
        /* Pin not wired — assume the condition is met */
        vTaskDelay(pdMS_TO_TICKS(10));
        return ESP_OK;
    }

    TickType_t deadline = xTaskGetTickCount() + pdMS_TO_TICKS(timeout_ms);
    while (xTaskGetTickCount() < deadline) {
        if (gpio_get_level(pin) == expected) return ESP_OK;
        vTaskDelay(pdMS_TO_TICKS(5));
    }
    return ESP_ERR_TIMEOUT;
}

/* ── Public API ───────────────────────────────────────────── */

esp_err_t fpga_spi_init(void)
{
#ifdef CONFIG_MONIKA_FPGA_MOCK
    ESP_LOGW(TAG, "FPGA mock mode enabled (CONFIG_MONIKA_FPGA_MOCK)");
    s_initialized = true;
    return ESP_OK;
#endif

    if (s_initialized) {
        ESP_LOGD(TAG, "SPI2 already initialized");
        return ESP_OK;
    }

    ESP_LOGI(TAG, "Initializing SPI2 for Lattice ECP5-25F FPGA");

    /* Configure optional control GPIO pins */
    gpio_config_t ctrl_io = {
        .pin_bit_mask = 0,
        .mode         = GPIO_MODE_OUTPUT,
        .pull_up_en   = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type    = GPIO_INTR_DISABLE,
    };

    if ((int)FPGA_PROGRAMN >= 0) {
        ctrl_io.pin_bit_mask |= (1ULL << FPGA_PROGRAMN);
    }
    if ((int)ctrl_io.pin_bit_mask) {
        gpio_config(&ctrl_io);
        gpio_set_level(FPGA_PROGRAMN, 1);   /* deasserted (active-low) */
    }

    if ((int)FPGA_INITN >= 0) {
        gpio_config_t input_io = {
            .pin_bit_mask = (1ULL << FPGA_INITN),
            .mode         = GPIO_MODE_INPUT,
            .pull_up_en   = GPIO_PULLUP_ENABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type    = GPIO_INTR_DISABLE,
        };
        gpio_config(&input_io);
    }

    if ((int)FPGA_DONE >= 0) {
        gpio_config_t done_io = {
            .pin_bit_mask = (1ULL << FPGA_DONE),
            .mode         = GPIO_MODE_INPUT,
            .pull_up_en   = GPIO_PULLUP_DISABLE,
            .pull_down_en = GPIO_PULLDOWN_DISABLE,
            .intr_type    = GPIO_INTR_DISABLE,
        };
        gpio_config(&done_io);
    }

    /* Bring up SPI2 bus */
    spi_bus_config_t bus_cfg = {
        .miso_io_num     = FPGA_SPI_MISO,
        .mosi_io_num     = FPGA_SPI_MOSI,
        .sclk_io_num     = FPGA_SPI_SCLK,
        .quadwp_io_num   = -1,
        .quadhd_io_num   = -1,
        .max_transfer_sz = FPGA_SPI_MAX_XFER,
    };

    esp_err_t err = spi_bus_initialize(FPGA_SPI_HOST, &bus_cfg, SPI_DMA_CH_AUTO);
    if (err == ESP_ERR_INVALID_STATE) {
        /* Bus already initialized by another caller — not an error */
        ESP_LOGD(TAG, "SPI bus already initialized, sharing");
    } else if (err != ESP_OK) {
        ESP_LOGE(TAG, "SPI bus init failed: %s", esp_err_to_name(err));
        return err;
    }

    /* Register the FPGA as a SPI slave device */
    spi_device_interface_config_t dev_cfg = {
        .command_bits   = 0,
        .address_bits   = 0,
        .clock_speed_hz = FPGA_SPI_CLOCK_HZ,
        .mode           = 0,          /* CPOL=0, CPHA=0 */
        .spics_io_num   = FPGA_SPI_CS,
        .queue_size     = 7,
    };

    err = spi_bus_add_device(FPGA_SPI_HOST, &dev_cfg, &s_fpga_spi);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "SPI device add failed: %s", esp_err_to_name(err));
        spi_bus_free(FPGA_SPI_HOST);
        return err;
    }

    s_initialized = true;
    ESP_LOGI(TAG, "SPI2 ready: MOSI=%d MISO=%d SCLK=%d CS=%d @ %d MHz",
             FPGA_SPI_MOSI, FPGA_SPI_MISO, FPGA_SPI_SCLK, FPGA_SPI_CS,
             FPGA_SPI_CLOCK_HZ / 1000000);
    return ESP_OK;
}

esp_err_t fpga_load_bitstream(const uint8_t *bitstream, size_t length)
{
    if (!bitstream || length == 0) return ESP_ERR_INVALID_ARG;

#ifdef CONFIG_MONIKA_FPGA_MOCK
    ESP_LOGI(TAG, "[FPGA MOCK] load_bitstream: %zu bytes (skipped)", length);
    return ESP_OK;
#endif

    if (!s_initialized) {
        ESP_LOGE(TAG, "fpga_spi_init() must be called first");
        return ESP_ERR_INVALID_STATE;
    }

    ESP_LOGI(TAG, "Loading ECP5 bitstream: %zu bytes", length);

    /* Step 1: Assert PROGRAMN to enter configuration mode */
    fpga_assert_programn(true);
    vTaskDelay(pdMS_TO_TICKS(1));      /* ≥ 50 ns required by TN1283  */
    fpga_assert_programn(false);

    /* Step 2: Wait for INITN to go high (config SRAM cleared) */
    esp_err_t err = wait_gpio_level(FPGA_INITN, 1, FPGA_INITN_TIMEOUT_MS);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "INITN did not go high after PROGRAMN release");
        return err;
    }

    /* Step 3 + 4: Clock bitstream over SPI in 4 KB chunks.
     * CS is managed by the SPI driver (spics_io_num), which asserts it
     * for each transaction.  The ECP5 treats continuous CS assertion as
     * a single config frame, so we use spi_device_acquire_bus() to keep
     * the bus locked (and CS asserted) across chunks. */
    err = spi_device_acquire_bus(s_fpga_spi, portMAX_DELAY);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Bus acquire failed: %s", esp_err_to_name(err));
        return err;
    }

    const uint8_t *ptr   = bitstream;
    size_t         remain = length;
    size_t         chunk_idx = 0;

    while (remain > 0) {
        size_t chunk = (remain > FPGA_CHUNK_SIZE) ? FPGA_CHUNK_SIZE : remain;

        err = fpga_exchange_data(ptr, NULL, chunk);
        if (err != ESP_OK) {
            ESP_LOGE(TAG, "Bitstream TX failed at chunk %zu: %s",
                     chunk_idx, esp_err_to_name(err));
            spi_device_release_bus(s_fpga_spi);
            return err;
        }

        ptr       += chunk;
        remain    -= chunk;
        chunk_idx++;
    }

    spi_device_release_bus(s_fpga_spi);

    /* Step 5: Poll DONE pin — goes high when ECP5 has accepted config */
    err = wait_gpio_level(FPGA_DONE, 1, FPGA_DONE_TIMEOUT_MS);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "DONE pin did not go high — bitstream rejected or "
                      "DONE pin not connected (GPIO_NUM_NC)");
        /* Non-fatal when DONE pin is not wired — wait_gpio_level returns
         * ESP_OK for NC pins, so this branch only fires on real timeout. */
        return err;
    }

    ESP_LOGI(TAG, "Bitstream loaded OK (%zu bytes, %zu chunks)",
             length, chunk_idx);
    return ESP_OK;
}

esp_err_t fpga_exchange_data(const uint8_t *tx_data, uint8_t *rx_data, size_t length)
{
    if (length == 0) return ESP_OK;
    if (!tx_data && !rx_data) return ESP_ERR_INVALID_ARG;

#ifdef CONFIG_MONIKA_FPGA_MOCK
    if (rx_data) memset(rx_data, 0, length);
    return ESP_OK;
#endif

    if (!s_initialized || !s_fpga_spi) {
        ESP_LOGE(TAG, "FPGA SPI not initialized");
        return ESP_ERR_INVALID_STATE;
    }

    spi_transaction_t t = {
        .length    = length * 8,
        .tx_buffer = tx_data,
        .rx_buffer = rx_data,
    };

    return spi_device_transmit(s_fpga_spi, &t);
}
