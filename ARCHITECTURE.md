# Just Monika — Technical Architecture

## Vision

Just Monika is a local AI companion that **refuses intellectual laziness**. Unlike cloud AIs that spoon-feed answers, Monika pushes the user to think for themselves. The entire architecture is **100% local** — no data leaves the device.

The system runs on the modular **Icarus v2** motherboard with a **custom Linux distro optimized for AI inference**.

---

## 1. Global Architecture

```text
┌─────────────────────────────────────────────────────────┐
│                    JUST MONIKA OS                       │
│              (Custom Linux distro - AI-optimized)       │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │   Monika     │  │  Reasoning  │  │  Emotion    │    │
│  │   Persona    │  │  Validator  │  │  Classifier │    │
│  │   Agent      │  │  Agent      │  │  Agent      │    │
│  └──────┬───────┘  └──────┬──────┘  └──────┬──────┘    │
│         │                 │                 │           │
│  ┌──────┴─────────────────┴─────────────────┴──────┐   │
│  │           SWARM ORCHESTRATOR                     │   │
│  │     (Agent routing, handoffs, shared state)      │   │
│  └──────────────────────┬──────────────────────────┘   │
│                         │                               │
│  ┌──────────────────────┴──────────────────────────┐   │
│  │           LOCAL INFERENCE ENGINE                  │   │
│  │         (Ollama / llama.cpp server)               │   │
│  └──────────────────────┬──────────────────────────┘   │
│                         │                               │
│  ┌──────────────────────┴──────────────────────────┐   │
│  │           HARDWARE ACCELERATION                   │   │
│  │    (Coral TPU / Hailo-8L / GPU / CPU fallback)    │   │
│  └─────────────────────────────────────────────────┘   │
│                                                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐    │
│  │    TTS       │  │    STT      │  │   Local     │    │
│  │  (Piper)     │  │  (Whisper)  │  │   RAG DB    │    │
│  └─────────────┘  └─────────────┘  └─────────────┘    │
│                                                         │
├─────────────────────────────────────────────────────────┤
│              ICARUS v2 MOTHERBOARD                      │
│     (ARM SoC + AI Accelerator + Modular Slots)          │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Custom Linux Distro — "MonikaOS"

### 2.1 Base and Philosophy

| Aspect | Choice | Justification |
|--------|-------|---------------|
| **Base** | Buildroot or Yocto | Minimal custom-built distro, no bloat |
| **Init** | systemd-minimal or s6 | Ultra-fast boot (<3s to ready inference) |
| **Kernel** | Custom compiled Linux | Only necessary drivers, RT-PREEMPT for latency |
| **Filesystem** | SquashFS (read-only) + rw overlay | Robust, fast boot, corruption protection |
| **Target** | ARM64 (Icarus v2) | Native board architecture |

### 2.2 Boot Optimizations (inspired by "Extreme Pi Boot" approach)

- **Stripped kernel**: remove all unnecessary drivers (no WiFi/BT if unused, no USB storage, etc.)
- **Integrated initramfs** into the kernel (no separate initrd)
- **Parallel init**: launch inference engine in parallel with the rest of the boot
- **Preload models**: direct mmap of model weights from a dedicated partition
- **Goal**: cold boot → Monika ready in **< 5 seconds**

### 2.3 Included Packages (and nothing else)

```text
System layer:
  - busybox (minimal coreutils)
  - systemd-minimal or s6-rc
  - networkd (LAN only, no default internet access)

Inference layer:
  - llama.cpp (server, compiled with hardware acceleration)
  - ollama (optional, API management layer)

App AI layer:
  - python3-minimal
  - swarm orchestrator (custom)
  - whisper.cpp (STT)
  - piper-tts (TTS)

Data layer:
  - sqlite3 (conversations, memory)
  - chromadb-embedded (local vector RAG)
```

---

## 3. Local LLM Swarm — Multi-Agent Architecture

### 3.1 Why a Swarm instead of a single model?

A single LLM cannot simultaneously:
- Play the Monika character with her personality
- Validate that the user has thought before answering
- Classify emotions to adapt the tone
- Manage long-term memory

The **swarm** distributes these responsibilities among specialized agents, each with its own system prompt and (optionally) its own model.

### 3.2 The Agents

#### Agent 1: Monika Persona (main)
```yaml
name: monika_persona
model: llama3.1:8b (or mistral:7b)
role: >
  Main character. Speaks like Monika — empathetic but demanding.
  Refuses to give the answer if the user hasn't shown
  they've thought about it. Asks Socratic questions.
