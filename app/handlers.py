from __future__ import annotations

from html import escape
from io import BytesIO, StringIO
import csv
import logging

import httpx
from aiogram import Bot, F, Router
from aiogram.enums import ChatAction
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, Message, ReplyKeyboardRemove

from .config import Settings
from .db import Database
from .keyboards import (
    contact_keyboard,
    recognized_links_keyboard,
    song_links_keyboard,
)
from .services.audd import AudDService
from .services.music_search import MusicSearchService


router = Router()
logger = logging.getLogger(__name__)

music_search = MusicSearchService()


async def _track_user(message: Message, db: Database) -> None:
    if not message.from_user:
        return
    await db.upsert_user(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
    )


async def _has_phone(message: Message, db: Database) -> bool:
    if not message.from_user:
        return False

    user = await db.get_user(message.from_user.id)
    if user and user.get("phone_number"):
        return True

    await message.answer(
        "Botdan foydalanish uchun avval telefon raqamingizni yuboring.\n\n"
        "Quyidagi tugmani bosing, keyin qo'shiq nomini yozishingiz yoki "
        "audio/voice yuborishingiz mumkin.",
        reply_markup=contact_keyboard(),
    )
    return False


def _admin_user_text(
    message: Message,
    user: dict[str, str | int | None] | None,
) -> str:
    from_user = message.from_user
    user_id = from_user.id if from_user else user.get("user_id") if user else "-"
    full_name = from_user.full_name if from_user else user.get("full_name") if user else "-"
    username = from_user.username if from_user else user.get("username") if user else None
    phone_number = user.get("phone_number") if user else None

    username_text = f"@{escape(username)}" if username else "-"
    phone_text = escape(str(phone_number)) if phone_number else "-"

    return (
        f"Ism: <b>{escape(str(full_name))}</b>\n"
        f"ID: <code>{escape(str(user_id))}</code>\n"
        f"Username: {username_text}\n"
        f"Telefon: <code>{phone_text}</code>"
    )


async def _notify_admins(
    bot: Bot,
    settings: Settings,
    db: Database,
    message: Message,
    title: str,
    details: str,
) -> None:
    if not settings.admin_ids:
        return

    user = None
    if message.from_user:
        user = await db.get_user(message.from_user.id)

    text = f"<b>{escape(title)}</b>\n\n{_admin_user_text(message, user)}\n\n{details}"

    for admin_id in settings.admin_ids:
        try:
            await bot.send_message(admin_id, text)
        except Exception:
            logger.exception("Adminga xabar yuborilmadi: %s", admin_id)


@router.message(CommandStart())
async def start_handler(message: Message, db: Database) -> None:
    await _track_user(message, db)

    has_phone = False
    if message.from_user:
        user = await db.get_user(message.from_user.id)
        has_phone = bool(user and user.get("phone_number"))

    if has_phone:
        await message.answer(
            "<b>Qo'shiq Top Bot</b>\n\n"
            "Telefon raqamingiz qabul qilingan. Endi qo'shiq nomini yozing "
            "yoki audio/voice yuboring.",
            reply_markup=ReplyKeyboardRemove(),
        )
        return

    await message.answer(
        "<b>Qo'shiq Top Bot</b>\n\n"
        "Men sizga qo'shiq topishga yordam beraman.\n\n"
        "Davom etish uchun avval telefon raqamingizni yuboring. "
        "Bu botdan foydalanish uchun majburiy.",
        reply_markup=contact_keyboard(),
    )


@router.message(Command("help"))
async def help_handler(message: Message, db: Database) -> None:
    await _track_user(message, db)
    await message.answer(
        "<b>Qanday ishlaydi?</b>\n\n"
        "1. Avval telefon raqamingizni tugma orqali yuborasiz.\n"
        "2. Qo'shiq nomi yoki ijrochini yozasiz.\n"
        "3. Bot eng mos natijalarni ko'rsatadi.\n"
        "4. Apple Music, YouTube yoki Spotify orqali tinglash mumkin.\n\n"
        "Audio aniqlash uchun 10-30 soniyalik aniq musiqa parchasi "
        "yaxshiroq natija beradi.\n\n"
        "Admin buyruqlari: /stats, /export_week"
    )


@router.message(Command("stats"))
async def stats_handler(
    message: Message,
    db: Database,
    settings: Settings,
) -> None:
    await _track_user(message, db)

    if settings.admin_ids and (
        not message.from_user or message.from_user.id not in settings.admin_ids
    ):
        await message.answer("Bu buyruq faqat administrator uchun.")
        return

    stats = await db.get_stats()
    rate = 0
    if stats["searches"]:
        rate = round(stats["success"] / stats["searches"] * 100)

    text = (
        "<b>Bot statistikasi</b>\n\n"
        f"Foydalanuvchilar: <b>{stats['users']}</b>\n"
        f"Jami qidiruvlar: <b>{stats['searches']}</b>\n"
        f"Matn qidiruvlari: <b>{stats['text_searches']}</b>\n"
        f"Audio qidiruvlari: <b>{stats['audio_searches']}</b>\n"
        f"Muvaffaqiyat: <b>{rate}%</b>"
    )
    await message.answer(text)


