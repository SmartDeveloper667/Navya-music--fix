# Naira X Music promotion commands for Navya X Music.
# This module is loaded automatically by ArtistMusic.plugins.

from os import getenv

from pyrogram import filters, types
from pyrogram.enums import ButtonStyle
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ArtistMusic import app

NAIRA_BOT = "https://t.me/naira_x_music_bot"
NAIRA_IMAGE = getenv("NAIRA_IMG", "https://PurviBox.vercel.app/1797239521050.jpg").strip()
PROMO_TEXT = (
    "💗 **NAIRA X MUSIC BOT** 💗\n\n"
    "🎧 Music aur voice chat ka maza lijiye!\n"
    "💬 Naira se chatting bhi kijiye.\n"
    "✨ Apne group mein Naira X Music add kijiye!\n\n"
    "👇 Start karne ya group mein add karne ke liye button dabayein."
)

PROMO_BUTTONS = InlineKeyboardMarkup(
    [
        [InlineKeyboardButton("🎧 START NAIRA", url=NAIRA_BOT, style=ButtonStyle.SUCCESS)],
        [InlineKeyboardButton("➕ ADD TO GROUP", url=NAIRA_BOT + "?startgroup=true", style=ButtonStyle.SUCCESS)],
    ]
)


@app.on_message(
    filters.command(["naira", "nairapromo"])
    & (filters.private | filters.group | filters.channel)
)
async def naira_promotion(_, message: types.Message):
    """Send Naira X Music promotion with its dedicated image."""
    if NAIRA_IMAGE:
        await message.reply_photo(
            photo=NAIRA_IMAGE,
            caption=PROMO_TEXT,
            reply_markup=PROMO_BUTTONS,
        )
    else:
        await message.reply_text(
            PROMO_TEXT,
            reply_markup=PROMO_BUTTONS,
        )
