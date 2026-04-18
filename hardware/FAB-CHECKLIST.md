# Icarus v2.0 Fab-Ready Deployment Checklist

**Project:** Icarus v2.0 Custom Three-Brain PCB  
**Revision:** 1.0  
**Date:** 2026-03-15  
**Status:** Pre-Production

---

## 1. Pre-Design Phase

- [ ] **Architecture Sign-Off:** ADR-003 approved by hardware team
- [ ] **Component Selection Locked:**
  - [ ] ESP32-P4 (Espressif module or SoM, 400MHz)
  - [ ] USB-A receptacle (for external Coral USB Accelerator or other USB device)
  - [ ] Lattice ECP5-25F BGA-256 (FPGA)
  - [ ] ESP32-C6 (WiFi 6 + BLE 5.3)
  - [ ] eMMC storage (BGA-153, 32GB minimum)
  - [ ] USB-C PD controller (HUSB238 or equivalent)
  - [ ] Dual INMP441 MEMS microphones (I2S) + MAX98357A I2S amplifier
  - [ ] Power sequencing ICs (TPS563200 or equivalent buck converters)
- [ ] **Footprint Library Created:** BGA-256 (ECP5), USB-A receptacle (Coral dongle), BGA-153 (eMMC), USB-C PD, I2C/I2S connectors
- [ ] **Impedance Target Sheets Created:**
  - [ ] 90Ω USB 2.0 HS (D+/D- differential)
  - [ ] 100Ω MIPI CSI/DSI differential (if camera interface used)
  - [ ] Single-ended signal layers (1.5mm trace, 3mil clearance)
- [ ] **Power Budget Finalized:** <6W @ 5V, thermal model

---

## 2. Schematic Design Phase

- [ ] **Power Distribution Network (PDN):**
  - [ ] 5V input rail (USB-C PD 15W minimum)
  - [ ] HUSB238 PD controller with 5V/3.3V buck-boost regulation
  - [ ] 3.3V main supply (2A minimum for P4 + C6 + FPGA + audio)
  - [ ] 1.8V FPGA I/O rail (ECP5 IO supply)
  - [ ] 1.1V FPGA core rail (ECP5 internal, via AP2112K-1.2 or similar)
  - [ ] Bulk capacitors (100µF × 4, near USB)
  - [ ] Ceramic bypass caps (10µF, 1µF, 100nF per supply)
  - [ ] Power sequencing: 5V → 3.3V → 1.8V → 1.1V (timing constraints documented)
- [ ] **Clock Distribution:**
  - [ ] 40MHz external oscillator (P4 input)
  - [ ] ECP5 clock input (50MHz for FPGA design)
  - [ ] Audio clock tree (48kHz, 96kHz variants)
- [ ] **ESP32-P4 Interface:**
  - [ ] SPI master to ECP5 (dual SPI, 40MHz)
  - [ ] I2C master to sensors (BME280, BH1750, MPU6050, INA219)
  - [ ] I2S slave for audio in/out (synchronized with FPGA)
  - [ ] UART debug interface (serial console, 115200 baud)
  - [ ] USB host interface to Coral TPU
- [ ] **Lattice ECP5 FPGA:**
  - [ ] 48 I/O pins assigned (SPI slave, I2S, debug JTAG)
  - [ ] JTAG header for bitstream programming (standard 4-pin or 6-pin)
  - [ ] FPGA reset logic (active-low, debounced)
  - [ ] Configuration: Slave SPI mode (bitstream loaded from P4)
- [ ] **USB Host Port (USB-A receptacle) — Block B:**
  - [ ] USB-A receptacle on board edge (USB 2.0 HS from P4)
  - [ ] 5V power to USB-A VBUS (1.5A capable, direct from 5V rail)
  - [ ] Bulk capacitor near USB-A receptacle (10µF + 1µF)
  - [ ] No "TPU" or "accelerator" block on schematic — this is just a USB port
  - [ ] External device (Coral dongle, flash drive, etc.) is user-plugged
- [ ] **Audio Path:**
  - [ ] I2S0 interface from ECP5 → dual INMP441 MEMS microphones (L/R channels)
  - [ ] I2S1 interface from P4 → MAX98357A I2S amplifier → 4Ω speaker
  - [ ] Dedicated clean 3.3V LDO for INMP441 mics (isolated from digital rail)
  - [ ] Ferrite beads (600Ω @ 100MHz) on VDD to MAX98357A
  - [ ] Physical separation: mics on opposite board edge from speaker amp
  - [ ] Ground Isolation: Strict separation of analog/digital ground planes with single-point star connection
