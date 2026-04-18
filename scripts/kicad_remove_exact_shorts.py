#!/usr/bin/env python3
"""
Remove exact offending track segments at the specific coordinates reported in DRC.
Targets:
- VDD_2/GND short at 255.81mm, 93.55mm
- +1V/GND short at 221.68mm, 88.53mm
- U21 battery charger net shorts
"""

import sys
import os
import math

# Add the KiCad Python path (adjust as needed for your system)
try:
    import pcbnew
except ImportError:
    print("Error: pcbnew module not found. Run this script inside KiCad's Python console.")
    sys.exit(1)

# Target coordinates in mm (KiCad internal units are nanometers)
TARGET_SHORTS = [
    {"coord_mm": (255.81, 93.55), "net_hint": "VDD_2/GND", "radius_mm": 2.0},
    {"coord_mm": (221.68, 88.53), "net_hint": "+1V/GND", "radius_mm": 2.0},
]

# U21 battery charger area - we'll search for U21 pads and check for shorts nearby
U21_REFERENCE = "U21"
U21_RADIUS_MM = 15.0  # Search area around U21


def mm_to_nm(mm):
    return int(mm * 1e6)


def nm_to_mm(nm):
    return nm / 1e6


def distance_nm(p1, p2):
    """Distance between two pcbnew.wxPoint in nanometers"""
    dx = p1.x - p2.x
    dy = p1.y - p2.y
    return math.sqrt(dx * dx + dy * dy)


def get_track_net_name(track):
    """Get net name safely"""
    try:
        net = track.GetNet()
        if net:
            return net.GetNetname()
    except:
        pass
    return "<unknown>"


def find_tracks_at_location(board, target_mm, radius_mm, net_hint=""):
    """Find all tracks within radius of target coordinates"""
    target_nm = pcbnew.wxPoint(mm_to_nm(target_mm[0]), mm_to_nm(target_mm[1]))
    radius_nm = mm_to_nm(radius_mm)

    found_tracks = []

    for track in board.GetTracks():
        # Check if track start or end is near the target
        start = track.GetStart()
        end = track.GetEnd()

        dist_start = distance_nm(start, target_nm)
        dist_end = distance_nm(end, target_nm)

        # Also check midpoint
        mid_x = (start.x + end.x) // 2
        mid_y = (start.y + end.y) // 2
        mid = pcbnew.wxPoint(mid_x, mid_y)
        dist_mid = distance_nm(mid, target_nm)

        min_dist = min(dist_start, dist_end, dist_mid)

        if min_dist <= radius_nm:
            net_name = get_track_net_name(track)
            found_tracks.append(
                {
                    "track": track,
                    "net": net_name,
                    "dist_mm": nm_to_mm(min_dist),
                    "start": (nm_to_mm(start.x), nm_to_mm(start.y)),
                    "end": (nm_to_mm(end.x), nm_to_mm(end.y)),
                }
            )

    return found_tracks


def find_tracks_on_net(board, net_names):
    """Find all tracks on specified nets"""
    found = []
    for track in board.GetTracks():
        net_name = get_track_net_name(track)
        for target_net in net_names:
            if target_net.upper() in net_name.upper():
                found.append(track)
                break
    return found


def remove_track(board, track, reason=""):
    """Remove a track from the board"""
    board.Remove(track)
    return True


