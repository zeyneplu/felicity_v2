import pytest
from fastapi.testclient import TestClient

from app.emotions import EMOTIONS
from app.main import create_app
from app.support import SUPPORT, get_support

client = TestClient(create_app())


def test_emotions_are_the_seven_fer_classes_in_order():
    assert EMOTIONS == ("angry", "disgust", "fear", "happy", "sad", "surprise", "neutral")


def test_every_emotion_has_complete_content():
    assert set(SUPPORT) == set(EMOTIONS)
    for emotion, content in SUPPORT.items():
        assert len(content["affirmations"]) >= 3, emotion
        b = content["breathing"]
        assert b["name"] and b["cycles"] >= 1
        assert all(b[k] >= 0 for k in ("inhale", "hold", "exhale", "hold_after"))
        assert b["inhale"] > 0 and b["exhale"] > 0


def test_get_support_is_deterministic_with_seeded_rng():
    import random

    a = get_support("sad", rng=random.Random(1))
    b = get_support("sad", rng=random.Random(1))
    assert a == b
    assert a["affirmation"] in SUPPORT["sad"]["affirmations"]


@pytest.mark.parametrize("emotion", ["angry", "disgust", "fear", "happy", "sad", "surprise", "neutral"])
def test_support_endpoint(emotion):
    res = client.get(f"/api/support/{emotion}")
    assert res.status_code == 200
    body = res.json()
    assert body["emotion"] == emotion
    assert body["affirmation"] in SUPPORT[emotion]["affirmations"]
    assert body["breathing"] == SUPPORT[emotion]["breathing"]
    assert "not a medical device" in body["disclaimer"]


def test_support_endpoint_is_case_insensitive():
    assert client.get("/api/support/HAPPY").json()["emotion"] == "happy"


def test_unknown_emotion_is_404_listing_valid_ones():
    res = client.get("/api/support/bored")
    assert res.status_code == 404
    assert "neutral" in res.json()["detail"]


def test_emotions_endpoint_lists_labels():
    assert client.get("/api/emotions").json() == {"emotions": list(EMOTIONS)}
