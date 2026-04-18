/*
 * Just Monika — Text-to-Speech (ESP32-P4 → ECP5 FPGA)
 *
 * v2 architecture: TTS runs on the Lattice ECP5-25F FPGA.
 * ESP32-P4 sends text + emotion over SPI, FPGA returns PCM audio.
 * Model: Kokoro/Edge TTS implemented in Verilog DSP pipeline.
 *
 * This is a stub interface. Full implementation requires:
 * - SPI master to FPGA communication protocol
 * - FPGA Verilog implementation of TTS DSP
 * - Audio buffer handoff
 */

#pragma once

#include "esp_err.h"
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Initialize TTS subsystem (SPI to FPGA) */
esp_err_t tts_init(void);

/* Synthesize text to speech and play through speaker.
 * Blocks until playback is complete.
 * text: what to say
 * emotion: affects prosody (speed, pitch)
 */
esp_err_t tts_speak(const char *text, const char *emotion);

/* Check if TTS is ready */
bool tts_is_ready(void);

#ifdef __cplusplus
}
#endif
