idf_component_register(
    SRCS "personality.c" "emotion.c" "relationship.c" "memory.c"
    INCLUDE_DIRS "include"
    REQUIRES llm_client json freertos nvs_flash esp_log esp_timer
)
