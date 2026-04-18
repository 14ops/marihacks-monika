# Just Monika System Constellation Diagram

## Overview
This document visualizes the Just Monika AI companion system as a constellation of interconnected components, inspired by the architectural overview in ARCHITECTURE.md.

## Main Constellation: Just Monika AI System

```
                                  ┌─────────────────────────────┐
                                  │        JUST MONIKA OS       │
                                  │   (Custom Linux Distro)     │
                                  └─────────────┬───────────────┘
                                                │
        ┌───────────────────────────────────────┼───────────────────────────────────────┐
        │                                       │                                       │
┌───────▼─────────┐                     ┌───────▼─────────┐                   ┌───────▼─────────┐
│   MONIKA        │                     │ REASONING       │                   │   EMOTION     │
│   PERSONA       │                     │ VALIDATOR       │                   │   CLASSIFIER  │
│   AGENT         │                     │ AGENT           │                   │   AGENT       │
└───────┬─────────┘                     └───────┬─────────┘                   └───────┬─────────┘
        │                                       │                                       │
        └───────────────┬───────────────────────┼───────────────────────┬───────────────┘
                        │                       │                       │
                        ▼                       ▼                       ▼
                ┌─────────────────────────────────────────────────────┐
                │        SWARM ORCHESTRATOR                           │
                │  (Agent routing, handoffs, shared state)            │
                └─────────────────┬───────────────────────────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────────┐
                    │   LOCAL INFERENCE ENGINE        │
                    │  (Ollama / llama.cpp server)    │
                    └─────────────────┬───────────────┘
                                      │
                    ┌─────────────────▼─────────────────┐
                    │          HARDWARE                 │
                    │ACCELERATION                       │
                    │(Coral TPU / Hailo-8L / GPU / CPU) │
                    └─────────────────┬─────────────────┘
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
┌───────▼─────────┐           ┌───────▼─────────┐           ┌───────▼─────────┐
│      TTS        │           │      STT        │           │   LOCAL RAG DB  │
│    (Piper)      │           │   (Whisper)     │           │                 │
└─────────────────┘           └─────────────────┘           └─────────────────┘
```

## Secondary Constellation: Icarus v2 Motherboard Hardware

```
                                  ┌─────────────────────────────┐
                                  │     ICARUS v2 MOTHERBOARD   │
                                  │  (ARM SoC + AI Accel + Modular Slots) │
                                  └─────────────┬───────────────┘
                                                │
        ┌───────────────────────────────────────┼───────────────────────────────────────┐
        │                                       │                                       │
┌───────▼─────────┐                     ┌───────▼─────────┐                   ┌───────▼─────────┐
│       SoC       │                     │     RAM         │                   │    Storage      │
│  RPi CM4 / OP5  │                     │  8-32 GB DDR4   │                   │  32-64GB eMMC   │
│RK3588 / x86_64  │                     │                 │                   │    + NVMe       │
└───────┬─────────┘                     └───────┬─────────┘                   └───────┬─────────┘
        │                                       │                                       │
        └───────────────┬───────────────────────┼───────────────────────┬───────────────┘
                        │                       │                       │
                        ▼                       ▼                       ▼
                ┌─────────────────────────────────────────────────────┐
                │        AI ACCELERATORS                              │
                │  (Coral USB / Hailo-8L / RK3588 NPU)                │
                │    4-13 TOPS for aux. agents                        │
                └─────────────────┬───────────────────────────────────┘
                                  │
                                  ▼
                    ┌─────────────────────────────┐
                    │      EXPANSION MODULES      │
                    │  (PMOD, GPIO, USB, etc.)    │
                    └─────────────────────────────┘
```

## Tertiary Constellation: Software Stack Layers

