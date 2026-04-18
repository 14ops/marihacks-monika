import socket
import json
import os


def send_kicad_command(command):
    """Send a JSON-RPC command to KiCad's API socket"""
    socket_path = r"C:\Users\Seth\AppData\Local\Temp\kicad\api.sock"

    if not os.path.exists(socket_path):
        print(f"Error: KiCad API socket not found at {socket_path}")
        print("Make sure KiCad is running and the API is enabled.")
        return None

    try:
        # Create a Unix socket connection
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(socket_path)

        # Send the command as JSON-RPC
        request = {
            "jsonrpc": "2.0",
            "method": "call",
            "params": [command["service"], command["method"], command.get("params", {})],
            "id": 1,
        }

        sock.send(json.dumps(request).encode("utf-8"))

        # Receive response
        response_data = sock.recv(4096)
        sock.close()

        response = json.loads(response_data.decode("utf-8"))
        if "error" in response:
            print(f"API Error: {response['error']}")
            return None
        return response.get("result")
    except Exception as e:
        print(f"Error communicating with KiCad API: {e}")
        return None


def place_module(reference, x_mm, y_mm):
    """Place a module at the specified position (mm from bottom-left)"""
    # Convert mm to internal units (nanometers)
    x_nm = int(x_mm * 1000000)
    # KiCad Y increases upward, but we want Y=0 at bottom edge
    # Board height is 58mm, so internal y = (58 - y_mm) * 1000000
    y_nm = int((58.0 - y_mm) * 1000000)

    result = send_kicad_command(
        {
            "service": "Board",
            "method": "set_module_position",
            "params": {"reference": reference, "position": {"x": x_nm, "y": y_nm}},
        }
    )

    return result is not None


def main():
    print("Connecting to KiCad API...")
    print("Socket: C:\\Users\\Seth\\AppData\\Local\\Temp\\kicad\\api.sock")
    print()

    # Define the expansion header positions (mm from bottom-left origin)
    components = [
        ("J5", 90, 5),  # PMOD #1
        ("J7", 110, 5),  # PMOD #2
        ("J6", 130, 5),  # RPi 2x20 Header
    ]

    print("Placing expansion headers:")
    print("  Format: (Reference, X_mm_from_left, Y_mm_from_bottom)")
    print()

    success_count = 0
    for ref, x, y in components:
        if place_module(ref, x, y):
            print(f"  ✓ {ref} placed at ({x}mm, {y}mm)")
            success_count += 1
        else:
            print(f"  ✗ Failed to place {ref}")

    print()
    if success_count == len(components):
        print("SUCCESS: All expansion headers placed!")
        print()
        print("Verify on the bottom edge of the board:")
        print("  J5: 90mm from left, 5mm from bottom  (PMOD #1)")
        print("  J7: 110mm from left, 5mm from bottom  (PMOD #2)")
        print("  J6: 130mm from left, 5mm from bottom  (RPi 2x20 Header)")
    else:
        print(f"PARTIAL SUCCESS: {success_count}/{len(components)} components placed")
        print("Some components may not exist on the board or have different reference designators.")


if __name__ == "__main__":
    main()
