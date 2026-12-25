"""Camera vision: identify what Hari holds up + estimate calories.

Free routes, in order:
1. Local Ollama vision model (moondream/llava) on localhost — offline.
2. Groq free-tier API if Hari sets GROQ_API_KEY (never paid by Goku).
No key and no local model -> clear setup message, no fake guess.
"""
from __future__ import annotations

import json
import os
import urllib.request

PROMPT = (
    "Look at this image. Identify the main food or object the person is "
    "holding/showing. Reply ONLY as JSON: "
    '{"item": "name", "calories": number_or_null, "detail": "one short sentence"}. '
    "Calories = approximate kcal for the visible portion. "
    "If it is not food, calories must be null."
)


def _parse(text: str) -> dict | None:
    try:
        start, end = text.index("{"), text.rindex("}") + 1
        data = json.loads(text[start:end])
        return {"item": str(data.get("item", "unknown")),
                "calories": data.get("calories"),
                "detail": str(data.get("detail", ""))}
    except (ValueError, TypeError):
        return None


def _ollama_vision(image_b64: str, cfg: dict) -> dict | None:
    ollama = cfg.get("ollama", {})
    base = ollama.get("base_url", "http://localhost:11434").rstrip("/")
    if "localhost" not in base and "127.0.0.1" not in base:
        return None
    payload = json.dumps({
        "model": cfg.get("vision", {}).get("ollama_model", "moondream"),
        "stream": False,
        "messages": [{"role": "user", "content": PROMPT,
                      "images": [image_b64]}],
    }).encode()
    req = urllib.request.Request(
        base + "/api/chat", data=payload,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            data = json.loads(resp.read())
        return _parse((data.get("message") or {}).get("content", ""))
    except Exception:
        return None


def _groq_vision(image_b64: str, cfg: dict) -> dict | None:
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        return None
    model = cfg.get("vision", {}).get(
        "groq_model", "meta-llama/llama-4-scout-17b-16e-instruct")
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {
                "url": f"data:image/jpeg;base64,{image_b64}"}},
        ]}],
        "temperature": 0.2,
    }).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions", data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read())
        return _parse(data["choices"][0]["message"]["content"])
    except Exception:
        return None


def scan_image(image_b64: str, cfg: dict) -> dict:
    result = _ollama_vision(image_b64, cfg) or _groq_vision(image_b64, cfg)
    if result:
        return {"ok": True, **result}
    return {"ok": False, "item": None, "calories": None,
            "detail": ("Vision brain innum set aagala Hari. Free options: "
                       "Ollama-la 'ollama pull moondream' run pannunga, "
                       "illa free Groq API key-a GROQ_API_KEY-nu set pannunga. "
                       "Naan guess panni solla maaten.")}
