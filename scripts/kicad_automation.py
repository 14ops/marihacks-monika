import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus_restore\icarus.kicad_pcb"
board = pcbnew.LoadBoard(board_path)

fps_to_remove = []
for fp in board.GetFootprints():
    ref = fp.GetReference()
    # Removing legacy Arduino Nanos since we migrated to ESP32-P4 + FPGA
    if ref.startswith("ARDUINO_NANO"):
        fps_to_remove.append(fp)
    # Removing obsolete I2C OLED display since we migrated to SPI E-Ink
    elif ref == "LCD1":
        fps_to_remove.append(fp)

for fp in fps_to_remove:
    print(f"Removing legacy component: {fp.GetReference()}")
    board.RemoveNative(fp) if hasattr(board, 'RemoveNative') else board.Remove(fp)

pcbnew.SaveBoard(board_path, board)
print("Board saved successfully.")
