"""Live India Standard Time command for Navya Music."""
from datetime import datetime
from zoneinfo import ZoneInfo

from pyrogram import filters
from ArtistMusic import app

IST = ZoneInfo("Asia/Kolkata")


@app.on_message(filters.command(["clock", "time"]))
async def live_clock(_, message):
    now = datetime.now(IST)
    reply = (
        "🕒 **NAVYA LIVE CLOCK**\n\n"
        f"📅 Date: **{now.strftime('%A, %d %B %Y')}**\n"
        f"🗓️ Day: **{now.strftime('%A')}**\n"
        f"📆 Month: **{now.strftime('%B')}**\n"
        f"🗓️ Year: **{now.strftime('%Y')}**\n"
        f"⏰ Time: **{now.strftime('%I:%M:%S %p')}**\n"
        "🌍 Time Zone: **India Standard Time (IST, UTC+05:30)**\n"
        "📍 Location: **Bihar, India**"
    )
    await message.reply_text(reply, disable_web_page_preview=True)
