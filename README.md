# Just Monika

**Anti-laziness AI companion** on a modular Icarus v2 motherboard.

Unlike commercial AIs that spoon-feed you answers, Monika pushes you
to think for yourself. 100% local, zero data sent to the cloud.

## Architecture

Local LLM swarm with specialized agents:

- **Monika Persona** — Main character, Socratic method
- **Reasoning Validator** — Evaluates the user's research effort
- **Emotion Classifier** — Adapts tone based on emotional state
- **Memory Manager** — Long-term memory with local RAG

Runs on **MonikaOS**, a custom Linux distro optimized for local AI inference.

## Quick Start

```bash
# Prerequisites: Ollama installed with models
ollama pull llama3.1:8b
ollama pull phi3:mini

# Install
pip install -e .

# Run
monika

# Builder mode (true action-taking agent)
monika-agent "Build a CLI todo app with tests" --workspace ./sandbox
```

## Stack

| Layer | Technology |
|--------|--------|
| LLM Inference | llama.cpp / Ollama |
| Orchestration | Custom Swarm (Python) |
| STT | whisper.cpp |
| TTS | Piper |
| Memory | Local ChromaDB |
| OS | MonikaOS (Buildroot) |
| Hardware | Icarus v2 (ARM64) |

## Docs

- [Complete Architecture](ARCHITECTURE.md)
- [MonikaOS](os/README.md)
