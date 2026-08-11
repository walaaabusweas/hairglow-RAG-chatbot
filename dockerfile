FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1

# Build tools are needed by packages that do not provide a prebuilt wheel.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir poetry

# This layer is reused until the dependency files change.
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-ansi

COPY . .

CMD ["python", "main.py"]
