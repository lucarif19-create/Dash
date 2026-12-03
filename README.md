# Dash - Local AI Assistant
A fully offline, system-level AI assistant built for Android. Features a floating Gemini-style orb, local LLM brain (llama.cpp), and silent background actions.

## Architecture
- **Brain:** `llama.cpp` running `qwen2.5-1.5b-instruct-q4_k_m.gguf` with JSON grammar.
- **Bridge:** Python Flask server (`dash_server.py`) handling routing, SQLite memory, and agentic loops.
- **Body:** Kotlin Android app with a Foreground Service for the floating overlay.

## How to Run
1. **Start the Brain:**
   `cd llama.cpp && ./build/bin/llama-server -m qwen2.5-1.5b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8000 -c 2048 --grammar-file json.gbnf`
2. **Start the Bridge (New Terminal):**
   `cd ~ && python dash_server.py`
3. **Open the App:** Tap the floating orb to activate.
