# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
"""File metadata, links, HTTP range maths and errors used by streaming / downloading."""

import mimetypes
import re
import unicodedata
from typing import Any, Optional, Tuple
from urllib.parse import quote

from pyrogram import Client
from pyrogram.file_id import FileId
from pyrogram.types import Message

from info import STREAM_URL


class InvalidHash(Exception):
    message = "This link is invalid or has been tampered with."


class FIleNotFound(Exception):
    message = "This file was not found. It may have been deleted."


class RangeNotSatisfiable(Exception):
    message = "Requested range not satisfiable."


CHUNK_SIZE = 1024 * 1024  # Telegram upload.GetFile limit


# ------------------------------------------------------------------ text
def humanbytes(size) -> str:
    """1536 -> '1.50 KiB'. Returns '' for empty / invalid sizes."""
    try:
        size = float(size)
    except (TypeError, ValueError):
        return ""
    if size <= 0:
        return ""
    units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")
    n = 0
    while size >= 1024 and n < len(units) - 1:
        size /= 1024
        n += 1
    return f"{int(size)} B" if n == 0 else f"{size:.2f} {units[n]}"


def content_disposition(kind: str, name: str) -> str:
    """RFC 6266 header that survives unicode, quotes and emoji in file names."""
    clean = re.sub(r"[\x00-\x1f\x7f/\\]", "_", name).strip() or "file"
    ascii_name = unicodedata.normalize("NFKD", clean).encode("ascii", "ignore").decode()
    ascii_name = re.sub(r'["%;]', "_", ascii_name).strip() or "file"
    return f"{kind}; filename=\"{ascii_name}\"; filename*=UTF-8''{quote(clean, safe='')}"


# ------------------------------------------------------------------ HTTP range
_RANGE_RE = re.compile(r"^\s*bytes\s*=\s*(\d*)\s*-\s*(\d*)\s*(?:,.*)?$", re.I)


def parse_range(header: Optional[str], file_size: int) -> Optional[Tuple[int, int]]:
    """Parse a Range header into an inclusive (start, end) pair.

    None  -> no (valid) Range header: serve the whole file
    raises RangeNotSatisfiable when the range lies outside the file.
    Only the first range of a multi-range request is served (allowed by RFC 9110).
    """
    if not header:
        return None
    m = _RANGE_RE.match(header)
    if not m:
        return None
    first, last = m.group(1), m.group(2)
    if first == "" and last == "":
        return None
    if file_size <= 0:
        raise RangeNotSatisfiable
    if first == "":  # suffix range: last N bytes
        n = int(last)
        if n == 0:
            raise RangeNotSatisfiable
        return max(file_size - n, 0), file_size - 1
    start = int(first)
    end = int(last) if last != "" else file_size - 1
    if last != "" and end < start:
        return None
    if start >= file_size:
        raise RangeNotSatisfiable
    return start, min(end, file_size - 1)


def chunk_plan(start: int, end: int, chunk_size: int = CHUNK_SIZE):
    """(offset, first_part_cut, last_part_cut, part_count) for an inclusive byte range."""
    offset = start - (start % chunk_size)
    first_part_cut = start - offset
    last_part_cut = (end % chunk_size) + 1
    part_count = (end // chunk_size) - (offset // chunk_size) + 1
    return offset, first_part_cut, last_part_cut, part_count


# ------------------------------------------------------------------ Telegram media
MEDIA_TYPES = (
    "audio",
    "document",
    "photo",
    "sticker",
    "animation",
    "video",
    "voice",
    "video_note",
)

# Fallback extension / mime when Telegram does not send a file name or mime type.
_DEFAULT_EXT = {
    "video": ".mp4",
    "video_note": ".mp4",
    "animation": ".mp4",
    "audio": ".mp3",
    "voice": ".ogg",
    "photo": ".jpg",
    "sticker": ".webp",
    "document": "",
}
_DEFAULT_MIME = {
    "video": "video/mp4",
    "video_note": "video/mp4",
    "animation": "video/mp4",
    "audio": "audio/mpeg",
    "voice": "audio/ogg",
    "photo": "image/jpeg",
    "sticker": "image/webp",
    "document": "application/octet-stream",
}


def get_media_from_message(message: "Message") -> Any:
    for attr in MEDIA_TYPES:
        media = getattr(message, attr, None)
        if media:
            return media


def get_media_kind(message: "Message") -> Optional[str]:
    for attr in MEDIA_TYPES:
        if getattr(message, attr, None):
            return attr


def resolve_mime(media: Any, kind: str = "document", file_name: str = "") -> str:
    """Always returns a usable mime type."""
    mime = getattr(media, "mime_type", None)
    if mime:
        return mime
    if file_name:
        guessed = mimetypes.guess_type(file_name)[0]
        if guessed:
            return guessed
    return _DEFAULT_MIME.get(kind, "application/octet-stream")


def resolve_name(media: Any, kind: str = "document") -> str:
    """Always returns a non-empty file name (videos/photos often have none)."""
    name = getattr(media, "file_name", None)
    if name:
        return str(name)
    unique = (getattr(media, "file_unique_id", "") or "file")[:8]
    mime = getattr(media, "mime_type", None)
    ext = (mimetypes.guess_extension(mime) if mime else None) or _DEFAULT_EXT.get(kind, "")
    return f"{kind}_{unique}{ext}"


async def get_file_ids(client: Client, chat_id: int, id: int) -> Optional[FileId]:
    message = await client.get_messages(chat_id, id)
    if not message or message.empty:
        raise FIleNotFound
    media = get_media_from_message(message)
    if not media:
        raise FIleNotFound
    kind = get_media_kind(message)
    file_id = FileId.decode(media.file_id)
    name = resolve_name(media, kind)
    setattr(file_id, "file_size", getattr(media, "file_size", 0) or 0)
    setattr(file_id, "mime_type", resolve_mime(media, kind, name))
    setattr(file_id, "file_name", name)
    setattr(file_id, "unique_id", media.file_unique_id)
    return file_id


def build_links(log_msg: Message) -> Tuple[str, str]:
    """(watch_url, download_url) for a message stored in LOG_CHANNEL."""
    media = get_media_from_message(log_msg)
    name = quote(resolve_name(media, get_media_kind(log_msg)), safe="")
    tail = f"{log_msg.id}/{name}?hash={media.file_unique_id[:6]}"
    return f"{STREAM_URL}watch/{tail}", f"{STREAM_URL}{tail}"
