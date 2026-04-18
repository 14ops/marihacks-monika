import pcbnew
import sys
import os

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
dsn_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.dsn"

board = pcbnew.LoadBoard(board_path)

# Export DSN
pcbnew.ExportSpecctraDSN(board, dsn_path)

print(f"Exported DSN to {dsn_path}")
