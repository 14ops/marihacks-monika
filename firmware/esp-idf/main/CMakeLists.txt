idf_component_register(
    SRCS "main.c"
    INCLUDE_DIRS "."
    REQUIRES
        audio
        display
        leds
        llm_client
        personality
        wifi
        stt
        tts
)
