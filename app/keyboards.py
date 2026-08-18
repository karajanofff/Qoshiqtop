from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from .services.audd import RecognizedSong
from .services.music_search import Song


def contact_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="📱 Telefon raqamni yuborish",
                    request_contact=True,
                )
            ]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def song_links_keyboard(song: Song) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []

    row1: list[InlineKeyboardButton] = []
    if song.apple_url:
        row1.append(
            InlineKeyboardButton(text="🍎 Apple Music", url=song.apple_url)
        )
    row1.append(
        InlineKeyboardButton(text="▶️ YouTube", url=song.youtube_search_url)
    )
    if row1:
        buttons.append(row1)

    buttons.append(
        [
            InlineKeyboardButton(
                text="🟢 Spotify",
                url=song.spotify_search_url,
            )
        ]
    )

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def recognized_links_keyboard(song: RecognizedSong) -> InlineKeyboardMarkup:
    buttons: list[list[InlineKeyboardButton]] = []

    row1: list[InlineKeyboardButton] = []
    if song.apple_url:
        row1.append(
            InlineKeyboardButton(text="🍎 Apple Music", url=song.apple_url)
        )
    if song.spotify_url:
        row1.append(
            InlineKeyboardButton(text="🟢 Spotify", url=song.spotify_url)
        )
    if row1:
        buttons.append(row1)

    row2 = [
        InlineKeyboardButton(
            text="▶️ YouTube",
            url=song.youtube_search_url,
        )
    ]
    if song.song_link:
        row2.append(
            InlineKeyboardButton(text="🔗 Song link", url=song.song_link)
        )
    buttons.append(row2)

    return InlineKeyboardMarkup(inline_keyboard=buttons)
