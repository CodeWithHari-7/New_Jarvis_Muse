"""Hari's one-file flow: run this file -> Goku voice mode starts ->
say "Hey Goku" -> give voice command -> agent works.

    py START_GOKU.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from goku.gui import GokuWindow

if __name__ == "__main__":
    GokuWindow(voice=True).run()
