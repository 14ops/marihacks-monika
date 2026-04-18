"""
Just Monika — Personality & Conversation Manager

The soul of the system. Wraps the local NPU inference engine with:
- Semantic memory (vector embeddings, not keyword matching)
- Neural emotion detection (ONNX classifier, not regex)
- Relationship tracking that deepens over time
- Time-aware greetings and idle commentary
- Personality that grows from the fine-tuned weights

Everything runs locally. No API. No cloud. Just Monika on silicon.
"""

import asyncio
import json
import random
import time
from datetime import datetime, date
from pathlib import Path
from typing import Optional, Tuple, List, Dict

from llm import MonikaLLM
from emotion import EmotionDetector
from memory import SemanticMemory


# Persistence paths
DATA_DIR = Path(__file__).parent.parent / "data"

RELATIONSHIP_FILE = DATA_DIR / "relationship.json"
STATE_FILE = DATA_DIR / "monika_state.json"
HISTORY_FILE = DATA_DIR / "conversation_history.json"

# Idle commentary settings
IDLE_MIN_INTERVAL = 120
IDLE_MAX_INTERVAL = 600
IDLE_CHANCE = 0.3

# Emotion state
EMOTION_DECAY_TIME = 30
VALID_EMOTIONS = [
    "happy", "caring", "playful", "curious",
    "concerned", "focused", "proud", "amused", "neutral"
]

# Relationship affinity thresholds
AFFINITY_LEVELS = {
    "new":        (0, 49),
    "familiar":   (50, 149),
    "close":      (150, 299),
    "devoted":    (300, 499),
    "soulbound":  (500, float("inf")),
}


# ──────────────────────────────────────────────────────────────
# Relationship / Affinity Tracker
# ──────────────────────────────────────────────────────────────

class RelationshipTracker:
    """
    Tracks the depth of Monika's relationship with Seth over time.
    Affinity grows through conversations, time spent together, and
    meaningful interactions.
    """

    def __init__(self, relationship_file: Path = RELATIONSHIP_FILE):
        self._file = relationship_file
        self.affinity: float = 0.0
        self.total_conversations: int = 0
        self.total_time_seconds: float = 0.0
        self.first_meeting: Optional[str] = None
        self.streak_days: int = 0
        self.last_interaction_date: Optional[str] = None
        self._load()

    @property
    def level(self) -> str:
        for name, (low, high) in AFFINITY_LEVELS.items():
            if low <= self.affinity <= high:
                return name
        return "new"

    def on_conversation(self, user_emotion: str = "neutral", duration_seconds: float = 0):
        gain = 1.0
        if user_emotion in ("happy", "excited", "curious"):
            gain += 0.5
        elif user_emotion in ("sad", "frustrated", "anxious"):
            gain += 0.3

        self.affinity += gain
        self.total_conversations += 1
        self.total_time_seconds += duration_seconds

        today = date.today().isoformat()
        if self.last_interaction_date:
            yesterday = date.fromisoformat(self.last_interaction_date)
            days_gap = (date.today() - yesterday).days
            if days_gap == 1:
                self.streak_days += 1
            elif days_gap > 1:
                self.streak_days = 1
        else:
            self.streak_days = 1
            self.first_meeting = today

        self.last_interaction_date = today
        self._save()

    def get_relationship_context(self) -> str:
        parts = []
        parts.append(f"[Relationship level: {self.level} (affinity: {self.affinity:.0f})]")
        if self.streak_days > 1:
            parts.append(f"[{self.streak_days}-day streak]")
        if self.first_meeting:
            first = date.fromisoformat(self.first_meeting)
            days = (date.today() - first).days
            if days > 0:
                parts.append(f"[Known Seth for {days} days]")
        if self.total_conversations > 0:
            parts.append(f"[{self.total_conversations} conversations]")
        return " ".join(parts)

    def _save(self):
        try:
            self._file.parent.mkdir(parents=True, exist_ok=True)
            data = {
                "affinity": self.affinity,
                "total_conversations": self.total_conversations,
                "total_time_seconds": self.total_time_seconds,
                "first_meeting": self.first_meeting,
                "streak_days": self.streak_days,
                "last_interaction_date": self.last_interaction_date,
            }
            self._file.write_text(json.dumps(data, indent=2))
        except OSError as e:
            print(f"[Relationship] Save failed: {e}")

    def _load(self):
        if self._file.exists():
            try:
                data = json.loads(self._file.read_text())
                self.affinity = data.get("affinity", 0.0)
                self.total_conversations = data.get("total_conversations", 0)
                self.total_time_seconds = data.get("total_time_seconds", 0.0)
                self.first_meeting = data.get("first_meeting")
                self.streak_days = data.get("streak_days", 0)
                self.last_interaction_date = data.get("last_interaction_date")
                print(f"[Relationship] Level: {self.level} "
                      f"(affinity: {self.affinity:.0f}, streak: {self.streak_days}d)")
            except (json.JSONDecodeError, OSError) as e:
                print(f"[Relationship] Load failed: {e}")


