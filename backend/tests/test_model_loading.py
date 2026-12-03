"""Loading a trained Keras model from MODEL_PATH, with stub fallback.

Tests that need TensorFlow are skipped when it is not installed (the API's
light install); the build environment installs requirements-model.txt so they run.
"""
import os

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.classifier import StubClassifier, load_classifier
from app.main import create_app
from tests.conftest import data_url

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")


def _save_tiny_model(path, num_classes=7, favour=3):
    """A real Keras model whose output always favours class `favour`."""
    keras = pytest.importorskip("keras")
    inputs = keras.Input(shape=(48, 48, 1))
    x = keras.layers.Flatten()(inputs)
    dense = keras.layers.Dense(num_classes, activation="softmax")
    outputs = dense(x)
    model = keras.Model(inputs, outputs)
    bias = np.zeros(num_classes, dtype=np.float32)
    bias[favour] = 5.0
    dense.set_weights([np.zeros((48 * 48, num_classes), dtype=np.float32), bias])
    model.save(path)
    return path


def test_no_model_path_uses_stub_and_says_why():
    clf, reason = load_classifier(None)
    assert isinstance(clf, StubClassifier)
    assert "MODEL_PATH" in reason


def test_missing_model_file_uses_stub_and_says_why(tmp_path):
    clf, reason = load_classifier(str(tmp_path / "nope.keras"))
    assert isinstance(clf, StubClassifier)
    assert "not found" in reason


def test_corrupt_model_file_uses_stub_and_says_why(tmp_path):
    pytest.importorskip("keras")
    bad = tmp_path / "bad.keras"
    bad.write_bytes(b"this is not a keras file")
    clf, reason = load_classifier(str(bad))
    assert isinstance(clf, StubClassifier)
    assert "could not load" in reason.lower()


def test_model_with_wrong_number_of_classes_is_rejected(tmp_path):
    path = _save_tiny_model(tmp_path / "five.keras", num_classes=5, favour=0)
    clf, reason = load_classifier(str(path))
    assert isinstance(clf, StubClassifier)
    assert "7" in reason


def test_valid_model_is_loaded_and_maps_outputs_to_emotion_labels(tmp_path):
    path = _save_tiny_model(tmp_path / "ok.keras", favour=3)
    clf, reason = load_classifier(str(path))
    assert clf.name == "keras"
    probs = clf.predict(np.zeros((48, 48, 1), dtype=np.float32))
    assert max(probs, key=probs.get) == "happy"  # index 3
    assert sum(probs.values()) == pytest.approx(1.0, abs=1e-5)
    assert all(isinstance(v, float) for v in probs.values())


def test_api_uses_model_from_env_and_reports_it(tmp_path, monkeypatch, solid_png):
    path = _save_tiny_model(tmp_path / "ok.keras", favour=4)
    monkeypatch.setenv("MODEL_PATH", str(path))
    client = TestClient(create_app())
    health = client.get("/health").json()
    assert health["classifier"]["name"] == "keras"
    res = client.post("/api/classify", json={"image": data_url(solid_png())}).json()
    assert res["model"] == "keras"
    assert res["emotion"] == "sad"  # index 4


def test_api_reports_stub_and_reason_without_model(monkeypatch):
    monkeypatch.delenv("MODEL_PATH", raising=False)
    health = TestClient(create_app()).get("/health").json()
    assert health["classifier"]["name"] == "stub"
    assert "MODEL_PATH" in health["classifier"]["reason"]


def test_model_path_set_without_keras_installed_uses_stub(tmp_path, monkeypatch):
    import sys

    model = tmp_path / "m.keras"
    model.write_bytes(b"placeholder")
    monkeypatch.setitem(sys.modules, "keras", None)  # makes `import keras` raise ImportError
    clf, reason = load_classifier(str(model))
    assert isinstance(clf, StubClassifier)
    assert "not installed" in reason


def test_keras_failing_at_import_time_uses_stub_instead_of_crashing(tmp_path, monkeypatch):
    # Seen in the Docker image: on a read-only filesystem TensorFlow's import
    # raises FileNotFoundError (no usable temp dir), not ImportError.
    import builtins
    import sys

    model = tmp_path / "m.keras"
    model.write_bytes(b"placeholder")
    monkeypatch.delitem(sys.modules, "keras", raising=False)
    real_import = builtins.__import__

    def fake_import(name, *args, **kwargs):
        if name == "keras":
            raise FileNotFoundError("No usable temporary directory found")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", fake_import)
    clf, reason = load_classifier(str(model))
    assert isinstance(clf, StubClassifier)
    assert "FileNotFoundError" in reason
