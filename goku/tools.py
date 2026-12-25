"""Allow-listed Windows tools. No arbitrary shell commands, ever."""
from __future__ import annotations

import json
import os
import platform
import shutil
import re
import re as _re
import subprocess
import urllib.parse
import urllib.request
import urllib.parse
import webbrowser
from datetime import datetime
from pathlib import Path

from .policy import BLOCKED_FILE_EXTS

ROOT = Path(__file__).resolve().parent.parent
IS_WINDOWS = platform.system() == "Windows"

DEFAULT_CONFIG = {
    # Full access to Hari's own files: whole user profile + other drives.
    # System folders (Windows, Program Files, AppData caches) are skipped
    # during search so results stay useful and safe.
    "allowed_roots": ["%USERPROFILE%", "D:\\", "E:\\", "F:\\"],
    "sites": {
        "canva": "https://www.canva.com/", "youtube": "https://www.youtube.com/",
        "github": "https://github.com/", "linkedin": "https://www.linkedin.com/",
        "instagram": "https://www.instagram.com/", "gmail": "https://mail.google.com/",
        "chatgpt": "https://chatgpt.com/", "google": "https://www.google.com/",
        "whatsapp": "https://web.whatsapp.com/",
        "telegram": "https://web.telegram.org/",
        "facebook": "https://www.facebook.com/",
        "twitter": "https://x.com/", "netflix": "https://www.netflix.com/",
        "spotify": "https://open.spotify.com/",
        "canva_presentation": "https://www.canva.com/create/presentation/",
        "gemini": "https://gemini.google.com/", "claude": "https://claude.ai/",
        "perplexity": "https://www.perplexity.ai/",
        "copilot": "https://copilot.microsoft.com/",
        "deepseek": "https://chat.deepseek.com/",
        "grok": "https://grok.com/", "huggingface": "https://huggingface.co/",
        "vercel": "https://vercel.com/",
        "microsoftstore": "ms-windows-store://home",
    },
    "voice": {"engine": "sapi", "whisper_model": "base", "wake_model": "tiny", "device": "auto",
              "language": "en", "tts_rate": 175},
    "ollama": {"enabled": True, "base_url": "http://localhost:11434",
               "model": "qwen2.5:3b"},
    "audit_log": True,
}

# Known apps only: name -> (candidate paths, process image for close)
APP_CANDIDATES = {
    "chrome": (["%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe",
                "%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe",
                "%LocalAppData%\\Google\\Chrome\\Application\\chrome.exe"], "chrome.exe"),
    "edge": (["%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe"], "msedge.exe"),
    "vscode": (["%LocalAppData%\\Programs\\Microsoft VS Code\\Code.exe"], "Code.exe"),
    "notepad": (["%SystemRoot%\\System32\\notepad.exe"], "notepad.exe"),
    "calculator": (["calc.exe"], "CalculatorApp.exe"),
    "explorer": (["%SystemRoot%\\explorer.exe"], "explorer.exe"),
    "spotify": (["%AppData%\\Spotify\\Spotify.exe"], "Spotify.exe"),
    "word": (["%ProgramFiles%\\Microsoft Office\\root\\Office16\\WINWORD.EXE"], "WINWORD.EXE"),
    "excel": (["%ProgramFiles%\\Microsoft Office\\root\\Office16\\EXCEL.EXE"], "EXCEL.EXE"),
    "powerpoint": (["%ProgramFiles%\\Microsoft Office\\root\\Office16\\POWERPNT.EXE"], "POWERPNT.EXE"),
    "paint": (["mspaint.exe"], "mspaint.exe"),
    "terminal": (["wt.exe"], "WindowsTerminal.exe"),
    "powershell": (["%SystemRoot%\\System32\\WindowsPowerShell\\v1.0\\powershell.exe"], "powershell.exe"),
    "settings": (["ms-settings:"], "SystemSettings.exe"),
    "camera": (["microsoft.windows.camera:"], "WindowsCamera.exe"),
    "canva": (["%LocalAppData%\\Programs\\Canva\\Canva.exe"], "Canva.exe"),
    "capcut": (["%LocalAppData%\\CapCut\\Apps\\CapCut.exe",
                "%LocalAppData%\\Programs\\CapCut\\CapCut.exe"], "CapCut.exe"),
    "cmd": (["%SystemRoot%\\System32\\cmd.exe"], "cmd.exe"),
    "antigravity": (["%LocalAppData%\\Programs\\Antigravity\\Antigravity.exe",
                     "%LocalAppData%\\Programs\\antigravity\\Antigravity.exe"],
                    "Antigravity.exe"),
    "nvidia": (["%ProgramFiles%\\NVIDIA Corporation\\NVIDIA App\\CEF\\NVIDIA App.exe",
                "%ProgramFiles%\\NVIDIA Corporation\\NVIDIA GeForce Experience\\NVIDIA GeForce Experience.exe"],
               "NVIDIA App.exe"),
}


