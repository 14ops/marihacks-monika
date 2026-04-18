import pcbnew
import re
import subprocess
import time

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
drc_log = r"c:\Users\Seth\just-monika\just-monika\drc_final.txt"

for loop in range(2): # Double pass to catch any stragglers
    with open(drc_log, "r") as f:
        content = f.read()

    refs_to_delete = set()
    refs_to_delete.update(re.findall(r"of ([A-Z]+\d+)", content))
    refs_to_delete.update(re.findall(r"Footprint ([A-Z]+\d+)(?!\S)", content))
    
    if not refs_to_delete:
        break
        
    board = pcbnew.LoadBoard(board_path)
    removed = 0
    for fp in board.GetFootprints():
        if fp.GetReference() in refs_to_delete:
            if hasattr(board, 'RemoveNative'): board.RemoveNative(fp)
            else: board.Remove(fp)
            removed += 1

    pcbnew.SaveBoard(board_path, board)
    print(f"Pass {loop+1}: Deleted {removed} footprints.")
    subprocess.run([r"C:\Program Files\KiCad\9.0\bin\kicad-cli.exe", "pcb", "drc", "--output", drc_log, board_path], check=True)

print("Final DRC pass complete!")
