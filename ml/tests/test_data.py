import numpy as np
import pytest

from felicity_ml.data import load_fer2013_csv, synthetic_dataset


def test_synthetic_dataset_shapes_and_ranges():
    x, y = synthetic_dataset(21, seed=0)
    assert x.shape == (21, 48, 48, 1) and x.dtype == np.float32
    assert 0.0 <= x.min() and x.max() <= 1.0
    assert y.shape == (21,) and y.dtype == np.int64
    assert set(y.tolist()) == set(range(7))  # 21 samples cover all 7 classes


def test_synthetic_dataset_is_reproducible_by_seed():
    a = synthetic_dataset(10, seed=3)
    b = synthetic_dataset(10, seed=3)
    c = synthetic_dataset(10, seed=4)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert not np.array_equal(a[0], c[0])


def test_synthetic_classes_differ_on_average():
    # Each class has its own pattern, so a model has something to learn.
    x, y = synthetic_dataset(140, seed=0)
    means = [x[y == k].mean(axis=0) for k in range(7)]
    for i in range(7):
        for j in range(i + 1, 7):
            assert np.abs(means[i] - means[j]).mean() > 0.05


def _write_csv(path, rows):
    lines = ["emotion,pixels,Usage"]
    for label, value, usage in rows:
        lines.append(f"{label},{' '.join([str(value)] * 48 * 48)},{usage}")
    path.write_text("\n".join(lines) + "\n")


def test_load_fer2013_csv_splits_by_usage_and_scales(tmp_path):
    csv = tmp_path / "fer.csv"
    _write_csv(csv, [(3, 255, "Training"), (4, 0, "Training"), (6, 51, "PublicTest"), (0, 102, "PrivateTest")])
    splits = load_fer2013_csv(csv)
    x, y = splits["train"]
    assert x.shape == (2, 48, 48, 1) and x.dtype == np.float32
    assert y.tolist() == [3, 4]
    assert x[0].min() == pytest.approx(1.0) and x[1].max() == 0.0
    xv, yv = splits["val"]
    assert yv.tolist() == [6] and xv[0, 0, 0, 0] == pytest.approx(0.2)
    assert splits["test"][1].tolist() == [0]


def test_load_fer2013_csv_rejects_wrong_pixel_count(tmp_path):
    csv = tmp_path / "bad.csv"
    csv.write_text("emotion,pixels,Usage\n3,1 2 3,Training\n")
    with pytest.raises(ValueError, match="2304"):
        load_fer2013_csv(csv)


def test_load_fer2013_csv_accepts_the_kaggle_icml_header_with_spaces(tmp_path):
    # The competition's icml_face_data.csv uses "emotion, Usage, pixels".
    csv = tmp_path / "icml_face_data.csv"
    px = " ".join(["10"] * 48 * 48)
    csv.write_text(f"emotion, Usage, pixels\n2, Training, {px}\n5, PrivateTest, {px}\n")
    splits = load_fer2013_csv(csv)
    assert splits["train"][1].tolist() == [2]
    assert splits["test"][1].tolist() == [5]
