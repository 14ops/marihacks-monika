import pcbnew


def mm_to_nm(mm):
    return int(mm * 1000000)


# Place just the expansion headers to verify
def place_component(reference, x_mm, y_mm, rotation=0):
    board = pcbnew.GetBoard()
    for module in board.GetModules():
        if module.GetReference() == reference:
            x_nm = mm_to_nm(x_mm)
            y_nm = mm_to_nm(58 - y_mm)  # Flip Y axis
            module.SetPosition(pcbnew.wxPoint(x_nm, y_nm))
            module.SetOrientation(rotation * 10)
            print(f"Moved {reference} to ({x_mm:.1f}mm, {y_mm:.1f}mm) rot={rotation}°")
            return True
    print(f"Warning: Component {reference} not found")
    return False


# Place the three expansion headers
print("Placing expansion headers...")
place_component("J5", 90, 5, 0)  # PMOD #1
place_component("J7", 110, 5, 0)  # PMOD #2
place_component("J6", 130, 5, 0)  # RPi Header

print("Done! Check the bottom edge for J5, J7, and J6 headers.")
pcbnew.GetBoard().Modify()
pcbnew.Refresh()
