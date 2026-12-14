"""Ports (small interfaces) that decouple core business logic from external adapters."""

from typing import Protocol

from app.domain import Completion


class ChatModel(Protocol):
    """Text generation adapter interface."""

    name: str

    def complete(self, system: str, user: str) -> Completion: ...


class Embedder(Protocol):
    """Text embedding adapter interface."""

    name: str
    min_similarity: float

    def embed(self, texts: list[str], kind: str) -> list[list[float]]: ...
