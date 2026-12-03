"""Emotion classifier interface and a placeholder implementation.

`StubClassifier` is NOT a model. It exists so the API and UI can be built and
tested before a trained CNN is available. Its output depends only on the
frame's mean brightness and says nothing about the person's emotion.
"""
from typing import Protocol

import numpy as np

from .emotions import EMOTIONS


class Classifier(Protocol):
    name: str

    def predict(self, x: np.ndarray) -> dict[str, float]:
        """x: (48, 48, 1) float32 in [0, 1]. Returns {emotion: probability}."""
        ...


class StubClassifier:
    name = "stub"

    def predict(self, x: np.ndarray) -> dict[str, float]:
        n = len(EMOTIONS)
        # Mean brightness split into n equal buckets picks the "top" emotion.
        top = min(int(float(x.mean()) * n), n - 1)
        rest = 0.4 / (n - 1)
        return {e: (0.6 if i == top else rest) for i, e in enumerate(EMOTIONS)}
