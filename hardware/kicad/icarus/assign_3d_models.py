"""
Assign 3D models to CELUS footprints in icarus.kicad_pcb.

Maps each CELUS footprint to the closest standard KiCad 3D model based on:
  - Package size classification (0402/0603/0805/1206)
  - Reference prefix (C/R/L/FB/D/Q/U/J/etc.)
  - Component-specific overrides for ICs, connectors, etc.

Usage:
    python assign_3d_models.py
"""
import re
import shutil
import os

PCB_PATH = os.path.join(os.path.dirname(__file__), "icarus.kicad_pcb")
BACKUP_PATH = PCB_PATH + ".bak"

# ─── 3D MODEL PATH TEMPLATES ────────────────────────────────────────────────
# All paths use KiCad 9 environment variable
K = "${KICAD9_3DMODEL_DIR}"

def model_block(path, rx=0, ry=0, rz=0, scale=1.0):
    """Generate a KiCad (model ...) s-expression block."""
    return (
        f'    (model "{path}"\n'
        f'      (offset (xyz 0 0 0))\n'
        f'      (scale (xyz {scale} {scale} {scale}))\n'
        f'      (rotate (xyz {rx} {ry} {rz}))\n'
        f'    )\n'
    )

# ─── PASSIVE: Size-class → model path by reference prefix ───────────────────
# Maps (size_class, ref_prefix) → 3D model path
PASSIVE_MODELS = {
    # Capacitors
    ("0402", "C"):  f"{K}/Capacitor_SMD.3dshapes/C_0402_1005Metric.step",
    ("0603", "C"):  f"{K}/Capacitor_SMD.3dshapes/C_0603_1608Metric.step",
    ("0805", "C"):  f"{K}/Capacitor_SMD.3dshapes/C_0805_2012Metric.step",
    ("1206", "C"):  f"{K}/Capacitor_SMD.3dshapes/C_1206_3216Metric.step",
    # Resistors
    ("0402", "R"):  f"{K}/Resistor_SMD.3dshapes/R_0402_1005Metric.step",
    ("0603", "R"):  f"{K}/Resistor_SMD.3dshapes/R_0603_1608Metric.step",
    ("0805", "R"):  f"{K}/Resistor_SMD.3dshapes/R_0805_2012Metric.step",
    ("1206", "R"):  f"{K}/Resistor_SMD.3dshapes/R_1206_3216Metric.step",
    # Ferrite beads → inductor models
    ("0603", "FB"): f"{K}/Inductor_SMD.3dshapes/L_0603_1608Metric.step",
    ("0805", "FB"): f"{K}/Inductor_SMD.3dshapes/L_0805_2012Metric.step",
    ("1206", "FB"): f"{K}/Inductor_SMD.3dshapes/L_1206_3216Metric.step",
    # Inductors
    ("0603", "L"):  f"{K}/Inductor_SMD.3dshapes/L_0603_1608Metric.step",
    ("0805", "L"):  f"{K}/Inductor_SMD.3dshapes/L_0805_2012Metric.step",
    ("1206", "L"):  f"{K}/Inductor_SMD.3dshapes/L_1206_3216Metric.step",
    # Diodes (small SOD-like)
    ("0402", "D"):  f"{K}/Diode_SMD.3dshapes/D_SOD-323_HandSoldering.step",
    # Thermistor → resistor model
    ("1206", "RT"): f"{K}/Resistor_SMD.3dshapes/R_1206_3216Metric.step",
}

