# Development guide

[Back to project overview](../README.md)

## Project layout

```text
discord-arcade-bot/
├── src/
│   └── discord_arcade/        # Installable application package
│       ├── __init__.py
│       ├── __main__.py       # python -m discord_arcade
│       ├── bot.py            # GameBot, extensions, command sync
│       ├── config.py         # Environment loading and validation
│       ├── paths.py          # Repository paths for config, data, and logs
│       ├── games/            # Game rules, views, and /arcade commands
│       └── storage/          # MongoDB history and durable result delivery
├── tests/                    # Regression and MongoDB integration tests
├── data/                     # Wordle and Hangman word lists
├── docs/                     # Project guides
├── storage/                  # Runtime queue files (created as needed, ignored)
├── Dockerfile               # Container image with bundled word lists
├── compose.yaml             # Single worker and persistent queue volume
├── .dockerignore            # Build context allowlist
├── pyproject.toml            # Package metadata, dependencies, build settings
├── requirements.txt          # Compatibility shortcut for editable installation
├── .env.example
├── .gitignore
└── README.md
```

Install the repository into your virtual environment with `python -m pip install -e .`,
then run `python -m discord_arcade`. Imports use the `discord_arcade` package;
Discord extensions use names such as `discord_arcade.games.arcade`.
Tests stay in `tests/` and use `python -m unittest discover -s tests -v`.

Dependencies are declared in `pyproject.toml`. `requirements.txt` delegates to
that editable installation so both setup commands use the same dependency list.
Reinstall after changing dependencies or package metadata. Python source edits
are available immediately through the editable install.

This project is run from an editable repository checkout: keep the checkout
available, including its `data/` directory. The `.env`, word lists, `discord.log`,
and default `storage/pending_matches.sqlite3` paths resolve from the repository
root via `src/discord_arcade/paths.py`, regardless of the working directory.
Standalone wheel deployment with bundled assets is not configured.

## Adding games

Add new game commands to the `Arcade` cog in `src/discord_arcade/games/arcade.py`, keeping their
rules and views in their own game modules. If a game grows substantially,
split that module into a package with `logic.py` and `views.py`.
Set `extras={"activity": "1v1"}` or `extras={"activity": "solo"}` on each game’s
`@app_commands.command` decorator to include it in `/arcade info`.

## Logging

Logs go to stdout. `LOG_LEVEL` sets the minimum severity; `LOG_FILE` optionally
enables rotating file logs (5 MB with two backups). An empty `LOG_FILE` disables
file logging; if omitted outside Docker, the default is `discord.log`. See
[deployment](deployment.md#shutdown-and-logging) for hosting settings.

See [Testing](testing.md) for automated checks and the manual Discord smoke check.
