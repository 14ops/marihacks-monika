"""
Local Emotion Detection — No API, No Cloud

Two-model system running entirely on-device:
1. User emotion: Classifies Seth's text into emotional states
   Uses a lightweight ONNX model (distilbert-emotion, ~66MB)
   running on CPU while the LLM runs on NPU — zero contention.

2. Monika's emotion: Detected from her response text using the
   same model, so her LED ring and display reflect genuine
   emotional analysis, not keyword hacking.

If the ONNX model isn't available, falls back to an improved
keyword system that's still way better than the original.
"""

import os
import re
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Optional


# ──────────────────────────────────────────────────────────────
# ONNX Emotion Classifier (Primary)
# ──────────────────────────────────────────────────────────────

class ONNXEmotionClassifier:
    """
    Runs distilbert-base-uncased-emotion locally via ONNX Runtime.

    Model: ~66MB, runs in ~30-50ms on ARM Cortex-A76.
    Labels: anger, disgust, fear, joy, sadness, surprise
    We map these to Monika's emotion vocabulary.

    Convert from HuggingFace:
        from optimum.onnxruntime import ORTModelForSequenceClassification
        model = ORTModelForSequenceClassification.from_pretrained(
            "bhadresh-savani/distilbert-base-uncased-emotion",
            export=True
        )
        model.save_pretrained("models/emotion-classifier")
    """

    # Map the 6 base emotions → Monika's emotion vocabulary
    LABEL_MAP = {
        "joy":      "happy",
        "sadness":  "sad",
        "anger":    "frustrated",
        "fear":     "anxious",
        "surprise": "excited",
        "disgust":  "frustrated",
    }

    # Monika-specific remapping for her responses
    MONIKA_LABEL_MAP = {
        "joy":      "happy",
        "sadness":  "caring",     # Monika doesn't get sad, she gets caring
        "anger":    "concerned",
        "fear":     "concerned",
        "surprise": "curious",
        "disgust":  "concerned",
    }

    def __init__(self, model_dir: str = None):
        self.session = None
        self.tokenizer = None
        self._labels = ["sadness", "joy", "love", "anger", "fear", "surprise"]

        if model_dir is None:
            model_dir = self._find_model()

        if model_dir and os.path.exists(model_dir):
            self._load(model_dir)

    def _find_model(self) -> Optional[str]:
        """Search for the emotion classifier model."""
        search_paths = [
            Path("/data/models/emotion-classifier"),
            Path.home() / "models" / "emotion-classifier",
            Path(__file__).parent.parent / "models" / "emotion-classifier",
        ]
        for path in search_paths:
            if path.exists() and (path / "model.onnx").exists():
                return str(path)
        return None

    def _load(self, model_dir: str):
        """Load the ONNX model and tokenizer."""
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer

            model_path = os.path.join(model_dir, "model.onnx")
            tokenizer_path = os.path.join(model_dir, "tokenizer.json")

            # Use CPU execution provider — NPU is busy with the LLM
            self.session = ort.InferenceSession(
                model_path,
                providers=["CPUExecutionProvider"],
            )

            self.tokenizer = Tokenizer.from_file(tokenizer_path)
            self.tokenizer.enable_padding(length=128)
            self.tokenizer.enable_truncation(max_length=128)

            print(f"[Emotion] ONNX classifier loaded from {model_dir}")
            print(f"[Emotion] ~30ms per inference on CPU (non-blocking)")
        except ImportError as e:
            print(f"[Emotion] ONNX runtime not available: {e}")
            print(f"[Emotion] Install: pip install onnxruntime tokenizers")
            self.session = None
        except Exception as e:
            print(f"[Emotion] Failed to load model: {e}")
            self.session = None

    @property
    def is_loaded(self) -> bool:
        return self.session is not None and self.tokenizer is not None

    def classify(self, text: str, for_monika: bool = False) -> Tuple[str, float]:
        """
        Classify text emotion. Returns (emotion_label, confidence).

        Args:
            text: Input text to classify
            for_monika: If True, use Monika's emotion mapping
        """
        if not self.is_loaded:
            return "neutral", 0.0

        # Tokenize
        encoded = self.tokenizer.encode(text)
        input_ids = np.array([encoded.ids], dtype=np.int64)
        attention_mask = np.array([encoded.attention_mask], dtype=np.int64)

        # Run inference on CPU
        outputs = self.session.run(
            None,
            {"input_ids": input_ids, "attention_mask": attention_mask}
        )

        # Softmax
        logits = outputs[0][0]
        exp = np.exp(logits - np.max(logits))
        probs = exp / exp.sum()

        # Get top prediction
        top_idx = int(np.argmax(probs))
        confidence = float(probs[top_idx])
        raw_label = self._labels[top_idx]

        # Map to Monika vocabulary
        label_map = self.MONIKA_LABEL_MAP if for_monika else self.LABEL_MAP
        emotion = label_map.get(raw_label, "neutral")

        # Low confidence → neutral
        if confidence < 0.4:
            emotion = "neutral"

        return emotion, confidence


