# Felicity v2

Second version of Felicity, a 2024 hackathon wellness app. The goal of v2 is a
mental-health **support** web app whose core feature is a real-time facial emotion
classifier (a TensorFlow/Keras CNN) driving a React UI that answers with a gentle
affirmation or breathing exercise.

**Felicity is not a medical tool.** It does not diagnose or treat anything. If you
are in crisis, contact local emergency services or a crisis line.

## Status: early work in progress

This is being built in small steps; see [PLAN.md](PLAN.md). What exists right now:

- A FastAPI backend skeleton with a single `GET /health` endpoint, and tests for it.

Not built yet: the emotion classifier, the training script, the React front end,
and the Dockerfile. Nothing is deployed and no model has been trained.

## Run the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest                         # run tests
uvicorn app.main:app --reload  # http://localhost:8000/health
```

Configuration is read from environment variables; see [.env.example](.env.example).
