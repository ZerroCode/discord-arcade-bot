import asyncio
from datetime import datetime, timezone
import os
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from pymongo.errors import AutoReconnect
from discord_arcade.storage.database import MatchStore
from discord_arcade.storage.outbox import MatchOutbox
from tests.helpers import game_view, prepare_finish


def result():
    return dict(match_id=uuid4().hex, guild_id=123, game='tictactoe', player_ids=(1, 2),
                winner_id=1, completed_at=datetime.now(timezone.utc))


async def eventually(predicate):
    async def wait():
        while not predicate():
            await asyncio.sleep(.01)
    await asyncio.wait_for(wait(), 3)


class OutboxTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'queue.sqlite3'
        self.store = SimpleNamespace(connect=AsyncMock(), record_match=AsyncMock(return_value=True), close=AsyncMock())
        # Outage tests intentionally log exceptions; keep test output readable.
        patcher = patch('discord_arcade.storage.outbox.logger')
        self.logger = patcher.start()
        self.addCleanup(patcher.stop)

    async def start(self, store=None, destination='test', **kwargs):
        box = MatchOutbox(store or self.store, self.path, destination, retry_initial=.01, retry_max=.04, **kwargs)
        self.addAsyncCleanup(box.close)
        await box.connect()
        return box

    async def test_outage_restart_and_original_timestamp(self):
        self.store.connect.side_effect = AutoReconnect('offline')
        box = await self.start()
        match = result()
        await box.record_match(**match)
        await eventually(lambda: self.store.connect.await_count >= 2)
        await box.close()
        self.assertIsNotNone(box._next())
        self.store.connect.side_effect = None
        recovered = await self.start()
        await eventually(lambda: recovered._next() is None)
        self.store.record_match.assert_awaited_once_with(**match)

    async def test_lost_acknowledgement_replays_same_id(self):
        self.store.record_match.side_effect = [AutoReconnect('response lost'), False]
        box = await self.start()
        match = result()
        await box.record_match(**match)
        await eventually(lambda: box._next() is None)
        self.assertEqual(self.store.record_match.await_count, 2)
        for call in self.store.record_match.call_args_list:
            self.assertEqual(call.kwargs, match)

    async def test_delete_failure_replays_after_restart(self):
        box = await self.start()
        match = result()
        with patch.object(box, '_remove', side_effect=sqlite3.OperationalError('disk error')):
            await box.record_match(**match)
            await eventually(lambda: self.store.record_match.await_count > 0)
            await box.close()
        self.assertIsNotNone(box._next())
        self.store.record_match.return_value = False
        restarted = await self.start()
        await eventually(lambda: restarted._next() is None)
        self.assertGreaterEqual(self.store.record_match.await_count, 2)

    async def test_shutdown_during_delivery_keeps_pending(self):
        entered = asyncio.Event()
        async def blocked(**kwargs):
            entered.set()
            await asyncio.Event().wait()
        self.store.record_match.side_effect = blocked
        box = await self.start()
        await box.record_match(**result())
        await asyncio.wait_for(entered.wait(), 1)
        await box.close()
        self.assertIsNotNone(box._next())

    async def test_backoff_grows_and_is_capped(self):
        self.store.connect.side_effect = AutoReconnect('offline')
        box = MatchOutbox(self.store, self.path, 'test', retry_initial=1, retry_max=4)
        delays = []
        async def fake_sleep(delay):
            delays.append(delay)
            if len(delays) == 5:
                raise asyncio.CancelledError
        with patch('discord_arcade.storage.outbox.asyncio.sleep', side_effect=fake_sleep):
            with self.assertRaises(asyncio.CancelledError):
                await box._run()
        self.assertEqual(delays, [1, 2, 4, 4, 4])

    async def test_disk_error_is_reported_to_player(self):
        box = await self.start()
        view = game_view('tictactoe', box)
        self.addCleanup(view.close)
        finish, event = await prepare_finish('tictactoe', view)
        with patch.object(box, '_enqueue', side_effect=sqlite3.OperationalError('disk full')):
            with self.assertLogs('discord_arcade.games.tictactoe', level='ERROR'):
                await finish()
        event.followup.send.assert_awaited_once()
        self.store.record_match.assert_not_awaited()

    async def test_destination_change_is_rejected(self):
        box = await self.start()
        await box.close()
        with self.assertRaisesRegex(ValueError, 'different MongoDB'):
            await self.start(destination='other-server')

    async def test_duplicate_enqueue_and_conflict(self):
        self.store.connect.side_effect = AutoReconnect('offline')
        box = await self.start()
        match = result()
        await box.record_match(**match)
        await box.record_match(**match)
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            await box.record_match(**{**match, 'winner_id': 2})
        self.assertEqual(box._next()['winner_id'], '1')


@unittest.skipUnless(os.getenv('TEST_MONGODB_URI'), 'Set TEST_MONGODB_URI for real MongoDB tests')
class OutboxMongoTests(unittest.IsolatedAsyncioTestCase):
    async def test_committed_write_with_lost_response_and_restart(self):
        with tempfile.TemporaryDirectory() as directory:
            store = MatchStore(os.environ['TEST_MONGODB_URI'], 'arcade_test_' + uuid4().hex)
            box = MatchOutbox(store, Path(directory) / 'pending.sqlite3', 'test')
            original = store.record_match
            written = asyncio.Event()
            async def lost_response(**kwargs):
                await original(**kwargs)
                written.set()
                raise AutoReconnect('simulated lost acknowledgement after real commit')
            try:
                store.record_match = lost_response
                await box.connect()
                with self.assertLogs('discord_arcade.storage.outbox', level='ERROR'):
                    await box.record_match(**result())
                    await asyncio.wait_for(written.wait(), 3)
                    await asyncio.sleep(.02)
                await box.close()
                # A new client and worker read the same durable file after restart.
                store = MatchStore(os.environ['TEST_MONGODB_URI'], store.matches.database.name)
                box = MatchOutbox(store, Path(directory) / 'pending.sqlite3', 'test')
                await box.connect()
                await eventually(lambda: box._next() is None)
                self.assertEqual(await store.matches.count_documents({}), 1)
                self.assertEqual((await box.get_player_stats(123, 1))['wins'], 1)
            finally:
                # Stop delivery before deleting this test's isolated database.
                await box.close()
                cleanup = MatchStore(os.environ['TEST_MONGODB_URI'], store.matches.database.name)
                try:
                    await cleanup.client.drop_database(cleanup.matches.database.name)
                finally:
                    await cleanup.close()
