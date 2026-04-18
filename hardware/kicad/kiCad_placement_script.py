import pcbnew


def mm_to_nm(mm):
    return int(mm * 1000000)


def place_component(reference, x_mm, y_mm, rotation=0):
    board = pcbnew.GetBoard()
    for module in board.GetModules():
        if module.GetReference() == reference:
            x_nm = mm_to_nm(x_mm)
            y_nm = mm_to_nm(BOARD_HEIGHT - y_mm)  # Flip Y axis for KiCad coordinates
            module.SetPosition(pcbnew.wxPoint(x_nm, y_nm))
            module.SetOrientation(rotation * 10)  # KiCad uses deci-degrees
            print(f"Moved {reference} to ({x_mm:.1f}mm, {y_mm:.1f}mm) rot={rotation}°")
            return True
    print(f"Warning: Component {reference} not found")
    return False


# Component placement (x, y in mm from bottom-left origin)
PLACEMENT = {
    # Power Management
    "U37": (15, 48, 0),  # HUSB238 PD
    "U32": (25, 45, 0),  # TPS563200 5V
    "L7": (25, 40, 0),  # Inductor
    "U33": (15, 38, 0),  # AMS1117 3.3V
    "U34": (25, 38, 0),  # AMS1117 Audio
    "U35": (60, 25, 0),  # AMS1117 1.8V
    "U36": (65, 20, 0),  # AP2112K 1.1V
    "U38": (10, 8, 0),  # TP4056
    "U40": (20, 8, 0),  # DW01A
    "U41": (25, 8, 0),  # FS8205A
    "U39": (32, 8, 0),  # MT3608
    # Processors
    "U24": (75, 40, 0),  # ESP32-P4 (center)
    "U26": (100, 40, 0),  # ECP5-25F (right of P4)
    "U25": (75, 15, 0),  # ESP32-C6 (below P4)
    # USB Connectors
    "J1": (5, 50, 0),  # USB-C Power
    "J24": (135, 50, 0),  # USB-A Coral
    "J29": (140, 45, 0),  # USB-A Receptacle
    # Audio
    "MIC1": (10, 55, 0),  # INMP441 Left
    "MIC2": (40, 55, 0),  # INMP441 Right
    "U27": (140, 20, 0),  # MAX98357A
    # Display
    "J31": (145, 40, 0),  # MIPI-DSI FPC
    "U42": (130, 45, 0),  # TTP223 Touch
    # Storage
    "U31": (85, 25, 0),  # eMMC (near P4)
    "J30": (50, 8, 0),  # MicroSD
    # Expansion
    "J5": (90, 5, 0),  # PMOD
    "J7": (110, 5, 0),  # PMOD (second)
    "J6": (130, 5, 0),  # RPi Header
    "J32": (145, 30, 0),  # MIPI-CSI
    # Sensors (I2C)
    "U43": (55, 30, 0),  # BME280
    "U44": (58, 30, 0),  # BH1750
    "U45": (61, 30, 0),  # MPU6050
    "U46": (64, 30, 0),  # INA219
    # LEDs
    "D1": (130, 15, 0),  # WS2812B ring connector
}

print("=" * 50)
print("Icarus v2.0 PCB Placement Script")
print("=" * 50)
print(f"Board size: {BOARD_WIDTH}mm x {BOARD_HEIGHT}mm")
print()

placed = 0
not_found = []

for ref, (x, y, rot) in PLACEMENT.items():
    if place_component(ref, x, y, rot):
        placed += 1
    else:
        not_found.append(ref)

print()
print("=" * 50)
print(f"Placement complete: {placed}/{len(PLACEMENT)} components placed")

if not_found:
    print(f"NOT FOUND: {', '.join(not_found)}")

pcbnew.GetBoard().Modify()
pcbnew.Refresh()
