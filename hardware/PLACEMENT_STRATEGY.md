# Icarus v2.0 - PCB Placement Strategy

## Board Overview

- **Dimensions**: 150mm × 58mm (or similar compact form factor)
- **Target**: 8-layer PCB for Stasis hackathon ($300 budget)
- **Architecture**: Three-Brain (ESP32-P4 + ECP5 FPGA + Coral TPU)

---

## Signal Flow (Top to Bottom)

```
┌─────────────────────────────────────────────────────────────┐
│  AUDIO INPUT          │  PROCESSING          │  OUTPUT     │
│  (Top Edge)           │  (Center)            │  (Right)    │
├───────────────────────┼──────────────────────┼─────────────┤
│  INMP441 Mics         │  ESP32-P4 (U24)     │  ST7789     │
│  INMP441 Mics  ──────►│◄──── SPI ──────────►│  Display    │
│                       │                      │             │
│  (Left Edge)          │  ECP5-25F (U26)     │  MAX98357A  │
│  USB-C PD             │◄──── SPI ──────────►│  Speaker    │
│                       │                      │             │
│                       │  ESP32-C6 (U25)     │  WS2812B    │
│                       │◄──── SPI ──────────►│  LED Ring   │
│                       │                      │             │
│                       │  HUSB238 PD         │  PMOD/RPi   │
│                       │                      │  Headers    │
└───────────────────────┴──────────────────────┴─────────────┘
```

---

## Recommended Placement Zones

### Zone 1: Audio Input (Top-Left) ★ CRITICAL

**Components:**
- USB-C receptacle (power input)
- HUSB238 PD controller
- MT3608 boost converter
- TP4056 LiPo charger
- DW01A protection
- INMP441 microphone × 2

**Requirements:**
- USB-C at top-left corner (cable entry)
- Mics on top edge, spaced apart for beamforming (~50mm apart)
- Clean analog ground isolation for mics
- Ferrite beads on mic VDD

**Rationale:**
- Audio input needs physical separation from noisy digital circuits
- Mics on top edge for better sound pickup
- USB-C at corner for cable management

---

### Zone 2: Processing Core (Center) ★ CRITICAL

**Components:**
- ESP32-P4 (U24) - BGA or module
- Lattice ECP5-25F (U26) - BGA-256
- ESP32-C6 (U25) - module
- eMMC BGA-153
- Decoupling capacitors (bulk)

**Placement Rules:**
1. ESP32-P4 at center
2. ECP5 FPGA adjacent to P4 (SPI bus shortest)
3. C6 near P4 for SPI3 bus
4. eMMC directly connected to P4 SDIO pins
5. All BGAs need 2mm clearance from board edge
6. Thermal vias under BGAs

**Critical Routing (keep under 100mm):**
- SPI2: P4 ↔ FPGA (MOSI, MISO, CLK, CS) - 4 traces
- SPI3: P4 ↔ C6 (MOSI, MISO, CLK, CS) - 4 traces
- I2S0: P4 ↔ FPGA ↔ MAX98357A

---

### Zone 3: USB Host (Top-Right)

**Components:**
- USB-A receptacle (for Coral TPU dongle)
- USB 2.0 HS differential pair to P4

**Requirements:**
- 90Ω differential impedance (D+/D-)
- Length matching <5mil
- Short traces (<50mm ideal)
- USB-A at board edge for dongle insertion

---

### Zone 4: Display & Output (Right Edge)

