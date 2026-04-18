# KiCad API Direct Connection Example
# This demonstrates how to connect to KiCad's API socket directly
# However, for simplicity, we'll use the built-in scripting console

import socket
import json


def send_kicad_command(command):
    """Send a command to KiCad's API socket"""
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        sock.connect(r"C:\Users\Seth\AppData\Local\Temp\kicad\api.sock")
        sock.send(command.encode("utf-8"))
        response = sock.recv(4096).decode("utf-8")
        return response
    finally:
        sock.close()


# Example: Get board info
try:
    response = send_kicad_command('{"action": "get_board_info"}')
    print("Board info:", response)
except Exception as e:
    print(f"Could not connect to KiCad API: {e}")
    print("Using scripting console instead...")

    # Fallback to scripting console approach
    import pcbnew

    board = pcbnew.GetBoard()

    def mm_to_nu(mm):
        return int(mm * 1000000)

    positions = [("J5", 90, 5), ("J7", 110, 5), ("J6", 130, 5)]

    for ref, x, y in positions:
        module = board.FindModuleByReference(ref)
        if module:
            module.SetPosition(pcbnew.wxPoint(mm_to_nu(x), mm_to_nu(y)))
            print(f"Placed {ref} at ({x}mm, {y}mm)")

    board.Modify()
    pcbnew.Refresh()
    print("Components placed via scripting console!")
