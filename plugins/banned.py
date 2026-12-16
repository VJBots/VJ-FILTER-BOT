# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

from pyrogram import Client, filters
from utils import temp
from pyrogram.types import Message
from database.users_chats_db import db
from pyrogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from info import SUPPORT_CHAT

async def banned_users(_, client, message: Message):
    return message.from_user is not None and message.from_user.id in temp.BANNED_USERS

banned_user = filters.create(banned_users)

async def disabled_chat(_, client, message: Message):
    return message.chat.id in temp.BANNED_CHATS

disabled_group=filters.create(disabled_chat)


@Client.on_message(filters.private & banned_user & filters.incoming, group=-5)
async def ban_reply(bot, message):
    ban = await db.get_ban_status(message.from_user.id)
    try:
        await message.reply(f'Sorry Dude, You are Banned to use Me. \nBan Reason: {ban["ban_reason"]}')
    finally:
        message.stop_propagation()  # banned users must not reach any other command

@Client.on_message(filters.group & disabled_group & filters.incoming, group=-5)
async def grp_bd(bot, message):
    try:
        buttons = [[
            InlineKeyboardButton('Support', url=f'https://t.me/{SUPPORT_CHAT}')
        ]]
        reply_markup=InlineKeyboardMarkup(buttons)
        vazha = await db.get_chat(message.chat.id)
        k = await message.reply(
            text=f"CHAT NOT ALLOWED 🐞\n\nMy admins has restricted me from working here ! If you want to know more about it contact support..\nReason : <code>{(vazha or {}).get('reason') or 'Not given'}</code>.",
            reply_markup=reply_markup)
        try:
            await k.pin()
        except:
            pass
        await bot.leave_chat(message.chat.id)
    finally:
        message.stop_propagation()
