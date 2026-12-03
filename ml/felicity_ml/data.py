"""Training data: the FER-2013 CSV loader and a synthetic stand-in.

The synthetic set is NOT faces. It exists so the training pipeline can be run
and tested without downloading FER-2013. Accuracy on it means nothing about
emotion recognition.
"""
import csv
from pathlib import Path

import numpy as np

# FER-2013 class-index order; must match backend/app/emotions.py.
EMOTIONS = ("angry", "disgust", "fear", "happy", "sad", "surprise", "neutral")
SIZE = 48
_USAGE_TO_SPLIT = {"Training": "train", "PublicTest": "val", "PrivateTest": "test"}


def synthetic_dataset(n: int, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """n noisy 48x48 images; class k is a bright horizontal band at row-block k."""
    rng = np.random.default_rng(seed)
    y = np.arange(n, dtype=np.int64) % len(EMOTIONS)
    rng.shuffle(y)
    x = rng.uniform(0.0, 0.35, size=(n, SIZE, SIZE, 1)).astype(np.float32)
    band = SIZE // len(EMOTIONS)  # 6 rows per class
    for i, k in enumerate(y):
        x[i, k * band : (k + 1) * band, :, 0] += 0.6
    np.clip(x, 0.0, 1.0, out=x)
    return x, y


def load_fer2013_csv(path: str | Path) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    """Read fer2013.csv (columns: emotion, pixels, Usage) into train/val/test splits.

    Pixels are 2304 space-separated 0-255 values; returned scaled to [0, 1] with
    shape (n, 48, 48, 1).
    """
    xs: dict[str, list[np.ndarray]] = {s: [] for s in _USAGE_TO_SPLIT.values()}
    ys: dict[str, list[int]] = {s: [] for s in _USAGE_TO_SPLIT.values()}
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        # Kaggle's icml_face_data.csv header is "emotion, Usage, pixels" (with spaces).
        reader.fieldnames = [name.strip() for name in reader.fieldnames or []]
        for lineno, raw in enumerate(reader, start=2):
            row = {k: (v.strip() if isinstance(v, str) else v) for k, v in raw.items()}
            pixels = np.array(row["pixels"].split(), dtype=np.float32)
            if pixels.size != SIZE * SIZE:
                raise ValueError(f"line {lineno}: expected 2304 pixels, got {pixels.size}")
            split = _USAGE_TO_SPLIT.get(row.get("Usage", "Training"), "train")
            xs[split].append(pixels.reshape(SIZE, SIZE, 1) / 255.0)
            ys[split].append(int(row["emotion"]))
    return {
        s: (
            np.stack(xs[s]).astype(np.float32) if xs[s] else np.zeros((0, SIZE, SIZE, 1), np.float32),
            np.array(ys[s], dtype=np.int64),
        )
        for s in xs
    }
