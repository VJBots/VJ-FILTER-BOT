# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from pyrogram import Client, filters

from plugins.Extra.utils import ask


@Client.on_message(filters.command("stickerid") & filters.private)
async def stickerid(bot, message):
    reply = message.reply_to_message
    if not (reply and reply.sticker):
        reply = await ask(bot, message, "Now Send Me Your Sticker")
    if not reply:
        return
    if not reply.sticker:
        return await reply.reply_text("Oops !! Not a sticker file")
    await reply.reply_text(f"**Sticker ID is**\n`{reply.sticker.file_id}`\n\n"
                           f"**Unique ID is**\n`{reply.sticker.file_unique_id}`")
