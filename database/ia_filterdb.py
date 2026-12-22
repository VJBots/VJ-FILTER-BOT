# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01

import asyncio
import base64
import logging
import re
import threading
import time
from struct import pack

from pyrogram.file_id import FileId
from pymongo import ASCENDING
from pymongo.errors import DuplicateKeyError

from database._mongo import sync_client, run, TTLCache
from info import FILE_DB_URIS, DATABASE_NAME, COLLECTION_NAME, USE_CAPTION_FILTER, DB_LIMIT_MB, FILE_PREFIX

logger = logging.getLogger(__name__)

# Any number of file databases (FILE_DB_URIS). Files are saved into the first one that still has room;
# searches read all of them at the same time.
FILE_CLIENTS = [sync_client(uri) for uri in FILE_DB_URIS]
FILE_DBS = [c[DATABASE_NAME] for c in FILE_CLIENTS]
FILE_COLLECTIONS = tuple(d[COLLECTION_NAME] for d in FILE_DBS)

SEPARATOR = r'[\s\.\+\-_]'
LIST_FIELDS = {'file_id': 1, 'file_name': 1, 'file_size': 1, 'caption': 1}  # all the result buttons need

# Popular searches are asked again and again (and every page click repeats one), so both the
# totals and whole result pages are remembered for a short while. Any save or delete clears them.
_counts = TTLCache(size=4000, ttl=60)
_pages = TTLCache(size=1500, ttl=45)
_full_until = {}  # index of a database that refused a write -> time until we skip it
_used_mb = {}     # index -> (time measured, MB used); refreshed every minute and bumped on every save
AVG_DOC_MB = 400 / (1024 * 1024)  # rough size of one saved file (document + its two indexes)


def _is_full(i):
    """True once database i has used DB_LIMIT_MB (data + indexes). Unknown size counts as not full."""
    now = time.monotonic()
    seen = _used_mb.get(i)
    if seen is None or now - seen[0] > 60:
        try:
            stats = FILE_DBS[i].command('dbStats')
            seen = (now, (stats['dataSize'] + stats['indexSize']) / (1024 * 1024))
        except Exception as e:
            logger.info("Could not read the size of file database %d: %s", i + 1, e)
            return False
        _used_mb[i] = seen
    return seen[1] >= DB_LIMIT_MB


def invalidate_cache():
    _counts.clear()
    _pages.clear()


# ---------- indexes ----------
# Without these every file lookup and every save scans the whole collection.

_index_lock = threading.Lock()
_index_job = None


def _ensure_indexes():
    with _index_lock:
        for collection in FILE_COLLECTIONS:
            for field, unique in (('file_id', True), ('file_name', False)):
                try:
                    collection.create_index([(field, ASCENDING)], unique=unique, background=True)
                except Exception as e:
                    if not unique:
                        logger.info("Index on %s skipped: %s", field, e)
                        continue
                    try:  # duplicates already exist, or a plain index is there: a normal index is still fine
                        collection.create_index([(field, ASCENDING)], background=True)
                    except Exception as e2:
                        logger.info("Index on %s skipped: %s", field, e2)


def _start_indexing():
    global _index_job
    if _index_job is None:
        _index_job = asyncio.ensure_future(run(_ensure_indexes))  # background: never makes a request wait


# ---------- saving ----------

async def save_file(media):
    """Save file in the database."""
    _start_indexing()
    return await run(_save_file, media)


