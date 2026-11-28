# Discord Arcade Bot

A Discord bot with challenges, interactive game boards, and server leaderboards.
Requires Python 3.10 or newer; locally tested with Python 3.14.

## Games

- **1v1:** Tic-tac-toe, Connect 4, Battleship, and Rock Paper Scissors.
- **Solo:** Wordle, Hangman, and Minesweeper.

Completed 1v1 results are stored in MongoDB. A persistent local queue keeps
pending results across outages and restarts.

## Getting started

Follow the [setup guide](docs/setup.md), configure [MongoDB](docs/database.md),
and start the bot with `python -m discord_arcade` from your activated virtual environment.
Use `/arcade info` in your server to see available games.

## Documentation

- [Setup and configuration](docs/setup.md) — installation, environment variables, Discord permissions, and VS Code.
- [Playing and player stats](docs/playing.md) — challenges, game timeouts, stats, and leaderboards.
- [MongoDB and result delivery](docs/database.md) — database setup, match history, and recovery from outages.
- [Deployment](docs/deployment.md) — Docker, persistent storage, shutdown, and hosting configuration.
- [Testing](docs/testing.md) — unit tests, MongoDB integration tests, and the Discord smoke check.
- [Development guide](docs/development.md) — project layout, adding games, and logging.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
