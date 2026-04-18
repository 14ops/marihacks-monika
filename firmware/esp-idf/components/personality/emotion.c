/*
 * Just Monika — Keyword Emotion Detection (ESP32-P4)
 *
 * Port of emotion.py's KeywordEmotionDetector.
 * Weighted phrase matching for user and Monika emotion classification.
 */

#include "emotion.h"

#include <string.h>
#include <ctype.h>

/* ── Pattern Entry ────────────────────────────────────── */

typedef struct {
    const char *phrase;
    float weight;
} emotion_pattern_t;

typedef struct {
    const char *emotion;
    const emotion_pattern_t *patterns;
    int count;
} emotion_category_t;

/* ── User Emotion Patterns (from emotion.py) ──────────── */

static const emotion_pattern_t pat_frustrated[] = {
    {"ugh", 2.0f}, {"so annoyed", 3.0f}, {"frustrated", 3.0f},
    {"this is stupid", 3.0f}, {"broken", 1.5f}, {"hate this", 3.0f},
    {"can't figure", 2.5f}, {"won't work", 2.5f}, {"sick of", 3.0f},
    {"fed up", 3.0f}, {"damn", 1.5f}, {"wtf", 2.0f}, {"ffs", 2.5f},
    {"waste of time", 3.0f}, {"nothing works", 3.0f},
};

static const emotion_pattern_t pat_excited[] = {
    {"awesome", 2.0f}, {"amazing", 2.0f}, {"let's go", 2.5f},
    {"finally", 1.5f}, {"yes!", 2.0f}, {"hell yeah", 3.0f},
    {"it works", 3.0f}, {"nailed it", 3.0f}, {"just shipped", 2.5f},
    {"check this out", 2.0f}, {"holy shit", 2.5f}, {"woohoo", 3.0f},
    {"lets gooo", 3.0f}, {"yooo", 2.0f},
};

static const emotion_pattern_t pat_sad[] = {
    {"sad", 2.0f}, {"depressed", 3.0f}, {"lonely", 3.0f},
    {"miss", 1.5f}, {"lost", 1.5f}, {"rough day", 3.0f},
    {"sucks", 1.5f}, {"hurts", 2.0f}, {"empty", 2.0f},
    {"exhausted", 2.0f}, {"drained", 2.5f}, {"don't care anymore", 3.0f},
    {"what's the point", 3.0f}, {"giving up", 3.0f},
};

static const emotion_pattern_t pat_anxious[] = {
    {"worried", 2.5f}, {"anxious", 3.0f}, {"nervous", 2.5f},
    {"stressed", 2.5f}, {"overwhelmed", 3.0f}, {"panic", 3.0f},
    {"deadline", 2.0f}, {"behind schedule", 2.5f}, {"running out of time", 3.0f},
    {"freaking out", 3.0f}, {"what if", 1.5f}, {"scared", 2.0f},
};

static const emotion_pattern_t pat_curious[] = {
    {"how does", 2.0f}, {"what is", 1.5f}, {"why does", 2.0f},
    {"wondering", 2.0f}, {"curious", 2.5f}, {"what about", 1.5f},
    {"explain", 1.5f}, {"tell me", 1.5f}, {"show me", 1.5f},
    {"how come", 2.0f}, {"what do you think", 2.0f},
};

static const emotion_pattern_t pat_happy[] = {
    {"happy", 2.0f}, {"great day", 2.5f}, {"feeling good", 2.5f},
    {"love it", 2.5f}, {"wonderful", 2.0f}, {"perfect", 2.0f},
    {"thank you", 1.5f}, {"appreciate", 2.0f}, {"good mood", 2.5f},
    {"best day", 3.0f}, {"so glad", 2.5f},
};

static const emotion_pattern_t pat_bored[] = {
    {"bored", 2.5f}, {"nothing to do", 3.0f}, {"meh", 2.0f},
    {"whatever", 1.5f}, {"boring", 2.5f}, {"same old", 2.0f},
    {"blah", 2.0f}, {"kill time", 2.0f},
};

#define CAT(name, arr) {name, arr, sizeof(arr) / sizeof(arr[0])}

static const emotion_category_t user_categories[] = {
    CAT("frustrated", pat_frustrated),
    CAT("excited", pat_excited),
    CAT("sad", pat_sad),
    CAT("anxious", pat_anxious),
    CAT("curious", pat_curious),
    CAT("happy", pat_happy),
    CAT("bored", pat_bored),
};

