idf_component_register(
    SRCS "tts.c"
    INCLUDE_DIRS "include"
    REQUIRES audio freertos esp_log driver
)
