/**
 * Just Monika — Enclosure Design
 * 3D-printable two-piece snap-fit case for the AI companion device.
 *
 * Designed for: FDM printing, 0.2mm layer height, PLA/PETG
 * Board size: 80mm x 80mm PCB
 * Overall: ~90mm x 90mm x 45mm (with speaker + Orange Pi height)
 *
 * Usage:
 *   openscad -o top.stl -D 'part="top"' enclosure.scad
 *   openscad -o bottom.stl -D 'part="bottom"' enclosure.scad
 *   openscad -D 'part="assembly"' enclosure.scad  (preview)
 */

// ============================================================
// PARAMETERS
// ============================================================

// Which part to render
part = "assembly";  // "top", "bottom", or "assembly"

// PCB dimensions
pcb_width = 80;
pcb_depth = 80;
pcb_thickness = 1.6;
pcb_corner_radius = 3;

// Enclosure dimensions
wall_thickness = 2.5;
bottom_thickness = 2;
top_thickness = 2;
enclosure_width = pcb_width + wall_thickness * 2 + 1;   // +1mm clearance
enclosure_depth = pcb_depth + wall_thickness * 2 + 1;
enclosure_height = 45;
corner_radius = 5;

// Split height (where top meets bottom)
split_height = 25;  // Bottom section is 25mm, top is 20mm

// PCB standoff dimensions
standoff_height = 5;
standoff_outer_diameter = 5;
standoff_inner_diameter = 2.5;  // M2.5 screw
standoff_positions = [
    [5, 5],      // Front-left
    [75, 5],     // Front-right
    [5, 75],     // Back-left
    [75, 75],    // Back-right
];

// Speaker grille
speaker_diameter = 40;
speaker_x = enclosure_width / 2;
speaker_y = enclosure_depth / 2;
grille_hole_diameter = 2;
grille_spacing = 3.5;

// OLED display window
oled_width = 32;    // Visible area of 1.3" OLED
oled_height = 16;
oled_x = enclosure_width / 2;
oled_y = 20;  // Offset toward front

// Microphone port
mic_diameter = 4;
mic_x = enclosure_width - 10;
mic_y = enclosure_depth / 2;

// USB-C cutout
usbc_width = 10;
usbc_height = 4;
usbc_y = enclosure_depth / 2;

// LED ring window (circular cutout in top)
led_ring_outer = 50;
led_ring_inner = 38;
led_ring_x = enclosure_width / 2;
led_ring_y = enclosure_depth / 2;

// Snap-fit clip dimensions
clip_width = 8;
clip_depth = 1.5;
clip_height = 3;
clip_positions = [
    [enclosure_width / 2, 0],              // Front center
    [enclosure_width / 2, enclosure_depth], // Back center
    [0, enclosure_depth / 2],              // Left center
    [enclosure_width, enclosure_depth / 2], // Right center
];

// Ventilation slot dimensions
vent_width = 20;
vent_height = 1.5;
vent_spacing = 3;
vent_count = 4;

// ============================================================
// MODULES
// ============================================================

module rounded_box(w, d, h, r) {
    hull() {
        translate([r, r, 0])
            cylinder(h=h, r=r, $fn=32);
        translate([w-r, r, 0])
            cylinder(h=h, r=r, $fn=32);
        translate([r, d-r, 0])
            cylinder(h=h, r=r, $fn=32);
        translate([w-r, d-r, 0])
            cylinder(h=h, r=r, $fn=32);
    }
}

module speaker_grille(diameter, hole_d, spacing) {
    // Hexagonal pattern of holes
    radius = diameter / 2;
    for (x = [-radius : spacing : radius]) {
        for (y = [-radius : spacing * sin(60) : radius]) {
            offset_x = (round(y / (spacing * sin(60))) % 2) * spacing / 2;
            px = x + offset_x;
            py = y;
            if (sqrt(px*px + py*py) < radius - hole_d) {
                translate([px, py, 0])
                    cylinder(d=hole_d, h=top_thickness + 1, $fn=12);
            }
        }
    }
}

module led_ring_diffuser() {
    // Annular ring cutout for LED light diffusion
    difference() {
        cylinder(d=led_ring_outer, h=top_thickness + 1, $fn=64);
        translate([0, 0, -0.5])
            cylinder(d=led_ring_inner, h=top_thickness + 2, $fn=64);
    }
}

module snap_clip() {
    // Snap-fit clip profile
    hull() {
        cube([clip_width, clip_depth, clip_height - 1]);
        translate([0, 0, clip_height - 1])
            cube([clip_width, clip_depth * 0.5, 1]);
    }
}

module pcb_standoff() {
    difference() {
        cylinder(d=standoff_outer_diameter, h=standoff_height, $fn=24);
        translate([0, 0, -0.5])
            cylinder(d=standoff_inner_diameter, h=standoff_height + 1, $fn=24);
    }
}

