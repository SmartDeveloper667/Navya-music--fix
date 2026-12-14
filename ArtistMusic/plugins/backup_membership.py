# Backup-group membership gate for all incoming user messages.
from pyrogram import filters, StopPropagation
from pyrogram.enums import ChatMemberStatus
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ArtistMusic import app

BACKUP_CHAT_ID = -1003311287403
BACKUP_INVITE_LINK = "https://t.me/+VpPYIq8Fvwg5MGQ0"


def _gate_markup():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("➕ JOIN BACKUP GROUP", url=BACKUP_INVITE_LINK)],
            [InlineKeyboardButton("✅ VERIFY", callback_data="backup_verify")],
        ]
    )


async def _is_member(user_id: int) -> bool:
    try:
        member = await app.get_chat_member(BACKUP_CHAT_ID, user_id)
        if member.status in (ChatMemberStatus.LEFT, ChatMemberStatus.BANNED):
            return False
        if member.status == ChatMemberStatus.RESTRICTED:
            return bool(getattr(member, "is_member", False))
        return True
    except Exception:
        # Fail closed: do not allow access when membership cannot be verified.
        return False


@app.on_message(filters.incoming & (filters.private | filters.group), group=-1)
async def backup_membership_gate(_, message):
    if not message.from_user or message.from_user.is_bot:
        return

    if await _is_member(message.from_user.id):
        return

    try:
        await message.reply_text(
            "🔒 **BACKUP JOIN REQUIRED**\n\n"
            "Bot use karne ke liye pehle hamare backup group ko join karein. "
            "Join karne ke baad VERIFY dabayein.",
            reply_markup=_gate_markup(),
            disable_web_page_preview=True,
        )
    except Exception:
        pass
    raise StopPropagation


@app.on_callback_query(filters.regex("^backup_verify$"), group=-1)
async def backup_membership_verify(_, query):
    if not query.from_user:
        return await query.answer("Unable to verify your account.", show_alert=True)

    if await _is_member(query.from_user.id):
        await query.answer("✅ Membership verified! Ab command dobara bhejein.")
        try:
            await query.message.delete()
        except Exception:
            pass
        return

    await query.answer(
        "❌ Aapne backup group join nahi kiya. Pehle JOIN karein, phir VERIFY dabayein.",
        show_alert=True,
    )
