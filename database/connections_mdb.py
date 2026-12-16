# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging

from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from database._mongo import run
from database.multi_db import MultiDatabase
from info import DATABASE_NAME

logger = logging.getLogger(__name__)

mydb = MultiDatabase(DATABASE_NAME)
mycol = mydb['CONNECTION']


def _add(group_id, user_id):
    # one atomic write: creates the user or adds the group, and refuses a group that is already there
    try:
        mycol.update_one(
            {'_id': user_id, 'group_details.group_id': {'$ne': group_id}},
            {'$push': {'group_details': {'group_id': group_id}}, '$set': {'active_group': group_id}},
            upsert=True)
        return True
    except DuplicateKeyError:
        return False


def _delete(user_id, group_id):
    doc = mycol.find_one_and_update(
        {'_id': user_id, 'group_details.group_id': group_id},
        {'$pull': {'group_details': {'group_id': group_id}}},
        return_document=ReturnDocument.AFTER)
    if not doc:
        return False
    remaining = doc.get('group_details') or []
    if not remaining:
        mycol.update_one({'_id': user_id}, {'$set': {'active_group': None}})
    elif doc.get('active_group') == group_id:
        mycol.update_one({'_id': user_id}, {'$set': {'active_group': remaining[-1]['group_id']}})
    return True


async def add_connection(group_id, user_id):
    try:
        return await run(_add, group_id, user_id)
    except Exception:
        logger.exception("Could not add the connection")
        return False


async def active_connection(user_id):
    query = await run(mycol.find_one, {'_id': user_id}, {'active_group': 1})
    group_id = query.get('active_group') if query else None
    return int(group_id) if group_id is not None else None


async def all_connections(user_id):
    query = await run(mycol.find_one, {'_id': user_id}, {'group_details': 1})
    if query is None:
        return None
    return [x['group_id'] for x in query.get('group_details', [])]


async def if_active(user_id, group_id):
    query = await run(mycol.find_one, {'_id': user_id}, {'active_group': 1})
    return query is not None and query.get('active_group') == group_id


async def make_active(user_id, group_id):
    update = await run(mycol.update_one, {'_id': user_id}, {'$set': {'active_group': group_id}})
    return update.matched_count != 0  # already active is not an error


async def make_inactive(user_id):
    update = await run(mycol.update_one, {'_id': user_id}, {'$set': {'active_group': None}})
    return update.modified_count != 0


async def delete_connection(user_id, group_id):
    try:
        return await run(_delete, user_id, group_id)
    except Exception:
        logger.exception("Could not delete the connection")
        return False
