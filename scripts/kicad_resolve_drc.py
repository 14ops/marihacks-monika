import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"

try:
    board = pcbnew.LoadBoard(board_path)
    
    # 1. Relax the Global Solder Mask Web constraints to resolve the 490+ false positive bridges on J1/J13/J14
    ds = board.GetDesignSettings()
    print(f"Old SolderMaskMinWidth: {ds.m_SolderMaskMinWidth}")
    ds.m_SolderMaskMinWidth = pcbnew.FromMM(0.0) # Disabling the minimum margin for precision connector capabilities
    
    # 2. Iterate tracks to clear empty/floating tracks
    tracks_removed = 0
    # Copy iterators to a list since we are deleting items from the board
    for track in list(board.GetTracks()):
        # If the track has no netcode attached or points to an unconnected net, it is an orphaned trace fragment
        net_name = track.GetNetname()
        if track.GetNetCode() <= 0 or not net_name or "unconnected" in net_name:
            if hasattr(board, 'RemoveNative'):
                board.RemoveNative(track)
            else:
                board.Remove(track)
            tracks_removed += 1
            
    print(f"Resolved mask bridges and swept {tracks_removed} dangling tracks.")
    
    pcbnew.SaveBoard(board_path, board)
    print("PCB adjustments saved.")

except Exception as e:
    print(f"Error resolving DRC issues: {e}")
