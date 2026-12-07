FROM node:24-bookworm-slim AS frontend
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY nuxt.config.ts tsconfig.json ./
COPY app ./app
COPY server ./server
COPY public ./public
RUN npm run build

FROM python:3.12-slim-bookworm AS runtime
RUN apt-get update && apt-get install -y --no-install-recommends libstdc++6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=frontend /usr/local/bin/node /usr/local/bin/node
WORKDIR /app
COPY backend/requirements-lock.txt ./backend/requirements-lock.txt
RUN pip install --no-cache-dir -r backend/requirements-lock.txt
COPY backend/app ./backend/app
COPY backend/companion ./backend/companion
COPY reference_data ./reference_data
COPY backend/__init__.py ./backend/__init__.py
COPY --from=frontend /app/.output ./.output
COPY scripts/serve.py ./scripts/serve.py
ENV NODE_ENV=production PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    ALLOW_DATA_COLLECTION=false ALLOW_MODEL_CALLS=false MAX_REVIEWS=2 \
    MONTHLY_CREDIT_BUDGET=0 PREVIEW_SNAPSHOT_ENABLED=true
EXPOSE 10000
CMD ["python", "scripts/serve.py"]
