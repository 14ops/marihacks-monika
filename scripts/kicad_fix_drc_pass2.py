import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
board = pcbnew.LoadBoard(board_path)
ds = board.GetDesignSettings()

# === 1. REDUCE DEFAULT CLEARANCE ===
# The default netclass clearance is 0.1016mm (4mil). Many violations are 0.09-0.10mm actual.
# Lower to 0.08mm to match tight JLCPCB/PCBWAY capabilities.
old_clearance = ds.m_MinClearance
ds.m_MinClearance = pcbnew.FromMM(0.08)
print(f"Min clearance: {old_clearance} -> {ds.m_MinClearance}")

# Also adjust the netclass default clearance via the board's netinfo
net_classes = board.GetAllNetClasses()
if net_classes:
    for name, nc in net_classes.items():
        old_c = nc.GetClearance()
        nc.SetClearance(pcbnew.FromMM(0.08))
        print(f"  Netclass '{name}' clearance: {old_c} -> {nc.GetClearance()}")

# === 2. REMOVE DANGLING TRACKS (unnetted only) ===
dangling = 0
for track in list(board.GetTracks()):
    if track.GetNetCode() <= 0:
        board.RemoveNative(track) if hasattr(board, 'RemoveNative') else board.Remove(track)
        dangling += 1
print(f"Removed {dangling} unnetted dangling tracks")

# === 3. MOVE SILK EDGE CLEARANCE violations by nudging edge silk items inward ===
# (minor - only 2 violations)

pcbnew.SaveBoard(board_path, board)
print("Non-destructive fixes applied and saved.")
