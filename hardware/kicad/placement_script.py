#!/usr/bin/env python3
# Icarus v2.0 - KiCad PCB Placement Script
# Execute this in KiCad's pcbnew Python console

import sys

BOARD_WIDTH = 150  # mm
BOARD_HEIGHT = 58  # mm

# Component placement targets (reference: position center in mm)
PLACEMENT = {
    # Power Management
    "U37": {"x": 15, "y": 48, "rot": 0},  # HUSB238 PD
    "U32": {"x": 25, "y": 45, "rot": 0},  # TPS563200 5V
    "L7": {"x": 25, "y": 40, "rot": 0},  # Inductor
    "U33": {"x": 15, "y": 38, "rot": 0},  # AMS1117 3.3V
    "U34": {"x": 25, "y": 38, "rot": 0},  # AMS1117 Audio
    "U35": {"x": 60, "y": 25, "rot": 0},  # AMS1117 1.8V
    "U36": {"x": 65, "y": 20, "rot": 0},  # AP2112K 1.1V
    "U38": {"x": 10, "y": 8, "rot": 0},  # TP4056
    "U40": {"x": 20, "y": 8, "rot": 0},  # DW01A
    "U41": {"x": 25, "y": 8, "rot": 0},  # FS8205A
    "U39": {"x": 32, "y": 8, "rot": 0},  # MT3608
    # Processors
    "U24": {"x": 75, "y": 40, "rot": 0},  # ESP32-P4 (center)
    "U26": {"x": 100, "y": 40, "rot": 0},  # ECP5-25F (right of P4)
    "U25": {"x": 75, "y": 15, "rot": 0},  # ESP32-C6 (below P4)
    # USB Connectors
    "J1": {"x": 5, "y": 50, "rot": 0},  # USB-C Power
    "J24": {"x": 135, "y": 50, "rot": 0},  # USB-A Coral
    "J29": {"x": 140, "y": 45, "rot": 0},  # USB-A Receptacle
    # Audio
    "MIC1": {"x": 10, "y": 55, "rot": 0},  # INMP441 Left
    "MIC2": {"x": 40, "y": 55, "rot": 0},  # INMP441 Right
    "U27": {"x": 140, "y": 20, "rot": 0},  # MAX98357A
    # Display
    "J31": {"x": 145, "y": 40, "rot": 0},  # MIPI-DSI FPC
    "U42": {"x": 130, "y": 45, "rot": 0},  # TTP223 Touch
    # Storage
    "U31": {"x": 85, "y": 25, "rot": 0},  # eMMC (near P4)
    "J30": {"x": 50, "y": 8, "rot": 0},  # MicroSD
    # Expansion
    "J5": {"x": 90, "y": 5, "rot": 0},  # PMOD
    "J7": {"x": 110, "y": 5, "rot": 0},  # PMOD (second)
    "J6": {"x": 130, "y": 5, "rot": 0},  # RPi Header
    "J32": {"x": 145, "y": 30, "rot": 0},  # MIPI-CSI
    # Sensors (I2C)
    "U43": {"x": 55, "y": 30, "rot": 0},  # BME280
    "U44": {"x": 58, "y": 30, "rot": 0},  # BH1750
    "U45": {"x": 61, "y": 30, "rot": 0},  # MPU6050
    "U46": {"x": 64, "y": 30, "rot": 0},  # INA219
    # LEDs
    "D1": {"x": 130, "y": 15, "rot": 0},  # WS2812B ring connector
}


def mm_to_nm(mm):
    """Convert millimeters to nanometers (KiCad internal units)"""
    return int(mm * 1000000)


def nm_to_mm(nm):
    """Convert nanometers to millimeters"""
    return nm / 1000000


def position_component(pcb, reference, x_mm, y_mm, rotation=0):
    """Position a component by reference designator."""
    x_nm = mm_to_nm(x_mm)
    y_nm = mm_to_nm(y_mm)

    for module in pcb.modules:
        if module.reference == reference:
            module.SetPosition(wxPoint(x_nm, y_nm))
            module.SetOrientation(rotation * 10)  # KiCad uses deci-degrees
            print(f"Moved {reference} to ({x_mm:.1f}mm, {y_mm:.1f}mm) rot={rotation}°")
            return True

    print(f"Warning: Component {reference} not found")
    return False


def run_placement(pcb):
    """Execute the placement strategy on the PCB"""
    print("=" * 50)
    print("Icarus v2.0 PCB Placement Script")
    print("=" * 50)
    print(f"Board size: {BOARD_WIDTH}mm x {BOARD_HEIGHT}mm")
    print()

    # Track placement stats
    placed = 0
    not_found = []

    for ref, pos in PLACEMENT.items():
        # Convert to KiCad coordinate system (y inverted, nm units)
        x = mm_to_nm(pos["x"])
        y = mm_to_nm(BOARD_HEIGHT - pos["y"])  # Flip Y axis
        rot = pos.get("rot", 0)

        # Find and move component
        found = False
        for module in pcb.modules:
            if module.reference == ref:
                module.SetPosition(wxPoint(x, y))
                module.SetOrientation(rot * 10)
                print(f"  [OK] {ref:8} -> ({pos['x']:5.1f}mm, {pos['y']:5.1f}mm) rot={rot}°")
                placed += 1
                found = True
                break

        if not found:
            not_found.append(ref)

    print()
    print("=" * 50)
    print(f"Placement complete: {placed}/{len(PLACEMENT)} components placed")

    if not_found:
        print(f"NOT FOUND: {', '.join(not_found)}")
        print("These components need to be added to the PCB first.")

    return placed, not_found


# This allows the script to be run directly or imported
if __name__ == "__main__":
    # For direct execution - would need pcb passed in
    print("This script is designed to run inside KiCad's pcbnew Python console")
    print("To use:")
    print("1. Open KiCad PCB Editor")
    print("2. Tools > Scripting Console")
    print('3. exec(open("placement_script.py").read())')
    print()
    print("Component placement targets:")
    for ref, pos in sorted(PLACEMENT.items()):
        print(f"  {ref:8} -> ({pos['x']:5.1f}mm, {pos['y']:5.1f}mm)")
