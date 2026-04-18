"""
Generate KiCad 9 schematic sheets for ADR-003 v2.0 components.
Creates 7 new .kicad_sch files with proper S-expression format.
"""
import uuid

ICARUS_DIR = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus"

def uid():
    return str(uuid.uuid4())

def make_power_symbol(name, x, y, ref_num):
    """Generate a power symbol (VCC, GND, +3V3, etc.)"""
    return f"""
\t(symbol
\t\t(lib_id "power:{name}")
\t\t(at {x} {y} 0)
\t\t(unit 1)
\t\t(exclude_from_sim no)
\t\t(in_bom yes)
\t\t(on_board yes)
\t\t(dnp no)
\t\t(uuid "{uid()}")
\t\t(property "Reference" "#PWR0{ref_num}"
\t\t\t(at {x} {y-3} 0)
\t\t\t(effects (font (size 1.27 1.27)) (hide yes))
\t\t)
\t\t(property "Value" "{name}"
\t\t\t(at {x} {y+3} 0)
\t\t\t(effects (font (size 1.27 1.27)))
\t\t)
\t\t(property "Footprint" ""
\t\t\t(at 0 0 0)
\t\t\t(effects (font (size 1.27 1.27)) (hide yes))
\t\t)
\t\t(property "Datasheet" ""
\t\t\t(at 0 0 0)
\t\t\t(effects (font (size 1.27 1.27)) (hide yes))
\t\t)
\t\t(pin "1"
\t\t\t(uuid "{uid()}")
\t\t)
\t)"""

def make_label(name, x, y):
    return f"""
\t(label "{name}"
\t\t(at {x} {y} 0)
\t\t(effects
\t\t\t(font (size 1.27 1.27))
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uid()}")
\t)"""

def make_global_label(name, x, y, direction="input"):
    return f"""
\t(global_label "{name}"
\t\t(shape {direction})
\t\t(at {x} {y} 0)
\t\t(effects
\t\t\t(font (size 1.27 1.27))
\t\t\t(justify left)
\t\t)
\t\t(uuid "{uid()}")
\t\t(property "Intersheetref" "${{INTERSHEET_REFS}}"
\t\t\t(at 0 0 0)
\t\t\t(effects (font (size 1.27 1.27)) (hide yes))
\t\t)
\t)"""

def make_text(text, x, y, size=2.54):
    return f"""
\t(text "{text}"
\t\t(exclude_from_sim no)
\t\t(at {x} {y} 0)
\t\t(effects
\t\t\t(font (size {size} {size}))
\t\t\t(justify left bottom)
\t\t)
\t\t(uuid "{uid()}")
\t)"""

def make_wire(x1, y1, x2, y2):
    return f"""
\t(wire
\t\t(pts (xy {x1} {y1}) (xy {x2} {y2}))
\t\t(stroke (width 0) (type default))
\t\t(uuid "{uid()}")
\t)"""

def make_schematic(title, body_content):
    return f"""(kicad_sch
\t(version 20250114)
\t(generator "eeschema")
\t(generator_version "9.0")
\t(uuid "{uid()}")
\t(paper "A3")
\t(title_block
\t\t(title "{title}")
\t\t(date "2026/03/26")
\t\t(rev "2.0")
\t\t(comment 1 "Icarus v2.0 - ADR-003 Three-Brain Architecture")
\t\t(comment 2 "shihabelal14@gmail.com")
\t\t(comment 3 "just-monika")
\t)
\t(lib_symbols)
{body_content}
)
"""

# ============================================================
# SHEET 37: ESP32-P4 Main Processor
# ============================================================
esp32p4_body = ""
esp32p4_body += make_text("ESP32-P4 Main Processor (400MHz RISC-V Dual Core)", 30, 20, 3.81)
esp32p4_body += make_text("U24 - Primary orchestrator for Coral TPU, FPGA, and C6", 30, 28)
esp32p4_body += make_text("--- GPIO Assignments ---", 30, 40)
esp32p4_body += make_text("GPIO2: WS2812B LED Data (RMT)", 35, 48)
esp32p4_body += make_text("GPIO3: TTP223 Touch Sensor", 35, 54)
esp32p4_body += make_text("GPIO4-5: User Buttons", 35, 60)
esp32p4_body += make_text("GPIO6-7: I2C0 SDA/SCL (Sensors)", 35, 66)
esp32p4_body += make_text("GPIO8-9: I2C1 SDA/SCL (Expansion)", 35, 72)
esp32p4_body += make_text("GPIO10-11: Rotary Encoder A/B", 35, 78)
esp32p4_body += make_text("GPIO12-15: I2S0 BCLK/LRCK/SDI/SDO (Audio)", 35, 84)
esp32p4_body += make_text("GPIO16-21: SDIO CMD/CLK/D0-D3 (MicroSD)", 35, 90)
esp32p4_body += make_text("GPIO36-40: SPI2 MOSI/MISO/CLK/CS_FPGA/CS_EMMC", 35, 96)
esp32p4_body += make_text("GPIO41-44: SPI3 MOSI/MISO/CLK/CS_C6", 35, 102)
esp32p4_body += make_text("USB_DP/DN: USB 2.0 HS to Coral TPU", 35, 108)
esp32p4_body += make_text("MIPI-DSI: 3 diff pairs to ST7789 TFT", 35, 114)
esp32p4_body += make_text("MIPI-CSI: 3 diff pairs to OV2640 Camera", 35, 120)

