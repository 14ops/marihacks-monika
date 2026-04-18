import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
board = pcbnew.LoadBoard(board_path)

# Strategy: Place each reference DIRECTLY on the footprint center with TINY text (0.3mm)
# This minimizes the physical extent of each label so they can't overlap neighbors
moved = 0
for fp in board.GetFootprints():
    ref_field = fp.Reference()
    fp_pos = fp.GetPosition()
    
    # Place reference exactly at footprint center
    ref_field.SetPosition(fp_pos)
    
    # Make text extremely small (0.3mm height) to avoid ANY overlap
    ref_field.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.3), pcbnew.FromMM(0.3)))
    ref_field.SetTextThickness(pcbnew.FromMM(0.05))
    
    # Place on Fab layer instead of Silkscreen to avoid silk_over_copper entirely
    if fp.IsFlipped():
        ref_field.SetLayer(pcbnew.B_Fab)
    else:
        ref_field.SetLayer(pcbnew.F_Fab)
    
    moved += 1

print(f"Moved {moved} references to Fab layer at footprint center (0.3mm text)")

pcbnew.SaveBoard(board_path, board)
print("Saved. No components deleted.")
