# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os
import tempfile
from urllib.parse import quote

import aiohttp
from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from plugins.Extra.utils import ask, http

UPLOAD_URL = "https://envs.sh"
MAX_SIZE = 5 * 1024 * 1024


async def upload(path):
    with open(path, "rb") as f:
        form = aiohttp.FormData()
        form.add_field("file", f, filename=os.path.basename(path))
        async with http().post(UPLOAD_URL, data=form) as r:
            r.raise_for_status()
            return (await r.text()).strip()


@Client.on_message(filters.command("telegraph") & filters.private)
async def telegraph_upload(bot, message):
    source = message.reply_to_message
    if not (source and source.media):
        source = await ask(bot, message, "Now Send Me Your Photo Or Video Under 5MB To Get Media Link.")
    if not source:
        return
    media = getattr(source, source.media.value, None) if source.media else None
    size = getattr(media, "file_size", None)
    if size is None:
        return await message.reply_text("**Only Media Supported.**")
    if size > MAX_SIZE:
        return await message.reply_text("**File must be under 5MB.**")
    status = await message.reply_text("<b>ᴜᴘʟᴏᴀᴅɪɴɢ...</b>")
    try:
        with tempfile.TemporaryDirectory() as folder:
            url = await upload(await source.download(file_name=folder + "/"))
        if not url.startswith("http"):
            raise ValueError("the upload host returned no link")
    except Exception as e:
        return await status.edit_text(f"**Upload failed: {e}**")
    await status.edit_text(
        f"<b>Link :-</b>\n\n<code>{url}</code>",
        link_preview_options=NO_PREVIEW,
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("Open Link", url=url),
            InlineKeyboardButton("Share Link", url=f"https://telegram.me/share/url?url={quote(url)}"),
        ], [InlineKeyboardButton("✗ Close ✗", callback_data="close_data")]]))