# Global labels for inter-sheet connectivity
esp32p4_body += make_text("--- Power ---", 30, 135)
esp32p4_body += make_global_label("+3V3", 35, 145, "input")
esp32p4_body += make_global_label("GND", 35, 152, "input")
esp32p4_body += make_text("--- Inter-Processor Buses ---", 30, 165)
esp32p4_body += make_global_label("SPI2_MOSI", 35, 175, "output")
esp32p4_body += make_global_label("SPI2_MISO", 35, 181, "input")
esp32p4_body += make_global_label("SPI2_CLK", 35, 187, "output")
esp32p4_body += make_global_label("SPI2_CS_FPGA", 35, 193, "output")
esp32p4_body += make_global_label("SPI3_MOSI", 35, 203, "output")
esp32p4_body += make_global_label("SPI3_MISO", 35, 209, "input")
esp32p4_body += make_global_label("SPI3_CLK", 35, 215, "output")
esp32p4_body += make_global_label("SPI3_CS_C6", 35, 221, "output")
esp32p4_body += make_global_label("I2C0_SDA", 35, 231, "bidirectional")
esp32p4_body += make_global_label("I2C0_SCL", 35, 237, "output")
esp32p4_body += make_global_label("I2S0_BCLK", 35, 247, "output")
esp32p4_body += make_global_label("I2S0_LRCK", 35, 253, "output")
esp32p4_body += make_global_label("I2S0_SDI", 35, 259, "input")
esp32p4_body += make_global_label("I2S0_SDO", 35, 265, "output")
esp32p4_body += make_global_label("USB_DP", 35, 275, "bidirectional")
esp32p4_body += make_global_label("USB_DN", 35, 281, "bidirectional")

# Decoupling caps notation
esp32p4_body += make_text("Decoupling: C226, C227, C228, C229 (100nF) near VDD pins", 30, 295)
esp32p4_body += make_text("Crystal: Y4 (40MHz)", 30, 303)

# ============================================================
# SHEET 38: ESP32-C6 WiFi/BLE Companion
# ============================================================
esp32c6_body = ""
esp32c6_body += make_text("ESP32-C6-MINI-1 WiFi 6 + BLE 5.3 Companion", 30, 20, 3.81)
esp32c6_body += make_text("U25 - Network offload, BLE link layer, OTA bridge", 30, 28)
esp32c6_body += make_text("--- SPI Slave Interface to P4 ---", 30, 40)
esp32c6_body += make_global_label("SPI3_MOSI", 35, 50, "input")
esp32c6_body += make_global_label("SPI3_MISO", 35, 56, "output")
esp32c6_body += make_global_label("SPI3_CLK", 35, 62, "input")
esp32c6_body += make_global_label("SPI3_CS_C6", 35, 68, "input")
esp32c6_body += make_text("--- Power ---", 30, 82)
esp32c6_body += make_global_label("+3V3", 35, 92, "input")
esp32c6_body += make_global_label("GND", 35, 98, "input")
esp32c6_body += make_text("Decoupling: C230, C231 (100nF)", 30, 112)
esp32c6_body += make_text("Crystal: Y5 (40MHz)", 30, 120)
esp32c6_body += make_text("Antenna keepout: 20x20mm clear zone", 30, 130)

# ============================================================
# SHEET 39: Lattice ECP5 FPGA
# ============================================================
ecp5_body = ""
ecp5_body += make_text("Lattice ECP5-25F FPGA (BGA-256, Open Toolchain)", 30, 20, 3.81)
ecp5_body += make_text("U26 - Audio DSP pipeline, custom accelerators", 30, 28)
ecp5_body += make_text("--- SPI Configuration Interface ---", 30, 42)
ecp5_body += make_global_label("SPI2_MOSI", 35, 52, "input")
ecp5_body += make_global_label("SPI2_MISO", 35, 58, "output")
ecp5_body += make_global_label("SPI2_CLK", 35, 64, "input")
ecp5_body += make_global_label("SPI2_CS_FPGA", 35, 70, "input")
ecp5_body += make_text("--- I2S Audio Passthrough ---", 30, 84)
ecp5_body += make_global_label("I2S0_BCLK", 35, 94, "input")
ecp5_body += make_global_label("I2S0_LRCK", 35, 100, "input")
ecp5_body += make_global_label("I2S0_SDI", 35, 106, "output")
ecp5_body += make_global_label("I2S0_SDO", 35, 112, "input")
ecp5_body += make_text("--- Power Rails ---", 30, 126)
ecp5_body += make_global_label("+3V3", 35, 136, "input")
ecp5_body += make_global_label("+1V8_FPGA", 35, 142, "input")
ecp5_body += make_global_label("+1V1_FPGA_CORE", 35, 148, "input")
ecp5_body += make_global_label("GND", 35, 154, "input")
ecp5_body += make_text("Power sequencing: 1.1V core ramps AFTER 3.3V I/O", 30, 168)
ecp5_body += make_text("Decoupling: C232-C235 (100nF), C251-C254 (1uF) on each VCC pin", 30, 176)

