import pcbnew
import os

paths = [
    r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus\icarus.kicad_pcb",
    r"c:\Users\Seth\just-monika\just-monika\hardware\kicad\icarus_restore\icarus.kicad_pcb"
]

for board_path in paths:
    if os.path.exists(board_path):
        try:
            board = pcbnew.LoadBoard(board_path)
            fps_to_remove = []
            for fp in board.GetFootprints():
                ref = fp.GetReference()
                if ref.startswith("ARDUINO_NANO"):
                    fps_to_remove.append(fp)
                elif ref == "LCD1":
                    fps_to_remove.append(fp)
            
            if not fps_to_remove:
                print(f"No legacy footprints found in {board_path}.")
                continue

            for fp in fps_to_remove:
                print(f"Removing '{fp.GetReference()}' from {board_path}")
                board.RemoveNative(fp) if hasattr(board, 'RemoveNative') else board.Remove(fp)
            
            pcbnew.SaveBoard(board_path, board)
            print(f"Saved {board_path}")
        except Exception as e:
            print(f"Failed to process {board_path}: {e}")
