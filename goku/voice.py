"""Voice layer — Windows built-in speech (SAPI) by default.

Why: Hari's laptop has Smart App Control ON, which blocks unsigned DLLs
from pip voice packages (WinError 4551). Windows' own speech engine is
signed by Microsoft, free, offline, and needs no download.
Optional Whisper engine remains for PCs without Smart App Control:
set "engine": "whisper" in config.json voice section.
"""
from __future__ import annotations

import base64
import re
import subprocess
import threading

from .parser import strip_wake

WAKE_PHRASES = ["hey goku", "hai goku", "hello goku", "goku"]
COMMAND_HINTS = [
    "chrome open pannu", "canva open pannu", "youtube open pannu",
    "downloads folder open pannu", "documents folder open pannu",
    "time enna", "system status sollu", "create a design click pannu",
    "keezha scroll pannu", "save pannu", "new tab", "screen la enna irukku",
]


def _powershell(script: str, stdin: str = "", timeout: int = 30) -> str:
    encoded = base64.b64encode(script.encode("utf-16le")).decode()
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive",
         "-EncodedCommand", encoded],
        input=stdin, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0 and proc.stderr.strip():
        raise RuntimeError(proc.stderr.strip().splitlines()[-1][:300])
    return proc.stdout.strip()


class Speaker:
    """Windows built-in text-to-speech via System.Speech."""

    def __init__(self, rate: int = 175):
        self.rate = max(-10, min(10, (rate - 175) // 15))
        self._lock = threading.Lock()

    def say(self, text: str) -> None:
        clean = re.sub(r"\s+", " ", re.sub(r"[*#`_>-]", " ", text)).strip()
        if not clean:
            return
        script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
            f"$s.Rate = {self.rate}; "
            "$s.Speak([Console]::In.ReadToEnd()); $s.Dispose()")
        with self._lock:
            try:
                _powershell(script, stdin=clean[:400], timeout=60)
            except Exception:
                print(f"[Goku] {clean}")


def _sapi_recognize(seconds: int, wake_only: bool) -> str:
    if wake_only:
        phrases = ", ".join(f"'{p}'" for p in WAKE_PHRASES)
        grammar = f"""
$choices = New-Object System.Speech.Recognition.Choices
$choices.Add([string[]]@({phrases}))
$gb = New-Object System.Speech.Recognition.GrammarBuilder
$gb.Append($choices)
$grammar = New-Object System.Speech.Recognition.Grammar($gb)
"""
    else:
        grammar = """
$grammar = New-Object System.Speech.Recognition.DictationGrammar
"""
    script = f"""
Add-Type -AssemblyName System.Speech
$engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine
try {{
  $engine.SetInputToDefaultAudioDevice()
  {grammar}
  $engine.LoadGrammar($grammar)
  $result = $engine.Recognize([TimeSpan]::FromSeconds({seconds}))
  if ($result -and $result.Text) {{ Write-Output ("RESULT:" + $result.Text) }}
}} finally {{ $engine.Dispose() }}
"""
    out = _powershell(script, timeout=seconds + 20)
    for line in out.splitlines():
        if line.startswith("RESULT:"):
            return line[len("RESULT:"):].strip()
    return ""


class Listener:
    def __init__(self, cfg: dict):
        self.cfg = cfg.get("voice", {})
        self.engine = self.cfg.get("engine", "sapi")
        self._whisper_models = {}

    # ---- optional Whisper path (only if config selects it) ----
    def _whisper_command(self) -> str:
        import numpy as np  # noqa: F401
        import sounddevice as sd
        from faster_whisper import WhisperModel
        size = self.cfg.get("whisper_model", "base")
        if size not in self._whisper_models:
            self._whisper_models[size] = WhisperModel(
                size, device="cpu", compute_type="int8")
        audio = sd.rec(int(8 * 16000), samplerate=16000, channels=1,
                       dtype="float32")
        sd.wait()
        segments, _ = self._whisper_models[size].transcribe(
            audio.flatten(), language=self.cfg.get("language", "en"))
        return " ".join(s.text for s in segments).strip()

    def listen_command(self) -> str:
        if self.engine == "whisper":
            return self._whisper_command()
        return _sapi_recognize(seconds=8, wake_only=False)

    def wait_for_wake(self, stop_event: threading.Event) -> str | None:
        """Return command spoken with wake phrase, '' for bare wake,
        or None when stopped."""
        while not stop_event.is_set():
            if self.engine == "whisper":
                heard = self._whisper_command().lower()
            else:
                heard = _sapi_recognize(seconds=5, wake_only=True).lower()
            if "goku" in heard:
                return strip_wake(heard).strip(" ,.!?")
        return None
