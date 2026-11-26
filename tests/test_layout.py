"""Regression checks for imports and repository resources after the src move."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from discord_arcade.bot import EXTENSIONS, GameBot
from discord_arcade.config import Config, load_config
from discord_arcade.games.hangman import load_words
from discord_arcade.games.wordle import load_word_lists
from discord_arcade.paths import PROJECT_ROOT


class ResourcePathTests(unittest.TestCase):
    def test_installed_package_and_entry_point_outside_repository(self):
        # A fresh interpreter must find the editable package without PYTHONPATH
        # or the repository root on sys.path. Avoid logging into Discord.
        script = """
import runpy
from unittest.mock import patch
from discord_arcade.games.hangman import load_words
from discord_arcade.games.wordle import load_word_lists
assert load_words()
assert load_word_lists()[0]
with patch('discord_arcade.config.load_config', side_effect=KeyboardInterrupt) as config:
    runpy.run_module('discord_arcade', run_name='__main__')
    config.assert_called_once()
"""
        with tempfile.TemporaryDirectory() as directory:
            completed = subprocess.run(
                [sys.executable, '-I', '-c', script], cwd=directory,
                capture_output=True, text=True, timeout=15,
            )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_configuration_and_word_lists_from_another_directory(self):
        previous = Path.cwd()
        with tempfile.TemporaryDirectory() as directory:
            try:
                os.chdir(directory)
                with patch.dict(os.environ, {'DISCORD_TOKEN': 'test-token'}, clear=True):
                    with patch('discord_arcade.config.load_dotenv') as load_env:
                        config = load_config()
                    load_env.assert_called_once_with(PROJECT_ROOT / '.env', override=False)
                self.assertEqual(config.match_outbox_path, PROJECT_ROOT / 'storage' / 'pending_matches.sqlite3')
                self.assertTrue(load_words())
                answers, guesses = load_word_lists()
                self.assertTrue(answers)
                self.assertTrue(set(answers) <= guesses)
            finally:
                os.chdir(previous)


class ExtensionImportTests(unittest.IsolatedAsyncioTestCase):
    async def test_arcade_extension_loads_all_commands(self):
        # Loading the extension registers local commands without logging into Discord.
        bot = GameBot(Config(token='test-token'))
        try:
            for name in EXTENSIONS:
                await bot.load_extension(name)
            arcade = bot.tree.get_command('arcade')
            self.assertIsNotNone(arcade)
            self.assertEqual({command.name for command in arcade.commands}, {
                'info', 'stats', 'leaderboard', 'tictactoe', 'connect4', 'battleship',
                'rockpaperscissors', 'wordle', 'hangman', 'minesweeper',
            })
        finally:
            await bot.close()