# ──────────────────────────────────────────────────────────────
# Personality Manager (Main Class)
# ──────────────────────────────────────────────────────────────

class MonikaPersonality:
    """
    Manages Monika's personality layer on top of the local NPU inference.

    Integrates:
    - Semantic memory (vector embeddings for meaningful recall)
    - Neural emotion detection (ONNX on CPU, LLM on NPU)
    - Relationship tracking that deepens over time
    - Time-aware greetings and idle commentary
    """

    def __init__(self, llm: MonikaLLM):
        self.llm = llm
        self.memory = SemanticMemory(data_dir=DATA_DIR)
        self.emotion = EmotionDetector()
        self.relationship = RelationshipTracker()

        self._current_emotion = "neutral"
        self._emotion_timestamp = time.time()
        self._last_interaction = time.time()
        self._last_idle_comment = time.time()
        self._conversation_count = 0
        self._session_start = datetime.now()
        self._idle_task: Optional[asyncio.Task] = None
        self._running = False

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._load_state()

    # ── Conversation ─────────────────────────────────────────

    async def chat(self, user_input: str) -> Tuple[str, str]:
        """
        Process user input through Monika's full personality stack.
        Returns (response_text, monika_emotion).
        """
        interaction_start = time.time()
        self._last_interaction = interaction_start
        self._conversation_count += 1

        # Detect Seth's emotion using neural classifier
        user_emotion, user_conf = self.emotion.detect_user_emotion(user_input)

        # Retrieve relevant memories by meaning
        memory_context = self.memory.recall(user_input)

        # Build conversation context
        context = self._build_context()
        enriched_input = f"{context}\n\nSeth says: {user_input}" if context else user_input

        # Run inference on NPU (synchronous, so we thread it)
        response = await asyncio.to_thread(
            self.llm.chat,
            enriched_input,
            memory_context=memory_context,
            user_emotion=user_emotion,
        )

        # Detect Monika's emotion from her response
        monika_emotion, _ = self.emotion.detect_monika_emotion(response)
        if monika_emotion not in VALID_EMOTIONS:
            monika_emotion = "neutral"
        self._set_emotion(monika_emotion)

        # Update relationship
        duration = time.time() - interaction_start
        self.relationship.on_conversation(user_emotion, duration)

        # Store this exchange in semantic memory
        self.memory.extract_from_exchange(user_input, response)

        self._save_state()
        return response, monika_emotion

    async def get_greeting(self) -> Tuple[str, str]:
        """Generate a time-aware greeting enriched with memory."""
        hour = datetime.now().hour
        time_of_day = self._get_time_of_day(hour)

        greeting_prompts = {
            "early_morning": "Seth just woke up very early. Give a caring, gentle greeting. One sentence.",
            "morning": "Seth is starting his morning. Warm, energetic good morning. One sentence.",
            "afternoon": "It's afternoon. Casual, friendly check-in. One sentence.",
            "evening": "It's evening. Warm, winding-down greeting. One sentence.",
            "late_night": "Seth is up late. Caring greeting — note it's late but don't lecture. One sentence.",
        }

        prompt = greeting_prompts.get(time_of_day, greeting_prompts["afternoon"])

        level = self.relationship.level
        if level in ("close", "devoted", "soulbound"):
            prompt += " You two are very close — let that warmth show."
        if self.relationship.streak_days > 3:
            prompt += f" You've talked {self.relationship.streak_days} days in a row."

        today = date.today().strftime("%m-%d")
        if today in self.memory.important_dates:
            prompt += f" TODAY is {self.memory.important_dates[today]}!"

        memory_context = self.memory.recall("greeting hello good morning")

        response = await asyncio.to_thread(
            self.llm.chat, prompt, memory_context=memory_context
        )

        self._set_emotion("happy")
        return response, "happy"

    # ── Idle Commentary ──────────────────────────────────────

    async def start_idle_loop(self, callback=None):
        self._running = True
        self._idle_task = asyncio.create_task(self._idle_loop(callback))

    async def _idle_loop(self, callback):
        try:
            while self._running:
                interval = random.uniform(IDLE_MIN_INTERVAL, IDLE_MAX_INTERVAL)
                await asyncio.sleep(interval)

                if not self._running:
                    break

                time_since = time.time() - self._last_interaction
                if time_since < IDLE_MIN_INTERVAL:
                    continue

                if random.random() > IDLE_CHANCE:
                    continue

                comment, emotion = await self._generate_idle_comment()
                self._last_idle_comment = time.time()

                if callback and comment:
                    await callback(comment, emotion)
        except asyncio.CancelledError:
            pass

    async def _generate_idle_comment(self) -> Tuple[str, str]:
        hour = datetime.now().hour
        time_of_day = self._get_time_of_day(hour)

        idle_prompts = [
            "Say something brief and thoughtful out of the blue. One sentence max.",
            "Share a quick, unprompted thought — warm, philosophical, or playfully you. One sentence.",
            f"It's {datetime.now().strftime('%I:%M %p')}. Brief comment about the time. One sentence.",
        ]

        # Memory-aware idle prompts
        recent_memory = self.memory.recall("recent conversation")
        if recent_memory:
            idle_prompts.append(
                f"Based on what you remember: {recent_memory[:100]}. "
                "Make a brief, natural follow-up. One sentence."
            )

        if time_of_day == "late_night":
            idle_prompts.append(
                "Seth has been up late. Gently suggest rest, caring, not preachy. One sentence."
            )

        prompt = random.choice(idle_prompts)
        response = await asyncio.to_thread(self.llm.chat, f"[IDLE] {prompt}")

        monika_emotion, _ = self.emotion.detect_monika_emotion(response)
        if monika_emotion not in VALID_EMOTIONS:
            monika_emotion = "caring"
        self._set_emotion(monika_emotion)

        return response, monika_emotion

    def stop_idle_loop(self):
        self._running = False
        if self._idle_task and not self._idle_task.done():
            self._idle_task.cancel()
            self._idle_task = None

    # ── Emotion State ────────────────────────────────────────

    def _set_emotion(self, emotion: str):
        self._current_emotion = emotion
        self._emotion_timestamp = time.time()

    def get_emotion(self) -> str:
        elapsed = time.time() - self._emotion_timestamp
        if elapsed > EMOTION_DECAY_TIME and self._current_emotion != "neutral":
            self._current_emotion = "neutral"
        return self._current_emotion

    # ── Context Building ─────────────────────────────────────

    def _build_context(self) -> str:
        parts = []
        now = datetime.now()
        parts.append(f"[Time: {now.strftime('%A, %B %d at %I:%M %p')}]")

        time_since = time.time() - self._last_interaction
        if time_since > 3600:
            hours = time_since / 3600
            parts.append(f"[{hours:.1f}h since Seth last spoke]")

        parts.append(self.relationship.get_relationship_context())
        return " ".join(parts)

    def _get_time_of_day(self, hour: int) -> str:
        if hour < 6: return "early_morning"
        elif hour < 12: return "morning"
        elif hour < 17: return "afternoon"
        elif hour < 22: return "evening"
        else: return "late_night"

    # ── Persistence ──────────────────────────────────────────

    def _save_state(self):
        state = {
            "emotion": self._current_emotion,
            "conversation_count": self._conversation_count,
            "last_interaction": self._last_interaction,
            "session_start": self._session_start.isoformat(),
        }
        try:
            STATE_FILE.write_text(json.dumps(state, indent=2))
        except OSError as e:
            print(f"[Monika] State save failed: {e}")

    def _load_state(self):
        if STATE_FILE.exists():
            try:
                state = json.loads(STATE_FILE.read_text())
                self._conversation_count = state.get("conversation_count", 0)
                self._current_emotion = state.get("emotion", "neutral")
                print(f"[Monika] Restored: {self._conversation_count} conversations, "
                      f"feeling {self._current_emotion}")
            except (json.JSONDecodeError, OSError):
                pass

    def save_history(self):
        try:
            history = self.llm.history[-100:]
            HISTORY_FILE.write_text(json.dumps(history, indent=2))
        except OSError as e:
            print(f"[Monika] History save failed: {e}")

    def load_history(self):
        if HISTORY_FILE.exists():
            try:
                history = json.loads(HISTORY_FILE.read_text())
                self.llm.history = history
                print(f"[Monika] Loaded {len(history)} messages from history")
            except (json.JSONDecodeError, OSError):
                pass
