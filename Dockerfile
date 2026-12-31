# Container image for the Agency Runtime.
#
# The package has no third party runtime dependencies, so the image carries
# the Python package, the corpus and the static interface, and nothing else.
# It runs the engine, its API and the dashboard, and it starts on any
# container platform without a Python toolchain on the host.

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    AGENCY_HOST=0.0.0.0 \
    AGENCY_PORT=8765 \
    AGENCY_CORPUS_DIR=/app/corpus \
    AGENCY_RUNS_DIR=/app/.agency-runtime/runs

WORKDIR /app

RUN useradd --create-home --uid 10001 agency

COPY pyproject.toml README.md LICENSE NOTICE ./
COPY src ./src
COPY corpus ./corpus

RUN pip install --no-cache-dir . \
    && mkdir -p /app/.agency-runtime/runs \
    && chown -R agency:agency /app

USER agency

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os,sys,urllib.request;port=os.environ.get('AGENCY_PORT') or os.environ.get('PORT') or '8765';sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health',timeout=4).status==200 else 1)"

CMD ["agency", "serve"]