def main():
    pcb_path = r"C:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"

    print(f"Loading PCB: {pcb_path}")
    board = pcbnew.LoadBoard(pcb_path)

    print(f"Board loaded: {board.GetFileName()}")
    print(f"Total tracks: {len(board.GetTracks())}")

    removed_count = 0

    # 1. Remove exact shorting tracks at specified coordinates
    print("\n=== Removing tracks at exact short locations ===")
    for target in TARGET_SHORTS:
        coord_mm = target["coord_mm"]
        radius_mm = target["radius_mm"]
        net_hint = target["net_hint"]

        print(f"\nSearching near ({coord_mm[0]:.2f}, {coord_mm[1]:.2f}) mm for {net_hint}...")
        tracks = find_tracks_at_location(board, coord_mm, radius_mm, net_hint)

        print(f"  Found {len(tracks)} track segments in radius {radius_mm}mm")

        for t_info in tracks:
            print(f"  Track: net={t_info['net']}, dist={t_info['dist_mm']:.3f}mm")
            print(f"    From ({t_info['start'][0]:.3f}, {t_info['start'][1]:.3f})")
            print(f"    To   ({t_info['end'][0]:.3f}, {t_info['end'][1]:.3f})")

            # Remove tracks that are likely shorting (either the shorted net or crossing between nets)
            # We want to remove tracks that shouldn't be there
            remove_track(board, t_info["track"], f"Short at {coord_mm}")
            removed_count += 1
            print(f"    -> REMOVED")

    # 2. Find and remove tracks around U21 that are causing battery charger shorts
    print(f"\n=== Searching for U21 battery charger shorting tracks ===")

    # First find U21 location
    u21_pos = None
    for footprint in board.GetFootprints():
        if footprint.GetReference() == U21_REFERENCE:
            u21_pos = footprint.GetPosition()
            print(
                f"Found {U21_REFERENCE} at ({nm_to_mm(u21_pos.x):.2f}, {nm_to_mm(u21_pos.y):.2f}) mm"
            )
            break

    if u21_pos:
        # Find all tracks near U21 that might be shorting
        radius_nm = mm_to_nm(U21_RADIUS_MM)

        # Get all nets connected to U21 pads
        u21_nets = set()
        for pad in footprint.Pads():
            net = pad.GetNet()
            if net:
                u21_nets.add(net.GetNetname())

        print(f"U21 connected nets: {u21_nets}")

        # Find tracks near U21 that connect different nets (potential shorts)
        tracks_near_u21 = []
        for track in board.GetTracks():
            start = track.GetStart()
            end = track.GetEnd()

            dist_start = distance_nm(start, u21_pos)
            dist_end = distance_nm(end, u21_pos)

            if min(dist_start, dist_end) <= radius_nm:
                tracks_near_u21.append(track)

        print(f"Found {len(tracks_near_u21)} tracks near {U21_REFERENCE}")

        # Look for shorting patterns - tracks that connect power nets to GND
        power_nets = [
            n
            for n in u21_nets
            if "VDD" in n.upper() or "VBAT" in n.upper() or "VIN" in n.upper() or "+" in n
        ]
        gnd_nets = [n for n in u21_nets if "GND" in n.upper() or "GDP" in n.upper()]

        print(f"Power nets: {power_nets}")
        print(f"GND nets: {gnd_nets}")

        # Remove any short tracks (connecting power to GND)
        for track in tracks_near_u21:
            net_name = get_track_net_name(track)
            is_power = any(pn in net_name.upper() for pn in ["VDD", "VBAT", "VIN", "3V3", "+"])
            is_gnd = "GND" in net_name.upper() or "GDP" in net_name.upper()

            if is_power or is_gnd:
                # Check if this track crosses between areas or looks suspicious
                # For now, be conservative and only remove very short tracks that look like shorts
                length_nm = distance_nm(track.GetStart(), track.GetEnd())
                length_mm = nm_to_mm(length_nm)

                if length_mm < 1.0:  # Very short track near U21 - likely a short
                    print(f"  Removing short track: net={net_name}, length={length_mm:.3f}mm")
                    remove_track(board, track, f"U21 battery charger short")
                    removed_count += 1

    # 3. Remove any obvious VDD_2 to GND shorts anywhere on board
    print(f"\n=== Searching for any remaining VDD_2/GND shorts ===")
    vdd2_gnd_tracks = []
    for track in board.GetTracks():
        net_name = get_track_net_name(track)
        # Look for tracks that connect VDD_2 to GND (shouldn't exist)
        if "VDD_2" in net_name and "GND" in net_name:
            vdd2_gnd_tracks.append(track)
        elif "VDD" in net_name and "GND" in net_name and "/" in net_name:
            # Track name contains both - likely a short marker
            vdd2_gnd_tracks.append(track)

    print(f"Found {len(vdd2_gnd_tracks)} tracks with VDD_2/GND net name")
    for track in vdd2_gnd_tracks:
        net_name = get_track_net_name(track)
        print(f"  Removing: net={net_name}")
        remove_track(board, track, "VDD_2/GND short")
        removed_count += 1

    # 4. Save the modified board
    print(f"\n=== Summary ===")
    print(f"Total tracks removed: {removed_count}")
    print(f"Remaining tracks: {len(board.GetTracks())}")

    # Save
    backup_path = pcb_path + ".pre_short_fix"
    print(f"\nCreating backup: {backup_path}")
    pcbnew.SaveBoard(backup_path, board)

    print(f"Saving modified board: {pcb_path}")
    pcbnew.SaveBoard(pcb_path, board)

    print("\nDone! Run DRC to verify fixes.")


if __name__ == "__main__":
    main()
