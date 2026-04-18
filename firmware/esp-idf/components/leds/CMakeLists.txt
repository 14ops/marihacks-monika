idf_component_register(
    SRCS "leds.c"
    INCLUDE_DIRS "include"
    REQUIRES driver led_strip freertos esp_timer
)
