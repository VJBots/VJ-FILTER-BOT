# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import secrets

from pyrogram import Client, filters, enums
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from info import UPDATES_CHANNEL_LINK

CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890!@#$%^&*()_+"
MIN_LEN, MAX_LEN = 4, 64


@Client.on_message(filters.command(["genpassword", "genpw"]))
async def password(bot, message):
    try:
        length = int(message.command[1]) if len(message.command) > 1 else 12
    except ValueError:
        return await message.reply_text("Give a number. Example: <code>/genpw 12</code>")
    if not MIN_LEN <= length <= MAX_LEN:
        return await message.reply_text(f"Length must be between {MIN_LEN} and {MAX_LEN}.")
    value = "".join(secrets.choice(CHARS) for _ in range(length))
    await message.reply_text(
        f"<b>Limit:</b> {length}\n<b>Password:</b> <code>{value.replace('&', '&amp;')}</code>",
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("Update Channel", url=UPDATES_CHANNEL_LINK)]]),
        parse_mode=enums.ParseMode.HTML)
