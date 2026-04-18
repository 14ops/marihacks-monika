# Just Monika — Project Status (Ground Truth)

**Last Updated:** 2026-03-28  
**Author:** Automated audit by goose

---

## What This Project Actually Is

**Just Monika** is an AI companion device project combining custom hardware (Icarus v2.0 PCB), embedded firmware (ESP-IDF C for ESP32-P4), a Python-based AI agent swarm, and supporting infrastructure (training pipeline, enclosure, OS design). The companion character is Monika from DDLC, reimagined as a local-first AI that refuses intellectual laziness.

---

## Architecture Summary

### Hardware (Icarus v2.0)
- **3-brain design:** ESP32-P4 (orchestrator) + Coral USB TPU (inference) + Lattice ECP5 FPGA (audio DSP)
- **WiFi companion:** ESP32-C6 via SPI
- **Display:** 2.9" E-Ink (SSD1680, 296×128, SPI) — decided in Journal entry 2026-03-24
- **Audio:** Dual INMP441 MEMS mics + MAX98357A I2S amp
- **LEDs:** 16× WS2812B ring via RMT
- **Sensors:** BME280, BH1750, MPU6050, INA219 (I2C)
- **Power:** USB-C PD (HUSB238) + LiPo battery
- **PCB:** 6-layer, 100×80mm, BGA (ECP5 + eMMC), JLCPCB assembly target

### Firmware (ESP-IDF C)
- **Target:** ESP32-P4 (400MHz RISC-V, 32MB PSRAM)
- **Components:** 14 modules (audio, display, leds, llm_client, personality, emotion, memory, relationship, wifi, stt, tts, sensors, fpga, companion, storage, input, usb_host)
- **LLM:** Ollama HTTP client over WiFi (server-side inference)
- **Personality:** Full port of v1 Python personality system to C (emotion detection, memory, relationship tracking, idle commentary)

### Python AI Swarm (monika/)
- **Architecture:** Multi-agent swarm via Ollama's OpenAI-compatible API
- **Agents:** Monika Persona (main), Reasoning Validator (effort gatekeeper), Emotion Classifier
- **Framework:** Custom lightweight swarm orchestrator (~140 lines)
- **Entry point:** `monika` CLI command via pyproject.toml

### v1 Python Archive (firmware/v1_python_archive/)
- Original implementation for Orange Pi 5 + RK3588S NPU
- Includes RKLLM bindings, ONNX emotion classifier, FAISS semantic memory
- **Status:** Reference only. Not used in v2.

---

## What's Actually Done vs. What's Not

### ✅ Done & Solid
| Component | Status | Quality |
|-----------|--------|---------|
| ARCHITECTURE.md | Complete | Excellent — comprehensive system design |
| ROADMAP.md | Complete | Thorough phase breakdown with hour estimates |
| KiCad schematics (36 sheets) | Complete | Auto-generated via CELUS, ERC passing |
| KiCad PCB layout | Partial | Component placement done, routing incomplete (~234 unrouted nets) |
| ESP-IDF project structure | Complete | Clean component architecture, proper CMakeLists hierarchy |
| Firmware: audio.c | Complete | Full I2S driver with RMS-based VAD, capture/playback |
| Firmware: display.c | Complete | Full SSD1680 E-Ink driver with sprites, text rendering, partial refresh |
| Firmware: leds.c | Complete | WS2812B with 6 animation modes, 9 emotion mappings |
| Firmware: llm_client.c | Complete | Ollama HTTP client with cJSON, conversation history |
| Firmware: personality.c | Complete | Full personality manager with greeting, idle, chat |
| Firmware: emotion.c | Complete | Weighted keyword detection (user + Monika), 7 categories |
| Firmware: memory.c | Complete | NVS-backed facts + exchange ring buffer |
| Firmware: relationship.c | Complete | Affinity tracking, streak days, NVS persistence |
| Firmware: wifi.c | Complete | Standard ESP-IDF STA with event-driven reconnect |
| Firmware: main.c | Complete | Full boot sequence + voice loop + idle task |
| Firmware: hardware.h | Complete | Pin definitions for all peripherals |
| Firmware: Kconfig | Complete | Configurable WiFi, Ollama, LEDs, display, audio |
| Python swarm (monika/) | Complete | Working CLI with 3-agent pipeline |
| Monika personality prompt | Complete | Rich, detailed character definition |
| Training pipeline | Complete | QLoRA fine-tuning + dataset generator |
| Enclosure (OpenSCAD) | Complete | Parametric 2-piece snap-fit case |
| Hardware docs (ADR, handoff, review, fab checklist) | Complete | Professional-grade documentation |

