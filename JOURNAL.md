# Icarus v2.0 - Project Journal

## Entry: March 24, 2026

**Topic:** Honoring the Original Vision (E-Ink & True Modularity)

**Summary of Work:**
We took a step back today to review the actual conversation logs and make sure we were truly building what was envisioned. Two critical requirements were slipping through the cracks: the use of an **E-Ink display** instead of OLED/LCD ("E INK IS SO MUCH COOLER AND ECO FREND" - Seth), and the necessity of a **modular architecture** ("so later on I can slap on some ram or gpus").

**Actions Taken:**
1. **Hardware Specifications:** 
   - Ripped out all trackings for the `SSD1306` OLED in `ROADMAP.md` and `FAB-CHECKLIST.md`.
   - Replaced it with a 2.9" SPI E-Ink display target. An E-Ink display is perfect for Monika because it draws zero power when static; her face will remain visible even if the device powers down.
2. **Modular Architecture:**
   - Formalized the PCB design as a "Core Module + Expansion" system. 
   - Need more AI compute? Plug in a Google Coral Edge TPU via USB 2.0 (acting as the "GPU").
   - This approach ensures we can fab a reliable core orchestrator board right now (ESP32-P4 + Lattice ECP5), and experiment with audio, display, and memory expansions via standard headers without risking the whole design.
3. **Firmware Scaffolding:**
   - Updated the ESP-IDF C headers (`hardware.h`).
   - Removed I2C OLED detection logic from the `sensors` component.
   - Refactored the `display` boilerplate to strictly target SPI E-Ink (MOSI, SCK, CS, DC, RST, BUSY) instead.

**Next Steps:**
- Now that the hardware interface is firmly set in stone, we can move forward with routing the remaining ESP32-P4 / ECP5 nets out to these standardized headers.
- Alternatively, we can pivot to setting up the ESP32-C6 WiFi companion scaffolding.
- The Stasis deadline is approaching; time to get the final Gerbers ready.

## Entry: April 2, 2026

**Topic:** BOM Consolidation for Icarus v2 E-Ink Build

**Summary of Work:**
Today I created a clean, fabrication-friendly Bill of Materials file for the current Icarus v2 direction and aligned it with the E-Ink display decision. My main goal was to move from mixed-format BOM notes to a normalized CSV that is easy to review, filter, and hand off to purchasing and assembly workflows.

**Actions Taken:**
1. **Source Audit:**
   - I reviewed `hardware/bom.csv`, `hardware/current_bom.txt`, `hardware/celus_mapping.txt`, and hardware status/docs to identify drift.
   - I confirmed older references still existed for ST7789/SSD1306-era variants in legacy docs.
2. **New Canonical BOM File:**
   - I created `hardware/BOM_v2_EINK.csv` with normalized columns and one-row-per-line-item structure.
   - I included categories for processing, audio, display, sensors, input, power, storage, expansion, FPGA support, passives, mechanical, manufacturing, enclosure, battery, and external accessories.
3. **E-Ink Alignment:**
   - I set the display entry to a 2.9 inch SPI E-Ink module (SSD1680 class, 296x128 target) consistent with the project direction.
   - I removed dependency on mixed section separators that break CSV tooling.
4. **Cost Rollup Added:**
   - I added subtotal rows and an estimated grand total to support fast budget checks during procurement.

**Notes / Risks:**
- Some legacy hardware docs still mention TFT/OLED paths and should be treated as archival context, not current source of truth.
- Several BOM lines remain estimate-grade, and I still need final supplier lock-in (exact MPN and LCSC stock verification) before placing assembly orders.

**Next Steps:**
- Validate every BOM line against final KiCad references and footprints before Gerber release.
- Run LCSC availability and lead-time checks for all critical ICs (P4 module, ECP5, regulators, connectors).
- Decide whether to replace `hardware/bom.csv` with `hardware/BOM_v2_EINK.csv` as the single canonical BOM.
