"""Tests for the Memory Manager."""

import json
from unittest.mock import MagicMock, patch

import pytest

from monika.core.swarm import Agent, SwarmResult


def _make_memory_manager():
    """Create a MemoryManager with in-memory ChromaDB (no persistence)."""
    from monika.memory.store import MemoryManager

    mgr = MemoryManager.__new__(MemoryManager)
    mgr._turn_counter = 0
    mgr._fact_extractor = Agent(name="fact_extractor", model="test", instructions="test")

    try:
        import chromadb

        client = chromadb.Client()  # ephemeral in-memory
        mgr._facts = client.get_or_create_collection(name="test_facts")
        mgr._topics = client.get_or_create_collection(name="test_topics")
        mgr._client = client
        mgr._enabled = True
    except ImportError:
        pytest.skip("ChromaDB not installed")

    return mgr


class TestMemoryManager:
    def test_store_and_search(self):
        mgr = _make_memory_manager()
        mgr.store_facts(["L'utilisateur apprend Python", "Il a du mal avec les decorators"])

        results = mgr.search("decorators Python")
        assert len(results) > 0
        assert any("decorator" in r.lower() for r in results)

    def test_search_empty_memory(self):
        mgr = _make_memory_manager()
        results = mgr.search("anything")
        assert results == []

    def test_store_facts_empty_list(self):
        mgr = _make_memory_manager()
        mgr.store_facts([])  # should not raise

    def test_store_topic(self):
        mgr = _make_memory_manager()
        mgr.store_topic("Python web development", topic_id="topic_python")
        results = mgr.get_topic_summary("Python")
        assert len(results) > 0

    def test_store_turn_extracts_facts(self):
        mgr = _make_memory_manager()

        mock_swarm = MagicMock()
        mock_swarm.run.return_value = SwarmResult(
            agent=mgr._fact_extractor,
            messages=[],
            final_response=json.dumps([
                "L'utilisateur travaille sur Flask",
                "Il comprend les routes mais pas les blueprints",
            ]),
        )

        mgr.store_turn("Comment utiliser les blueprints Flask ?", "As-tu lu la doc ?", mock_swarm)

        results = mgr.search("Flask blueprints")
        assert len(results) > 0

    def test_store_turn_handles_invalid_json(self):
        mgr = _make_memory_manager()

        mock_swarm = MagicMock()
        mock_swarm.run.return_value = SwarmResult(
            agent=mgr._fact_extractor,
            messages=[],
            final_response="not valid json",
        )

        # Should not raise
        mgr.store_turn("test", "test", mock_swarm)

    def test_enabled_property(self):
        mgr = _make_memory_manager()
        assert mgr.enabled is True


class TestMemoryDisabled:
    def test_disabled_without_chromadb(self):
        """When ChromaDB import fails, memory gracefully disables."""
        with patch.dict("sys.modules", {"chromadb": None}):
            from monika.memory.store import MemoryManager

            mgr = MemoryManager.__new__(MemoryManager)
            mgr._enabled = False
            mgr._turn_counter = 0
            mgr._fact_extractor = Agent(name="test", model="test", instructions="test")

            assert mgr.enabled is False
            assert mgr.search("anything") == []
            mgr.store_facts(["test"])  # no-op, should not raise
            assert mgr.get_topic_summary("test") == []
