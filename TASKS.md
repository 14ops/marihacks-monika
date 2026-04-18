# Icarus v2.0 Tasks

## Active

### PCB Routing & Fabrication (CRITICAL PATH)
- [x] Place expansion headers (J5, J7, J6) – 2× PMOD + RPi header
- [ ] Route remaining ~234 unrouted nets (manual + OrthoRoute) — **DUE: April 10**
- [ ] Complete final DRC pass + impedance verification
- [ ] Generate Gerber files for JLCPCB
- [ ] Submit Gerber + BOM + CPL to JLCPCB — **DUE: April 25**

### BOM Verification
- [ ] Verify LCSC stock for all SMD parts (JLCPCB assembly compatibility)
- [ ] Identify lead times for Coral TPU and ECP5
- [ ] Order backup components for critical parts
- [ ] Order non-JLCPCB parts (Coral TPU, speaker, camera, battery, connectors)

### Firmware Port (can start in parallel)
- [ ] Port ESP32-P4 firmware from Python/OPi5 to ESP-IDF C
- [ ] ESP32-C6 WiFi companion firmware (ESP-IDF)

## Upcoming (after PCB ordered)

### FPGA
- [ ] Yosys + nextpnr toolchain setup
- [ ] ECP5 audio DSP bitstream (SPI slave, I2S, noise cancel, beamforming)

### Coral TPU
- [ ] TFLite model compilation with Edge TPU compiler
- [ ] Wake word model ("Hey Monika")
- [ ] Micro-whisper STT model

### Display & Emotion
- [ ] E-Ink display driver + GUI rendering
- [ ] Emotion sprite set (8 emotions, stored on eMMC)
- [ ] LED ring emotion mapping

### Enclosure
- [ ] Design in FreeCAD/OnShape (E-Ink window, speaker grille, USB-C, vents)
- [ ] Export STEP + STL

## Blocked

### Build & Assembly (blocked on PCB arrival ~May 10)
- [ ] Inspect assembled boards, X-ray BGA
- [ ] Power-on smoke test
- [ ] Flash all processors
- [ ] Full system bringup

### Constellation Web UI (Phase 4, lower priority)
- [ ] FastAPI backend + WebSocket streaming
- [ ] Star-field constellation visualizer
- [ ] Browser voice interface

## Someday (Stretch)
- [ ] BNN accelerator on FPGA
- [ ] Custom Monika voice (Piper TTS)
- [ ] Mobile companion app (BLE)
- [ ] Demo video for Stasis submission

## Deadlines

| Date | Milestone |
|------|-----------|
| April 1 | Schematics complete, ERC pass (DONE) |
| April 10 | PCB layout complete, DRC pass, Gerbers |
| April 15 | Firmware alpha (P4 boots, C6 WiFi, Coral enumerates) |
| April 25 | ORDER PCBs from JLCPCB |
| May 10 | Boards arrive, bringup starts |
| May 15-18 | STASIS HACKATHON DEADLINE |