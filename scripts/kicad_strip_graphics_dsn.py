import pcbnew
import os
import shutil

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
dsn_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus_autoroute.dsn"

board = pcbnew.LoadBoard(board_path)

# Delete all board drawings (Edge.Cuts, etc)
for draw in list(board.GetDrawings()):
    board.Remove(draw)

# Delete all keepout zones, copper zones, polygons
for zone in list(board.Zones()):
    board.Remove(zone)

# Delete all graphics inside footprints (especially Edge.Cuts slots)
# Freerouting doesn't need silkscreen or slots, it just needs the pads
for fp in board.GetFootprints():
    for g in list(fp.GraphicalItems()):
        # Remove anything that isn't a pad
        g.DeleteStructure()

try:
    pcbnew.ExportSpecctraDSN(board, dsn_path)
    print(f"Exported DSN successfully to {dsn_path}")
except Exception as e:
    print(f"Failed to export DSN: {e}")