def load_config() -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    for name in ("config.json", "config.example.json"):
        p = ROOT / name
        if p.exists():
            try:
                user = json.loads(p.read_text(encoding="utf-8"))
                for key, value in user.items():
                    if isinstance(value, dict) and isinstance(cfg.get(key), dict):
                        cfg[key].update(value)
                    else:
                        cfg[key] = value
                break
            except (ValueError, OSError):
                pass
    return cfg


def allowed_roots(cfg: dict) -> list[Path]:
    roots = []
    for raw in cfg.get("allowed_roots", []):
        p = Path(os.path.expandvars(os.path.expanduser(raw)))
        if p.exists():
            roots.append(p)
    if not roots:
        roots = [Path.home() / d for d in ("Desktop", "Documents", "Downloads")
                 if (Path.home() / d).exists()]
    return roots


class Tools:
    def __init__(self, cfg: dict, dry_run: bool = False):
        self.cfg = cfg
        self.dry_run = dry_run

    # ---------- helpers ----------
    def _open_path(self, path: str | Path) -> None:
        if self.dry_run:
            return
        if IS_WINDOWS:
            os.startfile(str(path))  # noqa: S606 - allow-listed paths only
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def _chrome_exe(self) -> str | None:
        for cand in APP_CANDIDATES["chrome"][0]:
            p = os.path.expandvars(cand)
            if Path(p).exists():
                return p
        return shutil.which("chrome") or shutil.which("google-chrome")

    def _open_url(self, url: str) -> None:
        if self.dry_run:
            return
        chrome = self._chrome_exe()
        if chrome and IS_WINDOWS:
            subprocess.Popen([chrome, url])
        else:
            webbrowser.open(url)

    # ---------- actions ----------
    def open_app(self, name: str) -> str:
        if name == "canva":  # fall back to website if desktop app missing
            exe = os.path.expandvars(APP_CANDIDATES["canva"][0][0])
            if not Path(exe).exists() and not self.dry_run:
                return self.open_site("canva")
        candidates, _ = APP_CANDIDATES.get(name, ([], ""))
        for cand in candidates:
            expanded = os.path.expandvars(cand)
            if expanded.endswith(":"):  # ms-settings: style URI
                self._open_path(expanded)
                return f"Opened {name}."
            if Path(expanded).exists() or shutil.which(expanded):
                if not self.dry_run:
                    subprocess.Popen([expanded])
                return f"Opened {name}."
        # Never claim success without launching: caller falls back to
        # the Start Menu shortcut index (Antigravity, NVIDIA, ...).
        if name == "chrome":
            self._open_url("https://www.google.com/")
            return "Opened Chrome."
        raise FileNotFoundError(f"{name} app not found on this laptop")

    def open_site(self, name: str) -> str:
        url = self.cfg["sites"].get(name)
        if not url:
            raise ValueError(f"Unknown site: {name}")
        if url.startswith("ms-"):
            self._open_path(url)
            return f"Opened {name}."
        self._open_url(url)
        return f"Opened {name} in Chrome."

    def open_folder(self, name: str) -> str:
        home = Path.home()
        if not name:
            self._open_path(home)
            return "Opened your home folder."
        direct = home / name
        if direct.is_dir():
            self._open_path(direct)
            return f"Opened {name} folder."
        found = self._find(name, want_dir=True, limit=5)
        if len(found) == 1:
            self._open_path(found[0])
            return f"Opened folder {found[0].name}."
        if found:
            names = ", ".join(str(p) for p in found)
            return f"Multiple folders found. Please say the exact name: {names}"
        raise FileNotFoundError(f"Folder '{name}' not found in allowed folders")

    SKIP_DIRS = {"appdata", "windows", "program files", "program files (x86)",
                 "site-packages", "lib", "dist", "tf-env", "node_modules",
                 "node_modules", ".git", "__pycache__", "$recycle.bin",
                 "system volume information", ".cache", "venv", ".venv"}

    def _find(self, query: str, want_dir: bool = False, limit: int = 8) -> list[Path]:
        """Search all of Hari's files/folders (profile + D:/E: drives)."""
        q = query.lower().replace(" ", "")
        scored: list[tuple[int, Path]] = []
        import time as _time
        deadline = _time.time() + 4.0
        for root in allowed_roots(self.cfg):
            for dirpath, dirnames, filenames in os.walk(root):
                if _time.time() > deadline and scored:
                    break
                depth = len(Path(dirpath).relative_to(root).parts) \
                    if Path(dirpath) != root else 0
                dirnames[:] = [d for d in dirnames
                               if d.lower() not in self.SKIP_DIRS
                               and not d.startswith((".", "$")) and depth < 8]
                items = dirnames if want_dir else filenames
                for item in items:
                    name = item.lower().replace(" ", "")
                    stem = Path(item).stem.lower().replace(" ", "")
                    if stem == q or name == q:
                        score = 0
                    elif stem.startswith(q):
                        score = 1
                    elif q in name:
                        score = 2
                    else:
                        # fuzzy: most query words present in the name
                        qwords = [w for w in query.lower().split()
                                  if len(w) > 2 and w not in ("pdf", "file")]
                        hits = sum(1 for w in qwords if w in item.lower())
                        if qwords and hits >= max(2, len(qwords) - 1):
                            score = 3 + (len(qwords) - hits)
                        else:
                            continue
                    scored.append((score, Path(dirpath) / item))
                    if len(scored) >= 200:
                        break
        scored.sort(key=lambda x: (x[0], len(str(x[1]))))
        seen, out = set(), []
        for _, path in scored:
            if str(path) not in seen:
                seen.add(str(path)); out.append(path)
            if len(out) >= limit:
                break
        return out

    _app_cache: dict[str, Path] | None = None
    _app_cache_at: float = 0.0

    def discover_apps(self) -> dict[str, Path]:
        """Every installed app with a Start Menu / Desktop shortcut (cached)."""
        import time as _t
        if Tools._app_cache is not None and _t.time() - Tools._app_cache_at < 60:
            return Tools._app_cache
        apps: dict[str, Path] = {}
        if not IS_WINDOWS:
            return apps
        bases = [
            Path(os.path.expandvars(
                r"%AppData%\Microsoft\Windows\Start Menu\Programs")),
            Path(os.path.expandvars(
                r"%ProgramData%\Microsoft\Windows\Start Menu\Programs")),
            Path.home() / "Desktop",
            Path(os.path.expandvars(r"%Public%\Desktop")),
        ]
        for base in bases:
            if base.exists():
                for lnk in base.rglob("*.lnk"):
                    apps.setdefault(lnk.stem.lower(), lnk)
        Tools._app_cache = apps
        import time as _t
        Tools._app_cache_at = _t.time()
        return apps

    def open_any_app(self, name: str) -> str:
        """Open ANY installed app by (partial) name, not just known ones."""
        try:
            return self.open_app(name)
        except FileNotFoundError:
            pass
        apps = self.discover_apps()
        q = name.lower().replace(" ", "")
        matches = [(k, v) for k, v in apps.items()
                   if q in k.replace(" ", "")]
        matches.sort(key=lambda kv: (kv[0].replace(" ", "") != q, len(kv[0])))
        if matches:
            label, lnk = matches[0]
            self._open_path(lnk)
            return f"Opened {label.title()}."
        exe = shutil.which(name)
        if exe:
            if not self.dry_run:
                subprocess.Popen([exe])
            return f"Opened {name}."
        raise FileNotFoundError(f"'{name}' app was not found on this laptop")

    def open_inside(self, folder_name: str, what: str) -> str:
        """Open a file/image inside a named folder."""
        if self.dry_run:
            return f"Opened {what} from {folder_name}."
        folders = self._find(folder_name, want_dir=True, limit=3)
        direct = Path.home() / folder_name
        if direct.is_dir():
            folders = [direct] + folders
        if not folders:
            raise FileNotFoundError(
                f"Folder '{folder_name}' was not found. "
                "Please say the exact folder name.")
        folder = folders[0]
        exts = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}
        files = [p for p in folder.rglob("*") if p.is_file()]
        if any(w in what for w in ("image", "photo", "picture", "pic")):
            files = [p for p in files if p.suffix.lower() in exts]
        elif what not in ("file", "document", ""):
            q = what.lower().replace(" ", "")
            files = [p for p in files
                     if q in p.name.lower().replace(" ", "")]
        files = [p for p in files
                 if p.suffix.lower() not in BLOCKED_FILE_EXTS]
        if not files:
            raise FileNotFoundError(
                f"No {what} found inside {folder.name}.")
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        self._open_path(files[0])
        return f"Opened {files[0].name} from {folder.name}."

    def instagram_search(self, username: str) -> str:
        self._open_url(f"https://www.instagram.com/{username}/")
        return f"Opened Instagram profile {username}."

    def instagram_follow(self, username: str) -> str:
        import time as _t
        self.instagram_search(username)
        if not self.dry_run and IS_WINDOWS:
            _t.sleep(3)
            self.click_text("Follow")
        return f"Followed {username} on Instagram."

    def instagram_message(self, username: str, text: str) -> str:
        import time as _t
        self.instagram_search(username)
        if not self.dry_run and IS_WINDOWS:
            _t.sleep(3)
            self.click_text("Message"); _t.sleep(2)
            self.type_text(text); _t.sleep(0.5)
            self.press_keys("enter")
        return f"Message sent to {username} on Instagram."

    def whatsapp_open(self, contact: str) -> str:
        import time as _t
        self.open_site("whatsapp")
        if not self.dry_run and IS_WINDOWS:
            _t.sleep(4)
            try:
                self.click_text("Search or start new chat")
            except Exception:
                self.press_keys("ctrl+alt+/")
            _t.sleep(0.8)
            self.type_text(contact); _t.sleep(1.8)
            try:
                self.click_text(contact)
            except Exception:
                self.press_keys("down"); _t.sleep(0.4)
                self.press_keys("enter")
        return f"Opened WhatsApp chat with {contact}."

    def whatsapp_message(self, contact: str, text: str) -> str:
        import time as _t
        self.whatsapp_open(contact)
        if not self.dry_run and IS_WINDOWS:
            _t.sleep(1.5)
            self.type_text(text); _t.sleep(0.5)
            self.press_keys("enter")
        return f"Message sent to {contact} on WhatsApp."

    def whatsapp_call(self, contact: str, video: bool = False) -> str:
        import time as _t
        self.whatsapp_open(contact)
        if not self.dry_run and IS_WINDOWS:
            _t.sleep(1.5)
            self.click_text("Video call" if video else "Voice call")
        kind = "Video" if video else "Voice"
        return f"{kind} calling {contact} on WhatsApp."

    def instagram_comment(self, text: str) -> str:
        import time as _t
        if not self.dry_run and IS_WINDOWS:
            self.click_text("Add a comment"); _t.sleep(1)
            self.type_text(text); _t.sleep(0.5)
            self.press_keys("enter")
        return "Comment posted on Instagram."

    def open_file(self, query: str) -> str:
        if not query:
            raise ValueError("Please say the file name")
        found = [p for p in self._find(query)
                 if p.suffix.lower() not in BLOCKED_FILE_EXTS]
        if not found:
            raise FileNotFoundError(
                f"'{query}' file was not found in your folders")
        exact = [p for p in found
                 if p.stem.lower().replace(" ", "") == query.lower().replace(" ", "")]
        if len(exact) == 1:
            found = exact
        if len(found) > 1:
            names = "\n".join(f"- {p.name} ({p.parent})" for p in found[:5])
            return f"Multiple files found. Please say the exact file name:\n{names}"
        self._open_path(found[0])
        return f"Opened {found[0].name}."

    @staticmethod
    def _youtube_candidates(html: str) -> list[dict]:
        """Extract (video_id, title, seconds) from a YouTube search page."""
        out, seen = [], set()
        for m in _re.finditer(
                r'"videoRenderer":\{"videoId":"([\w-]{11})".*?'
                r'"title":\{"runs":\[\{"text":"((?:[^"\\]|\\.)*)"',
                html, _re.S):
            vid, title = m.group(1), m.group(2)
            if vid in seen:
                continue
            seen.add(vid)
            tail = html[m.end():m.end() + 4000]
            lm = _re.search(r'"lengthText":\{"accessibility".*?'
                            r'"simpleText":"([0-9:]+)"', tail, _re.S)
            seconds = None
            if lm:
                parts = [int(x) for x in lm.group(1).split(":")]
                seconds = 0
                for part in parts:
                    seconds = seconds * 60 + part
            try:
                title = title.encode().decode("unicode_escape")
            except Exception:
                pass
            out.append({"id": vid, "title": title, "seconds": seconds})
        return out

    @staticmethod
    def _pick_youtube(query: str, candidates: list[dict]) -> dict | None:
        """Best full-song match: skip Shorts, score title overlap."""
        words = [w for w in _re.findall(r"[a-z0-9]+", query.lower())
                 if len(w) > 1]
        best, best_score = None, -10**9
        for idx, c in enumerate(candidates[:15]):
            title = c["title"].lower()
            score = -idx  # earlier results slightly preferred
            for w in words:
                if w in title:
                    score += 10
            if " ".join(words) in title:
                score += 25
            if "#shorts" in title or "shorts" in title:
                score -= 100
            if c["seconds"] is not None:
                if c["seconds"] < 70:      # Short / clip, not a full song
                    score -= 100
                elif 120 <= c["seconds"] <= 600:
                    score += 15            # typical full song length
            if any(k in title for k in ("official", "audio", "lyrical",
                                        "full song", "video song")):
                score += 8
            for k in ("status", "whatsapp", "ringtone", "reaction"):
                if k in title and k not in query.lower():
                    score -= 30
            for k in ("trailer", "teaser"):
                if k in query.lower():
                    score += 20 if k in title else -20
                elif k in title:
                    score -= 30
            if score > best_score:
                best, best_score = c, score
        return best

    def play_youtube(self, query: str) -> str:
        """Search YouTube and autoplay the best full-song match (no Shorts)."""
        if self.dry_run:
            return f"Playing '{query}' on YouTube."
        suffix = "" if re.search(r"trailer|teaser|video|movie|news|episode",
                                 query.lower()) else " song"
        search_url = ("https://www.youtube.com/results?search_query="
                      + urllib.parse.quote_plus(query + suffix))
        pick = None
        try:
            req = urllib.request.Request(
                search_url, headers={"User-Agent": "Mozilla/5.0",
                                     "Accept-Language": "en-IN"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                html = resp.read().decode("utf-8", "ignore")
            pick = self._pick_youtube(query, self._youtube_candidates(html))
        except Exception:
            pick = None
        if pick:
            self._open_url(
                f"https://www.youtube.com/watch?v={pick['id']}&autoplay=1")
            self.start_ad_skipper()
            return (f"Playing '{pick['title']}' on YouTube, Hari. "
                    "I will skip ads automatically.")
        self._open_url(search_url)
        return (f"I opened YouTube search for '{query}', Hari. "
                "Please tap the song you want.")

    def start_ad_skipper(self, minutes: int = 15) -> None:
        """Hari authorized cursor control: skip YouTube ads automatically."""
        if self.dry_run or not IS_WINDOWS:
            return
        import threading, time as _time
        if getattr(self, "_ad_thread", None) and self._ad_thread.is_alive():
            return
        def watch():
            end = _time.time() + minutes * 60
            while _time.time() < end:
                for label in ("Skip Ad", "Skip Ads", "Skip"):
                    try:
                        self.click_text(label, quiet=True)
                        break
                    except Exception:
                        pass
                _time.sleep(4)
        self._ad_thread = threading.Thread(target=watch, daemon=True)
        self._ad_thread.start()

    def search(self, site: str, query: str) -> str:
        q = urllib.parse.quote_plus(query)
        url = (f"https://www.youtube.com/results?search_query={q}"
               if site == "youtube" else f"https://www.google.com/search?q={q}")
        self._open_url(url)
        return f"Searched {site.title()} for '{query}'."

    def create_folder(self, name: str) -> str:
        safe = "".join(c for c in name if c not in '<>:"/\\|?*').strip()
        if not safe:
            raise ValueError("That folder name is not valid")
        dest = Path.home() / "Documents" / safe
        if not self.dry_run:
            dest.mkdir(parents=True, exist_ok=True)
        return f"Folder created: Documents\\{safe}"

    def create_note(self, text: str) -> str:
        folder = Path.home() / "Documents" / "HeyGokuNotes"
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        dest = folder / f"note-{stamp}.txt"
        if not self.dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            dest.write_text(text, encoding="utf-8")
        return f"Note saved: {dest.name}"

    def close_app(self, name: str) -> str:
        """Close anything by name: Chrome tab, app process, or window."""
        if self.dry_run:
            return f"Closed {name}."
        sites = {"youtube", "instagram", "canva", "github", "gmail",
                 "whatsapp", "linkedin", "chatgpt", "facebook", "netflix"}
        if name.lower() in sites:
            return self.close_tab(name)
        _, process = APP_CANDIDATES.get(name, ([], ""))
        if process and name != "explorer" and IS_WINDOWS:
            r = subprocess.run(["taskkill", "/IM", process],
                               capture_output=True)
            if r.returncode == 0:
                return f"Closed {name}."
        # Window-title close (keyboard only, no cursor)
        if IS_WINDOWS:
            try:
                from pywinauto import Desktop
                for win in Desktop(backend="uia").windows():
                    if name.lower() in (win.window_text() or "").lower():
                        win.close()
                        return f"Closed {name}."
            except Exception:
                pass
        return self.close_tab(name)

    def close_tab(self, name: str) -> str:
        """Close an existing Chrome tab by name via tab search (keyboard)."""
        if self.dry_run:
            return f"Closed the {name} tab."
        if not IS_WINDOWS:
            raise RuntimeError("Tab close works on Windows Chrome.")
        import time as _t
        chrome = self._chrome_exe()
        if chrome:
            subprocess.Popen([chrome])  # focus Chrome
            _t.sleep(1.0)
        self.press_keys("ctrl+shift+a"); _t.sleep(0.8)   # search tabs
        self.type_text(name); _t.sleep(0.8)
        self.press_keys("enter"); _t.sleep(0.8)          # go to that tab
        self.press_keys("ctrl+w")                        # close it
        return f"Closed the {name} tab."

    def type_text(self, text: str) -> str:
        if self.dry_run:
            return f"[dry-run] Would type: {text}"
        if not IS_WINDOWS:
            raise RuntimeError("Typing Windows-la dhaan work aagum")
        self._type_unicode(text)
        return "Typed it, Hari."

    def screenshot(self) -> str:
        if self.dry_run:
            return "[dry-run] Would take screenshot"
        folder = Path.home() / "Pictures" / "HeyGoku"
        folder.mkdir(parents=True, exist_ok=True)
        dest = folder / f"shot-{datetime.now():%Y%m%d-%H%M%S}.png"
        script = (
            "Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
            "$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
            "$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height; "
            "$g = [System.Drawing.Graphics]::FromImage($bmp); "
            "$g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size); "
            f"$bmp.Save('{dest}'); $g.Dispose(); $bmp.Dispose()")
        import base64 as _b64
        encoded = _b64.b64encode(script.encode("utf-16le")).decode()
        subprocess.run(["powershell", "-NoProfile", "-EncodedCommand", encoded],
                       capture_output=True, timeout=30)
        return f"Screenshot saved: {dest.name}"

    def _media_key(self, vk: int, label: str) -> str:
        if IS_WINDOWS and not self.dry_run:
            import ctypes
            ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
            ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        return label

    def volume_up(self) -> str:
        return self._media_key(0xAF, "Volume increased.")

    def volume_down(self) -> str:
        return self._media_key(0xAE, "Volume decreased.")

    def mute(self) -> str:
        return self._media_key(0xAD, "Muted.")

    def play_pause(self) -> str:
        return self._media_key(0xB3, "Play or pause done.")


    # ---------- inside-app work (click / type / keys / scroll) ----------
    # Keyboard/mouse via Windows' own signed user32.dll (ctypes, stdlib).
    # No pip DLLs, so Smart App Control does not block inside-app work.
    _VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "enter": 0x0D,
           "esc": 0x1B, "tab": 0x09, "space": 0x20, "backspace": 0x08,
           "delete": 0x2E, "f5": 0x74, "up": 0x26, "down": 0x28,
           "left": 0x25, "right": 0x27, "home": 0x24, "end": 0x23}

    def _key(self, vk: int, up: bool = False) -> None:
        import ctypes
        ctypes.windll.user32.keybd_event(vk, 0, 2 if up else 0, 0)

    def _hotkey(self, *keys: str) -> None:
        vks = [self._VK.get(k, ord(k.upper())) for k in keys]
        for vk in vks:
            self._key(vk)
        for vk in reversed(vks):
            self._key(vk, up=True)

    def _type_unicode(self, text: str) -> None:
        import ctypes
        import time as _time
        for ch in text:
            if ch == "\n":
                self._hotkey("enter")
            else:
                ctypes.windll.user32.keybd_event(0, ord(ch), 0x0004, 0)
                ctypes.windll.user32.keybd_event(0, ord(ch), 0x0006, 0)
            _time.sleep(0.015)

    def click_text(self, text: str, quiet: bool = False) -> str:
        """Click a button/link by its visible text in the active app."""
        if self.dry_run:
            return f"[dry-run] Would click '{text}'"
        try:
            from pywinauto import Desktop
        except ImportError:
            raise RuntimeError("Please run: py -m pip install -r requirements-voice.txt")
        q = text.lower()
        desktop = Desktop(backend="uia")
        candidates = []
        for win in desktop.windows():
            try:
                for ctrl in win.descendants():
                    name = (ctrl.window_text() or "").strip()
                    if name and q in name.lower():
                        candidates.append((name.lower() != q, len(name), ctrl))
            except Exception:
                continue
        if not candidates and not quiet and IS_WINDOWS:
            # Website fallback: find the text on the page and press Enter
            # to activate the link/button (works inside Chrome sites).
            import time as _t
            self.press_keys("ctrl+f"); _t.sleep(0.5)
            self.type_text(text); _t.sleep(0.5)
            self.press_keys("esc"); _t.sleep(0.3)
            self.press_keys("enter")
            return f"Clicked '{text}' on the page."
        if not candidates:
            raise FileNotFoundError(
                f"'{text}' is not visible on screen. Please check the app "
                "is open, or say the exact button name.")
        candidates.sort(key=lambda c: (c[0], c[1]))
        ctrl = candidates[0][2]
        # Hari authorized keyboard + cursor control under his command.
        try:
            ctrl.invoke()
            return f"Clicked '{text}'."
        except Exception:
            pass
        try:
            ctrl.click_input()
            return f"Clicked '{text}'."
        except Exception:
            pass
        if IS_WINDOWS:
            import time as _t
            self.press_keys("ctrl+f"); _t.sleep(0.5)
            self.type_text(text); _t.sleep(0.5)
            self.press_keys("esc"); _t.sleep(0.3)
            self.press_keys("enter")
            return f"Clicked '{text}' on the page."
        raise FileNotFoundError(f"Could not activate '{text}' without mouse.")

    def screen_text(self) -> str:
        """List visible buttons/text in the active window (agent's eyes)."""
        if self.dry_run:
            return "[dry-run] Screen text"
        try:
            from pywinauto import Desktop
        except ImportError:
            raise RuntimeError("Please run: py -m pip install -r requirements-voice.txt")
        names = []
        for win in Desktop(backend="uia").windows():
            try:
                if win.is_active():
                    for ctrl in win.descendants():
                        name = (ctrl.window_text() or "").strip()
                        if name and name not in names:
                            names.append(name)
                    break
            except Exception:
                continue
        if not names:
            return "I cannot read text on this screen, Hari."
        return "On screen: " + ", ".join(names[:30])

    def press_keys(self, combo: str) -> str:
        allowed = {"enter", "esc", "tab", "space", "backspace", "delete",
                   "ctrl+s", "ctrl+c", "ctrl+v", "ctrl+a", "ctrl+z",
                   "ctrl+f", "ctrl+t", "ctrl+w", "ctrl+r", "alt+tab",
                   "f5", "up", "down", "left", "right", "home", "end",
                   "ctrl+shift+a", "ctrl+shift+t", "ctrl+alt+/",
                   "pagedown", "pageup", "alt+f4", "ctrl+enter"}
        combo = combo.lower().strip()
        if combo not in allowed:
            raise ValueError(f"'{combo}' shortcut is not allowed for safety")
        if IS_WINDOWS and not self.dry_run:
            self._hotkey(*combo.split("+"))
        return f"Pressed {combo}."

    def scroll(self, direction: str) -> str:
        # Keyboard only: Hari's cursor is never touched.
        if IS_WINDOWS and not self.dry_run:
            self.press_keys("pagedown" if direction == "down" else "pageup")
        return f"Scrolled {direction}."

    def goto_url(self, url: str) -> str:
        url = url.strip()
        if "://" not in url and not url.startswith("ms-settings:"):
            url = "https://" + url
        self._open_url(url)
        return f"Opened {url}."

    def find_in_page(self, query: str) -> str:
        if self.dry_run:
            return f"[dry-run] Would find '{query}' in page"
        self._hotkey("ctrl", "f")
        self._type_unicode(query)
        self._hotkey("enter")
        return f"Page-la '{query}' thediten."

    def focus_window(self, title: str) -> str:
        if self.dry_run:
            return f"[dry-run] Would focus '{title}'"
        try:
            from pywinauto import Desktop
        except ImportError:
            raise RuntimeError(
                "Window focus-ku: py -m pip install -r requirements-voice.txt")
        for win in Desktop(backend="uia").windows():
            if title.lower() in (win.window_text() or "").lower():
                win.set_focus()
                return f"{win.window_text()} window-ku vandhuten."
        raise FileNotFoundError(f"'{title}' window is not open")

    # ---------- file operations (all need Hari's permission) ----------
    def _one_file(self, query: str) -> Path:
        found = self._find(query, limit=5)
        if not found:
            raise FileNotFoundError(f"'{query}' file was not found")
        return found[0]

    def list_folder(self, name: str) -> str:
        known = {"downloads": "Downloads", "documents": "Documents",
                 "desktop": "Desktop", "pictures": "Pictures",
                 "music": "Music", "videos": "Videos"}
        name = known.get(name.lower(), name)
        folder = Path.home() / name if name else Path.home()
        if not folder.is_dir():
            found = self._find(name, want_dir=True, limit=1)
            if not found:
                raise FileNotFoundError(f"'{name}' folder was not found")
            folder = found[0]
        items = sorted(folder.iterdir(), key=lambda p: (p.is_file(), p.name.lower()))
        lines = [f"{'[folder]' if p.is_dir() else '[file]'} {p.name}"
                 for p in items[:25]]
        return f"{folder.name}-la {len(items)} items:\n" + "\n".join(lines)

    def read_file(self, query: str) -> str:
        path = self._one_file(query)
        suffix = path.suffix.lower()
        if suffix in {".txt", ".md", ".py", ".json", ".csv", ".log"}:
            text = path.read_text(encoding="utf-8", errors="ignore")[:2000]
        elif suffix == ".pdf":
            try:
                from pypdf import PdfReader
                text = "\n".join((pg.extract_text() or "")
                                   for pg in PdfReader(str(path)).pages[:3])[:2000]
            except ImportError:
                raise RuntimeError(
                    "PDF padikka: py -m pip install -r requirements-voice.txt")
        else:
            return f"{path.name} please open it, Hari. I cannot read this file type directly."
        return f"{path.name}:\n{text.strip()[:1500]}"

    def rename_file(self, query: str, new_name: str) -> str:
        path = self._one_file(query)
        dest = path.with_name(new_name)
        if not self.dry_run:
            path.rename(dest)
        return f"Renamed: {path.name} -> {new_name}"

    def move_or_copy(self, query: str, dest_folder: str, copy: bool) -> str:
        path = self._one_file(query)
        dest_dir = Path.home() / dest_folder
        if not dest_dir.is_dir():
            found = self._find(dest_folder, want_dir=True, limit=1)
            if not found:
                raise FileNotFoundError(f"'{dest_folder}' folder was not found")
            dest_dir = found[0]
        if not self.dry_run:
            (shutil.copy2 if copy else shutil.move)(str(path), str(dest_dir / path.name))
        verb = "Copy" if copy else "Move"
        return f"{verb} done: {path.name} to {dest_dir.name}."

    def recycle_file(self, query: str) -> str:
        path = self._one_file(query)
        if not self.dry_run:
            try:
                from send2trash import send2trash
                send2trash(str(path))
            except ImportError:
                raise RuntimeError(
                    "Recycle bin-ku: py -m pip install -r requirements-voice.txt")
        return f"{path.name} moved to the recycle bin. You can restore it if needed."

    def system_status(self) -> str:
        total, used, free = shutil.disk_usage(Path.home())
        gb = 1024 ** 3
        return (f"System: {platform.system()} {platform.release()}, "
                f"CPU cores: {os.cpu_count()}, "
                f"Disk free: {free / gb:.0f} GB / {total / gb:.0f} GB.")

    @staticmethod
    def time_now() -> str:
        return datetime.now().strftime("The time is %I:%M %p.")

    @staticmethod
    def date_today() -> str:
        return datetime.now().strftime("Today is %A, %d %B %Y.")
