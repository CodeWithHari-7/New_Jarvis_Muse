"""Local Jarvis agent server (127.0.0.1 only, token-protected).

Serves the realtime web UI and executes voice commands through the same
parser -> policy -> tools pipeline. Full-access mode executes Hari's
commands without repeated confirmation, but hard blocks stay: no paying,
no sending/replying messages, no posting, no permanent delete, no
secrets, no installs, no shutdown.
"""
from __future__ import annotations

import json
import base64
import os
import threading
import urllib.request
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import memory_store
from .core import Goku
from .vision import scan_image

WEB_DIR = Path(__file__).resolve().parent / "web"
TOKEN = secrets.token_urlsafe(24)
AGENT = Goku(dry_run=os.environ.get("GOKU_DRY_RUN") == "1", full_access=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep console clean
        pass

    def _send(self, code: int, body: bytes, ctype: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: dict) -> None:
        self._send(code, json.dumps(obj).encode(), "application/json")

    def _authorized(self) -> bool:
        return secrets.compare_digest(
            self.headers.get("X-Goku-Token", ""), TOKEN)

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html") or self.path.startswith("/?"):
            html = (WEB_DIR / "index.html").read_bytes()
            self._send(200, html, "text/html; charset=utf-8")
            return
        if self.path == "/api/system":
            if not self._authorized():
                return self._json(401, {"error": "unauthorized"})
            import os as _os, shutil as _sh
            cpu = mem = disk = 0
            battery = "AC"
            try:
                import psutil  # type: ignore
                cpu = int(psutil.cpu_percent(interval=0.1))
                mem = int(psutil.virtual_memory().percent)
                disk = int(psutil.disk_usage("C:\\").percent)
                bat = psutil.sensors_battery()
                if bat:
                    battery = f"{int(bat.percent)}%"
            except Exception:
                try:
                    u = _sh.disk_usage(_os.path.expanduser("~"))
                    disk = int(u.used * 100 / u.total)
                except Exception:
                    pass
            ollama = False
            try:
                import urllib.request as _u
                _u.urlopen("http://localhost:11434/api/tags", timeout=1)
                ollama = True
            except Exception:
                pass
            return self._json(200, {
                "cpu": cpu, "mem": mem, "disk": disk, "battery": battery,
                "hf": bool(_os.environ.get("HF_API_KEY")),
                "groq": bool(_os.environ.get("GROQ_API_KEY")),
                "ollama": ollama})
        if self.path == "/api/status":
            if not self._authorized():
                return self._json(401, {"error": "unauthorized"})
            return self._json(200, {
                "agent": "Goku", "version": "15.0.0",
                "full_access": True, "dry_run": AGENT.dry_run,
                "hard_blocks": ["pay/buy", "send/reply messages", "post",
                                "permanent delete", "secrets", "installs"],
            })
        self._json(404, {"error": "not found"})

    def do_POST(self) -> None:
        if not self._authorized():
            return self._json(401, {"error": "unauthorized"})
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return self._json(400, {"error": "bad json"})
        if self.path == "/api/command":
            command = str(payload.get("command", "")).strip()
            if not command:
                return self._json(400, {"error": "empty command"})
            resp = AGENT.handle(command)
            steps = [line for line in resp.text.splitlines() if line.strip()]
            return self._json(200, {
                "text": resp.text, "action": resp.action,
                "decision": resp.decision, "steps": steps,
            })
        if self.path == "/api/vision":
            image = str(payload.get("image", ""))
            if "," in image:
                image = image.split(",", 1)[1]
            if not image:
                return self._json(400, {"error": "no image"})
            result = scan_image(image, AGENT.cfg)
            if result.get("ok") and result.get("calories") is not None:
                total = memory_store.add_calories(
                    result["item"], float(result["calories"]))
                result["daily_total"] = total
                result["text"] = (
                    f"Scan complete, Hari. This is {result['item']}, "
                    f"approximately {float(result['calories']):g} calories. "
                    f"Your total today is {total:g} kilocalories.")
            elif result.get("ok"):
                result["text"] = (f"This is {result['item']}, Hari. "
                                  f"{result.get('detail','')}")
            else:
                result["text"] = result["detail"]
            return self._json(200, result)
        if self.path == "/api/tts":
            # Optional ElevenLabs realistic voice (Hari's free key only).
            key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
            text = str(payload.get("text", ""))[:600]
            if not key or not text:
                return self._json(200, {"audio": None})
            voice = os.environ.get("ELEVENLABS_VOICE_ID",
                                   "21m00Tcm4TlvDq8ikWAM")
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                data=json.dumps({"text": text,
                                 "model_id": "eleven_multilingual_v2"}).encode(),
                headers={"Content-Type": "application/json",
                         "xi-api-key": key})
            try:
                with urllib.request.urlopen(req, timeout=45) as resp:
                    audio = base64.b64encode(resp.read()).decode()
                return self._json(200, {"audio": audio})
            except Exception:
                return self._json(200, {"audio": None})
        if self.path == "/api/mini":
            # Always-on-top mini Jarvis: keep listening while Hari works
            # in other apps. Windows-only, best effort.
            ok = False
            try:
                import ctypes
                user32 = ctypes.windll.user32
                hwnd = user32.FindWindowW(None, "Jarvis — Hari")
                if hwnd:
                    user32.SetWindowPos(hwnd, -1, 24, 24, 430, 620, 0x0040)
                    ok = True
            except Exception:
                ok = False
            return self._json(200, {"mini": ok})
        if self.path == "/api/screen":
            try:
                text = AGENT.tools.screen_text()
            except Exception as exc:
                text = f"Screen paaka mudiyala: {exc}"
            return self._json(200, {"text": text})
        self._json(404, {"error": "not found"})


def serve(port: int = 8765) -> tuple[ThreadingHTTPServer, str]:
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/?token={TOKEN}"
    return server, url


if __name__ == "__main__":
    srv, link = serve()
    print(f"Goku Jarvis: {link}")
    srv.serve_forever()
