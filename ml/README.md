# ml/ — training the emotion CNN

Separate from the API so its heavy dependencies (TensorFlow) stay out of the
API image until a model is used.

```bash
cd ml
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                                    # tests train tiny models on synthetic data (~20 s on CPU)

# Pipeline smoke check (synthetic shapes, NOT faces; accuracy here means nothing):
python train.py --synthetic 700 --epochs 2 --out models/smoke.keras

# Real training, once you have FER-2013 as a CSV (emotion,pixels,Usage):
python train.py --data data/fer2013.csv --epochs 30 --out models/emotion.keras
```

Each run writes the model and `<name>.metrics.json` (validation accuracy/loss,
sample counts, label order). `models/` and `data/` are git-ignored.

No model has been trained on real data yet. To train one on FER-2013 with a free
GPU, follow [TRAINING.md](TRAINING.md).
