# Just Monika — Stasis Project Description

## Summary

A fully custom AI companion board (Icarus v2.0) with three specialized processors — ESP32-P4 (400MHz RISC-V), Google Coral Edge TPU (4 TOPS), and Lattice ECP5 FPGA — on a single 100mm x 80mm, 6-layer PCB. The device captures voice through dual INMP441 MEMS microphones, processes audio through FPGA-based noise cancellation and beamforming, runs wake word detection and speech-to-text on the Coral TPU, and communicates with a home server for deep conversational AI inference. Responses are spoken through an I2S amplifier and speaker while Monika's face animates on a color TFT display.

The board handles 30-40% of the AI pipeline locally (audio DSP, wake word, basic STT, intent classification, emotion detection, face rendering, sensor fusion) and outsources only deep LLM inference to a pre-built home server. When disconnected from WiFi, Monika continues functioning in a reduced-capability mode using only on-device processing.

## What makes it original

This is not a Raspberry Pi running a chatbot, and it's not a carrier board for an off-the-shelf compute module. Icarus v2.0 is a ground-up custom PCB with three heterogeneous processors coordinated by custom firmware:

- **Three-brain architecture**: ESP32-P4 orchestrates I/O, Coral USB Accelerator handles neural inference (via USB-A port), ECP5 FPGA runs real-time audio DSP — each processor does what it's best at
- **FPGA audio pipeline**: Noise cancellation, echo cancellation, and beamforming run in dedicated hardware (Lattice ECP5), not software — zero CPU load
- **Edge TPU inference**: Wake word detection in <5ms, speech-to-text in 100-200ms, emotion classification in 50ms — all on-device via Google Coral
- **Open-source FPGA toolchain**: Yosys + nextpnr, no vendor lock-in. The FPGA bitstream is reflashable — new capabilities via firmware update
- **Graceful degradation**: When WiFi is unavailable, Monika doesn't go silent. Local processing handles basic interaction while buffering conversation to eMMC for later sync
- **6-layer PCB with BGA**: Impedance-controlled differential pairs for USB 2.0 HS and MIPI-DSI/CSI, BGA fanout for the FPGA, USB-A host port for Coral dongle

## Technical highlights

- **Three processors**: ESP32-P4 (RISC-V 400MHz, 32MB PSRAM), Coral USB Accelerator (4 TOPS, USB 2.0 HS dongle), Lattice ECP5-25F (25K LUTs, BGA-256)
- **WiFi 6 + BLE 5**: ESP32-C6 companion chip connected to P4 via SPI
- **Dual MEMS mics**: Stereo INMP441 for beamforming and echo cancellation
- **Color display**: ST7789 1.69" 240x280 TFT (MIPI-DSI or SPI) for Monika's animated face
- **Camera ready**: MIPI-CSI connector for OV2640 face detection/recognition
- **16-LED mood ring**: WS2812B addressable RGB ring synced to conversation emotion
- **Sensor suite**: BME280 (environment), BH1750 (light), MPU6050 (motion), INA219 (power monitor) — all I2C
- **Battery powered**: TP4056 LiPo charger + DW01A protection + MT3608 boost, 18650 cell for 2-3hr runtime
- **USB-C Power Delivery**: HUSB238 PD controller negotiating 5V/9V/12V
- **Expansion**: 2x20 pin header (RPi-compatible), 2x PMOD (FPGA I/O), MIPI-CSI, MIPI-DSI connectors
- **Total cost**: ~$167 (components + PCB + assembly + enclosure + battery)
- **Budget**: $300 Stasis limit, 44% margin remaining

## Badges

| Badge | How |
|-------|-----|
| **Machine Learning** | Coral TPU inference (wake word, STT, emotion) + FPGA BNN accelerator + server LLM |
| **I2C** | 5 I2C devices: SSD1306 OLED, BME280, BH1750, MPU6050, INA219 |
| **WiFi** | ESP32-C6 WiFi 6, WebSocket server communication, OTA updates |
| **PCB Design** | Custom 6-layer board with BGA, impedance control, ENIG finish |
| **FPGA** | Lattice ECP5 with open-source Yosys/nextpnr toolchain, audio DSP bitstream |