- [ ] **Peripheral I2C Bus:**
  - [ ] Pull-up resistors on SDA/SCL (4.7kΩ or bus-level 10kΩ if >3 devices)
  - [ ] P4 I2C master
  - [ ] Sensor slaves: BME280 (0x76), BH1750 (0x23), MPU6050 (0x68), INA219 (0x44)
  - [ ] SPI interface for E-Ink Display (MOSI, SCK, CS, DC, RST, BUSY)
  - [ ] I2C bus isolation (optional: for future modular expansion)
- [ ] **Reset & Boot Logic:**
  - [ ] Dedicated reset IC (TPS3813 or equivalent) for P4
  - [ ] Manual reset button (debounced, active-low)
  - [ ] FPGA reset tied to P4 GPIO (active-low, 100ms delay after P4 boot)
  - [ ] Watchdog timer configuration (optional, for production)
- [ ] **Debug/Programming Connectors:**
  - [ ] UART header (FTDI-compatible: TX, RX, GND)
  - [ ] JTAG header for FPGA (4-pin or 6-pin standard)
  - [ ] SWD header for ESP32-P4 (optional, if supported by firmware)
  - [ ] Test points for main rails (5V, 3.3V, GND)
- [ ] **No Legacy References:**
  - [ ] Remove all RK3588S, CM5, HDMI, M.2 NVMe, SODIMM references
  - [ ] Remove proprietary RKNN references
  - [ ] Remove 4-layer PCB B2B connectors

---

## 3. Critical Electrical Checks

- [ ] **Power Rail Continuity:** 5V, 3.3V, 1.8V, 1.2V nets verified in netlist
- [ ] **Ground Plane Integrity:** At least 2 continuous ground planes (6-layer), <100mΩ return path
- [ ] **USB Impedance:** 90Ω differential (D+ to D-) measured via impedance calculator, verified in stackup
- [ ] **MIPI Differential (if used):** 100Ω characteristic impedance, equal length matching <5mil
- [ ] **No Floating Pins:** All unused GPIO pulled up/down as appropriate
- [ ] **ESD Protection:**
  - [ ] USB-C: TVS array on D+/D-, GND tie
  - [ ] I2C/I2S: consider series resistors (33Ω-47Ω) + TVS if external connectors
- [ ] **Decoupling Capacitor Count:** 0.1µF per signal pin on BGA chips (ECP5 BGA-256 → 25+ caps minimum)
- [ ] **No Conflicting Pinouts:** P4 ↔ ECP5, I2S buses to mics + amp, all I2C addresses unique
- [ ] **Power Supply Polarity:** All electrolytic caps marked, no reverse polarity risks
- [ ] **Thermal Considerations:** Coral TPU, P4, and voltage regulators identified for heatsinking

---

## 4. PCB Layout Phase

### Layer Stack-up (6-layer)

| Layer | Role |
|-------|------|
| 1 | Signal + USB (top) |
| 2 | Ground plane |
| 3 | Power distribution (3.3V, 1.8V, 1.2V) |
| 4 | Signal + I2S, audio analog (inner) |
| 5 | Ground plane |
| 6 | Signal + debug/test points (bottom) |

- [ ] **Impedance Control:**
  - [ ] 90Ω USB 2.0 HS traces (0.25mm width on Layer 1 or 6)
  - [ ] 100Ω MIPI differential (if used)
  - [ ] Stackup verified by PCB fab (JLCPCB stackup calculator)

- [ ] **BGA Placement:**
  - [ ] ECP5 BGA-256: Center of board, minimum 2mm clearance from edge
  - [ ] USB-A receptacle (Coral): Board edge, short USB 2.0 HS traces to P4 (<50mm)
  - [ ] eMMC BGA-153: Near ESP32-P4, grouped with P4 power supply
  - [ ] All BGAs: Vias under pads (0.3mm diameter, 0.5mm pitch), no solder ball migration

- [ ] **Via Stitching:**
  - [ ] Ground vias: 0.3mm dia, 1mm pitch around BGA perimeters
  - [ ] Power vias: Under power pads, sized for current (min 0.5mm for 1A rail)
  - [ ] Thermal vias under ECP5 FPGA and voltage regulators

- [ ] **Trace Routing:**
  - [ ] USB 2.0 HS to Coral USB-A: Differential pair (90Ω), length-matched <5mil
  - [ ] I2S clock from P4/ECP5 to INMP441 mics and MAX98357A: < 50mm, no via stubs
  - [ ] SPI to FPGA: Clock, MOSI, MISO, CS groups, < 100mm total length
  - [ ] I2C: Pull-up resistors placed near P4 master, series resistors before connectors (optional)
  - [ ] GND return paths: Via to ground plane within 2× trace width

