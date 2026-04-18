# KiCad API Direct Connection Test
# Try to connect to KiCad's IPC socket at the reported location

import socket
import os
import json


def test_kicad_api_connection():
    """Test if we can connect to KiCad's API socket"""
    socket_path = r"C:\Users\Seth\AppData\Local\Temp\kicad\api.sock"

    print("Testing KiCad API connection...")
    print(f"Socket path: {socket_path}")

    # Check if socket file exists
    if not os.path.exists(socket_path):
        print("❌ Socket file NOT FOUND")
        print("The KiCad API may not be enabled or KiCad may not be running")
        return False

    print("✅ Socket file FOUND")

    # Try to connect
    try:
        sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        sock.connect(socket_path)
        print("✅ Connection SUCCESSFUL!")

        # Try to send a simple command to see if it responds
        # Common API patterns - try a basic hello or info command
        test_commands = [
            {"jsonrpc": "2.0", "method": "hello", "params": {}, "id": 1},
            {"method": "get_board_info", "params": {}},
            {"action": "get_board_info"},
            {"command": "get_board_info"},
        ]

        for i, cmd in enumerate(test_commands):
            try:
                print(f"Sending test command {i + 1}: {json.dumps(cmd)}")
                sock.send((json.dumps(cmd) + "\n").encode("utf-8"))
                response = sock.recv(4096).decode("utf-8")
                print(f"Response: {response.strip()}")
                break
            except Exception as e:
                print(f"Command {i + 1} failed: {e}")
                continue

        sock.close()
        return True

    except Exception as e:
        print(f"❌ Connection FAILED: {e}")
        return False


if __name__ == "__main__":
    test_kicad_api_connection()
