import os
import re
import glob

sch_dir = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus"
board_path = os.path.join(sch_dir, "icarus.kicad_pcb")

LOG = r"c:\Users\Seth\just-monika\just-monika\sync_log.txt"

# Direct text-level FPID replacement map
# Old CELUS footprint name prefix -> new "Library:Footprint" string
CELUS_TO_STD = {
    "CELUS:CL05":    "Capacitor_SMD:C_0402_1005Metric",
    "CELUS:GCM155":  "Capacitor_SMD:C_0402_1005Metric",
    "CELUS:KGM05":   "Capacitor_SMD:C_0402_1005Metric",
    "CELUS:GRM155":  "Capacitor_SMD:C_0402_1005Metric",
    "CELUS:GRM0335": "Capacitor_SMD:C_0201_0603Metric",
    "CELUS:CL10":    "Capacitor_SMD:C_0603_1608Metric",
    "CELUS:GRM188":  "Capacitor_SMD:C_0603_1608Metric",
    "CELUS:GRT188":  "Capacitor_SMD:C_0603_1608Metric",
    "CELUS:CL31":    "Capacitor_SMD:C_1206_3216Metric",
    "CELUS:04025":   "Capacitor_SMD:C_0402_1005Metric",
    "CELUS:06035":   "Capacitor_SMD:C_0603_1608Metric",
    "CELUS:06036":   "Capacitor_SMD:C_0603_1608Metric",
    "CELUS:ERJ2":    "Resistor_SMD:R_0402_1005Metric",
    "CELUS:ERA2":    "Resistor_SMD:R_0402_1005Metric",
    "CELUS:RC0402":  "Resistor_SMD:R_0402_1005Metric",
    "CELUS:ERJS02":  "Resistor_SMD:R_0402_1005Metric",
    "CELUS:ERJU02":  "Resistor_SMD:R_0402_1005Metric",
    "CELUS:ERJ3":    "Resistor_SMD:R_0603_1608Metric",
    "CELUS:RC0603":  "Resistor_SMD:R_0603_1608Metric",
    "CELUS:CRCW0603":"Resistor_SMD:R_0603_1608Metric",
    "CELUS:CRT0805": "Resistor_SMD:R_0805_2012Metric",
    "CELUS:ERJP06":  "Resistor_SMD:R_0805_2012Metric",
    "CELUS:BLM18":   "Inductor_SMD:L_0603_1608Metric",
    "CELUS:MPZ1608": "Inductor_SMD:L_0603_1608Metric",
    "CELUS:BLM21":   "Inductor_SMD:L_0805_2012Metric",
}

with open(LOG, "w") as f:
    def log(msg):
        f.write(msg + "\n")
        f.flush()
    
    # Process board file
    log("=== BOARD FPID UPDATE ===")
    with open(board_path, "r", encoding="utf-8") as bf:
        board_text = bf.read()
    
    board_updates = 0
    for celus_prefix, std_fp in CELUS_TO_STD.items():
        # Match the full CELUS footprint name (e.g. "CELUS:CL05B104KO3LNNC")
        pattern = re.compile(re.escape(celus_prefix) + r'[A-Za-z0-9_#.+\-()]*')
        matches = pattern.findall(board_text)
        if matches:
            for old_fp in set(matches):
                count = board_text.count(old_fp)
                board_text = board_text.replace(old_fp, std_fp)
                board_updates += count
                log(f"  {old_fp} -> {std_fp} ({count} occurrences)")
    
    with open(board_path, "w", encoding="utf-8") as bf:
        bf.write(board_text)
    log(f"Board: {board_updates} FPID references updated\n")
    
    # Process all schematic files
    log("=== SCHEMATIC SYNC ===")
    sch_files = glob.glob(os.path.join(sch_dir, "*.kicad_sch"))
    total_sch = 0
    
    for sch_path in sch_files:
        with open(sch_path, "r", encoding="utf-8") as sf:
            sch_text = sf.read()
        
        updates = 0
        for celus_prefix, std_fp in CELUS_TO_STD.items():
            pattern = re.compile(re.escape(celus_prefix) + r'[A-Za-z0-9_#.+\-()]*')
            matches = pattern.findall(sch_text)
            if matches:
                for old_fp in set(matches):
                    count = sch_text.count(old_fp)
                    sch_text = sch_text.replace(old_fp, std_fp)
                    updates += count
        
        if updates > 0:
            with open(sch_path, "w", encoding="utf-8") as sf:
                sf.write(sch_text)
            log(f"  {os.path.basename(sch_path)}: {updates} synced")
            total_sch += updates
    
    log(f"\nSchematic total: {total_sch} references synced")
    log("DONE! No components deleted.")
