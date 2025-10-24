FROM python:3.11-slim AS builder

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1
RUN pip install uv

WORKDIR /app

COPY pyproject.toml .
RUN uv sync --locked --system-type=embed



FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

WORKDIR /app

COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin/uv /usr/local/bin/uv

COPY ./app /app/app
COPY ./alembic.ini /app/
COPY ./migrations /app/migrations
COPY ./entrypoint.sh /app/

RUN chmod +x /app/entrypoint.sh
