"""Hari's realtime Jarvis — one file flow:

    py START_JARVIS.py
    -> local agent server starts (127.0.0.1 only)
    -> Chrome app window opens with the Jarvis UI
    -> click "Enable Mic" once, then say "Hey Goku" + command

Full access to Hari's apps/files/folders and inside-app work.
Hard blocks stay: never pay, never send/reply messages, never post,
never permanent-delete, never enter secrets, never install software.
"""
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from goku.server import serve
from goku.tools import Tools, load_config


def open_ui(url: str) -> None:
    chrome = Tools(load_config())._chrome_exe()
    if chrome:
        subprocess.Popen([chrome, f"--app={url}",
                          "--window-size=1280,860"])
    else:
        webbrowser.open(url)


if __name__ == "__main__":
    server, url = serve()
    print("=" * 56)
    print("  GOKU JARVIS v3 — realtime, full access")
    print(f"  UI: {url}")
    print("  Click 'Enable Mic', then say: Hey Goku")
    print("  Stop: Ctrl+C in this window")
    print("=" * 56)
    threading.Timer(0.8, open_ui, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGoku off. Bye Hari!")
