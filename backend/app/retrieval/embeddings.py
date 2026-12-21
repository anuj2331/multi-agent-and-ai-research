import hashlib
import math
import re
from typing import Iterable

from app.config import Settings


class LightweightHashEmbeddings:
    """Small, deterministic embeddings for hosted deployments without local ML runtimes."""

    dimensions = 384

    def _embed_text(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        normalized = text.lower()
        words = re.findall(r"[a-z0-9]+", normalized)
        features: list[str] = list(words)
        features.extend(
            f"{words[index]}_{words[index + 1]}"
            for index in range(len(words) - 1)
        )
        if not features:
            return vector

        for feature in features:
            digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest, "little") % self.dimensions
            vector[index] += 1.0

        length = math.sqrt(sum(value * value for value in vector))
        if length:
            vector = [value / length for value in vector]
        return vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_text(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_text(text)

    def __call__(self, input: Iterable[str]) -> list[list[float]]:
        return self.embed_documents(list(input))


def create_embeddings(settings: Settings) -> LightweightHashEmbeddings:
    del settings
    return LightweightHashEmbeddings()
