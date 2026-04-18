# KiCad API Direct Connection Test
# Try to connect to KiCad's IPC socket

import socket
import os


def test_kicad_api():
    socket_path = r"C:\Users\Seth\AppData\Local\Temp\kicad\api.sock"

    print("Testing KiCad API connection...")
    print(f"Socket path: {socket_path}")

    if os.path.exists(socket_path):
        print("Socket FOUND!")
        try:
            sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            sock.connect(socket_path)
            print("Connection SUCCESSFUL!")
            sock.close()
            return True
        except Exception as e:
            print(f"Connection FAILED: {e}")
            return False
    else:
        print("Socket NOT FOUND")
        print("KiCad API may not be enabled or running")
        return False


if __name__ == "__main__":
    test_kicad_api()
