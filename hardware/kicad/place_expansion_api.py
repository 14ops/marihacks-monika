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

print("Placing expansion headers using KiCad API...")
print(
    f"Board size: {board.GetBoardEdgesBoundingBox().GetWidth() / 1000000.0}mm x {board.GetBoardEdgesBoundingBox().GetHeight() / 1000000.0}mm"
)
print("Coordinates are from bottom-left origin (0,0 = bottom-left corner)")
print()

# Place each component
placed_count = 0
for ref, x_mm, y_mm in positions:
    # Find the module by its reference designator
    module = board.FindModuleByReference(ref)

    if module:
        # Set the position
        x_nu = mm_to_nu(x_mm)
        y_nu = mm_to_nu(y_mm)  # Y is from bottom, KiCad Y increases upward from bottom

        module.SetPosition(pcbnew.wxPoint(x_nu, y_nu))
        print(f"✓ Placed {ref} at ({x_mm}mm, {y_mm}mm)")
        placed_count += 1
    else:
        print(f"✗ Module {ref} not found on board")

# Refresh the display to show changes
board.Modify()
pcbnew.Refresh()

print()
print(f"Successfully placed {placed_count}/{len(positions)} components")
print("Done! Verify the headers are placed along the bottom edge:")
print("  J5: 90mm from left, 5mm from bottom  (PMOD #1)")
print("  J7: 110mm from left, 5mm from bottom  (PMOD #2)")
print("  J6: 130mm from left, 5mm from bottom  (RPi 2x20 Header)")
