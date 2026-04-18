import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
dsn_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus_test.dsn"

def test_export_without(ref_list):
    board = pcbnew.LoadBoard(board_path)
    removed = 0
    for fp in list(board.GetFootprints()):
        if fp.GetReference() in ref_list:
            board.Remove(fp)
            removed += 1
    print(f"Removed {removed} footprints. Trying export...")
    try:
        pcbnew.ExportSpecctraDSN(board, dsn_path)
        print("SUCCESS! The bad footprint is in the removed list.")
        return True
    except Exception as e:
        print(f"FAILED. The bad footprint is STILL on the board.")
        return False

# Suspects: Connectors
usb = ["J1", "J13", "J14", "J24"]
others = ["J2", "J3", "J4", "J5", "J6", "J7"]
u_ics = ["U1", "U2", "U3", "U4"]

print("Testing without USB connectors...")
if not test_export_without(usb):
    print("Testing without other connectors...")
    if not test_export_without(others):
        print("Testing without main ICs...")
        test_export_without(u_ics)

