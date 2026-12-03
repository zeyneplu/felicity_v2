"""Felicity v2 inference API."""
import base64
import binascii
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from .classifier import Classifier, load_classifier
from .emotions import EMOTIONS
from .preprocess import InvalidImage, preprocess
from .support import get_support

DISCLAIMER = (
    "Felicity is a wellness support tool, not a medical device. It does not "
    "diagnose or treat any condition. If you are in crisis, contact local "
    "emergency services or a crisis line."
)


MAX_IMAGE_BYTES = 2 * 1024 * 1024  # decoded size limit for one frame


class ClassifyRequest(BaseModel):
    # A data URL ("data:image/jpeg;base64,...") or bare base64 of a PNG/JPEG frame.
    image: str


def decode_image_field(value: str) -> bytes:
    """Base64 (optionally a data URL) -> bytes. Raises HTTPException on bad input."""
    if value.startswith("data:"):
        value = value.split(",", 1)[-1]
    # 4 base64 chars encode 3 bytes; check before decoding to avoid big allocations.
    if len(value) * 3 // 4 > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image too large (max 2 MiB)")
    try:
        return base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(status_code=400, detail="Image is not valid base64")


def allowed_origins() -> list[str]:
    raw = os.environ.get("ALLOWED_ORIGINS", "http://localhost:5173")
    return [o.strip() for o in raw.split(",") if o.strip()]


def create_app(classifier: Classifier | None = None) -> FastAPI:
    if classifier is None:
        classifier, classifier_reason = load_classifier(os.environ.get("MODEL_PATH"))
    else:
        classifier_reason = "Classifier supplied by the caller."
    app = FastAPI(title="Felicity v2 API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "ok",
            "version": app.version,
            "classifier": {"name": classifier.name, "reason": classifier_reason},
            "disclaimer": DISCLAIMER,
        }

    @app.get("/api/emotions")
    def emotions() -> dict:
        return {"emotions": list(EMOTIONS)}

    @app.get("/api/support/{emotion}")
    def support(emotion: str) -> dict:
        emotion = emotion.lower()
        if emotion not in EMOTIONS:
            raise HTTPException(
                status_code=404,
                detail=f"Unknown emotion '{emotion}'. Valid: {', '.join(EMOTIONS)}",
            )
        return {**get_support(emotion), "disclaimer": DISCLAIMER}

    @app.post("/api/classify")
    def classify(req: ClassifyRequest) -> dict:
        # The frame lives only in local variables for the duration of this call:
        # it is never written to disk, logged, or kept after the response.
        raw = decode_image_field(req.image)
        try:
            x = preprocess(raw)
        except InvalidImage as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        del raw
        probs = classifier.predict(x)
        del x
        emotion = max(probs, key=probs.get)
        return {
            "emotion": emotion,
            "confidence": probs[emotion],
            "probabilities": probs,
            "model": classifier.name,
            "support": get_support(emotion),
            "disclaimer": DISCLAIMER,
        }

    # Serve the built front end (the Docker image sets STATIC_DIR). Mounted
    # last so the API routes above always take precedence.
    static_dir = os.environ.get("STATIC_DIR")
    if static_dir and os.path.isdir(static_dir):
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app


app = create_app()
