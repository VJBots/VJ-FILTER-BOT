# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import logging
import time
from typing import AsyncGenerator, Dict, Tuple, Union

import pyrogram.errors as tg_errors
from pyrogram import Client, utils, raw
from pyrogram.errors import FloodWait
from pyrogram.file_id import FileId, FileType, ThumbnailSource
from pyrogram.session import Session

from info import LOG_CHANNEL
from TechVJ.client import work_loads
from TechVJ.files import FIleNotFound, get_file_ids

logger = logging.getLogger(__name__)

# Telegram answers with these when the stored file reference is too old.
_REF_ERRORS = tuple(
    getattr(tg_errors, name)
    for name in ("FileReferenceExpired", "FileReferenceInvalid", "FileReferenceEmpty")
    if hasattr(tg_errors, name)
)
# Transient network problems: drop the media session and try again.
_NET_ERRORS = (asyncio.TimeoutError, TimeoutError, ConnectionError, OSError)

# Temporary failures on Telegram's side: wait and try again.
_SERVER_ERRORS = tuple(
    getattr(tg_errors, name)
    for name in ("InternalServerError", "ServiceUnavailable")
    if hasattr(tg_errors, name)
)

MAX_RETRIES = 3
MAX_FLOOD_WAIT = 60  # seconds; longer than this and the download is aborted (the client can resume)


