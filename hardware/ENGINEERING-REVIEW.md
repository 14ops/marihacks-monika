# ENGINEERING REVIEW: Icarus v2.0 — Full Custom AI Companion Board
## Project: Just Monika AI Companion

**Document Version:** 2.0
**Date:** 2026-03-15
**Status:** Pre-Fabrication Review (Schematic Phase)
**Architecture:** ESP32-P4 + Google Coral Edge TPU + Lattice ECP5 FPGA

---

## EXECUTIVE SUMMARY

Icarus v2.0 is a ground-up custom PCB replacing the original Orange Pi CM5 carrier board design. It integrates three specialized processors — an ESP32-P4 (400MHz RISC-V orchestrator), Google Coral Edge TPU (4 TOPS neural inference), and Lattice ECP5 FPGA (open-source audio DSP + BNN accelerator) — onto a single 100mm × 80mm, 6-layer board.

This review identifies critical design considerations, risks, and mitigations based on the v2.0 architecture specification (icarus_module_map.md) and external engineering feedback.

**Overall Assessment:** Architecture is ambitious but well-structured. The three-brain approach is sound — each processor handles what it's best at. Key risks are timeline (6-layer BGA board for a May hackathon), ESP32-P4 driver maturity, and Coral TPU supply chain. With careful scheduling and contingency planning, the design is viable.

---

## RESOLVED ISSUES (from v1.0 review)

These issues from the original CM5 carrier board review are **no longer applicable** due to the architecture change:

### ~~CR-0: I2S Voltage Mismatch~~ — RESOLVED
**Original:** RK3588S operates at 1.8V I2S; INMP441 outputs at 3.3V. Required level shifters.
**v2.0 Status:** ESP32-P4 I2S operates at 3.3V natively. INMP441 at 3.3V. No voltage mismatch. No level shifters needed.

