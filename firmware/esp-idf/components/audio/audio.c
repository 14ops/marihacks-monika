/*
 * Just Monika — Audio I/O (ESP32-P4)
 *
 * Port of audio_io.py:
 * - I2S mic input (INMP441) with voice activity detection
 * - I2S speaker output (MAX98357A)
 * - RMS energy-based VAD with silence detection
 * - WAV header parsing for playback
 *
 * Uses ESP-IDF I2S driver (new API) for both capture and playback.
 */

#include "audio.h"

#include <math.h>
#include <string.h>
#include <stdlib.h>
#include "esp_log.h"
#include "driver/i2s_std.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "audio";

/* ── Config ───────────────────────────────────────────── */

#ifndef CONFIG_MONIKA_I2S_MIC_WS
#define CONFIG_MONIKA_I2S_MIC_WS  10
#endif
#ifndef CONFIG_MONIKA_I2S_MIC_SD
#define CONFIG_MONIKA_I2S_MIC_SD  11
#endif
#ifndef CONFIG_MONIKA_I2S_MIC_SCK
#define CONFIG_MONIKA_I2S_MIC_SCK 12
#endif
#ifndef CONFIG_MONIKA_I2S_SPK_WS
#define CONFIG_MONIKA_I2S_SPK_WS  13
#endif
#ifndef CONFIG_MONIKA_I2S_SPK_SD
#define CONFIG_MONIKA_I2S_SPK_SD  14
#endif
#ifndef CONFIG_MONIKA_I2S_SPK_SCK
#define CONFIG_MONIKA_I2S_SPK_SCK 15
#endif

#define CHUNK_SAMPLES   1024
#define CHUNK_BYTES     (CHUNK_SAMPLES * sizeof(int16_t))

/* ── State ────────────────────────────────────────────── */

static i2s_chan_handle_t mic_handle = NULL;
static i2s_chan_handle_t spk_handle = NULL;
static volatile bool playing = false;
static bool initialized = false;

/* ── VAD Helper ───────────────────────────────────────── */

static float calculate_rms(const int16_t *samples, size_t count)
{
    if (count == 0) return 0.0f;

    double sum_sq = 0.0;
    for (size_t i = 0; i < count; i++) {
        double s = (double)samples[i];
        sum_sq += s * s;
    }
    return (float)sqrt(sum_sq / count);
}

/* ── Public API ───────────────────────────────────────── */

esp_err_t audio_init(void)
{
    esp_err_t ret;

    /* ── Microphone (I2S RX) ── */
    i2s_chan_config_t mic_chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    ret = i2s_new_channel(&mic_chan_cfg, NULL, &mic_handle);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Mic channel create failed: %s", esp_err_to_name(ret));
        return ret;
    }

    i2s_std_config_t mic_std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(AUDIO_MIC_SAMPLE_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = CONFIG_MONIKA_I2S_MIC_SCK,
            .ws = CONFIG_MONIKA_I2S_MIC_WS,
            .dout = I2S_GPIO_UNUSED,
            .din = CONFIG_MONIKA_I2S_MIC_SD,
            .invert_flags = { .mclk_inv = false, .bclk_inv = false, .ws_inv = false },
        },
    };
    ret = i2s_channel_init_std_mode(mic_handle, &mic_std_cfg);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Mic I2S init failed: %s", esp_err_to_name(ret));
        return ret;
    }
    i2s_channel_enable(mic_handle);

    /* ── Speaker (I2S TX) ── */
    i2s_chan_config_t spk_chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_1, I2S_ROLE_MASTER);
    ret = i2s_new_channel(&spk_chan_cfg, &spk_handle, NULL);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Speaker channel create failed: %s", esp_err_to_name(ret));
        return ret;
    }

    i2s_std_config_t spk_std_cfg = {
        .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(AUDIO_SPK_SAMPLE_RATE),
        .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
        .gpio_cfg = {
            .mclk = I2S_GPIO_UNUSED,
            .bclk = CONFIG_MONIKA_I2S_SPK_SCK,
            .ws = CONFIG_MONIKA_I2S_SPK_WS,
            .dout = CONFIG_MONIKA_I2S_SPK_SD,
            .din = I2S_GPIO_UNUSED,
            .invert_flags = { .mclk_inv = false, .bclk_inv = false, .ws_inv = false },
        },
    };
    ret = i2s_channel_init_std_mode(spk_handle, &spk_std_cfg);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Speaker I2S init failed: %s", esp_err_to_name(ret));
        return ret;
    }
    i2s_channel_enable(spk_handle);

    initialized = true;
    ESP_LOGI(TAG, "I2S audio initialized (mic: %dHz, spk: %dHz)",
             AUDIO_MIC_SAMPLE_RATE, AUDIO_SPK_SAMPLE_RATE);
    return ESP_OK;
}

