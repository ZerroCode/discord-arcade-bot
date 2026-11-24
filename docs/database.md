# MongoDB and result delivery

[Back to project overview](../README.md)

Use a local MongoDB instance or an Atlas cluster. The bot can start while
MongoDB is unavailable and queues completed match results locally. Configure `.env`:

```dotenv
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=discord_arcade
```

For Atlas, replace the URI with your cluster's connection string, configure
network access for the bot host, and use a database user with read/write access
to the selected database. Keep credentials in `.env`; do not commit them.
The bot uses PyMongo's async client. A background worker checks connectivity,
creates query indexes, and delivers pending results. MongoDB writes request
majority acknowledgement; database operations have a five-second timeout.
The worker stops and the client closes when the bot shuts down.

## Match history

Completed **tic-tac-toe, Connect 4, Battleship, and Rock Paper Scissors** matches
are tracked. Solo games are excluded from competitive stats and total wins.
Each match is stored in `matches` with its unique `_id`, server ID, player IDs,
game, winner (or draw), and UTC completion time. Discord IDs are strings.
The unique `_id` prevents retries from adding a second copy of a match.
Challenges, declines, expired games, and failed board updates do not add results.

See [Playing and player stats](playing.md#stats-and-leaderboards) for stats and leaderboard commands.

Previously recorded tic-tac-toe results count automatically; no migration is
needed. Matches played before recording was enabled cannot be reconstructed.

## Durable result delivery

Stats are computed from match history. There are no separately updated counters.
Completed results are first committed to a local SQLite delivery queue, then sent
to MongoDB in the background. MongoDB remains the source for stats and leaderboards;
they may briefly lag behind a finished game. During an outage, the worker retries
after 1, 2, 4, 8 seconds, up to 60 seconds between attempts. It retains results
until MongoDB confirms insertion or reports the same match ID already exists.
Delivery errors are logged and retained for retry, including permission errors
that require operator correction. The oldest pending result is retried first.

`MATCH_OUTBOX_PATH` defaults to `storage/pending_matches.sqlite3`; relative paths
resolve from the project root. Keep this file on persistent local disk and retain
it across deployments/restarts. SQLite is used only for the delivery queue.
The default queue and journal files are ignored by Git; ignore any custom path
as well. Use a separate queue file per bot instance. The queue is tied to the
MongoDB URI and database configuration; changing either requires a different
queue path. Drain the old queue with its original configuration before retiring it.

Pending results resume delivery after restart, with their original match IDs and
completion times. If MongoDB saved a match but its response was lost, replay does
not add another win. If the local queue cannot be written (for example, disk full),
the player receives a saving-failure notice. There is still a small window between
the final Discord board update and the local commit where a process crash can lose
the result. Active boards do not survive restarts.
