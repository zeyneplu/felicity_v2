# Felicity v2

[![CI](https://github.com/zeyneplu/felicity_v2/actions/workflows/ci.yml/badge.svg?branch=build)](https://github.com/zeyneplu/felicity_v2/actions/workflows/ci.yml?query=branch%3Abuild)

A mental-health **support** web app: your webcam feed is classified for facial
emotion in real time, and the page answers with a gentle affirmation and an
optional guided breathing exercise. It is the second version of Felicity, a 2024
hackathon wellness app, rebuilt from scratch.

> **Felicity is not a medical tool.** It does not diagnose or treat anything, and
> its emotion guesses can be wrong. If you are in crisis, contact your local
> emergency number or a crisis line.

## Current status — read this first

- **It runs on a stub classifier.** No model has been trained on real faces. Until
  the owner trains one (see [Training a model](#training-a-model)), the "emotion"
  comes from a placeholder that only looks at how bright the frame is. The app
  says "demo mode" on screen whenever the stub is answering.
- **Nothing is deployed.** The app has only been run locally (directly and in
  Docker). There is no public URL, no users and no accuracy figure for real faces.
- The affirmation wording is a first draft that no clinician has reviewed.

## What works

| Part | What it does |
| --- | --- |
| `frontend/` (React + Vite + TypeScript) | Disclaimer always visible; asks for camera consent on every visit; after consent sends one small frame every 0.75 s to your own backend; smooths guesses so they don't flicker; shows "Felicity's guess", an affirmation and a guided breathing exercise; "demo mode" notice while the stub is active. |
| `backend/` (FastAPI) | `POST /api/classify` decodes a frame in memory, converts it to 48x48 grayscale and classifies it; `GET /api/support/{emotion}`, `GET /api/emotions`; `GET /health` reports which classifier is active and why. Serves a trained Keras model from `MODEL_PATH`, falling back to the stub if the model is missing or can't load. |
| `ml/` (TensorFlow/Keras) | CNN definition, FER-2013 CSV loader, synthetic-data generator and `train.py`. Tests train tiny models on synthetic data (shapes, not faces). |
| `Dockerfile` | One image serving the API and the built front end on port 8000. |
| CI (`.github/workflows/ci.yml`) | Backend tests, TensorFlow + `ml/` tests, front-end tests + build, and a Docker build with a smoke test. |

### Privacy

Webcam frames go only to the Felicity server you run yourself. They are processed
in memory and discarded after each request: never written to disk, logged,
stored in the browser or shown back on the page. Tests check this on both sides.
No third-party services are called.

## Run it

**Backend** (Python 3.13):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                         # tests
uvicorn app.main:app --reload  # http://localhost:8000/health
```

**Front end** (Node 22), in a second terminal:

```bash
cd frontend
npm ci
npm test          # Vitest
npm run dev       # http://localhost:5173 (proxies the API on :8000)
npm run build     # type-check + production build into dist/
```

**Docker** (both in one image, local only):

```bash
docker build -t felicity .
docker run --rm --read-only -p 8000:8000 felicity     # http://localhost:8000 (stub, demo mode)
```

Browsers only allow camera access on `localhost` or over HTTPS, so serving this
beyond your own machine would need HTTPS in front of it.

Configuration is read from environment variables; see [.env.example](.env.example).
No API keys or secrets are needed.

## Training a model

The training code is ready; the training run itself is for the owner, because it
needs the FER-2013 dataset (Kaggle account) and ideally a GPU.

```bash
cd ml
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                                    # ~20 s on CPU
python train.py --data data/fer2013.csv --epochs 30 --out models/emotion.keras
```

Then serve it (datasets and models are git-ignored; never commit them):

```bash
cd backend
pip install -r requirements-model.txt             # adds TensorFlow to the backend
MODEL_PATH=../ml/models/emotion.keras uvicorn app.main:app
# or with Docker:
docker build -t felicity:model --build-arg WITH_MODEL=1 .
docker run --rm --read-only --tmpfs /tmp -p 8000:8000 \
  -v "$PWD/ml/models:/models:ro" -e MODEL_PATH=/models/emotion.keras felicity:model
```

`train.py` writes `emotion.metrics.json` next to the model with the validation
and held-out test accuracy it measured. **Step-by-step owner guide (Kaggle +
free Colab GPU): [ml/TRAINING.md](ml/TRAINING.md).**

## How it was built

Built in small, tested steps; [PLAN.md](PLAN.md) lists each step, the decisions
taken and what is still needed from the owner.

The repo includes a Claude Code Stop hook (`.claude/settings.json` →
`.claude/hooks/run-tests.sh`) that runs the test suites at the end of each Claude
Code turn and blocks the turn while any of them fail. It affects only Claude Code
sessions. Run it by hand with `echo '{}' | .claude/hooks/run-tests.sh; echo $?`.

## Credits

The working-method skills in `.claude/skills/` (`test-driven-development`,
`verification-before-completion`, `systematic-debugging`) come from
[obra/superpowers](https://github.com/obra/superpowers), MIT licensed; see
`.claude/skills/SUPERPOWERS-LICENSE`. They guide how Claude Code sessions work on
this repo and are not part of the app.
