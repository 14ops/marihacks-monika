import pcbnew
import os
import copy

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
dsn_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus_test.dsn"

# Test 1: No footprints
try:
    board = pcbnew.LoadBoard(board_path)
    for fp in list(board.GetFootprints()):
        board.Remove(fp)
    pcbnew.ExportSpecctraDSN(board, dsn_path)
    print("SUCCESS: Exported without footprints. Issue is a footprint.")
except Exception as e:
    print(f"FAILED without footprints: {e}")

# Test 2: No Edge.Cuts
try:
    board = pcbnew.LoadBoard(board_path)
    for draw in list(board.GetDrawings()):
        if draw.GetLayer() == pcbnew.Edge_Cuts:
            board.Remove(draw)
    pcbnew.ExportSpecctraDSN(board, dsn_path)
    print("SUCCESS: Exported without Edge.Cuts. Issue is the board outline.")
except Exception as e:
    print(f"FAILED without Edge.Cuts: {e}")

# Test 3: No graphics at all
try:
    board = pcbnew.LoadBoard(board_path)
    for draw in list(board.GetDrawings()):
        board.Remove(draw)
    pcbnew.ExportSpecctraDSN(board, dsn_path)
    print("SUCCESS: Exported without any graphics. Issue is a graphical polygon.")
except Exception as e:
    print(f"FAILED without graphics: {e}")

