# Felicity v2

Second version of Felicity, a 2024 hackathon wellness app. The goal of v2 is a
mental-health **support** web app whose core feature is a real-time facial emotion
classifier (a TensorFlow/Keras CNN) driving a React UI that answers with a gentle
affirmation or breathing exercise.

**Felicity is not a medical tool.** It does not diagnose or treat anything. If you
are in crisis, contact local emergency services or a crisis line.

## Status: early work in progress

This is being built in small steps; see [PLAN.md](PLAN.md). What exists right now:

- A FastAPI backend with tests:
  - `GET /health` — also reports which classifier is active (`stub` or `keras`)
    and why
  - `GET /api/emotions` — the seven emotion labels (FER-2013 classes)
  - `GET /api/support/{emotion}` — a short affirmation and a breathing exercise
    (timings in seconds) for that emotion. The content is a hand-written local
    list, not AI-generated, and has not been reviewed by a clinician.
  - `POST /api/classify` — takes one webcam frame as JSON
    `{"image": "data:image/jpeg;base64,..."}` (max 2 MiB), converts it to a
    48x48 grayscale array in memory, classifies it, and returns the emotion,
    per-class probabilities, the support content and `"model"`. The frame is
    never written to disk or logged.

- `ml/`: a Keras CNN definition, a FER-2013 CSV loader, a synthetic-data
  generator and `ml/train.py`, with tests that train tiny models on synthetic
  data. See [ml/README.md](ml/README.md).
- The API can serve a model trained by `ml/train.py`: set `MODEL_PATH` and
  install `backend/requirements-model.txt` (TensorFlow). If the model is missing
  or invalid it falls back to the stub and `/health` says why.

**No model has been trained on real faces yet.** Without one, `/api/classify` uses a stub
(`"model": "stub"`) whose answer depends only on how bright the frame is. It does
not detect emotions.

- A React (Vite) front end with tests. It shows the not-a-medical-tool
  disclaimer and asks for camera consent on every visit. After consent it sends
  one small frame every 0.75 s to your own backend, smooths the guesses so they
  don't flicker, and shows "Felicity's guess", an affirmation and an optional
  guided breathing exercise. While the backend uses the stub it says "demo mode"
  on screen. Frames are never stored, logged or shown back in the browser.

- A Dockerfile that builds one image serving the API and the front end
  (built and run locally; see below).

Not built yet: a model trained on real faces, and CI. Nothing is deployed and no
model has been trained on real data.

## Run the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                         # run tests
uvicorn app.main:app --reload  # http://localhost:8000/health
```

### Test gate for Claude Code sessions

The repo carries a Claude Code Stop hook (`.claude/settings.json` ->
`.claude/hooks/run-tests.sh`) that runs the backend tests (plus the `ml/` and `frontend/` tests when their dependencies are installed) when a Claude Code turn
ends and blocks the turn from ending if they fail. It only affects Claude Code
sessions, and it skips itself if the test dependencies are not installed. You can
run it by hand: `echo '{}' | .claude/hooks/run-tests.sh; echo $?`.

## Run the front end

```bash
cd frontend
npm ci
npm test          # Vitest
npm run dev       # http://localhost:5173 (proxies the API on :8000)
npm run build     # type-check + production build into dist/
```

## Run with Docker

One image serves the API and the built front end on port 8000. This has been
built and run locally only; **it is not deployed anywhere.**

```bash
docker build -t felicity .
docker run --rm --read-only -p 8000:8000 felicity     # open http://localhost:8000 (stub "demo mode")

# To serve a trained model (adds TensorFlow; models are mounted, never baked in):
docker build -t felicity:model --build-arg WITH_MODEL=1 .
docker run --rm --read-only --tmpfs /tmp -p 8000:8000 \
  -v "$PWD/ml/models:/models:ro" -e MODEL_PATH=/models/emotion.keras felicity:model
```

Browsers only allow camera access on `localhost` or HTTPS, so serving this
beyond your own machine would need HTTPS in front of it.

Configuration is read from environment variables; see [.env.example](.env.example).

## Credits

The working-method skills in `.claude/skills/` (`test-driven-development`,
`verification-before-completion`, `systematic-debugging`) come from
[obra/superpowers](https://github.com/obra/superpowers), MIT licensed; see
`.claude/skills/SUPERPOWERS-LICENSE`. They guide how Claude Code sessions work on
this repo and are not part of the app.
