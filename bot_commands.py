"""Fills Telegram's "/" command menu."""

import logging

from pyrogram.types import (BotCommand, BotCommandScopeAllChatAdministrators,
                            BotCommandScopeAllGroupChats, BotCommandScopeAllPrivateChats,
                            BotCommandScopeChat)

from info import ADMINS
from menu_data import (PRIVATE_COMMANDS, GROUP_COMMANDS, GROUP_ADMIN_COMMANDS,
                       ADMIN_COMMANDS, CLONE_COMMANDS)

logger = logging.getLogger(__name__)


async def _set(client, commands, scope):
    try:
        await client.set_bot_commands([BotCommand(c, d) for c, d in commands], scope=scope)
    except Exception as e:  # a failed menu must never stop the bot from starting
        logger.warning("Could not set commands for %s: %s", type(scope).__name__, e)


async def set_main_commands(client):
    await _set(client, PRIVATE_COMMANDS, BotCommandScopeAllPrivateChats())
    await _set(client, GROUP_COMMANDS, BotCommandScopeAllGroupChats())
    await _set(client, GROUP_ADMIN_COMMANDS, BotCommandScopeAllChatAdministrators())
    for admin in ADMINS:
        if isinstance(admin, int):  # fails until that admin has sent /start once
            await _set(client, ADMIN_COMMANDS, BotCommandScopeChat(chat_id=admin))


async def set_clone_commands(client):
    await _set(client, CLONE_COMMANDS, BotCommandScopeAllPrivateChats())
