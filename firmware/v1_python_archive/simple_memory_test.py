#!/usr/bin/env python3
"""
Simple test for Claude Flow V3 AgentDB memory integration
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from memory_agentdb import AgentDBMemoryStore
import numpy as np


def test_basic_functionality():
    print("Testing basic AgentDB memory functionality...")

    # Create memory store
    store = AgentDBMemoryStore(dim=384)
    print(f"Created store with namespace: {store._namespace}")

    # Test that we can instantiate without error
    assert store is not None
    print("✓ Store creation successful")

    # Test count property
    assert store.count == 0
    print("✓ Initial count is 0")

    # Test save/load methods (should not error)
    store._save()
    store._load()
    print("✓ Save/load methods work")

    print("\nBasic functionality test passed!")


if __name__ == "__main__":
    try:
        test_basic_functionality()
    except Exception as e:
        print(f"Test failed: {e}")
        sys.exit(1)
