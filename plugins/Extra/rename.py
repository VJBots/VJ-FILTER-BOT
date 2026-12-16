# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from html import escape

import humanize
from pyrogram import Client, filters, enums

from info import RENAME_MODE
from plugins.Extra.rename_filedetect import refunc
from plugins.Extra.utils import ask

SUPPORTED = (enums.MessageMediaType.VIDEO, enums.MessageMediaType.DOCUMENT, enums.MessageMediaType.AUDIO)


@Client.on_message(filters.command("rename") & filters.private)
async def rename_start(client, message):
    if not RENAME_MODE:
        return
    source = message.reply_to_message
    if not (source and source.media in SUPPORTED):
        source = await ask(client, message, "**Now send me your file/video/audio to rename.**")
    if not source:
        return
    if source.media not in SUPPORTED:
        return await message.reply_text("**Please send a video, audio or document.**")
    media = getattr(source, source.media.value)
    answer = await ask(client, message,
                       f"<b>𝙿𝚕𝚎𝚊𝚜𝚎 𝙴𝚗𝚝𝚎𝚛 𝙽𝚎𝚠 𝙵𝚒𝚕𝚎𝙽𝚊𝚖𝚎...</b>\n\n"
                       f"<b>Original File Name</b> :- <code>{escape(media.file_name or 'unknown')}</code>\n\n"
                       f"<b>Original File Size</b> :- <code>{humanize.naturalsize(media.file_size)}</code>")
    if not answer:
        return
    if not answer.text:
        return await message.reply_text("**Please send the new file name as text.**")
    await refunc(client, message, answer.text, source)
