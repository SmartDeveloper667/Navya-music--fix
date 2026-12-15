# SMART X MUSIC | Maintained by SMART BOY (@SMART_OPll)
# Backup-group membership gate for all incoming user messages.
import logging

from pyrogram import filters
from pyrogram.enums import ButtonStyle, ChatMemberStatus
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ArtistMusic import app, db, logger

BACKUP_CHAT_ID = -1003311287403
BACKUP_INVITE_LINK = "https://t.me/+VpPYIq8Fvwg5MGQ0"
BACKUP_PROMPT_IMAGE = "https://PurviBox.vercel.app/1797239521050.jpg"


def _gate_markup():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("JOIN BACKUP GROUP", url=BACKUP_INVITE_LINK, style=ButtonStyle.SUCCESS)],
            [InlineKeyboardButton("VERIFY", callback_data="backup_verify", style=ButtonStyle.SUCCESS)],
        ]
    )


async def _is_member(user_id: int) -> bool:
    """Allow existing members OR users with a pending join request."""
    try:
        member = await app.get_chat_member(BACKUP_CHAT_ID, user_id)
        status = member.status
        if status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return True
        if status == ChatMemberStatus.RESTRICTED:
            return bool(getattr(member, "is_member", False))
    except Exception as exc:
        logger.info("Membership lookup for user_id=%s: %s", user_id, exc)

    try:
        requests = app.get_chat_join_requests(
            BACKUP_CHAT_ID, limit=100, query=str(user_id)
        )
        async for request in requests:
            requester = getattr(request, "user", None)
            if requester and requester.id == user_id:
                logger.info("Backup join request found | user_id=%s", user_id)
                return True
    except Exception:
        logger.exception("Pending join-request lookup failed for user_id=%s", user_id)

    return False


async def validate_backup_group():
    """Log whether the bot can access the configured backup group as admin."""
    try:
        chat = await app.get_chat(BACKUP_CHAT_ID)
        bot_member = await app.get_chat_member(BACKUP_CHAT_ID, app.id)
        logger.info(
            "Backup membership gate active | group=%s | group_id=%s | bot_status=%s",
            getattr(chat, "title", "unknown"),
            BACKUP_CHAT_ID,
            bot_member.status,
        )
        if bot_member.status not in (
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.OWNER,
        ):
            logger.error(
                "Backup group bot is not admin. Membership checks may fail."
            )
    except Exception:
        logger.exception(
            "Backup group validation failed for group_id=%s. Gate will fail closed.",
            BACKUP_CHAT_ID,
        )


@app.on_message(
    filters.incoming & (filters.private | filters.group),
    group=-9999,
)
async def backup_membership_gate(_, message):
    if not message.from_user or message.from_user.is_bot or message.from_user.id == app.owner:
        return

    if not await db.get_backup_gate_enabled():
        return

    # Users already recorded in MongoDB before this feature are grandfathered in.
    if await db.is_user(message.from_user.id):
        return

    if await _is_member(message.from_user.id):
        return

    # Delete the user's message so it cannot be processed or remain visible.
    try:
        await message.delete()
    except Exception:
        logger.exception(
            "Could not delete pre-request message | user_id=%s | chat_id=%s",
            message.from_user.id,
            message.chat.id,
        )

    # Send a fresh prompt because the original message has been deleted.
    try:
        await app.send_photo(
            chat_id=message.chat.id,
            photo=BACKUP_PROMPT_IMAGE,
            caption=(
                "<b>🔒 BACKUP GROUP JOIN REQUIRED</b>\n\n"
                "Is group mein messages bhejne ke liye pehle hamare Backup Group "
                "mein Join Request bhejein. 💙\n\n"
                "📩 Request bhejne ke baad VERIFY button dabayein.\n\n"
                "✅ Request submit hote hi aap is group mein messages bhej sakenge."
            ),
            reply_markup=_gate_markup(),
        )
    except Exception:
        logger.exception(
            "Could not send backup membership prompt to user_id=%s",
            message.from_user.id,
        )

    # Prevent every later message handler from processing this update.
    message.stop_propagation()


@app.on_callback_query(group=-9999)
async def backup_membership_callback_gate(_, query):
    """Prevent old inline keyboards from bypassing the membership requirement."""
    if not query.from_user or query.from_user.is_bot or query.from_user.id == app.owner:
        return

    if not await db.get_backup_gate_enabled():
        return

    # Existing users must retain access to all bot buttons and callbacks.
    if await db.is_user(query.from_user.id):
        return

    # The VERIFY callback must reach its dedicated handler in start.py.
    if query.data == "backup_verify":
        return

    if await _is_member(query.from_user.id):
        return

    try:
        await query.answer(
            "🔒 Pehle Backup Group mein Join Request bhejein, phir VERIFY dabayein.",
            show_alert=True,
        )
        if query.message:
            await query.message.edit_caption(
                caption=(
                    "<b>🔒 BACKUP GROUP JOIN REQUIRED</b>\n\n"
                    "Is group mein messages bhejne ke liye pehle hamare Backup "
                    "Group mein Join Request bhejein. Request submit karne ke "
                    "baad VERIFY button dabayein."
                ),
                reply_markup=_gate_markup(),
            )
    except Exception:
        logger.exception(
            "Could not show backup gate for callback user_id=%s",
            query.from_user.id,
        )

    query.stop_propagation()



@app.on_message(filters.command("backup") & filters.private)
async def backup_gate_panel(_, message):
    if not message.from_user or message.from_user.id != app.owner:
        return await message.reply_text("❌ Only the owner can manage Backup Join.")
    enabled = await db.get_backup_gate_enabled()
    status = "🟢 ON" if enabled else "🔴 OFF"
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 TURN ON", callback_data="backup_gate:on", style=ButtonStyle.SUCCESS),
            InlineKeyboardButton("🔴 TURN OFF", callback_data="backup_gate:off", style=ButtonStyle.DANGER),
        ],
    ])
    return await message.reply_text(
        f"<b>BACKUP JOIN SETTINGS</b>\\n\\nStatus: <b>{status}</b>\\n\\n"
        "ON: New users must join the backup group.\\n"
        "OFF: Users can use the bot without joining.",
        reply_markup=keyboard,
    )


@app.on_callback_query(filters.regex(r"^backup_gate:(on|off)$"))
async def backup_gate_toggle(_, query):
    if not query.from_user or query.from_user.id != app.owner:
        return await query.answer("❌ Only the owner can change this setting.", show_alert=True)
    enabled = query.data.endswith(":on")
    await db.set_backup_gate_enabled(enabled)
    status = "🟢 ON" if enabled else "🔴 OFF"
    await query.answer(f"Backup Join {status}")
    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("🟢 TURN ON", callback_data="backup_gate:on", style=ButtonStyle.SUCCESS),
            InlineKeyboardButton("🔴 TURN OFF", callback_data="backup_gate:off", style=ButtonStyle.DANGER),
        ],
    ])
    try:
        await query.message.edit_text(
            f"<b>BACKUP JOIN SETTINGS</b>\\n\\nStatus: <b>{status}</b>\\n\\n"
            "ON: New users must join the backup group.\\n"
            "OFF: Users can use the bot without joining.",
            reply_markup=keyboard,
        )
    except Exception:
        pass

logger.info(
    "Backup membership gate plugin registered | group_id=%s",
    BACKUP_CHAT_ID,
)
