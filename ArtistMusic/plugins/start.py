# ==========================================================
# Copyright (c) 2026 SMART X MUSIC
# All Rights Reserved.
#
# Project      : SMART X MUSIC Telegram Music Bot
# Maintained By : Artist (@elevenyts)
# Brand         : SMART X MUSIC
# Type         : API Based Telegram Music Bot
#
# Bot          : @ArtistApibot
# Channel      : https://t.me/GIRLS_BOYS_DP_STYLISH
# Owner         : @SMART_OPll
#
# Unauthorized copying, modification, or redistribution
# of this source code without permission is prohibited.
# ==========================================================

from os import getenv

from pyrogram import enums, errors, filters, types
from pyrogram.enums import ButtonStyle, ChatMemberStatus
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from ArtistMusic import app, config, db, lang
from ArtistMusic.helpers import buttons, utils

# NEXTGRAM rich-message integration. The regular Telegram reply remains the
# fallback when the installed client/API does not support native rich messages.
try:
    from nextgram import RICH_AVAILABLE, rich_send, rich_heading, rich_kv_table, rich_note, rich_esc
except Exception:
    RICH_AVAILABLE = False
    rich_send = rich_heading = rich_kv_table = rich_note = rich_esc = None


async def _send_nextgram_start(message, text, markup):
    """Send the Naira start screen using Nextgram when supported."""
    if not RICH_AVAILABLE or not rich_send:
        return False
    user = rich_esc(message.from_user.first_name or "there")
    body = (
        rich_heading("Nᴀɪʀᴀ X Mᴜsɪᴄ 🎧", level=2)
        + rich_note("Welcome to your music world, " + user + " ♡")
        + rich_kv_table([
            ("🎵 Music", "Stream & Download"),
            ("🤖 AI", "AI-powered chatting"),
            ("👥 Groups", "Add me to your group"),
            ("👑 Owner", "@SMART_OPll"),
        ])
        + "<p>Choose an option below to continue.</p>"
    )
    await rich_send(
        app,
        message.chat.id,
        body,
        reply_markup=markup,
        reply_to_message_id=message.id,
    )
    return True


# Backup-group membership is checked directly inside /start as a reliable
# fallback to the global message gate.
BACKUP_CHAT_ID = -1003311287403
BACKUP_INVITE_LINK = "https://t.me/+VpPYIq8Fvwg5MGQ0"
BACKUP_PROMPT_IMAGE = "https://PurviBox.vercel.app/1797239521050.jpg"


async def _backup_membership_ok(user_id: int) -> bool:
    """Allow a member or a user whose backup-group join request is pending."""
    try:
        member = await app.get_chat_member(BACKUP_CHAT_ID, user_id)
        status = member.status
        if status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.OWNER):
            return True
        if status == ChatMemberStatus.RESTRICTED:
            return bool(getattr(member, "is_member", False))
    except Exception:
        pass

    try:
        requests = app.get_chat_join_requests(
            BACKUP_CHAT_ID, limit=100, query=str(user_id)
        )
        async for request in requests:
            requester = getattr(request, "user", None)
            if requester and requester.id == user_id:
                return True
    except Exception:
        pass
    return False


def _backup_join_markup():
    return InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("JOIN BACKUP GROUP", url=BACKUP_INVITE_LINK, style=ButtonStyle.SUCCESS)],
            [InlineKeyboardButton("VERIFY", callback_data="backup_verify", style=ButtonStyle.SUCCESS)],
        ]
    )


@app.on_callback_query(filters.regex("^backup_verify$"))
async def backup_membership_verify(_, query: types.CallbackQuery):
    if not query.from_user:
        return await query.answer("Unable to verify your account.", show_alert=True)

    if await _backup_membership_ok(query.from_user.id):
        await query.answer("✅ Membership verified! Ab /start dobara bhejein.")
        try:
            await query.message.delete()
        except Exception:
            pass
        return

    await query.answer(
        "❌ Backup group join nahi hua. JOIN karein, phir VERIFY dabayein.",
        show_alert=True,
    )


