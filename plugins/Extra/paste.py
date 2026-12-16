# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import os

from kurigram_compat import NO_PREVIEW
from pyrogram import Client, filters

from plugins.Extra.utils import http, arg_or_reply

SITE = "https://pasty.lus.pm"
MAX_SIZE = 1024 * 1024


@Client.on_message(filters.command(["tgpaste", "pasty", "paste"]))
async def pasty(client, message):
    content, ext = arg_or_reply(message), "txt"
    reply = message.reply_to_message
    document = reply.document if reply and len(message.command) == 1 else None
    if not content and not document:
        return await message.reply_text("Sorry, no input. Reply to a text or use <code>/paste your text</code>")
    if document and (document.file_size or 0) > MAX_SIZE:
        return await message.reply_text("**File must be under 1MB.**")
    status = await message.reply_text("`Please wait...`")
    try:
        if document:
            data = await reply.download(in_memory=True)
            content = data.getvalue().decode("utf-8", "ignore")
            ext = os.path.splitext(document.file_name or "")[1].lstrip(".") or "txt"
        async with http().post(f"{SITE}/api/v1/pastes", json={"content": content}) as r:
            r.raise_for_status()
            paste_id = (await r.json(content_type=None))["id"]
    except Exception as e:
        return await status.edit_text(f"`Paste failed: {e}`")
    await status.edit_text(
        f"**Successfully Paste to Pasty**\n\n**Link:** • [Click here]({SITE}/{paste_id}.{ext})\n\n"
        f"**Raw Link:** • [Click here]({SITE}/{paste_id}/raw)",
        link_preview_options=NO_PREVIEW)
