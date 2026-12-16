# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

from pyrogram import Client, filters
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup

CLONE_HELP_TXT = """<b>How to use this bot</b>

Type a movie or series name and I send the files.

/start - home screen
/stats - number of files and users

<b>Owner only</b>
/settings - set your shortlink and other options
/reset - go back to default settings
/broadcast - send a message to all your users"""


@Client.on_message(filters.command("help") & filters.private & filters.incoming)
async def clone_help(client, message):
    await message.reply_text(CLONE_HELP_TXT, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("🔍 About", callback_data="about"),
        InlineKeyboardButton("🏡 Home", callback_data="start"),
    ]]))
