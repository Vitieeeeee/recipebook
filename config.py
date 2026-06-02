from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str
    database_url: str = "sqlite:///recipe_book.db"
    admin_ids: tuple[int, ...] = ()


def _parse_admin_ids(value: str | None) -> tuple[int, ...]:
    if not value:
        return ()
    ids: list[int] = []
    for raw in value.split(','):
        raw = raw.strip()
        if raw.isdigit():
            ids.append(int(raw))
    return tuple(ids)


def load_settings() -> Settings:
    token = os.getenv("BOT_TOKEN", "")
    return Settings(
        bot_token=token,
        database_url=os.getenv("DATABASE_URL", "sqlite:///recipe_book.db"),
        admin_ids=_parse_admin_ids(os.getenv("ADMIN_IDS")),
    )
