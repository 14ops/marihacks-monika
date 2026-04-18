idf_component_register(
    SRCS "llm_client.c"
    INCLUDE_DIRS "include"
    REQUIRES esp_http_client json freertos esp_log wifi
)
