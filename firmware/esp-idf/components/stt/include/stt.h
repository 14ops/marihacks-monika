/*
 * Just Monika — Speech-to-Text (ESP32-P4 → Coral Edge TPU)
 *
 * v2 architecture: STT runs on the Coral Edge TPU via USB host.
 * ESP32-P4 sends raw PCM audio over USB, receives transcript text.
 * Model: micro-whisper or wav2letter TFLite on Coral.
 *
 * This is a stub interface. Full implementation requires:
 * - USB host driver for Coral
 * - TFLite model loading
 * - Audio chunking protocol
 */

#pragma once

#include "esp_err.h"
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Initialize STT subsystem (USB host for Coral TPU) */
esp_err_t stt_init(void);

/* Transcribe PCM audio to text.
 * pcm_data: 16-bit mono PCM samples
 * num_samples: number of samples
 * transcript: output text buffer
 * transcript_size: size of output buffer
 */
esp_err_t stt_transcribe(const int16_t *pcm_data, size_t num_samples,
                          char *transcript, size_t transcript_size);

/* Check if STT is ready */
bool stt_is_ready(void);

#ifdef __cplusplus
}
#endif
