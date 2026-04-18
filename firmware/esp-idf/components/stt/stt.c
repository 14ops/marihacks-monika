/*
 * Just Monika — Speech-to-Text (ESP32-P4 → Coral Edge TPU)
 *
 * Two operating modes:
 *   Real mode  — USB OTG host skeleton ready for Coral Edge TPU.
 *                USB init is attempted first; if it fails the driver
 *                falls back to mock mode automatically.
 *   Mock mode  — Enabled at compile time via CONFIG_MONIKA_STT_MOCK=y
 *                (default) or at runtime when USB init fails.
 *                Returns a rotating set of realistic test phrases so
 *                the rest of the pipeline works end-to-end.
 *
 * Style follows audio.c: static TAG, ESP_LOGI/LOGW/LOGE, static state,
 * esp_err_t returns throughout.
 */

#include "stt.h"

#include <string.h>
#include <stdbool.h>
#include <stdint.h>
#include "esp_log.h"
#include "esp_err.h"

/* USB host header — guarded so the file compiles even when the USB host
 * component is absent from the build (e.g. unit-test host builds). */
#ifndef CONFIG_MONIKA_STT_MOCK
#include "usb/usb_host.h"
#endif

static const char *TAG = "stt";

/* ── State ────────────────────────────────────────────────────────────── */

static bool s_ready    = false;
static bool s_mock_mode = false;

/* ── Mock phrases ─────────────────────────────────────────────────────── */

/* Static array — no heap allocation.
 * Phrases mirror the Python reference (stt.py _mock_transcribe) adapted
 * for the ESP32 context: short, realistic, varied. */
static const char * const s_mock_phrases[] = {
    "hello monika",
    "how are you today",
    "tell me something interesting",
    "what time is it",
    "good morning",
};

#define MOCK_PHRASE_COUNT  (sizeof(s_mock_phrases) / sizeof(s_mock_phrases[0]))

static size_t s_mock_index = 0;

/* ── USB host helpers (real mode only) ───────────────────────────────── */

#ifndef CONFIG_MONIKA_STT_MOCK
static esp_err_t usb_host_init_coral(void)
{
    esp_err_t ret;

    /* Install the USB host library.
     * async_proc_req_cb is NULL because we use a dedicated daemon task
     * (to be implemented when hardware arrives). */
    const usb_host_config_t host_cfg = {
        .skip_phy_setup   = false,
        .intr_flags       = ESP_INTR_FLAG_LEVEL1,
    };

    ret = usb_host_install(&host_cfg);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "usb_host_install failed: %s", esp_err_to_name(ret));
        return ret;
    }

    /* TODO (Coral USB protocol — implement when hardware arrives):
     *
     * Step 1 — Device enumeration
     *   Register a USB host client with usb_host_client_register().
     *   In the client event callback, wait for USB_HOST_CLIENT_EVENT_NEW_DEV.
     *   Open the device with usb_host_device_open() and read its descriptor
     *   via usb_host_get_device_descriptor() to verify:
     *     idVendor  = 0x18D1  (Google)
     *     idProduct = 0x9302  (Coral USB Accelerator)
     *
     * Step 2 — Interface claim
     *   Retrieve the config descriptor with usb_host_get_active_config_descriptor().
     *   Identify the bulk-IN and bulk-OUT endpoints on interface 0.
     *   Claim the interface with usb_host_interface_claim().
     *
     * Step 3 — Model loading
     *   Allocate a USB transfer with usb_host_transfer_alloc().
     *   Send a vendor-specific SETUP packet (bmRequestType=0x40,
     *   bRequest=0x01) to signal model-load mode.
     *   Stream the TFLite flatbuffer (micro-whisper or wav2letter) in
     *   512-byte chunks via bulk-OUT transfers.
     *   Wait for the ready acknowledgement bulk-IN packet (1 byte, 0xAC).
     *
     * Step 4 — Inference loop (used by stt_transcribe)
     *   Audio header packet (8 bytes): [0xAB, 0x01, sample_rate_lo,
     *     sample_rate_hi, num_samples_lo, num_samples_hi, 0x00, 0x00]
     *   PCM payload: stream int16 samples in 512-sample bulk-OUT chunks.
     *   Poll bulk-IN for result packet: [length_byte, ...UTF-8 text...].
     *   Copy the text payload into the caller's transcript buffer.
     *
     * Step 5 — Error / disconnect handling
     *   On USB_HOST_CLIENT_EVENT_DEV_GONE, release the interface,
     *   close the device, and set s_mock_mode = true as a safe fallback.
     */

    ESP_LOGI(TAG, "USB host installed — Coral TPU enumeration pending");
    return ESP_OK;
}
#endif /* CONFIG_MONIKA_STT_MOCK */

/* ── Public API ───────────────────────────────────────────────────────── */

esp_err_t stt_init(void)
{
#ifdef CONFIG_MONIKA_STT_MOCK
    s_mock_mode = true;
    s_ready     = true;
    ESP_LOGI(TAG, "STT initialised in MOCK mode (CONFIG_MONIKA_STT_MOCK=y)");
    return ESP_OK;
#else
    esp_err_t ret = usb_host_init_coral();
    if (ret != ESP_OK) {
        ESP_LOGW(TAG, "USB host init failed (%s) — falling back to mock mode",
                 esp_err_to_name(ret));
        s_mock_mode = true;
    } else {
        s_mock_mode = false;
        ESP_LOGI(TAG, "STT initialised in USB HOST mode (Coral TPU)");
    }
    s_ready = true;
    return ESP_OK;  /* always succeed — mock is a valid operating state */
#endif
}

esp_err_t stt_transcribe(const int16_t *pcm_data, size_t num_samples,
                          char *transcript, size_t transcript_size)
{
    if (!s_ready) {
        ESP_LOGE(TAG, "stt_transcribe called before stt_init");
        return ESP_ERR_INVALID_STATE;
    }
    if (!transcript || transcript_size == 0) {
        ESP_LOGE(TAG, "Invalid transcript buffer");
        return ESP_ERR_INVALID_ARG;
    }

    /* Always null-terminate up front so the caller gets a valid C-string
     * even if we return an error below. */
    transcript[0] = '\0';

    if (s_mock_mode) {
        const char *phrase = s_mock_phrases[s_mock_index];
        s_mock_index = (s_mock_index + 1) % MOCK_PHRASE_COUNT;

        /* strlcpy semantics: always null-terminates, no overflow */
        size_t phrase_len = strlen(phrase);
        if (phrase_len >= transcript_size) {
            ESP_LOGW(TAG, "Transcript buffer too small (%zu), truncating", transcript_size);
            phrase_len = transcript_size - 1;
        }
        memcpy(transcript, phrase, phrase_len);
        transcript[phrase_len] = '\0';

        ESP_LOGI(TAG, "Mock transcript (%zu samples): \"%s\"", num_samples, transcript);
        return ESP_OK;
    }

#ifndef CONFIG_MONIKA_STT_MOCK
    /* TODO (real mode): execute Coral USB inference as described in
     * usb_host_init_coral() — Steps 4 & 5.
     * For now the skeleton returns empty, indicating no transcription. */
    ESP_LOGW(TAG, "Real USB mode: inference not yet implemented (%zu samples)",
             num_samples);
    (void)pcm_data;
    return ESP_OK;
#endif
}

bool stt_is_ready(void)
{
    return s_ready;
}
