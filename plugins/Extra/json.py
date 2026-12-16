# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os
from html import escape
from io import BytesIO

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

CLOSE = InlineKeyboardMarkup([[InlineKeyboardButton("𝙲𝙻𝙾𝚂𝙴", callback_data="close_data")]])


def memory_file(text, name):
    """A file built in RAM: nothing is written to (or deleted from) the bot's folder."""
    file = BytesIO(text.encode("utf-8"))
    file.name = name
    return file


@Client.on_message(filters.command(["json", "js"]))
async def jsonify(_, message):
    text = str(message.reply_to_message or message)
    safe = escape(text, quote=False)
    if len(safe) < 4000:
        return await message.reply_text(f"<code>{safe}</code>", reply_markup=CLOSE, quote=True)
    await message.reply_document(memory_file(text, f"json_{message.id}.txt"),
                                 disable_notification=True, quote=True, reply_markup=CLOSE)


@Client.on_message(filters.command("written"))
async def create_file(_, message):
    reply = message.reply_to_message
    content = (reply.text or reply.caption) if reply else None
    if not content or len(message.command) < 2:
        return await message.reply_text("Reply to a text message with <code>/written filename.ext</code>")
    name = os.path.basename(message.text.split(None, 1)[1].strip())[:60]
    if name in ("", ".", ".."):
        return await message.reply_text("Give me a valid file name.")
    await message.reply_document(memory_file(str(content), name), caption="out put file")
