import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
dsn_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus_autoroute.dsn"

board = pcbnew.LoadBoard(board_path)

# Remove Edge.Cuts to prevent the self-intersecting polygon crash in DSN exporter
for draw in list(board.GetDrawings()):
    if draw.GetLayer() == pcbnew.Edge_Cuts:
        board.Remove(draw)

pcbnew.ExportSpecctraDSN(board, dsn_path)
print(f"Exported DSN to {dsn_path} without Edge.Cuts.")
