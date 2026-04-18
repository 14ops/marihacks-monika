/*
 * Just Monika — Storage Driver (ESP32-P4)
 *
 * Manages the SDMMC/SDIO peripheral for eMMC or MicroSD card access.
 * Mounts a FAT filesystem at /sdcard using esp_vfs_fat_sdmmc_mount().
 * Exposes a model-read helper for loading TFLite/GGUF models into RAM.
 *
 * When CONFIG_MONIKA_STORAGE_MOCK is set (default y) the driver skips
 * real SDMMC initialisation.  All reads return dummy data so that
 * firmware builds and tests pass without a physical card present.
 */

#include "storage.h"

#include <stdio.h>
#include <string.h>
#include "esp_log.h"
#include "esp_vfs_fat.h"
#include "driver/sdmmc_host.h"
#include "driver/sdspi_host.h"
#include "sdmmc_cmd.h"

#include "../../main/hardware.h"

static const char *TAG = "storage";

/* ── Config fallbacks ─────────────────────────────────────*/

#ifndef CONFIG_MONIKA_MODEL_PATH
#define CONFIG_MONIKA_MODEL_PATH  "/sdcard/models/whisper.tflite"
#endif

/* Mount point for the FAT filesystem */
#define SDCARD_MOUNT_POINT  "/sdcard"

/* ── State ────────────────────────────────────────────────*/

static bool            mounted = false;
static sdmmc_card_t   *s_card  = NULL;

/* ── Public API ───────────────────────────────────────────*/

esp_err_t storage_sdio_init(void)
{
    if (mounted) {
        return ESP_OK;
    }

#ifdef CONFIG_MONIKA_STORAGE_MOCK
    ESP_LOGW(TAG, "Mock mode — SDMMC init skipped");
    mounted = true;
    return ESP_OK;
#endif

    ESP_LOGI(TAG, "Initializing SDIO for eMMC/MicroSD storage...");

    /* Configure the SDMMC host for 4-bit SDIO at default speed (20 MHz).
     * The ESP32-P4 SDMMC peripheral is slot 0. */
    sdmmc_host_t host = SDMMC_HOST_DEFAULT();
    host.max_freq_khz = SDMMC_FREQ_DEFAULT;  /* 20 000 kHz */

    /* Slot configuration — 4-bit bus, no internal pull-ups (board has them). */
    sdmmc_slot_config_t slot_cfg = SDMMC_SLOT_CONFIG_DEFAULT();
    slot_cfg.width   = 4;
    slot_cfg.cmd     = SDIO_CMD;
    slot_cfg.clk     = SDIO_CLK;
    slot_cfg.d0      = SDIO_D0;
    slot_cfg.d1      = SDIO_D1;
    slot_cfg.d2      = SDIO_D2;
    slot_cfg.d3      = SDIO_D3;
    slot_cfg.flags  |= SDMMC_SLOT_FLAG_INTERNAL_PULLUP;

    /* FAT mount options.  allow_format=false: never reformat on mount fail. */
    esp_vfs_fat_sdmmc_mount_config_t mount_cfg = {
        .format_if_mount_failed   = false,
        .max_files                = 8,
        .allocation_unit_size     = 16 * 1024,
    };

    esp_err_t err = esp_vfs_fat_sdmmc_mount(SDCARD_MOUNT_POINT,
                                             &host, &slot_cfg,
                                             &mount_cfg, &s_card);
    if (err == ESP_ERR_NOT_FOUND) {
        /* No card inserted or eMMC not responding — not a fatal condition.
         * The firmware will continue without model storage. */
        ESP_LOGW(TAG, "No SD/eMMC card detected — storage unavailable");
        return ESP_OK;
    }
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "esp_vfs_fat_sdmmc_mount failed: %s",
                 esp_err_to_name(err));
        return err;
    }

    mounted = true;
    ESP_LOGI(TAG, "Mounted %s — %s %.1f GiB",
             SDCARD_MOUNT_POINT,
             (s_card->is_mmc ? "eMMC" : "SD"),
             (double)((uint64_t)s_card->csd.capacity * s_card->csd.sector_size)
                 / (1024.0 * 1024.0 * 1024.0));
    return ESP_OK;
}

esp_err_t storage_read_model(void *buffer, size_t len)
{
    if (!buffer || len == 0) {
        return ESP_ERR_INVALID_ARG;
    }

#ifdef CONFIG_MONIKA_STORAGE_MOCK
    /* Fill with 0xFF so callers can detect mock data if needed. */
    memset(buffer, 0xFF, len);
    ESP_LOGW(TAG, "Mock read: %zu bytes of 0xFF returned for '%s'",
             len, CONFIG_MONIKA_MODEL_PATH);
    return ESP_OK;
#endif

    if (!mounted) {
        ESP_LOGE(TAG, "storage_read_model called before storage_sdio_init");
        return ESP_ERR_INVALID_STATE;
    }

    FILE *f = fopen(CONFIG_MONIKA_MODEL_PATH, "rb");
    if (!f) {
        ESP_LOGW(TAG, "Model file not found: %s", CONFIG_MONIKA_MODEL_PATH);
        return ESP_ERR_NOT_FOUND;
    }

    size_t n = fread(buffer, 1, len, f);
    fclose(f);

    if (n == 0) {
        ESP_LOGE(TAG, "fread returned 0 bytes from '%s'",
                 CONFIG_MONIKA_MODEL_PATH);
        return ESP_FAIL;
    }

    ESP_LOGI(TAG, "Read %zu/%zu bytes from '%s'",
             n, len, CONFIG_MONIKA_MODEL_PATH);

    /* Partial reads are allowed — caller knows the model size. */
    return ESP_OK;
}
