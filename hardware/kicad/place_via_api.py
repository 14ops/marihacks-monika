# Direct KiCad API Connection
# Connect to KiCad's IPC socket to place components directly

import socket
import os
import json


def send_kicad_api_command(command_dict):
    """Send a command to KiCad's API socket"""
    socket_path = r"C:\Users\Seth\AppData\Local\Temp\kicad\api.sock"

    # Check if socket exists
    if not os.path.exists(socket_path):
        print(f"API socket not found at {socket_path}")
        return None

    try:
        # Create a socket connection
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(socket_path)

        # Send command as JSON
        command_json = json.dumps(command_dict) + "\n"
        sock.send(command_json.encode("utf-8"))

        # Receive response
        response = sock.recv(4096).decode("utf-8").strip()
        sock.close()

        return response
    except Exception as e:
        print(f"Error connecting to KiCad API: {e}")
        return None


def place_component_via_api(ref, x_mm, y_mm):
    """Place a component using KiCad's direct API"""
    command = {
        "action": "set_module_position",
        "reference": ref,
        "x": x_mm,
        "y": y_mm,
        "units": "mm",
    }

    response = send_kicad_api_command(command)
    if response:
        print(f"✓ {ref} placed at ({x_mm}mm, {y_mm}mm)")
        return True
    else:
        print(f"✗ Failed to place {ref}")
        return False


# Main execution
print("Connecting to KiCad API...")
print("Socket: C:\\Users\\Seth\\AppData\\Local\\Temp\\kicad\\api.sock")
print()

# Define component positions (mm from bottom-left origin)
components = [
    ("J5", 90, 5),  # PMOD #1
    ("J7", 110, 5),  # PMOD #2
    ("J6", 130, 5),  # RPi 2x20 Header
]

print("Placing expansion headers...")
print("=" * 50)

success_count = 0
for ref, x, y in components:
    if place_component_via_api(ref, x, y):
        success_count += 1

print("=" * 50)
print(f"Successfully placed {success_count}/{len(components)} components")

if success_count == len(components):
    print("All headers placed! Verify on the bottom edge of the board:")
    print("  J5: 90mm from left, 5mm from bottom  (PMOD #1)")
    print("  J7: 110mm from left, 5mm from bottom  (PMOD #2)")
    print("  J6: 130mm from left, 5mm from bottom  (RPi 2x20 Header)")
else:
    print("Some components failed to place - check KiCad API connection")
