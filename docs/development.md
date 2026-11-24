# Development guide

[Back to project overview](../README.md)

## Project layout

```text
discord-arcade-bot/
├── main.py                    # Entry point and logging configuration
├── bot.py                     # GameBot, extensions, command sync
├── config.py                  # Environment loading and validation
├── games/
│   ├── __init__.py
│   ├── arcade.py              # Owns /arcade and registers game commands
│   ├── tictactoe.py
│   ├── battleship.py
│   ├── connect4.py
│   ├── rockpaperscissors.py
│   ├── wordle.py
│   ├── hangman.py
│   ├── minesweeper.py
│   └── views.py               # Shared challenge and timeout handling
├── data/
│   ├── wordle/                # Wordle official word lists and allowed guesses
│   └── hangman/               # Hangman word lists
├── storage/
│   ├── database.py            # Async MongoDB match history and statistics
│   └── outbox.py              # Durable queue and background result delivery
├── tests/                    # Game, command, queue, and MongoDB tests
├── docs/                     # Setup, playing, storage, testing, development
├── .env.example
├── .gitignore
└── requirements.txt
```

## Adding games

Add new game commands to the `Arcade` cog in `games/arcade.py`, keeping their
rules and views in their own game modules. If a game grows substantially,
split that module into a package with `logic.py` and `views.py`.
Set `extras={"activity": "1v1"}` or `extras={"activity": "solo"}` on each game’s
`@app_commands.command` decorator to include it in `/arcade info`.

## Logging

Logs go to the console and `discord.log`. The file rotates at approximately
5 MB with two backups; log files and local environment files are ignored by Git.

See [Testing](testing.md) for automated checks and the manual Discord smoke check.
