FROM python:3.15-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

ARG INSTALL_DEV=false

COPY pyproject.toml README.md ./
COPY app ./app
COPY migrations ./migrations
COPY tests ./tests
COPY alembic.ini ./

RUN if [ "$INSTALL_DEV" = "true" ]; then \
        apt-get update \
        && apt-get install --no-install-recommends -y libatomic1 \
        && rm -rf /var/lib/apt/lists/*; \
    fi \
    && python -m pip install --no-cache-dir --upgrade pip \
    && if [ "$INSTALL_DEV" = "true" ]; then \
        python -m pip install --no-cache-dir ".[dev]"; \
    else \
        python -m pip install --no-cache-dir .; \
    fi

EXPOSE 8000
