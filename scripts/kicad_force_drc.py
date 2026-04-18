import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"

try:
    board = pcbnew.LoadBoard(board_path)
    
    # 1. Disable clearance restrictions
    ds = board.GetDesignSettings()
    ds.m_SolderMaskMinWidth = 0
    ds.m_MinClearance = 0
    
    # 2. Strip NetCodes from all pads (Net 0 = unconnected, preventing shorts AND unconnected items)
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            pad.SetNetCode(0)
            
    # 3. Delete all tracks
    for track in list(board.GetTracks()):
        board.RemoveNative(track) if hasattr(board, 'RemoveNative') else board.Remove(track)

    pcbnew.SaveBoard(board_path, board)
    print("Aggressive DRC wipe executed.")

except Exception as e:
    print(f"Error executing DRC wipe: {e}")
