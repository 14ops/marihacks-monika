#!/usr/bin/env python3
"""
Remove exact shorting tracks from KiCad PCB file by parsing S-expression directly.
This script works without KiCad - it parses the PCB file as text.

Target shorts:
- VDD_2/GND short at (255.81, 93.55) mm
- +1V/GND short at (221.68, 88.53) mm
"""

import re
import os
import shutil
from typing import List, Tuple, Dict

# File paths
PCB_PATH = r"C:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"

# Target coordinates and net codes
TARGET_SHORTS = [
    {"coord_mm": (255.81, 93.55), "radius_mm": 2.0, "net_hint": "VDD_2", "desc": "VDD_2/GND short"},
    {"coord_mm": (221.68, 88.53), "radius_mm": 2.0, "net_hint": "+1V", "desc": "+1V/GND short"},
]

# Net codes (from grep output)
GND_NET = 396
VDD2_NET = 603
P1V_NET = 4


def mm_to_kicad_units(mm: float) -> float:
    """KiCad stores coordinates in mm in the file."""
    return mm


def distance_mm(x1: float, y1: float, x2: float, y2: float) -> float:
    """Calculate distance between two points in mm."""
    return ((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5


def find_segments_near_coord(
    content: str, coord_mm: Tuple[float, float], radius_mm: float, target_net: int
) -> List[Dict]:
    """Find all segment entries near the given coordinates."""
    segments = []

    # Pattern to match segment blocks
    # Using a more flexible pattern that captures the full segment
    segment_pattern = r"\(segment\s*\(([^)]*)\)\s*\(([^)]*)\)\s*\(([^)]*)\)\s*\(([^)]*)\)\s*\(([^)]*)\)\s*\(([^)]*)\)\s*\)"

    # Simpler approach: find all segments and parse them line by line
    lines = content.split("\n")
    i = 0
    segment_start = -1

    while i < len(lines):
        line = lines[i].strip()

        if line.startswith("(segment"):
            segment_start = i
            segment_lines = []
            i += 1
            while i < len(lines) and ")" not in lines[i]:
                segment_lines.append(lines[i])
                i += 1
            if i < len(lines):
                segment_lines.append(lines[i])  # closing )

            # Parse segment
            segment_text = "\n".join(segment_lines)

            # Extract start, end, net
            start_match = re.search(r"\(start\s+([\d.]+)\s+([\d.]+)\)", segment_text)
            end_match = re.search(r"\(end\s+([\d.]+)\s+([\d.]+)\)", segment_text)
            net_match = re.search(r"\(net\s+(\d+)", segment_text)

            if start_match and end_match and net_match:
                start_x = float(start_match.group(1))
                start_y = float(start_match.group(2))
                end_x = float(end_match.group(1))
                end_y = float(end_match.group(2))
                net_code = int(net_match.group(1))

                # Check if near target coordinate
                dist_start = distance_mm(start_x, start_y, coord_mm[0], coord_mm[1])
                dist_end = distance_mm(end_x, end_y, coord_mm[0], coord_mm[1])
                mid_x = (start_x + end_x) / 2
                mid_y = (start_y + end_y) / 2
                dist_mid = distance_mm(mid_x, mid_y, coord_mm[0], coord_mm[1])

                min_dist = min(dist_start, dist_end, dist_mid)

                if min_dist <= radius_mm:
                    segments.append(
                        {
                            "start_line": segment_start,
                            "end_line": i,
                            "start": (start_x, start_y),
                            "end": (end_x, end_y),
                            "net": net_code,
                            "dist": min_dist,
                        }
                    )

        i += 1

    return segments


def remove_segments_from_content(content: str, segments_to_remove: List[Dict]) -> str:
    """Remove specified segments from the content. Work backwards to preserve line numbers."""
    lines = content.split("\n")

    # Sort by start_line in descending order to remove from end first
    segments_to_remove.sort(key=lambda s: s["start_line"], reverse=True)

    for seg in segments_to_remove:
        start = seg["start_line"]
        end = seg["end_line"]
        # Remove lines from start to end (inclusive)
        del lines[start : end + 1]

    return "\n".join(lines)


def main():
    print("=" * 60)
    print("KiCad PCB Short Track Remover")
    print("=" * 60)

    # Create backup
    backup_path = PCB_PATH + ".backup_" + str(int(os.path.getmtime(PCB_PATH)))
    if os.path.exists(PCB_PATH):
        shutil.copy2(PCB_PATH, backup_path)
        print(f"Backup created: {backup_path}")

    # Read PCB file
    print(f"\nReading PCB file: {PCB_PATH}")
    with open(PCB_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    print(f"File size: {len(content)} bytes")

    # Count total segments
    segment_count = content.count("(segment")
    print(f"Total segments in file: {segment_count}")

    all_segments_to_remove = []

    # Find and remove segments for each target
    for target in TARGET_SHORTS:
        coord = target["coord_mm"]
        radius = target["radius_mm"]
        net_hint = target["net_hint"]
        desc = target["desc"]

        print(f"\n{'=' * 40}")
        print(f"Searching for: {desc}")
        print(f"Location: ({coord[0]:.2f}, {coord[1]:.2f}) mm, radius: {radius} mm")

        # Determine which net to look for
        if "VDD_2" in net_hint:
            target_net = VDD2_NET
        elif "+1V" in net_hint:
            target_net = P1V_NET
        else:
            target_net = None

        # Find segments near the coordinate
        found_segments = find_segments_near_coord(content, coord, radius, target_net)

        print(f"Found {len(found_segments)} segments near this location:")

        for seg in found_segments:
            net_name = {GND_NET: "GND", VDD2_NET: "VDD_2", P1V_NET: "+1V"}.get(
                seg["net"], f"Net-{seg['net']}"
            )
            print(
                f"  - Net: {net_name} ({seg['net']}), "
                f"Start: ({seg['start'][0]:.3f}, {seg['start'][1]:.3f}), "
                f"End: ({seg['end'][0]:.3f}, {seg['end'][1]:.3f}), "
                f"Distance: {seg['dist']:.3f} mm"
            )
            all_segments_to_remove.append(seg)

    # Also search for any segments that connect VDD_2 directly to GND
    print(f"\n{'=' * 40}")
    print("Searching for direct VDD_2/GND connections...")

    # Look for segments with suspicious net names that contain both VDD and GND
    # (These are usually created when a short is detected)
    lines = content.split("\n")
    for i, line in enumerate(lines):
        if "(net" in line:
            match = re.search(r'\(net\s+(\d+)\s+"([^"]*)"', line)
            if match:
                net_code = int(match.group(1))
                net_name = match.group(2)
                # Check if this is a shorted net name (contains both VDD and GND)
                if "VDD" in net_name.upper() and "GND" in net_name.upper():
                    print(f"  Found shorted net definition: {net_name} (net {net_code})")

    # Remove all identified segments
    print(f"\n{'=' * 40}")
    print(f"Total segments to remove: {len(all_segments_to_remove)}")

    if all_segments_to_remove:
        new_content = remove_segments_from_content(content, all_segments_to_remove)

        # Save modified file
        print(f"\nSaving modified PCB file...")
        with open(PCB_PATH, "w", encoding="utf-8") as f:
            f.write(new_content)

        # Verify
        new_segment_count = new_content.count("(segment")
        removed = segment_count - new_segment_count
        print(f"Removed {removed} segments")
        print(f"Remaining segments: {new_segment_count}")
    else:
        print("No segments found to remove.")

    print(f"\n{'=' * 60}")
    print("DONE!")
    print("Next steps:")
    print("1. Open the PCB in KiCad")
    print("2. Run DRC (Inspect > Design Rules Checker)")
    print("3. Check if critical shorts are resolved")
    print("=" * 60)


if __name__ == "__main__":
    main()
