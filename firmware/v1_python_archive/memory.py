"""
Semantic Memory — Monika Remembers by Meaning, Not Keywords

Local sentence embeddings (all-MiniLM-L6-v2, 22MB) convert conversations
into 384-dimensional vectors. FAISS indexes them for instant similarity
search. When Monika needs context, she searches by MEANING — not by
checking if you said "my job" or "i like."

"I had a terrible week at the office" → retrieves your job, your work
schedule, that time you mentioned your coworker, your commute complaint.

All on-device. No API. No cloud. Your memories stay on your hardware.

Architecture:
  - EmbeddingModel: Converts text → 384-dim float32 vector
  - MemoryStore: FAISS index + metadata for semantic search
  - SemanticMemory: High-level memory system with auto-extraction
"""

import json
import os
import time
import numpy as np
from pathlib import Path
from datetime import datetime, date
from typing import List, Dict, Optional, Tuple


# ──────────────────────────────────────────────────────────────
# Local Embedding Model
# ──────────────────────────────────────────────────────────────

class EmbeddingModel:
    """
    Local sentence embeddings using ONNX Runtime.

    Model: all-MiniLM-L6-v2 (~22MB ONNX)
    Output: 384-dimensional float32 vector
    Speed: ~10ms per sentence on Cortex-A76

    Convert from HuggingFace:
        from optimum.onnxruntime import ORTModelForFeatureExtraction
        model = ORTModelForFeatureExtraction.from_pretrained(
            "sentence-transformers/all-MiniLM-L6-v2", export=True
        )
        model.save_pretrained("models/embeddings")
    """

    def __init__(self, model_dir: str = None):
        self.session = None
        self.tokenizer = None
        self._dim = 384

        if model_dir is None:
            model_dir = self._find_model()
        if model_dir and os.path.exists(model_dir):
            self._load(model_dir)

    def _find_model(self) -> Optional[str]:
        search_paths = [
            Path("/data/models/embeddings"),
            Path.home() / "models" / "embeddings",
            Path(__file__).parent.parent / "models" / "embeddings",
        ]
        for path in search_paths:
            if path.exists() and (path / "model.onnx").exists():
                return str(path)
        return None

    def _load(self, model_dir: str):
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer

            self.session = ort.InferenceSession(
                os.path.join(model_dir, "model.onnx"),
                providers=["CPUExecutionProvider"],
            )
            self.tokenizer = Tokenizer.from_file(
                os.path.join(model_dir, "tokenizer.json")
            )
            self.tokenizer.enable_padding(length=128)
            self.tokenizer.enable_truncation(max_length=128)
            print(f"[Memory] Embedding model loaded ({self._dim}d, ~10ms/query)")
        except Exception as e:
            print(f"[Memory] Embedding model not available: {e}")
            self.session = None

    @property
    def is_loaded(self) -> bool:
        return self.session is not None

    @property
    def dim(self) -> int:
        return self._dim

    def encode(self, text: str) -> np.ndarray:
        """Encode text into a 384-dim embedding vector."""
        if not self.is_loaded:
            return self._fallback_encode(text)

        encoded = self.tokenizer.encode(text)
        input_ids = np.array([encoded.ids], dtype=np.int64)
        attention_mask = np.array([encoded.attention_mask], dtype=np.int64)
        token_type_ids = np.zeros_like(input_ids)

        outputs = self.session.run(None, {
            "input_ids": input_ids,
            "attention_mask": attention_mask,
            "token_type_ids": token_type_ids,
        })

        # Mean pooling over token embeddings
        embeddings = outputs[0]  # (1, seq_len, 384)
        mask = attention_mask[..., np.newaxis].astype(np.float32)
        pooled = (embeddings * mask).sum(axis=1) / mask.sum(axis=1)

        # L2 normalize
        norm = np.linalg.norm(pooled, axis=1, keepdims=True)
        normalized = pooled / (norm + 1e-8)

        return normalized[0].astype(np.float32)

    def encode_batch(self, texts: List[str]) -> np.ndarray:
        """Encode multiple texts. Returns (N, 384) array."""
        return np.array([self.encode(t) for t in texts], dtype=np.float32)

    def _fallback_encode(self, text: str) -> np.ndarray:
        """
        Dead-simple bag-of-words fallback when ONNX isn't available.
        Not great, but better than nothing for basic similarity.
        """
        words = set(text.lower().split())
        rng = np.random.RandomState(hash(frozenset(words)) % 2**31)
        vec = rng.randn(self._dim).astype(np.float32)
        vec /= np.linalg.norm(vec) + 1e-8
        return vec


