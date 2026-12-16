# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import logging

from database.multi_db import MultiDatabase
from info import AUTH_CHANNEL

logger = logging.getLogger(__name__)


class JoinReqs:
    """Cheap to create: the connection is shared, so `JoinReqs()` per call no longer opens a new client."""

    def __init__(self):
        self.col = MultiDatabase("JoinReqs", asynchronous=True)[str(AUTH_CHANNEL)]

    def isActive(self):
        return True

    async def add_user(self, user_id, first_name, username, date):
        try:
            await self.col.update_one(
                {"_id": int(user_id)},
                {"$setOnInsert": {"user_id": int(user_id), "first_name": first_name,
                                  "username": username, "date": date}},
                upsert=True)
        except Exception:
            logger.exception("Could not save the join request")

    async def get_user(self, user_id):
        return await self.col.find_one({"user_id": int(user_id)})

    async def get_all_users(self):
        return await self.col.find().to_list(None)

    async def delete_user(self, user_id):
        await self.col.delete_one({"user_id": int(user_id)})

    async def delete_all_users(self):
        await self.col.delete_many({})

    async def get_all_users_count(self):
        return await self.col.count_documents({})
