"""Set your Hugging Face key privately on this laptop only.

Run: py SET_HF_KEY.py
Type/paste the key when asked. It is saved as your Windows user
environment variable HF_API_KEY. It is never printed or sent anywhere.
"""
import getpass
import subprocess

key = getpass.getpass("Paste your NEW Hugging Face key (hidden): ").strip()
if not key.startswith("hf_"):
    print("That does not look like a Hugging Face key.")
else:
    subprocess.run(["setx", "HF_API_KEY", key], check=False,
                   capture_output=True)
    print("Saved on this laptop. Close PowerShell, open a new one,")
    print("then start Jarvis: py START_JARVIS.py")
