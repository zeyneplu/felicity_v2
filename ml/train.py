"""Train the Felicity emotion CNN.

  python train.py --data path/to/fer2013.csv --epochs 30 --out models/emotion.keras
  python train.py --synthetic 700 --epochs 2 --out models/smoke.keras   # pipeline check only

Writes the model and <name>.metrics.json next to it. Models and data are
git-ignored; never commit them.
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import keras  # noqa: E402
import numpy as np  # noqa: E402

from felicity_ml.data import EMOTIONS, load_fer2013_csv, synthetic_dataset  # noqa: E402
from felicity_ml.model import build_model  # noqa: E402


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = p.add_mutually_exclusive_group()
    src.add_argument("--data", type=Path, help="FER-2013 CSV (emotion,pixels,Usage)")
    src.add_argument("--synthetic", type=int, metavar="N", help="use N synthetic samples (not faces)")
    p.add_argument("--epochs", type=int, default=30)
    p.add_argument("--batch-size", type=int, default=64)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", type=Path, default=Path("models/emotion.keras"))
    return p.parse_args(argv)


def _split(x, y, frac, seed):
    idx = np.random.default_rng(seed).permutation(len(y))
    cut = max(1, int(len(y) * (1 - frac)))
    return (x[idx[:cut]], y[idx[:cut]]), (x[idx[cut:]], y[idx[cut:]])


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.data is None and args.synthetic is None:
        print("error: give a data source: --data fer2013.csv or --synthetic N", file=sys.stderr)
        return 2

    keras.utils.set_random_seed(args.seed)
    if args.data is not None:
        splits = load_fer2013_csv(args.data)
        train, val, test = splits["train"], splits["val"], splits["test"]
        val_split, test_split = "PublicTest", "PrivateTest"
        if len(val[1]) == 0:
            train, val = _split(*train, 0.1, args.seed)
            val_split = "10% of Training (seeded)"
        source = str(args.data.name)
    else:
        train, val = _split(*synthetic_dataset(args.synthetic, seed=args.seed), 0.2, args.seed)
        test = (val[0][:0], val[1][:0])
        val_split, test_split = "20% of synthetic (seeded)", None
        source = "synthetic"

    model = build_model()
    history = model.fit(
        train[0], train[1],
        validation_data=val,
        epochs=args.epochs,
        batch_size=args.batch_size,
        verbose=2,
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    model.save(args.out)
    metrics = {
        "data": source,
        "epochs": args.epochs,
        "train_samples": int(len(train[1])),
        "val_samples": int(len(val[1])),
        "val_split": val_split,
        "val_accuracy": float(history.history["val_accuracy"][-1]),
        "val_loss": float(history.history["val_loss"][-1]),
        "labels": list(EMOTIONS),
    }
    if len(test[1]) > 0:
        # Held-out split, never used for training or model selection.
        test_loss, test_acc = model.evaluate(test[0], test[1], batch_size=args.batch_size, verbose=0)
        metrics.update(test_split=test_split, test_samples=int(len(test[1])),
                       test_accuracy=float(test_acc), test_loss=float(test_loss))
    args.out.with_suffix(".metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    print(json.dumps(metrics))
    return 0


if __name__ == "__main__":
    sys.exit(main())
