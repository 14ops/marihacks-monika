#pragma once

#include "esp_err.h"

#ifdef __cplusplus
extern "C" {
#endif

// Expected I2C addresses on the bus
#define SENSORS_BME280_ADDR  0x76
#define SENSORS_BH1750_ADDR  0x23
#define SENSORS_MPU6050_ADDR 0x68
#define SENSORS_INA219_ADDR  0x44

/**
 * @brief Initialize the I2C0 master bus for all onboard sensors.
 */
esp_err_t sensors_i2c_init(void);

/**
 * @brief Scan the I2C0 bus and print the connected devices.
 * Helps verify that BME280, BH1750, MPU6050, and INA219 are active.
 */
void sensors_i2c_scan(void);

#ifdef __cplusplus
}
#endif
