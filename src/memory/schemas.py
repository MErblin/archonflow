"""
ArchonFlow — Persistent Memory Schemas.

Pydantic models for memory operations: storing, retrieving,
and curating agent memories across sessions.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field
from uuid import uuid4


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _new_id() -> str:
    return str(uuid4())


class MemoryScope(StrEnum):
    """Scope of a memory entry — determines isolation and retrieval."""

    USER = "user"          # Persists across all sessions for a user
    SESSION = "session"    # Scoped to a single conversation session
    AGENT = "agent"        # Scoped to a specific agent's experience


class MemoryEntry(BaseModel):
    """A single memory stored in the persistent memory layer."""

    memory_id: str = Field(default_factory=_new_id)
    content: str = Field(..., description="The memory content / fact")
    scope: MemoryScope = Field(default=MemoryScope.USER)
    user_id: str | None = Field(default=None, description="User this memory belongs to")
    agent_id: str | None = Field(default=None, description="Agent that created this memory")
    session_id: str | None = Field(default=None, description="Session context")
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata tags")
    relevance_score: float | None = Field(default=None, description="Similarity score from retrieval")
    created_at: datetime = Field(default_factory=_utcnow)


class MemorySearchQuery(BaseModel):
    """Query parameters for searching the memory store."""

    query: str = Field(..., description="Natural language search query")
    user_id: str | None = Field(default=None, description="Filter by user")
    agent_id: str | None = Field(default=None, description="Filter by agent")
    session_id: str | None = Field(default=None, description="Filter by session")
    scope: MemoryScope | None = Field(default=None, description="Filter by memory scope")
    top_k: int = Field(default=10, ge=1, le=100, description="Number of results to return")


class MemoryAddRequest(BaseModel):
    """Request to add a new memory to the store."""

    content: str = Field(..., description="Memory content to store")
    user_id: str | None = Field(default=None)
    agent_id: str | None = Field(default=None)
    session_id: str | None = Field(default=None)
    scope: MemoryScope = Field(default=MemoryScope.USER)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemorySearchResult(BaseModel):
    """Results from a memory search operation."""

    memories: list[MemoryEntry] = Field(default_factory=list)
    total_found: int = Field(default=0)
    query: str = Field(default="")
