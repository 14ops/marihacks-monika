# Icarus Firmware Architecture — Modular System Design

## 1. Modular Design Philosophy

The Icarus software architecture mirrors its hardware counterpart: a robust, unchanging central core that dynamically orchestrates a constellation of swappable modules. The primary directive is to guarantee that the core functionality (power management, baseline communication, and orchestration) remains flawlessly reliable, regardless of which peripheral modules (Displays, AI Accelerators, Audio DSPs) are added, disabled, or encounter errors. 

**Key Principles:**
- **Loose Coupling:** Modules never call each other directly. They interact through defined interfaces or a global Event Bus.
- **High Cohesion:** Each module strictly handles its own domain (e.g., the `DisplayModule` only handles rendering, oblivious to how the audio was transcribed).
- **Graceful Degradation:** If the `NetworkModule` fails, the `NeuralModule` automatically falls back to local inference.
- **Abstract Scalability:** Adding a new module (like a Camera) involves registering a standard interface rather than hardcoding hooks into the main loop.

---

## 2. Component Relationship Diagram

```mermaid
graph TD
    subgraph Core System [The Orchestrator]
        SM[System Manager / RTOS]
        SL[Service Locator / Registry]
        EB[Event Bus / Message Broker]
        PM[Power & Task Manager]
        CFG[Configuration Manager]
    end

    subgraph Hardware Modules [Swappable Implementations]
        Audio[Audio Module]
        Neural[Neural / TPU Module]
        Display[E-Ink Display Module]
        Net[Network / C6 Module]
        Sense[Environmental Sensors]
    end

    %% Core interactions
    SM -->|Initializes| SL
    SM -->|Initializes| EB
    SM -->|Routes Config| CFG
    
    %% Module registration
    Audio -.->|Registers| SL
    Neural -.->|Registers| SL
    Display -.->|Registers| SL
    Net -.->|Registers| SL
    Sense -.->|Registers| SL

    %% Event communication (loose coupling)
    Audio ==>|Publishes: AUDIO_READY| EB
    EB ==>|Subscribes| Neural
    Neural ==>|Publishes: TEXT_GENERATED| EB
    EB ==>|Subscribes| Display
    EB ==>|Subscribes| Net
```

---

## 3. Identify Core Functionality (The Non-Modular Core)

The **Core System** is the immutable heart of the framework. It handles:
1. **Bootstrapping & FreeRTOS Task Scheduling:** Starting the OS and allocating memory/core affinity.
2. **Event Brokering:** Centralized publish/subscribe event loop (e.g., `esp_event` loop).
3. **Service Registration:** Maintaining a registry of active, initialized modules.
4. **Configuration Mapping:** Reading system preferences (NVS/Storage) and distributing config structs.
5. **Power Management:** Monitoring battery, orchestrating deep sleep, and tracking watchdog timers.

---

## 4. Module Specifications & Interfaces

All functional capability is pushed outward into modules. 

#### A. Abstract Base Interface (`IcarusModule`)
In C (or C++), every module must implement a standard interface structure:
```c
typedef struct {
    const char* name;
    esp_err_t (*init)(void* config);
    esp_err_t (*start)(void);
    esp_err_t (*stop)(void);
    esp_err_t (*deinit)(void);
    bool (*is_healthy)(void);
} icarus_module_t;
```

#### B. Module Specifications

**1. AudioModule (Input/Output)**
- **Responsibilities:** Interface with I2S microphones (INMP441) and I2S amplifier (MAX98357A). Handle DSP filtering (if local) or route raw PCM buffers to the FPGA.
- **Dependencies:** I2S driver.
- **Publishes:** `EVENT_AUDIO_WAKE_WORD`, `EVENT_AUDIO_BUFFER_READY`.
- **Subscribes:** `EVENT_PLAY_TTS_STREAM`.

**2. NeuralModule (AI Inference)**
- **Responsibilities:** Manage Google Coral TPU over USB, execute TFLite models, evaluate Voice Activity Detection (VAD).
- **Dependencies:** USB Host API, TFLite Micro runtime.
- **Publishes:** `EVENT_TRANSCRIPT_READY`, `EVENT_INTENT_DETECTED`, `EVENT_EMOTION_DETECTED`.
- **Subscribes:** `EVENT_AUDIO_BUFFER_READY`.

