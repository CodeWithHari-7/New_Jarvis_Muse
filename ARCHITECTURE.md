# Hey Goku — Architecture & Workflow

Goal: a free, local-first, advanced Jarvis for Hari's Windows laptop.
Wake phrase: **“Hey Goku”**. Languages: **English + Tanglish**.

## Hard rules (built into code, not just prompts)

1. **Never pay** — payment, purchase, checkout, order and money-transfer actions are blocked.
2. **Never reply/send messages** — WhatsApp, Instagram, email and other message sending/posting is blocked.
3. **No unnecessary work without permission** — consequential actions need Hari's explicit confirmation.
4. **No paid/cloud AI by default** — the brain is rule-based first; optional chat uses only a local Ollama model on `localhost`.
5. **The LLM never executes tools directly** — every action must pass the parser + policy engine + allow-listed tool layer.

## System flow

```text
Microphone
  -> Voice layer (local faster-whisper, wake phrase "Hey Goku")
  -> Tanglish/English intent parser (fast, offline, predictable)
  -> Policy engine (ALLOW / CONFIRM / BLOCK)
  -> Allow-listed tools (open app/site/folder/file, search, system, media)
  -> Result + audit log
  -> Voice reply (Windows SAPI / pyttsx3) + GUI status

Unknown general question
  -> Optional local Ollama chat (localhost only, no tool execution)
  -> Tanglish/English answer
```

## Layers

| Layer | File | Job |
|---|---|---|
| GUI | `goku/gui.py` | Orb status window, text box, wake toggle, confirmation dialog |
| Voice | `goku/voice.py` | Wake-phrase listening, speech-to-text, text-to-speech |
| Parser | `goku/parser.py` | Converts English/Tanglish commands into structured intents |
| Policy | `goku/policy.py` | ALLOW / CONFIRM / BLOCK decision for every intent |
| Tools | `goku/tools.py` | Only approved Windows actions; no arbitrary shell commands |
| Local brain | `goku/llm.py` | Optional Ollama on localhost for general questions |
| Core | `goku/core.py` | Connects parser -> policy -> confirmation -> tool -> reply |
| Config | `config.example.json` | Apps, sites, allowed folders, model and voice settings |

## Permission workflow

- **ALLOW (no extra question):** open Chrome/Canva/apps/sites/folders, open a safe document,
  web/YouTube search, time/date, system status, play/pause, volume.
- **CONFIRM (Hari must say/click Yes):** create folder/note, close an app, type text into
  another app, press shortcut keys, take a screenshot.
- **BLOCK (always refused in v1):** pay/buy/order/checkout, send or reply to any message,
  post/publish, delete files, enter password/OTP, download/install software,
  run arbitrary shell commands, open `.exe/.bat/.ps1` files found by search.

## Example commands

- “Hey Goku, Chrome open pannu”
- “Goku, Canva thira”
- “Downloads folder open pannu”
- “En resume file open pannu”
- “YouTube-la Python tutorials search pannu”
- “Ippo time enna?”
- “System status sollu”
- “Projects-nu oru folder create pannu” *(asks permission first)*
- “Indha text type pannu: Hello Hari” *(asks permission first)*

## Build phases

### Phase 1 — This build (v1)
Wake phrase, Tanglish parser, policy engine, GUI, open apps/sites/folders/files,
search, system/media controls, confirm-before-action, audit log, optional local Ollama chat.

### Phase 2 — Browser work
Playwright with Hari's own Chrome profile for multi-step Canva/Chrome tasks.
Every plan is shown first; typing/clicking consequential steps need confirmation.
Sending, posting and paying stay blocked.

### Phase 3 — Memory & RAG
Local notes/projects index (embeddings on-device), “en project pathi sollu”,
daily briefing from local files only unless Hari connects a service.

### Phase 4 — Vision & devices
Screen understanding on request, camera only when Hari asks, Raspberry Pi / smart-home
control through approved local APIs.

## Why not copy Freefall directly?
Hari's ZIP is a large voice/screen-agent codebase (MIT licensed, Windows in preview).
This project uses it only as a reference idea — voice + screen + tools — and builds a
smaller Windows-first agent around Hari's exact rules: free/local, Tanglish, and
permission-first. No Freefall code was copied and nothing from the ZIP was executed.
