import pcbnew
import os

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
KICAD_FP = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"

board = pcbnew.LoadBoard(board_path)
print(f"Board loaded: {len(board.GetFootprints())} existing footprints")

# Get board bounds for placement
bbox = board.GetBoardEdgesBoundingBox()
board_right = pcbnew.ToMM(bbox.GetRight())
board_bottom = pcbnew.ToMM(bbox.GetBottom())

# We'll place new components to the right of the existing layout
# Starting at x=450mm (just past the board edge at 442mm)
START_X = 450
START_Y = 70

# ============================================================
# COMPONENT LIST: (ref, value, library.pretty, footprint_name, x_offset, y_offset)
# All offsets in mm from START_X, START_Y
# ============================================================
COMPONENTS = [
    # === PROCESSORS & ACCELERATORS ===
    # ESP32-P4 (using QFN-64 as proxy - P4 not in KiCad libs yet)
    ("U24", "ESP32-P4", "Package_DFN_QFN.pretty", "QFN-64-1EP_9x9mm_P0.5mm_EP5.45x5.45mm", 0, 0),
    # ESP32-C6 Module
    ("U25", "ESP32-C6-MINI-1", "RF_Module.pretty", "ESP32-C3-MINI-1", 30, 0),
    # ECP5 FPGA (BGA-256)
    ("U26", "LFE5U-25F-6BG256C", "Package_BGA.pretty", "BGA-256_17.0x17.0mm_Layout16x16_P1.0mm", 0, 30),
    # USB-A receptacle for Coral TPU
    ("J29", "USB_A_Receptacle", "Connector_USB.pretty", "USB_A_Molex_67643_Horizontal", 60, 0),

    # === SENSORS (I2C BUS) ===
    # BME280 (environmental)
    ("U27", "BME280", "Sensor_Pressure_Bosch.pretty", "Bosch_BME280_2.5x2.5mm", 70, 30),
    # BH1750 (light sensor, uses generic SOIC-6)
    ("U28", "BH1750FVI", "Package_SO.pretty", "SOIC-8_3.9x4.9mm_P1.27mm", 80, 30),
    # MPU6050 (IMU, QFN-24)
    ("U29", "MPU-6050", "Package_DFN_QFN.pretty", "QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm", 90, 30),
    # INA219 (current monitor, SOT-23-8 / MSOP-8)  
    ("U30", "INA219", "Package_SO.pretty", "MSOP-8_3x3mm_P0.65mm", 70, 40),

    # === MEMORY & STORAGE ===
    # eMMC (BGA-153)
    ("U31", "THGBMJG6C1LBAB7", "Package_BGA.pretty", "BGA-153_11.5x13.0mm_Layout15x9_P0.5mm", 30, 30),
    # MicroSD socket
    ("J30", "MicroSD_Socket", "Connector_Card.pretty", "microSD_HC_Hirose_DM3D-SF", 30, 55),

    # === DISPLAY & CAMERA CONNECTORS ===
    # FPC 24-pin for MIPI-DSI (display)
    ("J31", "FPC_24pin_DSI", "Connector_FFC-FPC.pretty", "Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal", 60, 50),
    # FPC 24-pin for MIPI-CSI (camera)
    ("J32", "FPC_24pin_CSI", "Connector_FFC-FPC.pretty", "Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal", 60, 60),

    # === POWER MANAGEMENT ===
    # TPS563200 buck converter (SOT-23-6)
    ("U32", "TPS563200", "Package_TO_SOT_SMD.pretty", "SOT-23-6", 0, 60),
    # AMS1117-3.3 digital (SOT-223)
    ("U33", "AMS1117-3.3", "Package_TO_SOT_SMD.pretty", "SOT-223-3_TabPin2", 10, 60),
    # AMS1117-3.3 audio (SOT-223)
    ("U34", "AMS1117-3.3-AUDIO", "Package_TO_SOT_SMD.pretty", "SOT-223-3_TabPin2", 20, 60),
    # AMS1117-1.8 FPGA I/O (SOT-223)
    ("U35", "AMS1117-1.8", "Package_TO_SOT_SMD.pretty", "SOT-223-3_TabPin2", 30, 60),
    # AP2112K-1.2 FPGA core (SOT-25)
    ("U36", "AP2112K-1.2", "Package_TO_SOT_SMD.pretty", "SOT-23-5", 40, 60),
    # HUSB238 USB-PD (QFN-10)
    ("U37", "HUSB238", "Package_DFN_QFN.pretty", "QFN-10-1EP_2x3mm_P0.5mm_EP0.65x1.6mm", 50, 60),
    # TP4056 charger (SOP-8)
    ("U38", "TP4056", "Package_SO.pretty", "SOP-8_3.9x4.9mm_P1.27mm", 0, 70),
    # MT3608 boost (SOT-23-6)
    ("U39", "MT3608", "Package_TO_SOT_SMD.pretty", "SOT-23-6", 10, 70),
    # DW01A battery protection (SOT-23-6)
    ("U40", "DW01A", "Package_TO_SOT_SMD.pretty", "SOT-23-6", 20, 70),
    # FS8205A dual MOSFET (TSSOP-8)
    ("U41", "FS8205A", "Package_SO.pretty", "TSSOP-8_4.4x3mm_P0.65mm", 30, 70),

    # === INPUT ===
    # TTP223 touch sensor (SOT-23-6)
    ("U42", "TTP223", "Package_TO_SOT_SMD.pretty", "SOT-23-6", 40, 70),

    # === SUPPORTING PASSIVES ===
    # I2C pull-ups (10k, 0402)
    ("R108", "10k", "Resistor_SMD.pretty", "R_0402_1005Metric", 80, 35),
    ("R109", "10k", "Resistor_SMD.pretty", "R_0402_1005Metric", 82, 35),
    ("R110", "10k", "Resistor_SMD.pretty", "R_0402_1005Metric", 84, 35),
    ("R111", "10k", "Resistor_SMD.pretty", "R_0402_1005Metric", 86, 35),

    # Decoupling caps for new ICs (100nF, 0402)
    ("C226", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 2, 3),
    ("C227", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 4, 3),
    ("C228", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 6, 3),
    ("C229", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 8, 3),
    ("C230", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 32, 3),
    ("C231", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 34, 3),
    ("C232", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 2, 33),
    ("C233", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 4, 33),
    ("C234", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 6, 33),
    ("C235", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 8, 33),
    ("C236", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 72, 33),
    ("C237", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 74, 33),
    ("C238", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 82, 33),
    ("C239", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 92, 33),
    ("C240", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 2, 63),
    ("C241", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 12, 63),
    ("C242", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 22, 63),
    ("C243", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 32, 63),
    ("C244", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 42, 63),
    ("C245", "100nF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 52, 63),

    # Bulk caps for power rails (10uF, 0603)
    ("C246", "10uF", "Capacitor_SMD.pretty", "C_0603_1608Metric", 2, 65),
    ("C247", "10uF", "Capacitor_SMD.pretty", "C_0603_1608Metric", 12, 65),
    ("C248", "10uF", "Capacitor_SMD.pretty", "C_0603_1608Metric", 22, 65),
    ("C249", "10uF", "Capacitor_SMD.pretty", "C_0603_1608Metric", 32, 65),
    ("C250", "10uF", "Capacitor_SMD.pretty", "C_0603_1608Metric", 42, 65),

    # ECP5 bulk caps (1uF, 0402)
    ("C251", "1uF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 10, 33),
    ("C252", "1uF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 12, 33),
    ("C253", "1uF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 14, 33),
    ("C254", "1uF", "Capacitor_SMD.pretty", "C_0402_1005Metric", 16, 33),

    # USB ESD TVS diodes (SOT-23)
    ("D8", "USBLC6-2SC6", "Package_TO_SOT_SMD.pretty", "SOT-23-6", 62, 3),
    ("D9", "USBLC6-2SC6", "Package_TO_SOT_SMD.pretty", "SOT-23-6", 62, 8),

    # ESP32-P4 crystal (40MHz, 3.2x2.5)
    ("Y4", "40MHz", "Crystal.pretty", "Crystal_SMD_3215-2Pin_3.2x1.5mm", 10, 3),
    # ESP32-C6 crystal (40MHz)
    ("Y5", "40MHz", "Crystal.pretty", "Crystal_SMD_3215-2Pin_3.2x1.5mm", 34, 3),

    # Ferrite beads for eMMC (0603)
    ("FB20", "120R", "Inductor_SMD.pretty", "L_0603_1608Metric", 32, 35),
    ("FB21", "120R", "Inductor_SMD.pretty", "L_0603_1608Metric", 34, 35),

    # Power inductor for TPS563200 (4.7uH)
    ("L7", "4.7uH", "Inductor_SMD.pretty", "L_Taiyo-Yuden_NR-40xx_4.0x4.0mm", 2, 57),

    # Battery boost inductor for MT3608 (22uH)
    ("L8", "22uH", "Inductor_SMD.pretty", "L_0805_2012Metric", 12, 73),
]

placed = 0
failed = []

for ref, value, lib, fp_name, xoff, yoff in COMPONENTS:
    lib_path = os.path.join(KICAD_FP, lib)
    try:
        template = pcbnew.FootprintLoad(lib_path, fp_name)
        if not template:
            failed.append((ref, f"FootprintLoad returned None for {lib}/{fp_name}"))
            continue
        
        new_fp = pcbnew.FOOTPRINT(template)
        new_fp.SetPosition(pcbnew.VECTOR2I(
            pcbnew.FromMM(START_X + xoff),
            pcbnew.FromMM(START_Y + yoff)
        ))
        new_fp.SetReference(ref)
        new_fp.SetValue(value)
        
        board.Add(new_fp)
        placed += 1
    except Exception as e:
        failed.append((ref, str(e)))

pcbnew.SaveBoard(board_path, board)

print(f"\n=== COMPONENT PLACEMENT COMPLETE ===")
print(f"Placed: {placed} components")
print(f"Failed: {len(failed)} components")
for ref, err in failed:
    print(f"  FAILED {ref}: {err}")
print(f"\nBoard saved with {len(board.GetFootprints())} total footprints.")
