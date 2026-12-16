# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import logging
import os
import tempfile
import time

import humanize
from hachoir.metadata import extractMetadata
from hachoir.parser import createParser
from PIL import Image
from pyrogram import Client, filters

from bg import spawn
from database.users_chats_db import db
from plugins.Extra.utils import progress_for_pyrogram, convert, ensure_user, CANCELLED

logger = logging.getLogger(__name__)
SLOTS = asyncio.Semaphore(3)
_busy = set()


def get_duration(path):
    try:
        parser = createParser(path)
        with parser:
            metadata = extractMetadata(parser)
        return int(metadata.get("duration").total_seconds()) if metadata and metadata.has("duration") else 0
    except Exception:
        return 0


def shrink(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
    image.thumbnail((320, 320))
    image.save(path, "JPEG")


@Client.on_callback_query(filters.regex(r"^cancel$"))
async def cancel(bot, query):
    key = (query.message.chat.id, query.message.id)
    if key in _busy:
        CANCELLED.add(key)  # the progress callback stops the transfer
    await query.answer("Cancelled")
    await query.message.delete()


@Client.on_callback_query(filters.regex(r"^upload_(document|video|audio)$"))
async def upload(bot, query):
    status = query.message
    key = (status.chat.id, status.id)
    source = status.reply_to_message
    if not source or not source.media or ":-" not in (status.text or ""):
        return await query.answer("Original file not found, send /rename again.", show_alert=True)
    if key in _busy:
        return await query.answer("Already working on it.")
    _busy.add(key)
    await query.answer()
    name = os.path.basename(status.text.split(":-", 1)[1].strip())
    spawn(process(bot, query.from_user, source, status, query.data.split("_")[1], name, key))


async def process(bot, user, source, status, out_type, name, key):
    try:
        async with SLOTS:
            with tempfile.TemporaryDirectory() as folder:  # own folder per job, always removed
                await run(bot, user, source, status, out_type, name, key, folder)
    except Exception as e:
        logger.exception("Rename failed")
        if key not in CANCELLED:
            await status.edit_text(f"Error: {e}")
    finally:
        _busy.discard(key)
        CANCELLED.discard(key)


async def run(bot, user, source, status, out_type, name, key, folder):
    if key in CANCELLED:
        return
    chat_id = status.chat.id
    media = getattr(source, source.media.value)
    await ensure_user(user)
    await status.edit_text("⚠️__**Please wait...**__\n\n__Downloading file to my server...__")
    path = await bot.download_media(
        source, file_name=f"{folder}/{name}", progress=progress_for_pyrogram,
        progress_args=("**⚠️ Please wait VJ Hack is in processing**", status, time.time(), bot))
    if key in CANCELLED:
        return
    if not path:
        raise RuntimeError("download failed")

    duration = await asyncio.to_thread(get_duration, path)
    template, thumb_id = await asyncio.gather(db.get_caption(chat_id), db.get_thumbnail(chat_id))
    caption = f"**{name}**"
    if template:
        try:
            caption = template.format(filename=name, filesize=humanize.naturalsize(media.file_size),
                                      duration=convert(duration))
        except Exception as e:
            raise ValueError(f"your caption has an unknown keyword ({e})")

    thumb = None
    thumbs = getattr(media, "thumbs", None)
    if thumb_id or thumbs:
        try:
            thumb = await bot.download_media(thumb_id or thumbs[0].file_id, file_name=f"{folder}/thumb.jpg")
            await asyncio.to_thread(shrink, thumb)
        except Exception as e:
            logger.info("No thumbnail: %s", e)
            thumb = None

    await status.edit_text("⚠️__**Please wait...**__\n\n__Processing file upload....__")
    extra = {} if out_type == "document" else {"duration": duration}
    if out_type == "video":
        extra.update(width=getattr(media, "width", 0) or 0, height=getattr(media, "height", 0) or 0)
    send = getattr(bot, f"send_{out_type}")
    await send(chat_id, path, caption=caption, thumb=thumb, progress=progress_for_pyrogram,
               progress_args=("⚠️__**Please wait...**__\n__Processing file upload....__", status, time.time(), bot),
               **extra)
    if key not in CANCELLED:
        await status.delete()
