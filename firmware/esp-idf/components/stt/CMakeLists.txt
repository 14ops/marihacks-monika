idf_component_register(
    SRCS "stt.c"
    INCLUDE_DIRS "include"
    REQUIRES freertos esp_log usb_host
)
