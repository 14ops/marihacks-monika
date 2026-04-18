import pcbnew

# Get the current board
board = pcbnew.GetBoard()


# Function to convert mm to KiCad internal units (nanometers)
def mm_to_nu(mm):
    return int(mm * 1000000)


# Define the positions we want (in mm from bottom-left origin)
# Format: (Reference, X_mm_from_left, Y_mm_from_bottom)
positions = [
    ("J5", 90, 5),  # PMOD #1
    ("J7", 110, 5),  # PMOD #2
    ("J6", 130, 5),  # RPi 2x20 Header
]

print("Placing expansion headers...")
print("Board size: 150mm x 58mm")
print("Coordinates are from bottom-left origin (0,0 = bottom-left corner)")
print()

# Place each component
for ref, x_mm, y_mm in positions:
    # Find the module by its reference designator
    module = board.FindModuleByReference(ref)

    if module:
        # Set the position (X increases right, Y increases upward from bottom-left)
        x_nu = mm_to_nu(x_mm)
        y_nu = mm_to_nu(y_mm)  # Y is already from bottom, so no conversion needed

        module.SetPosition(pcbnew.wxPoint(x_nu, y_nu))
        print(f"✓ Placed {ref} at ({x_mm}mm, {y_mm}mm)")
    else:
        print(f"✗ Module {ref} not found on board")

# Refresh the display to show changes
board.Modify()
pcbnew.Refresh()

print()
print("Done! Verify the headers are placed along the bottom edge:")
print("  J5: 90mm from left, 5mm from bottom  (PMOD #1)")
print("  J7: 110mm from left, 5mm from bottom  (PMOD #2)")
print("  J6: 130mm from left, 5mm from bottom  (RPi 2x20 Header)")
