#!/usr/bin/env python3
"""
Just Monika — Simple continuous operation script for 24/7 AI demonstration.
Sends periodic queries and displays AI responses.
"""

import time
import logging
import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

OLLAMA_URL = "http://ollama:11434/v1"
MODEL = "llama3.1:8b"

QUERIES = [
    "What is the meaning of life?",
    "Explain quantum entanglement in simple terms.",
    "Write a haiku about artificial intelligence.",
    "What are the ethical considerations of AI development?",
    "How does photosynthesis work?",
]


def wait_for_ollama(timeout=600):
    """Wait for Ollama to be ready."""
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get("http://ollama:11434/api/tags", timeout=5)
            if r.status_code == 200:
                models = r.json().get("models", [])
                if any(m["name"] == MODEL for m in models):
                    logger.info("Ollama ready with model '%s'", MODEL)
                    return True
                logger.info("Waiting for model... Available: %s", [m["name"] for m in models])
        except Exception as e:
            logger.info("Waiting for Ollama: %s", e)
        time.sleep(5)
    logger.error("Timeout waiting for Ollama")
    return False


def ask_monika(question):
    """Ask Monika a question and return her response."""
    messages = [
        {
            "role": "system",
            "content": "You are Monika, a thoughtful and caring AI companion. Be warm, philosophical, and engaging. Keep responses thoughtful but not overly long.",
        },
        {"role": "user", "content": question},
    ]

    try:
        response = requests.post(
            f"{OLLAMA_URL}/chat/completions",
            json={"model": MODEL, "messages": messages, "stream": False},
            timeout=120,
        )
        if response.ok:
            return response.json()["choices"][0]["message"]["content"]
        else:
            logger.error("API error: %s", response.text)
            return None
    except Exception as e:
        logger.error("Request failed: %s", e)
        return None


def main():
    if not wait_for_ollama():
        logger.error("Ollama not ready. Exiting.")
        return

    logger.info("=== Monika is now online 24/7 ===")
    logger.info("Sending queries every 30 seconds...")
    logger.info("Press Ctrl+C to stop.")

    query_index = 0
    while True:
        query = QUERIES[query_index]
        logger.info("")
        logger.info(">>> USER: %s", query)

        response = ask_monika(query)
        if response:
            logger.info("")
            logger.info("<<< MONIKA: %s", response)
            logger.info("")
        else:
            logger.warning("No response received")

        query_index = (query_index + 1) % len(QUERIES)
        time.sleep(30)


if __name__ == "__main__":
    main()
