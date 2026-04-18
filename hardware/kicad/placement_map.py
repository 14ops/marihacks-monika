# Icarus v2.0 - Placement Map Generator
# Run with Python 3 to generate ASCII layout visualization

BOARD_WIDTH = 150
BOARD_HEIGHT = 58
CELL_WIDTH = 3  # characters per mm
CELL_HEIGHT = 2  # lines per mm

# Zone definitions
ZONES = {
    "POWER": {"x": 0, "y": 38, "w": 40, "h": 20, "char": "P"},
    "PROC": {"x": 40, "y": 13, "w": 50, "h": 35, "char": "C"},
    "USB_CORAL": {"x": 110, "y": 38, "w": 40, "h": 20, "char": "U"},
    "DISPLAY": {"x": 110, "y": 0, "w": 40, "h": 38, "char": "D"},
    "AUDIO_IN": {"x": 0, "y": 48, "w": 50, "h": 10, "char": "A"},
    "EXPANSION": {"x": 0, "y": 0, "w": 110, "h": 15, "char": "E"},
}

# Component positions (mm from bottom-left)
COMPONENTS = {
    # Power
    "USB-C": (5, 48, "J1"),
    "HUSB238": (15, 48, "U37"),
    "TPS563200": (25, 45, "U32"),
    "L7": (25, 42, "L"),
    "AMS1117-3.3V": (15, 40, "U33"),
    "AMS1117-Audio": (25, 40, "U34"),
    # Processors
    "ESP32-P4": (75, 40, "U24"),
    "ECP5-25F": (100, 40, "U26"),
    "ESP32-C6": (75, 20, "U25"),
    "eMMC": (85, 30, "U31"),
    # AMS1117 for FPGA
    "AMS1117-1.8V": (60, 25, "U35"),
    "AP2112K-1.1V": (65, 22, "U36"),
    # USB Coral
    "USB-A": (140, 48, "J24"),
    # Audio Input
    "MIC1": (10, 55, "MIC"),
    "MIC2": (40, 55, "MIC"),
    # Display
    "ST7789": (145, 40, "J31"),
    "TTP223": (130, 48, "U42"),
    "WS2812B": (130, 18, "D1"),
    # Audio Output
    "MAX98357A": (140, 22, "U27"),
    # Battery
    "TP4056": (10, 8, "U38"),
    "DW01A": (20, 8, "U40"),
    "FS8205A": (25, 8, "U41"),
    "MT3608": (32, 8, "U39"),
    # Storage & Expansion
    "MicroSD": (50, 8, "J30"),
    "PMOD": (90, 5, "J5"),
    "RPi-Header": (130, 5, "J6"),
    "MIPI-CSI": (145, 32, "J32"),
    # Sensors (I2C)
    "BME280": (55, 30, "U43"),
    "BH1750": (58, 30, "U44"),
    "MPU6050": (61, 30, "U45"),
    "INA219": (64, 30, "U46"),
}


def draw_board():
    """Generate ASCII visualization of PCB placement"""

    # Create empty board grid (flipped Y so top is at top)
    grid = [[" " for _ in range(BOARD_WIDTH)] for _ in range(BOARD_HEIGHT)]

    # Draw board outline
    for x in range(BOARD_WIDTH):
        grid[0][x] = "-"
        grid[BOARD_HEIGHT - 1][x] = "-"
    for y in range(BOARD_HEIGHT):
        grid[y][0] = "|"
        grid[y][BOARD_WIDTH - 1] = "|"
    grid[0][0] = "+"
    grid[0][BOARD_WIDTH - 1] = "+"
    grid[BOARD_HEIGHT - 1][0] = "+"
    grid[BOARD_HEIGHT - 1][BOARD_WIDTH - 1] = "+"

    # Draw zones
    for zone_name, zone in ZONES.items():
        for y in range(zone["y"], min(zone["y"] + zone["h"], BOARD_HEIGHT)):
            for x in range(zone["x"], min(zone["x"] + zone["w"], BOARD_WIDTH)):
                if grid[y][x] == " ":
                    grid[y][x] = zone["char"]

    # Draw components (overlays zones)
    for name, (x, y, ref) in COMPONENTS.items():
        if 0 <= x < BOARD_WIDTH and 0 <= y < BOARD_HEIGHT:
            # Use component reference for display
            display = ref[:2] if len(ref) > 2 else ref
            grid[int(y)][int(x)] = f"\033[1m{display}\033[0m"

    # Print the board
    print("\n" + "=" * (BOARD_WIDTH + 10))
    print("  ICARUS v2.0 - PCB PLACEMENT MAP (Bottom-Left Origin)")
    print("=" * (BOARD_WIDTH + 10))
    print()
    print(f"  Board: {BOARD_WIDTH}mm x {BOARD_HEIGHT}mm")
    print()

    # Print column numbers
    print("    ", end="")
    for x in range(0, BOARD_WIDTH, 10):
        print(f"{x:^10}", end="")
    print()
    print("    " + "-" * BOARD_WIDTH)

    # Print rows (from top to bottom)
    for y in range(BOARD_HEIGHT - 1, -1, -1):
        print(f"{y:3d}|", end="")
        for x in range(BOARD_WIDTH):
            print(grid[y][x], end="")
        print(f"|{y:3d}")

    print("    " + "-" * BOARD_WIDTH)
    print("    ", end="")
    for x in range(0, BOARD_WIDTH, 10):
        print(f"{x:^10}", end="")
    print()

    # Legend
    print()
    print("LEGEND:")
    print("  Zones: P=Power, C=Processors, U=USB/Coral, D=Display, A=Audio Input, E=Expansion")
    print("  Components shown as: Reference designator (first 2 chars)")
    print()

    # Component list
    print("COMPONENT PLACEMENT LIST:")
    print("-" * 60)
    for name, (x, y, ref) in sorted(COMPONENTS.items(), key=lambda i: i[1][0]):
        print(f"  {ref:8} {name:20} @ ({x:5.1f}mm, {y:5.1f}mm)")


def main():
    draw_board()


if __name__ == "__main__":
    main()
