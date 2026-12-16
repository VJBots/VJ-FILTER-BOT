# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
"""Bot side of streaming: the "Stream / Download" button and the /stream command."""

import asyncio
import html
import logging

from kurigram_compat import NO_PREVIEW
from pyrogram import filters
from pyrogram.errors import FloodWait
from pyrogram.handlers import CallbackQueryHandler, MessageHandler
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from info import STREAM_MODE, LOG_CHANNEL, STREAM_URL
from TechVJ.files import build_links, get_media_from_message, humanbytes, resolve_name, get_media_kind

logger = logging.getLogger(__name__)

STREAMABLE = ("video", "document", "audio", "animation")


def stream_button(message=None):
    """Keyboard to attach under a file. None when streaming is off or the media can't be streamed.

    The button carries no file_id (Telegram limits callback data to 64 bytes):
    the file is read from the message the button is attached to.
    """
    if not STREAM_MODE or (message is not None and get_media_kind(message) not in STREAMABLE):
        return None
    return InlineKeyboardMarkup([[InlineKeyboardButton("▶️ Stream / Download", callback_data="stream")]])


def link_buttons(watch: str, download: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("▶️ Watch", url=watch),
        InlineKeyboardButton("⬇️ Download", url=download),
    ]])


async def make_links(client, message):
    """Copy the file into LOG_CHANNEL and return its (watch, download) links."""
    file_id = get_media_from_message(message).file_id
    try:
        log_msg = await client.send_cached_media(chat_id=LOG_CHANNEL, file_id=file_id)
    except FloodWait as e:
        await asyncio.sleep(e.value)
        log_msg = await client.send_cached_media(chat_id=LOG_CHANNEL, file_id=file_id)
    return build_links(log_msg)


async def on_stream_button(client, query):
    message = query.message
    if get_media_kind(message) not in STREAMABLE:
        await query.answer("This message has no file to stream.", show_alert=True)
    elif not STREAM_URL:
        await query.answer("Links are not set up yet: the bot owner must set STREAM_URL.", show_alert=True)
    else:
        await query.answer("Creating your links…")
        try:
            await message.edit_reply_markup(link_buttons(*await make_links(client, message)))
        except Exception:
            logger.exception("Could not create stream links")
            await message.reply_text("❌ Couldn't create the links. Please try again in a moment.")
    query.stop_propagation()  # keep the catch-all callback handler away


async def stream_command(client, message):
    if not STREAM_MODE:
        return
    if not STREAM_URL:
        return await message.reply("Links are not set up yet: the bot owner must set <code>STREAM_URL</code>.")

    target = message.reply_to_message
    if not target or get_media_kind(target) not in STREAMABLE:
        try:
            target = await client.ask(
                message.chat.id, "📎 Send me a video, audio or document.\n/cancel to stop.", timeout=120
            )
        except Exception:  # listener timed out
            return await message.reply("⏱ Timed out. Send /stream again.")
        if (target.text or "").lower().startswith("/cancel"):
            return await message.reply("Cancelled.")
        if get_media_kind(target) not in STREAMABLE:
            return await message.reply("⚠️ Please send a video, audio or document.")

    try:
        watch, download = await make_links(client, target)
    except Exception:
        logger.exception("Could not create stream links")
        return await message.reply("❌ Couldn't create the links. Check that the bot is admin in the log channel.")

    media = get_media_from_message(target)
    name = resolve_name(media, get_media_kind(target))
    await message.reply_text(
        f"✅ <b>{html.escape(name)}</b>\n{humanbytes(media.file_size)}\n\n<code>{html.escape(download)}</code>",
        quote=True,
        link_preview_options=NO_PREVIEW,
        reply_markup=link_buttons(watch, download),
    )


def register_stream(app) -> None:
    """Group -1 so no other handler can swallow these."""
    app.add_handler(MessageHandler(stream_command, filters.private & filters.command("stream")), group=-1)
    # the second pattern keeps buttons that were sent before this update working
    app.add_handler(CallbackQueryHandler(on_stream_button, filters.regex(r"^(stream$|generate_stream_link:)")), group=-1)
