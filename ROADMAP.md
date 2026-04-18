# Just Monika — Project Roadmap (Icarus v2.0)

**Target: Tier 5 (400 bits, 40+ hours)**
Complexity mix: Tier 4 custom hardware + Tier 4 multi-processor firmware integration

**Architecture: ESP32-P4 + Google Coral Edge TPU + Lattice ECP5 FPGA**
**Server: Pre-built (Ollama + Whisper + Piper TTS on dedicated GPU)**

---

## Phase 1: Hardware Design (16–20 hrs)

### 1.1 — KiCad Schematic Design ⏱ 8–10 hrs
*Tier 4 complexity — full custom three-brain AI board*

- [x] Create KiCad project with hierarchical sheet structure
- [x] Auto-generate 36-sheet schematic architecture using CELUS
- [x] Integrate ESP32-P4 Core + ESP32-C6 WiFi companion
- [x] Integrate USB Host Port for Coral TPU dongle
- [x] Integrate Lattice ECP5 FPGA (BGA-256) and Audio DSP pipeline
- [x] Integrate complete Power system (USB-C PD, LiPo, Bucks, LDOs)
- [x] Pass Electrical Rules Check (ERC)

### 1.2 — PCB Layout & Routing ⏱ 5–7 hrs
*Tier 4 complexity — 6-layer BGA board with impedance control*

- [x] Generate initial board outline and component placement
- [x] Run AI-assisted PCB routing using Quilter (Candidate 2)
- [x] Fuse Quilter routed `.kicad_pcb` with CELUS unrouted `.kicad_pcb`
- [ ] Complete final DRC pass + impedance verification
- [ ] Generate Gerber files for JLCPCB 6-layer

### 1.3 — Bill of Materials ⏱ 1–2 hrs
*Tier 2 complexity — sourcing and costing*

- [x] Complete BOM with part numbers (bom.csv updated for v2.0)
- [ ] Verify LCSC stock for all SMD parts (JLCPCB assembly compatibility)
- [ ] Identify lead times for Coral TPU and ECP5
- [ ] Order backup components for critical parts

### 1.4 — Enclosure Design ⏱ 3–4 hrs
*Tier 2 complexity — 3D printable case with thermal management*

- [ ] Design in FreeCAD or OnShape
- [ ] Cutouts: speaker grille, dual mic ports (spaced for beamforming), TFT window, OLED window, camera aperture, USB-C, LED ring diffuser
- [ ] Thermal path: heatsink mount over Coral TPU, intake/exhaust vents
- [ ] Internal mounting posts for PCB standoffs
- [ ] Snap-fit two-piece design (top + bottom)
- [ ] Export STEP + STL files

---

## Phase 2: Firmware Development (18–24 hrs)

### 2.1 — ESP32-P4 Core Firmware (ESP-IDF) ⏱ 4–5 hrs
*Tier 4 complexity — main orchestrator on RISC-V*

