# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

"""/song and /video. Uses yt-dlp for both searching and downloading."""

import asyncio
import glob
import logging
import re
import tempfile
from html import escape

from PIL import Image
from pyrogram import Client, filters, enums
from yt_dlp import YoutubeDL

from bg import spawn
from info import CHNL_LNK
from plugins.Extra.utils import arg_or_reply, http

logger = logging.getLogger(__name__)
SLOTS = asyncio.Semaphore(3)  # parallel downloads; more would slow every one of them
AUDIO = "bestaudio[ext=m4a]/bestaudio"
VIDEO = "best[height<=720][ext=mp4]/bestvideo[height<=720]+bestaudio/best"


YOUTUBE = re.compile(r"^https?://((www|m|music)\.)?(youtube\.com|youtu\.be)/", re.I)


def download(query, folder, fmt):
    # only YouTube links are opened directly; anything else is searched, so users can't make the server fetch any URL
    target = query if YOUTUBE.match(query) else f"ytsearch1:{query}"
    options = {
        "format": fmt, "outtmpl": f"{folder}/%(id)s.%(ext)s", "noplaylist": True, "quiet": True,
        "no_warnings": True, "geo_bypass": True, "max_filesize": 2000 * 1024 * 1024,
        "concurrent_fragment_downloads": 4, "merge_output_format": "mp4",
    }
    with YoutubeDL(options) as ydl:
        info = ydl.extract_info(target, download=True)
    if "entries" in info:
        info = info["entries"][0]
    files = [f for f in glob.glob(f"{folder}/{info['id']}.*") if not f.endswith((".part", ".jpg"))]
    if not files:
        raise ValueError("file is missing or larger than 2GB")
    return info, files[0]


def shrink(path):
    with Image.open(path) as image:
        image = image.convert("RGB")
    image.thumbnail((320, 320))
    image.save(path, "JPEG")


async def thumbnail(url, folder):
    if not url:
        return None
    path = f"{folder}/thumb.jpg"
    try:
        async with http().get(url) as r:
            r.raise_for_status()
            data = await r.read()
        with open(path, "wb") as f:
            f.write(data)
        await asyncio.to_thread(shrink, path)
        return path
    except Exception as e:
        logger.info("No thumbnail: %s", e)


async def send_media(message, query, is_video):
    status = await message.reply_text(f"<b>🔎 Searching...</b>\n<code>{escape(query)}</code>")
    try:
        async with SLOTS:
            with tempfile.TemporaryDirectory() as folder:  # per request: no clashes, always cleaned
                await status.edit_text("<b>⬇️ Downloading...</b>")
                info, path = await asyncio.to_thread(download, query, folder, VIDEO if is_video else AUDIO)
                thumb = await thumbnail(info.get("thumbnail"), folder)
                title = info.get("title") or "media"
                duration = int(info.get("duration") or 0)
                if is_video:
                    who = message.from_user.mention if message.from_user else "Anonymous"
                    await message.reply_video(
                        path, duration=duration, thumb=thumb, supports_streaming=True,
                        parse_mode=enums.ParseMode.HTML,
                        caption=f'<b>𝚃𝙸𝚃𝙻𝙴 :</b> <a href="{escape(info.get("webpage_url") or "")}">{escape(title)}</a>\n'
                                f"<b>𝚁𝙴𝚀𝚄𝙴𝚂𝚃𝙴𝙳 𝙱𝚈 :</b> {who}")
                else:
                    await message.reply_audio(
                        path, title=title[:60], duration=duration, thumb=thumb, performer="[NETWORKS™]",
                        caption=f"**BY›› [UPDATE]({CHNL_LNK})**")
        await status.delete()
    except Exception as e:
        logger.exception("Download failed")
        await status.edit_text(f"<b>🚫 Download failed</b>\n<code>{escape(str(e)[:500])}</code>")


@Client.on_message(filters.command(["song", "mp3"]) & filters.private)
async def song(client, message):
    query = arg_or_reply(message)
    if not query:
        return await message.reply_text("Example: /song vaa vaathi song")
    spawn(send_media(message, query, is_video=False))  # worker is free immediately


@Client.on_message(filters.command(["video", "mp4"]))
async def video(client, message):
    query = arg_or_reply(message)
    if not query:
        return await message.reply_text("Example: /video link or name")
    spawn(send_media(message, query, is_video=True))