**3. DisplayModule (Visual Feedback)**
- **Responsibilities:** Render UI, text, and Monika's emotional state on the SPI E-Ink display via partial refresh.
- **Dependencies:** SPI master driver.
- **Publishes:** None.
- **Subscribes:** `EVENT_EMOTION_DETECTED`, `EVENT_SYSTEM_STATE_CHANGE`, `EVENT_TRANSCRIPT_READY`.

**4. NetworkModule (Remote Offloading)**
- **Responsibilities:** Communicate with the ESP32-C6 companion or direct WiFi for websocket streaming to the Home Server.
- **Dependencies:** SPI/SDIO (for C6 communication) or LWIP/WiFi stack.
- **Publishes:** `EVENT_NETWORK_CONNECTED`, `EVENT_SERVER_RESPONSE_READY`.
- **Subscribes:** `EVENT_PROMPT_OFFLOAD_REQUIRED`.

---

## 5. Dependency Management: Service Locator Pattern

To decouple modules, we will use a **Service Locator** (or Registry) pattern. 
Traditional direct instantiation tightly couples the code (e.g., the Mic calling the TPU directly). Instead, modules request interfaces through the locator.

**Implementation Example:**
```c
// 1. Audio module initializes but doesn't know about NeuralModule
audio_module_init();
service_locator_register("AUDIO", &audio_interface);

// 2. Neural module needs audio data, so it queries the locator
audio_interface_t* audio = service_locator_get("AUDIO");
if (audio != NULL) {
    audio->register_pcm_callback(neural_process_audio);
}
```
*Alternatively, the strictest decoupling relies entirely on the **Event Bus**. Modules simply broadcast payloads (structs with pointers to audio buffers), and any interested module (Local TPU or Remote Network) picks it up independently.*

---

## 6. Configuration Management

Configuration occurs at two levels: **Compile-time** and **Run-time**.

**Compile-Time (Kconfig):**
Uses the standard ESP-IDF `menuconfig` system. Developers can enable/disable entire modules to save flash space or accommodate hardware changes (e.g., `CONFIG_ENABLE_EINK_DISPLAY=y`, `CONFIG_ENABLE_CORAL_TPU=n`). Code is `#ifdef` conditionally compiled.

**Run-Time (NVS / JSON):**
A centralized `ConfigManager` reads a configuration file from the SD card or Non-Volatile Storage (NVS) at boot. 
```json
{
  "modules": {
    "neural": { "mode": "hybrid", "fallback_to_server": true },
    "audio": { "mic_gain": 14, "speaker_volume": 75 },
    "display": { "invert_colors": false, "refresh_rate": "adaptive" }
  }
}
```
The Core reads this JSON, parses the sub-objects, and passes the specific configuration struct `void* config` into the `.init()` function of the corresponding module.

---

## 7. Testing Strategy

Isolating modules is critical for rapid iteration. We will use the **Unity Testing Framework** (native to ESP-IDF).

**A. Unit Testing (Isolated):**
- **Mocking:** Dependencies (like SPI drivers or USB stacks) are mocked using Fake Functions (e.g., FFF framework). 
- **Example:** Testing the `NeuralModule` by injecting a pre-recorded static audio buffer via software, bypassing the actual `AudioModule` and physical microphones. We assert that the module outputs the correct `EVENT_TRANSCRIPT_READY`.

**B. Integration Testing:**
- Modules are loaded together into a real environment. The Event Bus is monitored using a dedicated `TestObserverModule`.
- **Example:** Firing a simulated physical button press and ensuring the event trickles down through the `Core` -> `EventBus` -> `DisplayModule` (verifying UI update) and `AudioModule` (verifying listening chime).

---

## 8. Guidelines for Developing New Modules

To add future functionalities (e.g., a Camera Module), developers must:
1. **Define the Header:** Create the `camera_module.h` defining specific functions if bypassing the Event Bus.
2. **Implement `IcarusModule`:** Inherit the `icarus_module_t` struct, mapping the `init`, `start`, and `stop` lifecycle routines.
3. **Register Events:** Determine what payloads the module will publish to the Event Bus (e.g., `EVENT_FACE_DETECTED`), and add them to the global event ID enum.
4. **Subscribe to State:** Listen for global states (e.g., `EVENT_DEEP_SLEEP`), ensuring the module powers down its specific hardware safely.
5. **Register to Core:** Add registration logic to the `main.c` bootstrap sequence, wrapped in `#ifdef CONFIG_ENABLE_CAMERA` guards.
