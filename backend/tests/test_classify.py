import os

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.classifier import StubClassifier
from app.emotions import EMOTIONS
from app.main import create_app
from tests.conftest import data_url

client = TestClient(create_app())


def _frame(value: float) -> np.ndarray:
    return np.full((48, 48, 1), value, dtype=np.float32)


def test_stub_returns_a_probability_for_every_emotion():
    probs = StubClassifier().predict(_frame(0.5))
    assert list(probs) == list(EMOTIONS)
    assert sum(probs.values()) == pytest.approx(1.0)
    assert all(p >= 0 for p in probs.values())


def test_stub_is_deterministic():
    c = StubClassifier()
    assert c.predict(_frame(0.3)) == c.predict(_frame(0.3))


def test_stub_top_emotion_follows_brightness_buckets():
    # Documented stub rule: mean brightness split into 7 equal buckets -> EMOTIONS index.
    c = StubClassifier()
    assert max(c.predict(_frame(0.0)).items(), key=lambda kv: kv[1])[0] == "angry"
    assert max(c.predict(_frame(0.5)).items(), key=lambda kv: kv[1])[0] == "happy"
    assert max(c.predict(_frame(1.0)).items(), key=lambda kv: kv[1])[0] == "neutral"


def test_classify_endpoint_returns_emotion_support_and_model_name(solid_png):
    res = client.post("/api/classify", json={"image": data_url(solid_png(64, 64, (128, 128, 128)))})
    assert res.status_code == 200
    body = res.json()
    assert body["emotion"] == "happy"  # mid-grey -> bucket 3 under the stub rule
    assert body["model"] == "stub"
    assert set(body["probabilities"]) == set(EMOTIONS)
    assert body["support"]["affirmation"]
    assert body["support"]["breathing"]["name"]
    assert "not a medical device" in body["disclaimer"]


def test_classify_accepts_bare_base64_without_data_url_prefix(solid_png):
    url = data_url(solid_png())
    res = client.post("/api/classify", json={"image": url.split(",", 1)[1]})
    assert res.status_code == 200


@pytest.mark.parametrize("payload", [{"image": "%%%not-base64%%%"}, {"image": data_url(b"hello")}])
def test_classify_rejects_undecodable_images_with_400(payload):
    res = client.post("/api/classify", json=payload)
    assert res.status_code == 400


def test_classify_rejects_oversized_frames_with_413():
    big = "A" * (3 * 1024 * 1024)  # > 2 MiB once decoded
    res = client.post("/api/classify", json={"image": big})
    assert res.status_code == 413


def test_classify_writes_nothing_to_disk(solid_png, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client.post("/api/classify", json={"image": data_url(solid_png())})
    assert os.listdir(tmp_path) == []
