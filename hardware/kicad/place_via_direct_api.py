#!/usr/bin/env python3
"""
Direct KiCad API connection to place expansion headers.
Connects to the IPC socket: ipc://C:\Users\Seth\AppData\Local\Temp\kicad\api.sock
"""

import socket
import json
import os
import time

SOCKET_PATH = r'C:\Users\Seth\AppData\Local\Temp\kicad\api.sock'

def connect_to_kicad():
    """Connect to KiCad's IPC socket"""
    if not os.path.exists(SOCKET_PATH):
        print(f"ERROR: Socket not found at {SOCKET_PATH}")
        print("Make sure KiCad is running with API enabled")
        return None
    
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(SOCKET_PATH)
        print(f"Connected to KiCad API at {SOCKET_PATH}")
        return sock
    except Exception as e:
        print(f"ERROR: Could not connect: {e}")
        return None

def send_command(sock, method, params=None):
    """Send a command to KiCad API"""
    command = {
        "id": 1,
        "method": method,
        "params": params or {}
    }
    try:
        sock.send(json.dumps(command).encode('utf-8') + b'\n')
        response = sock.recv(8192).decode('utf-8')
        return json.loads(response.strip())
    except Exception as e:
        return {"error": str(e)}

def main():
    print("=" * 60)
    print("KiCad API - Direct Socket Connection")
    print("=" * 60)
    print(f"Target socket: {SOCKET_PATH}")
    print()
    
    # Check if socket exists
    if not os.path.exists(SOCKET_PATH):
        print("Socket NOT FOUND!")
        print()
        print("Alternative: Use KiCad's built-in scripting:")
        print("  1. Open KiCad PCB Editor")
        print("  2. Go to Tools > Scripting Console")
        print("  3. Paste this code:")
        print()
        print("  import pcbnew")
        print("  board = pcbnew.GetBoard()")
        print("  for ref,x,y in [('J5',90,5),('J7',110,5),('J6',130,5)]:")
        print("      m = board.FindModuleByReference(ref)")
        print("      if m: m.SetPosition(pcbnew.wxPoint(int(x*1e6),int((58-y)*1e6)))")
        print("  board.Modify(); pcbnew.Refresh()")
        return
    
    print("Socket found! Connecting...")
    sock = connect_to_kicad()
    if not sock:
        return
    
    print("Connected! Attempting to place components...")
    print()
    
    # Define components to place
    components = [
        ('J5', 90, 5, 'PMOD #1'),
        ('J7', 110, 5, 'PMOD #2'),
        ('J6', 130, 5, 'RPi Header'),
    ]
    
    # Try to place each component
    for ref, x_mm, y_mm, desc in components:
        print(f"Placing {ref} ({desc}) at ({x_mm}mm, {y_mm}mm)...")
        
        # Convert mm to internal units
        x_nm = int(x_mm * 1000000)
        y_nm = int((58 - y_mm) * 1000000)  # Y from bottom
        
        # Try different API methods
        methods_to_try = [
            ("place_module", {"reference": ref, "x": x_nm, "y": y_nm}),
            ("set_module_position", {"reference": ref, "position": {"x": x_nm, "y": y_nm}}),
            ("Board.set_module_position", {"reference": ref, "x": x_nm, "y": y_nm}),
        ]
        
        placed = False
        for method, params in methods_to_try:
            result = send_command(sock, method, params)
            if result and "error" not in result:
                print(f"  SUCCESS using {method}")
                placed = True
                break
        
        if not placed:
            print(f"  Could not place {ref} - API method may differ")
    
    sock.close()
    
    print()
    print("=" * 60)
    print("If API placement failed, use the scripting console instead:")
    print("=" * 60)
    print()
    print("1. Open KiCad PCB Editor")
    print("2. Tools > Scripting Console")
    print("3. Paste each line and press Enter:")
    print()
    print("   import pcbnew")
    print("   board = pcbnew.GetBoard()")
    print("   for ref,x,y in [('J5',90,5),('J7',110,5),('J6',130,5)]:")
    print("       m = board.FindModuleByReference(ref)")
    print("       if m: m.SetPosition(pcbnew.wxPoint(int(x*1e6),int((58-y)*1e6)))")
    print("   board.Modify(); pcbnew.Refresh()")

if __name__ == "__main__":
    main()