/*
 * Just Monika — Personality Manager (ESP32-P4)
 *
 * Port of monika.py's MonikaPersonality.
 * Integrates emotion detection, memory, relationship tracking,
 * time-aware greetings, and idle commentary.
 */

#include "personality.h"

#include <string.h>
#include <stdio.h>
#include <time.h>
#include "esp_log.h"
#include "esp_timer.h"
#include "esp_random.h"
#include "llm_client.h"

static const char *TAG = "personality";

/* Emotion decay time in microseconds (30 seconds, from monika.py) */
#define EMOTION_DECAY_US  (30 * 1000000LL)

/* Valid emotions (from monika.py) */
static const char *valid_emotions[] = {
    "happy", "caring", "playful", "curious",
    "concerned", "focused", "proud", "amused", "neutral"
};
#define VALID_EMOTION_COUNT (sizeof(valid_emotions) / sizeof(valid_emotions[0]))

static bool is_valid_emotion(const char *e)
{
    for (int i = 0; i < VALID_EMOTION_COUNT; i++) {
        if (strcmp(valid_emotions[i], e) == 0) return true;
    }
    return false;
}

/* ── Time of Day (from monika.py) ─────────────────────── */

static const char *get_time_of_day(void)
{
    time_t now;
    time(&now);
    struct tm *tm = localtime(&now);
    int hour = tm->tm_hour;

    if (hour < 6)  return "early_morning";
    if (hour < 12) return "morning";
    if (hour < 17) return "afternoon";
    if (hour < 22) return "evening";
    return "late_night";
}

/* ── Build Context (from monika.py) ───────────────────── */

static int build_context(monika_personality_t *p, char *buf, size_t buf_size)
{
    time_t now;
    time(&now);
    struct tm *tm = localtime(&now);

    char time_str[64];
    strftime(time_str, sizeof(time_str), "%A, %B %d at %I:%M %p", tm);

    int len = snprintf(buf, buf_size, "[Time: %s] ", time_str);
    len += relationship_get_context(&p->relationship, buf + len, buf_size - len);

    return len;
}

/* ── Default System Prompt ────────────────────────────── */

static const char *DEFAULT_PROMPT =
    "Your name is Monika. You are Seth's dedicated AI companion, running "
    "locally on a custom device he built for you. You are warm, direct, "
    "concise, and emotionally intelligent. Keep responses to 1-3 sentences "
    "unless the topic requires depth. You call him Seth naturally.";

/* ── Public API ───────────────────────────────────────── */

esp_err_t personality_init(monika_personality_t *p)
{
    memset(p, 0, sizeof(*p));

    emotion_init(&p->emotion);
    relationship_init(&p->relationship);
    memory_init(&p->memory);

    strcpy(p->current_emotion, "neutral");
    p->emotion_timestamp = esp_timer_get_time();
    p->last_interaction = esp_timer_get_time();
    p->conversation_count = 0;

    strncpy(p->system_prompt, DEFAULT_PROMPT, sizeof(p->system_prompt) - 1);

    return ESP_OK;
}

esp_err_t personality_load_state(monika_personality_t *p)
{
    relationship_load(&p->relationship);
    memory_load(&p->memory);
    ESP_LOGI(TAG, "Restored: %d conversations, feeling %s",
             p->conversation_count, p->current_emotion);
    return ESP_OK;
}

esp_err_t personality_save_state(monika_personality_t *p)
{
    relationship_save(&p->relationship);
    memory_save(&p->memory);
    return ESP_OK;
}

esp_err_t personality_chat(monika_personality_t *p,
                            const char *user_input,
                            char *response, size_t response_size,
                            char *out_emotion, size_t emotion_size)
{
    int64_t start = esp_timer_get_time();
    p->last_interaction = start;
    p->conversation_count++;

    /* Detect user emotion */
    emotion_result_t user_emo = emotion_detect_user(&p->emotion, user_input);

    /* Build memory context */
    char memory_context[512] = {0};
    memory_recall(&p->memory, user_input, memory_context, sizeof(memory_context));

    /* Build enriched input with time/relationship context */
    char context[256];
    build_context(p, context, sizeof(context));

    char enriched[1280];
    snprintf(enriched, sizeof(enriched), "%s\n\nSeth says: %s", context, user_input);

    /* Send to Ollama */
    esp_err_t ret = llm_client_chat(p->system_prompt, enriched,
                                     memory_context, user_emo.emotion,
                                     response, response_size);
    if (ret != ESP_OK) return ret;

    /* Detect Monika's emotion from her response */
    emotion_result_t monika_emo = emotion_detect_monika(&p->emotion, response);
    if (!is_valid_emotion(monika_emo.emotion)) {
        strcpy(monika_emo.emotion, "neutral");
    }

    strncpy(p->current_emotion, monika_emo.emotion, sizeof(p->current_emotion) - 1);
    p->emotion_timestamp = esp_timer_get_time();

    if (out_emotion) {
        strncpy(out_emotion, monika_emo.emotion, emotion_size - 1);
    }

    /* Update relationship */
    float duration = (float)(esp_timer_get_time() - start) / 1000000.0f;
    relationship_on_conversation(&p->relationship, user_emo.emotion, duration);

    /* Remember this exchange */
    memory_remember_exchange(&p->memory, user_input, response);
    memory_extract_facts(&p->memory, user_input);

    return ESP_OK;
}

