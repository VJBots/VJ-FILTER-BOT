# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

"""Shared helpers for the Extra plugins: HTTP session, asking the user, progress bar."""

import asyncio
import logging
import time

import aiohttp
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from bg import spawn, Capped
from database.users_chats_db import db
from Script import script

logger = logging.getLogger(__name__)

_session = None
_last_edit = Capped(500)
CANCELLED = set()  # (chat_id, status message id) of transfers the user cancelled
CANCEL_MARKUP = InlineKeyboardMarkup([[InlineKeyboardButton("✖️ 𝙲𝙰𝙽𝙲𝙴𝙻 ✖️", callback_data="cancel")]])


def http() -> aiohttp.ClientSession:
    """One pooled session for every request (much faster than a new connection each time)."""
    global _session
    if _session is None or _session.closed:
        _session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=90),
                                          headers={"User-Agent": "Mozilla/5.0 (compatible; VJBot/1.0)"})
    return _session


async def ask(client, message, text, timeout=120):
    """Ask in this chat and wait for the same user's answer. None on timeout or /cancel."""
    try:
        reply = await client.ask(message.chat.id, text, timeout=timeout,
                                 user_id=message.from_user.id if message.from_user else None)
    except Exception as e:
        logger.info("No answer: %r", e)
        await message.reply_text("**Timed out. Send the command again.**")
        return None
    if reply.text and reply.text.startswith("/"):
        if reply.text.startswith("/cancel"):
            await reply.reply_text("**Cancelled.**")
        return None
    return reply


def arg_or_reply(message):
    """Text typed after the command, else the text of the replied message."""
    if message.text and len(parts := message.text.split(None, 1)) > 1:
        return parts[1].strip()
    reply = message.reply_to_message
    return (reply.text or reply.caption) if reply else None


async def ensure_user(user):
    if not await db.is_user_exist(user.id):
        await db.add_user(user.id, user.first_name)


async def _edit(message, text):
    try:
        await message.edit_text(text, reply_markup=CANCEL_MARKUP)
    except Exception as e:
        logger.debug("Progress edit skipped: %s", e)


async def progress_for_pyrogram(current, total, ud_type, message, start, client=None):
    key = (message.chat.id, message.id)
    if key in CANCELLED and client:
        client.stop_transmission()
    now = time.time()
    if not total or current >= total or now - _last_edit.get(key, start) < 4:
        return
    _last_edit[key] = now
    speed = current / max(now - start, 0.001)
    percentage = current * 100 / total
    filled = int(percentage // 5)
    eta = TimeFormatter((total - current) / speed * 1000) if speed else ""
    bar = "█" * filled + "░" * (20 - filled) + script.PROGRESS_BAR.format(
        round(percentage, 2), humanbytes(current), humanbytes(total), humanbytes(speed), eta or "0 s")
    spawn(_edit(message, f"{ud_type}\n\n{bar}"))  # edit in the background so the transfer never waits


def humanbytes(size):
    if not size:
        return "0 B"
    units = ("B", "KB", "MB", "GB", "TB")
    n = 0
    while size >= 1024 and n < len(units) - 1:
        size /= 1024
        n += 1
    return f"{round(size, 2)} {units[n]}"


def TimeFormatter(milliseconds) -> str:
    seconds = int(milliseconds) // 1000
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    days, hours = divmod(hours, 24)
    parts = ((days, "d"), (hours, "h"), (minutes, "m"), (seconds, "s"))
    return ", ".join(f"{v}{u}" for v, u in parts if v)


def convert(seconds):
    hours, rest = divmod(int(seconds), 3600)
    minutes, seconds = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{seconds:02d}"
