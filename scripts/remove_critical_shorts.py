#!/usr/bin/env python3
"""
Remove specific segments causing critical DRC shorts.
Target segments identified from DRC report:
- VDD_2 segment at (255.8107, 93.5484) uuid: 0edcfdb1-a482-48c8-8119-698e695cea02
- +1V segment at (221.677, 88.534)
"""

import re
import os
import shutil

PCB_PATH = r"C:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"

# Segments to remove based on DRC report
SEGMENTS_TO_REMOVE = [
    # VDD_2/GND short - remove the VDD_2 segment
    {
        "uuid": "0edcfdb1-a482-48c8-8119-698e695cea02",
        "desc": "VDD_2 segment at (255.8107, 93.5484)",
    },
    {
        "uuid": "e2f835b0-a124-4ac1-baeb-b0a369776e34",
        "desc": "VDD_2 segment ending at (255.8107, 93.5484)",
    },
    # +1V/GND short
    {"uuid": "0064b920-1f57-4764-b402-2aaca5bce348", "desc": "+1V segment at (221.677, 88.534)"},
    {
        "uuid": "e231397d-f1df-411c-9e23-577b88a806e1",
        "desc": "+1V segment ending at (221.677, 88.534)",
    },
    # U21 battery charger shorts - remove crossing segments
    # U21-SDRV segments (net 577)
    {
        "uuid": "7ef708b2-901e-4bdf-a53c-536583d6de49",
        "desc": "U21-SDRV segment (283.569, 91.577) to (283.569, 94.787)",
    },
    {
        "uuid": "893b8a40-3fd4-4058-b942-e66b4b358851",
        "desc": "U21-SDRV segment (278.809, 91.577) to (283.569, 91.577)",
    },
    # U21-BATP segments (net 573)
    {"uuid": "11207c9a-582f-4441-9495-3d89c4f525af", "desc": "U21-BATP segment at R98 pad"},
    {"uuid": "113b8825-9436-468a-a954-691ef02fdc95", "desc": "U21-BATP segment at crossing point"},
]


def find_segment_by_uuid(content, uuid):
    """Find the line range of a segment with given UUID."""
    lines = content.split("\n")
    for i, line in enumerate(lines):
        if f'uuid "{uuid}"' in line:
            # Find the start of the segment block
            j = i
            while j >= 0 and "(segment" not in lines[j]:
                j -= 1
            # Find the end of the segment block
            k = i
            while k < len(lines) and ")" not in lines[k]:
                k += 1
            return (j, k + 1)  # Return line range (inclusive start, exclusive end)
    return None


def find_segments_at_location(content, x, y, radius=0.5):
    """Find segments at/near a location."""
    segments = []
    lines = content.split("\n")
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if line.startswith("(segment"):
            seg_start = i
            seg_lines = []
            i += 1
            while i < len(lines) and ")" not in lines[i]:
                seg_lines.append(lines[i])
                i += 1
            if i < len(lines):
                seg_lines.append(lines[i])

            seg_text = "\n".join(seg_lines)

            # Extract coordinates
            start_match = re.search(r"\(start\s+([\d.]+)\s+([\d.]+)\)", seg_text)
            end_match = re.search(r"\(end\s+([\d.]+)\s+([\d.]+)\)", seg_text)
            uuid_match = re.search(r'\(uuid\s+"([^"]+)"\)', seg_text)
            net_match = re.search(r"\(net\s+(\d+)", seg_text)

            if start_match and end_match and uuid_match:
                sx, sy = float(start_match.group(1)), float(start_match.group(2))
                ex, ey = float(end_match.group(1)), float(end_match.group(2))
                uuid = uuid_match.group(1)
                net = int(net_match.group(1)) if net_match else -1

                # Check if near target
                dist_start = ((sx - x) ** 2 + (sy - y) ** 2) ** 0.5
                dist_end = ((ex - x) ** 2 + (ey - y) ** 2) ** 0.5
                dist_mid = (((sx + ex) / 2 - x) ** 2 + ((sy + ey) / 2 - y) ** 2) ** 0.5

                min_dist = min(dist_start, dist_end, dist_mid)

                if min_dist <= radius:
                    segments.append(
                        {
                            "uuid": uuid,
                            "start_line": seg_start,
                            "end_line": i,
                            "net": net,
                            "start": (sx, sy),
                            "end": (ex, ey),
                            "dist": min_dist,
                        }
                    )

        i += 1

    return segments


