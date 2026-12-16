"""Makes several MongoDB URLs behave like one database (used for DATABASE_URIS).

New documents go into the first database with room. Reads, updates and deletes
reach whichever database already holds the document.
"""

import asyncio
import logging
import threading
import time
from types import SimpleNamespace

from pymongo.errors import DuplicateKeyError

from database._mongo import sync_client
from info import DATABASE_URIS, DATABASE_NAME, DB_LIMIT_MB

logger = logging.getLogger(__name__)

# every MongoDB database name the main data is spread over (their sizes count together)
_NAMES = (DATABASE_NAME, "referal_user", "JoinReqs")
_write_lock = threading.Lock()  # stops two threads creating the same document in two places
_sizes = {}  # url index -> (time measured, MB used)


def used_mb(index):
    seen = _sizes.get(index)
    if seen is None or time.monotonic() - seen[0] > 60:
        client, total = sync_client(DATABASE_URIS[index]), 0
        for name in _NAMES:
            stats = client[name].command('dbStats')
            total += stats['dataSize'] + stats['indexSize']
        seen = _sizes[index] = (time.monotonic(), total / (1024 * 1024))
    return seen[1]


def _has_room(index):
    try:
        return used_mb(index) < DB_LIMIT_MB
    except Exception as e:
        logger.info("Could not read the size of main database %d: %s", index + 1, e)
        return True


class MultiCollection:
    def __init__(self, collections):
        self.collections = collections

    def _write(self, action):
        """Run a write that creates a document: first database with room, the next one if it fails."""
        count = len(self.collections)
        order = [i for i in range(count) if count == 1 or _has_room(i)] or list(range(count))
        for position, i in enumerate(order):
            try:
                return action(self.collections[i])
            except DuplicateKeyError:
                raise
            except Exception as e:
                if position == len(order) - 1:
                    raise
                logger.warning("Main database %d refused a write (%s), trying the next one", i + 1, e)

    def _exists(self, _id):
        return any(c.find_one({'_id': _id}, {'_id': 1}) for c in self.collections)

    def find_one(self, *args, **kwargs):
        for c in self.collections:
            doc = c.find_one(*args, **kwargs)
            if doc is not None:
                return doc

    def find(self, *args, **kwargs):
        for c in self.collections:
            yield from c.find(*args, **kwargs)

    def count_documents(self, query):
        return sum(c.count_documents(query) for c in self.collections)

    def estimated_document_count(self):
        return sum(c.estimated_document_count() for c in self.collections)

    def insert_one(self, document):
        with _write_lock:
            if '_id' in document and self._exists(document['_id']):
                raise DuplicateKeyError("this _id is already saved")
            return self._write(lambda c: c.insert_one(dict(document)))

    def _update_existing(self, query, update):
        result = SimpleNamespace(matched_count=0, modified_count=0)
        for c in self.collections:
            result = c.update_one(query, update)
            if result.matched_count:
                break
        return result

    def update_one(self, query, update, upsert=False):
        result = self._update_existing(query, update)
        if result.matched_count or not upsert:
            return result
        with _write_lock:
            result = self._update_existing(query, update)  # another thread may have just made it
            if result.matched_count:
                return result
            if '_id' in query and self._exists(query['_id']):
                raise DuplicateKeyError("this _id is already saved")
            return self._write(lambda c: c.update_one(query, update, upsert=True))

    def find_one_and_update(self, query, update, **kwargs):
        for c in self.collections:
            doc = c.find_one_and_update(query, update, **kwargs)
            if doc is not None:
                return doc

    def delete_one(self, query):
        for c in self.collections:
            result = c.delete_one(query)
            if result.deleted_count:
                return result
        return SimpleNamespace(deleted_count=0)

    def delete_many(self, query):
        return SimpleNamespace(deleted_count=sum(c.delete_many(query).deleted_count for c in self.collections))

    def create_index(self, *args, **kwargs):
        for c in self.collections:
            c.create_index(*args, **kwargs)

    def drop(self):
        for c in self.collections:
            c.drop()


class AsyncCursor:
    def __init__(self, documents):
        self._documents = documents

    async def __aiter__(self):
        end = object()
        while (doc := await asyncio.to_thread(next, self._documents, end)) is not end:
            yield doc

    async def to_list(self, length=None):
        docs = await asyncio.to_thread(list, self._documents)
        return docs if length is None else docs[:length]


class AsyncMultiCollection:
    """The same collection with awaitable methods (like motor)."""

    def __init__(self, collection):
        self._collection = collection

    def find(self, *args, **kwargs):
        return AsyncCursor(self._collection.find(*args, **kwargs))

    def __getattr__(self, method):
        function = getattr(self._collection, method)

        async def call(*args, **kwargs):
            return await asyncio.to_thread(function, *args, **kwargs)

        return call


class MultiDatabase:
    """db["name"] or db.name gives a collection spread over every URL in DATABASE_URIS."""

    def __init__(self, name, asynchronous=False):
        self._databases = [sync_client(uri)[name] for uri in DATABASE_URIS]
        self._asynchronous = asynchronous

    def __getitem__(self, name):
        collection = MultiCollection([d[name] for d in self._databases])
        return AsyncMultiCollection(collection) if self._asynchronous else collection

    def __getattr__(self, name):
        if name.startswith('_'):
            raise AttributeError(name)
        return self[name]
