Originating author and project architect: Dennis M. Christie (CP8).
Source: README.txt (screened text derivative, 2026-12-17; raw archive held private)

---


Harmony Assistant — CP8 (Local v1)
==================================

This is a simple, local UI that talks to an Ollama model on your machine.

One‑time setup (Windows 10/11):
1) Install Ollama for Windows: https://ollama.com/download
2) Open PowerShell and run (once):
     setx OLLAMA_ORIGINS "*"
   Restart Ollama or reboot.
3) Pull a small model:
     ollama pull phi3:mini
   (Optional later: ollama pull llama3.1:8b)

Launch:
- Unzip this folder.
- Double‑click index.html to open the UI.
- Type a message and press Send.
- If you see a connection error, ensure Ollama is running.

Change model / URL:
- Edit fields on the left, press "Save config" to download a new config.json.
- Replace the existing config.json in this folder with that file.

Notes:
- Browser must be allowed to call http://localhost:11434 (the setx command allows this).
- This bundle keeps protocol read‑only and does not expose secrets.
- Share the ZIP only with people you choose. It is a local tool by design.