# ─── CELUS FOOTPRINT → SIZE CLASS ───────────────────────────────────────────
# Determined by analyzing pad extents in the .kicad_mod files
CELUS_SIZE_CLASS = {
    # 0402 class (~1.0×0.5mm)
    "1N4448HLP-7":           "0402",
    "GRM0335C1H8R0BA01D":    "0402",
    # 0603 class (~1.6×0.8mm)
    "04025A9R0CAT2A":        "0603",
    "CL05A104KO5NNWC":       "0603",
    "CL05A105KA5NNNC":       "0603",
    "CL05A105KO5NNNC":       "0603",
    "CL05A225KP5NSNC":       "0603",
    "CL05A225MA5NUNC":       "0603",
    "CL05B103KO5NNNC":       "0603",
    "CL05B104KB5NNWC":       "0603",
    "CL05B104KO3LNNC":       "0603",
    "CL05B331KB5NNWC":       "0603",
    "CL05B474KP5NNNC":       "0603",
    "CL05C390JB51PNC":       "0603",
    "CL05C471JB5NNWC":       "0603",
    "ERA2AEB203X":           "0603",
    "ERA2AEB3091X":          "0603",
    "ERA2ARB1692X":          "0603",
    "ERJ2GEJ103X":           "0603",
    "ERJ2GEJ330X":           "0603",
    "ERJ2RKF1001X":          "0603",
    "ERJ2RKF1003X":          "0603",
    "ERJ2RKF1201X":          "0603",
    "ERJ2RKF2201X":          "0603",
    "ERJ2RKF3002X":          "0603",
    "ERJ2RKF3301X":          "0603",
    "ERJ2RKF33R0X":          "0603",
    "ERJ2RKF3903X":          "0603",
    "ERJ2RKF5101X":          "0603",
    "ERJS02F1601X":          "0603",
    "ERJU02D1203X":          "0603",
    "ERJU02D5231X":          "0603",
    "GCM155R71C104KA55D":    "0603",
    "GCM155R71E104KE02D":    "0603",
    "GCM155R71E223KA55D":    "0603",
    "GRM155C61E475ME15D":    "0603",
    "GRM155R71H473KE14J":    "0603",
    "KGM05AR51E104KH":       "0603",
    "RC0402FR-0710ML":       "0603",
    "MPZ1608S221ATD25":      "0603",
    "MPZ1608S331ATA00":      "0603",
    # 0805 class (~2.0×1.25mm)
    "06035A220JAT2A":        "0805",
    "06036D106MAT2A":        "0805",
    "BLM18PG181SN1D":        "0805",
    "BLM18SG121TZ1D":        "0805",
    "CL10A106KO8NQNC":       "0805",
    "CL10A106MA8NRNC":       "0805",
    "CL10A475MA8NQNC":       "0805",
    "CL10B104KA8WPNC":       "0805",
    "CL10B105KA8NNNL":       "0805",
    "CL10B105KO8NNWC":       "0805",
    "CL10C102JB8NNNC":       "0805",
    "CL10C180JB8NNNC":       "0805",
    "CRCW06032K20FKEA":      "0805",
    "ERJ3EKF1002V":          "0805",
    "ERJ3EKF1003V":          "0805",
    "ERJ3EKF4300V":          "0805",
    "ERJ3EKF6041V":          "0805",
    "ERJ3GEYJ101V":          "0805",
    "GRM188R61H225KE11D":    "0805",
    "GRT188R61C475KE13D":    "0805",
    "RC0603FR-07270RL":      "0805",
    # 1206 class (~3.2×1.6mm)
    "103AT-2":               "1206",
    "BLM21PG600SN1D":        "1206",
    "CL31A106KAHNNNE":       "1206",
    "CRT0805-FX-1202ELF":    "1206",
    "ERJP06F3012V":          "1206",
}

