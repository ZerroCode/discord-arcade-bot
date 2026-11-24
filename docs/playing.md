# Playing and player stats

[Back to project overview](../README.md)

Run `/arcade info` to post a directory of available games, grouped into
**1v1 Activities** and **Solo Activities**. Currently, tic-tac-toe, Connect 4,
Battleship, and Rock Paper Scissors are available as 1v1 games. Wordle, Hangman,
and Minesweeper are available under Solo Activities.

Run `/arcade`, select a game, and choose another server member (if applicable).
Only that member can accept or decline. Accepting replaces the challenge with a
board in the same message.

Challenges expire after two minutes. Games expire after five minutes without
an interaction. Finished and expired games disable their buttons and release
their event handlers. Games are held in memory and do not survive bot restarts;
start a new challenge after restarting.

## Stats and leaderboards

- `/arcade stats [member] [game]` shows a player's combined totals across all
  four 1v1 games in this server; omitting the member shows your own totals.
  Choose a game to see only that game's wins, losses, draws, and matches played.
- `/arcade leaderboard [game]` shows the server's top ten players by combined
  1v1 wins, or by a selected game. Rankings use wins, then draws, then fewest
  losses. Player ID breaks remaining ties.

Only completed 1v1 matches count. Solo games, declined challenges, and timeouts are excluded.
Stats may briefly lag while queued results reach MongoDB; see [result delivery](database.md#durable-result-delivery).
