import asyncio

from app.bot import run_bot
from app.config import load_settings
from app.db import build_session_factory


def main() -> None:
    settings = load_settings()
    session_factory = build_session_factory(settings.database_url)
    asyncio.run(run_bot(settings, session_factory))


if __name__ == "__main__":
    main()