tools:
  - memory_search (search in history)
  - handoff_to_reasoning_validator
  - handoff_to_emotion_classifier
```

#### Agent 2: Reasoning Validator (gatekeeper)
```yaml
name: reasoning_validator
model: phi-3-mini:3.8b (small, fast, good at logic)
role: >
  Analyzes the user's message. Determines if they've done
  their own research. Returns an effort score (0-10)
  and suggestions for questions to ask.
input: user message + conversation context
output: { effort_score: int, has_tried: bool, suggestions: list }
```

#### Agent 3: Emotion Classifier
```yaml
name: emotion_classifier
model: Fine-tuned DeBERTa (or small classifier LLM)
role: >
  Classifies the user's emotion to adapt
  Monika's tone (frustrated → encouraging, lazy → strict).
output: { emotion: str, confidence: float }
```

#### Agent 4: Memory Manager
```yaml
name: memory_manager
model: embedding model (nomic-embed-text or bge-small)
role: >
  Manages long-term memory. Stores important facts,
  preferences, history of studied topics.
  Uses RAG to enrich context.
backend: Local ChromaDB
```

### 3.3 Orchestration Flow (Swarm Pattern)

```text
User says something
        │
        ▼
┌─ Emotion Classifier ──────────────┐
│  → emotion: "frustrated"          │
│  → confidence: 0.87               │
└───────────────┬────────────────────┘
                │ (parallel)
┌─ Reasoning Validator ─────────────┐
│  → effort_score: 3/10             │
│  → has_tried: false               │
│  → suggestion: "Have you          │
│    checked the documentation?"    │
└───────────────┬────────────────────┘
                │
                ▼
┌─ Memory Manager ──────────────────┐
│  → context: "The user has been    │
│    working on Python for 2        │
│    weeks, struggled with          │
│    decorators last time"          │
└───────────────┬────────────────────┘
                │
                ▼
