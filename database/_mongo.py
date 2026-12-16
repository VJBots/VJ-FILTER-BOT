# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

"""Shared MongoDB plumbing for the database package.

* One client per URI for the whole bot (before, every module opened its own connection pool).
* Helpers that run blocking pymongo calls in a worker thread so the bot keeps answering meanwhile.
* The filter / global-filter code, which only differed in wording.
"""

import asyncio
import logging
import time
from collections import OrderedDict

from pymongo import MongoClient

logger = logging.getLogger(__name__)
_sync = {}
# minPoolSize keeps ready connections open, so the first request after a quiet period does not pay for a new handshake
OPTIONS = dict(maxPoolSize=100, minPoolSize=3, maxIdleTimeMS=120000, serverSelectionTimeoutMS=20000,
               connectTimeoutMS=10000, socketTimeoutMS=60000, retryWrites=True)


def sync_client(uri):
    if uri not in _sync:
        _sync[uri] = MongoClient(uri, **OPTIONS)
    return _sync[uri]


run = asyncio.to_thread


class TTLCache(OrderedDict):
    """Small cache whose entries expire, so repeated lookups skip the database."""

    def __init__(self, size=1000, ttl=30):
        super().__init__()
        self.size, self.ttl = size, ttl

    def fetch(self, key):
        hit = self.get(key)
        if hit and hit[0] > time.monotonic():
            return hit[1]

    def store(self, key, value):
        self[key] = (time.monotonic() + self.ttl, value)
        if len(self) > self.size:
            self.popitem(last=False)
        return value

    def forget(self, key):
        self.pop(key, None)

    def hit(self, key):
        """(True, value) on a hit, (False, None) on a miss: lets None / empty values be cached too."""
        entry = self.get(key)
        if entry and entry[0] > time.monotonic():
            return True, entry[1]
        return False, None


# ---- filters (used by filters_mdb for groups and gfilters_mdb for the global list) ----

_indexed = set()


def _collection(db, name):
    return db[str(name)]


def upsert_filter(db, name, text, reply_text, btn, file, alert):
    col = _collection(db, name)
    if name not in _indexed:  # one index per collection, so lookups by keyword never scan
        col.create_index("text")
        _indexed.add(name)
    data = {"text": str(text), "reply": str(reply_text), "btn": str(btn), "file": str(file), "alert": str(alert)}
    col.update_one({"text": str(text)}, {"$set": data}, upsert=True)


def lookup_filter(db, name, keyword):
    doc = _collection(db, name).find_one({"text": keyword})
    if not doc:
        return None, None, None, None
    return doc.get("reply"), doc.get("btn"), doc.get("alert"), doc.get("file")


def filter_names(db, name):
    return [doc["text"] for doc in _collection(db, name).find({}, {"text": 1, "_id": 0}) if "text" in doc]


def remove_filter(db, name, text):
    return _collection(db, name).delete_one({"text": text}).deleted_count > 0


def clear_filters(db, name):
    """Returns the number of filters removed (0 means there was nothing to remove)."""
    col = _collection(db, name)
    count = col.count_documents({})
    if count:
        col.drop()
        _indexed.discard(name)
    return count


def count_filters_in(db, name):
    return _collection(db, name).count_documents({}) or False
