"""Emotion classifier interface and a placeholder implementation.

`StubClassifier` is NOT a model. It exists so the API and UI can be built and
tested before a trained CNN is available. Its output depends only on the
frame's mean brightness and says nothing about the person's emotion.
"""
import logging
import os
from typing import Protocol

import numpy as np

from .emotions import EMOTIONS

logger = logging.getLogger(__name__)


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



class KerasClassifier:
    """Wraps a trained Keras model (from ml/train.py) whose 7 outputs follow EMOTIONS."""

    name = "keras"

    def __init__(self, model):
        self._model = model

    def predict(self, x: np.ndarray) -> dict[str, float]:
        out = self._model(x[np.newaxis, ...], training=False)
        probs = np.asarray(out, dtype=np.float64)[0]
        return {e: float(p) for e, p in zip(EMOTIONS, probs)}


def load_classifier(model_path: str | None) -> tuple[Classifier, str]:
    """Return (classifier, reason). Falls back to the stub, never raises.

    The reason is shown by /health so it is always clear which classifier
    answered and why.
    """
    if not model_path:
        return StubClassifier(), "MODEL_PATH is not set; using the stub classifier."
    if not os.path.isfile(model_path):
        return StubClassifier(), f"Model file not found at MODEL_PATH ({model_path}); using the stub classifier."
    try:
        import keras  # heavy and optional: only needed when a model is configured
    except ImportError:
        return StubClassifier(), (
            "MODEL_PATH is set but TensorFlow/Keras is not installed "
            "(pip install -r requirements-model.txt); using the stub classifier."
        )
    except Exception as exc:  # e.g. TensorFlow needs a writable temp dir at import
        logger.warning("Could not import Keras: %s", exc)
        return StubClassifier(), (
            f"MODEL_PATH is set but TensorFlow/Keras failed to import ({type(exc).__name__}); "
            "using the stub classifier."
        )
    try:
        model = keras.models.load_model(model_path, compile=False)
    except Exception as exc:  # any load failure must not take the API down
        logger.warning("Could not load model from %s: %s", model_path, exc)
        return StubClassifier(), f"Could not load model at MODEL_PATH ({type(exc).__name__}); using the stub classifier."
    if tuple(model.input_shape[1:]) != (48, 48, 1) or model.output_shape[-1] != len(EMOTIONS):
        return StubClassifier(), (
            f"Model at MODEL_PATH has input {model.input_shape} and output {model.output_shape}; "
            f"expected (None, 48, 48, 1) -> {len(EMOTIONS)} classes. Using the stub classifier."
        )
    return KerasClassifier(model), f"Loaded Keras model from {os.path.basename(model_path)}."
