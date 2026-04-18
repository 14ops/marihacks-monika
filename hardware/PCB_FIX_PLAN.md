# Icarus v2.0 - PCB Fix Plan

## Current State Assessment

### ✅ What's Working
- Schematic complete (40+ sheets)
- Layer stackup defined (6-layer NP-140F)
- Some PCB placement started

### ❌ Issues Found

| Issue | Current State | Required State |
|-------|--------------|----------------|
| ESP32-P4 footprint | QFN-64 (wrong!) | BGA or SoM module |
| ECP5-25F footprint | **MISSING** | BGA-256 footprint |
| ESP32-C6 footprint | **MISSING** | Module or SoM |
| FPGA decoupling caps | **MISSING** | 25+ caps near BGA |
| Board dimensions | 590×228 KiCad units | Need to define mm |
| Placement | Scattered | Need zone-based layout |

---

## Required Components & Footprints

### 1. Processors (CRITICAL)

| Component | Footprint Needed | Source |
|----------|------------------|--------|
| ESP32-P4 | `ESP32-P4-SIM868M` or custom BGA | Espressif module |
| Lattice ECP5-25F | `BGA-256_15x15_P0.8mm` | Lattice package |
| ESP32-C6 | `ESP32-C6-MINI-1` or similar | Espressif module |

### 2. Power Management

| Component | Footprint | Notes |
|-----------|------------|-------|
| HUSB238 | QFN-28 | USB-C PD controller |
| TPS563200 | SOT23-6 | Buck converter |
| AMS1117-3.3 | SOT223 | LDO |
| AP2112K-1.2 | SOT23-5 | LDO for FPGA core |
| MT3608 | SOT23-6 | Boost converter |
| TP4056 | SOP-8 | LiPo charger |
| DW01A | SOT23-6 | Battery protection |
| FS8205A | SOP-8 | MOSFET protection |
| Inductors | 4.7uH, 22uH | Power inductors |
| Ferrite beads | 120R | Audio isolation |

### 3. Audio

| Component | Footprint | Notes |
|-----------|-----------|-------|
| INMP441 | I2S MEMS mic | ×2 for stereo |
| MAX98357A | I2S D-class amp | 3W mono |
| Speaker | Terminal block | 4Ω 3W |

### 4. Connectors

| Component | Footprint | Notes |
|-----------|-----------|-------|
| USB-C | 24-pin SMD | Power input |
| USB-A | 24-pin SMD | Coral TPU |
| MicroSD | Push-push | Storage |
| MIPI-DSI FPC | 24-pin 0.5mm | Display |
| MIPI-CSI FPC | 24-pin 0.5mm | Camera |
| PMOD | 2×6 pin header | FPGA I/O |
| RPi header | 2×20 pin header | Expansion |
| SWD debug | 1×4 pin header | Programming |

### 5. Sensors (I2C)

| Component | Address | Notes |
|-----------|---------|-------|
| BME280 | 0x76 | Temp/humidity/pressure |
| BH1750 | 0x23 | Light sensor |
| MPU6050 | 0x68 | Accelerometer/gyro |
| INA219 | 0x44 | Power monitor |

### 6. Display & Indicators

| Component | Footprint | Notes |
|-----------|-----------|-------|
| ST7789 | SPI/MIPI 1.69" | 240×280 TFT |
| WS2812B | LED ring connector | 16 LED mood ring |
| TTP223 | SOT23-6 | Touch sensor |

---

## Fix Action Items

### Phase 1: Footprint Library

- [ ] Create BGA-256 footprint for ECP5-25F
- [ ] Add ESP32-P4 module footprint (or use existing)
- [ ] Add ESP32-C6 module footprint
- [ ] Add HUSB238 QFN-28 footprint
- [ ] Add all SMD component footprints

### Phase 2: Schematic Updates

- [ ] Verify all component footprints linked
- [ ] Check power connections
- [ ] Verify netlist is clean

### Phase 3: PCB Layout

**Recommended Zone Layout:**

```
┌─────────────────────────────────────────────────────────────┐
│  USB-C (J1)          │  U24 ESP32-P4   │  USB-A (J2)    │
│  HUSB238 (U37)       │  (Center)       │  Coral TPU     │
│  TPS563200 (U32)     │                 │                │
├──────────────────────┤  U26 ECP5-25F   │  ST7789 (J31) │
│  INMP441 (MIC1)      │  (Adjacent)      │  240×280 TFT   │
│  INMP441 (MIC2)      │                 │                │
│  (Top edge mics)     │  U25 ESP32-C6   │  MAX98357A     │
│                       │  (Near P4)      │  (Audio out)   │
├──────────────────────┴─────────────────┴─────────────────┤
│  TP4056    MT3608    AMS1117    AP2112K    PMOD/RPi    │
│  (Battery) (Boost)   (LDOs)      (FPGA)     (Headers)    │
└─────────────────────────────────────────────────────────────┘
```

**Placement Coordinates (mm from origin):**

| Component | X (mm) | Y (mm) | Notes |
|-----------|---------|--------|-------|
| USB-C (J1) | 5 | 5 | Top-left corner |
| HUSB238 (U37) | 15 | 15 | Near USB-C |
| ESP32-P4 (U24) | 75 | 50 | Center |
| ECP5-25F (U26) | 110 | 50 | Right of P4 |
| ESP32-C6 (U25) | 75 | 80 | Below P4 |
| USB-A (J2) | 145 | 5 | Top-right corner |
| MIC1 (J3) | 15 | 5 | Top edge, left |
| MIC2 (J4) | 65 | 5 | Top edge, right |
| ST7789 (J31) | 145 | 45 | Right side |
| MAX98357A (U27) | 145 | 85 | Right bottom |
| Battery (BT1) | 5 | 110 | Bottom-left |
| PMOD (J5) | 120 | 110 | Bottom |
| RPi (J6) | 145 | 70 | Bottom-right |

### Phase 4: Routing Priority

1. **Critical (must route first):**
   - USB HS differential pairs (90Ω)
   - SPI2: P4 ↔ FPGA
   - SPI3: P4 ↔ C6
   - MIPI-DSI/CSI pairs (100Ω)

2. **High priority:**
   - Power rails (5V, 3.3V, 1.8V, 1.1V)
   - I2S audio
   - I2C sensors

3. **Standard:**
   - GPIO, buttons, LEDs
   - Debug headers

---

## Files Needing Updates

1. `CELUS.pretty/` - Add missing footprints
2. `CELUS.kicad_sym` - Verify symbols
3. `icarus.kicad_pcb` - Major rework
4. `icarus.kicad_sch` - May need updates

---

## Next Immediate Actions

1. **Export current PCB to image** - See visual state
2. **Define board outline** - Set proper dimensions
3. **Add ECP5 BGA footprint** - Most critical missing part
4. **Fix ESP32-P4 footprint** - Replace QFN-64
5. **Create zone boundaries** - Lock component areas
