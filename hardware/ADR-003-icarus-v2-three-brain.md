# ADR-003: Icarus v2.0 Three-Brain Custom Design

**Status:** Accepted

**Date:** 2026-03-15

**Author:** Icarus Hardware Team

---

## Context

The CM5 carrier board approach (ADR-002) proved economically and technically unfeasible:

- **Cost:** CM5 module alone was $85, plus $40+ for the custom carrier PCB and complex 300-pin B2B connectors
- **Integration:** Dual software stacks (Linux on RK3588S + ESP32 firmware) created maintenance burden
- **Boot Time:** Linux boot exceeded 30 seconds, unacceptable for responsive AI voice assistant
- **Licensing:** RKNN NPU toolkit is proprietary, limiting transparency and customization
- **Scalability:** 4-layer PCB insufficient for mixed-signal design with analog audio, RF, and high-speed interconnects

The team evaluated a complete redesign with commodity components to reduce cost and improve performance.

## Decision

Design **Icarus v2.0** as a unified **6-layer custom PCB** with three specialized processors:

1. **ESP32-P4** (400MHz RISC-V, dual core)
   - Primary orchestrator and real-time control
   - Orchestrates C6, FPGA, and Coral TPU via SPI/I2C/I2S
   - Replaces Linux requirement — instant boot

2. **Google Coral USB Accelerator** (4 TOPS, USB-A dongle)
   - Neural inference accelerator for on-device AI models
   - USB 2.0 HS interface to P4 via on-board USB-A receptacle
   - Self-cooled dongle with built-in heatsink — no PCB thermal design needed

3. **Lattice ECP5 FPGA** (BGA-256, open toolchain)
   - Audio DSP pipeline (real-time I2S processing, interference cancellation)
   - Custom accelerators for signal processing
   - Open-source bitstream (Project Trellis)

4. **ESP32-C6** (WiFi 6 + BLE 5.3 companion)
   - Network offload to reduce P4 radio overhead
   - Bluetooth link layer and WiFi coexistence
   - Optional: firmware update and OTA bridge

---

## Options Considered

**A) Keep CM5 Carrier + Add ESP32-S3 WiFi Module**
- Retain RK3588S, add WiFi 6 via secondary module
- Rejected: Still $85+ CM5, dual stacks, no cost savings, added complexity

**B) ESP32-S3 Modular System**
- Single ESP32-S3 with external peripherals
- Rejected: 240MHz single-core insufficient for real AI; no neural accelerator option

**C) ESP32-P4 + Coral TPU + ECP5 FPGA Unified PCB** ✓ **Selected**
- Single integrated design, open-source, cost-effective, distributed processing
- No Linux, instant responsiveness; open FPGA toolchain

---

## Consequences

### Advantages
- **Cost:** ~$90 total component cost (vs. $85 for CM5 alone) → **40% cheaper full system**
- **Boot Time:** <100ms to operational vs. 30+ seconds with Linux
- **Open Source:** All tools open-source (espressif, Project Trellis, TensorFlow Lite)
- **Performance:** Distributed processing — P4 orchestration + FPGA DSP + Coral inference in parallel
- **Flexibility:** Custom FPGA bitstreams for future audio algorithms
- **Thermal:** Proper thermal management with vias and heatsinking vs. passive CM5 module

### Challenges
- **PCB Complexity:** 6-layer BGA design (ECP5-25F BGA-256, eMMC BGA-153) — Coral is external USB dongle
- **FPGA Toolchain:** ECP5 RISC-V softcore may require custom bit-width work
- **WiFi Offload:** C6 firmware must handle WiFi 6 stack — adds maintenance
- **Testing:** Three-chip validation requires multi-stage boot sequence

### Trade-offs
- Loss of native Linux; gain instant responsiveness and cost savings
- More complex schematic/PCB; gain elimination of proprietary RKNN toolkit

---

## Supersedes

- **ADR-001:** Jetson Nano carrier (abandoned)
- **ADR-002:** RK3588S CM5 carrier board (abandoned)

New ADRs expected for FPGA DSP pipeline (ADR-004) and Coral USB integration (ADR-005).

---

## Implementation Notes

- **Minimum Viable Prototype:** P4 + Coral on dev boards, external FPGA
- **Production Rev 1.0:** Full integrated PCB, JLCPCB assembly for BGA
- **Thermal Design:** Thermal vias under Coral (2x1mm grid, 30 mil via), aluminum heatsink, 1.0W/mK interface material
- **Power Budget:** <6W @ 5V input, USB-C PD with HUSB238 buck-boost controller
