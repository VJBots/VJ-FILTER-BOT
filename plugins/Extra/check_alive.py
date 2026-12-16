# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import time

from pyrogram import Client, filters

CMD = ["/", "."]


@Client.on_message(filters.command("alive", CMD))
async def check_alive(_, message):
    await message.reply_text("**You are very lucky 🤞 I am alive ❤️ Press /start to use me**")


@Client.on_message(filters.command("ping", CMD))
async def ping(_, message):
    start = time.perf_counter()
    reply = await message.reply_text("...")
    await reply.edit_text(f"Pong!\n{(time.perf_counter() - start) * 1000:.3f} ms")
