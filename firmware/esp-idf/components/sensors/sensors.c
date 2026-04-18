#include "sensors.h"
#include "../../main/hardware.h"
#include "esp_log.h"
#include "driver/i2c.h"

static const char *TAG = "sensors_drv";

#define I2C_MASTER_FREQ_HZ 400000 // 400kHz Fast Mode

esp_err_t sensors_i2c_init(void)
{
    ESP_LOGI(TAG, "Initializing I2C0 Master for Sensors...");

    i2c_config_t conf = {
        .mode = I2C_MODE_MASTER,
        .sda_io_num = I2C0_SDA,
        .scl_io_num = I2C0_SCL,
        .sda_pullup_en = GPIO_PULLUP_ENABLE,
        .scl_pullup_en = GPIO_PULLUP_ENABLE,
        .master.clk_speed = I2C_MASTER_FREQ_HZ,
    };

    esp_err_t err = i2c_param_config(I2C0_PORT, &conf);
    if (err != ESP_OK) {
        return err;
    }

    return i2c_driver_install(I2C0_PORT, conf.mode, 0, 0, 0);
}

void sensors_i2c_scan(void)
{
    ESP_LOGI(TAG, "Scanning I2C Bus...");
    int found_count = 0;
    
    for (uint8_t addr = 1; addr < 127; addr++) {
        i2c_cmd_handle_t cmd = i2c_cmd_link_create();
        i2c_master_start(cmd);
        i2c_master_write_byte(cmd, (addr << 1) | I2C_MASTER_WRITE, true);
        i2c_master_stop(cmd);
        
        esp_err_t ret = i2c_master_cmd_begin(I2C0_PORT, cmd, pdMS_TO_TICKS(100));
        i2c_cmd_link_delete(cmd);
        
        if (ret == ESP_OK) {
            ESP_LOGI(TAG, "Found device at 0x%02X", addr);
            found_count++;
            
            if (addr == SENSORS_BME280_ADDR) ESP_LOGI(TAG, "  -> BME280 (Temp/Humidity) detected!");
            else if (addr == SENSORS_BH1750_ADDR) ESP_LOGI(TAG, "  -> BH1750 (Ambient Light) detected!");
            else if (addr == SENSORS_MPU6050_ADDR) ESP_LOGI(TAG, "  -> MPU6050 (Gyro/Accel) detected!");
            else if (addr == SENSORS_INA219_ADDR) ESP_LOGI(TAG, "  -> INA219 (Power Monitor) detected!");
        }
    }
    
    ESP_LOGI(TAG, "I2C Scan Complete. Found %d devices.", found_count);
}
