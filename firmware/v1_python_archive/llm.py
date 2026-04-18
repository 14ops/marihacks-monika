"""
Monika's Brain — LLM Inference Interface

NOTE: This module is LEGACY v1 code (was for Orange Pi CM5 / RK3588S NPU).
⚠️  NOT USED IN ICARUS v2.0 — retained as reference only.
For Icarus v2.0, deep LLM inference runs on the home server (Ollama + 70B model).
The ESP32-P4 sends text queries via WiFi (ESP32-C6) and receives streaming tokens.
The Coral Edge TPU handles lightweight on-device inference (wake word, STT, intent).

The RKLLM runtime (v1 only) loads a .rkllm model file (converted from HuggingFace
via RKLLM Toolkit on an x86 PC) and runs inference on all 3 NPU cores
at 6 TOPS. Typical throughput: ~10 tok/s for 1.8B models.
"""

import ctypes
import os
import threading
import queue
from pathlib import Path
from typing import Optional, List, Dict

# ──────────────────────────────────────────────────────────────
# RKLLM C Library Bindings
# ──────────────────────────────────────────────────────────────

# Find the runtime library
_LIB_PATHS = [
    "/usr/lib/librkllmrt.so",
    "/usr/local/lib/librkllmrt.so",
    os.path.expanduser("~/rkllm/lib/librkllmrt.so"),
]

_rkllm_lib = None
for _path in _LIB_PATHS:
    if os.path.exists(_path):
        _rkllm_lib = ctypes.CDLL(_path)
        break

if _rkllm_lib is None:
    print("[LLM] WARNING: librkllmrt.so not found. Running in stub mode.")
    print("[LLM] Install RKLLM runtime or set LD_LIBRARY_PATH.")


# RKLLM callback type — called for each generated token
# void (*rkllm_callback)(const char* text, int size, int state)
# state: 0 = generating, 1 = done, -1 = error
RKLLM_CALLBACK = ctypes.CFUNCTYPE(
    None,
    ctypes.c_char_p,  # text
    ctypes.c_int,      # size
    ctypes.c_int,      # state (0=generating, 1=done, -1=error)
)


class RKLLMConfig(ctypes.Structure):
    """Mirrors the RKLLMParam struct from rkllm.h"""
    _fields_ = [
        ("model_path", ctypes.c_char_p),
        ("num_npu_core", ctypes.c_int),     # 1, 2, or 3 NPU cores
        ("max_context_len", ctypes.c_int),
        ("max_new_tokens", ctypes.c_int),
        ("top_k", ctypes.c_int),
        ("top_p", ctypes.c_float),
        ("temperature", ctypes.c_float),
        ("repeat_penalty", ctypes.c_float),
        ("frequency_penalty", ctypes.c_float),
        ("presence_penalty", ctypes.c_float),
        ("skip_special_token", ctypes.c_int),
        ("is_async", ctypes.c_int),
    ]


# ──────────────────────────────────────────────────────────────
# Token Stream Collector
# ──────────────────────────────────────────────────────────────

class TokenStream:
    """Collects tokens from the RKLLM callback into a complete response."""

    def __init__(self):
        self._tokens: List[str] = []
        self._done = threading.Event()
        self._error: Optional[str] = None
        self._queue: queue.Queue = queue.Queue()

    def on_token(self, text: bytes, size: int, state: int):
        """Called by the RKLLM callback for each token."""
        if state == -1:
            self._error = "RKLLM inference error"
            self._done.set()
            return
        if state == 1:
            self._done.set()
            return
        if text and size > 0:
            token = text.decode("utf-8", errors="replace")
            self._tokens.append(token)
            self._queue.put(token)

    def wait(self, timeout: float = 30.0) -> str:
        """Block until inference is complete. Returns full response text."""
        self._done.wait(timeout=timeout)
        if self._error:
            raise RuntimeError(self._error)
        return "".join(self._tokens)

    def stream(self):
        """Yield tokens as they arrive (for real-time TTS streaming)."""
        while not self._done.is_set() or not self._queue.empty():
            try:
                token = self._queue.get(timeout=0.1)
                yield token
            except queue.Empty:
                continue

    @property
    def is_done(self) -> bool:
        return self._done.is_set()


