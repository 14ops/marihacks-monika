#pragma once

#include "esp_err.h"
#include <stdint.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/**
 * @brief Initialize the SPI2 bus for FPGA communication.
 */
esp_err_t fpga_spi_init(void);

/**
 * @brief Load a bitstream into the FPGA over SPI.
 */
esp_err_t fpga_load_bitstream(const uint8_t *bitstream, size_t length);

/**
 * @brief Exchange audio DSP data with the FPGA.
 */
esp_err_t fpga_exchange_data(const uint8_t *tx_data, uint8_t *rx_data, size_t length);

#ifdef __cplusplus
}
#endif