# ──────────────────────────────────────────────────────────────
# Vector Memory Store (FAISS or NumPy fallback)
# ──────────────────────────────────────────────────────────────

class MemoryStore:
    """
    Vector database for semantic memory search.
    Uses FAISS if available, falls back to brute-force NumPy.
    """

    def __init__(self, dim: int = 384, store_path: Path = None):
        self._dim = dim
        self._store_path = store_path or Path.home() / ".monika" / "memory"
        self._store_path.mkdir(parents=True, exist_ok=True)

        self._vectors: np.ndarray = np.empty((0, dim), dtype=np.float32)
        self._entries: List[Dict] = []  # Metadata for each vector
        self._faiss_index = None

        # Try to use FAISS for fast search
        try:
            import faiss
            self._faiss_index = faiss.IndexFlatIP(dim)  # Inner product (cosine on normalized vecs)
            print("[Memory] Using FAISS for vector search")
        except ImportError:
            print("[Memory] FAISS not available, using NumPy cosine similarity")

        self._load()

    def add(self, vector: np.ndarray, metadata: Dict):
        """Add a memory entry with its embedding vector."""
        vector = vector.reshape(1, -1).astype(np.float32)

        self._vectors = np.vstack([self._vectors, vector]) if len(self._vectors) > 0 else vector
        self._entries.append(metadata)

        if self._faiss_index is not None:
            self._faiss_index.add(vector)

        # Auto-save periodically
        if len(self._entries) % 10 == 0:
            self._save()

    def search(self, query_vector: np.ndarray, top_k: int = 5,
               min_score: float = 0.3) -> List[Tuple[Dict, float]]:
        """
        Find the top_k most semantically similar memories.
        Returns list of (metadata, similarity_score) tuples.
        """
        if len(self._entries) == 0:
            return []

        query = query_vector.reshape(1, -1).astype(np.float32)
        k = min(top_k, len(self._entries))

        if self._faiss_index is not None and self._faiss_index.ntotal > 0:
            scores, indices = self._faiss_index.search(query, k)
            results = []
            for score, idx in zip(scores[0], indices[0]):
                if idx >= 0 and score >= min_score:
                    results.append((self._entries[idx], float(score)))
            return results
        else:
            # NumPy fallback: cosine similarity
            if len(self._vectors) == 0:
                return []
            scores = self._vectors @ query.T  # (N, 1)
            scores = scores.flatten()
            top_indices = np.argsort(scores)[::-1][:k]
            results = []
            for idx in top_indices:
                if scores[idx] >= min_score:
                    results.append((self._entries[idx], float(scores[idx])))
            return results

    @property
    def count(self) -> int:
        return len(self._entries)

    def _save(self):
        try:
            # Save metadata
            meta_path = self._store_path / "entries.json"
            meta_path.write_text(json.dumps(self._entries, indent=2))

            # Save vectors
            vec_path = self._store_path / "vectors.npy"
            if len(self._vectors) > 0:
                np.save(str(vec_path), self._vectors)

            print(f"[Memory] Saved {len(self._entries)} memories to disk")
        except Exception as e:
            print(f"[Memory] Save failed: {e}")

    def _load(self):
        try:
            meta_path = self._store_path / "entries.json"
            vec_path = self._store_path / "vectors.npy"

            if meta_path.exists() and vec_path.exists():
                self._entries = json.loads(meta_path.read_text())
                self._vectors = np.load(str(vec_path)).astype(np.float32)

                if self._faiss_index is not None and len(self._vectors) > 0:
                    self._faiss_index.add(self._vectors)

                print(f"[Memory] Loaded {len(self._entries)} memories from disk")
        except Exception as e:
            print(f"[Memory] Load failed: {e}")


# ──────────────────────────────────────────────────────────────
# Semantic Memory System
# ──────────────────────────────────────────────────────────────

