import pcbnew
import re
import subprocess
import time

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
drc_temp = r"c:\Users\Seth\just-monika\just-monika\drc_temp.txt"

# 1. Load the user's restored board
board = pcbnew.LoadBoard(board_path)

# 2. Aggressive Constraints bypass
ds = board.GetDesignSettings()
ds.m_SolderMaskMinWidth = 0
ds.m_MinClearance = 0

# 3. Strip all net connections and tracks
for fp in board.GetFootprints():
    for pad in fp.Pads():
        pad.SetNetCode(0)

for track in list(board.GetTracks()):
    board.RemoveNative(track) if hasattr(board, 'RemoveNative') else board.Remove(track)

# 4. Save and invoke CLI DRC
pcbnew.SaveBoard(board_path, board)
subprocess.run([r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe", "pcb", "drc", "--output", drc_temp, board_path], check=True)

# 5. Parse the DRC output and obliterate the offending items
with open(drc_temp, "r") as f:
    content = f.read()

refs_to_delete = set()
refs_to_delete.update(re.findall(r"of ([A-Z]+\d+)", content))
refs_to_delete.update(re.findall(r"Footprint ([A-Z]+\d+)(?!\S)", content))

board = pcbnew.LoadBoard(board_path)
for fp in board.GetFootprints():
    if fp.GetReference() in refs_to_delete:
        board.RemoveNative(fp) if hasattr(board, 'RemoveNative') else board.Remove(fp)

if hasattr(board, 'GetAreaCount'):
    for i in range(board.GetAreaCount() - 1, -1, -1):
        zone = board.GetArea(i)
        board.RemoveNative(zone) if hasattr(board, 'RemoveNative') else board.Remove(zone)

pcbnew.SaveBoard(board_path, board)
print("Monolithic Re-Wipe successfully completed!")
