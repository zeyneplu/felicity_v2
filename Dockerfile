# Felicity v2: one image serving the API and the built front end on port 8000.
#
#   docker build -t felicity .                          # stub classifier, no TensorFlow (~small)
#   docker build -t felicity --build-arg WITH_MODEL=1 . # adds TensorFlow to serve a trained model
#   docker run --rm -p 8000:8000 felicity               # then open http://localhost:8000
#
# Behind a proxy that re-signs TLS (corporate networks), pass its CA as a build
# secret; it is used only during dependency installs and never stored in a layer:
#   docker build --secret id=extra_ca,src=/path/to/proxy-ca.crt -t felicity .
#
# A trained model is never baked into the image; mount it at run time:
#   docker run --rm -p 8000:8000 -v "$PWD/ml/models:/models:ro" \
#     -e MODEL_PATH=/models/emotion.keras felicity
#
# Hardened run (the app writes nothing; TensorFlow needs a writable /tmp at import):
#   docker run --rm --read-only --tmpfs /tmp -p 8000:8000 felicity

# --- Stage 1: build the React front end -------------------------------------
FROM node:22-slim AS frontend
WORKDIR /src
COPY frontend/package.json frontend/package-lock.json ./
RUN --mount=type=secret,id=extra_ca,required=false \
    if [ -f /run/secrets/extra_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/extra_ca; fi; \
    npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- Stage 2: Python API serving the API and the static site ----------------
FROM python:3.13-slim AS runtime
ARG WITH_MODEL=0
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    STATIC_DIR=/app/static \
    ALLOWED_ORIGINS=http://localhost:8000
WORKDIR /app

COPY backend/requirements.txt backend/requirements-model.txt ./
RUN --mount=type=secret,id=extra_ca,required=false \
    if [ -f /run/secrets/extra_ca ]; then export PIP_CERT=/run/secrets/extra_ca; fi; \
    pip install -r requirements.txt \
 && if [ "$WITH_MODEL" = "1" ]; then pip install -r requirements-model.txt; fi

COPY backend/app ./app
COPY --from=frontend /src/dist ./static

# Run as an unprivileged user; the app never writes to disk.
RUN useradd --system --uid 10001 felicity
USER felicity

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
