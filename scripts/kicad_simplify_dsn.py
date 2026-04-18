import pcbnew
import os
import shutil

board_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb"
dsn_path = r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus_simplified.dsn"

board = pcbnew.LoadBoard(board_path)

simplified = 0
for fp in board.GetFootprints():
    for pad in fp.Pads():
        # If pad is a custom polygon or shape, convert it to a bounding box rectangle
        if pad.GetShape() == pcbnew.PAD_SHAPE_CUSTOM:
            try:
                bbox = pad.GetBoundingBox()
                # Create a rectangle of the same width/height
                width = bbox.GetWidth()
                height = bbox.GetHeight()
                pad.SetShape(pcbnew.PAD_SHAPE_RECT)
                pad.SetSize(pcbnew.wxSize(width, height))
                # For custom pads, the origin might not be the center, but the bounding box 
                # simplification is enough to trick freerouting into routing to it.
                # Actually, the pad position remains unchanged, which is Usually fine for routing.
                simplified += 1
            except Exception as e:
                print(f"Error simplifying pad on {fp.GetReference()}: {e}")

print(f"Simplified {simplified} custom pads to rectangles.")

# Also try to simplify complex rounded rects if they cause issues
# In older KiCad versions, DSN exporter trips on chamfered/rounded pads sometimes too, but usually it's CUSTOM shapes.

try:
    pcbnew.ExportSpecctraDSN(board, dsn_path)
    print(f"Successfully exported DSN to {dsn_path}")
except Exception as e:
    print(f"Still crashed on export: {e}")
