# JOSEPH — Personal AI Assistant (JARVIS-Style)

A fully local, free, open-source JARVIS-style AI assistant built in Python.

**Current Phase: 11 — JARVIS Experience**

---

## What JOSEPH Can Do

- **Chat** through a polished desktop GUI (or terminal CLI) with streaming responses
- **Remember everything** — conversations, facts, preferences, projects (SQLite + ChromaDB vector memory)
- **Voice interaction** — wake word ("Joseph"), speech-to-text (Whisper), and neural TTS (Kokoro) for a full duplex conversation loop
- **Executive System** — a proactive background brain that tracks goals, courses, focus time, workspace snapshots, and knowledge
- **Operating modes** — Assistant / Executive / **JARVIS** (default): JARVIS observes and suggests without interrupting
- **Ambient awareness** — knows the time of day, active window, clipboard, and environment context
- **Computer awareness** — screenshots, screen analysis, code vision, document intelligence
- **Knowledge systems** — knowledge graph, knowledge vault, continuous learning agent, web curriculum
- **Automation** — browser/desktop tools, notes, reminders, tasks, weather, calendar/email (Google)
- **REST API** — FastAPI server for mobile/browser integrations, plus a JARVIS-style web HUD
- **Cognitive core** — decision engine, autonomy budget, behavior scheduling, self-improvement

---

## Setup Guide

### Step 1 — Install Python 3.12+

Download from https://www.python.org/downloads/ and check **"Add Python to PATH"** during install.

### Step 2 — Install Ollama

Install from https://ollama.com/download, then pull the models:

```
ollama serve          # keep this running
ollama pull qwen2.5:14b    # primary brain
ollama pull qwen2.5:0.5b   # ultra-fast fallback
```

### Step 3 — Set Up the Project

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

> TTS: `pip install pyttsx3` for the basic Windows voice, or install
> `kokoro-onnx` + `onnxruntime` + `soundfile` for the high-quality neural JARVIS voice
> (downloads ~80MB model on first use, then runs fully offline).

### Step 4 — Configure

Copy `.env.example` to a new file named `.env`, then update:
```
OLLAMA_MODEL=qwen2.5:14b     # primary brain (bigger = smarter)
OLLAMA_FALLBACK_MODEL=qwen2.5:0.5b
USER_NAME=Boss
VOICE_ENABLED=true
```

### Step 5 — Run JOSEPH

```
python main.py               # Desktop GUI (default)
python main.py --cli         # Terminal CLI
```

---

## Operating Modes

| Mode | Proactive | Creates tasks | Autonomous | Description |
|------|-----------|---------------|------------|-------------|
| `assistant` | No | No | No | Responds only when asked |
| `executive` | Yes | Yes | Yes | Full executive control |
| `jarvis` (default) | Yes | No | No | Calm, observes & suggests without interrupting |

Change modes in Settings, with `/mode` in the CLI, or via `settings.OPERATING_MODE`.

---

## Project Structure

```
joseph/
├── brain/              # LLM, orchestration, cognition, awareness, voice loop
├── executive/          # Goal-driven proactive companion system
├── memory/             # Short-term, long-term, vector memory
├── voice/              # Microphone, wake word, STT, TTS
├── automation/         # Browser + desktop automation
├── agents/             # Planning and task agents
├── scheduler/          # Reminders and scheduling
├── api/                # FastAPI REST server
├── ui/                 # Desktop GUI (customtkinter)
├── web_hud/            # JARVIS-style web HUD
├── configs/            # Settings, logging, JSON config
├── logs/               # Rotating log files
├── data/               # SQLite DB + ChromaDB (auto-created)
└── main.py             # Entry point
```

---

## JARVIS Upgrade Roadmap (implemented)

- **Phase A — Foundation**: 14b model primary (0.5b fallback), TTS enabled, README accurate, dead Hyper-layer code removed
- **Phase B — Duplex Voice**: always-on loop `wake word → STT → LLM → TTS` via `brain/jarvis_voice.py`
- **Phase C — Ambient Awareness**: `brain/ambient_context.py` feeds time/window/clipboard context into every response
- **Phase D — Real Control**: executive cognitive-action stubs completed with notifications & task follow-through
- **Phase E — HUD**: `web_hud/index.html` — JARVIS-style holographic dashboard served by the FastAPI server

---

## Special Commands

| Command | What it does |
|---------|-------------|
| `/help` | Show all commands |
| `/memory` | Show memory system status |
| `/facts` | Show what Joseph knows about you |
| `/remember <text>` | Explicitly save something to memory |
| `/search <query>` | Search your memories |
| `/mode <assistant\|executive\|jarvis>` | Switch operating mode |
| `/clear` | Clear current conversation |
| `/status` | Show system status |
| `/quit` | Exit Joseph |

---

## Data & Privacy

All data stays on your machine:

- Conversations: `data/memory.db` (SQLite)
- Vector memories: `data/chroma/` (ChromaDB)
- Logs: `logs/joseph.log`

Nothing is sent to the internet. The LLM runs locally via Ollama.

---

## Troubleshooting

**"Cannot connect to Ollama"** → Run `ollama serve` in a separate terminal and keep it open.

**"Model not found"** → `ollama pull qwen2.5:14b` (the fallback 0.5b model is used automatically if the primary isn't pulled yet).

**No voice output** → Install `pyttsx3` (fast, basic) or `kokoro-onnx` + `onnxruntime` + `soundfile` (neural). Check `VOICE_ENABLED=true` in `.env`.

**Responses are slow** → First response loads the model into memory. If consistently slow, switch `OLLAMA_MODEL=qwen2.5:7b` or back to `0.5b`.
