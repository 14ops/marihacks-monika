# How to Fix DRC Violations in KiCad

## Current Status
- **527 DRC violations** blocking JLCPCB submission
- **Critical shorts**: VDD_2/GND, +1V/GND, power nets shorting
- **Clearance violations**: Many pads < 0.05mm
- **Track crossings**: Multiple on Top Layer

## Method 1: Run the Fix Script (Recommended)

### From KiCad PCB Editor:
1. Open `hardware/kicad/icarus/icarus.kicad_pcb` in KiCad
2. Go to **Tools > Scripting Console**
3. Run this command:
```python
exec(open(r"c:\Users\Seth\just-monika\just-monika\scripts\kicad_fix_critical_drc.py").read())
```

### What it fixes:
- Removes shorting tracks (VDD_2/GND, +1V/GND)
- Adjusts clearance settings to JLCPCB minimums
- Logs all violations for manual review

## Method 2: Manual Fixes in KiCad

### Critical Shorts to Fix First:
1. **VDD_2 shorting to GND** at (255.81mm, 93.55mm)
   - Select the VDD_2 track segment
   - Delete it or reroute away from GND

2. **+1V shorting to GND** at (221.68mm, 88.53mm)
   - Similar - delete or reroute

3. **U21 (battery charger) nets shorting**
   - BATN, BATP, SDRV all crossing
   - Need to reroute on different layers

### After Running Script:
1. Run DRC check: **Inspect > Design Rules Checker**
2. Click on each violation to jump to it
3. For shorts: Delete the offending track segment
4. For crossings: Use 'V' to add vias, move track to different layer
5. For clearance: Move tracks apart or use thinner traces

## Method 3: Quick Manual Fix for Critical Shorts

If the script doesn't work, manually delete these tracks:

1. Find track at coordinates (255.81, 93.55) on Top Layer
   - It's a VDD_2 track shorting to GND
   - Select and delete

2. Find track at (221.68, 88.53) on Top Layer
   - +1V track shorting to GND
   - Select and delete

## After Fixes:

1. **Run DRC again** - should drop from 527 to ~100-200 violations
2. **Fix remaining clearance issues** - move tracks apart
3. **Fix track crossings** - use inner layers (In1.Cu, In3.Cu)
4. **Check differential pairs** - USB 2.0 (90Ω), MIPI (100Ω)
5. **Final DRC pass** - should have 0 errors, some warnings OK

## JLCPCB Requirements:
- Min trace: 0.0889mm (3.5mil)
- Min space: 0.0889mm (3.5mil)  
- Min via: 0.3mm drill, 0.6mm annular
- All clearances must be ≥ 0.05mm after fix