### ⚠️ Stubs / Incomplete
| Component | Status | Notes |
|-----------|--------|-------|
| Firmware: stt.c | **Stub** | Returns empty string. Needs Coral USB host integration |
| Firmware: tts.c | **Stub** | Logs text only. Needs FPGA SPI protocol |
| Firmware: fpga.c | **Stub** | Basic SPI init + exchange. No bitstream, no DSP |
| Firmware: companion.c | **Stub** | Basic SPI init. No WiFi bridge protocol |
| Firmware: storage.c | **Stub** | Empty SDIO init |
| Firmware: input.c | **Stub** | GPIO config only, no event handling |
| Firmware: usb_host.c | **Stub** | Empty USB host init |
| ESP32-C6 firmware | **Not started** | Needs separate ESP-IDF project |
| FPGA bitstream | **Not started** | Needs Yosys + nextpnr, Verilog DSP pipeline |
| Coral TPU models | **Not started** | Need TFLite compilation + Edge TPU conversion |
| MonikaOS | **Not started** | Buildroot config exists as notes only |
| Constellation Web UI | **Not started** | Phase 4, lower priority |
| PCB routing | **Incomplete** | ~234 unrouted nets remaining |
| Gerber generation | **Not done** | Blocked on routing completion |
| Enclosure: E-Ink cutout | **Outdated** | Still has OLED window, needs E-Ink update |

### ❌ Known Bugs (Fixed in this audit)
1. **GPIO pin conflicts** — hardware.h hardcoded pins contradicted Kconfig defaults
2. **SPI2 bus collision** — display.c and fpga.c both initialized SPI2_HOST
3. **Include mismatch** — memory.c included `memory_store.h` but header guard used different name
4. **Stale documentation** — DESIGN-HANDOFF, STASIS_DESCRIPTION, FAB-CHECKLIST still referenced OLED/TFT/MIPI-DSI instead of E-Ink
5. **Enclosure design** — OLED window instead of E-Ink window
6. **French strings** — pipeline.py had French UI strings in an English project
7. **Stale training docs** — finetune.py referenced RKLLM conversion for v1 hardware

---

## Critical Path to Hackathon (May 15-18)

```
NOW ──────── April 10 ──── April 25 ──── May 10 ──── May 15-18
 │              │              │            │            │
 │ Complete     │ Generate     │ Boards     │ Full       │
 │ PCB routing  │ Gerbers,     │ arrive,    │ system     │ STASIS
 │ + DRC pass   │ order from   │ bringup    │ demo       │ DEADLINE
 │              │ JLCPCB       │ begins     │ ready      │
 └──────────────┴──────────────┴────────────┴────────────┘
```

### What Blocks What
- **PCB routing** blocks **Gerber generation** blocks **JLCPCB order** blocks **hardware bringup**
- **STT stub** blocks **end-to-end voice loop** (can test with typed input)
- **TTS stub** blocks **spoken output** (can test with text display)
- **C6 firmware** blocks **WiFi on real hardware** (can test P4 with direct WiFi if available)
- **FPGA bitstream** blocks **audio DSP** (can bypass, send raw audio)

### Minimum Viable Demo (without all stubs complete)
1. ESP32-P4 boots, connects WiFi, shows E-Ink face
2. User types via UART serial (bypass STT)
3. Personality system processes through Ollama
4. Response displayed on E-Ink + LED emotion ring
5. TTS text logged (no audio output yet)

This is achievable with current code + working hardware.

---

## File Organization Assessment

```
✅ Clean:  firmware/esp-idf/     — Well-structured ESP-IDF project
✅ Clean:  monika/               — Proper Python package with agents
✅ Clean:  config/               — Centralized config files
✅ Clean:  hardware/kicad/       — KiCad project with proper structure
⚠️ Messy:  scripts/              — 28 KiCad automation scripts, many one-off
⚠️ Messy:  logs/                 — 36 DRC log files from iterative fixing
⚠️ Messy:  convos/               — Extracted conversation transcripts
⚠️ Messy:  hardware/kicad/       — Multiple backup/restore copies of the project
⚠️ Stale:  archive_docs/         — 4 copies of the roadmap Word doc
❌ Empty:  monika/memory/         — __init__.py only
❌ Empty:  monika/voice/          — __init__.py only
```

---

## Honest Assessment

**The good:** The firmware architecture is genuinely impressive for a solo project. 14 ESP-IDF components with clean headers, proper separation of concerns, and a thoughtful port from Python to C. The personality system (emotion detection, memory, relationship tracking) is complete and well-designed. The Python swarm orchestrator is elegant. Documentation quality is professional-grade.

**The bad:** There's significant drift between documents. The March 24 journal entry decided on E-Ink, but at least 4 documents still reference OLED/TFT/MIPI-DSI. The enclosure still has an OLED window. Pin assignments conflict between hardware.h and Kconfig. Two SPI buses collide. These are the kinds of bugs that would brick the board on first power-up.

**The ugly:** The scripts/ and logs/ directories are graveyards of iterative PCB fixing attempts. The KiCad project has multiple backup copies. The roadmap exists in 4 Word doc revisions. This is natural for active development but makes the project feel messier than it is.

**Bottom line:** The software side is 70-80% complete and high quality. The hardware side is 60% complete with the critical blocker being PCB routing. The integration gap (STT, TTS, FPGA, C6 firmware) is the biggest risk for the hackathon demo.