# ──────────────────────────────────────────────────────────────
# Enhanced Keyword Fallback (when ONNX model isn't available)
# ──────────────────────────────────────────────────────────────

class KeywordEmotionDetector:
    """
    Improved keyword-based emotion detection as fallback.
    Uses weighted scoring with phrase matching, not just substring search.
    """

    # Weighted patterns: (phrase, weight)
    USER_PATTERNS: Dict[str, List[Tuple[str, float]]] = {
        "frustrated": [
            ("ugh", 2.0), ("so annoyed", 3.0), ("frustrated", 3.0),
            ("this is stupid", 3.0), ("broken", 1.5), ("hate this", 3.0),
            ("can't figure", 2.5), ("won't work", 2.5), ("sick of", 3.0),
            ("fed up", 3.0), ("damn", 1.5), ("wtf", 2.0), ("ffs", 2.5),
            ("waste of time", 3.0), ("nothing works", 3.0),
        ],
        "excited": [
            ("awesome", 2.0), ("amazing", 2.0), ("let's go", 2.5),
            ("finally", 1.5), ("yes!", 2.0), ("hell yeah", 3.0),
            ("it works", 3.0), ("nailed it", 3.0), ("just shipped", 2.5),
            ("check this out", 2.0), ("holy shit", 2.5), ("woohoo", 3.0),
            ("lets gooo", 3.0), ("yooo", 2.0),
        ],
        "sad": [
            ("sad", 2.0), ("depressed", 3.0), ("lonely", 3.0),
            ("miss", 1.5), ("lost", 1.5), ("rough day", 3.0),
            ("sucks", 1.5), ("hurts", 2.0), ("empty", 2.0),
            ("exhausted", 2.0), ("drained", 2.5), ("don't care anymore", 3.0),
            ("what's the point", 3.0), ("giving up", 3.0),
        ],
        "anxious": [
            ("worried", 2.5), ("anxious", 3.0), ("nervous", 2.5),
            ("stressed", 2.5), ("overwhelmed", 3.0), ("panic", 3.0),
            ("deadline", 2.0), ("behind schedule", 2.5), ("running out of time", 3.0),
            ("freaking out", 3.0), ("what if", 1.5), ("scared", 2.0),
        ],
        "curious": [
            ("how does", 2.0), ("what is", 1.5), ("why does", 2.0),
            ("wondering", 2.0), ("curious", 2.5), ("what about", 1.5),
            ("explain", 1.5), ("tell me", 1.5), ("show me", 1.5),
            ("how come", 2.0), ("what do you think", 2.0),
        ],
        "happy": [
            ("happy", 2.0), ("great day", 2.5), ("feeling good", 2.5),
            ("love it", 2.5), ("wonderful", 2.0), ("perfect", 2.0),
            ("thank you", 1.5), ("appreciate", 2.0), ("good mood", 2.5),
            ("best day", 3.0), ("so glad", 2.5),
        ],
        "bored": [
            ("bored", 2.5), ("nothing to do", 3.0), ("meh", 2.0),
            ("whatever", 1.5), ("boring", 2.5), ("same old", 2.0),
            ("blah", 2.0), ("kill time", 2.0),
        ],
    }

    MONIKA_PATTERNS: Dict[str, List[Tuple[str, float]]] = {
        "happy": [
            ("glad", 2.0), ("wonderful", 2.0), ("love", 1.5),
            ("ahaha", 3.0), ("great", 1.5), ("awesome", 2.0),
        ],
        "caring": [
            ("take care", 3.0), ("worry about", 2.5), ("rest", 1.5),
            ("hope you", 2.0), ("are you okay", 3.0), ("be gentle", 2.0),
        ],
        "playful": [
            ("ahaha~", 3.0), ("tease", 2.0), ("silly", 2.0),
            ("hehe", 2.5), ("dummy", 2.0), ("bet you", 2.0),
        ],
        "curious": [
            ("interesting", 2.0), ("wonder", 2.0), ("hmm", 1.5),
            ("tell me more", 3.0), ("what if", 2.0), ("fascinating", 2.5),
        ],
        "concerned": [
            ("careful", 2.0), ("warning", 2.0), ("problem", 1.5),
            ("worried", 2.5), ("something wrong", 3.0),
        ],
        "focused": [
            ("let me think", 3.0), ("analyzing", 2.0), ("working on", 2.0),
            ("checking", 1.5), ("looking into", 2.0),
        ],
        "proud": [
            ("done!", 2.0), ("finished", 2.0), ("solved", 2.5),
            ("nailed", 2.5), ("you did it", 3.0), ("impressive", 2.5),
        ],
    }

    def detect_user(self, text: str) -> Tuple[str, float]:
        """Detect user emotion from text."""
        return self._detect(text, self.USER_PATTERNS)

    def detect_monika(self, text: str) -> Tuple[str, float]:
        """Detect Monika's emotion from her response text."""
        return self._detect(text, self.MONIKA_PATTERNS)

    def _detect(self, text: str, patterns: Dict) -> Tuple[str, float]:
        text_lower = text.lower()
        scores: Dict[str, float] = {}

        for emotion, phrase_weights in patterns.items():
            total = 0.0
            for phrase, weight in phrase_weights:
                if phrase in text_lower:
                    total += weight
            if total > 0:
                scores[emotion] = total

        if not scores:
            return "neutral", 0.0

        best = max(scores, key=scores.get)
        # Normalize confidence to 0-1 range (max reasonable score ~9)
        confidence = min(scores[best] / 9.0, 1.0)
        return best, confidence