def _save_file(media):
    file_id = unpack_new_file_id(media.file_id)
    file_name = clean_file_name(media.file_name)
    new_file_name = f"{FILE_PREFIX} {file_name}".strip()

    file = {
        'file_id': file_id,
        'file_name': new_file_name,
        'file_size': media.file_size,
        'caption': media.caption.html if media.caption else None
    }

    # The very same Telegram file is skipped.
    # If its stored name is wrong (e.g. only "mkv"), indexing again repairs it.
    for collection in FILE_COLLECTIONS:
        old = collection.find_one({'file_id': file_id}, {'file_name': 1})
        if old:
            if old.get('file_name') == new_file_name:
                logger.info("%s is already saved.", file_name)
                return False, 0
            collection.update_one({'_id': old['_id']}, {'$set': file})
            invalidate_cache()
            logger.info("%s: saved name repaired.", file_name)
            return True, 1

    # Same name and size but a new file (e.g. re-sent with a new thumbnail): the new one replaces
    # the old entry. Same name with a different size is a different file and is saved normally.
    if file_name:
        same = {'file_name': {'$in': [new_file_name, file_name]}, 'file_size': media.file_size}
        for collection in FILE_COLLECTIONS:
            old = collection.find_one(same, {'_id': 1})
            if old:
                collection.update_one({'_id': old['_id']}, {'$set': file})
                invalidate_cache()
                logger.info("%s is updated with the new file.", file_name)
                return True, 1

    now = time.monotonic()
    order = [i for i in range(len(FILE_COLLECTIONS)) if _full_until.get(i, 0) <= now and not _is_full(i)]
    if not order:  # every database is at the limit: still try them all rather than lose the file
        logger.warning("All file databases have reached %s MB. Add another URI to FILE_DB_URIS.", DB_LIMIT_MB)
        _full_until.clear()
        order = list(range(len(FILE_COLLECTIONS)))
    for i in order:
        try:
            FILE_COLLECTIONS[i].insert_one(file)
        except DuplicateKeyError:
            logger.info("%s is already saved.", file_name)
            return False, 0
        except Exception as e:
            _full_until[i] = now + 300  # full or unreachable: send new files to the next one for 5 minutes
            logger.warning("File database %d could not take a file (%s)%s", i + 1, e,
                           ", trying the next one" if i != order[-1] else "")
            continue
        if i in _used_mb:
            _used_mb[i] = (_used_mb[i][0], _used_mb[i][1] + AVG_DOC_MB)
        invalidate_cache()
        logger.info("%s is successfully saved%s.", file_name, f" in database {i + 1}" if i else "")
        return True, 1
    logger.error("Every file database is full. Add another URI to FILE_DB_URIS to keep saving files.")
    return False, 2


# ---------- file name cleaning ----------
# Order matters: links, domains and @usernames are cut out first (even when they sit inside brackets
# or are stuck to other words), then brackets and separators become spaces so words never glue together.

_INVISIBLE = re.compile(r"[\u200b-\u200f\u202a-\u202e\u2060\ufeff]")
_REST = r"[^\s\[\](){}<>\u3010\u3011\u300c\u300d\u300e\u300f\uff08\uff09\uff3b\uff3d\uff5b\uff5d\u300a\u300b\u3008\u3009\u00ab\u00bb]*"  # the rest of a link: ends at a space or a bracket
_LINK = re.compile(r"(?:(?:https?|ftp)://|www\.|(?:t|telegram)\.me/|telegram\.dog/|tg://)" + _REST, re.I)
# Domains: the safe endings are removed anywhere; endings that are also normal words or short
# country codes (.in, .me, .site ...) only when written as www.name.tld or inside brackets, so
# titles like 'Mr.Bean.in.Town' or 'Movie.Name' are never damaged.
_STRONG = "com|net|org|info|biz|xyz|cc|ws|tv|io|vip|pw|tk|ml|ga|cf|gq|cx|lk|bz"
_WEAK = ("in|me|co|to|us|uk|ru|de|fr|nl|mx|sh|gg|ly|fm|club|site|online|top|app|link|live|cloud|fun|pro|one|"
         "cam|lol|ink|life|world|store|tech|space|website|stream|download|movie|movies|film|win|bid|work|wiki|"
         "mobi|name|asia")
