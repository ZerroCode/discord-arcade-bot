# Deployment

[Back to project overview](../README.md)

Run one always-on bot instance with a persistent local disk for the delivery queue
and a reachable MongoDB server. The bot uses outbound Discord connections and
does not expose an HTTP port. Active games end when the process restarts.

## Docker Compose

Install Docker Engine with the Compose plugin (or Docker Desktop for local checks).
From the repository root:

```bash
cp .env.example .env
```

Edit `.env` before starting. Set `DISCORD_TOKEN` to the bot token and `MONGODB_URI`
to a database reachable **from the container**, such as your Atlas connection
string. `localhost` inside the container refers to the container itself. For Atlas,
configure its database user and allow the deployment host's outbound IP addresses.
Set `MONGODB_DATABASE` to the desired database. Leave `GUILD_ID` empty for global
commands or set a real server ID for development. `CLIENT_ID` and `OWNER_ID` from
the example are not currently consumed by the application.

```bash
docker compose up -d --build
docker compose logs --tail=100 -f bot
```

The Dockerfile uses Python 3.14, includes the repository's word lists, and installs
the package in editable mode inside `/app`. It runs as UID/GID `10001:10001`.
The build context excludes `.env`, local queues, logs, tests, and Git history.
Secrets are supplied to the running container through environment variables.

Compose runs one instance, restarts it unless explicitly stopped, forwards stop
signals through an init process, and allows 30 seconds for shutdown. The named
`match-outbox` volume is mounted at `/var/lib/discord-arcade`. Compose fixes
`MATCH_OUTBOX_PATH` to that mounted directory and disables application file logging.
Docker captures console logs with rotation (three files of up to 5 MB each).

```bash
# Stop gracefully; keep the volume and pending results.
docker compose stop

# Rebuild and recreate after updating source; retain the same volume.
docker compose up -d --build

# Remove the service while retaining its volume.
docker compose down
```

Keep the same Compose project name/location so subsequent deployments reuse the
volume. Do not use `docker compose down -v` unless intentionally deleting pending
results. Stop the bot before copying or backing up its SQLite queue. If moving
from a local installation, drain its old queue before switching, or migrate the
queue while both instances are stopped. See [queue configuration](database.md#durable-result-delivery)
for the rules around changing MongoDB credentials or destinations.

The image's dependencies are resolved at build time. Save/tag a known-good built
image for rollback; rebuilding later may select newer dependencies. Dependency
locking and automated deployment pipelines are separate follow-up work.

## Other container hosting

Build using the repository Dockerfile and deploy it as a background worker:

- Supply `DISCORD_TOKEN`, `MONGODB_URI`, `MONGODB_DATABASE`, and optional `GUILD_ID`.
- Mount persistent storage at `/var/lib/discord-arcade`, writable by UID 10001.
  If the platform uses another mount path, set `MATCH_OUTBOX_PATH` accordingly.
- Use `LOG_FILE=` for console-only logging and `LOG_LEVEL=INFO` (the image defaults).
- Run a single instance with automatic restarts and at least 30 seconds to stop.
- Use a stop-then-start deployment strategy; avoid overlapping bot instances.

The default image command is `python -m discord_arcade`. No port mapping is needed.
There is no HTTP health endpoint; use platform process monitoring and watch logs
for `Logged in as` and repeated match delivery failures. Process uptime alone does
not prove Discord or MongoDB connectivity.

## Shutdown and logging

SIGTERM and SIGINT request graceful shutdown. The bot cancels its running Discord
client, closes the background delivery worker and MongoDB client, and leaves
undelivered results in the queue for the next startup. Repeated stop signals do
not interrupt cleanup. A forced kill cannot run cleanup; already committed local
queue entries remain recoverable.

`LOG_LEVEL` accepts `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`. Console output
always goes to stdout. Set `LOG_FILE` to an absolute path or a path relative to the
repository root to enable rotating file logs (5 MB with two backups). An empty
value disables file logging. When omitted outside Docker, it defaults to
`discord.log`; the supplied `.env.example` uses console-only logging.

For an initial deployment, follow the [manual Discord smoke check](testing.md#discord-smoke-check)
when accounts are available. Automated checks can run before that check.