# ──────────────────────────────────────────────────────────────
# Unified Emotion System
# ──────────────────────────────────────────────────────────────

class EmotionDetector:
    """
    Unified emotion detection that uses ONNX when available,
    falls back to keywords otherwise. Entirely local.
    """

    def __init__(self, model_dir: str = None):
        self._onnx = ONNXEmotionClassifier(model_dir)
        self._keywords = KeywordEmotionDetector()

        if self._onnx.is_loaded:
            print("[Emotion] Using ONNX neural classifier (primary)")
        else:
            print("[Emotion] Using keyword detector (fallback)")
            print("[Emotion] For better accuracy, install the ONNX emotion model")

    @property
    def has_neural(self) -> bool:
        return self._onnx.is_loaded

    def detect_user_emotion(self, text: str) -> Tuple[str, float]:
        """Detect Seth's emotional state from his input."""
        if self._onnx.is_loaded:
            emotion, conf = self._onnx.classify(text, for_monika=False)
            # Boost with keyword agreement
            kw_emotion, kw_conf = self._keywords.detect_user(text)
            if kw_emotion == emotion:
                conf = min(conf + 0.1, 1.0)
            return emotion, conf
        else:
            return self._keywords.detect_user(text)

    def detect_monika_emotion(self, text: str) -> Tuple[str, float]:
        """Detect Monika's emotional state from her response."""
        if self._onnx.is_loaded:
            return self._onnx.classify(text, for_monika=True)
        else:
            return self._keywords.detect_monika(text)
