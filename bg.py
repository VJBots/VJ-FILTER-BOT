"""Small speed helpers shared by the plugins."""

import asyncio
import logging
import time
from collections import OrderedDict

logger = logging.getLogger(__name__)
_tasks = set()  # keeps a reference so running tasks are not garbage collected


def spawn(coro):
    """Run a coroutine in the background so the current worker is free at once."""
    task = asyncio.create_task(coro)
    _tasks.add(task)
    task.add_done_callback(_done)
    return task


def _done(task):
    _tasks.discard(task)
    if not task.cancelled() and task.exception():
        logger.warning("Background task failed: %r", task.exception())


async def _delete(delay, messages, edit, markup):
    await asyncio.sleep(delay)
    for message in messages:
        try:
            await message.delete()
        except Exception:
            pass
    if edit:
        notice, text = edit
        await notice.edit_text(text, reply_markup=markup)


def delete_later(delay, *messages, edit=None, markup=None):
    """Delete messages after `delay` seconds. `edit=(message, text)` also updates a notice.

    Like the old sleep() code, pending deletions are lost if the bot restarts.
    """
    spawn(_delete(delay, [m for m in messages if m], edit, markup))


class Capped(OrderedDict):
    """A dict that forgets its oldest entries, so caches cannot grow forever."""

    def __init__(self, size=5000):
        super().__init__()
        self.size = size

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        if len(self) > self.size:
            self.popitem(last=False)


_keywords = {}  # filter keyword lists, so every group message does not hit MongoDB


async def cached_keywords(key, load, ttl=60):
    key = str(key)
    hit = _keywords.get(key)
    if hit and hit[0] > time.monotonic():
        return hit[1]
    value = await load()
    _keywords[key] = (time.monotonic() + ttl, value)
    return value


def forget_keywords(key):
    _keywords.pop(str(key), None)
