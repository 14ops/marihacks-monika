import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
board = pcbnew.LoadBoard(board_path)

# Unconnected 1: U1.D8 [/A4] at (259.1950, 93.1922) on Top Layer
#                Track [/A4] at (264.6519, 88.6606) on Layer 3 (In1.Cu)
# Need a via from U1.D8 down to Layer 3, then a track to the existing track endpoint

u1_d8 = pcbnew.VECTOR2I(pcbnew.FromMM(259.1950), pcbnew.FromMM(93.1922))
a4_track = pcbnew.VECTOR2I(pcbnew.FromMM(264.6519), pcbnew.FromMM(88.6606))

# Find the net code for /A4
a4_net = None
for fp in board.GetFootprints():
    if fp.GetReference() == "U1":
        for pad in fp.Pads():
            if str(pad.GetNumber()) == "D8":
                a4_net = pad.GetNetCode()
                break

if a4_net:
    # Add a via at U1.D8 position (Top -> In1.Cu)
    via1 = pcbnew.PCB_VIA(board)
    via1.SetPosition(u1_d8)
    via1.SetNetCode(a4_net)
    via1.SetViaType(pcbnew.VIATYPE_THROUGH)
    via1.SetDrill(pcbnew.FromMM(0.3))
    via1.SetWidth(pcbnew.FromMM(0.6))
    board.Add(via1)
    
    # Add track from via on In1.Cu to the track endpoint
    # In1.Cu is typically layer index 2 in KiCad (F.Cu=0, In1.Cu=1, In2.Cu=2... but naming varies)
    # Let's find the correct layer
    in1_cu = board.GetLayerID("In1.Cu")
    if in1_cu < 0:
        # Try other names
        for i in range(64):
            name = board.GetLayerName(i)
            if "In1" in name or "Layer 3" in name:
                in1_cu = i
                break
    
    if in1_cu >= 0:
        track1 = pcbnew.PCB_TRACK(board)
        track1.SetStart(u1_d8)
        track1.SetEnd(a4_track)
        track1.SetWidth(pcbnew.FromMM(0.15))
        track1.SetLayer(in1_cu)
        track1.SetNetCode(a4_net)
        board.Add(track1)
        print(f"Routed U1.D8 -> A4 track via In1.Cu (layer {in1_cu})")
    else:
        # Fallback: route on F.Cu
        track1 = pcbnew.PCB_TRACK(board)
        track1.SetStart(u1_d8)
        track1.SetEnd(a4_track)
        track1.SetWidth(pcbnew.FromMM(0.15))
        track1.SetLayer(pcbnew.F_Cu)
        track1.SetNetCode(a4_net)
        board.Add(track1)
        print("Routed U1.D8 -> A4 track on F.Cu (fallback)")

# Unconnected 2: Track [GND] at (258.3380, 92.3922) on Top Layer
#                C1 Pad 2 [GND] at (258.3380, 89.6146) on Bottom Layer
# Both are at the same X coordinate! Need a via to connect Top to Bottom

gnd_top = pcbnew.VECTOR2I(pcbnew.FromMM(258.3380), pcbnew.FromMM(92.3922))
c1_bot = pcbnew.VECTOR2I(pcbnew.FromMM(258.3380), pcbnew.FromMM(89.6146))

# Find GND net code
gnd_net = None
for fp in board.GetFootprints():
    if fp.GetReference() == "C1":
        for pad in fp.Pads():
            if str(pad.GetNumber()) == "2":
                gnd_net = pad.GetNetCode()
                break

if gnd_net:
    # Add a via at the GND track endpoint
    via2 = pcbnew.PCB_VIA(board)
    via2.SetPosition(gnd_top)
    via2.SetNetCode(gnd_net)
    via2.SetViaType(pcbnew.VIATYPE_THROUGH)
    via2.SetDrill(pcbnew.FromMM(0.3))
    via2.SetWidth(pcbnew.FromMM(0.6))
    board.Add(via2)
    
    # Add track on Bottom Layer from via to C1 pad
    track2 = pcbnew.PCB_TRACK(board)
    track2.SetStart(gnd_top)
    track2.SetEnd(c1_bot)
    track2.SetWidth(pcbnew.FromMM(0.15))
    track2.SetLayer(pcbnew.B_Cu)
    track2.SetNetCode(gnd_net)
    board.Add(track2)
    print(f"Routed GND track -> C1 via bottom layer")

pcbnew.SaveBoard(board_path, board)
print("Board saved with final 2 connections routed!")
