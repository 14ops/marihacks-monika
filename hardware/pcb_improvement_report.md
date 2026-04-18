# PCB Improvement Plan

Based on the architectural discussions in the `convos` directory, the following improvements are proposed to optimize the "Just Monika" Custom PCB for performance, manufacturability, and cost.

## 1. GPIO Muxing & Signal Integrity
**Problem**: The current design considers using an analog mux to allow the PMOD pins to be driven by either the primary compute module (ESP32-P4) or the FPGA. As noted in the conversation, this approach "adds mux ICs, routing complexity, and potential signal integrity issues," further straining a tight GPIO budget.
**Solution**: Remove the analog mux and permanently dedicate the peripheral PMOD headers directly to the FPGA.
**Expected Benefits**: This eliminates signal integrity risks, simplifies the high-speed routing, reduces the BOM cost (fewer ICs), and physically enforces the modular boundary between the core CPU and the FPGA DSP.

## 2. Coral Edge TPU Maintainability
**Problem**: The Coral Edge TPU is currently considered to be "Soldered directly to PCB." While this provides a smaller footprint and uses the native USB 2.0 HS lines, it makes the expensive TPU "Harder to replace if faulty."
**Solution**: Transition from a direct-solder IC footprint to an M.2 A+E socket or an internal USB header designed for the accelerator dongle.
**Expected Benefits**: Maintains modularity by allowing the TPU to be hot-swapped or easily replaced during hardware debugging without requiring specialized reflow equipment.

## 3. Power Tree Optimization
**Problem**: The board incorporates battery management ICs (TP4056, DW01A, MT3608) which add unnecessary complexity for the initial Stasis hardware demo.
**Solution**: Adopt a "USB-C powered only" architecture for the current revision.
**Expected Benefits**: Stripping the battery management ICs will "simplify the power tree significantly," freeing up board space and reducing prototype assembly risk. Battery support can be safely deferred to v2.1.

## 4. Audio Isolation
**Problem**: The AI companion requires "power management and filtering for clean audio", meaning digital switching noise could contaminate voice STT/TTS loops.
**Solution**: Ensure strict physical separation of the analog and digital ground planes near the I2S MEMS mic and DAC components.
**Expected Benefits**: Guarantees clean audio transcription thresholds (Whisper) and pristine voice output (Edge-TTS) without digital bleed from the high-speed CPU/NPU buses.
