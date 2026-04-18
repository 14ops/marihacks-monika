#pragma once
#include "esp_err.h"
#include <stddef.h>
#ifdef __cplusplus
extern "C" {
#endif
esp_err_t storage_sdio_init(void);
esp_err_t storage_read_model(void *buffer, size_t len);
#ifdef __cplusplus
}
#endif