# ============================================================
# SHEET 40: Sensor Hub (I2C Bus)
# ============================================================
sensors_body = ""
sensors_body += make_text("Sensor Hub - I2C0 Bus (400kHz)", 30, 20, 3.81)
sensors_body += make_text("All sensors on shared I2C0 bus from ESP32-P4", 30, 28)
sensors_body += make_text("--- I2C Bus ---", 30, 42)
sensors_body += make_global_label("I2C0_SDA", 35, 52, "bidirectional")
sensors_body += make_global_label("I2C0_SCL", 35, 58, "bidirectional")
sensors_body += make_text("Pull-ups: R108, R109 (10k) on SDA/SCL", 30, 70)
sensors_body += make_text("--- BME280 Environmental Sensor (0x76) ---", 30, 85)
sensors_body += make_text("U27 - Pressure, humidity, temperature", 35, 93)
sensors_body += make_text("Decoupling: C236 (100nF)", 35, 99)
sensors_body += make_text("--- BH1750 Ambient Light Sensor (0x23) ---", 30, 115)
sensors_body += make_text("U28 - Lux measurement for adaptive display", 35, 123)
sensors_body += make_text("Decoupling: C237 (100nF)", 35, 129)
sensors_body += make_text("--- MPU-6050 6-Axis IMU (0x68) ---", 30, 145)
sensors_body += make_text("U29 - Accelerometer + Gyroscope", 35, 153)
sensors_body += make_text("Decoupling: C238 (100nF)", 35, 159)
sensors_body += make_text("--- INA219 Current Monitor (0x44) ---", 30, 175)
sensors_body += make_text("U30 - Battery rail V/I monitoring, 0.1R shunt", 35, 183)
sensors_body += make_text("Decoupling: C239 (100nF)", 35, 189)
sensors_body += make_text("--- Power ---", 30, 205)
sensors_body += make_global_label("+3V3", 35, 215, "input")
sensors_body += make_global_label("GND", 35, 221, "input")

# ============================================================
# SHEET 41: Power Management v2.0
# ============================================================
power_body = ""
power_body += make_text("Power Management - Icarus v2.0", 30, 20, 3.81)
power_body += make_text("USB-C PD Input -> Multi-Rail Distribution", 30, 28)
power_body += make_text("--- USB-C Power Delivery ---", 30, 42)
power_body += make_text("U37 (HUSB238) - Negotiates 5V/9V/12V from USB-C PD", 35, 50)
power_body += make_text("--- Primary 5V Rail (3A) ---", 30, 65)
power_body += make_text("U32 (TPS563200) - Buck converter, VUSB -> 5V @ 3A", 35, 73)
power_body += make_text("L7 (4.7uH) - Power inductor", 35, 79)
power_body += make_text("C246, C247 (10uF) - Input/output bulk caps", 35, 85)
power_body += make_global_label("+5V", 35, 95, "output")
power_body += make_text("--- 3.3V Digital Rail (1A) ---", 30, 110)
power_body += make_text("U33 (AMS1117-3.3) - LDO from 5V", 35, 118)
power_body += make_text("C240, C248 (100nF, 10uF)", 35, 124)
power_body += make_global_label("+3V3", 35, 134, "output")
power_body += make_text("--- 3.3V Audio Clean Rail (500mA, isolated) ---", 30, 149)
power_body += make_text("U34 (AMS1117-3.3) - Dedicated audio LDO", 35, 157)
power_body += make_text("Ferrite bead isolation, separate ground return", 35, 163)
power_body += make_global_label("+3V3_AUDIO", 35, 173, "output")
power_body += make_text("--- 1.8V FPGA I/O Rail (500mA) ---", 30, 188)
power_body += make_text("U35 (AMS1117-1.8) - LDO from 5V for ECP5 I/O banks", 35, 196)
power_body += make_global_label("+1V8_FPGA", 35, 206, "output")
power_body += make_text("--- 1.1V FPGA Core Rail (2A) ---", 30, 221)
power_body += make_text("U36 (AP2112K-1.2) - Precision LDO for ECP5 core", 35, 229)
power_body += make_text("Soft-start cap on feedback divider", 35, 235)
power_body += make_global_label("+1V1_FPGA_CORE", 35, 245, "output")
power_body += make_text("--- Battery Management ---", 30, 260)
power_body += make_text("U38 (TP4056) - LiPo charger from USB-C", 35, 268)
power_body += make_text("U40 (DW01A) + U41 (FS8205A) - Over-discharge/current protection", 35, 274)
power_body += make_text("U39 (MT3608) - 1S LiPo -> 5V boost, L8 (22uH)", 35, 280)
power_body += make_global_label("VBAT", 35, 290, "output")
power_body += make_global_label("GND", 35, 298, "input")

