"""Embedding adapter interfaces and lightweight implementations."""

from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


class EmbeddingAdapter(Protocol):
    """Configurable embedding provider interface."""

    model_name: str
    dimensions: int

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text into a dense vector."""

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed multiple texts."""


_TOKEN_RE = re.compile(r"[a-z0-9áéíóúüñ]+", re.IGNORECASE)


def _tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.casefold())


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    if norm == 0.0:
        return vector
    return [v / norm for v in vector]


@dataclass
class HashingEmbedder:
    """Lightweight deterministic local embedder (no external ML dependencies).

    Uses feature hashing over tokens and character n-grams. Suitable as a
    configurable baseline and for reproducible local benchmarks/tests.
    """

    model_name: str = "hashing-ngrams-v1"
    dimensions: int = 256
    ngram_min: int = 3
    ngram_max: int = 5

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text into a dense normalized vector."""
        vector = [0.0] * self.dimensions
        tokens = _tokenize(text)
        if not tokens:
            return vector

        for token in tokens:
            self._add_feature(vector, f"tok:{token}", 1.0)
            padded = f" {token} "
            max_n = min(self.ngram_max, len(padded))
            for n in range(self.ngram_min, max_n + 1):
                for i in range(len(padded) - n + 1):
                    self._add_feature(vector, f"ng:{padded[i : i + n]}", 0.5)
        return _normalize(vector)

    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]:
        """Embed multiple texts."""
        return [self.embed_text(text) for text in texts]

    def _add_feature(self, vector: list[float], feature: str, weight: float) -> None:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "little", signed=False)
        idx = value % self.dimensions
        sign = 1.0 if ((value >> 1) & 1) == 0 else -1.0
        vector[idx] += sign * weight