class ByteStreamer:
    def __init__(self, client: Client):
        """Streams bytes of Telegram media for one client and caches file properties.

        Modified version of
        <https://github.com/eyaadh/megadlbot_oss/blob/master/mega/telegram/utils/custom_download.py>
        Thanks to Eyaadh <https://github.com/eyaadh>
        """
        self.client: Client = client
        self.cache_ttl = 20 * 60  # file references are refreshed after 20 minutes
        self.cached_file_ids: Dict[int, Tuple[float, FileId]] = {}
        self._cleaner = asyncio.create_task(self.clean_cache())

    # ------------------------------------------------------------------ properties
    async def get_file_properties(self, id: int) -> FileId:
        cached = self.cached_file_ids.get(id)
        if cached and time.monotonic() - cached[0] < self.cache_ttl:
            return cached[1]
        return await self.generate_file_properties(id)

    async def generate_file_properties(self, id: int) -> FileId:
        """(Re)fetches the message and caches its FileId (fresh file_reference)."""
        file_id = await get_file_ids(self.client, LOG_CHANNEL, id)
        if not file_id:
            raise FIleNotFound
        self.cached_file_ids[id] = (time.monotonic(), file_id)
        logger.debug("Cached file properties for message %s", id)
        return file_id

    # ------------------------------------------------------------------ sessions
    async def generate_media_session(self, client: Client, file_id: FileId) -> Session:
        """Returns the media session for the DC that holds the file.

        Kurigram creates, authorises and caches it.
        """
        return await client.get_session(file_id.dc_id, is_media=True)

    async def _drop_media_session(self, dc_id: int) -> None:
        session = getattr(self.client, "media_sessions", {}).pop(dc_id, None)
        if session is not None:
            try:
                await session.stop()
            except Exception:  # the session is already broken, nothing more to do
                pass

    # ------------------------------------------------------------------ location
    @staticmethod
    async def get_location(file_id: FileId) -> Union[
        raw.types.InputPhotoFileLocation,
        raw.types.InputDocumentFileLocation,
        raw.types.InputPeerPhotoFileLocation,
    ]:
        file_type = file_id.file_type

        if file_type == FileType.CHAT_PHOTO:
            if file_id.chat_id > 0:
                peer = raw.types.InputPeerUser(
                    user_id=file_id.chat_id, access_hash=file_id.chat_access_hash
                )
            else:
                if file_id.chat_access_hash == 0:
                    peer = raw.types.InputPeerChat(chat_id=-file_id.chat_id)
                else:
                    peer = raw.types.InputPeerChannel(
                        channel_id=utils.get_channel_id(file_id.chat_id),
                        access_hash=file_id.chat_access_hash,
                    )

            location = raw.types.InputPeerPhotoFileLocation(
                peer=peer,
                volume_id=file_id.volume_id,
                local_id=file_id.local_id,
                big=file_id.thumbnail_source == ThumbnailSource.CHAT_PHOTO_BIG,
            )
        elif file_type == FileType.PHOTO:
            location = raw.types.InputPhotoFileLocation(
                id=file_id.media_id,
                access_hash=file_id.access_hash,
                file_reference=file_id.file_reference,
                thumb_size=file_id.thumbnail_size,
            )
        else:
            location = raw.types.InputDocumentFileLocation(
                id=file_id.media_id,
                access_hash=file_id.access_hash,
                file_reference=file_id.file_reference,
                thumb_size=file_id.thumbnail_size,
            )
        return location

    # ------------------------------------------------------------------ streaming
    async def yield_file(
        self,
        file_id: FileId,
        index: int,
        offset: int,
        first_part_cut: int,
        last_part_cut: int,
        part_count: int,
        chunk_size: int,
        message_id: int = None,
    ) -> AsyncGenerator[bytes, None]:
        """Yields the requested bytes of a media file straight from Telegram.

        - refreshes an expired file reference (needs ``message_id``)
        - retries a chunk on network errors with a fresh media session
        - always releases the client's work-load slot
        """
        client = self.client
        work_loads[index] = work_loads.get(index, 0) + 1
        current_part = 1
        try:
            location = await self.get_location(file_id)

            async def fetch(at: int):
                nonlocal file_id, location
                attempt = 0
                while True:
                    try:
                        session = await self.generate_media_session(client, file_id)
                        return await session.invoke(
                            raw.functions.upload.GetFile(location=location, offset=at, limit=chunk_size)
                        )
                    except FloodWait as e:  # not counted as a failed attempt
                        if e.value > MAX_FLOOD_WAIT:
                            raise
                        logger.warning("Flood wait %ss at offset %s", e.value, at)
                        await asyncio.sleep(e.value)
                        continue
                    except _REF_ERRORS:
                        attempt += 1
                        if message_id is None or attempt >= MAX_RETRIES:
                            raise
                        logger.info("File reference expired for message %s, refreshing", message_id)
                        file_id = await self.generate_file_properties(message_id)
                        location = await self.get_location(file_id)
                    except _SERVER_ERRORS as e:
                        attempt += 1
                        if attempt >= MAX_RETRIES:
                            raise
                        logger.warning("Telegram error at offset %s (%r), retry %s", at, e, attempt)
                        await asyncio.sleep(attempt)
                    except _NET_ERRORS as e:
                        attempt += 1
                        if attempt >= MAX_RETRIES:
                            raise
                        logger.warning("Chunk at %s failed (%r), retry %s", at, e, attempt)
                        await self._drop_media_session(file_id.dc_id)
                        await asyncio.sleep(0.5 * attempt)

            r = await fetch(offset)
            if not isinstance(r, raw.types.upload.File):
                raise RuntimeError(f"Unexpected GetFile response: {type(r).__name__}")

            while True:
                chunk = r.bytes
                if not chunk:  # never end short silently: the client would wait for the missing bytes
                    raise RuntimeError(f"Telegram returned no data at offset {offset}")
                if part_count == 1:
                    yield chunk[first_part_cut:last_part_cut]
                elif current_part == 1:
                    yield chunk[first_part_cut:]
                elif current_part == part_count:
                    yield chunk[:last_part_cut]
                else:
                    yield chunk

                current_part += 1
                offset += chunk_size
                if current_part > part_count:
                    break
                r = await fetch(offset)
        finally:
            logger.debug("Finished yielding file with %s parts (client %s)", current_part, index)
            work_loads[index] = max(work_loads.get(index, 1) - 1, 0)

    async def clean_cache(self) -> None:
        """Drops expired cache entries so memory does not grow forever."""
        while True:
            await asyncio.sleep(10 * 60)
            now = time.monotonic()
            for key in [k for k, (ts, _) in self.cached_file_ids.items() if now - ts >= self.cache_ttl]:
                self.cached_file_ids.pop(key, None)
            logger.debug("Cleaned the file-properties cache")
