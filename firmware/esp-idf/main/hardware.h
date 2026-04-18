#pragma once

/*
 * ESP32-P4 Pin Definitions — Icarus v2.0
 *
 * NOTE: For configurable pins (LEDs, E-Ink, I2S), prefer the Kconfig
 * values (CONFIG_MONIKA_*) over these hardcoded defaults.
 * These defines are for non-configurable peripherals and as fallbacks.
 *
 * Pin assignments verified against DESIGN-HANDOFF.md GPIO table.
 */

/* ── I2S Audio ────────────────────────────────────────── */

// I2S0 for Microphone (INMP441) — Kconfig overridable
#define I2S_MIC_PORT I2S_NUM_0
#define HW_I2S_MIC_WS   GPIO_NUM_13
#define HW_I2S_MIC_SCK  GPIO_NUM_12
#define HW_I2S_MIC_SD   GPIO_NUM_14

// I2S1 for Speaker (MAX98357A) — Kconfig overridable
#define I2S_SPK_PORT I2S_NUM_1
#define HW_I2S_SPK_WS   GPIO_NUM_13
#define HW_I2S_SPK_SCK  GPIO_NUM_15
#define HW_I2S_SPK_SDOUT GPIO_NUM_14

/* ── I2C Buses ────────────────────────────────────────── */

// I2C0 for Sensors (BME280, BH1750, MPU6050, INA219)
#define I2C0_PORT I2C_NUM_0
#define I2C0_SDA  GPIO_NUM_6
#define I2C0_SCL  GPIO_NUM_7

/* ── SPI Buses ────────────────────────────────────────── */

// SPI2 for FPGA (Lattice ECP5) — dedicated bus
#define FPGA_SPI_HOST SPI2_HOST
#define FPGA_SPI_MISO GPIO_NUM_37
#define FPGA_SPI_MOSI GPIO_NUM_36
#define FPGA_SPI_SCLK GPIO_NUM_38
#define FPGA_SPI_CS   GPIO_NUM_39

// SPI3 for E-Ink Display + ESP32-C6 Companion (shared bus, separate CS)
#define EINK_SPI_HOST SPI3_HOST
#define EINK_SPI_MOSI GPIO_NUM_41
#define EINK_SPI_SCLK GPIO_NUM_42
#define EINK_SPI_CS   GPIO_NUM_43
#define EINK_DC       GPIO_NUM_44
#define EINK_RST      GPIO_NUM_45
#define EINK_BUSY     GPIO_NUM_46

// C6 companion on same SPI3 bus, different CS
#define C6_SPI_HOST   SPI3_HOST
#define C6_SPI_MISO   GPIO_NUM_34
#define C6_SPI_CS     GPIO_NUM_47

/* ── USB 2.0 High Speed (D+/D-) for Coral TPU ────────── */

#define USB_HS_DP GPIO_NUM_18
#define USB_HS_DM GPIO_NUM_19

/* ── SDIO for eMMC/MicroSD ────────────────────────────── */

#define SDIO_CMD GPIO_NUM_28
#define SDIO_CLK GPIO_NUM_29
#define SDIO_D0  GPIO_NUM_30
#define SDIO_D1  GPIO_NUM_31
#define SDIO_D2  GPIO_NUM_32
#define SDIO_D3  GPIO_NUM_33

/* ── GPIO Inputs ──────────────────────────────────────── */

#define GPIO_TOUCH    GPIO_NUM_3
#define GPIO_BTN1     GPIO_NUM_4
#define GPIO_BTN2     GPIO_NUM_5
#define GPIO_ENC_A    GPIO_NUM_10
#define GPIO_ENC_B    GPIO_NUM_11
#define GPIO_ENC_BTN  GPIO_NUM_48