**Components:**
- ST7789 TFT display (1.69" 240×280)
- MAX98357A I2S amplifier
- WS2812B LED ring connector
- Speaker terminal block

**Requirements:**
- Display data lines (SPI or MIPI-DSI) to P4
- I2S audio output to MAX98357A
- WS2812B data line from P4 GPIO (RMT)

---

### Zone 5: Power Management (Bottom-Left)

**Components:**
- Buck regulators (5V, 3.3V, 1.8V, 1.1V)
- Bulk capacitors
- Power inductors

**Placement Rules:**
- Near USB-C input for short power path
- Thermal management (inductors need airflow)
- Away from sensitive analog circuits

---

### Zone 6: Expansion Headers (Bottom)

**Components:**
- 2×20 RPi-compatible header
- 2×6 PMOD header (FPGA I/O)
- MIPI-CSI camera connector
- MIPI-DSI display connector

**Requirements:**
- Along bottom edge
- Aligned for case mounting

---

## Power Rail Distribution

```
USB-C (5V/3A)
    │
    ▼
HUSB238 PD Controller
    │
    ├──► 5V Rail ──────────────────┐
    │                              │
    ▼                              ▼
MT3608 Boost (for battery)    Buck Regulators
    │                              │
    ▼                              ├──► 3.3V Digital
TP4056 Charger                  ├──► 3.3V Analog (LDO, isolated)
    │                              ├──► 1.8V FPGA I/O
    ▼                              └──► 1.1V FPGA Core
18650 Cell
```

---

## Layer Stackup Recommendation

For 8-layer board:

| Layer | Type | Purpose |
|-------|------|---------|
| 1 | Signal | Top components, USB HS, critical signals |
| 2 | Ground | Solid GND plane |
| 3 | Signal | I2S, SPI, I2C, GPIO |
| 4 | Power | 3.3V, 5V distribution |
| 5 | Power | 1.8V, 1.1V distribution |
| 6 | Signal | Lower priority signals |
| 7 | Ground | Solid GND plane |
| 8 | Signal | Bottom components, test points |

---

## Component Spacing Rules

### BGA Fanout (ECP5-25F BGA-256)
- 0.3mm vias under pads
- 0.5mm via pitch
- Fanout to outer rows first
- 25+ decoupling caps per BGA

### Differential Pairs
- USB 2.0 HS: 90Ω ±10%, length match <5mil
- MIPI-DSI/CSI: 100Ω ±10%, length match <5mil
- I2S: No length matching needed (async)

### Clearance
- High-speed: 3× trace width minimum
- Power: 2× trace width minimum
- Low-speed: 1× trace width minimum

---

## Current Issues to Fix

Based on initial review, the current placement likely has:

1. ❌ Components scattered without clear zones
2. ❌ USB-A/Coral too far from P4 (violates 50mm rule)
3. ❌ Mics not at board edge (audio quality)
4. ❌ FPGA-P4 SPI bus too long
5. ❌ Power regulators too close to RF/wireless
6. ❌ Display connection too long

---

## Next Steps

1. **Create new placement** using this strategy
2. **Lock down zone boundaries** in KiCad
3. **Run DRC** to check clearance
4. **Route critical nets first**: USB HS, SPI, I2S
5. **Autoroute remaining** with FreeRouting/OrthoRoute
6. **Verify with DRC** and fix violations

---

## Reference: GPIO Assignments (ESP32-P4)

| Function | GPIO | Notes |
|----------|------|-------|
| WS2812B LED | GPIO2 | RMT peripheral |
| Touch | GPIO3 | TTP223 |
| Buttons | GPIO4-5 | Active low |
| I2C0 (Sensors) | GPIO6-7 | 400kHz |
| I2C1 (Expansion) | GPIO8-9 | |
| Rotary | GPIO10-11 | A/B |
| I2S0 Audio | GPIO12-15 | BCLK/LRCK/SDI/SDO |
| SDIO | GPIO16-21 | MicroSD |
| SPI2 (FPGA) | GPIO36-40 | MOSI/MISO/CLK/CS |
| SPI3 (C6) | GPIO41-44 | MOSI/MISO/CLK/CS |
| USB HS | DP/DM | To Coral TPU |
| MIPI-DSI | 3 diff pairs | To display |
| MIPI-CSI | 3 diff pairs | To camera |
