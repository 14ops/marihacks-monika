#include "input.h"
#include "../../main/hardware.h"
#include "esp_log.h"
#include "driver/gpio.h"

static const char *TAG = "input_gpio";

esp_err_t input_gpio_init(void) {
    ESP_LOGI(TAG, "Initializing GPIO Inputs (Touch, Buttons, Encoder)...");
    
    gpio_config_t io_conf = {
        .intr_type = GPIO_INTR_ANYEDGE,
        .mode = GPIO_MODE_INPUT,
        .pin_bit_mask = (1ULL<<GPIO_TOUCH) | (1ULL<<GPIO_BTN1) | (1ULL<<GPIO_BTN2) | 
                        (1ULL<<GPIO_ENC_A) | (1ULL<<GPIO_ENC_B) | (1ULL<<GPIO_ENC_BTN),
        .pull_down_en = 0,
        .pull_up_en = 1
    };
    return gpio_config(&io_conf);
}
