import importlib.util
from pathlib import Path

from felicity_ml.data import EMOTIONS


def test_label_order_matches_the_backend():
    # The model's output index i must mean the same emotion the API reports.
    path = Path(__file__).resolve().parents[2] / "backend" / "app" / "emotions.py"
    spec = importlib.util.spec_from_file_location("backend_emotions", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert tuple(EMOTIONS) == tuple(mod.EMOTIONS)
