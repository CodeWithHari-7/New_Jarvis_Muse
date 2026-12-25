"""Simple Jarvis window: status orb, command box, wake toggle, log."""
from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext

from .core import Goku


class GokuWindow:
    def __init__(self, voice: bool = False):
        self.goku = Goku()
        self.voice_enabled = voice
        self.speaker = None
        self.listener = None
        self.stop_wake = threading.Event()
        if voice:
            try:
                from .voice import Listener, Speaker
                self.speaker = Speaker(self.goku.cfg["voice"].get("tts_rate", 175))
                self.listener = Listener(self.goku.cfg)
            except Exception as exc:
                print(f"Voice unavailable: {exc}")

        self.root = tk.Tk()
        self.root.title("Hey Goku — Hari's Jarvis")
        self.root.geometry("560x620")
        self.root.configure(bg="#0b1020")

        self.canvas = tk.Canvas(self.root, width=180, height=180,
                                bg="#0b1020", highlightthickness=0)
        self.canvas.pack(pady=14)
        self.orb = self.canvas.create_oval(25, 25, 155, 155,
                                           outline="#38bdf8", width=4)
        self.canvas.create_text(90, 90, text="GOKU", fill="#e0f2fe",
                                font=("Segoe UI", 20, "bold"))
        self.status = tk.Label(self.root, text="Ready Hari. 'Hey Goku' sollunga.",
                               bg="#0b1020", fg="#bae6fd", font=("Segoe UI", 11))
        self.status.pack()

        row = tk.Frame(self.root, bg="#0b1020")
        row.pack(pady=10, fill="x", padx=16)
        self.entry = tk.Entry(row, font=("Segoe UI", 12))
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", lambda _e: self.run_text())
        tk.Button(row, text="Run", command=self.run_text).pack(side="left", padx=6)
        if self.listener:
            tk.Button(row, text="🎙 Listen", command=self.listen_once).pack(side="left")

        self.wake_var = tk.BooleanVar(value=False)
        if self.listener:
            tk.Checkbutton(self.root, text="Wake mode — 'Hey Goku' ketta respond pannu",
                           variable=self.wake_var, command=self.toggle_wake,
                           bg="#0b1020", fg="#e0f2fe",
                           selectcolor="#1e293b").pack()

        self.log = scrolledtext.ScrolledText(self.root, height=16,
                                             font=("Consolas", 10),
                                             bg="#111827", fg="#e5e7eb")
        self.log.pack(fill="both", expand=True, padx=16, pady=12)
        self.say("Vanakkam Hari, naan Goku ready. Chrome open pannu, Canva thira — "
                 "epdi venumnaalum Tanglish-laye sollunga.")
        if self.listener:  # flow: run file -> wake mode auto ON -> voice command
            self.wake_var.set(True)
            self.toggle_wake()

    # ---------- helpers ----------
    def set_status(self, text: str, color: str = "#38bdf8") -> None:
        self.root.after(0, lambda: (self.status.config(text=text),
                                    self.canvas.itemconfig(self.orb, outline=color)))

    def say(self, text: str) -> None:
        self.log.insert("end", f"Goku: {text}\n")
        self.log.see("end")
        self.set_status(text[:80])
        if self.speaker:
            threading.Thread(target=self.speaker.say, args=(text,),
                             daemon=True).start()

    def confirm(self, question: str) -> bool:
        # Called from worker threads too; marshal dialog to UI thread.
        result: dict[str, bool] = {}
        done = threading.Event()

        def ask():
            result["ok"] = messagebox.askyesno("Goku — permission", question)
            done.set()

        self.root.after(0, ask)
        done.wait(timeout=120)
        return bool(result.get("ok"))

    def execute(self, command: str) -> None:
        if not command.strip():
            return
        self.log.insert("end", f"Hari: {command}\n")
        self.set_status("Working...", "#f59e0b")
        threading.Thread(target=self._execute_bg, args=(command,),
                         daemon=True).start()

    def _execute_bg(self, command: str) -> None:
        response = self.goku.handle(command, confirm=self.confirm)
        color = "#ef4444" if response.decision == "block" else "#22c55e"
        self.root.after(0, lambda: (self.say(response.text),
                                    self.set_status("Ready Hari.", color)))

    def run_text(self) -> None:
        command = self.entry.get()
        self.entry.delete(0, "end")
        self.execute(command)

    # ---------- voice ----------
    def listen_once(self) -> None:
        self.set_status("Listening... sollunga Hari", "#f59e0b")
        threading.Thread(target=self._listen_bg, daemon=True).start()

    def _listen_bg(self) -> None:
        try:
            command = self.listener.listen_command()
        except Exception as exc:
            msg = f"Mic problem Hari: {type(exc).__name__}: {exc}"
            print(msg)
            self.root.after(0, lambda msg=msg: self.say(msg))
            return
        if command:
            self.root.after(0, lambda: self.execute(command))
        else:
            self.root.after(0, lambda: self.say("Sariya kekkala Hari, marupadiyum sollunga."))

    def toggle_wake(self) -> None:
        if self.wake_var.get():
            self.stop_wake.clear()
            self.set_status("Wake mode ON — 'Hey Goku' sollunga", "#22c55e")
            threading.Thread(target=self._wake_loop, daemon=True).start()
        else:
            self.stop_wake.set()
            self.set_status("Wake mode OFF")

    def _wake_loop(self) -> None:
        while not self.stop_wake.is_set():
            try:
                command = self.listener.wait_for_wake(self.stop_wake)
            except Exception as exc:
                msg = f"Wake mic problem: {type(exc).__name__}: {exc}"
                print(msg)
                self.root.after(0, lambda msg=msg: self.say(msg))
                return
            if command is None:
                return
            if command:  # "Hey Goku, Chrome open pannu" in one breath
                self.root.after(0, lambda c=command: self.execute(c))
            else:
                self.root.after(0, lambda: self.say("Sollunga Hari!"))
                try:
                    follow = self.listener.listen_command()
                except Exception:
                    follow = ""
                if follow:
                    self.root.after(0, lambda c=follow: self.execute(c))

    def run(self) -> None:
        self.root.mainloop()
