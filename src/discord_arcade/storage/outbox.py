"""Local durable result queue with one background MongoDB delivery worker."""

import asyncio
from contextlib import suppress
from datetime import datetime
import hashlib
import json
import logging
from pathlib import Path
import sqlite3

from pymongo.errors import PyMongoError
from discord_arcade.storage.database import MatchStore

logger = logging.getLogger(__name__)


class MatchOutbox:
    def __init__(self, store: MatchStore, path: Path, destination: str, *, retry_initial=1.0, retry_max=60.0):
        if retry_initial <= 0 or retry_max < retry_initial:
            raise ValueError("Retry delays must be positive and ordered.")
        self.store = store
        self.path = Path(path)
        self.destination = hashlib.sha256(destination.encode()).hexdigest()
        self.retry_initial = retry_initial
        self.retry_max = retry_max
        self._wake = asyncio.Event()
        self._worker = None
        self._closed = False

    def _connection(self):
        connection = sqlite3.connect(self.path, timeout=5)
        try:
            connection.execute("PRAGMA synchronous=FULL")
        except Exception:
            connection.close()
            raise
        return connection

    def _initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self._connection()
        try:
            with connection:
                connection.execute("CREATE TABLE IF NOT EXISTS destination (id INTEGER PRIMARY KEY CHECK(id=1), fingerprint TEXT NOT NULL)")
                connection.execute("INSERT OR IGNORE INTO destination VALUES (1, ?)", (self.destination,))
                actual = connection.execute("SELECT fingerprint FROM destination WHERE id=1").fetchone()[0]
                if actual != self.destination:
                    raise ValueError("Outbox belongs to a different MongoDB configuration. Use a separate MATCH_OUTBOX_PATH.")
                connection.execute("CREATE TABLE IF NOT EXISTS pending (match_id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        finally:
            connection.close()

    def _enqueue(self, document):
        payload = json.dumps(document, sort_keys=True)
        connection = self._connection()
        try:
            with connection:
                existing = connection.execute("SELECT payload FROM pending WHERE match_id=?", (document['_id'],)).fetchone()
                if existing is not None and existing[0] != payload:
                    raise ValueError("Conflicting result for an existing match ID.")
                connection.execute("INSERT OR IGNORE INTO pending VALUES (?, ?)", (document['_id'], payload))
        finally:
            connection.close()

    def _next(self):
        connection = self._connection()
        try:
            row = connection.execute("SELECT payload FROM pending ORDER BY rowid LIMIT 1").fetchone()
            return json.loads(row[0]) if row else None
        finally:
            connection.close()

    def _remove(self, match_id):
        connection = self._connection()
        try:
            with connection:
                connection.execute("DELETE FROM pending WHERE match_id=?", (match_id,))
        finally:
            connection.close()

    async def connect(self):
        if self._closed:
            raise RuntimeError("The outbox has closed.")
        if self._worker is None:
            await asyncio.to_thread(self._initialize)
            self._worker = asyncio.create_task(self._run(), name="match-outbox")

    async def record_match(self, **result):
        if self._closed or self._worker is None:
            raise RuntimeError("The outbox is not running.")
        document = MatchStore.make_document(**result)
        document['completed_at'] = document['completed_at'].isoformat()
        await asyncio.to_thread(self._enqueue, document)
        self._wake.set()
        return True  # Local durable acceptance; MongoDB delivery is asynchronous.

    async def _run(self):
        delay = self.retry_initial
        connected = False
        while True:
            try:
                if not connected:
                    await self.store.connect()
                    connected = True
                self._wake.clear()
                document = await asyncio.to_thread(self._next)
                if document is None:
                    delay = self.retry_initial
                    await self._wake.wait()
                    continue
                await self.store.record_match(
                    match_id=document['_id'], guild_id=int(document['guild_id']), game=document['game'],
                    player_ids=tuple(int(player) for player in document['player_ids']),
                    winner_id=int(document['winner_id']) if document['winner_id'] is not None else None,
                    completed_at=datetime.fromisoformat(document['completed_at']),
                )
                # False means MongoDB already contains this ID, e.g. a lost acknowledgement.
                await asyncio.to_thread(self._remove, document['_id'])
                delay = self.retry_initial
            except (PyMongoError, OSError, sqlite3.Error, ValueError, KeyError, TypeError):
                logger.exception("Match delivery failed; result retained locally. Retrying in %.1fs", delay)
                # New matches must not bypass the outage backoff.
                await asyncio.sleep(delay)
                delay = min(delay * 2, self.retry_max)

    async def get_player_stats(self, *args, **kwargs):
        return await self.store.get_player_stats(*args, **kwargs)

    async def get_leaderboard(self, *args, **kwargs):
        return await self.store.get_leaderboard(*args, **kwargs)

    async def close(self):
        self._closed = True
        if self._worker is not None:
            self._worker.cancel()
            with suppress(asyncio.CancelledError):
                await self._worker
        await self.store.close()
