# Simple test to see what's available
import pcbnew

print("pcbnew imported successfully")
board = pcbnew.GetBoard()
print(f"Board type: {type(board)}")
print(f"Board repr: {repr(board)}")
# Try to see what methods are available
methods = [method for method in dir(board) if not method.startswith("_")]
print(f"Available methods (first 20): {methods[:20]}")
