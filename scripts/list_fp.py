import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus_restore\icarus.kicad_pcb"
board = pcbnew.LoadBoard(board_path)
with open(r"c:\Users\Seth\just-monika\just-monika\footprints.txt", "w") as f:
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        val = fp.GetValue()
        f.write(f"{ref}: {val}\n")
print("Footprints dumped to footprints.txt")
