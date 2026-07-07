#!/usr/bin/env python3
"""
AI Lab – run the unified Stage 3 web app.

    cd stage3-applications/06_ai_lab
    python run.py
    python run.py --port 8001   # if 8000 is busy
"""

from __future__ import annotations

import argparse
import socket
import sys
import threading
import time
import webbrowser
from pathlib import Path

LAB_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB_ROOT))

import uvicorn

HOST = "127.0.0.1"
DEFAULT_PORT = 8000


def port_in_use(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex((host, port)) == 0


def find_free_port(host: str, start: int = 8000, end: int = 8010) -> int:
    for p in range(start, end + 1):
        if not port_in_use(host, p):
            return p
    raise RuntimeError(f"No free port between {start} and {end}")


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Lab – Stage 3 web app")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Port (default: 8000)")
    parser.add_argument("--no-browser", action="store_true", help="Do not open browser")
    args = parser.parse_args()

    port = args.port
    if port_in_use(HOST, port):
        print(f"\n  ⚠ المنفذ {port} مشغول — غالباً سيرفر قديم يعمل.")
        print(f"  أوقفه: kill $(lsof -t -i :{port})")
        print(f"  أو شغّل: python run.py --port {port + 1}\n")
        try:
            port = find_free_port(HOST, port + 1, port + 5)
            print(f"  → استخدام المنفذ {port} تلقائياً\n")
        except RuntimeError:
            sys.exit(1)

    url = f"http://{HOST}:{port}"

    print("\n  AI Lab – Stage 3 Unified App (All Steps)")
    print(f"  → {url}")
    print(f"  → API docs: {url}/docs")
    print("  Press Ctrl+C to stop.\n")

    if not args.no_browser:
        def _open_browser() -> None:
            time.sleep(1.2)
            webbrowser.open(url)

        threading.Thread(target=_open_browser, daemon=True).start()

    uvicorn.run("backend.main:app", host=HOST, port=port, reload=False)


if __name__ == "__main__":
    main()
