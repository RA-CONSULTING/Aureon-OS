# Aureon OS public Hugging Face Space (CPU-first for 24/7 cpu-basic; GPU-ready via Dockerfile.gpu).
# Build from the repository root:
#   docker build -f deploy/huggingface/Dockerfile .
# Space publication uploads this same file as the Space-root Dockerfile.

FROM node:22-bookworm-slim AS frontend-build
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY frontend/ ./
ENV VITE_CONSOLE_FIRST=1
RUN npm run typecheck && npm run lint:shell && npm run build

WORKDIR /build/root
COPY package.json package-lock.json tsconfig.json vite.config.ts index.html ./
RUN npm ci --ignore-scripts --no-audit --no-fund
COPY *.ts ./
COPY src/ ./src/
COPY public/ ./public/
RUN npm run lint && npm run build

FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8 \
    DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      bash nginx redis-server supervisor postgresql postgresql-client git ca-certificates libstdc++6 \
 && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --uid 10001 aureon
WORKDIR /app/aureon-os

# Install Python dependencies before full source COPY so Space code updates cache pip layers.
COPY --chown=aureon:aureon requirements-linux.txt /app/aureon-os/requirements-linux.txt
RUN python -m pip install --no-cache-dir --upgrade pip setuptools wheel \
 && python -m pip install --no-cache-dir \
      --index-url https://download.pytorch.org/whl/cpu \
      torch==2.6.0 \
 && python -m pip install --no-cache-dir \
      -r requirements-linux.txt \
      transformers==4.57.6 \
      safetensors==0.8.0 \
      tokenizers==0.22.2 \
      huggingface_hub==0.36.2 \
      httpx jsonschema waitress

COPY --from=frontend-build /usr/local/bin/node /usr/local/bin/node
COPY --chown=aureon:aureon . /app/aureon-os
COPY --from=frontend-build --chown=aureon:aureon /build/frontend/dist /app/aureon-os/frontend/dist
COPY --from=frontend-build --chown=aureon:aureon /build/root/dist /app/aureon-os/dist
COPY --from=frontend-build --chown=aureon:aureon /build/root/node_modules /app/aureon-os/node_modules
RUN mkdir -p /app/aureon-os/dist/assets \
 && cp -rn /app/aureon-os/frontend/dist/assets/* /app/aureon-os/dist/assets/ \
 && chown -R aureon:aureon /app/aureon-os/dist/assets

RUN test -x /usr/local/bin/python \
 && /usr/local/bin/python -c "import sys; print('python', sys.version.split()[0])" \
 && PYTHONPATH=/app/aureon-os AUREON_SUPPRESS_IMPORT_SIDE_EFFECTS=1 /usr/local/bin/python -c "from aureon.command_centers.aureon_system_hub import SystemRegistry; r = SystemRegistry('/app/aureon-os'); r.scan_workspace(); r.save_registry(); print('registry systems:', len(r.systems))" \
 && /usr/local/bin/node --version \
 && test -f /app/aureon-os/dist/index.html \
 && test -f /app/aureon-os/aureon_system_registry.json \
 && test -f /app/aureon-os/node_modules/tsx/dist/cli.mjs

RUN mkdir -p /app/aureon-os/runtime /app/aureon-os/runtime/home \
      /app/aureon-os/logs /app/aureon-os/unified_logs /app/aureon-os/hnc_daemon_logs \
      /app/aureon-os/ws_cache /app/aureon-os/state \
 && chown -R aureon:aureon /app/aureon-os \
 && chmod +x \
      /app/aureon-os/deploy/huggingface/entrypoint.sh \
      /app/aureon-os/deploy/huggingface/model_service.sh

USER aureon
ENV HOME=/app/aureon-os/runtime/home

EXPOSE 7860
STOPSIGNAL SIGTERM
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=5 \
    CMD python -c "import http.client; c=http.client.HTTPConnection('127.0.0.1', 7860, timeout=4); c.request('GET', '/healthz'); r=c.getresponse(); r.read(); assert r.status == 200" || exit 1

ENTRYPOINT ["/bin/bash", "/app/aureon-os/deploy/huggingface/entrypoint.sh"]
