# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import mimetypes
import os
import re
from html import escape

from pyrogram import enums
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

KNOWN = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".mp3", ".m4a", ".flac", ".wav",
         ".ogg", ".pdf", ".zip", ".rar", ".7z", ".apk", ".txt", ".srt"}


def new_filename(old_name, mime_type, typed):
    """Keep the original extension and keep dots such as 'Movie.2024.1080p'."""
    ext = os.path.splitext(old_name or "")[1] or mimetypes.guess_extension(mime_type or "") or ""
    base = re.sub(r'[\\/:*?"<>|\n\r\t]', " ", typed).strip(" .")
    stem, typed_ext = os.path.splitext(base)
    if typed_ext.lower() in KNOWN or (ext and typed_ext.lower() == ext.lower()):
        base = stem
    base = base.strip(" .")[:150 - len(ext)]
    return base + ext if base and ext else None


async def refunc(client, message, typed, source):
    media = getattr(source, source.media.value)
    name = new_filename(media.file_name, media.mime_type, typed)
    if not name:
        return await message.reply_text("**Error** : Invalid file name or unknown file type")
    buttons = [InlineKeyboardButton("📁 Document", callback_data="upload_document")]
    kind = (media.mime_type or "").split("/")[0]
    if kind == "video":
        buttons.append(InlineKeyboardButton("🎥 Video", callback_data="upload_video"))
    elif kind == "audio":
        buttons.append(InlineKeyboardButton("🎵 audio", callback_data="upload_audio"))
    await message.reply_text(
        f"<b>Select the output file type</b>\n<b>🎞New Name</b> :- <code>{escape(name)}</code>",
        reply_to_message_id=source.id, parse_mode=enums.ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup([buttons]))