@router.message(Command("export_week"))
async def export_week_handler(
    message: Message,
    db: Database,
    settings: Settings,
) -> None:
    await _track_user(message, db)

    if not settings.admin_ids:
        await message.answer("ADMIN_IDS sozlanmagan. Avval .env ichida admin ID yozing.")
        return

    if not message.from_user or message.from_user.id not in settings.admin_ids:
        await message.answer("Bu buyruq faqat administrator uchun.")
        return

    rows = await db.export_searches(days=7)
    if not rows:
        await message.answer("Oxirgi 7 kunda qidiruvlar topilmadi.")
        return

    output = StringIO()
    writer = csv.DictWriter(
        output,
        fieldnames=[
            "id",
            "created_at",
            "user_id",
            "full_name",
            "username",
            "phone_number",
            "search_type",
            "query",
            "success",
        ],
    )
    writer.writeheader()
    writer.writerows(rows)

    data = output.getvalue().encode("utf-8-sig")
    document = BufferedInputFile(data, filename="qoshiqtop_last_7_days.csv")
    await message.answer_document(
        document=document,
        caption=f"Oxirgi 7 kunlik qidiruvlar: {len(rows)} ta yozuv.",
    )


@router.message(F.contact)
async def contact_handler(
    message: Message,
    bot: Bot,
    db: Database,
    settings: Settings,
) -> None:
    if not message.from_user or not message.contact:
        return

    contact = message.contact
    if contact.user_id and contact.user_id != message.from_user.id:
        await message.answer(
            "Iltimos, faqat o'zingizning telefon raqamingizni yuboring.",
            reply_markup=contact_keyboard(),
        )
        return

    await db.set_user_phone(
        user_id=message.from_user.id,
        username=message.from_user.username,
        full_name=message.from_user.full_name,
        phone_number=contact.phone_number,
    )

    await message.answer(
        "Rahmat, telefon raqamingiz qabul qilindi.\n\n"
        "Endi qo'shiq nomini yozing yoki audio/voice yuboring.",
        reply_markup=ReplyKeyboardRemove(),
    )

    await _notify_admins(
        bot=bot,
        settings=settings,
        db=db,
        message=message,
        title="Yangi foydalanuvchi telefon raqam yubordi",
        details=f"Yuborilgan raqam: <code>{escape(contact.phone_number)}</code>",
    )


@router.message(F.audio | F.voice)
async def audio_handler(
    message: Message,
    bot: Bot,
    db: Database,
    settings: Settings,
) -> None:
    await _track_user(message, db)

    if not message.from_user:
        return

    if not await _has_phone(message, db):
        return

    media = message.audio or message.voice
    if media is None:
        return

    file_size = media.file_size or 0
    max_bytes = settings.max_audio_mb * 1024 * 1024
    if file_size > max_bytes:
        await message.answer(
            f"Audio juda katta. {settings.max_audio_mb} MB dan kichik audio yuboring."
        )
        await db.log_search(message.from_user.id, None, "audio", False)
        await _notify_admins(
            bot,
            settings,
            db,
            message,
            "Audio qidiruv",
            f"Foydalanuvchi audio yubordi. Holat: audio {settings.max_audio_mb} MB dan katta.",
        )
        return

    if not settings.audd_api_token:
        await message.answer(
            "Audio aniqlash hozircha yoqilmagan.\n"
            "Serverdagi .env fayliga <code>AUDD_API_TOKEN</code> qo'shing."
        )
        return

    await bot.send_chat_action(message.chat.id, ChatAction.TYPING)
    status = await message.answer("Qo'shiq aniqlanmoqda...")

    buffer = BytesIO()

    try:
        await bot.download(media, destination=buffer)
        audio_bytes = buffer.getvalue()

        filename = "voice.ogg"
        content_type = "audio/ogg"

        if message.audio:
            filename = message.audio.file_name or "audio.mp3"
            content_type = message.audio.mime_type or "audio/mpeg"

        audd = AudDService(settings.audd_api_token)
        song = await audd.recognize(
            audio_bytes=audio_bytes,
            filename=filename,
            content_type=content_type,
        )

        success = song is not None
        await db.log_search(message.from_user.id, None, "audio", success)

        admin_details = "Foydalanuvchi audio/voice orqali qo'shiq izladi.\n"
        if song:
            admin_details += f"Topildi: <b>{escape(song.artist)} - {escape(song.title)}</b>"
        else:
            admin_details += "Qo'shiq aniqlanmadi."
        await _notify_admins(bot, settings, db, message, "Audio qidiruv", admin_details)

        if not song:
            await status.edit_text(
                "Qo'shiqni aniqlay olmadim.\n"
                "Musiqa aniqroq eshitiladigan 10-30 soniyalik parcha yuboring."
            )
            return

        album = escape(song.album or "-")
        release = escape(song.release_date or "-")
        text = (
            "<b>Qo'shiq topildi!</b>\n\n"
            f"<b>{escape(song.title)}</b>\n"
            f"Ijrochi: {escape(song.artist)}\n"
            f"Albom: {album}\n"
            f"Sana: {release}"
        )

        await status.delete()

        if song.artwork_url:
            try:
                await message.answer_photo(
                    photo=song.artwork_url,
                    caption=text,
                    reply_markup=recognized_links_keyboard(song),
                )
                return
            except Exception:
                logger.exception("Artwork yuborilmadi, matn bilan davom etiladi")

        await message.answer(text, reply_markup=recognized_links_keyboard(song))

    except httpx.HTTPStatusError as exc:
        logger.exception("AudD HTTP error")
        await db.log_search(message.from_user.id, None, "audio", False)
        await _notify_admins(
            bot,
            settings,
            db,
            message,
            "Audio qidiruv",
            f"Audio aniqlash xizmatida xato: HTTP {exc.response.status_code}",
        )
        await status.edit_text(
            f"Audio aniqlash xizmatida xato: HTTP {exc.response.status_code}"
        )
    except Exception as exc:
        logger.exception("Audio recognition error")
        await db.log_search(message.from_user.id, None, "audio", False)
        await _notify_admins(
            bot,
            settings,
            db,
            message,
            "Audio qidiruv",
            f"Audio aniqlashda xato yuz berdi: <code>{escape(str(exc))}</code>",
        )
        await status.edit_text(
            "Audio aniqlashda xato yuz berdi.\n"
            f"<code>{escape(str(exc))}</code>"
        )


