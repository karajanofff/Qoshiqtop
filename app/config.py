from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    bot_token: str
    audd_api_token: str | None
    admin_ids: tuple[int, ...]
    database_path: str = "data/bot.db"
    max_audio_mb: int = 15

    @classmethod
    def from_env(cls) -> "Settings":
        bot_token = os.getenv("BOT_TOKEN", "").strip()
        if not bot_token:
            raise RuntimeError(
                "BOT_TOKEN topilmadi. .env fayliga BOT_TOKEN=... yozing."
            )

        audd = os.getenv("AUDD_API_TOKEN", "").strip() or None

        raw_admins = os.getenv("ADMIN_IDS", "").strip()
        admins: list[int] = []
        if raw_admins:
            for value in raw_admins.split(","):
                value = value.strip()
                if value:
                    try:
                        admins.append(int(value))
                    except ValueError as exc:
                        raise RuntimeError(
                            f"ADMIN_IDS ichida noto'g'ri ID bor: {value}"
                        ) from exc

        db_path = os.getenv("DATABASE_PATH", "data/bot.db").strip()
        max_audio_mb = int(os.getenv("MAX_AUDIO_MB", "15"))

        return cls(
            bot_token=bot_token,
            audd_api_token=audd,
            admin_ids=tuple(admins),
            database_path=db_path,
            max_audio_mb=max_audio_mb,
        )
