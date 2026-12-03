# Training the emotion model on FER-2013 (owner steps)

The build environment could not download FER-2013: its network policy blocks
`kaggle.com`, and the data needs a Kaggle account that has accepted the
competition rules. So no model has been trained on real faces yet. These are the
steps to do it on a free GPU notebook (Google Colab). They take roughly 30–60
minutes including setup; the training itself should be minutes on a GPU, but that
is an estimate — it has not been run.

Nothing here should be committed: the dataset and the `.keras` file are
git-ignored on purpose.

## 1. Kaggle access (once)

1. Sign in at kaggle.com and open the competition
   **Challenges in Representation Learning: Facial Expression Recognition
   Challenge**
   (`kaggle.com/c/challenges-in-representation-learning-facial-expression-recognition-challenge`).
   Open its **Data** tab and accept the rules; without this the download returns
   403.
2. Kaggle → *Settings* → *API* → **Create New Token**. This downloads
   `kaggle.json` with your username and key. Treat the key like a password.
3. In Colab, open the key icon (**Secrets**) and add two secrets,
   `KAGGLE_USERNAME` and `KAGGLE_KEY`, from that file. Don't paste the key into
   a notebook cell.

Read the competition's rules and data terms before using a model trained on it
in a public demo; FER-2013 was released for research.

## 2. Colab notebook cells

*Runtime → Change runtime type → GPU (e.g. T4).* Then run these cells in order.

```python
# Cell 1: get the code and check the GPU + Keras 3
!git clone -b build https://github.com/zeyneplu/felicity_v2.git
%cd felicity_v2/ml
import tensorflow as tf, keras
print("TF", tf.__version__, "| Keras", keras.__version__, "| GPU:", tf.config.list_physical_devices("GPU"))
# Need Keras >= 3 and at least one GPU listed. Do NOT `pip install -r requirements-ml.txt`
# here: it installs tensorflow-cpu, which would replace Colab's GPU build.
```

```python
# Cell 2: download FER-2013 with your Kaggle secrets
import os
from google.colab import userdata
os.environ["KAGGLE_USERNAME"] = userdata.get("KAGGLE_USERNAME")
os.environ["KAGGLE_KEY"] = userdata.get("KAGGLE_KEY")
!pip install -q kaggle
!kaggle competitions download -c challenges-in-representation-learning-facial-expression-recognition-challenge -p data
!cd data && unzip -o -q '*.zip' && (ls fer2013.tar.gz >/dev/null 2>&1 && tar -xzf fer2013.tar.gz || true) && find . -name '*.csv'
```

Use the CSV that has an `emotion`, `Usage` and `pixels` column — normally
`data/fer2013/fer2013.csv`, or `data/icml_face_data.csv` (the loader accepts both
header styles). `train.csv` alone also works but has no official
validation/test split.

```python
# Cell 3: train (≈35.9k images; Training / PublicTest / PrivateTest splits)
!python train.py --data data/fer2013/fer2013.csv --epochs 30 --batch-size 64 --out models/emotion.keras
!cat models/emotion.metrics.json
```

```python
# Cell 4: download the model (~18 MB) and its metrics
from google.colab import files
files.download("models/emotion.keras")
files.download("models/emotion.metrics.json")
```

## 3. Serve it locally

Put both files in `ml/models/` in your local checkout, then either:

```bash
cd backend
pip install -r requirements-model.txt
MODEL_PATH=../ml/models/emotion.keras uvicorn app.main:app
```

or with Docker:

```bash
docker build -t felicity:model --build-arg WITH_MODEL=1 .
docker run --rm --read-only --tmpfs /tmp -p 8000:8000 \
  -v "$PWD/ml/models:/models:ro" -e MODEL_PATH=/models/emotion.keras felicity:model
```

`http://localhost:8000/health` should report `"name": "keras"`, and the "demo
mode" notice in the app disappears. If it still says `stub`, its `reason` says
why; a common cause is a Keras version mismatch between Colab and your machine —
install the same Keras version locally (Cell 1 prints it).

## 4. Reporting results honestly

`emotion.metrics.json` records the dataset file, epochs, sample counts, the
validation split (`PublicTest`) and the held-out test split (`PrivateTest`,
never used for training or model selection). Quote accuracy with that context,
e.g. *"NN.N% on FER-2013 PrivateTest (3,589 images), 30 epochs"*, using the
`test_accuracy` and `test_samples` from the file. For orientation only, published
CNNs typically report roughly 65–73% on this test set and human agreement on
FER-2013 is around 65% (literature figures, not measured here).

FER-2013 is small, low-resolution, mostly frontal and has noisy labels, so expect
the live webcam to be less accurate than the test number. Keep the in-app
disclaimer.

## Without Colab

The same commands work on any machine with Python 3.10+ and TensorFlow 2.20+
(tested here with 2.22 / Keras 3.15): `pip install -r requirements-ml.txt` (CPU)
or install the GPU `tensorflow` package instead, download the competition data with the Kaggle CLI,
and run Cell 3's `train.py` line. On CPU expect tens of minutes per epoch (an
estimate).