_EXT = "mkv|mp4|avi|mov|webm|m4v|mp3|m4a|flac|wav|ogg|pdf|zip|rar|7z|apk|txt|srt"
# the domain must end its dotted chain (a file extension after it is fine)
_END = r"(?![a-z0-9]|\.(?!(?:%s)\b)[a-z0-9])(?:/%s)?" % (_EXT, _REST)
_DOMAIN = re.compile(
    r"(?<![a-z0-9@])(?:(?:www\.)[a-z0-9][a-z0-9-]*\.(?:%s|%s)|[a-z0-9][a-z0-9-]*\.(?:%s))%s"
    % (_STRONG, _WEAK, _STRONG, _END), re.I)
_BRACKET_DOMAIN = re.compile(
    r"(?<=[\[({<\u3010\u300c\u300e\uff08\uff3b\uff5b])\s*[a-z0-9][a-z0-9-]*\.(?:%s|%s)\s*(?=[\])}>\u3011\u300d\u300f\uff09\uff3d\uff5d])"
    % (_STRONG, _WEAK), re.I)
_USERNAME = re.compile(r"[@\uff20]\w+")
_BRACKETS = re.compile(r"[\[\](){}<>\u3010\u3011\u300c\u300d\u300e\u300f\uff08\uff09\uff3b\uff3d\uff5b\uff5d\u300a\u300b\u3008\u3009\u00ab\u00bb]")
_SEPARATORS = re.compile(r"[_\-.+]")


def clean_file_name(file_name):
    """Clean and format the file name: no links, domains, @usernames or brackets, single spaces only."""
    name = "" if file_name is None else str(file_name)
    name = _INVISIBLE.sub("", name)
    # "@Channel_Movie_Title.mkv": an @username may contain "_", so in a name joined by underscores
    # it would swallow the whole title. Turn them into spaces first.
    if name.count(" ") < 2:
        name = name.replace("_", " ")
    for pattern in (_LINK, _BRACKET_DOMAIN, _DOMAIN, _USERNAME):
        name = pattern.sub(" ", name)
    name = _BRACKETS.sub(" ", name)
    name = _SEPARATORS.sub(" ", name)
    return " ".join(name.split())


# ---------- searching ----------

def build_regex(query):
    """'iron man' matches 'Iron.Man', 'iron_man', 'iron-man'. Typed characters are escaped, so a
    title like 'Spider-Man (2021' or 'C++' no longer breaks the search or makes it match nothing."""
    words = query.split()
    if not words:
        return re.compile('.')
    if len(words) == 1:
        pattern = r'(\b|[\s\.\+\-_])' + re.escape(words[0]) + r'(\b|[\s\.\+\-_]|$)'
    else:
        pattern = r'(?<![a-z0-9])' + (r'.*' + SEPARATOR).join(re.escape(w) for w in words)
    return re.compile(pattern, flags=re.IGNORECASE)


def search_criteria(regex):
    criteria = {'file_name': regex}
    if USE_CAPTION_FILTER:
        criteria = {'$or': [criteria, {'caption': regex}]}
    return criteria


def _find(collection, criteria, skip, limit):
    return list(collection.find(criteria, LIST_FIELDS).sort('$natural', -1).skip(skip).limit(limit))


async def _count(collection, criteria, regex):
    key = (collection.full_name, id(collection.database.client), regex.pattern)
    total = _counts.fetch(key)
    if total is None:
        total = _counts.store(key, await run(collection.count_documents, criteria))
    return total


def _plan(counts, offset, limit):
    """Which (collection, skip, take) pieces make up one page when the databases are read one after another."""
    plan, start, pos = [], 0, offset
    for i, n in enumerate(counts):
        end = start + n
        if limit > 0 and pos < end:
            take = min(limit, end - pos)
            plan.append((i, pos - start, take))
            limit -= take
            pos += take
        start = end
    return plan


