"""Free knowledge answers when no local LLM is running.

Uses DuckDuckGo Instant Answers and Wikipedia summaries (no key, no pay).
Only the question text is sent. Laptop commands never leave the machine.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

UA = {"User-Agent": "HeyGokuJarvis/3.0 (personal laptop assistant)"}


def _get_json(url: str, timeout: int = 8):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "ignore"))


def answer(question: str) -> str | None:
    q = question.strip()
    # Strip Tanglish question wrappers for a cleaner search query
    for prefix in ("enna", "sollu", "explain pannu", "what is", "who is",
                   "tell me about", "pathi sollu"):
        if q.lower().startswith(prefix):
            q = q[len(prefix):].strip(" ?")
    if not q:
        return None
    try:
        data = _get_json(
            "https://api.duckduckgo.com/?format=json&no_html=1&q="
            + urllib.parse.quote_plus(q))
        text = (data.get("AbstractText") or data.get("Answer") or "").strip()
        if text:
            return text[:700]
        for topic in data.get("RelatedTopics") or []:
            if isinstance(topic, dict) and topic.get("Text"):
                return topic["Text"][:700]
    except Exception:
        pass
    try:
        search = _get_json(
            "https://en.wikipedia.org/w/api.php?action=query&list=search"
            "&format=json&srlimit=1&srsearch=" + urllib.parse.quote_plus(q))
        hits = search.get("query", {}).get("search", [])
        if hits:
            title = urllib.parse.quote(hits[0]["title"].replace(" ", "_"))
            summary = _get_json(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{title}")
            extract = (summary.get("extract") or "").strip()
            if extract:
                return extract[:700]
    except Exception:
        pass
    return None
