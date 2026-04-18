import pcbnew
import os

LOG = r"c:\Users\Seth\just-monika\just-monika\swap_log.txt"
f = open(LOG, "w")
def log(msg):
    f.write(msg + "\n")
    f.flush()

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
KICAD_FP = r"C:\Program Files\KiCad\9.0\share\kicad\footprints"
KICAD_3D = r"C:\Program Files\KiCad\9.0\share\kicad\3dmodels"

board = pcbnew.LoadBoard(board_path)
log(f"Board loaded. {len(board.GetFootprints())} footprints.")

# Mapping: CELUS prefix -> (library_folder, footprint_name, 3D_model_path_relative)
MAP = {
    "CL05":    ("Capacitor_SMD.pretty", "C_0402_1005Metric", "Capacitor_SMD.3dshapes/C_0402_1005Metric.wrl"),
    "GCM155":  ("Capacitor_SMD.pretty", "C_0402_1005Metric", "Capacitor_SMD.3dshapes/C_0402_1005Metric.wrl"),
    "KGM05":   ("Capacitor_SMD.pretty", "C_0402_1005Metric", "Capacitor_SMD.3dshapes/C_0402_1005Metric.wrl"),
    "GRM155":  ("Capacitor_SMD.pretty", "C_0402_1005Metric", "Capacitor_SMD.3dshapes/C_0402_1005Metric.wrl"),
    "GRM0335": ("Capacitor_SMD.pretty", "C_0201_0603Metric", "Capacitor_SMD.3dshapes/C_0201_0603Metric.wrl"),
    "CL10":    ("Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD.3dshapes/C_0603_1608Metric.wrl"),
    "GRM188":  ("Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD.3dshapes/C_0603_1608Metric.wrl"),
    "GRT188":  ("Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD.3dshapes/C_0603_1608Metric.wrl"),
    "CL31":    ("Capacitor_SMD.pretty", "C_1206_3216Metric", "Capacitor_SMD.3dshapes/C_1206_3216Metric.wrl"),
    "0402":    ("Capacitor_SMD.pretty", "C_0402_1005Metric", "Capacitor_SMD.3dshapes/C_0402_1005Metric.wrl"),
    "0603":    ("Capacitor_SMD.pretty", "C_0603_1608Metric", "Capacitor_SMD.3dshapes/C_0603_1608Metric.wrl"),
    "ERJ2":    ("Resistor_SMD.pretty", "R_0402_1005Metric", "Resistor_SMD.3dshapes/R_0402_1005Metric.wrl"),
    "ERA2":    ("Resistor_SMD.pretty", "R_0402_1005Metric", "Resistor_SMD.3dshapes/R_0402_1005Metric.wrl"),
    "RC0402":  ("Resistor_SMD.pretty", "R_0402_1005Metric", "Resistor_SMD.3dshapes/R_0402_1005Metric.wrl"),
    "ERJS02":  ("Resistor_SMD.pretty", "R_0402_1005Metric", "Resistor_SMD.3dshapes/R_0402_1005Metric.wrl"),
    "ERJU02":  ("Resistor_SMD.pretty", "R_0402_1005Metric", "Resistor_SMD.3dshapes/R_0402_1005Metric.wrl"),
    "ERJ3":    ("Resistor_SMD.pretty", "R_0603_1608Metric", "Resistor_SMD.3dshapes/R_0603_1608Metric.wrl"),
    "RC0603":  ("Resistor_SMD.pretty", "R_0603_1608Metric", "Resistor_SMD.3dshapes/R_0603_1608Metric.wrl"),
    "CRCW0603":("Resistor_SMD.pretty", "R_0603_1608Metric", "Resistor_SMD.3dshapes/R_0603_1608Metric.wrl"),
    "CRT0805": ("Resistor_SMD.pretty", "R_0805_2012Metric", "Resistor_SMD.3dshapes/R_0805_2012Metric.wrl"),
    "ERJP06":  ("Resistor_SMD.pretty", "R_0805_2012Metric", "Resistor_SMD.3dshapes/R_0805_2012Metric.wrl"),
    "BLM18":   ("Inductor_SMD.pretty", "L_0603_1608Metric", "Inductor_SMD.3dshapes/L_0603_1608Metric.wrl"),
    "MPZ1608": ("Inductor_SMD.pretty", "L_0603_1608Metric", "Inductor_SMD.3dshapes/L_0603_1608Metric.wrl"),
    "BLM21":   ("Inductor_SMD.pretty", "L_0805_2012Metric", "Inductor_SMD.3dshapes/L_0805_2012Metric.wrl"),
}

# Phase 1: Load all replacement footprints from the standard library once
log("Loading replacement footprints from KiCad standard library...")
loaded_fps = {}
for prefix, (lib, fpname, model3d) in MAP.items():
    if fpname not in loaded_fps:
        lib_path = os.path.join(KICAD_FP, lib)
        fp = pcbnew.FootprintLoad(lib_path, fpname)
        if fp:
            loaded_fps[fpname] = fp
            log(f"  Loaded: {fpname}")
        else:
            log(f"  FAILED: {fpname}")

log(f"Loaded {len(loaded_fps)} unique replacement footprints.")

# Phase 2: For each board footprint, swap by creating a fresh copy from the template
swapped = 0
skipped = 0
for fp in list(board.GetFootprints()):
    celus_name = str(fp.GetFPID().GetLibItemName())
    
    target = None
    for prefix, (lib, fpname, model3d) in MAP.items():
        if celus_name.startswith(prefix):
            target = (lib, fpname, model3d)
            break
    
    if target is None:
        skipped += 1
        continue
    
    lib, fpname, model3d = target
    template = loaded_fps.get(fpname)
    if not template:
        skipped += 1
        continue
    
    try:
        # Create a duplicate of the template
        new_fp = pcbnew.FOOTPRINT(template)
        
        # Copy position, rotation, layer from original
        new_fp.SetPosition(fp.GetPosition())
        new_fp.SetOrientation(fp.GetOrientation())
        if fp.IsFlipped():
            new_fp.Flip(fp.GetPosition(), False)
        new_fp.SetReference(fp.GetReference())
        new_fp.SetValue(fp.GetValue())
        
        # Transfer net assignments
        old_pads = {str(p.GetNumber()): p.GetNetCode() for p in fp.Pads()}
        for pad in new_fp.Pads():
            pn = str(pad.GetNumber())
            if pn in old_pads:
                pad.SetNetCode(old_pads[pn])
        
        # Set 3D model
        model3d_full = os.path.join(KICAD_3D, model3d.replace("/", os.sep))
        if os.path.exists(model3d_full.replace(".wrl", ".step")):
            pass  # KiCad resolves this automatically via ${KICAD9_3DMODEL_DIR}
        
        # Move ref to Fab layer
        ref_field = new_fp.Reference()
        ref_field.SetLayer(pcbnew.F_Fab if not new_fp.IsFlipped() else pcbnew.B_Fab)
        ref_field.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.5), pcbnew.FromMM(0.5)))
        
        board.Remove(fp)
        board.Add(new_fp)
        swapped += 1
        if swapped % 50 == 0:
            log(f"  Swapped {swapped}...")
    
    except Exception as e:
        log(f"  ERROR {fp.GetReference()}: {e}")
        skipped += 1

log(f"\nPhase 2 complete: Swapped {swapped}, Skipped {skipped}")
log("Saving board...")
pcbnew.SaveBoard(board_path, board)
log("DONE!")
f.close()
