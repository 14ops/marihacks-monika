import pcbnew
import os
import re
import glob

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
sch_dir = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus"

board = pcbnew.LoadBoard(board_path)
ref_to_celus = {}

for fp in board.GetFootprints():
    ref = fp.GetReference()
    lib = str(fp.GetFPID().GetLibNickname())
    name = str(fp.GetFPID().GetLibItemName())
    ref_to_celus[ref] = f"{lib}:{name}"

print(f"Loaded {len(ref_to_celus)} footprints from PCB")

sch_files = glob.glob(os.path.join(sch_dir, "*.kicad_sch"))

total_reverted = 0

for sch_path in sch_files:
    with open(sch_path, "r", encoding="utf-8") as sf:
        content = sf.read()
    
    # We want to find property "Footprint" "..." inside a symbol that has property "Reference" "..."
    # A safer approach: For every reference in our dictionary, find its exact property line in the schematic.
    # Actually, that's hard because the lines aren't inherently linked except by being inside (symbol ...).
    # Since we only want to fix Capacitor_SMD, Resistor_SMD and Inductor_SMD:
    # Let's just go through the file. We can split it into symbol blocks if we parse parentheses, 
    # but a simpler way is to use a regex that captures a symbol block.
    # Since KiCad format is deeply nested, regex is tricky.
    
    # Alternative approach: The old script kicad_sync_symbols.py replaced EVERY occurrence of:
    # "CELUS:xxx" with "Capacitor_SMD:yyy"
    # This means the schematic now literally says "Capacitor_SMD:C_0402_1005Metric" everywhere.
    # WAIT! The old script didn't look at References when it did the schematic sync!
    # Look at kicad_sync_symbols.py (the one that worked):
    # It just did:  sch_text = sch_text.replace(old_fp, std_fp)
    # It just blindly replaced the strings globally in the schematic file!
    # BUT we can't do blindly replace back because Capacitor_SMD maps to multiple CELUS!
    
    # So we MUST parse by reference.
    # Let's write a simple block parser for KiCad schematics:
    lines = content.split('\n')
    in_symbol = False
    symbol_start = -1
    symbol_lines = []
    
    updates = 0
    new_lines = []
    
    i = 0
    while i < len(lines):
        line = lines[i]
        
        # very simple heuristic: look for (symbol (lib_id ...
        # and wait until the next (symbol or end of file
        # Actually, let's just use re.sub with a function!
        new_lines.append(line)
        i += 1
        
    # Let's use re.sub with a callback on the entire content
    # A block like:
    # (symbol (lib_id "CELUS:CL05A...") (in_bom yes) (on_board yes)
    #   ...
    #   (property "Reference" "C12" (id 0) ...
    #   ...
    #   (property "Footprint" "Capacitor_SMD:C_0402_1005Metric" (id 2) ...
    
    def replacer(match):
        block = match.group(0)
        ref_match = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block)
        if ref_match:
            ref = ref_match.group(1)
            if ref in ref_to_celus:
                correct_fp = ref_to_celus[ref]
                # Replace the Footprint property string in this block
                new_block = re.sub(r'\(property\s+"Footprint"\s+"([^"]+)"', 
                                   f'(property "Footprint" "{correct_fp}"',
                                   block)
                if new_block != block:
                    global updates
                    updates += 1
                return new_block
        return block
        
    # Regex to capture a symbol block. Starts with (symbol (lib_id  and ends before the next (symbol (lib_id or end of file
    # This is a bit fragile but since we only modify Footprint properties inside, it's safe.
    # Wait, KiCad 9 symbols can be embedded.
    # Let's just find the (symbol ... ) blocks.
    pass

# We will use another approach.
# Read file line by line. If we see `(property "Reference" "C123"`, we remember we are talking about C123.
# Wait, the problem is we don't know the boundaries of the symbol block.
# What if we just collect ALL references and their line numbers, and ALL footprints and their line numbers.
# In a valid KiCad schematic, a Footprint property and a Reference property for the same symbol will be adjacent or very close.
# Let's just parse the S-expressions properly using a simple bracket matching logic!

def fix_schematic(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        text = f.read()

    # Find all Ref and Footprint properties globally
    # We can match `(symbol ...)` blocks by tracking parenthesis depth.
    
    tokens = re.split(r'(\(|\)|\s+|"[^"]*")', text)
    tokens = [t for t in tokens if t.strip() or '\n' in t] # keep newlines to reconstruct
    
    # Actually, modifying a tree is better. Let's just use a simple regex that captures
    # the symbol block loosely: from `(symbol` to the next `(symbol`.
    # This is safe because `(property` only appears at the top level of a symbol for these.
    
    parts = re.split(r'(\(symbol\s+\(lib_id)', text)
    # parts[0] is header
    # parts[1] is "(symbol (lib_id"
    # parts[2] is the rest of symbol 1, up to next "(symbol (lib_id"
    
    updates = 0
    new_text = parts[0]
    for i in range(1, len(parts), 2):
        block_start = parts[i]
        block_content = parts[i+1]
        
        ref_match = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', block_content)
        if ref_match:
            ref = ref_match.group(1)
            if ref in ref_to_celus:
                correct_fp = ref_to_celus[ref]
                
                # Check what is currently there
                fp_match = re.search(r'\(property\s+"Footprint"\s+"([^"]+)"', block_content)
                if fp_match:
                    old_fp = fp_match.group(1)
                    if old_fp != correct_fp:
                        block_content = re.sub(r'\(property\s+"Footprint"\s+"([^"]+)"', 
                                              f'(property "Footprint" "{correct_fp}"',
                                              block_content)
                        updates += 1
                        
        new_text += block_start + block_content
        
    if updates > 0:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_text)
    return updates

for sch_path in sch_files:
    u = fix_schematic(sch_path)
    if u > 0:
        print(f"Reverted {u} footprints in {os.path.basename(sch_path)}")
        total_reverted += u

print(f"Total footprints reverted in schematics: {total_reverted}")
