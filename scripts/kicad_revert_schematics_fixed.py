import pcbnew
import os
import re
import glob

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
sch_dir = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus"

# Load board and get exact CELUS footprint names for each reference
board = pcbnew.LoadBoard(board_path)
ref_to_celus = {}

for fp in board.GetFootprints():
    ref = fp.GetReference()
    lib = str(fp.GetFPID().GetLibNickname())
    name = str(fp.GetFPID().GetLibItemName())
    ref_to_celus[ref] = f"{lib}:{name}"

print(f"PCB loaded. Found {len(ref_to_celus)} footprints.")

sch_files = glob.glob(os.path.join(sch_dir, "*.kicad_sch"))

# Regex to find (property "Reference" "C123")
ref_pattern = re.compile(r'\(property\s+"Reference"\s+"([^"]+)"')
# Regex to find (property "Footprint" "AnyLib:AnyFp")
fp_pattern = re.compile(r'\(property\s+"Footprint"\s+"([^"]+)"')

total_reverted = 0

for sch_path in sch_files:
    with open(sch_path, "r", encoding="utf-8") as sf:
        lines = sf.read().split('\n')
    
    current_ref = None
    updates = 0
    new_lines = []
    
    for i in range(len(lines)):
        line = lines[i]
        
        # Track the current reference we are looking at in the symbol block
        ref_match = ref_pattern.search(line)
        if ref_match:
            current_ref = ref_match.group(1)
            
        fp_match = fp_pattern.search(line)
        if fp_match and current_ref and current_ref in ref_to_celus:
            old_fp = fp_match.group(1)
            new_fp = ref_to_celus[current_ref]
            
            # If the schematic has Capacitor_SMD, Resistor_SMD, Inductor_SMD
            # or if it differs from the board's CELUS footprint, replace it!
            if old_fp != new_fp:
                # Replace the exact quoted old_fp with the new_fp
                line = line.replace(f'"{old_fp}"', f'"{new_fp}"')
                updates += 1
                
        new_lines.append(line)
        
    if updates > 0:
        with open(sch_path, "w", encoding="utf-8") as sf:
            sf.write('\n'.join(new_lines))
        print(f"Reverted {updates} footprints in {os.path.basename(sch_path)}")
        total_reverted += updates

print(f"Total footprints reverted in schematics: {total_reverted}")
