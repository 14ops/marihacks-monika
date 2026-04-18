import pcbnew

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
board = pcbnew.LoadBoard(board_path)

# 14 unconnected pairs extracted from DRC report
# Format: (pad1_ref, pad1_num, pad2_ref, pad2_num, net_name)
UNCONNECTED = [
    ("U1", "D8", "R7", None, "/A4"),       # U1.D8 -> track end, but R7 is nearby
    ("U1", "D9", "R7", "1", "/A5"),         # U1.D9 -> R7.1
    ("U13", "42", "U1", "E2", "/U2D1_N"),   # U13.42 -> U1.E2
    ("R6", "2", "U1", "F3", "/sheet_1_Microcontroller/USB0_RREF"),
    ("U21", "F4", "R101", "2", "/sheet_34_Battery Manageme.../ILIM"),
    ("U13", "69", None, None, "GND"),       # GND track stub
    ("U1", "D4", None, None, "GND"),        # GND via nearby
    ("U1", "C8", None, None, "GND"),        # GND via nearby
    ("MK2", "3", None, None, "GND"),        # GND track stub
    ("MK3", "3", None, None, "GND"),        # GND track stub
    ("J1", "8", "U1", "G3", "Net-(U1-TDI)"),
    ("U21", "G6", "R97", "2", "Net-(U21-BATN)"),
    ("R96", "2", "U21", "F5", "Net-(U21-PROG)"),
    ("U21", "F6", "C210", "1", "Net-(U21-SDRV)"),
]

# Build reference -> footprint lookup
fp_map = {}
for fp in board.GetFootprints():
    fp_map[fp.GetReference()] = fp

def get_pad_pos(ref, pad_num):
    """Get pad position for a given reference and pad number."""
    fp = fp_map.get(ref)
    if not fp:
        return None, None
    for pad in fp.Pads():
        if str(pad.GetNumber()) == str(pad_num):
            return pad.GetPosition(), pad.GetNetCode()
    return None, None

def add_track(board, start, end, net_code, layer=pcbnew.F_Cu, width=pcbnew.FromMM(0.15)):
    """Add a single track segment."""
    track = pcbnew.PCB_TRACK(board)
    track.SetStart(start)
    track.SetEnd(end)
    track.SetWidth(width)
    track.SetLayer(layer)
    track.SetNetCode(net_code)
    board.Add(track)
    return track

def route_L(board, p1, p2, net_code, layer=pcbnew.F_Cu, width=pcbnew.FromMM(0.15)):
    """Route an L-shaped path between two points (horizontal then vertical)."""
    mid = pcbnew.VECTOR2I(p2.x, p1.y)  # horizontal first, then vertical
    add_track(board, p1, mid, net_code, layer, width)
    add_track(board, mid, p2, net_code, layer, width)

routed = 0

# Route each pair
for entry in UNCONNECTED:
    ref1 = entry[0]
    pad1 = entry[1]
    ref2 = entry[2]
    pad2 = entry[3]
    net_name = entry[4]
    
    pos1, nc1 = get_pad_pos(ref1, pad1)
    if not pos1:
        print(f"SKIP: Can't find {ref1}.{pad1}")
        continue
    
    if ref2 and pad2:
        pos2, nc2 = get_pad_pos(ref2, pad2)
        if not pos2:
            print(f"SKIP: Can't find {ref2}.{pad2}")
            continue
        
        # Use nc1 as the net code (both should be the same net)
        net_code = nc1 if nc1 > 0 else nc2
        
        # Route L-shaped connection
        route_L(board, pos1, pos2, net_code)
        routed += 1
        print(f"Routed: {ref1}.{pad1} -> {ref2}.{pad2} [{net_name}]")
    
    elif net_name == "GND":
        # For GND connections, find the nearest GND via or track endpoint
        # and route to it. For now, just add a short stub to the nearest
        # GND pad on an adjacent component.
        gnd_net = nc1
        
        # Find nearest GND pad from another footprint
        best_dist = float('inf')
        best_pos = None
        for fp in board.GetFootprints():
            if fp.GetReference() == ref1:
                continue
            for pad in fp.Pads():
                if pad.GetNetCode() == gnd_net:
                    dp = pad.GetPosition()
                    dx = abs(dp.x - pos1.x)
                    dy = abs(dp.y - pos1.y)
                    dist = (dx**2 + dy**2)**0.5
                    if dist < best_dist and dist > pcbnew.FromMM(0.5):
                        best_dist = dist
                        best_pos = dp
        
        if best_pos and best_dist < pcbnew.FromMM(20):  # Only if within 20mm
            route_L(board, pos1, best_pos, gnd_net)
            routed += 1
            print(f"Routed GND: {ref1}.{pad1} -> nearest GND pad ({best_dist/1e6:.2f}mm)")
        else:
            print(f"SKIP GND: {ref1}.{pad1} - no nearby GND pad found")
    else:
        print(f"SKIP: {ref1}.{pad1} - no target pad specified")

pcbnew.SaveBoard(board_path, board)
print(f"\nRouted {routed} connections. Board saved.")
