"""Entry point.

  python -m goku                 GUI (text)
  python -m goku --voice         GUI + microphone/TTS
  python -m goku --once "chrome open pannu"
  python -m goku --dry-run --once "canva thira"   (test, opens nothing)
"""
from __future__ import annotations

import argparse
import sys


def main() -> int:
    ap = argparse.ArgumentParser(prog="goku")
    ap.add_argument("--voice", action="store_true", help="enable mic + TTS")
    ap.add_argument("--once", metavar="COMMAND", help="run one command and exit")
    ap.add_argument("--dry-run", action="store_true", help="open nothing; test only")
    ap.add_argument("--yes", action="store_true",
                    help="auto-approve confirmation (testing only)")
    args = ap.parse_args()

    if args.once:
        from .core import Goku
        confirm = (lambda _q: True) if args.yes else (
            lambda q: input(f"{q} [y/N] ").strip().lower() in {"y", "yes", "aama"})
        resp = Goku(dry_run=args.dry_run).handle(args.once, confirm=confirm)
        print(resp.text)
        return 0

    from .gui import GokuWindow
    GokuWindow(voice=args.voice).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
