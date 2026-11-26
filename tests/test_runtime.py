"""Logging configuration and real process shutdown without Discord credentials."""
import asyncio
import io
import logging
import os
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from discord_arcade.__main__ import configure_logging, run_bot
from discord_arcade.config import Config, load_config
from discord_arcade.paths import PROJECT_ROOT


class LoggingTests(unittest.TestCase):
    def setUp(self):
        # Keep unittest's logging configuration separate from the app's handlers.
        self.root = logging.getLogger()
        self.old_handlers, self.old_level = self.root.handlers[:], self.root.level
        self.root.handlers = []

    def tearDown(self):
        for handler in self.root.handlers:
            handler.close()
        self.root.handlers = self.old_handlers
        self.root.setLevel(self.old_level)

    def test_console_only_does_not_create_file(self):
        output = io.StringIO()
        with patch('sys.stdout', output):
            configure_logging(Config(token='test', log_file=None, log_level='WARNING'))
            logging.info('hidden')
            logging.warning('visible')
        self.assertNotIn('hidden', output.getvalue())
        self.assertIn('visible', output.getvalue())
        self.assertTrue(all(not isinstance(h, logging.FileHandler) for h in self.root.handlers))

    def test_optional_file_logging(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'logs' / 'bot.log'
            with patch('sys.stdout', io.StringIO()):
                configure_logging(Config(token='test', log_file=path))
                logging.info('persisted')
            self.assertIn('persisted', path.read_text())
            for handler in self.root.handlers:
                handler.close()

    def test_environment_options_and_validation(self):
        with patch('discord_arcade.config.load_dotenv'), patch.dict(os.environ, {
            'DISCORD_TOKEN': 'test', 'LOG_FILE': '', 'LOG_LEVEL': 'debug',
        }, clear=True):
            config = load_config()
            self.assertIsNone(config.log_file)
            self.assertEqual(config.log_level, 'DEBUG')
            os.environ['LOG_FILE'] = 'logs/arcade.log'
            self.assertEqual(load_config().log_file, PROJECT_ROOT / 'logs/arcade.log')
            os.environ['LOG_LEVEL'] = 'invalid'
            with self.assertRaisesRegex(ValueError, 'LOG_LEVEL'):
                load_config()


class ShutdownTests(unittest.IsolatedAsyncioTestCase):
    async def test_startup_error_propagates_and_restores_signals(self):
        client = AsyncMock()
        client.__aenter__.return_value = client
        client.start.side_effect = RuntimeError('login failed')
        previous = {sig: signal.getsignal(sig) for sig in (signal.SIGTERM, signal.SIGINT)}
        with patch('discord_arcade.__main__.GameBot', return_value=client):
            with self.assertRaisesRegex(RuntimeError, 'login failed'):
                await run_bot(Config(token='test'))
        client.__aexit__.assert_awaited_once()
        for sig, handler in previous.items():
            self.assertEqual(signal.getsignal(sig), handler)

    @unittest.skipUnless(os.name == 'posix', 'Real POSIX signal delivery')
    async def test_signals_close_real_outbox_and_keep_pending_results(self):
        script = r'''
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from discord_arcade.__main__ import run_bot
from discord_arcade.config import Config
from discord_arcade.storage.outbox import MatchOutbox

class TestBot:
    async def __aenter__(self):
        self.remote = SimpleNamespace(connect=AsyncMock(), close=AsyncMock())
        async def blocked(**kwargs):
            await asyncio.Event().wait()
        self.remote.record_match = blocked
        self.outbox = MatchOutbox(self.remote, Path(sys.argv[1]), 'signal-test')
        await self.outbox.connect()
        await self.outbox.record_match(match_id='pending', guild_id=1, game='tictactoe',
            player_ids=(1, 2), winner_id=1, completed_at=datetime.now(timezone.utc))
        return self
    async def start(self, token):
        print('ready', flush=True)
        await asyncio.Event().wait()
    async def __aexit__(self, *args):
        print('closing', flush=True)
        await asyncio.sleep(.1)  # Repeated stop signals must not cancel cleanup.
        await self.outbox.close()
        assert self.outbox._worker.done()
        self.remote.close.assert_awaited_once()
        assert self.outbox._next()['_id'] == 'pending'
        print('closed', flush=True)

with patch('discord_arcade.__main__.GameBot', return_value=TestBot()):
    asyncio.run(run_bot(Config(token='test')))
'''
        for sig in (signal.SIGTERM, signal.SIGINT):
            with self.subTest(signal=sig), tempfile.TemporaryDirectory() as directory:
                process = await asyncio.create_subprocess_exec(
                    sys.executable, '-c', script, str(Path(directory) / 'queue.sqlite3'),
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
                )
                try:
                    self.assertEqual(await asyncio.wait_for(process.stdout.readline(), 5), b'ready\n')
                    process.send_signal(sig)
                    self.assertEqual(await asyncio.wait_for(process.stdout.readline(), 5), b'closing\n')
                    process.send_signal(sig)
                    out, err = await asyncio.wait_for(process.communicate(), 5)
                    self.assertEqual(process.returncode, 0, err.decode())
                    self.assertIn(b'closed', out)
                finally:
                    if process.returncode is None:
                        process.kill()
                        await process.wait()