// ============================================================
// BOTTOM HALF
// ============================================================

module bottom_case() {
    pcb_offset_x = (enclosure_width - pcb_width) / 2;
    pcb_offset_y = (enclosure_depth - pcb_depth) / 2;

    difference() {
        // Outer shell
        rounded_box(enclosure_width, enclosure_depth, split_height, corner_radius);

        // Hollow interior
        translate([wall_thickness, wall_thickness, bottom_thickness])
            rounded_box(
                enclosure_width - wall_thickness * 2,
                enclosure_depth - wall_thickness * 2,
                split_height,
                corner_radius - wall_thickness
            );

        // USB-C cutout (side wall)
        translate([-1, usbc_y - usbc_width/2, standoff_height + pcb_thickness])
            cube([wall_thickness + 2, usbc_width, usbc_height]);

        // Ventilation slots (opposite side from USB-C)
        for (i = [0 : vent_count - 1]) {
            translate([
                enclosure_width - wall_thickness - 1,
                enclosure_depth/2 - vent_width/2,
                8 + i * vent_spacing
            ])
                cube([wall_thickness + 2, vent_width, vent_height]);
        }

        // Bottom ventilation slots
        for (i = [0 : vent_count - 1]) {
            translate([
                enclosure_width/2 - vent_width/2,
                wall_thickness + 1,
                8 + i * vent_spacing
            ])
            rotate([90, 0, 0])
                cube([vent_width, vent_height, wall_thickness + 2]);
        }
    }

    // PCB standoffs
    for (pos = standoff_positions) {
        translate([pcb_offset_x + pos[0], pcb_offset_y + pos[1], bottom_thickness])
            pcb_standoff();
    }

    // Snap-fit receivers (slots in the wall)
    // These are part of the bottom — clips on top engage with the lip
}

// ============================================================
// TOP HALF
// ============================================================

module top_case() {
    top_height = enclosure_height - split_height;

    difference() {
        // Outer shell
        rounded_box(enclosure_width, enclosure_depth, top_height, corner_radius);

        // Hollow interior
        translate([wall_thickness, wall_thickness, -0.1])
            rounded_box(
                enclosure_width - wall_thickness * 2,
                enclosure_depth - wall_thickness * 2,
                top_height - top_thickness + 0.1,
                corner_radius - wall_thickness
            );

        // Speaker grille (top face)
        translate([speaker_x, speaker_y, top_height - top_thickness - 0.5])
            speaker_grille(speaker_diameter, grille_hole_diameter, grille_spacing);

        // OLED display window (rectangular cutout)
        translate([oled_x - oled_width/2, oled_y - oled_height/2, top_height - top_thickness - 0.5])
            cube([oled_width, oled_height, top_thickness + 1]);

        // LED ring diffuser channel (recessed ring)
        translate([led_ring_x, led_ring_y, top_height - top_thickness - 0.5])
            led_ring_diffuser();

        // Microphone port (small hole in side wall)
        translate([mic_x, mic_y, top_height / 2])
            rotate([0, 90, 0])
                cylinder(d=mic_diameter, h=wall_thickness + 2, $fn=16);
    }

    // Snap-fit clips
    // Front and back clips
    translate([enclosure_width/2 - clip_width/2, wall_thickness * 0.3, 0])
        snap_clip();
    translate([enclosure_width/2 - clip_width/2, enclosure_depth - wall_thickness * 0.3 - clip_depth, 0])
        snap_clip();
    // Side clips
    translate([wall_thickness * 0.3, enclosure_depth/2 - clip_width/2, 0])
        rotate([0, 0, 90])
            snap_clip();
    translate([enclosure_width - wall_thickness * 0.3 - clip_depth, enclosure_depth/2 - clip_width/2, 0])
        rotate([0, 0, 90])
            snap_clip();
}

// ============================================================
// RENDER
// ============================================================

if (part == "bottom") {
    bottom_case();
}
else if (part == "top") {
    // Flip upside down for printing
    translate([0, 0, enclosure_height - split_height])
        rotate([180, 0, 0])
            top_case();
}
else if (part == "assembly") {
    // Show assembled view
    color("SlateGray", 0.8)
        bottom_case();

    color("DimGray", 0.6)
        translate([0, 0, split_height])
            top_case();

    // Show PCB position (reference)
    pcb_offset_x = (enclosure_width - pcb_width) / 2;
    pcb_offset_y = (enclosure_depth - pcb_depth) / 2;
    color("Green", 0.3)
        translate([pcb_offset_x, pcb_offset_y, bottom_thickness + standoff_height])
            rounded_box(pcb_width, pcb_depth, pcb_thickness, pcb_corner_radius);
}
