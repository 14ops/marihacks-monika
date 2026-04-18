# CELUS Design Prompt: Icarus v2.0 Core Module

*Copy and paste the following functional block description into the CELUS design platform to generate the schematic and component selection for the Icarus v2.0 Core board.*

***

**Project Name:** Icarus v2.0 Modular AI Companion Core

**Design Rules & Parameters:**
- **Layout:** 6-Layer PCB, Impedance Controlled (90-ohm USB differential, 100-ohm MIPI/SPI if applicable).
- **Power Budget:** 15W max via USB-C PD.
- **Form Factor:** Modular core board with horizontal standardized expansion headers.

**Functional Blocks & Interfaces:**

1. **Power Supply Network (PDN):**
   - **Input:** USB-C receptacle configured as a PD Sink (15W capability) using a dedicated PD controller (e.g., HUSB238).
   - **Main 5V Rail:** Direct from USB-C VBUS, filtered with 4x 100µF bulk capacitors.
   - **3.3V Generation:** High-efficiency Buck Converter (e.g., TPS563200) stepping down 5V to 3.3V (capable of 3A) for MCUs and peripherals.
   - **1.8V Generation:** LDO stepping down 3.3V to 1.8V (for FPGA I/O).
   - **1.1V Generation:** LDO stepping down 3.3V to 1.1V (for FPGA Core).

2. **Main Core Orchestrator:**
   - **MCU:** ESP32-P4 (Espressif module).
   - **Clock:** 40MHz external crystal.
   - **Features:** Hardware strapping pins configured for standard flash boot, EN button with 10k pull-up, BOOT button.
   - **Debug:** FTDI-compatible UART header (TX/RX/GND).

3. **WiFi/BLE Co-Processor:**
   - **MCU:** ESP32-C6 (for WiFi 6 and BLE 5.3 connectivity).
   - **Interface:** Connected to the ESP32-P4 via High-Speed SPI.

4. **Audio DSP Co-Processor (FPGA):**
   - **IC:** Lattice ECP5-25F (BGA-256 package).
   - **Clock:** 50MHz oscillator.
   - **Interface:** Configured as SPI Slave connected to the ESP32-P4 for bitstream loading and command exchange.
   - **Debug:** Standard JTAG header for Lattice programming.

5. **Audio Pipeline:**
   - **Input:** 2x INMP441 MEMS omnidirectional microphones. Connected via I2S to the Lattice ECP5 FPGA (L/R channel separated for stereo beamforming). Powered by a dedicated, filtered 3.3V LDO.
   - **Output:** MAX98357A I2S Class-D amplifier. Connected via I2S natively to the ESP32-P4. Output routed to a 2-pin JST connector for a 4-ohm speaker. Place 600-ohm ferrite beads on the supply line.
   - **Grounding:** Maintain strict physical separation of analog and digital ground planes around the audio components. Use a single-point star ground connection to avoid digital switching noise bleeding into the audio paths.

6. **AI Accelerator Interface:**
   - **Connector:** standard USB-A 2.0 Receptacle intended for a Google Coral USB Accelerator.
   - **Routing:** Connected to the ESP32-P4 USB 2.0 High-Speed Host pins.
   - **Power:** 5V routed directly to the USB-A VBUS pin with 10µF bypass caps.

7. **Data Storage:**
   - **IC:** eMMC 5.1 Memory (e.g., 32GB BGA-153).
   - **Interface:** Connected to the ESP32-P4 via SDIO (CMD, CLK, D0-D3).

8. **Modular Expansion Interfaces (The "Modularity" Requirement):**
   - **Connectors:** Two 2x20-pin female headers (2.54mm pitch) located on opposite edges of the board.
   - **Power Expose:** Expose 5V, 3.3V, and multiple GND pins on the headers.
   - **SPI Bus Expose:** Expose an isolated SPI bus from the ESP32-P4 (MOSI, SCK, CS, DC, RST, BUSY) intended for an external tethered E-Ink Display.
   - **I2C Bus Expose:** Expose an I2C bus from the ESP32-P4 (SDA, SCL) with 4.7k pull-up resistors to 3.3V. Intended for modular environmental sensors.
   - **GPIO Expose:** Expose 4 to 6 general purpose IO pins from the ESP32-P4 for WS2812B LEDs, capacitive touch inputs, and external hardware interrupts.
