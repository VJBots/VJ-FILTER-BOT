# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from urllib.parse import quote

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from plugins.Extra.utils import ask, arg_or_reply


@Client.on_message(filters.command(["share_text", "share", "sharetext"]))
async def share_text(client, message):
    text = arg_or_reply(message)
    target = message
    if not text:
        target = await ask(client, message, "Now Send me your text.")
        if not target:
            return
        text = target.text or target.caption
    if not text:
        return await target.reply_text("**Only text is supported.**")
    link = f"https://t.me/share/url?url={quote(text)}"
    if len(link) > 3500:
        return await target.reply_text("**Text is too long to share as a link.**")
    await target.reply_text(f"**Here is Your Sharing Text 👇**\n\n{link}",
                            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("♂️ Share", url=link)]]))