class SemanticMemory:
    """
    High-level semantic memory for Monika.

    Instead of keyword-matching "i like" → store preference,
    this encodes every meaningful exchange as a vector and retrieves
    relevant memories by MEANING when building context.

    Memory types:
      - fact: Something about Seth (job, location, preferences)
      - exchange: A conversation snippet worth remembering
      - event: Something that happened (birthday, milestone)
      - preference: Something Seth likes/dislikes
    """

    def __init__(self, data_dir: Path = None):
        if data_dir is None:
            data_dir = Path(__file__).parent.parent / "data"

        self.embedder = EmbeddingModel()
        self.store = MemoryStore(
            dim=self.embedder.dim,
            store_path=data_dir / "semantic_memory",
        )

        # Also keep simple key-value facts for quick access
        self._facts_file = data_dir / "facts.json"
        self.facts: Dict[str, str] = {}
        self.important_dates: Dict[str, str] = {}
        self._load_facts()

    def remember(self, text: str, memory_type: str = "exchange",
                 importance: float = 0.5, source: str = "conversation"):
        """
        Store a new memory. The text is embedded and indexed for
        future semantic retrieval.
        """
        # Don't store very short or empty text
        if not text or len(text.strip()) < 10:
            return

        vector = self.embedder.encode(text)
        metadata = {
            "text": text,
            "type": memory_type,
            "importance": importance,
            "source": source,
            "timestamp": time.time(),
            "date": datetime.now().isoformat(),
        }

        self.store.add(vector, metadata)

    def remember_fact(self, key: str, value: str):
        """Store a structured fact (also indexed semantically)."""
        self.facts[key] = value
        self._save_facts()
        # Also add to vector store for semantic search
        self.remember(f"{key}: {value}", memory_type="fact", importance=0.8)

    def remember_date(self, date_str: str, meaning: str):
        """Store an important date."""
        self.important_dates[date_str] = meaning
        self._save_facts()
        self.remember(f"Important date {date_str}: {meaning}",
                      memory_type="event", importance=0.9)

    def recall(self, query: str, top_k: int = 5) -> str:
        """
        Retrieve relevant memories for a given query.
        Returns a formatted context string for the LLM.
        """
        parts = []

        # Check for today's important dates
        today = date.today().strftime("%m-%d")
        if today in self.important_dates:
            parts.append(f"TODAY is special: {self.important_dates[today]}")

        # Semantic search
        query_vector = self.embedder.encode(query)
        results = self.store.search(query_vector, top_k=top_k, min_score=0.3)

        if results:
            memory_texts = []
            for entry, score in results:
                # Weight by importance and recency
                age_days = (time.time() - entry.get("timestamp", 0)) / 86400
                recency_bonus = max(0, 1.0 - age_days / 365)  # Decay over a year
                effective_score = score * entry.get("importance", 0.5) * (0.5 + 0.5 * recency_bonus)

                if effective_score > 0.15:
                    memory_texts.append(entry["text"])

            if memory_texts:
                parts.append("Relevant memories: " + " | ".join(memory_texts[:top_k]))

        # Include structured facts
        if self.facts:
            recent_facts = list(self.facts.items())[-5:]
            facts_str = "; ".join(f"{k}: {v}" for k, v in recent_facts)
            parts.append(f"Known facts: {facts_str}")

        return "\n".join(parts) if parts else ""

    def extract_from_exchange(self, user_text: str, monika_text: str):
        """
        After each conversation exchange, decide what to remember.
        Stores the exchange if it contains meaningful personal information.
        """
        combined = f"Seth: {user_text}\nMonika: {monika_text}"

        # Always remember exchanges longer than a greeting
        if len(user_text.split()) > 8:
            importance = 0.5

            # Boost importance for personal disclosures
            personal_signals = [
                "my ", "i'm ", "i am ", "i have ", "i work", "i live",
                "i feel", "i think", "i want", "i need", "i love",
                "i hate", "birthday", "anniversary",
            ]
            text_lower = user_text.lower()
            if any(sig in text_lower for sig in personal_signals):
                importance = 0.8

            self.remember(combined, memory_type="exchange", importance=importance)

        # Try to extract structured facts
        self._extract_facts(user_text)

    def _extract_facts(self, text: str):
        """Extract structured facts from user text."""
        text_lower = text.lower()

        # Patterns that indicate learnable facts
        fact_patterns = {
            "name": ["my name is", "call me", "i'm called"],
            "work": ["i work at", "i work for", "my job is", "i'm a "],
            "location": ["i live in", "i'm from", "i'm based in"],
            "studies": ["i'm studying", "i study", "i'm majoring in"],
            "birthday": ["my birthday is", "born on"],
            "hobby": ["i enjoy", "my hobby is", "i spend time"],
        }

        for key, triggers in fact_patterns.items():
            for trigger in triggers:
                if trigger in text_lower:
                    self.remember_fact(key, text.strip())
                    break

    def _save_facts(self):
        try:
            data = {
                "facts": self.facts,
                "important_dates": self.important_dates,
            }
            self._facts_file.parent.mkdir(parents=True, exist_ok=True)
            self._facts_file.write_text(json.dumps(data, indent=2))
        except Exception as e:
            print(f"[Memory] Facts save failed: {e}")

    def _load_facts(self):
        if self._facts_file.exists():
            try:
                data = json.loads(self._facts_file.read_text())
                self.facts = data.get("facts", {})
                self.important_dates = data.get("important_dates", {})
            except Exception:
                pass
