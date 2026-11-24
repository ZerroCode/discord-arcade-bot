# Setup and configuration

[Back to project overview](../README.md)

Run these commands from the repository root. Configure `.env` before starting the bot.

## Windows (PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

```powershell
.\.venv\Scripts\python.exe main.py
```

## macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

```bash
python main.py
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

See [MongoDB and result delivery](database.md) for database and persistent queue configuration.

## Running in VS Code on Windows

Open this project folder in VS Code after creating `.venv` with the setup
commands above. Choose Run and Debug and press F5.
This configuration always starts `main.py` with the project interpreter.

If using Code Runner's **Run Code** button, open `main.py` first. The workspace
settings use `.venv\Scripts\python.exe`, bypassing the Windows Store `python`
shortcut. `bot.py` defines the bot class; it is not the startup script.

If the Python extension still shows an old interpreter, run **Python: Select
Interpreter** and choose `.venv\Scripts\python.exe` for this project.
