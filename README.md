# New Jarvis — Hari's Laptop Jarvis

A free, local-first voice Jarvis for Windows, built with Muse (Goku).
Say **"Hey Jarvis"** in Tamil, Tanglish or English — it replies in English
and does the work on the laptop.

## Features
- Voice wake + Tamil/Tanglish/English commands, pronunciation correction
- Open/close apps, websites, folders, files by name; work inside apps
- YouTube song/trailer picker with ad skip
- Instagram/WhatsApp search, follow, dictated message/comment/call
- Camera food scan + calorie memory, save-memory / close-yourself flow
- Brain chain: Hugging Face 70B (optional key) -> Ollama qwen2.5:3b
  (offline) -> knowledge fallback
- Command-center 3D UI with live system + LLM status panels
- Safety: payment, permanent delete, secrets and installs are blocked

## Run
```powershell
py -m pip install -r requirements-voice.txt
py SET_HF_KEY.py      # optional, private Hugging Face key
py START_JARVIS.py
```
Then click **Enable Mic** once and say "Hey Jarvis".

API keys are read only from environment variables on your own laptop.
Never commit keys to this repo.

---
# Hey Goku 🤖 — Hari's Jarvis (v1)

Free, local-first Windows voice agent. Say **“Hey Goku”**, then speak in
**English or Tanglish**: “Chrome open pannu”, “Canva thira”, “Downloads folder open pannu”.

## Safety rules built in
- ❌ Never pays / buys / orders anything
- ❌ Never sends or replies to messages, never posts
- ⚠️ Asks Hari's permission before creating, closing, typing, shortcuts or screenshots
- ✅ Only opens/searches/reads without extra permission
- 🔒 No paid API, no cloud AI by default; optional brain is local Ollama only

## Quick start (Windows)

1. Install Python 3.11+ from python.org (tick “Add Python to PATH”).
2. Unzip this folder anywhere, e.g. `Documents\hey-goku-jarvis`.
3. Double-click **`run_text.bat`** — works immediately, no downloads.
   Type commands like `chrome open pannu` in the window.
4. For voice, double-click **`install_voice.bat`** once (free open-source packages:
   faster-whisper, sounddevice, pyttsx3, pyautogui), then **`run_voice.bat`**.
5. In the window, tick **Wake mode**, then say: **“Hey Goku”** → wait for
   “Sollunga Hari” → “Canva open pannu”.

First voice run downloads the free Whisper `tiny`/`base` model once.
No account, no API key, no payment.

## Optional local brain (general questions)
Install Ollama (free), then in PowerShell:

```powershell
ollama pull qwen2.5:3b
```

Goku auto-detects it at `http://localhost:11434`. Without Ollama, all laptop
commands still work; only open-ended chat is limited. A 3B model suits an
RTX 3050 / 16 GB RAM laptop.

## Commands to try
- `hey goku chrome open pannu`
- `canva thira` · `youtube open pannu` · `github open pannu`
- `downloads folder open pannu` · `documents open pannu`
- `en resume file open pannu`
- `youtube la ai agents search pannu`
- `ippo time enna` · `system status sollu`
- `volume increase pannu` · `pause pannu`
- `Projects nu folder create pannu` *(permission kekkum)*
- `indha text type pannu: Hello Hari` *(permission kekkum)*

## Customize
Copy `config.example.json` to `config.json` and edit: app paths, websites,
allowed search folders, Whisper model size, Ollama model, voice speed.
File search only looks inside the allowed folders you list.

## Tests
```powershell
python -m unittest discover -s tests -v
```

See `ARCHITECTURE.md` for the full workflow and next phases.

## v2 — Full access + inside-app work
- **Flow:** `py START_GOKU.py` → wake mode auto ON → "Hey Goku" → voice command → agent works.
- **Ella files/folders/apps:** searches your whole user profile + D:/E: drives
  (system/cache folders skipped), opens any installed app by name.
- **Inside-app work:** "Create a design click pannu", "keezha scroll pannu",
  "save pannu", "new tab", "page la pricing thedu", "screen la enna irukku".
- **Multi-step:** "Canva open pannu apram Create a design click pannu" —
  plan shown first, one permission, then executes step by step.
- **File work:** list/read/rename/move/copy/recycle — permission first.
- Still blocked always: pay/buy, send/reply messages, post, permanent delete,
  passwords/OTP, installing software.

## v3 — Realtime Jarvis UI (full access)
`py START_JARVIS.py` starts a token-protected local agent server
(127.0.0.1 only) and opens the animated orb UI in a Chrome app window.
Realtime wake-word voice (Tanglish en-IN / Tamil ta-IN), live transcript,
mic visualizer, natural Tamil/English voice replies, agent log, quick
commands. Full-access execution without repeated confirmations; hard
blocks remain (pay, message, post, permanent delete, secrets, installs).
General questions use local Ollama if running, else free DuckDuckGo/
Wikipedia answers. 26/26 tests passing.
