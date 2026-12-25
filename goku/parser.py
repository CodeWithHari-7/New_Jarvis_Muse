"""English + Tanglish command parser.

Rule-based on purpose: fast, offline, predictable, and safe. The parser only
produces a structured Intent; policy.py decides if it may run.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class Intent:
    action: str
    target: str = ""
    query: str = ""
    text: str = ""
    language: str = "en"  # "en" or "tanglish"
    raw: str = ""


TANGLISH_MARKERS = {
    "pannu", "pannunga", "sollu", "sollunga", "thira", "thiranga", "enna",
    "ippo", "enakku", "enaku", "en", "la", "nu", "oru", "indha", "idhu",
    "moodhu", "moodu", "thedu", "kaattu", "kaatu", "venum", "irukka",
    "epdi", "sollunga", "konjam", "perusu", "sinnadhu",
}

APP_ALIASES = {
    "chrome": "chrome", "google chrome": "chrome",
    "edge": "edge", "microsoft edge": "edge",
    "vs code": "vscode", "vscode": "vscode", "visual studio code": "vscode",
    "notepad": "notepad", "calculator": "calculator", "calc": "calculator",
    "file explorer": "explorer", "explorer": "explorer",
    "spotify": "spotify", "word": "word", "excel": "excel",
    "powerpoint": "powerpoint", "paint": "paint", "terminal": "terminal",
    "powershell": "powershell", "settings": "settings", "camera": "camera",
    "command prompt": "cmd", "comment prompt": "cmd", "cmd": "cmd",
    "capcut": "capcut", "anti gravity": "antigravity",
    "antigravity": "antigravity", "nvidia app": "nvidia", "nvidia": "nvidia",
    "file explorer": "explorer",
    "canva app": "canva",
}

SITE_ALIASES = {
    "canva": "canva", "youtube": "youtube", "github": "github",
    "linkedin": "linkedin", "instagram": "instagram", "gmail": "gmail",
    "chatgpt": "chatgpt", "google": "google",
    "whatsapp": "whatsapp", "whatsapp web": "whatsapp",
    "web whatsapp": "whatsapp", "telegram": "telegram",
    "facebook": "facebook", "twitter": "twitter", "x": "twitter",
    "netflix": "netflix", "spotify web": "spotify",
    "canva presentation": "canva_presentation",
    "gemini": "gemini", "claude": "claude", "perplexity": "perplexity",
    "copilot": "copilot", "deepseek": "deepseek", "grok": "grok",
    "hugging face": "huggingface", "huggingface": "huggingface",
    "vercel": "vercel", "microsoft store": "microsoftstore",
    "store": "microsoftstore",
    "presentation": "canva_presentation",
}

FOLDER_ALIASES = {
    "downloads": "Downloads", "download": "Downloads",
    "documents": "Documents", "document": "Documents", "docs": "Documents",
    "desktop": "Desktop", "pictures": "Pictures", "photos": "Pictures",
    "music": "Music", "videos": "Videos", "home": "",
}

WAKE_RE = re.compile(r"^\s*(wake up|hey|hai|hello|hi)?[\s,]*(jarvis|goku)[\s,!.]*", re.I)
FILLER = [
    "open pannu", "open pannunga", "open panna", "open", "thira", "thiranga",
    "launch pannu", "launch", "start pannu", "start", "kaattu", "kaatu",
    "pannu", "pannunga", "please", "konjam", "enakku", "enaku", "for me",
    "app", "website", "site", "folder", "file", "in chrome", "chrome la", "login",
]



TAMIL_WORDS = {
    "குரோம்": "chrome", "கான்வா": "canva", "கேன்வா": "canva",
    "யூடியூப்": "youtube", "கிட்ஹப்": "github", "இன்ஸ்டாகிராம்": "instagram",
    "ஜிமெயில்": "gmail", "கூகுள்": "google", "போட்டோஷாப்": "photoshop",
    "ஓபன்": "open", "திற": "thira", "திறங்க": "thira", "பண்ணு": "pannu",
    "பண்ணுங்க": "pannu", "செய்": "pannu", "மூடு": "close", "க்ளோஸ்": "close",
    "டவுன்லோட்ஸ்": "downloads", "டாக்குமெண்ட்ஸ்": "documents",
    "டெஸ்க்டாப்": "desktop", "பிக்சர்ஸ்": "pictures",
    "ஃபோல்டர்": "folder", "போல்டர்": "folder", "ஃபைல்": "file",
    "பைல்": "file", "என்": "en", "என்னோட": "en", "ரெஸ்யூம்": "resume",
    "நேரம்": "time", "டைம்": "time", "என்ன": "enna", "இப்போ": "ippo",
    "இப்பொழுது": "ippo", "சொல்லு": "sollu", "சொல்லுங்க": "sollu",
    "கீழே": "keezha", "மேலே": "mela", "ஸ்க்ரோல்": "scroll",
    "சேவ்": "save", "கிளிக்": "click", "தேடு": "thedu",
    "சர்ச்": "search", "இது": "idhu", "கலோரி": "calories",
    "கலோரிஸ்": "calories", "எவ்வளவு": "evlo", "இன்னைக்கு": "inniki",
    "இன்று": "inniki", "மொத்தம்": "total", "சிஸ்டம்": "system",
    "ஸ்டேட்டஸ்": "status", "ஸ்கிரீன்": "screen", "இருக்கு": "irukku",
    "ஹே": "hey", "கோகு": "goku", "வேக்": "wake", "அப்": "up",
    "அப்புறம்": "apram", "அப்றம்": "apram", "புது": "new", "டேப்": "tab",
    "பேஜ்": "page", "ல": "la", "வால்யூம்": "volume",
    "அதிகம்": "increase", "கம்மி": "decrease", "பாஸ்": "pause",
    "ப்ளே": "play", "மெமரி": "memory", "ஞாபகம்": "memory",
    "குட்பை": "goodbye", "பாட்டு": "song", "பாடல்": "song",
    "போடு": "play", "போடுங்க": "play",
}


MISHEARD = {
    "cyberton": "cyber hackathon", "cyber ton": "cyber hackathon",
    "hackaton": "hackathon", "comment prompt": "command prompt",
    "anti gravity": "antigravity", "cap cut": "capcut",
    "whats app": "whatsapp", "insta gram": "instagram",
    "you tube": "youtube", "chat gpt": "chatgpt",
    "student managment": "student management",
    "agent a": "agent ai", "agent eye": "agent ai",
    "cloud": "claude", "claud": "claude", "clawed": "claude",
    "mersal": "vercel", "versal": "vercel", "were cell": "vercel",
    "get her": "github", "get hub": "github", "git hub": "github",
    "microsoft store": "microsoft store", "ms store": "microsoft store",
    "gemini ai": "gemini", "chat g p t": "chatgpt",
    "linked in": "linkedin", "you tube": "youtube",
    "anti gravity": "antigravity", "power shell": "powershell",
    "command promt": "command prompt", "cap cut": "capcut",
}


KNOWN_NAMES = ["claude", "vercel", "github", "gemini", "chatgpt",
               "instagram", "whatsapp", "youtube", "canva", "antigravity",
               "capcut", "powershell", "hackathon", "linkedin",
               "perplexity", "deepseek", "copilot", "netflix", "spotify",
               "photoshop", "telegram", "facebook", "microsoft"]


def correct_misheard(text: str) -> str:
    """Pronunciation training: fix known mishearings + fuzzy name match."""
    import difflib
    low = text.lower()
    for wrong, right in sorted(MISHEARD.items(), key=lambda kv: -len(kv[0])):
        low = low.replace(wrong, right)
    words = low.split()
    fixed = []
    for w in words:
        if len(w) >= 4 and w not in KNOWN_NAMES:
            match = difflib.get_close_matches(w, KNOWN_NAMES, n=1, cutoff=0.78)
            fixed.append(match[0] if match else w)
        else:
            fixed.append(w)
    return " ".join(fixed)


def normalize_tamil(text: str) -> str:
    """Tamil-script speech transcript -> Tanglish the parser understands.
    Hari speaks Tamil; Goku replies in English."""
    out = text
    for tamil, tanglish in sorted(TAMIL_WORDS.items(),
                                  key=lambda kv: len(kv[0]), reverse=True):
        out = out.replace(tamil, f" {tanglish} ")
    return " ".join(out.split())

def detect_language(text: str) -> str:
    words = set(re.findall(r"[a-z]+", text.lower()))
    return "tanglish" if words & TANGLISH_MARKERS else "en"


def strip_wake(text: str) -> str:
    return WAKE_RE.sub("", text.strip(), count=1).strip()


def _clean_target(text: str) -> str:
    t = f" {text.lower().strip()} "
    for filler in sorted(FILLER, key=len, reverse=True):
        t = t.replace(f" {filler} ", " ")
    t = re.sub(r"\b(en|my|the|a|an|oru|indha)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip(" .!?")


def parse(raw: str) -> Intent:
    original = (raw or "").strip()
    lang = detect_language(original)
    text = strip_wake(correct_misheard(normalize_tamil(original)))
    low = text.lower().strip()

    if not low:
        return Intent("greet", language=lang, raw=original)


    # --- reel-style Jarvis commands ---
    if re.search(r"(save memory|memory save)", low):
        return Intent("save_memory", language=lang, raw=original)
    if re.search(r"(close yourself|goodbye|bye goku|off aagu|shutdown yourself)", low):
        return Intent("close_self", language=lang, raw=original)
    if re.search(r"(calories|kcal)", low) and re.search(r"(inniki|today|total)", low):
        return Intent("calories_today", language=lang, raw=original)
    if re.search(r"(scan|idhu enna|what is this|calories evlo|how many calories)", low):
        return Intent("scan_camera", language=lang, raw=original)
    if re.search(r"(memory|nyabagam).*(sollu|summary|enna)", low):
        return Intent("memory_summary", language=lang, raw=original)
    m = re.search(r"(?:remember|nyabagam vechuko|note pannu)\s*[:\-]?\s*(.+)$", low)
    if m:
        return Intent("remember", text=m.group(1).strip(), language=lang, raw=original)

    # --- type text: "indha text type pannu: Hello" / "type: Hello" ---
    m = re.search(r"type(?:\s+pannu)?\s*[:\-]\s*(.+)$", text, re.I)
    if m:
        return Intent("type_text", text=m.group(1).strip(), language=lang, raw=original)

    # --- note: "note create pannu: ..." ---
    m = re.search(r"note\s*(?:create|ezhudhu|write)?\s*(?:pannu)?\s*[:\-]\s*(.+)$", text, re.I)
    if m and ("note" in low):
        return Intent("create_note", text=m.group(1).strip(), language=lang, raw=original)

    # --- create folder: "Projects nu folder create pannu" / "create folder Projects" ---
    m = re.search(r"^(.+?)\s+(?:nu|named|name)\s+(?:oru\s+)?folder\s+create", low)
    if not m:
        m = re.search(r"create\s+(?:a\s+)?folder\s+(?:named\s+)?(.+?)(?:\s+pannu)?$", low)
    if m:
        return Intent("create_folder", target=m.group(1).strip(" ."), language=lang, raw=original)

    m = re.search(r"^instagram(?:\s+la)?\s+([a-z0-9_.]+)\s+search", low)
    if m:
        return Intent("instagram_search", query=m.group(1),
                      language=lang, raw=original)
    # --- search: "youtube la ai agents search pannu" / "search ai agents on youtube" ---
    m = re.search(r"^(youtube|google)\s*(?:la|il|on|in)?\s+(.+?)\s+search", low)
    if m:
        return Intent("search", target=m.group(1), query=m.group(2).strip(), language=lang, raw=original)
    m = re.search(r"search\s+(.+?)\s+(?:on|in)\s+(youtube|google)$", low)
    if m:
        return Intent("search", target=m.group(2), query=m.group(1).strip(), language=lang, raw=original)
    m = re.search(r"^(.+?)\s+search\s*(?:pannu|pannunga)?$", low)
    if m and "search" in low:
        return Intent("search", target="google", query=m.group(1).strip(), language=lang, raw=original)


    # --- inside-app work ---
    m = re.search(r"^(?:click\s+(?:on\s+)?)?[\"']?(.+?)[\"']?\s+click\s*(?:pannu)?$", low)
    if m and "click" in low:
        return Intent("click_text", text=m.group(1).strip(), language=lang, raw=original)
    if re.search(r"(scroll\s+down|keezha\s+scroll|down\s+scroll)", low):
        return Intent("scroll", target="down", language=lang, raw=original)
    if re.search(r"(scroll\s+up|mela\s+scroll|up\s+scroll)", low):
        return Intent("scroll", target="up", language=lang, raw=original)
    if re.search(r"screen\s*(la)?\s*(enna|what)", low) or "screen text" in low:
        return Intent("screen_text", language=lang, raw=original)
    m = re.search(r"^(ctrl\+[a-z]|alt\+tab|enter|esc|tab|f5)\s*(?:press\s*)?(?:pannu)?$", low)
    if m:
        return Intent("press_keys", target=m.group(1), language=lang, raw=original)
    if re.search(r"^(save|copy|paste|select all)\s*(pannu)?$", low):
        combo = {"save": "ctrl+s", "copy": "ctrl+c", "paste": "ctrl+v",
                 "select all": "ctrl+a"}[low.split()[0] if not low.startswith("select") else "select all"]
        return Intent("press_keys", target=combo, language=lang, raw=original)
    if "new tab" in low:
        return Intent("press_keys", target="ctrl+t", language=lang, raw=original)
    if re.search(r"(refresh|reload)\s*(pannu)?$", low):
        return Intent("press_keys", target="f5", language=lang, raw=original)
    m = re.search(r"(?:page|indha page)\s*la\s+(.+?)\s+(?:thedu|find|search)", low)
    if m:
        return Intent("find_in_page", query=m.group(1).strip(), language=lang, raw=original)
    m = re.search(r"([a-z0-9-]+\.[a-z]{2,}(?:/\S*)?)\s*(?:website\s*)?(?:open|po|pannu)", low)
    if m and "." in m.group(1):
        return Intent("goto_url", query=m.group(1), language=lang, raw=original)
    m = re.search(r"^(.+?)\s+window\s*(?:ku\s*)?(?:po|focus|switch)", low)
    if m:
        return Intent("focus_window", target=m.group(1).strip(), language=lang, raw=original)

    # --- file operations ---
    m = re.search(r"^(.+?)\s+(?:file\s+)?rename\s+(?:to\s+)?(.+?)(?:\s+pannu)?$", low)
    if m and "rename" in low:
        return Intent("rename_file", query=m.group(1).strip(),
                      text=m.group(2).strip(), language=lang, raw=original)
    m = re.search(r"^(.+?)\s+(?:file\s+)?(move|copy)\s+(?:to\s+)?(.+?)(?:\s+(?:folder\s*)?pannu)?$", low)
    if m and ("move" in low or "copy" in low):
        return Intent("move_file" if m.group(2) == "move" else "copy_file",
                      query=m.group(1).strip(), target=m.group(3).strip(),
                      language=lang, raw=original)
    m = re.search(r"^(.+?)\s+(?:file\s+)?(?:delete|recycle)", low)
    if m and ("delete" in low or "recycle" in low):
        return Intent("recycle_file", query=m.group(1).strip(), language=lang, raw=original)
    m = re.search(r"^(.+?)\s+(?:file\s+)?(?:read|padichu\s+sollu|summary\s+sollu)", low)
    if m and ("read" in low or "padichu" in low or "summary" in low):
        return Intent("read_file", query=m.group(1).strip(), language=lang, raw=original)
    m = re.search(r"^(.+?)\s*(?:la|il|in)\s+(?:enna\s+)?(?:files|items)\s*(?:irukku|list|sollu)?", low)
    if m and ("files" in low or "list" in low):
        return Intent("list_folder", target=m.group(1).strip(), language=lang, raw=original)

    # --- close app ---
    if re.search(r"\b(close|moodhu|moodu|quit)\b", low):
        target = _clean_target(re.sub(r"\b(close|moodhu|moodu|quit)\b", " ", low))
        return Intent("close_app", target=APP_ALIASES.get(target, target), language=lang, raw=original)

    # --- simple info / media ---
    if re.search(r"\b(time|neram)\b", low) and re.search(r"\b(enna|what|now|ippo|current|sollu)\b", low):
        return Intent("time", language=lang, raw=original)
    if re.search(r"\b(date|day|thedhi)\b", low) and re.search(r"\b(enna|what|today|inniki|sollu)\b", low):
        return Intent("date", language=lang, raw=original)
    if re.search(r"\b(system|battery|ram|cpu)\b", low):
        return Intent("system", language=lang, raw=original)
    if "screenshot" in low:
        return Intent("screenshot", language=lang, raw=original)
    if re.search(r"volume\s*(increase|up|perusu)|sound\s*(increase|up)", low):
        return Intent("volume_up", language=lang, raw=original)
    if re.search(r"volume\s*(decrease|down|kammi)|sound\s*(decrease|down)", low):
        return Intent("volume_down", language=lang, raw=original)
    if "mute" in low:
        return Intent("mute", language=lang, raw=original)
    # --- play a song/video on YouTube ---
    m = re.search(r"\bplay\s+(.+)$", low)
    if m and len(low.split()) > 1:
        q = re.sub(r"\b(song|paatu|video|please|pannu|on youtube|in youtube|youtube la|youtube)\b",
                   " ", m.group(1))
        q = " ".join(q.split()).strip(" .")
        if q:
            return Intent("play_song", query=q, language=lang, raw=original)
    m = re.search(r"^(.+?)\s+(?:song|paatu)\s+(?:play|podu)\b", low)
    if m:
        return Intent("play_song", query=m.group(1).strip(),
                      language=lang, raw=original)
    if re.search(r"\b(pause|play)\b", low) and len(low.split()) <= 4:
        return Intent("play_pause", language=lang, raw=original)
    if low in {"help", "enna panna mudiyum", "what can you do", "commands"}:
        return Intent("help", language=lang, raw=original)

    m = re.search(r"(?:open\s+)?whatsapp\s+and\s+send\s+(.+?)\s+to\s+(.+)$", low)
    if m:
        return Intent("whatsapp_message", query=m.group(2).strip(),
                      text=m.group(1).strip(), language=lang, raw=original)
    m = re.search(r"(?:open\s+)?instagram\s+and\s+send\s+(.+?)\s+to\s+(.+)$", low)
    if m:
        return Intent("instagram_message",
                      query=m.group(2).strip().replace(" ", ""),
                      text=m.group(1).strip(), language=lang, raw=original)
    m = re.search(r"send\s+(.+?)\s+to\s+(.+?)\s+(?:on|in)\s+(whatsapp|instagram)$", low)
    if m:
        action = "whatsapp_message" if m.group(3) == "whatsapp" else "instagram_message"
        return Intent(action, query=m.group(2).strip(),
                      text=m.group(1).strip(), language=lang, raw=original)

    # --- Instagram / WhatsApp inside actions (Hari dictates) ---
    m = re.search(r"instagram(?:\s+la)?\s+([a-z0-9_.]+)\s+search", low)
    if m:
        return Intent("instagram_search", query=m.group(1),
                      language=lang, raw=original)
    m = re.search(r"instagram(?:\s+la)?\s+([a-z0-9_.]+)\s+follow", low)
    if m:
        return Intent("instagram_follow", query=m.group(1),
                      language=lang, raw=original)
    m = re.search(r"instagram(?:\s+la)?\s+([a-z0-9_.]+)(?:\s+ku)?\s+message\s*[:\-]?\s*(.+)$", low)
    if m:
        return Intent("instagram_message", query=m.group(1),
                      text=m.group(2).strip(), language=lang, raw=original)
    if re.search(r"instagram.*\bprofile\b|\bprofile\b.*instagram|open profile", low):
        return Intent("goto_url", query="https://www.instagram.com/",
                      target="Instagram profile", language=lang, raw=original)
    if "instagram" in low and re.search(r"\bnotifications?\b", low):
        return Intent("goto_url",
                      query="https://www.instagram.com/notifications/",
                      target="Instagram notifications", language=lang,
                      raw=original)
    if "instagram" in low and re.search(r"\bhome\b", low):
        return Intent("goto_url", query="https://www.instagram.com/",
                      target="Instagram home", language=lang, raw=original)
    m = re.search(r"instagram.*comment\s*[:\-]?\s*(.+)$", low)
    if m:
        return Intent("instagram_comment", text=m.group(1).strip(),
                      language=lang, raw=original)
    m = re.search(r"whatsapp(?:\s+la)?\s+([a-z][a-z ]*?)\s+(video|voice)?\s*call", low)
    if m:
        return Intent("whatsapp_call", query=m.group(1).strip(),
                      target=m.group(2) or "voice", language=lang,
                      raw=original)
    if "instagram" in low and re.search(r"\breels?\b", low):
        return Intent("goto_url", query="https://www.instagram.com/reels/",
                      target="Instagram reels", language=lang, raw=original)
    if "instagram" in low and re.search(r"\b(messages?|dm|inbox)\b", low):
        return Intent("goto_url",
                      query="https://www.instagram.com/direct/inbox/",
                      target="Instagram messages", language=lang, raw=original)
    m = re.search(r"whatsapp(?:\s+la)?\s+([a-z][a-z ]*?)(?:\s+ku)?\s+message\s*[:\-]?\s*(.+)$", low)
    if m:
        return Intent("whatsapp_message", query=m.group(1).strip(),
                      text=m.group(2).strip(), language=lang, raw=original)
    m = re.search(r"whatsapp(?:\s+la)?\s+([a-z][a-z ]*?)\s+(?:open|chat)\b", low)
    if m:
        return Intent("whatsapp_open", query=m.group(1).strip(),
                      language=lang, raw=original)

    # --- file/image inside a named folder ---
    m = re.search(r"open\s+(?:the\s+)?(.+?)\s+(?:inside|under|in)\s+(?:the\s+)?(.+?)\s+folder\b", low)
    if m:
        return Intent("open_inside", query=m.group(1).strip(),
                      target=m.group(2).strip(), language=lang, raw=original)
    m = re.search(r"(.+?)\s+folder\s+(?:la|ulla|inside)\s+(?:irukka\s+)?(.+?)\s+open", low)
    if m:
        return Intent("open_inside", query=m.group(2).strip(),
                      target=m.group(1).strip(), language=lang, raw=original)

    # --- Windows Settings deep links ---
    SETTINGS = {
        "wi-fi": "ms-settings:network-wifi", "wifi": "ms-settings:network-wifi",
        "bluetooth": "ms-settings:bluetooth", "display": "ms-settings:display",
        "sound": "ms-settings:sound", "apps": "ms-settings:appsfeatures",
        "privacy": "ms-settings:privacy", "update": "ms-settings:windowsupdate",
        "battery": "ms-settings:batterysaver",
        "personalization": "ms-settings:personalization",
        "network": "ms-settings:network", "storage": "ms-settings:storagesense",
    }
    if "settings" in low or re.search(r"\bgo to\b", low):
        for key, uri in SETTINGS.items():
            if key in low:
                return Intent("goto_url", query=uri, target=key + " settings",
                              language=lang, raw=original)
    if re.search(r"^\s*(research|search for|find out)\b", low):
        q = re.sub(r"^\s*(research|search for|find out)\s+(for\s+)?", "", low)
        return Intent("chat", query=("latest " + q.replace("current ", "") + " release") if "current" in q else q,
                      language=lang, raw=original)

    # --- deep links: go INSIDE the website/app ---
    if "canva" in low and re.search(r"presentation|ppt|slides", low):
        return Intent("open_site", target="canva_presentation",
                      language=lang, raw=original)
    if re.search(r"whatsapp", low) and re.search(
            r"web|login|open|thira|pannu", low):
        return Intent("open_site", target="whatsapp",
                      language=lang, raw=original)
    m = re.search(r"\b(?:go to|goto|open|po|ponga)\s+([a-z0-9.-]+\.[a-z]{2,})\b", low)
    if m:
        return Intent("goto_url", query="https://" + m.group(1),
                      language=lang, raw=original)

    # --- bare target (plan step like "youtube" after "open chrome and") ---
    if low in SITE_ALIASES:
        return Intent("open_site", target=SITE_ALIASES[low],
                      language=lang, raw=original)
    if low in APP_ALIASES:
        return Intent("open_app", target=APP_ALIASES[low],
                      language=lang, raw=original)
    if low in FOLDER_ALIASES:
        return Intent("open_folder", target=FOLDER_ALIASES[low],
                      language=lang, raw=original)

    # --- open something ---
    if re.search(r"\b(open|thira|thiranga|launch|start|kaattu|kaatu)\b", low):
        target = _clean_target(low)
        if target in APP_ALIASES:
            return Intent("open_app", target=APP_ALIASES[target], language=lang, raw=original)
        if target in SITE_ALIASES:
            return Intent("open_site", target=SITE_ALIASES[target], language=lang, raw=original)
        if target in FOLDER_ALIASES:
            return Intent("open_folder", target=FOLDER_ALIASES[target], language=lang, raw=original)
        # "... folder" / "... file" hints
        if "folder" in low:
            return Intent("open_folder", target=target, language=lang, raw=original)
        if "file" in low or re.search(r"\.(pdf|docx?|xlsx?|pptx?|txt|png|jpe?g|mp4|mp3|zip)$", target):
            return Intent("open_file", query=target, language=lang, raw=original)
        # Unknown name: try app/site alias inside, else treat as file/folder search
        for alias, canon in {**SITE_ALIASES, **APP_ALIASES}.items():
            if alias in target:
                action = "open_site" if alias in SITE_ALIASES else "open_app"
                return Intent(action, target=canon, language=lang, raw=original)
        return Intent("open_any", query=target, language=lang, raw=original)

    # Bare known name, e.g. just "canva" / "chrome"
    if low in SITE_ALIASES:
        return Intent("open_site", target=SITE_ALIASES[low], language=lang, raw=original)
    if low in APP_ALIASES:
        return Intent("open_app", target=APP_ALIASES[low], language=lang, raw=original)

    return Intent("chat", query=text, language=lang, raw=original)
