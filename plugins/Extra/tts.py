# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import logging
from io import BytesIO

from gtts import gTTS
from gtts.lang import tts_langs
from pyrogram import Client, filters

from plugins.Extra.utils import ask, arg_or_reply

logger = logging.getLogger(__name__)
LANGS = set(tts_langs())
MAX_CHARS = 3000

# (first, last, language): the language is guessed from the script of the text. This needs no
# network call, so it is instant and cannot fail like the old googletrans lookup did.
SCRIPTS = (
    (0x0900, 0x097F, "hi"), (0x0980, 0x09FF, "bn"), (0x0A00, 0x0A7F, "pa"), (0x0A80, 0x0AFF, "gu"),
    (0x0B80, 0x0BFF, "ta"), (0x0C00, 0x0C7F, "te"), (0x0C80, 0x0CFF, "kn"), (0x0D00, 0x0D7F, "ml"),
    (0x0E00, 0x0E7F, "th"), (0x0590, 0x05FF, "iw"), (0x0600, 0x06FF, "ar"), (0x0370, 0x03FF, "el"),
    (0x0400, 0x04FF, "ru"), (0x3040, 0x30FF, "ja"), (0xAC00, 0xD7AF, "ko"), (0x4E00, 0x9FFF, "zh-CN"),
)


def detect(text):
    counts = {}
    for ch in text:
        code = ord(ch)
        for low, high, lang in SCRIPTS:
            if low <= code <= high:
                counts[lang] = counts.get(lang, 0) + 1
                break
    if counts.get("ja"):  # Japanese text mixes kana with Chinese characters
        return "ja"
    lang = max(counts, key=counts.get) if counts else "en"
    return lang if lang in LANGS else "en"


def make_audio(text):
    lang = detect(text)
    audio = BytesIO()
    gTTS(text, lang=lang).write_to_fp(audio)
    audio.name = f"{lang}.mp3"
    audio.seek(0)
    return audio


@Client.on_message(filters.command("tts"))
async def text_to_speech(bot, message):
    text = arg_or_reply(message)
    target = message
    if not text:
        target = await ask(bot, message, "Now send me your text.")
        if not target:
            return
        text = target.text
    if not text:
        return await target.reply_text("Send me only text Buddy.")
    if len(text) > MAX_CHARS:
        return await target.reply_text(f"**Text is too long (max {MAX_CHARS} characters).**")
    status = await target.reply_text("Processing")
    try:
        await target.reply_audio(await asyncio.to_thread(make_audio, text))
        await status.delete()
    except Exception as e:
        logger.exception("TTS failed")
        await status.edit_text(f"Error: {e}")