### ~~CR-1: Power Budget~~ — RESOLVED
**Original:** CM5 system drew ~4.4A, exceeding standard USB-C 3A limit.
**v2.0 Status:** Total system power estimated at 3-5W (vs. CM5's 8-15W). HUSB238 USB-C PD controller negotiates 5V/9V/12V. Peak 5V rail draw estimated at 2.5A — within TPS563200 3A capability.

### ~~CR-2: HDMI Signal Integrity~~ — RESOLVED
**Original:** HDMI 2.1 at 12Gbps required precise impedance control.
**v2.0 Status:** No HDMI. Display is MIPI-DSI (lower speed, easier routing) or SPI fallback to ST7789 TFT.

---

## CURRENT CRITICAL ISSUES

### CR-3: BGA Assembly Risk
**Severity:** CRITICAL | **Cost Impact:** None (JLCPCB handles) | **Timeline Impact:** HIGH

**Problem:** The ECP5 FPGA (BGA-256) and eMMC (BGA-153) cannot be hand-soldered. Both require reflow soldering with precise thermal profiles. (Note: Coral TPU is now a USB dongle — no on-board soldering required.)

**Mitigation:**
- Use JLCPCB SMT assembly service for all BGA components
- Verify JLCPCB has ECP5-25F BGA-256 and eMMC BGA-153 in their assembly capability list before PCB order
- Order 2-3 extra bare boards as insurance for rework attempts

### CR-4: ESP32-P4 Driver Maturity
**Severity:** HIGH | **Cost Impact:** None | **Timeline Impact:** MEDIUM

**Problem:** The ESP32-P4 is Espressif's newest chip. ESP-IDF support may have gaps in:
- MIPI-DSI driver (may need to fall back to SPI for TFT display)
- USB 2.0 HS host mode (needed for Coral TPU communication)
- eMMC driver (less common than SD/SPI on ESP32 family)

**Mitigation:**
- Test USB host with a simple USB device before committing to Coral TPU integration
- Keep SPI fallback for ST7789 TFT display (the chip supports both MIPI-DSI and SPI)
- If eMMC driver is problematic, use MicroSD via SDIO as primary storage (already on the board)
- Monitor Espressif GitHub for ESP32-P4 ESP-IDF releases

### CR-5: Coral USB Accelerator Supply Chain
**Severity:** LOW | **Cost Impact:** None | **Timeline Impact:** LOW

**Problem:** Google has been inconsistent with Coral product availability, though the USB Accelerator dongle is the most widely available form factor.

**Mitigation:**
- Check stock on Google Store and Amazon immediately; order early
- The USB dongle form factor is the most common and best-stocked Coral product
- If unavailable: the board's USB-A port can accept other USB neural accelerators (e.g., Intel NCS2) with firmware changes

---

## HIGH PRIORITY IMPROVEMENTS

### HP-1: Audio Power Isolation
**Severity:** HIGH | **Cost:** +$0.50 | **Timeline:** Schematic change only

**Problem:** The INMP441 MEMS microphones are sensitive to power supply noise. The MAX98357A Class D amplifier generates significant switching noise on the 3.3V rail.

**Solution (incorporated into v2.0 spec):**
- Dedicated "clean" 3.3V LDO (AMS1117-3.3, U14B) for both INMP441 microphones
- Ferrite beads (600Ω @ 100MHz) on VDD input to MAX98357A
- Physical board separation: mics on opposite edge from speaker amp
- Separate analog ground pour under mic area, single-point star connection to digital ground

### HP-2: Thermal Management
**Severity:** MEDIUM | **Cost:** +$0.30 | **Timeline:** PCB layout consideration

**Problem:** ECP5 FPGA (up to 1W at full utilization) and voltage regulators need thermal management. Coral TPU is now a USB dongle with built-in heatsink — no PCB thermal design needed for it.

**Solution (incorporated into v2.0 spec):**
- ECP5 BGA thermal pad connected to ground planes via thermal vias
- Adequate copper pour around FPGA on top layer; optional small heatsink
- Enclosure must provide clearance and airflow around Coral USB dongle
- Voltage regulators: copper thermal pads + thermal via arrays

### HP-3: FPGA Configuration Reliability
**Severity:** MEDIUM | **Cost:** None | **Timeline:** Firmware consideration

**Problem:** ECP5 FPGA loads bitstream from SPI flash (W25Q32) on every power-up. Corrupt bitstream = dead FPGA until reflash.

**Solution:**
- Store golden (known-good) bitstream in lower flash region
- Store active bitstream in upper flash region
- ESP32-P4 can reflash FPGA config via SPI if FPGA fails to initialize (watchdog timeout)
- Include JTAG pads on PCB for emergency FPGA programming

---

## MEDIUM PRIORITY IMPROVEMENTS

### MP-1: Streaming Inference Pipeline
The server communication should use token-by-token streaming. As the server generates response tokens, they stream to ESP32-P4 via WebSocket. TTS begins on the first complete sentence while the LLM continues generating. This reduces perceived latency by 50-70%.

### MP-2: Formal State Machine
Implement a proper state machine in ESP32-P4 firmware:
- **IDLE**: Low power, display shows resting face, LED ring dim breathe, Coral TPU listening for wake word
- **LISTENING**: Mics active, FPGA DSP running, display shows attentive face, LED ring blue pulse
- **PROCESSING**: Audio captured, Coral STT running, server query sent, display shows thinking face, LED ring spinning
- **SPEAKING**: TTS playing, display shows speaking face, LED ring matches emotion color
- **OFFLINE**: No WiFi, reduced capability mode, display shows offline indicator

Each state controls: display face, LED pattern, audio routing, power mode, and which processors are active.

### MP-3: Intent Routing
Before sending every query to the server, Coral TPU runs a lightweight intent classifier:
- "What time is it?" → answer locally (ESP32-P4 RTC)
- "Turn off the lights" → handle locally (if smart home integration exists)
- "Good morning" → cached response from eMMC
- "Tell me about quantum computing" → route to server

This reduces server dependency and improves response time for simple interactions.

### MP-4: Battery Runtime Optimization
With all three brains active, estimated power draw is 3-5W. On a 3000mAh 18650 (11.1Wh), that's 2-3 hours.

Optimization strategies:
- Idle mode: only P4 + Coral TPU wake word active, FPGA in sleep, C6 WiFi in power-save. Estimated 0.5-1W = 10+ hours standby
- Listening mode: FPGA wakes for DSP only when speech detected
- ECP5 dynamic clock gating: reduce FPGA clock when DSP not needed

---

## DESIGN VALIDATION CHECKLIST

| Check | Status | Notes |
|-------|--------|-------|
| All voltage domains identified | ✅ | 5V, 3.3V (digital), 3.3V (audio clean), 1.8V, 1.1V |
| Power budget within USB-C PD limits | ✅ | ~3-5W typical, 9V/1A PD profile sufficient |
| No voltage level mismatches | ✅ | All peripherals 3.3V native, FPGA I/O banks 3.3V |
| USB 2.0 HS impedance specified | ✅ | 90Ω differential, matched within 0.1mm |
| MIPI-DSI/CSI impedance specified | ✅ | 100Ω differential, matched within 0.05mm |
| BGA fanout strategy defined | ✅ | Via-in-pad or dog-bone for ECP5 BGA-256 |
| Thermal management plan | ✅ | Coral dongle self-cooled; FPGA thermal vias + copper pour |
| Audio isolation plan | ✅ | Dedicated clean LDO + ferrite beads + physical separation |
| Antenna keepout defined | ✅ | No copper under ESP32-C6 antenna |
| ESD protection on external ports | ✅ | TVS diodes on USB-C and MIPI connectors |
| Decoupling cap strategy | ✅ | 100nF per VDD pin + 10µF bulk per rail |
| Reset/boot mode circuits | ✅ | 10K pull-ups on EN, 100nF caps on boot pins |

---

## RISK MATRIX

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| ESP32-P4 MIPI-DSI driver immature | Medium | Medium | SPI fallback for ST7789 TFT |
| Coral USB Accelerator out of stock | Low | Low | Most available Coral form factor; Intel NCS2 as backup |
| PCB arrives too late for hackathon | Medium | High | Order by April 25; express shipping option |
| BGA soldering defect | Low | High | JLCPCB assembly + order spare boards |
| FPGA bitstream too large for audio DSP | Low | Medium | Start with ECP5-25F (25K LUTs); upgrade to 45F if needed |
| Battery runtime too short | Medium | Low | Power-save modes; USB-C tethered operation as fallback |
| eMMC driver not ready in ESP-IDF | Medium | Low | MicroSD via SDIO as primary storage |
| 6-layer PCB routing too complex | Low | Medium | Hire KiCad freelancer for routing if needed |

---

## DOCUMENT HISTORY

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-03-14 | Original CM5 carrier board review |
| 2.0 | 2026-03-15 | Complete rewrite for Icarus v2.0 three-brain architecture. Resolved all CM5-era issues. Added new v2.0-specific risks and mitigations. Incorporated external engineering review feedback (audio isolation, thermal management, streaming inference, state machine, intent routing). |