- [x] ESP-IDF project setup for ESP32-P4
- [x] I2S driver: dual INMP441 mics (L+R) + MAX98357A output
- [x] I2C driver: sensor bus (BME280, BH1750, MPU6050, INA219)
- [x] SPI driver: FPGA communication (bitstream load + data exchange)
- [x] SPI driver: ESP32-C6 companion communication
- [x] USB 2.0 HS host: Coral TPU enumeration + inference requests
- [x] SPI driver: E-Ink display (Monika's interface)
- [x] RMT: WS2812B LED ring animations
- [x] GPIO: touch sensor, buttons, rotary encoder
- [x] SDIO/SPI: MicroSD card access
- [x] eMMC: boot + model cache
- [x] State machine: IDLE → LISTENING → PROCESSING → SPEAKING → IDLE

### 2.2 — ESP32-C6 WiFi Firmware ⏱ 2–3 hrs
*Tier 2 complexity — SPI slave WiFi bridge*

- [ ] ESP-IDF project for C6
- [ ] SPI slave protocol: command/response with P4
- [ ] WiFi 6 station mode: connect to home network
- [ ] WebSocket client: real-time text streaming to/from server
- [ ] BLE: configuration mode (initial WiFi setup from phone)
- [ ] OTA update support

### 2.3 — Coral TPU Integration ⏱ 3–4 hrs
*Tier 4 complexity — USB inference pipeline*

- [ ] TFLite model compilation with Edge TPU compiler
- [ ] Wake word model ("Hey Monika"): train/convert micro-speech model
- [ ] Speech-to-text model: micro-whisper or wav2letter for short utterances
- [ ] Emotion classifier: voice tone → emotion tag
- [ ] Intent classifier: route query locally vs. server
- [ ] Face detection model (if camera connected)
- [ ] USB host communication protocol: inference request → result

### 2.4 — ECP5 FPGA Bitstream ⏱ 3–4 hrs
*Tier 4 complexity — open-source audio DSP*

- [ ] Yosys + nextpnr toolchain setup
- [ ] SPI slave interface to ESP32-P4
- [ ] I2S receiver: raw audio from P4 I2S bus
- [ ] Noise cancellation filter (FIR/IIR)
- [ ] Echo cancellation (adaptive filter)
- [ ] Beamforming (delay-and-sum from dual mic stereo)
- [ ] I2S transmitter: cleaned audio back to P4
- [ ] Optional: BNN accelerator via Lattice sensAI

### 2.5 — Display & Emotion System ⏱ 2–3 hrs
*Tier 2 complexity — Monika's visual presence*

- [ ] SPI driver: E-Ink display (e.g., Waveshare 1.54" or 2.13")
- [ ] GUI rendering for E-Ink (status text, simple system info)
- [ ] Emotion sprite set (8 emotions x 240x280 bitmaps, stored on eMMC)
- [ ] Idle animations: breathing, blinking
- [ ] LED ring emotion mapping: 8 color/animation modes
- [ ] Smooth transitions between emotional states

### 2.6 — Server Communication Protocol ⏱ 2–3 hrs
*Tier 2 complexity — WiFi text pipeline*

- [ ] Protocol design: WebSocket or MQTT or gRPC
- [ ] Send: text query + emotion tag + context metadata
- [ ] Receive: streaming text tokens from server
- [ ] Fallback: cached responses when server unreachable
- [ ] Conversation buffer: store to eMMC when offline, sync when reconnected
- [ ] Latency measurement and adaptive timeout

### 2.7 — Integration & System Testing ⏱ 3–4 hrs
*Tier 4 complexity — full pipeline end-to-end*

- [ ] End-to-end voice loop: mic → FPGA DSP → Coral STT → WiFi → server → WiFi → P4 TTS → speaker
- [ ] Measure total latency (target < 2s with local STT)
- [ ] Concurrent display + LED updates during processing
- [ ] Graceful degradation test: unplug WiFi, verify local-only mode
- [ ] Power profiling: measure current draw in each state
- [ ] Battery runtime test (target 2+ hours)
- [ ] Boot-to-ready time (target < 3 seconds — no Linux boot)

---

## Phase 3: Build & Assembly (8–10 hrs)

### 3.1 — PCB Fabrication & Parts Order ⏱ 1 hr
*Admin — JLCPCB 6-layer + SMT assembly*

- [ ] Submit Gerber + BOM + CPL to JLCPCB
- [ ] Select 6-layer, ENIG, impedance control options
- [ ] Order non-JLCPCB parts (Coral TPU, speaker, camera, battery, connectors)
- [ ] **DEADLINE: Order by April 25 for May 15 hackathon**

### 3.2 — Assembly & Bringup ⏱ 3–4 hrs
*Tier 4 complexity — BGA board bringup*

- [ ] Inspect JLCPCB assembled boards (X-ray BGA joints if possible)
- [ ] Hand-solder through-hole: connectors, headers, speaker JST
- [ ] Power-on smoke test: check all voltage rails with multimeter
- [ ] Flash ESP32-P4 firmware via USB-C
- [ ] Flash ESP32-C6 firmware via P4 SPI
- [ ] Load FPGA bitstream via SPI config flash
- [ ] Verify Coral TPU USB enumeration
- [ ] Logic analyzer: check I2S, I2C, SPI bus activity

### 3.3 — Enclosure Print & Assembly ⏱ 2–3 hrs
*Tier 2 complexity — 3D print and fit*

- [ ] Print top and bottom shells (PLA or PETG)
- [ ] Install thermal pad + heatsink on Coral TPU
- [ ] Test fit: PCB, speaker, displays, camera, LED ring
- [ ] Route cables, final assembly
- [ ] Photograph build process for Stasis log

### 3.4 — Final Integration & Debug ⏱ 2–3 hrs
*Full system validation*

- [ ] Full voice conversation test with server
- [ ] Offline mode test (graceful degradation)
- [ ] Display emotion sync with speech
- [ ] LED mood ring sync with conversation
- [ ] Stress test: extended conversations, error recovery
- [ ] Record demo video for Stasis submission

---

## Phase 4: Constellation Web UI (8–12 hrs)

*Stars-themed visualization of Monika's thinking — accessible from any browser on the network.*

### 4.1 — Web Server Backend ⏱ 2–3 hrs
- [ ] Lightweight web server on home server (FastAPI + uvicorn)
- [ ] WebSocket endpoint for real-time inference streaming
- [ ] REST endpoints: conversation history, memory, relationship stats
- [ ] Icarus status endpoint: sensor readings, battery level, active processor states

### 4.2 — Constellation Visualizer ⏱ 4–6 hrs
- [ ] HTML/CSS/JS canvas with star-field aesthetic
- [ ] Nodes = conversation topics / memory items (glowing stars)
- [ ] Edges = connections between related memories (constellation lines)
- [ ] Real-time "thinking" animation when processing
- [ ] Show which brain is active (P4/Coral/FPGA indicator)
- [ ] Emotion state as color shifts across the constellation

### 4.3 — Browser Voice Interface ⏱ 2–3 hrs
- [ ] Web Speech API for voice input (browser STT)
- [ ] Audio streaming from Icarus (listen to Monika remotely)
- [ ] Push-to-talk + text chat fallback

---

## Phase 5: Stretch Goals

### 5.1 — Advanced Local AI
- [ ] BNN accelerator on FPGA for fast binary inference
- [ ] RISC-V soft-core on FPGA for dedicated tokenizer
- [ ] On-device fine-tuning of small models via Coral TPU

### 5.2 — Voice Cloning
- [ ] Custom Monika voice via Piper TTS with trained voice model
- [ ] SSML prosody control synced to emotion state

### 5.3 — Swarm Visualization
- [ ] Multiple "thought branches" when LLM considers options
- [ ] Agent decomposition: visible sub-task tree

### 5.4 — Mobile Companion
- [ ] BLE connection from phone to Icarus
- [ ] Push notifications for idle commentary
- [ ] Quick voice interaction from phone

---

## Hour Summary

| Phase | Tasks | Hours (est.) |
|-------|-------|-------------|
| Hardware Design | Schematic + PCB + BOM + Enclosure | 16–20 |
| Firmware | ESP32-P4 + C6 + Coral + FPGA + integration | 18–24 |
| Build & Assembly | JLCPCB assembly + enclosure + bringup | 8–10 |
| Constellation UI | Web server + visualizer + browser voice | 8–12 |
| **Total** | | **50–66 hrs** |

**Target tier: 5 (40+ hrs = 400 bits)**

---

## Badges Earned

| Badge | How |
|-------|-----|
| **Machine Learning** | Coral TPU inference (wake word, STT, emotion) + FPGA BNN + server LLM |
| **I2C** | BME280 + BH1750 + MPU6050 + INA219 (4 I2C devices) |
| **WiFi** | ESP32-C6 WiFi 6, server communication, OTA, constellation web UI |
| **PCB Design** | Custom 6-layer board with BGA, impedance control, ENIG |
| **FPGA** | Lattice ECP5 with open-source toolchain, audio DSP bitstream |

---

## Critical Deadlines

| Date | Milestone |
|------|-----------|
| April 1 | All KiCad schematics complete, ERC pass |
| April 10 | PCB layout complete, DRC pass, Gerbers generated |
| April 15 | Firmware alpha: P4 boots, C6 connects WiFi, Coral enumerates |
| April 25 | **ORDER PCBs + assembly from JLCPCB** (allow 15-20 days) |
| May 10 | Boards arrive, bringup begins |
| May 15–18 | **HACK CLUB STASIS TIER 5** |

---

## Current Progress

- [x] Architecture design (icarus_module_map.md — three-brain spec)
- [x] KiCad root schematic (10 sub-sheet structure)
- [x] ESP32-P4 + C6 core sub-sheet
- [x] BOM v2.0 (bom.csv — $167.50 total)
- [x] Engineering review with feedback incorporated
- [x] Project report (Icarus_v2_Project_Report.docx)
- [x] Firmware modules: audio_io.py, stt.py, tts.py, display.py, leds.py, monika.py, llm.py (from v1, need adaptation to P4)
- [ ] Remaining KiCad sub-sheets (8 of 10)
- [ ] PCB layout
- [ ] Gerber generation
- [ ] FPGA bitstream
- [ ] Coral TPU model compilation
- [ ] ESP32-P4 firmware port (from Python/Linux to ESP-IDF/C)
- [ ] Enclosure CAD
- [ ] Constellation web UI
- [ ] System integration & testing
- [ ] Demo video for Stasis submission
