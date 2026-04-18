# MonikaOS — Custom Linux for AI Inference

## Overview

MonikaOS is a minimal Linux distribution built with Buildroot, optimized for
running local LLM inference on ARM64 hardware (Icarus v2 motherboard).

## Design Goals

- **Boot to inference in < 5 seconds**
- **Read-only rootfs** (SquashFS) with writable overlay for user data
- **Zero network access by default** — no telemetry, no cloud
- **Pre-loaded models** — LLM weights memory-mapped from dedicated partition
- **Minimal attack surface** — only the packages needed for inference

## Build System

Target: Buildroot (alternative: Yocto for more complex configurations)

### Partition Layout

```
/dev/mmcblk0p1  boot     (FAT32, 64MB)   - kernel + DTB
/dev/mmcblk0p2  rootfs   (SquashFS, ~200MB) - read-only OS
/dev/mmcblk0p3  models   (ext4, ~16GB)   - LLM weights (mmap-friendly)
/dev/mmcblk0p4  data     (ext4+LUKS, ~8GB) - conversations, memory, config
```

### Kernel Config Priorities

- Enable: ARM64, NEON/SVE, NUMA, huge pages, mmap optimizations
- Enable: USB (for Coral TPU), M.2/PCIe (for Hailo)
- Disable: WiFi, Bluetooth, sound, video, filesystems we don't use
- Patch: RT-PREEMPT for consistent inference latency

### Included Software

```
llama.cpp       - LLM inference server (compiled with NEON + NPU support)
whisper.cpp     - Speech-to-text
piper           - Text-to-speech
python3.11      - Minimal Python for orchestrator
ollama          - Model management (optional, can use raw llama.cpp)
s6-rc           - Init system (fast, supervise services)
```

## Status

🚧 Not yet built — this is the design document for MonikaOS.
The first prototype will run on a Raspberry Pi 4/5 or Orange Pi 5.
