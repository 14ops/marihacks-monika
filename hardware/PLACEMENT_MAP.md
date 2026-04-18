# Icarus v2.0 - PCB Placement Map

## Board Dimensions
**150mm × 58mm** (compact AI companion form factor)

## Zone Layout

```
+=====================================================================================================================+
||                                                                                                                     ||
||  ┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐  ||
||  │                                              AUDIO INPUT ZONE                                                │  ||
||  │                              MIC1 (10,55)                              MIC2 (40,55)                        │  ||
||  └─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘  ||
||                                                                                                                     ||
||  ┌─────────────────┬─────────────────────────────────┬───────────────────────────────────────────────────┐  ||
||  │   POWER ZONE    │                                 │                                                  │  ||
||  │   (Top-Left)    │                                 │                                                  │  ||
||  │                 │        PROCESSORS ZONE          │              USB_CORAL ZONE                    │  ||
||  │  USB-C   (5,48) │          (Center)              │             (Top-Right)                         │  ||
||  │  HUSB238 (15,48)│                                 │                                                  │  ||
||  │  TPS563200(25,45)  AMS1117-1.8V(60,25)         │                                                  │  ||
||  │  L7      (25,42)│  ESP32-P4 (75,40)  eMMC(85,30)│           USB-A   (140,48)                        │  ||
||  │  AMS1117-3.3(15,40)    AMS1117-Audio(25,40)     │                                                  │  ||
||  │                 │                                 │                                                  │  ||
||  │                 │  ESP32-C6 (75,20)              │                                                  │  ||
||  │                 │                                 │                                                  │  ||
||  │                 │  ECP5-25F (100,40)             │                                                  │  ||
||  │                 │  AP2112K-1.1V (65,22)         │                                                  │  ||
||  └─────────────────┴─────────────────────────────────┴───────────────────────────────────────────────────┘  ||
||                                                                                                                     ||
||  ┌─────────────────────────────────────────────────────────────────────────────────────────────────────────────┐  ||
||  │                                           EXPANSION ZONE                                                  │  ||
||  │  (Bottom)        Sensors: BME280(55,30) BH1750(58,30) MPU6050(61,30) INA219(64,30)                    │  ||
||  │  TP4056(10,8)   MicroSD(50,8)           PMOD(90,5)                    RPi-Header(130,5)             │  ||
│  │  DW01A(20,8)                                                                                               │  ||
│  │  FS8205A(25,8)                                                                                              │  ||
│  │  MT3608(32,8)                                                                                               │  │
│  └─────────────────────────────────────────────────────────────────────────────────────────────────────────────┘  │
||                                                                                                                     ||
└=====================================================================================================================+
```

## Component Placement Table

### Power Management (Zone P)
| Reference | Component | X (mm) | Y (mm) | Notes |
|-----------|-----------|--------|--------|-------|
| J1 | USB-C Connector | 5 | 48 | Power input |
| U37 | HUSB238 | 15 | 48 | USB-C PD controller |
| U32 | TPS563200 | 25 | 45 | 5V @ 3A buck |
| L7 | 4.7µH Inductor | 25 | 42 | Power inductor |
| U33 | AMS1117-3.3 | 15 | 40 | 3.3V digital LDO |
| U34 | AMS1117-Audio | 25 | 40 | Isolated 3.3V audio |

### Processors (Zone C)
| Reference | Component | X (mm) | Y (mm) | Notes |
|-----------|-----------|--------|--------|-------|
| U24 | ESP32-P4 | 75 | 40 | Main processor (BGA) |
| U26 | ECP5-25F | 100 | 40 | FPGA audio DSP (BGA-256) |
| U25 | ESP32-C6 | 75 | 20 | WiFi 6 + BLE (module) |
| U31 | eMMC | 85 | 30 | 8GB storage (BGA) |
| U35 | AMS1117-1.8V | 60 | 25 | FPGA I/O rail |
| U36 | AP2112K-1.1V | 65 | 22 | FPGA core |

### USB / Coral TPU (Zone U)
| Reference | Component | X (mm) | Y (mm) | Notes |
|-----------|-----------|--------|--------|-------|
| J24/J29 | USB-A | 140 | 48 | Coral TPU dongle socket |

### Audio Input (Zone A)
| Reference | Component | X (mm) | Y (mm) | Notes |
|-----------|-----------|--------|--------|-------|
| MIC1 | INMP441 | 10 | 55 | Left mic |
| MIC2 | INMP441 | 40 | 55 | Right mic (beamforming) |

### Display & Audio Output (Zone D)
| Reference | Component | X (mm) | Y (mm) | Notes |
|-----------|-----------|--------|--------|-------|
| J31 | MIPI-DSI FPC | 145 | 40 | ST7789 display |
| U27 | MAX98357A | 140 | 22 | I2S class D amp |
| D1 | WS2812B | 130 | 18 | LED ring connector |
| U42 | TTP223 | 130 | 48 | Touch sensor |
| J32 | MIPI-CSI | 145 | 32 | Camera connector |

### Battery & Expansion (Zone E)
| Reference | Component | X (mm) | Y (mm) | Notes |
|-----------|-----------|--------|--------|-------|
| U38 | TP4056 | 10 | 8 | LiPo charger |
| U40 | DW01A | 20 | 8 | Battery protection |
| U41 | FS8205A | 25 | 8 | MOSFET protection |
| U39 | MT3608 | 32 | 8 | 5V boost converter |
| J30 | MicroSD | 50 | 8 | Storage slot |
| J5 | PMOD | 90 | 5 | FPGA I/O |
| J6 | RPi Header | 130 | 5 | Expansion |

### Sensors (I2C Bus)
| Reference | Component | X (mm) | Y (mm) | Address |
|-----------|-----------|--------|--------|---------|
| U43 | BME280 | 55 | 30 | 0x76 |
| U44 | BH1750 | 58 | 30 | 0x23 |
| U45 | MPU6050 | 61 | 30 | 0x68 |
| U46 | INA219 | 64 | 30 | 0x44 |

## Critical Routing Paths

### Must Keep < 50mm
1. **USB HS Differential**: ESP32-P4 → USB-A (J24)
2. **SPI2 (FPGA)**: ESP32-P4 ↔ ECP5-25F
3. **SPI3 (C6)**: ESP32-P4 ↔ ESP32-C6

### Must Keep < 100mm
4. **I2S Audio**: ESP32-P4 ↔ MAX98357A
5. **I2S Mics**: ESP32-P4 ↔ INMP441×2
6. **MIPI-DSI**: ESP32-P4 ↔ ST7789

## Zone Clearances

| Zone | Min Clearance | Notes |
|------|---------------|-------|
| Processors | 2mm from edge | BGA fanout needed |
| USB-A | Board edge | Connector must be accessible |
| Mics | 5mm from edge | Best audio pickup |
| Battery | Away from heat | Thermal isolation |

## Files Reference

- `placement_script.py` - KiCad Python script to execute placement
- `placement_map.py` - ASCII visualization generator
- `PLACEMENT_STRATEGY.md` - Detailed placement rationale