# ──────────────────────────────────────────────────────────────
# RKLLM Engine — Direct NPU Interface
# ──────────────────────────────────────────────────────────────

class RKLLMEngine:
    """
    Low-level RKLLM engine that talks directly to the NPU.
    No network. No API. Just silicon.
    """

    def __init__(self, model_path: str, num_cores: int = 3,
                 max_context: int = 512, max_tokens: int = 256):
        self.model_path = model_path
        self.num_cores = num_cores
        self.max_context = max_context
        self.max_tokens = max_tokens
        self._handle = None
        self._active_stream: Optional[TokenStream] = None
        self._lock = threading.Lock()

        # The C callback that routes tokens to our TokenStream
        @RKLLM_CALLBACK
        def _token_callback(text, size, state):
            if self._active_stream:
                self._active_stream.on_token(text, size, state)

        self._callback = _token_callback

    def load(self):
        """Load the .rkllm model onto the NPU."""
        if _rkllm_lib is None:
            print("[LLM] Stub mode — no NPU available")
            return

        model_path_bytes = self.model_path.encode("utf-8")
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Model not found: {self.model_path}")

        model_size_mb = os.path.getsize(self.model_path) / (1024 * 1024)
        print(f"[LLM] Loading model: {self.model_path} ({model_size_mb:.0f} MB)")
        print(f"[LLM] NPU cores: {self.num_cores}, context: {self.max_context}")

        # Set up parameters
        config = RKLLMConfig()
        config.model_path = model_path_bytes
        config.num_npu_core = self.num_cores
        config.max_context_len = self.max_context
        config.max_new_tokens = self.max_tokens
        config.top_k = 40
        config.top_p = ctypes.c_float(0.9)
        config.temperature = ctypes.c_float(0.7)
        config.repeat_penalty = ctypes.c_float(1.1)
        config.frequency_penalty = ctypes.c_float(0.0)
        config.presence_penalty = ctypes.c_float(0.0)
        config.skip_special_token = 1
        config.is_async = 0

        # Initialize the runtime
        handle = ctypes.c_void_p()
        ret = _rkllm_lib.rkllm_init(
            ctypes.byref(handle),
            ctypes.byref(config),
            self._callback
        )

        if ret != 0:
            raise RuntimeError(f"rkllm_init failed with code {ret}")

        self._handle = handle
        print(f"[LLM] Model loaded. NPU inference ready.")

    def generate(self, prompt: str) -> TokenStream:
        """
        Run inference on the NPU. Returns a TokenStream you can
        wait on or stream from.
        """
        if _rkllm_lib is None or self._handle is None:
            # Stub mode for development without hardware
            stream = TokenStream()
            stream._tokens = ["[stub mode — no NPU] I'm here, just waiting for my hardware."]
            stream._done.set()
            return stream

        with self._lock:
            stream = TokenStream()
            self._active_stream = stream

            prompt_bytes = prompt.encode("utf-8")
            _rkllm_lib.rkllm_run(
                self._handle,
                prompt_bytes,
                ctypes.c_int(len(prompt_bytes))
            )

            return stream

    def abort(self):
        """Abort current inference."""
        if _rkllm_lib and self._handle:
            _rkllm_lib.rkllm_abort(self._handle)

    def unload(self):
        """Release the model and NPU resources."""
        if _rkllm_lib and self._handle:
            _rkllm_lib.rkllm_destroy(self._handle)
            self._handle = None
            print("[LLM] Model unloaded. NPU released.")


# ──────────────────────────────────────────────────────────────
# Monika LLM — High-Level Chat Interface
# ──────────────────────────────────────────────────────────────

