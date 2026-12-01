"""
One-Click Server Starter for Cadastral Resurvey Prioritisation System (SIH26010).

Automatically finds an open port (defaults to 8000, falls back to 8001/8002 if busy)
and launches the FastAPI web dashboard.
"""

import sys
import os
import socket
import webbrowser
import time
import subprocess

def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0

def find_available_port(start_port: int = 8000, max_attempts: int = 10) -> int:
    for p in range(start_port, start_port + max_attempts):
        if not is_port_in_use(p):
            return p
    return start_port

def main():
    project_root = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(project_root, "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

    port = 8000
    if is_port_in_use(port):
        print(f"[!] Port {port} is already in use by another process.")
        port = find_available_port(8001)
        print(f"[*] Automatically switching to available port: {port}")

    url = f"http://127.0.0.1:{port}"
    print("=" * 70)
    print("  AGRICULTURAL PARCEL GROUPING FOR SURVEY PRIORITISATION (SIH26010)")
    print(f"  Launching Web GIS Dashboard at: {url}")
    print("  Press Ctrl + C in this terminal to stop the server.")
    print("=" * 70)

    # Launch browser after a brief 1.5s delay
    def open_browser():
        time.sleep(1.5)
        webbrowser.open(url)

    import threading
    threading.Thread(target=open_browser, daemon=True).start()

    # Run uvicorn
    try:
        import uvicorn
        uvicorn.run("app.server:app", host="127.0.0.1", port=port, app_dir=backend_dir, reload=True)
    except KeyboardInterrupt:
        print("\n[*] Server stopped.")

if __name__ == "__main__":
    main()