- [ ] **Copper Area Utilization:**
  - [ ] Minimum 20% copper on power layers (avoid planes >30% copper void)
  - [ ] Ground plane: Unbroken copper, <100mΩ between any two points

- [ ] **No Acute Angles:** All trace corners ≥45° or radiused
- [ ] **Solder Mask & Silkscreen:**
  - [ ] No mask over vias (except thermal vias under heatsink pads)
  - [ ] Component reference designators on top side
  - [ ] Power rail labels on bottom side (for troubleshooting)
  - [ ] Test point labels
  - [ ] Version/date stamp bottom left corner

---

## 5. Thermal Management

- [ ] **Coral USB Accelerator Thermal:**
  - [ ] Dongle has built-in aluminum heatsink — no PCB thermal design needed
  - [ ] Enclosure must provide clearance around USB-A port for airflow
  - [ ] Verify dongle temperature stays <85°C under sustained 4 TOPS load

- [ ] **ESP32-P4 Thermal:**
  - [ ] Copper area under P4 module (50mm² minimum)
  - [ ] No heatsink required (typical Tj <65°C at 400MHz, <1.5W dissipation)

- [ ] **Voltage Regulator Thermal:**
  - [ ] Copper thermal pads for buck converter ICs (if TO-220 or exposed pad packages)
  - [ ] Thermal via array (10-15 vias per regulator)

- [ ] **Airflow Consideration:** Enclosure design allows natural convection over Coral heatsink

---

## 6. Fab Files Generation

### Gerber & Manufacturing Files

- [ ] **Gerber Outputs (RS-274X format):**
  - [ ] `GKO_MTL.gbrx` – Board outline
  - [ ] `GTO_CMP.gbrx` – Top silkscreen
  - [ ] `GBO_SLD.gbrx` – Bottom silkscreen
  - [ ] `GTS_SLD.gbrx` – Top solder mask
  - [ ] `GBS_SLD.gbrx` – Bottom solder mask
  - [ ] `GTL_PCB.gbrx` – Layer 1 (top signal)
  - [ ] `G2L_PCB.gbrx` – Layer 2 (inner ground)
  - [ ] `G3L_PCB.gbrx` – Layer 3 (inner power)
  - [ ] `G4L_PCB.gbrx` – Layer 4 (inner signal)
  - [ ] `G5L_PCB.gbrx` – Layer 5 (inner ground)
  - [ ] `GBL_PCB.gbrx` – Layer 6 (bottom signal)
  - [ ] `GPT_VIA.gbrx` – Via layer (optional, for inspection)

- [ ] **Drill Files:**
  - [ ] `PTH.drl` – Plated through holes (standard)
  - [ ] `NPTH.drl` – Non-plated through holes (if any mounting holes)
  - [ ] Excellon format, 2:4 notation, inch units

- [ ] **Notes File:**
  - [ ] `FAB_NOTES.txt` – Manufacturing notes:
    - "6-layer PCB, 1.6mm FR-4"
    - "BGA-256 (ECP5-25F), BGA-153 (eMMC), USB-A receptacle (Coral dongle)"
    - "Impedance controlled: 90Ω USB 2.0 HS, 100Ω MIPI differential"
    - "Thermal vias under ECP5 FPGA BGA pad"
    - "No electrical test required (prototype); visual inspection + functional test"

- [ ] **Polarity Check:** Component orientation (0°, 90°, 180°, 270°) marked in schematic

---

## 7. JLCPCB SMT Assembly Order

### PCB Submission

- [ ] **Board Specifications:**
  - [ ] Layers: 6
  - [ ] Thickness: 1.6mm (standard)
  - [ ] Material: FR-4, TG130
  - [ ] Copper weight: 1oz (top/bottom), 0.5oz (inner)
  - [ ] Surface finish: HASL (lead-free) or ENIG (preferred for BGA reliability)
  - [ ] Solder mask color: Green (standard, for visibility)
  - [ ] Silkscreen: White

- [ ] **Assembly Service:**
  - [ ] Standard turnaround (5-7 business days)
  - [ ] BGA assembly capability confirmed (ECP5-25F BGA-256, eMMC BGA-153)
  - [ ] SMT stencil included (0.125mm thickness, laser cut)

### Component Placement & Soldering

- [ ] **BGA Assembly Order:**
  1. Reflow stencil application (solder paste)
  2. Pick & place: passive components (resistors, capacitors) first
  3. Pick & place: BGAs (ECP5-25F, eMMC) → reflow oven → inspect X-ray for voids
  4. Hand-place connectors (USB-C, debug headers)
  5. Wave solder (if any through-hole components)