#define USER_CAT_COUNT (sizeof(user_categories) / sizeof(user_categories[0]))

/* ── Monika Emotion Patterns ──────────────────────────── */

static const emotion_pattern_t mpat_happy[] = {
    {"glad", 2.0f}, {"wonderful", 2.0f}, {"love", 1.5f},
    {"ahaha", 3.0f}, {"great", 1.5f}, {"awesome", 2.0f},
};
static const emotion_pattern_t mpat_caring[] = {
    {"take care", 3.0f}, {"worry about", 2.5f}, {"rest", 1.5f},
    {"hope you", 2.0f}, {"are you okay", 3.0f}, {"be gentle", 2.0f},
};
static const emotion_pattern_t mpat_playful[] = {
    {"ahaha~", 3.0f}, {"tease", 2.0f}, {"silly", 2.0f},
    {"hehe", 2.5f}, {"dummy", 2.0f}, {"bet you", 2.0f},
};
static const emotion_pattern_t mpat_curious[] = {
    {"interesting", 2.0f}, {"wonder", 2.0f}, {"hmm", 1.5f},
    {"tell me more", 3.0f}, {"what if", 2.0f}, {"fascinating", 2.5f},
};
static const emotion_pattern_t mpat_concerned[] = {
    {"careful", 2.0f}, {"warning", 2.0f}, {"problem", 1.5f},
    {"worried", 2.5f}, {"something wrong", 3.0f},
};
static const emotion_pattern_t mpat_focused[] = {
    {"let me think", 3.0f}, {"analyzing", 2.0f}, {"working on", 2.0f},
    {"checking", 1.5f}, {"looking into", 2.0f},
};
static const emotion_pattern_t mpat_proud[] = {
    {"done!", 2.0f}, {"finished", 2.0f}, {"solved", 2.5f},
    {"nailed", 2.5f}, {"you did it", 3.0f}, {"impressive", 2.5f},
};

static const emotion_category_t monika_categories[] = {
    CAT("happy", mpat_happy),
    CAT("caring", mpat_caring),
    CAT("playful", mpat_playful),
    CAT("curious", mpat_curious),
    CAT("concerned", mpat_concerned),
    CAT("focused", mpat_focused),
    CAT("proud", mpat_proud),
};

#define MONIKA_CAT_COUNT (sizeof(monika_categories) / sizeof(monika_categories[0]))

/* ── Case-insensitive strstr ──────────────────────────── */

static const char *strcasestr_local(const char *haystack, const char *needle)
{
    size_t nlen = strlen(needle);
    if (nlen == 0) return haystack;

    for (; *haystack; haystack++) {
        if (strncasecmp(haystack, needle, nlen) == 0) {
            return haystack;
        }
    }
    return NULL;
}

/* ── Detection Engine ─────────────────────────────────── */

static emotion_result_t detect(const char *text, const emotion_category_t *cats, int cat_count)
{
    emotion_result_t result = {.confidence = 0.0f};
    strcpy(result.emotion, "neutral");

    float best_score = 0.0f;

    for (int c = 0; c < cat_count; c++) {
        float score = 0.0f;
        for (int p = 0; p < cats[c].count; p++) {
            if (strcasestr_local(text, cats[c].patterns[p].phrase)) {
                score += cats[c].patterns[p].weight;
            }
        }
        if (score > best_score) {
            best_score = score;
            strncpy(result.emotion, cats[c].emotion, sizeof(result.emotion) - 1);
        }
    }

    /* Normalize confidence to 0-1 (max reasonable score ~9) */
    result.confidence = best_score / 9.0f;
    if (result.confidence > 1.0f) result.confidence = 1.0f;

    return result;
}

/* ── Public API ───────────────────────────────────────── */

void emotion_init(monika_emotion_t *e)
{
    (void)e;  /* No state needed for keyword detector */
}

emotion_result_t emotion_detect_user(monika_emotion_t *e, const char *text)
{
    (void)e;
    return detect(text, user_categories, USER_CAT_COUNT);
}

emotion_result_t emotion_detect_monika(monika_emotion_t *e, const char *text)
{
    (void)e;
    return detect(text, monika_categories, MONIKA_CAT_COUNT);
}