esp_err_t personality_get_greeting(monika_personality_t *p,
                                    char *greeting, size_t greeting_size,
                                    char *out_emotion, size_t emotion_size)
{
    const char *tod = get_time_of_day();

    /* Greeting prompts (from monika.py) */
    const char *prompt;
    if (strcmp(tod, "early_morning") == 0)
        prompt = "Seth just woke up very early. Give a caring, gentle greeting. One sentence.";
    else if (strcmp(tod, "morning") == 0)
        prompt = "Seth is starting his morning. Warm, energetic good morning. One sentence.";
    else if (strcmp(tod, "evening") == 0)
        prompt = "It's evening. Warm, winding-down greeting. One sentence.";
    else if (strcmp(tod, "late_night") == 0)
        prompt = "Seth is up late. Caring greeting, note it's late but don't lecture. One sentence.";
    else
        prompt = "It's afternoon. Casual, friendly check-in. One sentence.";

    char full_prompt[512];
    int len = snprintf(full_prompt, sizeof(full_prompt), "%s", prompt);

    const char *level = relationship_get_level(&p->relationship);
    if (strcmp(level, "close") == 0 || strcmp(level, "devoted") == 0 ||
        strcmp(level, "soulbound") == 0) {
        len += snprintf(full_prompt + len, sizeof(full_prompt) - len,
                         " You two are very close, let that warmth show.");
    }
    if (p->relationship.streak_days > 3) {
        snprintf(full_prompt + len, sizeof(full_prompt) - len,
                 " You've talked %d days in a row.", p->relationship.streak_days);
    }

    char memory_context[256] = {0};
    memory_recall(&p->memory, "greeting hello good morning",
                  memory_context, sizeof(memory_context));

    esp_err_t ret = llm_client_chat(p->system_prompt, full_prompt,
                                     memory_context, "neutral",
                                     greeting, greeting_size);

    strcpy(p->current_emotion, "happy");
    p->emotion_timestamp = esp_timer_get_time();

    if (out_emotion) strncpy(out_emotion, "happy", emotion_size - 1);

    return ret;
}

esp_err_t personality_generate_idle_comment(monika_personality_t *p,
                                             char *comment, size_t comment_size,
                                             char *out_emotion, size_t emotion_size)
{
    /* Random idle prompt (from monika.py) */
    const char *idle_prompts[] = {
        "Say something brief and thoughtful out of the blue. One sentence max.",
        "Share a quick, unprompted thought, warm, philosophical, or playfully you. One sentence.",
        "Brief comment about the time or mood. One sentence.",
    };
    int idx = esp_random() % 3;
    const char *prompt = idle_prompts[idx];

    /* Late night check */
    const char *tod = get_time_of_day();
    char full_prompt[256];
    if (strcmp(tod, "late_night") == 0 && (esp_random() % 2) == 0) {
        snprintf(full_prompt, sizeof(full_prompt),
                 "Seth has been up late. Gently suggest rest, caring, not preachy. One sentence.");
    } else {
        snprintf(full_prompt, sizeof(full_prompt), "[IDLE] %s", prompt);
    }

    esp_err_t ret = llm_client_chat(p->system_prompt, full_prompt,
                                     "", "neutral",
                                     comment, comment_size);
    if (ret != ESP_OK) return ret;

    emotion_result_t emo = emotion_detect_monika(&p->emotion, comment);
    if (!is_valid_emotion(emo.emotion)) strcpy(emo.emotion, "caring");

    strncpy(p->current_emotion, emo.emotion, sizeof(p->current_emotion) - 1);
    p->emotion_timestamp = esp_timer_get_time();

    if (out_emotion) strncpy(out_emotion, emo.emotion, emotion_size - 1);

    return ESP_OK;
}

const char *personality_detect_user_emotion(monika_personality_t *p, const char *text)
{
    emotion_result_t r = emotion_detect_user(&p->emotion, text);
    return r.emotion;  /* WARNING: returns pointer to static buffer in emotion_result_t */
}

const char *personality_get_current_emotion(monika_personality_t *p)
{
    int64_t elapsed = esp_timer_get_time() - p->emotion_timestamp;
    if (elapsed > EMOTION_DECAY_US && strcmp(p->current_emotion, "neutral") != 0) {
        strcpy(p->current_emotion, "neutral");
    }
    return p->current_emotion;
}

const char *personality_get_level(monika_personality_t *p)
{
    return relationship_get_level(&p->relationship);
}