```
                                  ┌─────────────────────────────┐
                                  │         APPLICATION         │
                                  │  Python 3.11+ / FastAPI     │
                                  │  Custom Swarm Orchestrator  │
                                  │  Terminal / Local Web UI    │
                                  └─────────────────┬───────────┘
                                                    │
                                                    ▼
                    ┌─────────────────────────────┐
                    │        INFERENCE LAYER      │
                    │  llama.cpp (Main Server)    │
                    │  Ollama (Model Management)  │
                    │  whisper.cpp (STT)          │
                    │  Piper (TTS)                │
                    │  ChromaDB (Vector RAG)      │
                    └─────────────────┬───────────┘
                                      │
                                      ▼
                    ┌─────────────────────────────┐
                    │          MONIKAOS           │
                    │  Buildroot/Yocto Linux      │
                    │  Kernel 6.x ARM64 Optimized │
                    │  Boot < 5s                  │
                    │  Read-only RootFS + Overlay │
                    └─────────────────┬───────────┘
                                      │
                                      ▼
                    ┌─────────────────────────────┐
                    │          HARDWARE           │
                    │  Icarus v2 Motherboard      │
                    │  ARM64 SoC (RK3588+)        │
                    │  8-32 GB RAM                │
                    │  AI Accelerator             │
                    │  Expansion Modules          │
                    └─────────────────────────────┘
```

## Agent Communication Patterns (Data Flow Constellation)

```
                                  User Input
                                          │
                                          ▼
                    ┌─────────────────────────────────┐
                    │  PARALLEL PROCESSING START      │
                    └─────────────────┬───────────────┘
                                      │
        ┌─────────────────────────────┼─────────────────────────────┐
        │                             │                             │
▼                               ▼                             ▼
┌─────────────┐           ┌─────────────┐           ┌─────────────┐
│Emotion      │           │Reasoning    │           │Memory       │
│Classifier   │           │Validator    │           │Manager      │
└─────────────┘           └─────────────┘           └─────────────┘
        │                       │                       │
        └───────────┬───────────┘───────────┬───────────┘
                    │                       │
                    ▼                       ▼
            ┌─────────────────────────────────┐
            │   CONTEXT AGGREGATION POINT     │
            │  (Emotion + Effort + Memory)    │
            └─────────────────┬───────────────┘
                              │
                              ▼
                    ┌─────────────────────────────┐
                    │    MONIKA PERSONA AGENT     │
                    │  (Socratic Response Logic)  │
                    └─────────────────┬───────────┘
                                      │
                                      ▼
                            ┌─────────────────────┐
                            │   USER RESPONSE     │
                            │  (Guided Thinking)  │
                            └─────────────────────┘
                                    │
                                    ▼
                    ┌─────────────────────────────┐
                    │  FEEDBACK LOOP TO MEMORY    │
                    │  (Store Interaction)        │
                    └─────────────────────────────┘
```

## Key Constellation Properties

1. **Central Star**: Swarm Orchestrator - Central coordination point
2. **Orbital Bodies**: Four Primary Agents (Persona, Validator, Classifier, Manager)
3. **Supporting Stars**: Hardware Acceleration, Inference Engine, I/O Systems
4. **Background Cosmos**: MonikaOS and Icarus v2 Motherboard providing foundation
5. **Energy Flow**: Data moves from input → parallel processing → aggregation → persona → output → memory storage
6. **Stability Factors**: Local-first design, read-only OS, hardware isolation
7. **Expansion Nebulas**: Plugin architecture for additional capabilities

## Navigation Pointers

- **North**: Hardware Layer (Icarus v2 + Accelerators)
- **South**: Software Layers (Application → Inference → OS)
- **East**: Data Flow (Input → Processing → Output)
- **West**: Control Flow (Orchestration → Agent Coordination)
- **Center**: Swarm Orchestrator (System Heart)

## Related Documentation

- [ARCHITECTURE.md](../ARCHITECTURE.md) - Full technical specification
- [ROADMAP.md](../ROADMAP.md) - Development timeline and milestones
- [PROJECT_STATUS.md](../PROJECT_STATUS.md) - Current implementation status
- [TASKS.md](../TASKS.md) - Outstanding development tasks