"""Optional local brain: Ollama on localhost only.

Hard rule: no paid/cloud AI. If the configured URL is not localhost,
the brain refuses to run. The LLM only answers questions — it can never
execute tools; actions always go through parser + policy + tools.
"""
from __future__ import annotations

import json
import os
import urllib.request
from urllib.parse import urlparse

SYSTEM_PROMPT = (
    "You are Jarvis, Hari's friendly laptop assistant. Hari may speak Tamil, "
    "Tanglish or English; always reply in simple English. Keep answers short. "
    "Never offer to pay, buy, send messages, or post anything."
)


def ask_ollama(cfg: dict, question: str, timeout: int = 60) -> str | None:
    ollama = cfg.get("ollama", {})
    if not ollama.get("enabled", True):
        return None
    base = ollama.get("base_url", "http://localhost:11434")
    host = urlparse(base).hostname or ""
    if host not in {"localhost", "127.0.0.1", "::1"}:
        return None  # local only — never a paid/cloud endpoint
    payload = json.dumps({
        "model": ollama.get("model", "qwen2.5:3b"),
        "stream": False,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
    }).encode()
    req = urllib.request.Request(
        base.rstrip("/") + "/api/chat", data=payload,
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return (data.get("message") or {}).get("content", "").strip() or None
    except Exception:
        return None


def ask_groq(question: str, timeout: int = 45) -> str | None:
    """Optional free-tier Groq LLM if Hari sets GROQ_API_KEY. Never paid."""
    key = os.environ.get("GROQ_API_KEY", "").strip()
    if not key:
        return None
    payload = json.dumps({
        "model": os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile"),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "temperature": 0.5,
    }).encode()
    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions", data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"].strip() or None
    except Exception:
        return None


def ask_huggingface(question: str, timeout: int = 60) -> str | None:
    """Optional Hugging Face brain. Key read ONLY from HF_API_KEY env on
    Hari's laptop — never stored in code, ZIP, logs or memory."""
    key = os.environ.get("HF_API_KEY", "").strip()
    if not key:
        return None
    payload = json.dumps({
        "model": os.environ.get(
            "HF_MODEL", "meta-llama/Llama-3.3-70B-Instruct"),
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": question},
        ],
        "temperature": 0.5,
        "max_tokens": 500,
    }).encode()
    req = urllib.request.Request(
        "https://router.huggingface.co/v1/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"].strip() or None
    except Exception:
        return None