@app.on_message(filters.command(["help"]) & filters.private & ~app.bl_users)
@lang.language()
async def _help(_, m: types.Message):
    """Handle /help command in private chats - shows help menu with image."""
    try:
        await m.delete()
    except Exception:
        pass

    try:
        await utils.reply(
            m,
            photo=config.START_IMG,
            caption=m.lang["help_menu"],
            reply_markup=buttons.help_markup(m.lang),
            quote=True,
        )
    except Exception:
        await utils.reply(
            m,
            text=m.lang["help_menu"],
            reply_markup=buttons.help_markup(m.lang),
            quote=True,
        )


@app.on_message(filters.command(["start"]))
@lang.language()
async def start(_, message: types.Message):
    """Handle /start command."""
    if message.chat.type != enums.ChatType.PRIVATE:
        try:
            await message.delete()
        except Exception:
            pass

    if not message.from_user:
        return

    # Only users not already stored in MongoDB are subject to the new-user gate.
    if await db.get_backup_gate_enabled() and not await db.is_user(message.from_user.id) and not await _backup_membership_ok(message.from_user.id):
        return await message.reply_photo(
            photo=BACKUP_PROMPT_IMAGE,
            caption=(
                "<b>🔒 BACKUP GROUP JOIN REQUIRED</b>\n\n"
                "Is group mein messages bhejne ke liye pehle hamare Backup Group "
                "mein Join Request bhejein. 💙\n\n"
                "📩 Request bhejne ke baad VERIFY button dabayein.\n\n"
                "✅ Request submit hote hi aap is group mein messages bhej sakenge."
            ),
            reply_markup=_backup_join_markup(),
        )

    if message.from_user.id in app.bl_users and message.from_user.id not in db.notified:
        return await message.reply_text(message.lang["bl_user_notify"])

    if len(message.command) > 1 and message.command[1] == "help":
        return await _help(_, message)

    private = message.chat.type == enums.ChatType.PRIVATE

    _text = (
        message.lang["start_pm"].format(message.from_user.first_name, app.name)
        if private
        else message.lang["start_gp"].format(app.name)
    )
    key = buttons.start_key(message.lang, private)
    start_image = getenv(
        "START_IMAGE", "https://PurviBox.vercel.app/1797239784988.jpg"
    ).strip()

    sent_rich = False
    if private:
        try:
            sent_rich = await _send_nextgram_start(message, _text, key)
        except Exception as exc:
            # Keep the existing welcome flow reliable if Telegram rejects a
            # rich-message entity or the client build lacks Bot API support.
            from ArtistMusic import logger
            logger.warning("Nextgram /start fallback: %s", exc)

    if not sent_rich:
        try:
            await utils.reply(
                message,
                photo=start_image,
                caption=_text,
                reply_markup=key,
                quote=not private,
            )
        except errors.ChatSendPhotosForbidden:
            try:
                await utils.reply(
                    message,
                    text=_text,
                    reply_markup=key,
                    quote=not private,
                )
            except Exception:
                pass
        except Exception:
            pass

    if private:
        if await db.is_user(message.from_user.id):
            return
        await utils.send_log(message)
        return await db.add_user(message.from_user.id)


@app.on_message(filters.command(["playmode", "settings"]) & filters.group & ~app.bl_users)
@lang.language()
async def settings(_, message: types.Message):
    """Handle /playmode or /settings command - show group settings."""
    try:
        await message.delete()
    except Exception:
        pass

    admin_only = await db.get_play_mode(message.chat.id)
    force_admin = await db.get_force_mode(message.chat.id)
    _language = "en"
    await utils.safe_text(
        message,
        message.lang["start_settings"].format(message.chat.title),
        reply_markup=buttons.settings_markup(
            message.lang, admin_only, force_admin, _language, message.chat.id
        ),
        quote=True,
    )


@app.on_message(filters.new_chat_members, group=7)
@lang.language()
async def _new_member(_, message: types.Message):
    """Handle new member events - detect when bot is added to groups."""
    if message.chat.type != enums.ChatType.SUPERGROUP:
        return await message.chat.leave()

    for member in message.new_chat_members:
        if member.id == app.id:
            if await db.is_chat(message.chat.id):
                return
            await db.add_chat(message.chat.id)
