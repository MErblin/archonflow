"""
ArchonFlow — Test Configuration.

Shared fixtures for all tests, including settings override,
memory store mock, and async test setup.
"""

from __future__ import annotations

import pytest

from src.core.config import Settings


@pytest.fixture
def test_settings() -> Settings:
    """Create test settings with safe defaults."""
    return Settings(
        app_env="development",
        debug=True,
        log_level="DEBUG",
        llm_provider="openai",
        llm_model="gpt-4o",
        database_url="sqlite+aiosqlite:///./test_archonflow.db",
        redis_url="redis://localhost:6379/1",  # Use a separate Redis DB for tests
    )


@pytest.fixture
def sample_query() -> str:
    """A sample user query for testing workflows."""
    return "Research the latest trends in multi-agent AI systems and create a summary report"
