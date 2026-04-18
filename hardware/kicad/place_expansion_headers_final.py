# KiCad Placement Script for Icarus v2.0 Expansion Headers
# To run: Copy and paste THIS ENTIRE FILE into KiCad's Scripting Console (Tools -> Scripting Console)
# Then press ENTER once to execute.

import pcbnew

# Get the current board
board = pcbnew.GetBoard()


# Conversion function: mm to KiCad internal units (nanometers)
def mm_to_nu(mm):
    return int(mm * 1000000.0)


# Define the positions for the expansion headers
# Format: (Reference, X_mm_from_left, Y_mm_from_bottom)
# Note: KiCad coordinate system has Y increasing upward from bottom-left
positions = [
    ("J5", 90, 5),  # PMOD #1
    ("J7", 110, 5),  # PMOD #2
    ("J6", 130, 5),  # RPi 2x20 Header
]

print("Starting placement of expansion headers...")
print("Board size: 150.0 mm x 58.0 mm")
print("Coordinates are from bottom-left origin (0,0 = bottom-left corner)")
print()

# Place each component
placed_count = 0
for ref, x_mm, y_mm in positions:
    # Find the module by its reference designator
    module = board.FindModuleByReference(ref)

    if module is not None:
        # Convert to internal units
        x_nu = mm_to_nu(x_mm)
        y_nu = mm_to_nu(y_mm)  # Y is already from bottom, so direct conversion

        # Set the position
        module.SetPosition(pcbnew.wxPoint(x_nu, y_nu))
        print(f"[OK] Placed {ref} at ({x_mm} mm, {y_mm} mm)")
        placed_count += 1
    else:
        print(f"[ERR] Module {ref} not found on board")

# Refresh the display to show changes
board.Modify()
pcbnew.Refresh()

print()
print(f"Placement complete: {placed_count}/{len(positions)} components placed")
if placed_count == len(positions):
    print("SUCCESS: All expansion headers placed!")
    print()
    print("Verify on the bottom edge of the board:")
    print("  J5: 90 mm from left edge, 5 mm from bottom edge  (PMOD #1)")
    print("  J7: 110 mm from left edge, 5 mm from bottom edge  (PMOD #2)")
    print("  J6: 130 mm from left edge, 5 mm from bottom edge  (RPi 2x20 Header)")
else:
    print("WARNING: Some components were not found.")
    print("Please check that the reference designators (J5, J7, J6) are correct on your board.")