async def get_search_results(chat_id, query, file_type=None, max_results=10, offset=0, filter=False):
    """For given query return (results, next_offset, total_results)"""
    _start_indexing()
    regex = build_regex(query.strip())
    key = (regex.pattern, offset, max_results, USE_CAPTION_FILTER)
    cached = _pages.fetch(key)
    if cached is not None:
        files, next_offset, total_results = cached
        return list(files), next_offset, total_results

    criteria = search_criteria(regex)
    if len(FILE_COLLECTIONS) == 1:
        # the page and the total are fetched at the same time
        files, total_results = await asyncio.gather(
            run(_find, FILE_COLLECTIONS[0], criteria, offset, max_results),
            _count(FILE_COLLECTIONS[0], criteria, regex))
    elif offset == 0:
        # first page: every database answers at once (the page is filled from the first ones that have results)
        *counts, = await asyncio.gather(*(_count(c, criteria, regex) for c in FILE_COLLECTIONS),
                                        *(run(_find, c, criteria, 0, max_results) for c in FILE_COLLECTIONS))
        n = len(FILE_COLLECTIONS)
        total_results = sum(counts[:n])
        files = [f for part in counts[n:] for f in part][:max_results]
    else:
        counts = await asyncio.gather(*(_count(c, criteria, regex) for c in FILE_COLLECTIONS))
        total_results = sum(counts)
        parts = await asyncio.gather(*(run(_find, FILE_COLLECTIONS[i], criteria, skip, take)
                                       for i, skip, take in _plan(counts, offset, max_results)))
        files = [f for part in parts for f in part]

    next_offset = "" if (offset + max_results) >= total_results else (offset + max_results)
    _pages.store(key, (files, next_offset, total_results))
    return list(files), next_offset, total_results


async def get_bad_files(query, file_type=None, use_filter=False):
    """For given query return (all matching files, their number)"""
    criteria = search_criteria(build_regex(query.strip()))

    def find_all(collection):
        return list(collection.find(criteria, {'file_id': 1, 'file_name': 1}))

    found = await asyncio.gather(*(run(find_all, c) for c in FILE_COLLECTIONS))
    files = [file for part in found for file in part]
    return files, len(files)


async def get_file_details(query):
    """Look the file up in every database at the same time and return the first hit."""
    _start_indexing()
    found = await asyncio.gather(*(run(c.find_one, {'file_id': query}) for c in FILE_COLLECTIONS))
    return next((file for file in found if file), None)


# ---------- delete / stats (one place, so every plugin handles any number of databases) ----------

def delete_by_query(query, one=False):
    """Delete from every file database. Returns how many documents were removed."""
    removed = 0
    for collection in FILE_COLLECTIONS:
        result = collection.delete_one(query) if one else collection.delete_many(query)
        removed += result.deleted_count
        if one and removed:
            break
    if removed:
        invalidate_cache()
    return removed


def drop_all_files():
    for collection in FILE_COLLECTIONS:
        collection.drop()
    invalidate_cache()
    _index_reset()


def _index_reset():
    global _index_job
    _index_job = None  # dropped collections lose their indexes, build them again on next use


async def file_db_stats():
    """[(file_count, used_mb)] for each file database, all asked at the same time."""
    def one(database, collection):
        stats = database.command('dbStats')
        return collection.estimated_document_count(), (stats['dataSize'] + stats['indexSize']) / (1024 * 1024)

    return await asyncio.gather(*(run(one, d, c) for d, c in zip(FILE_DBS, FILE_COLLECTIONS)))


# ---------- file ids ----------

def encode_file_id(s: bytes) -> str:
    r = b""
    n = 0
    for i in s + bytes([22]) + bytes([4]):
        if i == 0:
            n += 1
        else:
            if n:
                r += b"\x00" + bytes([n])
                n = 0
            r += bytes([i])
    return base64.urlsafe_b64encode(r).decode().rstrip("=")


def unpack_new_file_id(new_file_id):
    """Return file_id"""
    decoded = FileId.decode(new_file_id)
    return encode_file_id(
        pack("<iiqq", int(decoded.file_type), decoded.dc_id, decoded.media_id, decoded.access_hash))
