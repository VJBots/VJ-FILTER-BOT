# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import datetime
import logging

from pymongo.errors import DuplicateKeyError

from database._mongo import run, TTLCache
from database.multi_db import MultiDatabase
from info import (DATABASE_NAME, CUSTOM_FILE_CAPTION, TMDB, TMDB_TEMPLATE,
                  MELCOW_NEW_USERS, BUTTON_MODE, SPELL_CHECK_REPLY, PROTECT_CONTENT, AUTO_DELETE, MAX_BTN,
                  AUTO_FFILTER, SHORTLINK_API, SHORTLINK_URL, SHORTLINK_MODE, TUTORIAL, IS_TUTORIAL)

logger = logging.getLogger(__name__)

mydb = MultiDatabase("referal_user")


def _referal_add(user_id, ref_user_id):
    try:
        mydb[str(user_id)].insert_one({'_id': ref_user_id})
        return True
    except DuplicateKeyError:
        return False


async def referal_add_user(user_id, ref_user_id):
    return await run(_referal_add, user_id, ref_user_id)


async def get_referal_users_count(user_id):
    return await run(mydb[str(user_id)].count_documents, {})


async def delete_all_referal_users(user_id):
    await run(mydb[str(user_id)].delete_many, {})


default_setgs = {
    'button': BUTTON_MODE,
    'file_secure': PROTECT_CONTENT,
    'tmdb': TMDB,
    'spell_check': SPELL_CHECK_REPLY,
    'welcome': MELCOW_NEW_USERS,
    'auto_delete': AUTO_DELETE,
    'auto_ffilter': AUTO_FFILTER,
    'max_btn': MAX_BTN,
    'template': TMDB_TEMPLATE,
    'caption': CUSTOM_FILE_CAPTION,
    'shortlink': SHORTLINK_URL,
    'shortlink_api': SHORTLINK_API,
    'is_shortlink': SHORTLINK_MODE,
    'fsub': None,
    'tutorial': TUTORIAL,
    'is_tutorial': IS_TUTORIAL
}


