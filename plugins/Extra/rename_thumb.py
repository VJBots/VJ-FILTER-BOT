# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from pyrogram import Client, filters

from database.users_chats_db import db
from info import RENAME_MODE
from plugins.Extra.utils import ask, ensure_user


@Client.on_message(filters.command("view_thumb") & filters.private)
async def view_thumb(client, message):
    if not RENAME_MODE:
        return
    await ensure_user(message.from_user)
    thumb = await db.get_thumbnail(message.from_user.id)
    if thumb:
        await message.reply_photo(thumb)
    else:
        await message.reply_text("😔 **Sorry! No thumbnail found...** 😔")


@Client.on_message(filters.command("del_thumb") & filters.private)
async def del_thumb(client, message):
    if not RENAME_MODE:
        return
    await ensure_user(message.from_user)
    await db.set_thumbnail(message.from_user.id, file_id=None)
    await message.reply_text("**Thumbnail deleted successfully ✅️**")


@Client.on_message(filters.command("set_thumb") & filters.private)
async def set_thumb(client, message):
    if not RENAME_MODE:
        return
    source = message.reply_to_message
    if not (source and source.photo):
        source = await ask(client, message, "**Send me your thumbnail**")
    if not source:
        return
    if not source.photo:
        return await message.reply_text("**This is not a picture**")
    await ensure_user(message.from_user)
    await db.set_thumbnail(message.from_user.id, file_id=source.photo.file_id)
    await message.reply_text("**Thumbnail saved successfully ✅️**")