┌─ Monika Persona ──────────────────┐
│  Receives: emotion + effort_score │
│            + memory context       │
│                                   │
│  If effort_score < 5:             │
│    → Refuses the answer           │
│    → Asks questions               │
│    → Encourages research          │
│                                   │
│  If effort_score >= 5:            │
│    → Guides without giving answer │
│    → Validates reasoning          │
│    → Praises effort               │
└───────────────────────────────────┘
```

### 3.4 Recommended Framework

**Option A: OpenAI Swarm pattern (custom, lightweight)** ← Recommended

```python
# Works with any OpenAI-compatible backend (Ollama)
from swarm import Swarm
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="local"  # Ollama doesn't need a key
)
swarm = Swarm(client=client)
```

- Ultra-lightweight (~500 lines of core code)
- Native handoffs between agents
- Works with Ollama as backend
- Easy to understand and modify

**Option B: LangGraph (if complex workflows are needed)**
- More powerful but heavier
- Persistent state graph
- Better for workflows with complex conditional branches

**Option C: SmolAgents (Hugging Face)**
- Code-first (agents write Python)
- Excellent native local support
- Good for the HuggingFace ecosystem

---

## 4. Hardware — Icarus v2 + Acceleration

### 4.1 Target Configurations

#### Minimal Config (education/hackathon)
| Component | Spec | Role |
|-----------|------|------|
| SoC | RPi CM4 / Orange Pi 5 | CPU + RAM |
| RAM | 8 GB | Quantized models |
| AI Accel | Coral USB (4 TOPS) | Embedding + classifiers |
| Storage | 32 GB eMMC | OS + models |
| LLM Model | Phi-3-mini 3.8B (Q4) | ~2.5 GB, runs on CPU |

#### Recommended Config
| Component | Spec | Role |
|-----------|------|------|
| SoC | RK3588 (Orange Pi 5 Plus) | 8-core ARM, 6 TOPS NPU |
| RAM | 16-32 GB | Larger models |
| AI Accel | Hailo-8L (13 TOPS) or Coral M.2 Dual (8 TOPS) | Accelerated inference |
| Storage | 64 GB eMMC + NVMe | OS + multiple models |
| LLM Model | Llama 3.1 8B (Q4_K_M) | ~4.7 GB, optimal quality |

#### Performance Config (desktop/server)
| Component | Spec | Role |
|-----------|------|------|
| SoC/CPU | x86_64 or Apple Silicon | Raw power |
| RAM | 32-64 GB | Large models |
| GPU | RTX 3060+ (12 GB VRAM) | Fast inference |
| LLM Model | Mixtral 8x7B (Q4) or Llama 3.1 70B (Q4) | Maximum quality |

### 4.2 AI Accelerators — Comparison

| Accelerator | TOPS | Price ~USD | Interface | Best for |
|-------------|------|-----------|-----------|---------------|
| Coral USB | 4 | $30 | USB 3.0 | Classifiers, embeddings |
| Coral M.2 Dual | 8 | $40 | M.2 A+E/B+M | Higher throughput |
| Hailo-8L | 13 | $70 (with RPi kit) | M.2 | Medium models |
| Hailo-8 | 26 | ~$100 | M.2 | Accelerated small LLMs |
| RK3588 NPU | 6 | integrated | SoC | Basic, free |

**Important note**: Accelerators like Coral/Hailo are optimized for **vision/classification** models, not directly for autoregressive decoding of LLMs. For LLMs, a CPU with sufficient RAM (llama.cpp) or a GPU remains superior. Accelerators are useful for **auxiliary agents** (emotion classifier, STT, embeddings).

### 4.3 Hybrid Acceleration Strategy

```text
Main LLM (Monika Persona)          → CPU/GPU via llama.cpp
Small LLM (Reasoning Validator)    → CPU via llama.cpp (3B model)
Emotion Classifier (DeBERTa)       → Coral TPU / Hailo
Whisper STT                        → CPU (NEON optimized whisper.cpp)
Piper TTS                          → CPU (very lightweight)
Embeddings (nomic-embed-text)      → Coral TPU / CPU
```

---

## 5. Distributed Inference (Multi-Device Swarm)

For cases where a single device isn't enough (70B model, etc.):

### 5.1 exo — Split Model Across Devices

```text
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Device 1   │     │   Device 2   │     │   Device 3   │
│  Layers 0-10 │────▶│ Layers 11-21 │────▶│ Layers 22-32 │
│   (8GB RAM)  │     │   (8GB RAM)  │     │   (8GB RAM)  │
└──────────────┘     └──────────────┘     └──────────────┘
       ▲                                         │
       │              Pipeline                    │
       └──────────── Parallelism ◀───────────────┘
                   (LAN / Thunderbolt)
```

- **exo** automatically splits model layers across devices
- Auto-discovery via mDNS on the local network
- Exposes an OpenAI-compatible API
- **Prerequisites**: Gigabit LAN minimum, 10GbE recommended for large models
- **Use case**: Run Llama 70B on 3x Icarus boards with 8GB each

### 5.2 Multi-Board Icarus Architecture

```text
┌─── Icarus Board 1 (Head Node) ───┐
│  - Swarm Orchestrator             │
│  - Monika Persona Agent           │
│  - TTS / STT                      │
│  - API endpoint (for UI)          │
├───────────────────────────────────┤
│  exo node (layers 0-N)           │
└───────────────┬───────────────────┘
                │ LAN
┌───────────────┴───────────────────┐
│  Icarus Board 2 (Compute Node)   │
│  - exo node (layers N+1 - M)     │
│  - Reasoning Validator Agent      │
└───────────────┬───────────────────┘
                │ LAN
