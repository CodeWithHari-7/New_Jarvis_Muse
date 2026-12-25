"""Goku's local long-term memory: notes + daily calorie log.

Stored only on Hari's laptop in data/memory.json.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "memory.json"


def _load() -> dict:
    if STORE.exists():
        try:
            return json.loads(STORE.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    return {"notes": [], "calories": {}, "saved_at": None}


def _save(data: dict) -> None:
    STORE.parent.mkdir(parents=True, exist_ok=True)
    data["saved_at"] = datetime.now().isoformat(timespec="seconds")
    STORE.write_text(json.dumps(data, indent=2, ensure_ascii=False),
                     encoding="utf-8")


def save_note(text: str) -> str:
    data = _load()
    if text.strip():
        data["notes"].append({
            "time": datetime.now().isoformat(timespec="seconds"),
            "text": text.strip(),
        })
    _save(data)
    return "Memory saved, Hari."


def add_calories(item: str, kcal: float) -> float:
    data = _load()
    today = date.today().isoformat()
    day = data["calories"].setdefault(today, {"total": 0, "items": []})
    day["items"].append({"item": item, "kcal": kcal})
    day["total"] = round(day["total"] + kcal, 1)
    _save(data)
    return day["total"]


def today_calories() -> tuple[float, list]:
    data = _load()
    day = data["calories"].get(date.today().isoformat(),
                                {"total": 0, "items": []})
    return day["total"], day["items"]


def summary() -> str:
    data = _load()
    total, items = today_calories()
    return (f"Memory: {len(data['notes'])} notes saved. "
            f"Calories today: {total:g} kcal "
            f"({len(items)} items).")
