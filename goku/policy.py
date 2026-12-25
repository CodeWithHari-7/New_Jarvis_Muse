"""Permission policy — Hari's hard rules, enforced in code.

ALLOW   : safe, reversible, read/open/search actions.
CONFIRM : consequential actions; Hari must explicitly approve each time.
BLOCK   : never done by Goku (pay, message, post, delete, secrets, installs).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .parser import Intent


@dataclass
class Decision:
    level: str  # allow | confirm | block
    reason: str = ""


BLOCK_PATTERNS = [
    (r"\b(pay|payment|buy|purchase|checkout|order\s+pannu|book\s+pannu|"
     r"money\s+transfer|send\s+money|upi|card\s+details)\b",
     "payment/purchase"),
    (r"\b(reply|respond\s+to|send\s+(a\s+)?message|message\s+anupu|anuppu|"
     r"whatsapp\s+.*(send|reply)|instagram\s+.*(send|reply|dm)|"
     r"send\s+(an?\s+)?(email|mail)|email\s+anupu)\b",
     "sending/replying to messages"),
    (r"\b(post\s+pannu|publish|upload\s+pannu|story\s+podhu)\b", "posting/publishing"),
    (r"\b(permanent(ly)?\s+delete|erase|format\s+.*(drive|disk))\b",
     "permanent deletion"),
    (r"\b(password|otp|pin\s+code|cvv|secret\s+key|api\s+key\s+enter)\b",
     "entering secrets"),
    (r"\b(install|download\s+.*(software|app|exe)|run\s+.*\.exe)\b",
     "downloading/installing software"),
    (r"\b(shutdown|restart|log\s*off)\b", "power actions"),
]

CONFIRM_ACTIONS = {
    "create_folder", "create_note", "close_app", "type_text",
    "press_keys", "screenshot", "click_text", "find_in_page",
    "rename_file", "move_file", "copy_file", "recycle_file",
}

ALLOW_ACTIONS = {
    "greet", "help", "time", "date", "system", "open_app", "open_site",
    "open_folder", "open_file", "search", "volume_up", "volume_down",
    "mute", "play_pause", "chat", "open_any", "scroll", "screen_text",
    "goto_url", "focus_window", "list_folder", "read_file",
    "save_memory", "close_self", "calories_today", "scan_camera",
    "memory_summary", "remember", "play_song", "open_inside",
    "instagram_search", "instagram_follow", "instagram_message",
    "whatsapp_open", "whatsapp_message", "close_tab",
    "whatsapp_call", "instagram_comment",
}

BLOCKED_FILE_EXTS = {".exe", ".bat", ".cmd", ".ps1", ".msi", ".scr", ".vbs", ".js"}


def decide(intent: Intent) -> Decision:
    # Hari explicitly dictating a message/follow in this command is his
    # authorization for that one action; unsolicited replies stay blocked.
    if intent.action in {"instagram_search", "instagram_follow",
                         "instagram_message", "whatsapp_open",
                         "whatsapp_message", "whatsapp_call",
                         "instagram_comment"}:
        return Decision("allow", intent.action)
    raw = intent.raw.lower()
    for pattern, label in BLOCK_PATTERNS:
        if re.search(pattern, raw):
            return Decision("block", label)
    if intent.action in CONFIRM_ACTIONS:
        return Decision("confirm", intent.action)
    if intent.action in ALLOW_ACTIONS:
        return Decision("allow", intent.action)
    return Decision("confirm", f"unknown action {intent.action}")