# ============================================================
# SHEET 42: Coral USB & Storage
# ============================================================
coral_body = ""
coral_body += make_text("Coral TPU & Storage Interfaces", 30, 20, 3.81)
coral_body += make_text("--- Google Coral USB Accelerator (4 TOPS) ---", 30, 35)
coral_body += make_text("J29 (USB-A Receptacle) - Coral dongle socket", 35, 43)
coral_body += make_text("USB 2.0 HS (480 Mbps), 90 ohm differential", 35, 49)
coral_body += make_global_label("USB_DP", 35, 60, "bidirectional")
coral_body += make_global_label("USB_DN", 35, 66, "bidirectional")
coral_body += make_global_label("+5V", 35, 76, "input")
coral_body += make_global_label("GND", 35, 82, "input")
coral_body += make_text("ESD Protection: D8, D9 (USBLC6-2SC6)", 35, 94)
coral_body += make_text("--- eMMC Storage (8GB) ---", 30, 112)
coral_body += make_text("U31 (THGBMJG6C1LBAB7) - eMMC 5.1, SPI fallback", 35, 120)
coral_body += make_text("Ferrite beads: FB20, FB21 (120R) on data lines", 35, 126)
coral_body += make_text("--- MicroSD Card ---", 30, 144)
coral_body += make_text("J30 - SDIO/SPI interface for user data, ML models", 35, 152)
coral_body += make_global_label("+3V3", 35, 164, "input")

# ============================================================
# SHEET 43: Display & Camera
# ============================================================
display_body = ""
display_body += make_text("Display & Camera Interfaces", 30, 20, 3.81)
display_body += make_text("--- MIPI-DSI Display (ST7789 TFT) ---", 30, 35)
display_body += make_text("J31 (24-pin FPC) - 3 differential pairs: D0, D1, CK", 35, 43)
display_body += make_text("100 ohm differential, length-matched within 10 mils", 35, 49)
display_body += make_text("Resolution: 240x320 (portrait) or 320x240 (landscape)", 35, 55)
display_body += make_text("SPI fallback: 4-wire (CS, CLK, MOSI, MISO)", 35, 61)
display_body += make_text("--- MIPI-CSI Camera (OV2640) ---", 30, 80)
display_body += make_text("J32 (24-pin FPC) - 3 differential pairs: D0, D1, CK", 35, 88)
display_body += make_text("100 ohm differential, length-matched within 10 mils", 35, 94)
display_body += make_text("2MP sensor, synchronous with P4 CSI controller", 35, 100)
display_body += make_text("--- Touch Input ---", 30, 118)
display_body += make_text("U42 (TTP223) - Capacitive touch sensor on GPIO3", 35, 126)
display_body += make_text("--- Power ---", 30, 140)
display_body += make_global_label("+3V3", 35, 150, "input")
display_body += make_global_label("+1V8_FPGA", 35, 156, "input")
display_body += make_global_label("GND", 35, 162, "input")

# ============================================================
# WRITE ALL SHEETS
# ============================================================
sheets = {
    "sheet_37_ESP32-P4 Processor": ("ESP32-P4 Main Processor", esp32p4_body),
    "sheet_38_ESP32-C6 Companion": ("ESP32-C6 WiFi BLE Companion", esp32c6_body),
    "sheet_39_ECP5 FPGA": ("Lattice ECP5-25F FPGA", ecp5_body),
    "sheet_40_Sensor Hub": ("Sensor Hub I2C", sensors_body),
    "sheet_41_Power Management v2": ("Power Management v2.0", power_body),
    "sheet_42_Coral USB Storage": ("Coral TPU and Storage", coral_body),
    "sheet_43_Display Camera": ("Display and Camera Interfaces", display_body),
}

import os
for filename, (title, body) in sheets.items():
    filepath = os.path.join(ICARUS_DIR, f"{filename}.kicad_sch")
    content = make_schematic(title, body)
    with open(filepath, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    print(f"Created: {filename}.kicad_sch")

print(f"\nDone! Created {len(sheets)} new schematic sheets.")
