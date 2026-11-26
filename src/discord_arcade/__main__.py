"""Start the arcade bot with validated configuration and rotating logs."""

import asyncio
import logging
import signal
import sys
from logging.handlers import RotatingFileHandler

from discord_arcade.bot import GameBot
from discord_arcade.config import Config, load_config


def configure_logging(config: Config) -> None:
    handlers = [logging.StreamHandler(sys.stdout)]
    if config.log_file is not None:
        config.log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers.append(RotatingFileHandler(
            config.log_file, maxBytes=5_000_000, backupCount=2, encoding="utf-8",
        ))
    logging.basicConfig(
        level=config.log_level,
        format="%(asctime)s:%(levelname)s:%(name)s: %(message)s",
        handlers=handlers,
        force=True,
    )


async def run_bot(config: Config) -> None:
    """Cancel the running client once on SIGTERM/SIGINT and await its cleanup."""
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    stopping = False
    previous_handlers = {}

    def request_shutdown():
        nonlocal stopping
        if not stopping:
            stopping = True
            logging.getLogger(__name__).info("Shutdown requested; closing the bot and result worker")
            task.cancel()

    def on_signal(signum, frame):
        loop.call_soon_threadsafe(request_shutdown)

    try:
        for signum in (signal.SIGTERM, signal.SIGINT):
            previous_handlers[signum] = signal.signal(signum, on_signal)
        try:
            async with GameBot(config) as client:
                await client.start(config.token)
        except asyncio.CancelledError:
            if not stopping:
                raise
    finally:
        for signum, handler in previous_handlers.items():
            signal.signal(signum, handler)


async def main() -> None:
    config = load_config()
    configure_logging(config)
    await run_bot(config)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
