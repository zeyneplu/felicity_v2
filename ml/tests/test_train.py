import json

import keras
import numpy as np

import train


def test_one_tiny_epoch_on_synthetic_data_saves_a_loadable_model(tmp_path):
    out = tmp_path / "model.keras"
    code = train.main(["--synthetic", "70", "--epochs", "1", "--batch-size", "16", "--out", str(out)])
    assert code == 0
    model = keras.models.load_model(out)
    pred = model.predict(np.zeros((1, 48, 48, 1), dtype=np.float32), verbose=0)
    assert pred.shape == (1, 7)


def test_training_writes_metrics_next_to_the_model(tmp_path):
    out = tmp_path / "model.keras"
    train.main(["--synthetic", "70", "--epochs", "1", "--batch-size", "16", "--out", str(out)])
    metrics = json.loads((tmp_path / "model.metrics.json").read_text())
    assert metrics["data"] == "synthetic"
    assert metrics["epochs"] == 1
    assert 0.0 <= metrics["val_accuracy"] <= 1.0
    assert metrics["labels"] == ["angry", "disgust", "fear", "happy", "sad", "surprise", "neutral"]


def test_learns_synthetic_patterns_well_above_chance(tmp_path):
    # Sanity check that the pipeline can learn at all (chance is ~14%).
    out = tmp_path / "model.keras"
    train.main(["--synthetic", "560", "--epochs", "4", "--batch-size", "32", "--seed", "0", "--out", str(out)])
    metrics = json.loads((tmp_path / "model.metrics.json").read_text())
    assert metrics["val_accuracy"] > 0.5


def test_requires_a_data_source(tmp_path, capsys):
    code = train.main(["--out", str(tmp_path / "m.keras")])
    assert code == 2
    assert "--data" in capsys.readouterr().err


def _fer_csv(path, n_per_split=14):
    from felicity_ml.data import synthetic_dataset

    x, y = synthetic_dataset(n_per_split * 3, seed=1)
    usages = ["Training"] * n_per_split + ["PublicTest"] * n_per_split + ["PrivateTest"] * n_per_split
    rows = ["emotion,pixels,Usage"]
    for img, label, usage in zip(x, y, usages):
        rows.append(f"{label},{' '.join(str(int(v * 255)) for v in img.ravel())},{usage}")
    path.write_text("\n".join(rows) + "\n")
    return path


def test_csv_training_reports_dataset_splits_and_test_accuracy(tmp_path):
    out = tmp_path / "model.keras"
    data = _fer_csv(tmp_path / "fer2013.csv")
    assert train.main(["--data", str(data), "--epochs", "1", "--batch-size", "8", "--out", str(out)]) == 0
    m = json.loads((tmp_path / "model.metrics.json").read_text())
    assert m["data"] == "fer2013.csv"
    assert m["epochs"] == 1
    assert m["val_split"] == "PublicTest" and m["val_samples"] == 14
    assert m["test_split"] == "PrivateTest" and m["test_samples"] == 14
    assert 0.0 <= m["test_accuracy"] <= 1.0