def main():
    print("=" * 60)
    print("Remove Critical DRC Shorting Segments")
    print("=" * 60)

    # Backup
    backup_path = PCB_PATH + ".pre_short_fix"
    if os.path.exists(PCB_PATH):
        shutil.copy2(PCB_PATH, backup_path)
        print(f"Backup: {backup_path}")

    # Read file
    with open(PCB_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    print(f"File size: {len(content)} bytes")

    segments_to_delete = []

    # 1. Remove segments by UUID
    print("\n--- Removing segments by UUID ---")
    for seg_info in SEGMENTS_TO_REMOVE:
        uuid = seg_info["uuid"]
        result = find_segment_by_uuid(content, uuid)
        if result:
            start, end = result
            print(f"Found: {seg_info['desc']} (lines {start}-{end})")
            segments_to_delete.append((start, end, uuid[:8]))
        else:
            print(f"Not found: {seg_info['desc']} ({uuid})")

    # 2. Find and remove +1V segments at (221.677, 88.534)
    print("\n--- Finding +1V segments at (221.677, 88.534) ---")
    plus1v_segs = find_segments_at_location(content, 221.677, 88.534, radius=2.0)
    for seg in plus1v_segs:
        net_names = {396: "GND", 603: "VDD_2", 4: "+1V"}
        net_name = net_names.get(seg["net"], f"Net-{seg['net']}")
        print(
            f"Found: {net_name} segment at ({seg['start'][0]:.3f}, {seg['start'][1]:.3f}) -> ({seg['end'][0]:.3f}, {seg['end'][1]:.3f})"
        )
        if seg["net"] == 4:  # +1V
            print(f"  -> Will remove (+1V segment)")
            segments_to_delete.append((seg["start_line"], seg["end_line"], seg["uuid"][:8]))

    # 3. Find and remove U21 battery charger shorting segments
    print("\n--- Finding U21 battery charger shorting segments ---")
    # U21 area is around (280, 92) based on DRC report
    u21_segments = find_segments_at_location(content, 280, 92, radius=10.0)
    u21_nets = set()
    for seg in u21_segments:
        u21_nets.add(seg["net"])

    print(f"Found {len(u21_segments)} segments in U21 area")
    print(f"Nets present: {u21_nets}")

    # Look for segments that are crossing (the U21 shorts in DRC)
    # From DRC: U21-SDRV, U21-BATN, U21-BATP are shorting
    # These are net codes that we need to find
    # Let's search for segments with these nets
    print("\n--- Finding U21 battery charger nets ---")

    # Parse all net definitions
    net_defs = {}
    for match in re.finditer(r'\(net\s+(\d+)\s+"([^"]+)"\)', content):
        net_code = int(match.group(1))
        net_name = match.group(2)
        if "U21" in net_name:
            net_defs[net_code] = net_name
            print(f"Found U21 net: {net_name} (code {net_code})")

    # Find segments on these nets
    u21_problem_segments = []
    for seg in u21_segments:
        if seg["net"] in net_defs and "U21" in net_defs[seg["net"]]:
            u21_problem_segments.append(seg)

    print(f"\nFound {len(u21_problem_segments)} U21 battery charger segments in area")

    # The DRC shows U21-BATP, U21-BATN, U21-SDRV are crossing/shorting
    # We need to remove some of these to break the shorts
    # Strategy: remove short segments that are crossing other nets
    for seg in u21_problem_segments:
        net_name = net_defs.get(seg["net"], f"Net-{seg['net']}")
        length = (
            (seg["end"][0] - seg["start"][0]) ** 2 + (seg["end"][1] - seg["start"][1]) ** 2
        ) ** 0.5

        # Remove very short segments that are likely causing shorts
        if length < 1.0:  # Less than 1mm
            print(f"Removing short {net_name} segment: length={length:.3f}mm")
            segments_to_delete.append((seg["start_line"], seg["end_line"], seg["uuid"][:8]))

    # 4. Also look for segments that connect VDD_2 to GND via the net name
    print("\n--- Looking for VDD_2/GND merged net segments ---")
    vdd2_gnd_matches = re.findall(
        r'\(net\s+(\d+)\s+"(VDD_2/GND[^"]*|[^"]*VDD_2[^"]*GND[^"]*|[^"]*GND[^"]*VDD_2[^"]*)"\)',
        content,
    )
    if vdd2_gnd_matches:
        print(f"Found VDD_2/GND merged nets: {vdd2_gnd_matches}")
    else:
        print("No VDD_2/GND merged nets found")

    # 5. Remove all identified segments
    print(f"\n{'=' * 40}")
    print(f"Total segments to remove: {len(segments_to_delete)}")

    if segments_to_delete:
        # Sort by start line (descending) to remove from end first
        segments_to_delete.sort(key=lambda x: x[0], reverse=True)

        lines = content.split("\n")
        for start, end, uuid_short in segments_to_delete:
            # Get segment info for logging
            segment_text = "\n".join(lines[start : end + 1]) if start < len(lines) else ""
            net_match = re.search(r"\(net\s+(\d+)", segment_text)
            net = int(net_match.group(1)) if net_match else -1
            net_names = {396: "GND", 603: "VDD_2", 4: "+1V"}
            net_name = net_names.get(net, f"Net-{net}")

            print(f"Removing: {net_name} segment (uuid: {uuid_short}...)")
            del lines[start : end + 1]

        content = "\n".join(lines)

        # Save
        with open(PCB_PATH, "w", encoding="utf-8") as f:
            f.write(content)

        print(f"\nSaved modified PCB file")
        print(f"Original segments: {content.count('(segment') + len(segments_to_delete)}")
        print(f"Remaining segments: {content.count('(segment')}")

    print(f"\n{'=' * 60}")
    print("DONE!")
    print("Next: Run DRC in KiCad to verify fixes")
    print("=" * 60)


if __name__ == "__main__":
    main()