- [ ] **Reflow Profile:**
  - [ ] Peak temperature: 250°C (SAC305 solder, lead-free)
  - [ ] Time above 217°C: 40–60 seconds
  - [ ] Ramp rate: 3–5°C/sec

- [ ] **X-Ray Inspection:** Confirm no BGA solder bridges or voids (spec: <10% void area per IPC-A-610)

- [ ] **Post-Assembly:**
  - [ ] Plug in Coral USB Accelerator dongle to USB-A receptacle
  - [ ] Verify USB enumeration before closing enclosure

---

## 8. Component Order

### Bill of Materials (BoM)

**Suppliers:** Digi-Key, Mouser, LCSC (JLCPCB integrated), or local distributors

**Critical Long-Lead Items (order immediately):**
- [ ] ESP32-P4 module or SoM (lead time: 4-6 weeks if custom procurement)
- [ ] Lattice ECP5-25F BGA-256 (Digi-Key, 2-4 weeks)

**External Accessories (not on PCB — order separately):**
- [ ] Google Coral USB Accelerator dongle (Google Store or Amazon, 1-2 weeks)

**Standard Components (1-2 week lead time):**
- [ ] HUSB238 USB PD controller (or alternative)
- [ ] Dual INMP441 MEMS microphones + MAX98357A I2S amplifier
- [ ] eMMC storage (Samsung KLM32GOEM, 32GB)
- [ ] Buck converter TPS563200 (12V/9V → 5V @ 3A)
- [ ] Decoupling capacitors (0.1µF × 100+, 10µF × 20+)
- [ ] Electrolytic capacitors (100µF, 22µF bulk)
- [ ] Resistors (standard values: 10k, 4.7k, 1k, 100Ω)

**Mechanical/Thermal:**
- [ ] Small heatsink for ECP5 FPGA if needed (~15×15mm aluminum)
- [ ] Thermal interface pads for voltage regulators
- [ ] USB-C connector (Type-C receptacle, high-current rated)
- [ ] Header pins (2.54mm pitch, 1×2 for debug, 1×4 for JTAG)
- [ ] M3 standoffs & screws (if enclosure-mounted)

**Spares:** Order 20% extra of all components, especially BGAs

---

## 9. Assembly & Test Phase

### Pre-Assembly Verification

- [ ] **Fab Quality Check:**
  - [ ] Receive PCB panels, inspect for solder mask defects, traces shorts (visual)
  - [ ] Measure board thickness (1.6mm ±0.2mm)
  - [ ] Test continuity on power rails (multimeter)
  - [ ] No visible copper shorts or mask-over-traces issues

- [ ] **Component Kit Verification:**
  - [ ] Count all components against BoM (especially BGAs)
  - [ ] Date codes checked (no parts >2 years old)
  - [ ] Storage conditions: dry bag, silica gel for moisture-sensitive devices (IPC Level 2A)

### Assembly Process

- [ ] **Pre-Reflow:**
  - [ ] Stencil alignment (vision system or manual)
  - [ ] Solder paste application (squeegee speed: 10–20mm/sec)
  - [ ] Visual inspection: paste coverage >75% of pad area

- [ ] **Reflow Oven:**
  - [ ] Profile recorded (temperature logger inside oven chamber)
  - [ ] Reflow time: 8–10 minutes total, peak at 250°C for 40–60 sec
  - [ ] Cool to <50°C before board handling

- [ ] **Post-Reflow Inspection:**
  - [ ] Visual: solder joints shiny, no bridges, no cold solder (dull, blobby)
  - [ ] X-ray: BGA voids <10%, no solder bridges
  - [ ] Continuity test: power rails isolated from GND, all signals present

### Boot Sequence & Functional Test

**Test Order (sequential, halt on failure):**

1. **Power Supply Test**
   - [ ] Plug in USB-C PD (5V 3A input)
   - [ ] Measure rail voltages: 5V (±0.2V), 3.3V (±0.1V), 1.8V (±0.1V), 1.1V (±0.1V)
   - [ ] No smoke, no thermal runaway

2. **ESP32-P4 Flash & Boot**
   - [ ] Connect UART debug header (TX/RX/GND)
   - [ ] Power cycle, observe boot messages in serial console
   - [ ] Flash factory firmware (bootloader + app) via UART
   - [ ] Serial output: `ESP-IDF boot → ... → ready for input`
   - [ ] GPIO control test: toggle LED GPIO via uart command