class MonikaLLM:
    """
    Monika's conversational interface. Builds prompts with system context,
    conversation history, and memory — then sends them straight to the NPU.

    No HTTP. No API. No cloud. Just Monika.
    """

    def __init__(self, model_path: str = None, prompt_file: Path = None,
                 num_cores: int = 3, max_context: int = 512, max_tokens: int = 256):
        # Find model file
        if model_path is None:
            model_path = self._find_model()

        self.engine = RKLLMEngine(
            model_path=model_path,
            num_cores=num_cores,
            max_context=max_context,
            max_tokens=max_tokens,
        )

        self.system_prompt = ""
        if prompt_file and prompt_file.exists():
            self.system_prompt = prompt_file.read_text().strip()

        self.history: List[Dict[str, str]] = []

    def _find_model(self) -> str:
        """Search for a .rkllm model file in standard locations."""
        search_paths = [
            Path("/data/models"),          # v1: NVMe/SATA data partition (v2: eMMC/SD)
            Path.home() / "models",
            Path(__file__).parent.parent / "models",
            Path("/opt/monika/models"),
        ]
        for base in search_paths:
            if base.exists():
                for f in sorted(base.glob("*.rkllm")):
                    return str(f)
        # Default fallback
        return str(Path.home() / "models" / "monika.rkllm")

    def load(self):
        """Load the model onto NPU. Call this once at startup."""
        # Set file descriptor limit (required by RKLLM)
        import resource
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (102400, 102400))
        except (ValueError, resource.error):
            pass  # May need root; non-fatal

        self.engine.load()

    def chat(self, user_input: str, memory_context: str = "",
             user_emotion: str = "neutral") -> str:
        """
        Synchronous chat. Builds prompt → runs NPU inference → returns response.

        This is NOT async because RKLLM runs synchronously on the NPU.
        The caller can wrap this in asyncio.to_thread() if needed.
        """
        # Build the full prompt in chat-ML style
        # RKLLM models converted from HuggingFace expect ChatML format
        prompt = self._build_prompt(user_input, memory_context, user_emotion)

        # Run inference directly on NPU
        stream = self.engine.generate(prompt)
        response = stream.wait(timeout=30.0)

        # Clean up response
        response = self._clean_response(response)

        # Update history
        self.history.append({"role": "user", "content": user_input})
        self.history.append({"role": "assistant", "content": response})

        # Trim history to keep context manageable
        if len(self.history) > 20:
            self.history = self.history[-20:]

        return response

    def chat_streaming(self, user_input: str, memory_context: str = "",
                       user_emotion: str = "neutral"):
        """
        Streaming chat — yields tokens as they're generated.
        Useful for real-time TTS: start speaking before the full
        response is generated.
        """
        prompt = self._build_prompt(user_input, memory_context, user_emotion)
        stream = self.engine.generate(prompt)

        full_response = []
        for token in stream.stream():
            full_response.append(token)
            yield token

        response = self._clean_response("".join(full_response))
        self.history.append({"role": "user", "content": user_input})
        self.history.append({"role": "assistant", "content": response})

        if len(self.history) > 20:
            self.history = self.history[-20:]

    def _build_prompt(self, user_input: str, memory_context: str,
                      user_emotion: str) -> str:
        """
        Build a ChatML-formatted prompt for RKLLM inference.

        ChatML format (used by Qwen, many fine-tuned models):
          <|im_start|>system\n{system}<|im_end|>
          <|im_start|>user\n{user}<|im_end|>
          <|im_start|>assistant\n
        """
        parts = []

        # System message with personality + memory + emotion context
        system = self.system_prompt
        if memory_context:
            system += f"\n\n## Current Memory Context\n{memory_context}"
        if user_emotion != "neutral":
            system += f"\n\n[Seth's current mood: {user_emotion}. Respond with care.]"

        parts.append(f"<|im_start|>system\n{system}<|im_end|>")

        # Recent conversation history (last 10 exchanges = 20 messages)
        for msg in self.history[-20:]:
            role = msg["role"]
            content = msg["content"]
            parts.append(f"<|im_start|>{role}\n{content}<|im_end|>")

        # Current user input
        parts.append(f"<|im_start|>user\n{user_input}<|im_end|>")

        # Open the assistant turn for generation
        parts.append("<|im_start|>assistant\n")

        return "\n".join(parts)

    def _clean_response(self, text: str) -> str:
        """Clean up model output — remove special tokens, trailing junk."""
        import re
        # Remove ChatML tokens that leaked into output
        text = text.replace("<|im_end|>", "").replace("<|im_start|>", "")
        text = re.sub(r"<\|.*?\|>", "", text)
        # Remove any "assistant:" prefix the model might generate
        text = re.sub(r"^(assistant|monika)\s*:\s*", "", text, flags=re.IGNORECASE)
        return text.strip()

    def unload(self):
        """Release NPU resources."""
        self.engine.unload()
