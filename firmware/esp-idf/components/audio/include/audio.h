/*
 * Just Monika — Audio I/O (ESP32-P4)
 * I2S microphone (INMP441) and speaker (MAX98357A).
 * Port of audio_io.py: VAD, PCM capture, WAV playback.
 */

#pragma once

#include "esp_err.h"
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Audio configuration (matching Python constants) */
#define AUDIO_MIC_SAMPLE_RATE       16000
#define AUDIO_MIC_CHANNELS          1
#define AUDIO_MIC_BITS              16
#define AUDIO_SPK_SAMPLE_RATE       22050
#define AUDIO_SPK_CHANNELS          1
#define AUDIO_SPK_BITS              16

/* VAD thresholds */
#define AUDIO_VAD_ENERGY_THRESHOLD  500
#define AUDIO_VAD_SILENCE_SEC       1.5f
#define AUDIO_VAD_MIN_SPEECH_SEC    0.5f
#define AUDIO_VAD_MAX_SPEECH_SEC    30.0f

/* Captured audio buffer */
typedef struct {
    int16_t *data;      /* PCM 16-bit mono samples */
    size_t   len;       /* Number of samples */
    int      sample_rate;
} audio_capture_t;

/* Initialize I2S for both mic and speaker */
esp_err_t audio_init(void);

/* Listen for speech with VAD. Blocks until speech ends or timeout.
 * Caller must call audio_capture_free() when done. */
esp_err_t audio_listen(audio_capture_t *capture);

/* Free captured audio buffer */
void audio_capture_free(audio_capture_t *capture);

/* Play PCM audio through speaker. Blocks until done. */
esp_err_t audio_play(const int16_t *data, size_t num_samples, int sample_rate);

/* Play WAV data (auto-detects header) */
esp_err_t audio_play_wav(const uint8_t *wav_data, size_t wav_len);

/* Stop current playback */
esp_err_t audio_stop(void);

/* Check if speaker is currently playing */
bool audio_is_playing(void);

#ifdef __cplusplus
}
#endif