esp_err_t audio_listen(audio_capture_t *capture)
{
    if (!mic_handle) return ESP_ERR_INVALID_STATE;

    memset(capture, 0, sizeof(*capture));

    /* Allocate max buffer (30s at 16kHz) */
    size_t max_samples = AUDIO_MIC_SAMPLE_RATE * (int)AUDIO_VAD_MAX_SPEECH_SEC;
    int16_t *buffer = (int16_t *)malloc(max_samples * sizeof(int16_t));
    if (!buffer) return ESP_ERR_NO_MEM;

    int16_t chunk[CHUNK_SAMPLES];
    size_t bytes_read;
    size_t total_samples = 0;
    bool speech_started = false;
    int silence_chunks = 0;
    int max_silence_chunks = (int)(AUDIO_VAD_SILENCE_SEC * AUDIO_MIC_SAMPLE_RATE / CHUNK_SAMPLES);
    int min_speech_chunks = (int)(AUDIO_VAD_MIN_SPEECH_SEC * AUDIO_MIC_SAMPLE_RATE / CHUNK_SAMPLES);
    int max_total_chunks = (int)(AUDIO_VAD_MAX_SPEECH_SEC * AUDIO_MIC_SAMPLE_RATE / CHUNK_SAMPLES);
    int chunk_count = 0;

    for (int i = 0; i < max_total_chunks; i++) {
        esp_err_t ret = i2s_channel_read(mic_handle, chunk, CHUNK_BYTES, &bytes_read, 1000);
        if (ret != ESP_OK || bytes_read == 0) continue;

        size_t samples_read = bytes_read / sizeof(int16_t);
        float rms = calculate_rms(chunk, samples_read);

        if (rms > AUDIO_VAD_ENERGY_THRESHOLD) {
            if (!speech_started) {
                speech_started = true;
                ESP_LOGI(TAG, "Speech detected (RMS: %.0f)", rms);
            }
            silence_chunks = 0;
            memcpy(buffer + total_samples, chunk, samples_read * sizeof(int16_t));
            total_samples += samples_read;
            chunk_count++;
        } else if (speech_started) {
            silence_chunks++;
            memcpy(buffer + total_samples, chunk, samples_read * sizeof(int16_t));
            total_samples += samples_read;
            chunk_count++;

            if (silence_chunks >= max_silence_chunks) {
                ESP_LOGI(TAG, "End of speech");
                break;
            }
        }
    }

    if (chunk_count < min_speech_chunks) {
        free(buffer);
        return ESP_OK;  /* No valid speech, capture remains zeroed */
    }

    /* Shrink buffer to actual size */
    capture->data = (int16_t *)realloc(buffer, total_samples * sizeof(int16_t));
    if (!capture->data) capture->data = buffer;
    capture->len = total_samples;
    capture->sample_rate = AUDIO_MIC_SAMPLE_RATE;

    return ESP_OK;
}

void audio_capture_free(audio_capture_t *capture)
{
    if (capture->data) {
        free(capture->data);
        capture->data = NULL;
    }
    capture->len = 0;
}

esp_err_t audio_play(const int16_t *data, size_t num_samples, int sample_rate)
{
    if (!spk_handle) return ESP_ERR_INVALID_STATE;

    /* TODO: Resample if sample_rate != AUDIO_SPK_SAMPLE_RATE */

    playing = true;
    size_t offset = 0;
    size_t bytes_written;

    while (offset < num_samples && playing) {
        size_t chunk = num_samples - offset;
        if (chunk > CHUNK_SAMPLES) chunk = CHUNK_SAMPLES;

        esp_err_t ret = i2s_channel_write(spk_handle, data + offset,
                                           chunk * sizeof(int16_t), &bytes_written, 1000);
        if (ret != ESP_OK) break;
        offset += chunk;
    }

    playing = false;
    return ESP_OK;
}

esp_err_t audio_play_wav(const uint8_t *wav_data, size_t wav_len)
{
    if (wav_len < 44) return ESP_ERR_INVALID_ARG;

    /* Parse WAV header */
    if (memcmp(wav_data, "RIFF", 4) != 0) {
        /* Raw PCM, play directly */
        return audio_play((const int16_t *)wav_data, wav_len / 2, AUDIO_SPK_SAMPLE_RATE);
    }

    /* Extract sample rate from header (bytes 24-27) */
    int sample_rate = *(const int32_t *)(wav_data + 24);

    /* PCM data starts after header (usually byte 44) */
    const int16_t *pcm = (const int16_t *)(wav_data + 44);
    size_t pcm_samples = (wav_len - 44) / sizeof(int16_t);

    return audio_play(pcm, pcm_samples, sample_rate);
}

esp_err_t audio_stop(void)
{
    playing = false;
    return ESP_OK;
}

bool audio_is_playing(void)
{
    return playing;
}
