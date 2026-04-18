import os
import glob
import re

lib_dir = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\CELUS.pretty"
mod_files = glob.glob(os.path.join(lib_dir, "*.kicad_mod"))

updates = 0
for mod_file in mod_files:
    with open(mod_file, "r", encoding="utf-8") as f:
        content = f.read()
        
    original = content
    # Move F.SilkS to F.Fab for lines/rects/arcs (fp_line, fp_rect, fp_arc, fp_circle)
    # BUT keep the reference designator "REF**" on F.SilkS?
    # Actually, my board-level fix moved ALL F.SilkS to F.Fab.
    # To perfectly match what I did on the board, let's move everything on F.SilkS to F.Fab
    content = content.replace("F.SilkS", "F.Fab")
    content = content.replace("B.SilkS", "B.Fab")
    
    if content != original:
        with open(mod_file, "w", encoding="utf-8") as f:
            f.write(content)
        updates += 1

print(f"Updated {updates} footprint library files in CELUS.pretty to move all Silkscreen to Fab.")
