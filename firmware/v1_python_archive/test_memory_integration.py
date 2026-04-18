#!/usr/bin/env python3
"""
Test script for Claude Flow V3 AgentDB memory integration
"""

import sys
import os
import numpy as np
from pathlib import Path

# Add the current directory to path so we can import our memory module
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from memory_agentdb import AgentDBMemoryStore


def test_memory_integration():
    print("Testing Claude Flow V3 AgentDB Memory Integration")
    print("=" * 50)

    # Create memory store instance
    store = AgentDBMemoryStore(dim=384)

    # Test adding vectors
    print("\n1. Testing vector addition...")
    test_vector1 = np.random.rand(384).astype(np.float32)
    test_vector1 = test_vector1 / np.linalg.norm(test_vector1)  # Normalize

    test_vector2 = np.random.rand(384).astype(np.float32)
    test_vector2 = test_vector2 / np.linalg.norm(test_vector2)  # Normalize

    metadata1 = {
        "text": "This is a test memory about artificial intelligence",
        "type": "fact",
        "importance": 0.8,
        "timestamp": 1234567890,
    }

    metadata2 = {
        "text": "Another test memory about machine learning",
        "type": "exchange",
        "importance": 0.6,
        "timestamp": 1234567891,
    }

    store.add(test_vector1, metadata1)
    store.add(test_vector2, metadata2)

    print(f"Stored {store.count} memories")

    # Test search
    print("\n2. Testing vector search...")
    query_vector = np.random.rand(384).astype(np.float32)
    query_vector = query_vector / np.linalg.norm(query_vector)  # Normalize

    results = store.search(query_vector, top_k=5, min_score=0.1)

    print(f"Found {len(results)} similar memories")
    for i, (metadata, score) in enumerate(results):
        print(f"  {i + 1}. Score: {score:.3f} - {metadata.get('text', 'No text')[:50]}...")

    # Test edge cases
    print("\n3. Testing edge cases...")

    # Empty search
    empty_results = store.search(np.zeros(384), top_k=5, min_score=0.5)
    print(f"Empty vector search returned {len(empty_results)} results")

    # High threshold search
    high_thresh_results = store.search(query_vector, top_k=5, min_score=0.9)
    print(f"High threshold search returned {len(high_thresh_results)} results")

    print("\n4. Testing memory properties...")
    print(f"Memory store count: {store.count}")

    # Test save/load compatibility methods
    store._save()
    store._load()
    print(f"After save/load cycle, count: {store.count}")

    print("\nIntegration test completed successfully!")
    return True


if __name__ == "__main__":
    try:
        test_memory_integration()
        print("\n[SUCCESS] All tests passed!")
    except Exception as e:
        print(f"\n[ERROR] Test failed with error: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)
