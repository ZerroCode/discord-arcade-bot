# Setup and configuration

[Back to project overview](../README.md)

Run these commands from the repository root. Configure `.env` before starting the bot.

## Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e .
Copy-Item .env.example .env
```

```powershell
.\.venv\Scripts\python.exe -m discord_arcade
```

## macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
cp .env.example .env
```

```bash
python -m discord_arcade
```

Edit `.env` and set `DISCORD_TOKEN` to your bot token. Optionally set
`GUILD_ID` to register commands in one development server. Leave it
empty to register global commands. Existing environment variables take
precedence over `.env`. Never commit the token.

Install the bot in your server with the `bot` and `applications.commands`
scopes and channel permissions to view the channel, send messages, and embed
links. This bot uses slash commands and buttons; privileged member and
message-content intents are not required.

Commands sync once on startup in the configured scope. Changing between guild
and global registration does not remove commands previously registered in the
other scope; remove obsolete registrations separately if switching scopes.

Set `LOG_LEVEL` to control log verbosity. Leave `LOG_FILE` empty for console-only
logging, or set a path for rotating file logs. For a server or hosting service,
follow the [deployment guide](deployment.md).

See [MongoDB and result delivery](database.md) for database and persistent queue configuration.

## Running in VS Code

Open the repository root, choose **Python: Select Interpreter**, and select the
project's `.venv` interpreter. In the integrated terminal, activate that environment
and run `python -m discord_arcade` from the repository root.

For debugging, create a Python debug configuration with `"module": "discord_arcade"`
and `"cwd": "${workspaceFolder}"`. Launch the module so Python can resolve the
`discord_arcade` package imports. `src/discord_arcade/bot.py` defines the bot
class; `src/discord_arcade/__main__.py` is the entry point.
