#pragma once
#include "esp_err.h"
#ifdef __cplusplus
extern "C" {
#endif
esp_err_t coral_usb_host_init(void);
esp_err_t coral_usb_infer(const void *data, size_t len);
#ifdef __cplusplus
}
#endif
