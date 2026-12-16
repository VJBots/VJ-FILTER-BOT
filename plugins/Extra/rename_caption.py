# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from pyrogram import Client, filters, enums

from database.users_chats_db import db
from info import RENAME_MODE
from plugins.Extra.utils import ask, ensure_user


@Client.on_message(filters.command("set_caption") & filters.private)
async def add_caption(client, message):
    if not RENAME_MODE:
        return
    answer = await ask(client, message,
                       "**__𝙶𝚒𝚟𝚎 𝚖𝚎 𝚊 𝚌𝚊𝚙𝚝𝚒𝚘𝚗 𝚝𝚘 𝚜𝚎𝚝.__\n\nAvailable Filling :-\n📂 File Name: `{filename}`\n\n"
                       "💾 Size: `{filesize}`\n\n⏰ Duration: `{duration}`**")
    if not answer:
        return
    if not answer.text:
        return await message.reply_text("**Please send the caption as text.**")
    try:
        answer.text.format(filename="", filesize="", duration="")
    except Exception:
        return await message.reply_text("**Only {filename}, {filesize} and {duration} can be used.**")
    await ensure_user(message.from_user)
    await db.set_caption(message.from_user.id, caption=str(answer.text))
    await message.reply_text("__**✅ 𝚈𝙾𝚄𝚁 𝙲𝙰𝙿𝚃𝙸𝙾𝙽 𝚂𝚄𝙲𝙲𝙴𝚂𝚂𝙵𝚄𝙻𝙻𝚈 𝚂𝙰𝚅𝙴𝙳**__")


@Client.on_message(filters.command(["del_caption", "see_caption"]) & filters.private)
async def caption_actions(client, message):
    if not RENAME_MODE:
        return
    await ensure_user(message.from_user)
    caption = await db.get_caption(message.from_user.id)
    if not caption:
        return await message.reply_text("😔**Sorry ! No Caption found...**😔")
    if message.command[0].lower() == "del_caption":
        await db.set_caption(message.from_user.id, caption=None)
        return await message.reply_text("**Your Caption deleted successfully**✅️")
    await message.reply_text(f"Your Caption:-\n\n{caption}", parse_mode=enums.ParseMode.DISABLED)
