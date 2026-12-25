"""Core brain: parse -> policy -> (confirm) -> tool -> reply."""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable

from . import parser, policy
from . import memory_store
from .knowledge import answer as knowledge_answer
from .llm import ask_groq, ask_huggingface, ask_ollama
from .tools import ROOT, Tools, load_config

HELP_TANGLISH = (
    "Naan idhellam panna mudiyum Hari:\n"
    "- Chrome / Canva / ella apps, files, folders open pannu\n"
    "- App ulla work: 'Create a design click pannu', scroll, type, save\n"
    "- Multi-step: 'Canva open pannu apram Create a design click pannu'\n"
    "- Downloads folder open pannu, en resume file open pannu\n"
    "- YouTube-la search pannu, time/system status sollu\n"
    "- Folder/note create, app close, type panna — permission kettutu dhaan pannuven\n"
    "- Pay panna, message reply panna, post panna — eppovum panna maaten"
)
HELP_EN = (
    "I can open Chrome/Canva/apps/folders/files, search YouTube/Google, "
    "tell time and system status, and control volume/media. Creating, closing, "
    "typing and screenshots need your permission first. I never pay, send "
    "messages, or post anything."
)


@dataclass
class Response:
    text: str
    action: str
    decision: str


class Goku:
    def __init__(self, dry_run: bool = False, full_access: bool = False):
        self.cfg = load_config()
        self.tools = Tools(self.cfg, dry_run=dry_run)
        self.dry_run = dry_run
        # Hari's full-access mode: his own commands execute without repeated
        # confirmation. Hard BLOCK rules (pay/message/post/permanent delete/
        # secrets/installs) are never overridden.
        self.full_access = full_access

    def _audit(self, raw: str, action: str, decision: str, result: str) -> None:
        if not self.cfg.get("audit_log", True) or self.dry_run:
            return
        try:
            log = ROOT / "goku-audit.log.jsonl"
            with log.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({
                    "time": datetime.now().isoformat(timespec="seconds"),
                    "command": raw, "action": action,
                    "decision": decision, "result": result[:300],
                }, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def handle(self, raw: str,
               confirm: Callable[[str], bool] | None = None) -> Response:
        steps = [st.strip() for st in re.split(
            r"\s+(?:apram|aprom|appuram|then|and then)\s+|\s*;\s*"
            r"|\s+and\s+(?=(?:open|play|close|save|search|scroll|click|type|"
            r"youtube|chrome|canva|downloads|documents|go|research|thedu|thira)\b)",
            raw, flags=re.I) if st.strip()]
        if len(steps) > 1 and ":" not in raw:
            return self._handle_plan(steps, confirm)
        intent = parser.parse(raw)
        decision = policy.decide(intent)
        tanglish = False  # Hari speaks Tamil/Tanglish; Goku replies in English

        if decision.level == "block":
            text = (f"Sorry Hari, {decision.reason} naan panna maaten. "
                    "Idhu unga safety rule." if tanglish else
                    f"Sorry Hari, I won't do {decision.reason}. That's your safety rule.")
            self._audit(raw, intent.action, "block", text)
            return Response(text, intent.action, "block")

        if decision.level == "confirm":
            question = self._confirm_question(intent, tanglish)
            approved = self.full_access or bool(confirm and confirm(question))
            if not approved:
                text = ("Okay Hari, permission illa, so panna la." if tanglish
                        else "Okay Hari, no permission, so I didn't do it.")
                self._audit(raw, intent.action, "confirm-denied", text)
                return Response(text, intent.action, "confirm-denied")

        try:
            text = self._execute(intent, tanglish)
        except Exception as exc:  # friendly error, never crash the agent
            text = f"Sorry Hari, I could not do that: {exc}"
        self._audit(raw, intent.action, decision.level, text)
        return Response(text, intent.action, decision.level)


    def _handle_plan(self, steps, confirm) -> Response:
        """Multi-step work: show the full plan, one permission, then execute.
        A blocked step stops the whole plan before anything runs."""
        intents = [parser.parse(st) for st in steps]
        decisions = [policy.decide(i) for i in intents]
        for intent, decision in zip(intents, decisions):
            if decision.level == "block":
                text = (f"I stopped the plan, Hari. '{intent.raw}' "
                        f"({decision.reason}) is something I will not do.")
                self._audit(" ; ".join(steps), "plan", "block", text)
                return Response(text, "plan", "block")
        if any(d.level == "confirm" for d in decisions) and not self.full_access:
            plan_text = "\n".join(f"{n}. {st}" for n, st in enumerate(steps, 1))
            question = f"Indha plan execute pannava Hari?\n{plan_text}"
            if not (confirm and confirm(question)):
                return Response("Okay Hari, I did not execute the plan.", "plan",
                                "confirm-denied")
        results = []
        for step in steps:
            resp = self.handle(step, confirm=lambda _q: True)
            results.append(resp.text)
            if not self.dry_run:
                time.sleep(0.7)  # let apps/windows load between steps
        text = "\n".join(results)
        self._audit(" ; ".join(steps), "plan", "allow", text)
        return Response(text, "plan", "allow")

    def _confirm_question(self, intent, tanglish: bool) -> str:
        what = {
            "create_folder": f"Documents-la '{intent.target}' folder create pannava?",
            "create_note": "Indha note save pannava?",
            "close_app": f"{intent.target} close pannava?",
            "type_text": f"Indha text type pannava: \"{intent.text[:80]}\"?",
            "screenshot": "Screenshot edukava?",
            "click_text": f"'{intent.text}' click pannava?",
            "find_in_page": f"Page-la '{intent.query}' thedava?",
            "rename_file": f"'{intent.query}' -> '{intent.text}' rename pannava?",
            "move_file": f"'{intent.query}' {intent.target}-ku move pannava?",
            "copy_file": f"'{intent.query}' {intent.target}-ku copy pannava?",
            "recycle_file": f"'{intent.query}' recycle bin-ku anupava?",
        }.get(intent.action, f"{intent.action} pannava?")
        return what if tanglish else what.replace("pannava", "— shall I do it?")

    def _execute(self, intent, tanglish: bool) -> str:
        t = self.tools
        a = intent.action
        if a == "greet":
            return "Sollunga Hari, naan ready!" if tanglish else "Yes Hari, I'm listening!"
        if a == "help":
            return HELP_TANGLISH if tanglish else HELP_EN
        if a == "time":
            return t.time_now()
        if a == "date":
            return t.date_today()
        if a == "system":
            return t.system_status()
        if a == "open_app":
            try:
                return t.open_app(intent.target)
            except FileNotFoundError:
                return t.open_any_app(intent.target)
        if a == "open_site":
            return t.open_site(intent.target)
        if a == "open_folder":
            return t.open_folder(intent.target)
        if a == "open_file":
            return t.open_file(intent.query)
        if a == "search":
            return t.search(intent.target, intent.query)
        if a == "create_folder":
            return t.create_folder(intent.target)
        if a == "create_note":
            return t.create_note(intent.text)
        if a == "close_app":
            return t.close_app(intent.target)
        if a == "type_text":
            return t.type_text(intent.text)
        if a == "screenshot":
            return t.screenshot()
        if a == "volume_up":
            return t.volume_up()
        if a == "volume_down":
            return t.volume_down()
        if a == "mute":
            return t.mute()
        if a == "play_pause":
            return t.play_pause()
        if a == "open_any":
            try:
                return t.open_any_app(intent.query)
            except FileNotFoundError:
                return t.open_file(intent.query)
        if a == "click_text":
            return t.click_text(intent.text)
        if a == "screen_text":
            return t.screen_text()
        if a == "scroll":
            return t.scroll(intent.target)
        if a == "press_keys":
            return t.press_keys(intent.target)
        if a == "goto_url":
            return t.goto_url(intent.query)
        if a == "find_in_page":
            return t.find_in_page(intent.query)
        if a == "focus_window":
            return t.focus_window(intent.target)
        if a == "list_folder":
            return t.list_folder(intent.target)
        if a == "read_file":
            return t.read_file(intent.query)
        if a == "rename_file":
            return t.rename_file(intent.query, intent.text)
        if a == "move_file":
            return t.move_or_copy(intent.query, intent.target, copy=False)
        if a == "copy_file":
            return t.move_or_copy(intent.query, intent.target, copy=True)
        if a == "recycle_file":
            return t.recycle_file(intent.query)
        if a == "save_memory":
            return memory_store.save_note("")
        if a == "remember":
            return memory_store.save_note(intent.text)
        if a == "memory_summary":
            return memory_store.summary()
        if a == "calories_today":
            total, items = memory_store.today_calories()
            names = ", ".join(f"{i['item']} {i['kcal']:g}" for i in items)
            return f"Your total today is {total:g} kilocalories, Hari." + (
                f" Items: {names}." if names else "")
        if a == "close_self":
            memory_store.save_note("")
            return "Memory saved. Goodbye, Hari!"
        if a == "open_inside":
            return t.open_inside(intent.target, intent.query)
        if a == "instagram_search":
            return t.instagram_search(intent.query)
        if a == "instagram_follow":
            return t.instagram_follow(intent.query)
        if a == "instagram_message":
            return t.instagram_message(intent.query, intent.text)
        if a == "whatsapp_open":
            return t.whatsapp_open(intent.query)
        if a == "whatsapp_message":
            return t.whatsapp_message(intent.query, intent.text)
        if a == "whatsapp_call":
            return t.whatsapp_call(intent.query, intent.target == "video")
        if a == "instagram_comment":
            return t.instagram_comment(intent.text)
        if a == "play_song":
            return self.tools.play_youtube(intent.query)
        if a == "scan_camera":
            return "Show it to the camera, Hari. Scanning now."
        if a == "chat":
            answer = (ask_huggingface(intent.query)
                      or ask_ollama(self.cfg, intent.query)
                      or ask_groq(intent.query))
            if answer:
                return answer
            answer = knowledge_answer(intent.query)
            if answer:
                return answer
            return ("Indha kelvi-ku local brain (Ollama) venum Hari. "
                    "Laptop commands ellame ippove work aagum — 'help' nu sollunga."
                    if tanglish else
                    "That question needs the free local brain (Ollama). "
                    "All laptop commands work now — say 'help'.")
        return "Puriyala Hari, konjam clear-a sollunga." if tanglish else \
            "I didn't understand, Hari. Please say it clearly."
