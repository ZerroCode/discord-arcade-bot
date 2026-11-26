FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    LOG_LEVEL=INFO \
    LOG_FILE="" \
    MATCH_OUTBOX_PATH=/var/lib/discord-arcade/pending_matches.sqlite3

WORKDIR /app

# Retain the repository layout for the editable install and external word lists.
COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/
COPY data/ ./data/
RUN python -m pip install -e . \
    && groupadd --gid 10001 arcade \
    && useradd --uid 10001 --gid arcade --no-create-home arcade \
    && mkdir -p /var/lib/discord-arcade \
    && chown arcade:arcade /var/lib/discord-arcade

USER 10001:10001
STOPSIGNAL SIGTERM
CMD ["python", "-m", "discord_arcade"]
