# Felicity v2 — build plan

A mental-health *support* web app (not a medical tool). Core feature: a real-time
facial emotion classifier (TensorFlow/Keras CNN) feeding a React UI that responds
with a gentle affirmation or breathing exercise.

One step per turn. Each step is a runnable, tested increment, committed and pushed
to the `build` branch.

## Steps

- [x] 1. Backend skeleton: FastAPI app with `GET /health`, pytest, `.gitignore`, `.env.example`, honest README.
- [x] 2. Emotion labels + support content (affirmations and breathing exercises per emotion) with `GET /api/support/{emotion}`.
- [x] 2a. Test gate (added at the coordinator's request): Claude Code Stop hook in `.claude/settings.json` running `.claude/hooks/run-tests.sh`, which blocks a turn from ending while backend tests fail.
- [x] 2b. Working-method skills: three skills from obra/superpowers (`test-driven-development`, `verification-before-completion`, `systematic-debugging`) added under `.claude/skills/` by the coordinating session; credited in the README.
- [x] 3. Image preprocessing (decode, grayscale, 48x48) and a classifier interface with a deterministic stub; `POST /api/classify` processes the frame in memory and discards it.
- [x] 4. Keras CNN definition, synthetic sample generator and training script (`ml/train.py`); test that trains one tiny epoch on synthetic data.
- [x] 5. Keras-backed classifier loaded from `MODEL_PATH`, falling back to the stub when no model file exists; API reports which one is active.
- [x] 6. React (Vite) front end scaffold: "not a medical tool" disclaimer, camera consent screen, backend health check; Vitest tests.
- [x] 7. Webcam capture loop -> `/api/classify` -> live feedback UI (affirmation card, breathing animation), with smoothing so feedback does not flicker.
- [x] 8. Dockerfile (multi-stage: build front end, serve it and the API from one image) and run instructions; build verified if Docker is available in the container.
- [x] 9. GitHub Actions CI (backend + front end tests) and a final README pass.
- [x] 10. Attempt real dataset download (FER-2013); if blocked, record exact owner instructions for download + training run.

## Decisions

- **Shape**: kept the suggested shape — Python inference API (`backend/`), React + Vite front end (`frontend/`), training code (`ml/`), one Dockerfile.
- **API framework**: FastAPI + uvicorn (typed, built-in test client, small).
- **Python**: 3.13 (what the build container has). TensorFlow is kept out of the base API requirements until step 4 so the API and its tests stay light; it goes in a separate `requirements-ml.txt`.
- **Privacy**: frames are sent only to the user's own backend, handled in memory, never written to disk or logged, and dropped after inference. No third-party calls.
- **No AI-text API for affirmations (for now)**: affirmations come from a curated local list, so no API key is needed and nothing about the user leaves the machine. Can be revisited.
- **Support content** (step 2): three hand-written affirmations and one breathing pattern per emotion, in `backend/app/support.py`. The wording is a first draft written by the build agent, not reviewed by a clinician — owner should review it. The API picks an affirmation at random per request.
- **Test gate** (step 2a): the hook exits 2 on failing tests, exits 0 at once when `stop_hook_active` is true (no loop), caps pytest at 100s, and *skips* (exit 0, with a note) when the backend test dependencies are not installed, so a fresh clone is not blocked. It only covers the backend suite so far; the front end suite must be added to it in step 6.
- **Superpowers skills** (step 2b): pushed to `build` by the coordinating session (commit 6ba2a25), not by this build session, whose request to attach obra/superpowers was denied. The build session read the files before adopting them and found only working-method text, but could not compare them with upstream. They are working method only: the owner's rules (one step per turn, `build` only, no pull request, no stopping to ask) win over anything in them.
- **Frame transport** (step 3): `POST /api/classify` takes JSON `{"image": "<data URL or base64>"}` (what a canvas `toDataURL()` gives), max 2 MiB decoded. Chosen over multipart to avoid an extra dependency. Bad base64/undecodable image -> 400, too large -> 413.
- **Preprocessing** (step 3): decode with Pillow, grayscale (PIL luma), centre square crop, bilinear resize to 48x48, scale to [0, 1]. No face detection yet: the whole centre crop is classified, so the user must be centred and close to the camera. Face detection/cropping is a candidate for a later step.
- **Stub classifier** (step 3): placeholder until a trained model exists; its "emotion" is just the frame's mean brightness in 7 buckets. Every response carries `"model": "stub"` so the UI can say so.
- **ML layout** (step 4): `ml/` has its own venv and `requirements-ml.txt` (`tensorflow-cpu`, ~1.6 GB installed) so the API stays light. Tested with TensorFlow 2.22 / Keras 3.15 on Python 3.13.
- **CNN** (step 4): 3 conv blocks (32/64/128 filters, 2 conv + BatchNorm each, max-pool, dropout 0.25), dense 256 + dropout 0.5, softmax over 7 classes; under 3M parameters for CPU real-time use. Adam 1e-3, sparse categorical cross-entropy. Saved as `.keras` plus `<name>.metrics.json`.
- **BatchNorm momentum 0.9, not the Keras default 0.99** (step 4): with 0.99, short runs left the moving statistics unconverged and the saved model predicted one class ("neutral") for every input in inference mode — found by the synthetic-learning test (val accuracy stuck at 0.15 while train accuracy was 1.0). With 0.9 the same test reaches val accuracy 1.0 on seeds 0-2.
- **Synthetic data** (step 4): 48x48 noise with a bright horizontal band whose position encodes the class. It checks the pipeline can learn; it is not faces and its accuracy says nothing about emotion recognition.
- **Test gate covers `ml/`** (step 4): the Stop hook now also runs the ML suite (~20 s) when `ml/.venv` exists, and skips it with a note when not.
- **Model loading** (step 5): `MODEL_PATH` is read once at startup. Any problem (unset, file missing, TensorFlow not installed, unreadable file, wrong input/output shape) falls back to the stub instead of crashing, and `/health` returns `classifier: {name, reason}` so it is never hidden which classifier answered. TensorFlow is an optional backend install (`requirements-model.txt`); the 5 tests that need it are skipped without it (verified: 37 passed, 4 skipped in a TF-free venv — the 5th, the no-Keras fallback, runs everywhere).
- **Front end stack** (step 6): React 19 + Vite 8 + TypeScript 5.9 (not 7.0, which is a new major), Vitest 5 + Testing Library + jsdom. `npm run build` type-checks first.
- **API access from the browser** (step 6): same-origin paths (`/health`, `/api/...`); the Vite dev server proxies them to the backend, so no CORS setup is needed in development. `VITE_API_URL` overrides the base.
- **Consent** (step 6): the camera is never requested before the user presses "Allow camera" (tested, and the tests were shown to catch a premature request). Consent is not persisted; every visit asks again. The screen says frames go only to the user's own server, are processed in memory and discarded.
- **Demo-mode notice** (step 6): when `/health` reports the stub classifier, the UI shows a persistent "Demo mode … not a trained model" note — the step 5 recommendation, partly delivered here.
- **Test gate covers `frontend/`** (step 6) when `frontend/node_modules` exists.
- **Capture loop** (step 7): one frame every 750 ms, downscaled to max 320 px wide JPEG (~4-6 KB as base64), sent only when the previous request has finished (no queueing). Camera is video-only. Stop, unmount or leaving the page stops every track and the loop.
- **Smoothing** (step 7): exponential moving average of probabilities (alpha 0.4); the shown emotion switches only after a new emotion has led the smoothed scores for 3 frames in a row (~2.25 s). The affirmation only changes when the shown emotion changes, and a breathing exercise in progress is never interrupted by a new guess.
- **Browser privacy** (step 7): frames exist only as a local string between capture and the request; they are not put in React state, rendered, stored (local/session storage) or logged. Tests check console, storage and DOM, and were shown to catch each kind of leak.
- **Wording** (step 7): the UI says "Felicity's guess: <emotion>" rather than stating how the user feels, and shows a demo-mode note on every stub result (in addition to the header note).
- **Docker image** (step 8): multi-stage — `node:22-slim` builds the front end, `python:3.13-slim` runs uvicorn and serves the built site from `STATIC_DIR` (mounted after the API routes so they always win). Runs as a non-root user with a HEALTHCHECK on `/health`. Default image has no TensorFlow (stub only, 351 MB); `--build-arg WITH_MODEL=1` adds it (2.27 GB). Models are mounted at run time, never baked in; `.dockerignore` excludes `ml/`, data, models, venvs, `.env`, `.git`, `.claude`.
- **Proxy CA as a BuildKit secret** (step 8): optional `--secret id=extra_ca,...` for builds behind a TLS-intercepting proxy (needed in the build sandbox; also common on corporate networks). Used only during npm/pip installs; verified absent from the image (trust store identical to the base image, no `/run/secrets`, nothing in layer history).
- **Import failures fall back to the stub** (step 8): found while testing the image read-only — TensorFlow raises `FileNotFoundError` at import when there is no writable temp dir, which crashed the API at startup because step 5 only caught `ImportError`. Now any import-time exception falls back to the stub with the reason in `/health`. Read-only runs of the TensorFlow image need `--tmpfs /tmp`.
- **CI** (step 9): GitHub Actions, `permissions: contents: read`, no secrets. Four jobs: backend (light, Keras tests skipped), model (TensorFlow: backend with no skips + `ml/` tests), frontend (Vitest + type-check + build), docker (build, run read-only, smoke-test `/health` and `/`; nothing pushed). Actions pinned to major versions (checkout v5, setup-python v6, setup-node v5). Linted with actionlint 1.7.12; each job's commands replayed locally from a clean clone.
- **README** (step 9): rewritten to lead with the two facts a reader most needs — stub classifier until the owner trains a model, and nothing deployed.
- **Dataset**: target FER-2013 (7 classes, 48x48 grayscale). Never committed.
- **Dataset download** (step 10): attempted from the build environment; blocked — the network policy refuses `kaggle.com` (proxy CONNECT 403), and the competition data needs a Kaggle account that has accepted the rules. Unofficial mirrors were deliberately not used. Owner steps are in `ml/TRAINING.md` (free Colab GPU).
- **Training script hardening** (step 10): the CSV loader accepts Kaggle's `icml_face_data.csv` header (`emotion, Usage, pixels`, with spaces) as well as `fer2013.csv`; metrics now name the validation split and score the held-out PrivateTest split (`test_accuracy`, `test_samples`), so any reported accuracy carries its dataset, split and epoch count. The documented commands were dry-run here on a fake Kaggle-format CSV of synthetic patterns (plumbing only; its numbers mean nothing).

## Needs from owner

- Review the affirmation wording in `backend/app/support.py` (ideally with someone qualified); it is unreviewed draft copy.
- **Train the model**: follow `ml/TRAINING.md` — accept the FER-2013 competition rules on Kaggle, create an API token, run the four Colab cells on a free GPU, download `emotion.keras`, serve it with `MODEL_PATH`. Until then the app runs on the stub classifier and says so.
  Alternative for a cloud Claude session: a personal environment `felicity_v2` that allows `www.kaggle.com` and `storage.googleapis.com` now exists; a session started on it could download the data once a Kaggle key is added there (the owner declined adding a key to this session, which stays blocked).
- (later) Deployment target and any hosting account — nothing is deployed.
