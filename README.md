# Just Monika — MariHacks 2026 submission

Multi-agent AI companion that watches your Obsidian vault, remembers what you write, and replies through a live constellation UI.

## Tracks hit

- **Agent Builder** — Monika is a persona agent built on a custom swarm runtime (monika/core/swarm.py)
- **Multi-Agent** — persona, reasoning_validator, emotion_classifier, fact_extractor, memory all run as distinct agents with handoffs
- **Real-World AI** — runs fully local on Ollama, indexes a real Obsidian vault, streams tool calls as observable events

## What is in here

```
marihacks/          FastAPI bridge + WebSocket event bus + Obsidian plugin
  server.py         /ws endpoint, REST chat, vault indexer bootstrap
  events.py         EventBus with cross-thread publish_sync
  event_tracer.py   Hooks agent handoffs + memory hits into the bus
  vault.py          Watchdog indexer, chunks notes into ChromaDB
  constellation.html Standalone visual demo (replay or live WS)
  plugin/           Obsidian plugin source (TypeScript)
  demo_vault/       Sample vault for zero-setup demos
  demo_events.jsonl 20 captured events from a real Ollama run

monika/             The agent swarm
  core/swarm.py     Lightweight OpenAI-compatible swarm
  agents/           persona, reasoning_validator, emotion_classifier
  memory/store.py   ChromaDB + Ollama embeddings RAG
```

## Running it

Prereqs: Ollama with `qwen2.5:1.5b` and `nomic-embed-text` pulled.

```bash
pip install -r marihacks/requirements.txt
export MONIKA_VAULT=/path/to/obsidian/vault
python -m marihacks.server
```

Open http://localhost:8765/viz for the constellation view, or install the plugin from `marihacks/plugin/`.

## Visuals

Static preview of the constellation layout lives at `marihacks/constellation_preview.png`.

The live view animates agent handoffs as particle-flow arcs between star clusters. Memory hits pulse a ring out of the galaxy spiral.
