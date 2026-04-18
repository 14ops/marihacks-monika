"""Extended tests for Memory Manager — error handling, aux_model, edge cases."""

import json
from unittest.mock import MagicMock, patch

import pytest

from monika.core.swarm import Agent, SwarmResult


def _make_memory_manager(aux_model="test-model"):
    """Create a MemoryManager with in-memory ChromaDB."""
    from monika.memory.store import MemoryManager

    mgr = MemoryManager.__new__(MemoryManager)
    mgr._turn_counter = 0
    mgr._fact_extractor = Agent(name="fact_extractor", model=aux_model, instructions="test")

    try:
        import chromadb
        client = chromadb.Client()
        mgr._facts = client.get_or_create_collection(name="test_facts_ext")
        mgr._topics = client.get_or_create_collection(name="test_topics_ext")
        mgr._client = client
        mgr._enabled = True
    except ImportError:
        pytest.skip("ChromaDB not installed")

    return mgr


class TestMemoryAuxModel:
    def test_fact_extractor_uses_aux_model(self):
        mgr = _make_memory_manager(aux_model="custom:7b")
        assert mgr._fact_extractor.model == "custom:7b"

    def test_default_aux_model(self):
        mgr = _make_memory_manager()
        assert mgr._fact_extractor.model == "test-model"


class TestStoreTurnErrorHandling:
    def test_store_turn_llm_exception(self):
        """LLM call failure during fact extraction is handled gracefully."""
        mgr = _make_memory_manager()
        mock_swarm = MagicMock()
        mock_swarm.run.side_effect = ConnectionError("Ollama down")

        # Should not raise
        mgr.store_turn("test", "test", mock_swarm)
        # No facts stored
        results = mgr.search("test")
        assert results == []

    def test_store_turn_non_list_json(self):
        """Fact extractor returning a dict instead of list is handled."""
        mgr = _make_memory_manager()
        mock_swarm = MagicMock()
        mock_swarm.run.return_value = SwarmResult(
            agent=mgr._fact_extractor, messages=[],
            final_response=json.dumps({"fact": "not a list"}),
        )

        mgr.store_turn("test", "test", mock_swarm)
        results = mgr.search("test")
        assert results == []

    def test_store_turn_empty_facts(self):
        """Empty facts list doesn't store anything."""
        mgr = _make_memory_manager()
        mock_swarm = MagicMock()
        mock_swarm.run.return_value = SwarmResult(
            agent=mgr._fact_extractor, messages=[],
            final_response="[]",
        )

        mgr.store_turn("test", "test", mock_swarm)
        results = mgr.search("test")
        assert results == []

    def test_store_turn_filters_non_strings(self):
        """Non-string items in facts list are filtered out."""
        mgr = _make_memory_manager()
        mock_swarm = MagicMock()
        mock_swarm.run.return_value = SwarmResult(
            agent=mgr._fact_extractor, messages=[],
            final_response=json.dumps(["valid fact", 42, None, "", "  ", "another fact"]),
        )

        mgr.store_turn("test", "test", mock_swarm)
        results = mgr.search("valid fact")
        assert len(results) > 0


class TestMemoryDisabledOperations:
    def test_all_methods_noop_when_disabled(self):
        from monika.memory.store import MemoryManager

        mgr = MemoryManager.__new__(MemoryManager)
        mgr._enabled = False
        mgr._turn_counter = 0
        mgr._fact_extractor = Agent(name="test", model="test", instructions="test")

        assert mgr.search("test") == []
        mgr.store_facts(["fact"])  # no-op
        assert mgr.get_topic_summary("test") == []
        mgr.store_topic("topic")  # no-op
        mgr.store_turn("user", "assistant", MagicMock())  # no-op


class TestMemoryMultipleFacts:
    def test_store_multiple_turns(self):
        """Multiple turns accumulate facts."""
        mgr = _make_memory_manager()
        mgr.store_facts(["User likes Python"])
        mgr.store_facts(["User works on Flask"])
        mgr.store_facts(["User struggles with async"])

        results = mgr.search("Python programming", n_results=5)
        assert len(results) >= 1

    def test_topic_upsert(self):
        """Storing same topic_id updates rather than duplicates."""
        mgr = _make_memory_manager()
        mgr.store_topic("Python basics", topic_id="topic_python")
        mgr.store_topic("Python advanced - decorators and metaclasses", topic_id="topic_python")

        results = mgr.get_topic_summary("Python")
        # Should have the updated version
        assert any("advanced" in r.lower() or "decorator" in r.lower() for r in results)
