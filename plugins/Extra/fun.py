# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import random

from pyrogram import Client, filters

FULLWIDTH = {c: c + 0xFEE0 for c in range(0x21, 0x7F)} | {0x20: 0x3000}
DICE = {"throw": "🎯", "dart": "🎯", "roll": "🎲", "dice": "🎲",
        "luck": "🎰", "cownd": "🎰", "goal": "⚽", "shoot": "⚽"}
RUN_STRINGS = (
    "A broken of a demeanly filled with darkness. Why have you come to remind it ",
    "We have become the lives to be the underwater to the underwater that we do not know.",
    "You want the bad call ... but you need good thunder ....",
    "Oh Bloody Grama Virtues!",
    "Sea MUGGie I Am Going to Pay The Bill.",
    "Want with me!",
    "You are not a male chaff !!",
    "I locked it, and the good beach is done by the good beach.",
    "Kindi ... Kindi ...!",
    "Giving the stems and then showing one and show the ISI Mark",
    "Dayveyeese, Kingfisher ... Childe ...!.",
    "You have made your father for half of the midnight?",
    "This is the King of our work.",
    "I'm fetts to feed ....",
    "Mumak is every Bearby Kachyo ...",
    "Oh it moves it .... When we moves it ...",
    "The self of carpenter is the virtue of a carpenter.",
    "Why not to feel this intelligence in Da Vijaya ...!",
    "Where was this time ....",
    "Save me only ....",
    "I know his father's name is Bhavaniami ....",
    "Da Dasa ...",
    "Uppukam's English Salt Mongo Tree .....",
    "Children ..",
    "Your father to Paul ....",
    "Car Engine Out Completely .....",
    "This is the eye or magnety ...",
    "Before falling in the 4th pegging, I will arrive there.",
    "The drunk rains and wast ....",
    "To tell me I love Yo ....",
    "No, the Meenaka of Verbapur is not ....",
)


@Client.on_message(filters.command("ae"))
async def aesthetic(client, message):
    text = " ".join(message.command[1:])
    await message.reply_text(text.translate(FULLWIDTH) if text else "Usage: <code>/ae your text</code>")


@Client.on_message(filters.command(list(DICE)))
async def dice(client, message):
    target = message.reply_to_message or message
    await target.reply_dice(emoji=DICE[message.command[0].lower()], quote=True, disable_notification=True)


@Client.on_message(filters.command("runs"))
async def runs(client, message):
    await (message.reply_to_message or message).reply_text(random.choice(RUN_STRINGS))
