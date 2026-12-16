# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio, logging
from pyrogram import Client, filters
from info import DELETE_CHANNELS, FILE_PREFIX
from database.ia_filterdb import delete_by_query, unpack_new_file_id, clean_file_name

logger = logging.getLogger(__name__)
media_filter = filters.document | filters.video | filters.audio


def _delete(media):
    file_id = unpack_new_file_id(media.file_id)  # returns one string, not a pair
    if delete_by_query({'file_id': file_id}, one=True):
        return True
    name = clean_file_name(media.file_name)
    # files are saved as "@VJ_Bots <name>"; older rows may have the bare or original name
    query = {'file_name': {'$in': [f"{FILE_PREFIX} {name}", name, media.file_name]}, 'file_size': media.file_size}
    return bool(delete_by_query(query))


async def delete_media(media):
    return await asyncio.to_thread(_delete, media)


@Client.on_message(filters.chat(DELETE_CHANNELS) & media_filter)
async def deletemultiplemedia(bot, message):
    """Delete files posted in the delete channel from the database"""
    media = message.document or message.video or message.audio
    if media:
        found = await delete_media(media)
        logger.info('File is successfully deleted from database.' if found else 'File not found in database.')
