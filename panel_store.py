"""Settings the owner changed from Telegram. They override environment variables and config.py.

Saved in the FIRST MongoDB URL from env / config.py.
A change that stops the bot from starting is undone automatically on the next start.
Recovery: set the environment variable PANEL_OVERRIDES=off to ignore everything saved here.
"""

import logging
import os
import threading

from pymongo import MongoClient

logger = logging.getLogger(__name__)
LOCKED = ()  # names that can not be changed from the bot
URL_LISTS = ("DATABASE_URIS", "FILE_DB_URIS")  # saved values here are ADDED to env / config.py
_collection = None
_doc = None  # the saved document, kept in memory: reading it must never wait for MongoDB
_lock = threading.Lock()
base = {}  # env / config.py values, before the panel's changes


def split_urls(text):
    return list(dict.fromkeys(str(text or "").replace(",", " ").split()))


def _read():
    """Fetch the document from MongoDB (only at start-up)."""
    return _collection.find_one({"_id": "overrides"}) or {"_id": "overrides", "values": {}}


def _write(doc):
    _collection.replace_one({"_id": "overrides"}, doc, upsert=True)


def saved():
    """The owner's saved values. Served from memory, so the panel pages open at once."""
    return dict(_doc["values"]) if _doc is not None else {}


def apply(environ):
    """Put the owner's changes on top of `environ` (called once, by info.py)."""
    global _collection, _doc
    base.update(environ)
    urls = split_urls(environ.get("DATABASE_URIS"))
    if not urls or os.environ.get("PANEL_OVERRIDES", "").lower() == "off":
        return
    try:
        _collection = MongoClient(urls[0], serverSelectionTimeoutMS=20000)["vj_owner_panel"]["config"]
        doc = _read()
        if doc.get("unconfirmed"):
            if doc.get("boots", 0) >= 1:  # the last start with these values never finished
                logger.error("The last settings change stopped the bot from starting. Undoing it.")
                doc = {"_id": "overrides", "values": doc.get("previous", {})}
            else:
                doc["boots"] = 1
            _write(doc)
        doc.setdefault("values", {})
        _doc = doc
    except Exception as e:
        _collection = None
        logger.error("Owner panel settings could not be read: %s", type(e).__name__)
        return
    for key, value in doc["values"].items():
        if key in LOCKED:
            continue
        if key in URL_LISTS:
            environ[key] = " ".join(split_urls(f"{environ.get(key, '')} {value}"))
        elif str(value).strip():
            environ[key] = str(value)
        else:
            environ.pop(key, None)


def change(key, value):
    """Save one setting. value=None goes back to env / config.py.
    Blocking (one MongoDB write): call it with asyncio.to_thread from async code."""
    if key in LOCKED:
        raise ValueError(f"{key} cannot be changed from the bot")
    if _collection is None or _doc is None:
        raise RuntimeError("Settings storage is not available")
    with _lock:
        doc = dict(_doc, values=dict(_doc["values"]))
        if not doc.get("unconfirmed"):
            doc["previous"] = dict(doc["values"])
        if value is None:
            doc["values"].pop(key, None)
        else:
            doc["values"][key] = value
        doc.update(unconfirmed=True, boots=0)
        _write(doc)  # memory is updated only after MongoDB accepted it
        _doc.clear()
        _doc.update(doc)


def confirm():
    """The bot started fine: keep the current values."""
    if _collection is not None and _doc is not None:
        _collection.update_one({"_id": "overrides"}, {"$set": {"unconfirmed": False, "boots": 0}})
        _doc.update(unconfirmed=False, boots=0)
