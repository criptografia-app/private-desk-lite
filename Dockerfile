# syntax=docker/dockerfile:1
# private-desk-lite: Fail-closed policy engine for proposed AI-agent transactions (no keys, no signing).
# Stdlib only, so no pip install step. Base image pinned by digest; Dependabot
# keeps the pin current.
#   docker build --target test .   run the unit tests inside the image
#   docker build -t private-desk-lite .       build the runtime image
FROM python:3.14-slim@sha256:f184ac0582d6fbb935f7398493e0e2dc0a378afb0ee0ce9fe9cf42529e419f76 AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app
WORKDIR /app

FROM base AS test
COPY . /app
RUN python -m unittest discover -s tests -p 'test_*.py' -v

FROM base AS runtime
LABEL org.opencontainers.image.title="private-desk-lite" \
      org.opencontainers.image.description="Fail-closed policy engine for proposed AI-agent transactions (no keys, no signing)" \
      org.opencontainers.image.source="https://github.com/criptografia-app/private-desk-lite" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.vendor="CRIPTOGRAFIA"
COPY private_desk_lite/ /app/private_desk_lite/
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001:10001
WORKDIR /work
ENTRYPOINT ["python", "-m", "private_desk_lite"]
