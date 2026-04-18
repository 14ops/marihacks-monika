import pcbnew
import os
import re
import glob

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
sch_dir = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus"

board = pcbnew.LoadBoard(board_path)

# Build a mapping from Reference to the exact CELUS footprint on the board
ref_to_celus = {}
for fp in board.GetFootprints():
    ref = fp.GetReference()
    lib = str(fp.GetFPID().GetLibNickname())
    name = str(fp.GetFPID().GetLibItemName())
    fpid = f"{lib}:{name}"
    # Only map if it's a CELUS footprint, to be safe. But actually map everything.
    ref_to_celus[ref] = fpid

print(f"Loaded {len(ref_to_celus)} footprints from PCB")

# Now update schematics
sch_files = glob.glob(os.path.join(sch_dir, "*.kicad_sch"))
ref_pattern = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')
fp_pattern = re.compile(r'\(property\s+"Footprint"\s+"([^"]+)"')

total_reverted = 0
for sch_path in sch_files:
    with open(sch_path, "r", encoding="utf-8") as sf:
        lines = sf.read().split('\n')
    
    current_ref = None
    updates = 0
    new_lines = []
    
    for line in lines:
        ref_match = ref_pattern.search(line)
        if ref_match:
            current_ref = ref_match.group(1)
            
        fp_match = fp_pattern.search(line)
        if fp_match and current_ref and current_ref in ref_to_celus:
            old_fp = fp_match.group(1)
            new_fp = ref_to_celus[current_ref]
            if old_fp != new_fp:
                line = line.replace(f'"Footprint" "{old_fp}"', f'"Footprint" "{new_fp}"')
                updates += 1
                
        new_lines.append(line)
        
    if updates > 0:
        with open(sch_path, "w", encoding="utf-8") as sf:
            sf.write('\n'.join(new_lines))
        print(f"Reverted {updates} footprints in {os.path.basename(sch_path)}")
        total_reverted += updates

print(f"\nTotal references reverted: {total_reverted}")
