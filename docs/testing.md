# Testing

[Back to project overview](../README.md)

Follow [setup](setup.md), then run from the repository root after installing the project with `python -m pip install -e .`:

```bash
python -m unittest discover -s tests -v
```

The game and command tests need neither a Discord token nor MongoDB. They cover
wins for either player, supported draws, duplicate and competing final clicks,
challenge acceptance/decline/expiry, spectators, timeouts, failed board updates,
and database failure notices. Each game runs through its actual callbacks with
Discord responses mocked.

To run the real MongoDB integration tests as well, start a test MongoDB
server and explicitly set `TEST_MONGODB_URI`:

```bash
# macOS / Linux
TEST_MONGODB_URI=mongodb://127.0.0.1:27017 python -m unittest discover -s tests -v
```

```powershell
# Windows PowerShell
$env:TEST_MONGODB_URI = "mongodb://127.0.0.1:27017"
python -m unittest discover -s tests -v
```

Use a test server and an account allowed to create and drop databases. Each test
creates its own `arcade_test_<random UUID>` database and drops it during cleanup.
Tests never load `.env` or use `MONGODB_DATABASE`. If `TEST_MONGODB_URI` is absent,
the integration tests are explicitly skipped; if it is set but unavailable,
they fail. The integration tests check all four game callbacks against MongoDB,
concurrent duplicate inserts, combined and per-game stats, server separation,
solo exclusions, and leaderboard ordering and limits. Queue tests cover startup
outages, restart recovery, interrupted delivery, capped backoff, local disk errors,
and a real MongoDB commit whose acknowledgement is lost before restart.

Runtime tests also cover logging configuration and real SIGTERM/SIGINT shutdown
in child processes, including repeated signals and preservation of queued results.
The signal tests run on POSIX systems and are skipped on Windows.

## Discord smoke check

With the bot running in a development server, use two accounts to complete each
1v1 game. Check `/arcade stats` for both players and `/arcade leaderboard`, both
with and without a game filter. Each win should add one win for the winner and
one loss for the opponent; a draw should add one draw for each player. Decline a
challenge and let another expire, confirming neither changes totals. Verify a
spectator cannot move, and restart the bot to confirm saved totals remain.
These live Discord checks are manual; the automated suite does not log into Discord.
