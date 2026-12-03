"""Felicity v2 inference API."""
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

DISCLAIMER = (
    "Felicity is a wellness support tool, not a medical device. It does not "
    "diagnose or treat any condition. If you are in crisis, contact local "
    "emergency services or a crisis line."
)


def allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173")
    return [o.strip() for o in raw.split(",") if o.strip()]


def create_app() -> FastAPI:
    app = FastAPI(title="Felicity v2 API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "version": app.version, "disclaimer": DISCLAIMER}

    return app


app = create_app()