# ─── SPECIFIC COMPONENT OVERRIDES ───────────────────────────────────────────
# Maps CELUS footprint name → 3D model path (overrides size-class logic)
SPECIFIC_MODELS = {
    # Transistors (SOT-23)
    "BC817-40-7-F":          f"{K}/Package_TO_SOT_SMD.3dshapes/SOT-23.step",
    # Supervisors (SOT-23)
    "MAX803LEXR+T":          f"{K}/Package_TO_SOT_SMD.3dshapes/SOT-23.step",
    # Schottky diodes (SMA package)
    "MBRS330T3G":            f"{K}/Diode_SMD.3dshapes/D_SMA.step",
    "SS24T3G":               f"{K}/Diode_SMD.3dshapes/D_SMA.step",
    # Small signal diodes (SOD-323)
    "1N4448HLP-7":           f"{K}/Diode_SMD.3dshapes/D_SOD-323.step",
    # Audio amp ICs (SOIC-8 equivalent, NS4150B is SOP-8)
    "NS4150B":               f"{K}/Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm.step",
    # MCU (LQFP-100)
    "LPC4322JET100E":        f"{K}/Package_QFP.3dshapes/LQFP-100_14x14mm_P0.5mm.step",
    # Audio amplifier (TQFP-48 closest match for 45-pin QFP)
    "MAX9744ETH+T":          f"{K}/Package_QFP.3dshapes/TQFP-48_7x7mm_P0.5mm.step",
    # Buck converters RT6160 (WQFN-16 ~3x3mm)
    "RT6160AWSC":            f"{K}/Package_DFN_QFN.3dshapes/QFN-16-1EP_3x3mm_P0.5mm_EP1.7x1.7mm.step",
    # Battery charger BQ24179 (DSBGA/WCSP ~56 balls, closest: QFN-48)  
    "BQ24179YBGR":           f"{K}/Package_DFN_QFN.3dshapes/QFN-48-1EP_6x6mm_P0.4mm_EP4.2x4.2mm.step",
    # USB host controller (BGA-176 for UPD720201, closest: LQFP-64)
    "UPD720201K8-711-BAC-A": f"{K}/Package_QFP.3dshapes/LQFP-64_10x10mm_P0.5mm.step",
    # Audio DSP ZL38063 (QFN-64)
    "ZL38063LDF1":           f"{K}/Package_DFN_QFN.3dshapes/QFN-64-1EP_9x9mm_P0.5mm_EP5.45x5.45mm.step",
    # Voltage regulators LM2596 (TO-263-5 / D2PAK-5)
    "LM2596S-5.0":           f"{K}/Package_TO_SOT_SMD.3dshapes/TO-263-5_TabPin3.step",
    # Optocouplers (mini-flat DIP-4)
    "PS2561FL-1Y-F3-A":      f"{K}/Package_SO.3dshapes/SOP-4_4.4x2.8mm_P1.27mm.step",
    # Relays (Omron G5LE)
    "G5LE-14-DC3":           f"{K}/Relay_THT.3dshapes/Relay_SPDT_Omron-G5LE-1.step",
    # USB-C connectors
    "USB4085-GF-A":          f"{K}/Connector_USB.3dshapes/USB_C_Receptacle_GCT_USB4085.step",
    # Tact switches (KMR2 series)
    "KMR221GLFS":            f"{K}/Button_Switch_SMD.3dshapes/SW_SPST_TL3342.step",
    # RGB LED
    "CLV1A-FKB-CK1VW1DE1BB7C3C3": f"{K}/LED_SMD.3dshapes/LED_Cree-PLCC4_2x2mm_CW.step",
    # DIP switches (Wurth 434331013822)
    "434331013822":          f"{K}/Button_Switch_SMD.3dshapes/SW_DIP_SPSTx01_Slide_Omron_A6S-110x_W8.9mm_P2.54mm.step",
    # Electrolytic caps
    "EEEFT1H221GP":          f"{K}/Capacitor_SMD.3dshapes/CP_Elec_6.3x5.4.step",
    "EEVFK1K101Q":           f"{K}/Capacitor_SMD.3dshapes/CP_Elec_8x10.5.step",
    # Large inductors
    "SRP1038CC-330M":        f"{K}/Inductor_SMD.3dshapes/L_Wuerth_HCI-1040.step",
    "XFL4020-152MEC":        f"{K}/Inductor_SMD.3dshapes/L_Coilcraft_XxL4020.step",
    "7447730":               f"{K}/Inductor_SMD.3dshapes/L_1210_3225Metric.step",
    # Crystals
    "7M-25.000MAHJ-T":       f"{K}/Crystal.3dshapes/Crystal_SMD_5032-4Pin_5.0x3.2mm.step",
    "ABM10W-24.0000MHZ-8-K1Z-T3": f"{K}/Crystal.3dshapes/Crystal_SMD_2520-4Pin_2.5x2.0mm.step",
    "ABMM-12.000MHZ-B-2-T": f"{K}/Crystal.3dshapes/Crystal_SMD_HC49-SD.step",
    "ABS05-32.768KHZ-9-T":  f"{K}/Crystal.3dshapes/Crystal_SMD_2012-2Pin_2.0x1.2mm.step",
    # Connectors - terminal blocks
    "282837-3":              f"{K}/TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal.step",
    "284391-2":              f"{K}/TerminalBlock_Phoenix.3dshapes/TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal.step",
    # Pin headers  
    "61300211121":           f"{K}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x02_P2.54mm_Vertical.step",
    "61300511021":           f"{K}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x05_P2.54mm_Vertical.step",
    "61301511121":           f"{K}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_1x15_P2.54mm_Vertical.step",
    # SD card connector (Molex 1054500101)
    "1054500101":            f"{K}/Connector_Card.3dshapes/microSD_HC_Molex_104031-0811.step",
    # Battery connector (Phoenix 1987656)
    "1987656":               f"{K}/Connector_Phoenix_MSTB.3dshapes/PhoenixContact_MSTBA_2,5_18-G-5,08_1x18_P5.08mm_Horizontal.step",
    # Antenna connector (1058TR)
    "1058TR":                f"{K}/Connector_Coaxial.3dshapes/SMA_Amphenol_132289_EdgeMount.step",
    # SD card header (3220-10-0100-00)
    "3220-10-0100-00":       f"{K}/Connector_PinHeader_2.54mm.3dshapes/PinHeader_2x05_P2.54mm_Vertical.step",
    # U.FL connectors
    "U.FL-R-SMT-1(60)":     f"{K}/Connector_Coaxial.3dshapes/U.FL_Hirose_U.FL-R-SMT-1_Vertical.step",
    # Power delivery connector
    "RAA2142204GP3#JA0":     f"{K}/Package_DFN_QFN.3dshapes/QFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm.step",
}

# ─── SKIP LIST ───────────────────────────────────────────────────────────────
# Footprints with no good standard 3D model
SKIP_FOOTPRINTS = {
    "ARDUINO_NANO",          # Dev board placeholder (0 pads)
    "CMS-2811-44E",          # SMD speaker (no standard model)
    "SPK0838HT4H-1-7",      # MEMS mic
    "MMICT5848-00-012",      # MEMS mic
    "MSM381A3729H9BPC",      # Speaker/mic module
    "O12832A-GW-TW3",       # OLED display
    "RN2483A-I RM105",      # LoRa module
    "FEATHER_M0_BASIC_PROTO", # Already has a model from Downloads
}


