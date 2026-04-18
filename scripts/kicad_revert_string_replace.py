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

total_reverted = 0

for sch_path in sch_files:
    with open(sch_path, "r", encoding="utf-8") as sf:
        content = sf.read()
    
    # Split the schematic by "(symbol " (note the space)  to find symbol instances or library definitions
    # Wait, KiCad 9 has library definitions at the top!
    # `(symbol "Capacitor_SMD:C_0402_1005Metric"`
    # But those are library definitions, not instances!
    # The instances look like:
    # (symbol (lib_id "Capacitor_SMD:C_0402_1005Metric") (at 123 456 0) (unit 1)
    #   ...
    #   (property "Reference" "C123" (at ...)
    #   ...
    
    # Let's split by "(symbol_instances" to separate the instances list at the bottom,
    # but the actual schematic components are in the main body.
    # Actually, the easiest way is to split by `(symbol (lib_id `
    parts = re.split(r'(\(symbol\s+\(lib_id\s+"[^"]+"\))', content)
    
    updates = 0
    new_text = parts[0]
    
    for i in range(1, len(parts), 2):
        header = parts[i]
        block = parts[i+1]
        
        # Check if this is a standard library footprint we want to revert
        if "Capacitor_SMD:" in header or "Resistor_SMD:" in header or "Inductor_SMD:" in header:
            # Find the reference in this block
            ref_match = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
            if ref_match:
                ref = ref_match.group(1)
                if ref in ref_to_celus:
                    celus_fp = ref_to_celus[ref]
                    
                    # Extract the standard library string from the header
                    std_fp_match = re.search(r'"([^"]+)"', header)
                    if std_fp_match:
                        std_fp = std_fp_match.group(1)
                        
                        # Replace std_fp with celus_fp in both the header and the block
                        header = header.replace(std_fp, celus_fp)
                        block = block.replace(std_fp, celus_fp)
                        updates += 1
                        
        new_text += header + block
        
    if updates > 0:
        with open(sch_path, "w", encoding="utf-8") as sf:
            sf.write(new_text)
        print(f"Reverted {updates} footprints in {os.path.basename(sch_path)}")
        total_reverted += updates

print(f"Total footprints reverted in schematics: {total_reverted}")