┌───────────────┴───────────────────┐
│  Icarus Board 3 (Compute Node)   │
│  - exo node (layers M+1 - end)   │
│  - Emotion Classifier (Coral)    │
└───────────────────────────────────┘
```

---

## 6. Recommended Models

### For the Main LLM (Monika)

| Model | Params | Quantized | RAM required | Quality | Speed |
|--------|--------|-----------|-------------|---------|---------|
| Phi-3-mini | 3.8B | Q4_K_M | ~2.5 GB | ★★★☆☆ | ★★★★★ |
| Mistral 7B | 7B | Q4_K_M | ~4.4 GB | ★★★★☆ | ★★★★☆ |
| Llama 3.1 8B | 8B | Q4_K_M | ~4.7 GB | ★★★★★ | ★★★★☆ |
| Qwen 2.5 7B | 7B | Q4_K_M | ~4.5 GB | ★★★★☆ | ★★★★☆ |
| Mixtral 8x7B | 46B (12B active) | Q4_K_M | ~26 GB | ★★★★★ | ★★★☆☆ |

**Recommendation**: Start with **Llama 3.1 8B Q4_K_M** — best quality/size ratio, excellent in French, good function calling.

### For Auxiliary Agents

| Role | Model | Size | Justification |
|------|--------|--------|---------------|
| Reasoning Validator | Phi-3-mini 3.8B Q4 | 2.5 GB | Fast, good at logic |
| Emotion Classifier | DeBERTa-v3-base | ~400 MB | Specialized, no need for LLM |
| Embeddings | nomic-embed-text | ~275 MB | Compact, performant |
| STT | Whisper small/medium | 500 MB - 1.5 GB | Good speed/quality tradeoff |
| TTS | Piper (fr voice) | ~50 MB | Ultra-light, real-time |

---

## 7. Security and Privacy

### Principles

1. **Zero network by default** — No active network interface except local LAN for multi-board
2. **Read-only filesystem** — SquashFS for OS, overlay for user data
3. **No telemetry** — No packages with phone-home
4. **Encryption at rest** — LUKS for the data partition (conversations, memory)
5. **No cloud, ever** — No dependency on an external service

### Threat Model

```text
✅ Protected against: cloud surveillance, data collection, profiling
✅ Protected against: internet outage (works 100% offline)
✅ Protected against: server obsolescence (no API dependency)
⚠️  Not protected against: physical access to the device (out of scope v1)
⚠️  Not protected against: compromise of the model itself (supply chain)
```

---

## 8. Inspiration — MonikA.I (Rubiksman78)

The existing project [MonikA.I](https://github.com/Rubiksman78/MonikA.I) is a submod for Monika After Story (MAS) that integrates:
- Local LLMs via text-generation-webui
- TTS with Coqui-AI / Tortoise-TTS
- STT with Whisper
- Emotion classification with DeBERTa

**What we keep**: The idea of combining LLM + TTS + STT + emotions locally.

**What we change**:
- Multi-agent swarm architecture instead of a single LLM
- Dedicated OS instead of a game mod
- Custom hardware (Icarus) instead of a Windows PC
- Anti-laziness philosophy integrated into the core of the system
- Fully in French (and multilingual eventually)

---

## 9. Technical Stack Summary

```text
┌─────────────────────────────────────┐
│            APPLICATION              │
│  Python 3.11+ / FastAPI             │
│  Swarm orchestrator (custom)        │
│  Interface: terminal / local web    │
├─────────────────────────────────────┤
│            INFERENCE                │
│  llama.cpp (main server)            │
│  Ollama (model management)          │
│  whisper.cpp (STT)                  │
│  piper (TTS)                        │
│  ChromaDB (vector RAG)              │
├─────────────────────────────────────┤
│          OS — MonikaOS              │
│  Buildroot/Yocto custom Linux       │
│  Kernel 6.x ARM64 optimized         │
│  Boot < 5s                          │
│  Read-only rootfs + overlay         │
├─────────────────────────────────────┤
│          HARDWARE                   │
│  Icarus v2 motherboard              │
│  ARM64 SoC (RK3588 or similar)      │
│  8-32 GB RAM                        │
│  AI Accelerator (Coral/Hailo)       │
│  Expansion modules                  │
└─────────────────────────────────────┘
```

---

## 10. Next Steps

1. **Software Prototype** — Swarm orchestrator + agents on PC/RPi with Ollama
2. **MonikaOS v0.1** — Minimal Buildroot image with pre-installed llama.cpp
3. **Icarus v2 Integration** — Port to the actual hardware
4. **Voice I/O** — Integrate Whisper + Piper
5. **Hack Club Hackathon** — Functional demo
