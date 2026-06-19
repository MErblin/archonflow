"""
ArchonFlow — Mem0 Persistent Memory Store.

Provides a unified interface for storing and retrieving agent memories
using Mem0. Supports both the Mem0 cloud API and local mode (backed by
a local vector store like Qdrant or ChromaDB).

Key Features:
- Three memory scopes: user, session, agent
- Semantic search across memories
- Memory curation (Oversight can approve/reject memories)
- Thread-safe async wrapper
"""

from __future__ import annotations

import asyncio
import logging
from functools import partial
from typing import Any

from src.core.config import Settings, get_settings
from src.memory.schemas import (
    MemoryAddRequest,
    MemoryEntry,
    MemoryScope,
    MemorySearchQuery,
    MemorySearchResult,
)

logger = logging.getLogger("archonflow.memory")


class MemoryStore:
    """
    Persistent memory layer backed by Mem0.

    Wraps Mem0's synchronous client in async methods so it can be
    used seamlessly in FastAPI and async agent loops.

    Usage:
        store = MemoryStore()
        await store.initialize()
        await store.add("User prefers Python 3.13", user_id="user-123")
        results = await store.search("coding preferences", user_id="user-123")
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._client: Any = None
        self._initialized = False

    async def initialize(self) -> None:
        """
        Initialize the Mem0 client.

        Uses the cloud API if MEM0_API_KEY is set, otherwise falls back
        to local mode using the configured vector store.
        """
        if self._initialized:
            return

        loop = asyncio.get_event_loop()

        if self._settings.mem0_api_key:
            # Cloud mode — use Mem0 hosted API
            self._client = await loop.run_in_executor(
                None,
                partial(self._init_cloud_client),
            )
            logger.info("Mem0 initialized in CLOUD mode")
        else:
            # Local mode — use local vector store
            self._client = await loop.run_in_executor(
                None,
                partial(self._init_local_client),
            )
            logger.info("Mem0 initialized in LOCAL mode (vector_store=%s)", self._settings.vector_store_provider)

        self._initialized = True

    def _init_cloud_client(self) -> Any:
        """Initialize Mem0 cloud client."""
        from mem0 import MemoryClient

        return MemoryClient(
            api_key=self._settings.mem0_api_key.get_secret_value()  # type: ignore[union-attr]
        )

    def _init_local_client(self) -> Any:
        """Initialize Mem0 local client with configured vector store."""
        from mem0 import Memory

        config: dict[str, Any] = {
            "version": "v1.1",
        }

        # Configure vector store backend
        if self._settings.vector_store_provider.value == "qdrant":
            config["vector_store"] = {
                "provider": "qdrant",
                "config": {
                    "url": self._settings.qdrant_url,
                    "api_key": (
                        self._settings.qdrant_api_key.get_secret_value()
                        if self._settings.qdrant_api_key
                        else None
                    ),
                    "collection_name": "archonflow_memories",
                },
            }
        else:
            config["vector_store"] = {
                "provider": "chroma",
                "config": {
                    "collection_name": "archonflow_memories",
                },
            }

        return Memory.from_config(config)

    async def add(
        self,
        content: str,
        *,
        user_id: str | None = None,
        agent_id: str | None = None,
        session_id: str | None = None,
        scope: MemoryScope = MemoryScope.USER,
        metadata: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Add a memory to the persistent store.

        Args:
            content: The memory content / fact to store.
            user_id: User identifier for user-scoped memories.
            agent_id: Agent identifier for agent-scoped memories.
            session_id: Session identifier for session-scoped memories.
            scope: Memory scope (user, session, or agent).
            metadata: Additional metadata tags.

        Returns:
            List of stored memory records from Mem0.
        """
        self._ensure_initialized()

        # Build Mem0 kwargs based on scope
        kwargs = self._build_scope_kwargs(user_id, agent_id, session_id, scope)
        if metadata:
            kwargs["metadata"] = {**metadata, "scope": scope.value}
        else:
            kwargs["metadata"] = {"scope": scope.value}

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            partial(self._client.add, content, **kwargs),
        )

        logger.info(
            "Memory added — scope=%s user=%s agent=%s",
            scope.value,
            user_id,
            agent_id,
        )
        return result  # type: ignore[no-any-return]

    async def add_from_request(self, request: MemoryAddRequest) -> list[dict[str, Any]]:
        """Add a memory from a structured request object."""
        return await self.add(
            content=request.content,
            user_id=request.user_id,
            agent_id=request.agent_id,
            session_id=request.session_id,
            scope=request.scope,
            metadata=request.metadata,
        )

    async def search(
        self,
        query: str,
        *,
        user_id: str | None = None,
        agent_id: str | None = None,
        session_id: str | None = None,
        scope: MemoryScope | None = None,
        top_k: int = 10,
    ) -> MemorySearchResult:
        """
        Search for relevant memories using semantic similarity.

        Args:
            query: Natural language search query.
            user_id: Filter by user.
            agent_id: Filter by agent.
            session_id: Filter by session.
            scope: Filter by memory scope.
            top_k: Number of results to return.

        Returns:
            MemorySearchResult with matching memories.
        """
        self._ensure_initialized()

        kwargs = self._build_scope_kwargs(user_id, agent_id, session_id, scope)
        kwargs["limit"] = top_k

        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            partial(self._client.search, query, **kwargs),
        )

        # Parse results into MemoryEntry objects
        memories = []
        raw_results = results if isinstance(results, list) else results.get("results", [])
        for item in raw_results:
            memories.append(
                MemoryEntry(
                    memory_id=item.get("id", ""),
                    content=item.get("memory", item.get("text", "")),
                    scope=scope or MemoryScope.USER,
                    user_id=user_id,
                    agent_id=agent_id,
                    session_id=session_id,
                    relevance_score=item.get("score"),
                    metadata=item.get("metadata", {}),
                )
            )

        logger.debug("Memory search — query='%s' results=%d", query[:50], len(memories))
        return MemorySearchResult(
            memories=memories,
            total_found=len(memories),
            query=query,
        )

    async def search_from_query(self, query: MemorySearchQuery) -> MemorySearchResult:
        """Search memories from a structured query object."""
        return await self.search(
            query=query.query,
            user_id=query.user_id,
            agent_id=query.agent_id,
            session_id=query.session_id,
            scope=query.scope,
            top_k=query.top_k,
        )

    async def get_all(
        self,
        *,
        user_id: str | None = None,
        agent_id: str | None = None,
        session_id: str | None = None,
    ) -> list[MemoryEntry]:
        """
        Retrieve all memories for a given scope.

        Useful for the oversight memory curation dashboard.
        """
        self._ensure_initialized()

        kwargs: dict[str, Any] = {}
        if user_id:
            kwargs["user_id"] = user_id
        if agent_id:
            kwargs["agent_id"] = agent_id

        loop = asyncio.get_event_loop()
        results = await loop.run_in_executor(
            None,
            partial(self._client.get_all, **kwargs),
        )

        raw_results = results if isinstance(results, list) else results.get("results", [])
        return [
            MemoryEntry(
                memory_id=item.get("id", ""),
                content=item.get("memory", item.get("text", "")),
                user_id=user_id,
                agent_id=agent_id,
                metadata=item.get("metadata", {}),
            )
            for item in raw_results
        ]

    async def delete(self, memory_id: str) -> None:
        """
        Delete a specific memory by ID.

        Used by the oversight memory curation flow when a human
        rejects a stored memory.
        """
        self._ensure_initialized()

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(
            None,
            partial(self._client.delete, memory_id),
        )
        logger.info("Memory deleted — id=%s", memory_id)

    def _build_scope_kwargs(
        self,
        user_id: str | None,
        agent_id: str | None,
        session_id: str | None,
        scope: MemoryScope | None,
    ) -> dict[str, Any]:
        """Build Mem0 API kwargs from scope parameters."""
        kwargs: dict[str, Any] = {}
        if user_id:
            kwargs["user_id"] = user_id
        if agent_id:
            kwargs["agent_id"] = agent_id
        if session_id:
            kwargs["run_id"] = session_id
        return kwargs

    def _ensure_initialized(self) -> None:
        """Raise if the store hasn't been initialized."""
        if not self._initialized:
            msg = "MemoryStore not initialized. Call `await store.initialize()` first."
            raise RuntimeError(msg)


# Singleton instance
_memory_store: MemoryStore | None = None


async def get_memory_store() -> MemoryStore:
    """
    Get or create the global MemoryStore singleton.

    FastAPI dependency injection:
        store = Depends(get_memory_store)
    """
    global _memory_store  # noqa: PLW0603
    if _memory_store is None:
        _memory_store = MemoryStore()
        await _memory_store.initialize()
    return _memory_store