3. **ESP32-C6 Flash & Boot**
   - [ ] If C6 present: flash WiFi firmware
   - [ ] Verify C6 responds to I2C or SPI commands from P4

4. **FPGA Bitstream Load**
   - [ ] P4 loads ECP5 bitstream via SPI (from flash)
   - [ ] FPGA configures: ~100ms, DONE pin goes high
   - [ ] Test FPGA GPIO: write/read register via SPI interface

5. **Coral TPU Verification**
   - [ ] USB 2.0 HS host detection: P4 sees Coral dongle as USB device
   - [ ] Coral firmware version query (via USB protocol)
   - [ ] Load minimal inference model (e.g., mobilenet_v2 classification)
   - [ ] Run inference on test image, verify latency <100ms

6. **Audio I2S Interface**
   - [ ] FPGA generates I2S test pattern (clock + sync)
   - [ ] MAX98357A receives I2S pattern, outputs test tone to speaker
   - [ ] Listen for consistent 1kHz tone (or measure with oscilloscope)
   - [ ] ADC loopback: record input signal via P4, verify amplitude/frequency

7. **I2C Sensor Bus**
   - [ ] If sensors present (accelerometer, temp, light): scan I2C bus
   - [ ] Read sensor ID registers, verify addresses
   - [ ] Thermal test: measure temperature sensor reading vs. ambient

8. **Full Pipeline Test**
   - [ ] P4 orchestrates: read audio in → FPGA DSP → Coral inference → output via DAC
   - [ ] End-to-end latency measured (<200ms target)
   - [ ] Coral inference result printed to serial console

9. **Environmental Stress Test** (if production intent)
   - [ ] Run inference loop for 1 hour, monitor temperatures
   - [ ] Coral heatsink temperature <85°C
   - [ ] No USB disconnects, I2S underruns, or watchdog resets

### Test Report Template

```
Icarus v2.0 Prototype Test Report
Board Serial: ICR-001-001
Date: 2026-03-XX
Tester: [Name]

RESULTS:
□ Power Supply: PASS (5V=5.02V, 3.3V=3.31V, 1.8V=1.81V, 1.2V=1.19V)
□ P4 Boot: PASS (serial output observed)
□ C6 Boot: PASS (responds to I2C)
□ FPGA Config: PASS (DONE=High, 95ms load time)
□ Coral USB: PASS (dongle enumerated as Google Edge TPU via USB 2.0 HS)
□ Audio I2S: PASS (INMP441 mics + MAX98357A amp, 1kHz tone heard)
□ I2C Bus: PASS (BME280, BH1750, MPU6050, INA219 found)
□ E-Ink Display: PASS (SPI init successful, display refreshes)
□ Thermal: PASS (Coral heatsink 68°C @ 50% load)

ISSUES: None
SIGN-OFF: ✓ Ready for EVT (Engineering Validation Test)
```

---

## 10. Final Pre-Production Tasks

- [ ] **Hardware Documentation:**
  - [ ] Schematic PDF (annotated with test points, signal integrity notes)
  - [ ] PCB layout image (top/bottom layers)
  - [ ] BoM with LCSC part numbers and prices
  - [ ] Assembly instructions (thermal interface application, heatsink mounting)
  - [ ] Test procedure document (with pass/fail criteria)

- [ ] **Firmware Readiness:**
  - [ ] ESP-IDF boot code (P4) tested on actual hardware
  - [ ] FPGA bitstream (ECP5) loaded successfully, DSP pipeline functional
  - [ ] Coral TensorFlow Lite runtime integrated, sample inference working

- [ ] **Compliance & Safety (if applicable):**
  - [ ] FCC Part 15 EMI pre-test (if for consumer use; may skip for prototype)
  - [ ] USB PD compliance verified (HUSB238 datasheet requirements met)

- [ ] **Cost & Yield Analysis:**
  - [ ] Component cost verified: <$90 (target)
  - [ ] PCB fab + assembly cost: JLCPCB quote captured
  - [ ] Total BOM cost per unit documented

- [ ] **Design Freeze:**
  - [ ] All ADRs (ADR-003, ADR-004, ADR-005) finalized
  - [ ] Schematic released as version 1.0
  - [ ] PCB layout released as version 1.0
  - [ ] Git commit tag: `icarus-v2.0-hw-rev1`

---

## Sign-Off

**Hardware Lead:** ___________________________  
**Date:** ___________________________

**Firmware Lead:** ___________________________  
**Date:** ___________________________

**Approval:** ___________________________  
**Date:** ___________________________

---

**Next Phase:** EVT (Engineering Validation Test) board production and full system integration.
