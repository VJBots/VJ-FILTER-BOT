# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01


# Clone Code Credit : YT - @Tech_VJ / TG - @VJ_Bots / GitHub - @VJBots

import logging

from bg import Capped
from database.multi_db import MultiDatabase
from info import DATABASE_NAME

logger = logging.getLogger(__name__)


class Database:
    """Users of every clone bot: ONE small document per clone, {'_id': bot_id, 'user_ids': [...]}.

    A user is only a number inside a list (no document and no index entry per user),
    so this uses far less storage than one document per user.
    (A MongoDB document holds up to 16 MB: more than a million users per clone.)
    """

    def __init__(self, database_name):
        self.db = MultiDatabase(database_name, asynchronous=True)
        self.col = self.db.clone_users
        self._known = Capped(50000)  # users already saved: /start does not touch the database again

    async def add_user(self, bot_id, user_id):
        key = (bot_id, int(user_id))
        if key in self._known:
            return
        await self.col.update_one({'_id': bot_id}, {'$addToSet': {'user_ids': key[1]}}, upsert=True)
        self._known[key] = True

    async def get_user_ids(self, bot_id):
        doc = await self.col.find_one({'_id': bot_id}, {'user_ids': 1})
        return list((doc or {}).get('user_ids', []))

    async def total_users_count(self, bot_id):
        return len(await self.get_user_ids(bot_id))

    async def delete_users(self, bot_id, user_ids):
        """Remove many users with one database call."""
        ids = [int(u) for u in user_ids]
        if not ids:
            return
        await self.col.update_one({'_id': bot_id}, {'$pull': {'user_ids': {'$in': ids}}})
        for user_id in ids:
            self._known.pop((bot_id, user_id), None)

    async def delete_user(self, bot_id, user_id):
        await self.delete_users(bot_id, [user_id])


clonedb = Database(DATABASE_NAME)