@router.message(F.text & ~F.text.startswith("/"))
async def text_search_handler(
    message: Message,
    bot: Bot,
    db: Database,
    settings: Settings,
) -> None:
    await _track_user(message, db)

    if not message.from_user or not message.text:
        return

    if not await _has_phone(message, db):
        return

    query = message.text.strip()
    if len(query) < 2:
        await message.answer("Kamida 2 ta belgi kiriting.")
        return

    await bot.send_chat_action(message.chat.id, ChatAction.TYPING)
    status = await message.answer("Qidirilmoqda...")

    try:
        songs = await music_search.search(query, limit=5)

        await db.log_search(message.from_user.id, query, "text", bool(songs))
        await _notify_admins(
            bot,
            settings,
            db,
            message,
            "Matn qidiruv",
            f"Izlangan matn: <b>{escape(query)}</b>\nNatija: {len(songs)} ta",
        )

        if not songs:
            await status.edit_text(
                "Hech narsa topilmadi.\n"
                "Qo'shiq yoki ijrochi nomini boshqacha yozib ko'ring."
            )
            return

        await status.delete()

        await message.answer(
            f"<b>{escape(query)}</b> bo'yicha <b>{len(songs)}</b> ta natija topildi:"
        )

        for index, song in enumerate(songs, start=1):
            album = escape(song.album or "-")
            text = (
                f"<b>{index}. {escape(song.artist)} - {escape(song.title)}</b>\n"
                f"Albom: {album}\n"
                f"Yil: {escape(song.year)}   Davomiyligi: {escape(song.duration_text)}"
            )

            if index == 1 and song.artwork_url:
                try:
                    await message.answer_photo(
                        photo=song.artwork_url,
                        caption=text,
                        reply_markup=song_links_keyboard(song),
                    )
                    continue
                except Exception:
                    logger.exception("Artwork yuborilmadi, matn bilan davom etiladi")

            await message.answer(text, reply_markup=song_links_keyboard(song))

    except httpx.HTTPError:
        logger.exception("Music search HTTP error")
        await db.log_search(message.from_user.id, query, "text", False)
        await _notify_admins(
            bot,
            settings,
            db,
            message,
            "Matn qidiruv",
            f"Izlangan matn: <b>{escape(query)}</b>\nQidiruv xizmatiga ulanishda xato yuz berdi.",
        )
        await status.edit_text(
            "Qidiruv xizmatiga ulanishda xato yuz berdi. Keyinroq yana urinib ko'ring."
        )
    except Exception as exc:
        logger.exception("Music search error")
        await db.log_search(message.from_user.id, query, "text", False)
        await _notify_admins(
            bot,
            settings,
            db,
            message,
            "Matn qidiruv",
            f"Izlangan matn: <b>{escape(query)}</b>\nXatolik: <code>{escape(str(exc))}</code>",
        )
        await status.edit_text("Xatolik yuz berdi.\n" f"<code>{escape(str(exc))}</code>")


@router.message()
async def fallback_handler(message: Message, db: Database) -> None:
    await _track_user(message, db)
    if not await _has_phone(message, db):
        return
    await message.answer("Qo'shiq nomini yozing yoki audio/voice yuboring.")
