import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from .config import Settings
from .db import Database
from .handlers import router


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    settings = Settings.from_env()
    db = Database(settings.database_path)
    await db.init()

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    await bot.set_my_commands(
        [
            BotCommand(command="start", description="Botni boshlash"),
            BotCommand(command="help", description="Yordam"),
            BotCommand(command="stats", description="Statistika"),
            BotCommand(command="export_week", description="Oxirgi 7 kunlik qidiruvlar"),
        ]
    )

    dp = Dispatcher()
    dp.include_router(router)

    try:
        await dp.start_polling(
            bot,
            settings=settings,
            db=db,
        )
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
