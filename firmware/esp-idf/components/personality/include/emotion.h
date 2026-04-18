/*
 * Just Monika — Emotion Detection (ESP32-P4)
 *
 * Port of emotion.py's KeywordEmotionDetector.
 * ONNX model is too heavy for ESP32, so we use the weighted keyword system.
 * Still better than basic substring matching.
 */

#pragma once

#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Emotion detection result */
typedef struct {
    char emotion[32];
    float confidence;
} emotion_result_t;

/* Emotion detector state */
typedef struct {
    int _unused;  /* placeholder for future state */
} monika_emotion_t;

/* Initialize emotion detector */
void emotion_init(monika_emotion_t *e);

/* Detect Seth's emotion from his input text */
emotion_result_t emotion_detect_user(monika_emotion_t *e, const char *text);

/* Detect Monika's emotion from her response text */
emotion_result_t emotion_detect_monika(monika_emotion_t *e, const char *text);

#ifdef __cplusplus
}
#endif