def get_ref_prefix(ref):
    """Extract the letter prefix from a reference designator. E.g., 'C123' → 'C'."""
    m = re.match(r'([A-Z]+)', ref)
    return m.group(1) if m else ""


def get_model_for_footprint(celus_name, reference):
    """Determine the 3D model path for a CELUS footprint."""
    # Skip known un-mappable parts
    if celus_name in SKIP_FOOTPRINTS:
        return None
    
    # Check specific overrides first
    if celus_name in SPECIFIC_MODELS:
        return SPECIFIC_MODELS[celus_name]
    
    # Check size-class mapping for standard passives
    if celus_name in CELUS_SIZE_CLASS:
        size = CELUS_SIZE_CLASS[celus_name]
        prefix = get_ref_prefix(reference)
        
        # Try exact match
        key = (size, prefix)
        if key in PASSIVE_MODELS:
            return PASSIVE_MODELS[key]
        
        # Fallback: capacitor model for unknown prefix in size class
        fallback = (size, "C")
        if fallback in PASSIVE_MODELS:
            return PASSIVE_MODELS[fallback]
    
    return None


def process_pcb(pcb_path, backup_path):
    """Read the PCB file, inject 3D models, and write back."""
    # Backup
    shutil.copy2(pcb_path, backup_path)
    print(f"Backup created: {backup_path}")
    
    with open(pcb_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    lines = content.split('\n')
    output_lines = []
    
    in_footprint = False
    fp_depth = 0
    current_fp_name = None
    current_ref = None
    has_model = False
    fp_start_idx = 0
    
    assigned = 0
    skipped = 0
    already_has = 0
    no_mapping = 0
    
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        
        # Detect start of a footprint block  
        fp_match = re.match(r'\s*\(footprint\s+"([^"]+)"', line)
        if fp_match and not in_footprint:
            in_footprint = True
            fp_depth = line.count('(') - line.count(')')
            current_fp_name = fp_match.group(1)
            current_ref = None
            has_model = False
            fp_start_idx = len(output_lines)
            output_lines.append(line)
            i += 1
            continue
        
        if in_footprint:
            fp_depth += line.count('(') - line.count(')')
            
            # Look for reference property
            ref_match = re.search(r'\(property\s+"Reference"\s+"([^"]+)"', stripped)
            if ref_match:
                current_ref = ref_match.group(1)
            ref_match2 = re.search(r'\(fp_text\s+reference\s+"([^"]+)"', stripped)
            if ref_match2:
                current_ref = ref_match2.group(1)
            
            # Check if model already exists
            if '(model ' in stripped:
                has_model = True
            
            # End of footprint block
            if fp_depth <= 0:
                if has_model:
                    already_has += 1
                    output_lines.append(line)
                else:
                    # Try to assign a model
                    celus_name = current_fp_name
                    if celus_name.startswith("CELUS:"):
                        celus_name = celus_name[6:]
                    
                    model_path = get_model_for_footprint(celus_name, current_ref or "")
                    
                    if model_path:
                        # Insert model block before the closing paren
                        # The closing ) is on this line; insert model before it
                        model_text = model_block(model_path)
                        output_lines.append(model_text.rstrip('\n'))
                        output_lines.append(line)
                        assigned += 1
                        print(f"  + {current_ref:<12} ({celus_name}) -> {os.path.basename(model_path)}")
                    elif celus_name in SKIP_FOOTPRINTS:
                        skipped += 1
                        output_lines.append(line)
                    else:
                        no_mapping += 1
                        output_lines.append(line)
                        print(f"  - {current_ref:<12} ({celus_name}) -- no mapping")
                
                in_footprint = False
                i += 1
                continue
        
        output_lines.append(line)
        i += 1
    
    # Write output
    with open(pcb_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(output_lines))
    
    print(f"\n{'='*60}")
    print(f"RESULTS:")
    print(f"  Already had models:  {already_has}")
    print(f"  Newly assigned:      {assigned}")
    print(f"  Skipped (no match):  {skipped}")
    print(f"  No mapping found:    {no_mapping}")
    print(f"  Total footprints:    {already_has + assigned + skipped + no_mapping}")
    print(f"{'='*60}")


if __name__ == "__main__":
    print("Assigning 3D models to CELUS footprints in icarus.kicad_pcb...")
    print(f"PCB: {PCB_PATH}")
    print()
    process_pcb(PCB_PATH, BACKUP_PATH)
    print("\nDone! Open KiCad and press Alt+3 to see the 3D viewer.")
