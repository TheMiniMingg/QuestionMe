# Image for the Docker sandbox backend. Build from the repository root:
#   docker build -f src/questionme/sandbox/Dockerfile -t questionme-sandbox .
# The runner starts it with no network, a read-only root, no capabilities and an
# unprivileged user; only /scratch (bind-mounted per run) is writable.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /src
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install . && rm -rf /src

USER 65534:65534
WORKDIR /scratch
ENTRYPOINT []
CMD ["python", "-I", "-B", "-m", "questionme.sandbox.worker"]