class Database:

    def __init__(self, database_name):
        self.db = MultiDatabase(database_name, asynchronous=True)
        self.col = self.db.users
        self.grp = self.db.groups
        self.users = self.db.uersz
        self.bot = self.db.clone_bots
        self._index_job = None
        # Read on nearly every message, changed rarely: remembered for a short time and dropped the moment they change.
        self._settings = TTLCache(size=5000, ttl=60)
        self._chats = TTLCache(size=5000, ttl=30)
        self._bans = TTLCache(size=20000, ttl=30)
        self._known = TTLCache(size=50000, ttl=600)    # users that exist (only "yes" is remembered)
        self._premium = TTLCache(size=20000, ttl=20)
        self._bots = TTLCache(size=500, ttl=30)

    async def ensure_indexes(self):
        """Every lookup here is by id, so without an index each one scans the whole collection."""
        for collection, field in ((self.col, 'id'), (self.grp, 'id'), (self.users, 'id'),
                                  (self.bot, 'user_id'), (self.bot, 'bot_id')):
            try:
                await collection.create_index(field, background=True)
            except Exception as e:
                logger.info("Index on %s skipped: %s", field, e)

    def _start_indexing(self):
        if self._index_job is None:
            self._index_job = asyncio.ensure_future(self.ensure_indexes())  # background, nobody waits

    def new_user(self, id, name):
        return dict(
            id=id,
            name=name,
            file_id=None,
            caption=None,
            message_command=None,
            save=False,
            ban_status=dict(is_banned=False, ban_reason=""),
        )

    def new_group(self, id, title):
        return dict(
            id=id,
            title=title,
            chat_status=dict(is_disabled=False, reason=""),
            settings=dict(default_setgs)
        )

    async def _field(self, collection, id, field, default=None):
        """One field of one user; a user that does not exist yet gives the default instead of a crash."""
        doc = await collection.find_one({'id': int(id)}, {field: 1})
        return doc.get(field, default) if doc else default

    # ---- users ----

    async def add_user(self, id, name):
        self._start_indexing()
        user = self.new_user(id, name)
        user.pop('id')
        # upsert: two messages arriving together can no longer create the user twice
        await self.col.update_one({'id': id}, {'$setOnInsert': user}, upsert=True)
        self._known.store(int(id), True)

    async def is_user_exist(self, id):
        self._start_indexing()
        key = int(id)
        if self._known.fetch(key):
            return True
        found = bool(await self.col.find_one({'id': key}, {'_id': 1}))
        if found:
            self._known.store(key, True)
        return found

    async def total_users_count(self):
        return await self.col.count_documents({})

    async def remove_ban(self, id):
        ban_status = dict(is_banned=False, ban_reason='')
        await self.col.update_one({'id': id}, {'$set': {'ban_status': ban_status}})
        self._bans.forget(int(id))

    async def ban_user(self, user_id, ban_reason="No Reason"):
        ban_status = dict(is_banned=True, ban_reason=ban_reason)
        await self.col.update_one({'id': user_id}, {'$set': {'ban_status': ban_status}})
        self._bans.forget(int(user_id))

    async def get_ban_status(self, id):
        key = int(id)
        hit, value = self._bans.hit(key)
        if not hit:
            value = self._bans.store(key, await self._field(self.col, id, 'ban_status', dict(is_banned=False, ban_reason='')))
        return dict(value)

    async def get_all_users(self):
        return self.col.find({})

    async def delete_user(self, user_id):
        await self.col.delete_many({'id': int(user_id)})
        for cache in (self._known, self._bans):
            cache.forget(int(user_id))

    async def get_banned(self):
        self._start_indexing()
        users, chats = await asyncio.gather(
            self.col.find({'ban_status.is_banned': True}, {'id': 1}).to_list(None),
            self.grp.find({'chat_status.is_disabled': True}, {'id': 1}).to_list(None))
        return [user['id'] for user in users], [chat['id'] for chat in chats]

    # ---- clone bots ----

    async def add_clone_bot(self, bot_id, user_id, bot_token):
        settings = {
            'bot_id': bot_id,
            'bot_token': bot_token,
            'user_id': user_id,
            'url': None,
            'api': None,
            'tutorial': None,
            'update_channel_link': None
        }
        await self.bot.insert_one(settings)

    async def is_clone_exist(self, user_id):
        return bool(await self.bot.find_one({'user_id': int(user_id)}, {'_id': 1}))

    async def delete_clone(self, user_id):
        await self.bot.delete_many({'user_id': int(user_id)})
        self._bots.clear()

    async def get_clone(self, user_id):
        return await self.bot.find_one({"user_id": user_id})

    async def update_clone(self, user_id, user_data):
        await self.bot.update_one({"user_id": user_id}, {"$set": user_data}, upsert=True)
        self._bots.clear()

    async def get_bot(self, bot_id):
        hit, value = self._bots.hit(bot_id)
        if not hit:
            value = self._bots.store(bot_id, await self.bot.find_one({"bot_id": bot_id}))
        return dict(value) if value else value

    async def update_bot(self, bot_id, bot_data):
        await self.bot.update_one({"bot_id": bot_id}, {"$set": bot_data}, upsert=True)
        self._bots.forget(bot_id)

    async def get_all_bots(self):
        return self.bot.find({})

    # ---- chats ----

    async def add_chat(self, chat, title):
        group = self.new_group(chat, title)
        group.pop('id')
        await self.grp.update_one({'id': chat}, {'$setOnInsert': group}, upsert=True)
        self._chats.forget(int(chat))

    async def get_chat(self, chat):
        key = int(chat)
        hit, value = self._chats.hit(key)
        if not hit:
            doc = await self.grp.find_one({'id': key}, {'chat_status': 1})
            # a record without chat_status (created by a settings change) still counts as a known, enabled group
            value = self._chats.store(key, False if not doc else (doc.get('chat_status') or dict(is_disabled=False, reason="")))
        return dict(value) if value else value

    async def re_enable_chat(self, id):
        chat_status = dict(is_disabled=False, reason="")
        await self.grp.update_one({'id': int(id)}, {'$set': {'chat_status': chat_status}})
        self._chats.forget(int(id))

    async def update_settings(self, id, settings):
        # upsert: a group that has no record yet (bot added before the DB knew it) used to lose every change silently
        await self.grp.update_one({'id': int(id)}, {'$set': {'settings': settings}, '$setOnInsert': self._new_group_base()}, upsert=True)
        self._settings.forget(int(id))

    async def update_setting(self, id, key, value):
        """Change ONE setting. Only that field is written, so two admins (or two commands) cannot undo each other,
        and the environment defaults are not frozen into the group's record on the first change."""
        await self.grp.update_one({'id': int(id)}, {'$set': {f'settings.{key}': value}, '$setOnInsert': self._new_group_base()}, upsert=True)
        self._settings.forget(int(id))

    @staticmethod
    def _new_group_base():
        return {'title': '', 'chat_status': dict(is_disabled=False, reason="")}

    async def get_settings(self, id):
        key = int(id)
        merged = self._settings.fetch(key)
        if merged is None:
            saved = await self._field(self.grp, id, 'settings')
            settings = dict(saved) if saved else {}
            merged = self._settings.store(key, {**default_setgs, **settings})
        return dict(merged)  # a copy: callers change it before saving

    async def disable_chat(self, chat, reason="No Reason"):
        chat_status = dict(is_disabled=True, reason=reason)
        await self.grp.update_one({'id': int(chat)}, {'$set': {'chat_status': chat_status}})
        self._chats.forget(int(chat))

    async def total_chat_count(self):
        return await self.grp.count_documents({})

    async def get_all_chats(self):
        return self.grp.find({})

    # ---- token verification ----

    async def set_verified(self, id, until):
        await self.col.update_one({'id': int(id)}, {'$set': {'verified_until': until}})

    async def get_verified(self, id):
        return await self._field(self.col, id, 'verified_until')

    # ---- premium ----

    async def get_user(self, user_id):
        return await self.users.find_one({"id": user_id})

    async def update_user(self, user_data):
        await self.users.update_one({"id": user_data["id"]}, {"$set": user_data}, upsert=True)
        self._premium.forget(user_data["id"])

    async def has_premium_access(self, user_id):
        hit, value = self._premium.hit(user_id)
        if hit:
            return value
        return self._premium.store(user_id, await self._has_premium(user_id))

    async def _has_premium(self, user_id):
        user_data = await self.get_user(user_id)
        if user_data:
            expiry_time = user_data.get("expiry_time")
            if expiry_time is None:
                # User previously used the free trial, but it has ended.
                return False
            if isinstance(expiry_time, datetime.datetime) and datetime.datetime.now() <= expiry_time:
                return True
            await self.users.update_one({"id": user_id}, {"$set": {"expiry_time": None}})
        return False

    async def check_remaining_uasge(self, userid):
        user_data = await self.get_user(userid)
        expiry_time = user_data.get("expiry_time") if user_data else None
        if not isinstance(expiry_time, datetime.datetime):
            return datetime.timedelta(0)
        return expiry_time - datetime.datetime.now()

    async def get_free_trial_status(self, user_id):
        user_data = await self.get_user(user_id)
        return user_data.get("has_free_trial", False) if user_data else False

    async def give_free_trail(self, userid):
        expiry_time = datetime.datetime.now() + datetime.timedelta(seconds=5 * 60)
        user_data = {"id": userid, "expiry_time": expiry_time, "has_free_trial": True}
        await self.users.update_one({"id": userid}, {"$set": user_data}, upsert=True)
        self._premium.forget(userid)

    async def all_premium_users(self):
        return await self.users.count_documents({"expiry_time": {"$gt": datetime.datetime.now()}})

    # ---- rename settings (thumbnail, caption) and pending start command ----

    async def set_thumbnail(self, id, file_id):
        await self.col.update_one({'id': int(id)}, {'$set': {'file_id': file_id}})

    async def get_thumbnail(self, id):
        return await self._field(self.col, id, 'file_id')

    async def set_caption(self, id, caption):
        await self.col.update_one({'id': int(id)}, {'$set': {'caption': caption}})

    async def get_caption(self, id):
        return await self._field(self.col, id, 'caption')

    async def set_msg_command(self, id, com):
        await self.col.update_one({'id': int(id)}, {'$set': {'message_command': com}})

    async def get_msg_command(self, id):
        return await self._field(self.col, id, 'message_command')

    async def set_save(self, id, save):
        await self.col.update_one({'id': int(id)}, {'$set': {'save': save}})

    async def get_save(self, id):
        return await self._field(self.col, id, 'save', False)


db = Database(DATABASE_NAME)
