#!/usr/bin/env python3
"""
Just Monika Service Wrapper for Windows
Runs the AI companion as a background service for 24/7 operation
"""

import time
import logging
import sys
import os
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from monika.core.pipeline import MonikaPipeline


def setup_logging():
    """Setup logging to file and console"""
    log_dir = project_root / "logs"
    log_dir.mkdir(exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.FileHandler(log_dir / "service.log"), logging.StreamHandler(sys.stdout)],
    )


def main():
    setup_logging()
    logger = logging.getLogger("JustMonikaService")

    logger.info("Starting Just Monika 24/7 AI Companion Service")

    try:
        # Initialize the Monika pipeline
        pipeline = MonikaPipeline(
            ollama_url="http://host.docker.internal:11434/v1",  # Will work when using Docker
            model="llama3.1:8b",
            aux_model="phi3:mini",
        )

        logger.info("Monika pipeline initialized successfully")

        # List of demonstration queries
        queries = [
            "What is the meaning of life?",
            "Explain quantum entanglement in simple terms.",
            "Write a haiku about artificial intelligence.",
            "What are the ethical considerations of AI development?",
            "How does photosynthesis work?",
            "What is the difference between syntax and semantics in programming?",
            "Explain the concept of emotional intelligence.",
            "What are the primary colors of light vs pigment?",
            "How do vaccines work to prevent disease?",
            "What is the Fibonacci sequence and where does it appear in nature?",
        ]

        query_index = 0
        logger.info("Starting continuous query loop...")

        while True:
            try:
                query = queries[query_index]
                logger.info(f"Processing query {query_index + 1}/{len(queries)}: {query}")

                # Process the query
                response = pipeline.respond(query)

                logger.info(f"Monika's response: {response.text}")
                logger.info(
                    f"Metrics - Effort: {response.effort_score}/10 | Emotion: {response.emotion}"
                )

                # Move to next query (circular)
                query_index = (query_index + 1) % len(queries)

                # Wait 2 minutes between queries for demonstration
                logger.info("Waiting 2 minutes before next query...")
                time.sleep(120)

            except Exception as e:
                logger.error(f"Error in service loop: {e}", exc_info=True)
                logger.info("Waiting 30 seconds before retrying...")
                time.sleep(30)

    except KeyboardInterrupt:
        logger.info("Service stopped by user")
    except Exception as e:
        logger.critical(f"Fatal error in service: {e}", exc_info=True)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
