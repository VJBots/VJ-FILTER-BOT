# Don't Remove Credit @VJ_Bots
# Subscribe YouTube Channel For Amazing Bot @Tech_VJ
# Ask Doubt on telegram @KingVJ01
"""Web server: /watch/<id>/<name> (player page) and /<id>/<name> (stream / download)."""

import asyncio
import hmac
import logging
import re
from pathlib import Path
from urllib.parse import quote

import jinja2
from aiohttp import web
from pyrogram.errors import PeerIdInvalid, ChannelInvalid, ChannelPrivate

from TechVJ.client import multi_clients, work_loads
from TechVJ.custom_dl import ByteStreamer
from TechVJ.files import (
    CHUNK_SIZE, FIleNotFound, InvalidHash, RangeNotSatisfiable,
    chunk_plan, content_disposition, humanbytes, parse_range,
)
from info import STREAM_MODE

logger = logging.getLogger(__name__)
routes = web.RouteTableDef()

_streamers = {}  # client index -> ByteStreamer

_env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(Path(__file__).parent)), autoescape=True)


# The page only needs its own inline style and script, the same-origin media file and data: icons.
PAGE_HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Content-Security-Policy": (
        "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; img-src data:; "
        "media-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}


def render(**context) -> str:
    return _env.get_template("page.html").render(**context)


def check_hash(file_id, secure_hash) -> None:
    expected = str(file_id.unique_id[:6]).encode()
    if not secure_hash or not hmac.compare_digest(expected, str(secure_hash).encode()):
        raise InvalidHash


# ====================================================================== errors
def error_response(request: web.Request, status: int, message: str) -> web.Response:
    """Styled HTML for browsers, plain text for players / curl."""
    headers = {"Cache-Control": "no-store"}
    if "text/html" in request.headers.get("Accept", "") and request.method != "HEAD":
        return web.Response(
            text=render(error=status, message=message), status=status, content_type="text/html", headers=PAGE_HEADERS
        )
    return web.Response(text=message, status=status, headers=headers)


@web.middleware
async def error_middleware(request: web.Request, handler):
    try:
        return await handler(request)
    except web.HTTPException as ex:
        if ex.status < 400:  # redirects etc.
            raise
        return error_response(request, ex.status, ex.text or ex.reason)
    except InvalidHash as e:
        return error_response(request, 403, e.message)
    except FIleNotFound as e:
        return error_response(request, 404, e.message)
    except (PeerIdInvalid, ChannelInvalid, ChannelPrivate):
        logger.error("Bot cannot access LOG_CHANNEL - make sure it is an admin there")
        return error_response(request, 502, "The storage channel is not reachable right now.")
    except (asyncio.CancelledError, ConnectionResetError):
        raise
    except Exception:
        logger.exception("Unhandled error while serving %s", request.path)
        return error_response(request, 500, "Something went wrong on our side. Please try again.")


# ====================================================================== helpers
def parse_path(path: str, query) -> tuple:
    """{id}/{name}?hash=xxxxxx -> (id, hash)"""
    m = re.match(r"^([0-9]{1,12})(?:/.*)?$", path)
    if not m:
        raise FIleNotFound
    return int(m.group(1)), query.get("hash")


def get_streamer(index: int) -> ByteStreamer:
    if index not in _streamers:
        logger.debug("Creating ByteStreamer for client %s", index)
        _streamers[index] = ByteStreamer(multi_clients[index])
    return _streamers[index]


async def load_file(id: int):
    """Least busy client first; falls back to the main bot if that client can't read the log channel."""
    index = min(work_loads, key=work_loads.get)
    try:
        return index, await get_streamer(index).get_file_properties(id)
    except FIleNotFound:
        raise
    except Exception as e:
        if index == 0:
            raise
        logger.warning("Client %s could not load message %s (%r) - using main bot", index, id, e)
        return 0, await get_streamer(0).get_file_properties(id)


# ====================================================================== routes
@routes.get("/", allow_head=True)
async def root_route_handler(request):
    return web.json_response({"status": "ok", "service": "filter-bot"})


@routes.get(r"/watch/{path:.+}", allow_head=True)
async def watch_handler(request: web.Request):
    id, secure_hash = parse_path(request.match_info["path"], request.rel_url.query)
    _, file = await load_file(id)
    check_hash(file, secure_hash)
    path = f"/{id}/{quote(file.file_name, safe='')}?hash={secure_hash}"
    kind = file.mime_type.split("/")[0]
    html = render(
        name=file.file_name,
        size=humanbytes(file.file_size),
        kind=kind if kind in ("video", "audio") else "file",
        download=path,
        stream=f"{path}&inline=1",
    )
    return web.Response(
        text=html,
        content_type="text/html",
        headers=PAGE_HEADERS,
    )


@routes.get(r"/{path:.+}", allow_head=True)
async def download_handler(request: web.Request):
    id, secure_hash = parse_path(request.match_info["path"], request.rel_url.query)
    # only audio / video may be shown in the browser; anything else (html, svg...) is always a download
    inline = request.rel_url.query.get("inline") == "1"
    return await media_streamer(request, id, secure_hash, inline)


async def media_streamer(request: web.Request, id: int, secure_hash: str, inline: bool = False):
    index, file_id = await load_file(id)
    tg_connect = get_streamer(index)
    if len(multi_clients) > 1:
        logger.info("Client %s is now serving %s", index, request.remote)

    check_hash(file_id, secure_hash)

    file_size = int(file_id.file_size or 0)
    file_name = file_id.file_name
    mime_type = file_id.mime_type
    etag = f'"{file_id.unique_id}"'

    # honour Range, unless If-Range says our copy differs from the client's
    range_header = request.headers.get("Range")
    if_range = request.headers.get("If-Range")
    if if_range and if_range.strip() != etag:
        range_header = None
    try:
        byte_range = parse_range(range_header, file_size)
    except RangeNotSatisfiable:
        return web.Response(
            status=416, text="416: Range not satisfiable", headers={"Content-Range": f"bytes */{file_size}"}
        )

    headers = {
        "Content-Type": mime_type,
        "Content-Disposition": content_disposition(
            "inline" if inline and mime_type.startswith(("video/", "audio/")) else "attachment", file_name
        ),
        "Accept-Ranges": "bytes",
        "ETag": etag,
        "Cache-Control": "private, max-age=3600, no-transform",
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Expose-Headers": "Content-Range, Content-Length, Accept-Ranges",
        "X-Content-Type-Options": "nosniff",
    }
    if byte_range is None:
        status, start, end = 200, 0, file_size - 1
    else:
        status = 206
        start, end = byte_range
        headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"
    length = max(end - start + 1, 0)
    headers["Content-Length"] = str(length)

    response = web.StreamResponse(status=status, headers=headers)
    await response.prepare(request)
    if request.method == "HEAD" or length == 0:
        await response.write_eof()
        return response

    offset, first_cut, last_cut, part_count = chunk_plan(start, end, CHUNK_SIZE)
    body = tg_connect.yield_file(
        file_id, index, offset, first_cut, last_cut, part_count, CHUNK_SIZE, message_id=id
    )
    try:
        async for chunk in body:
            await response.write(chunk)
        await response.write_eof()
    except (ConnectionResetError, ConnectionError):
        logger.debug("Client closed the connection while streaming message %s", id)
    except asyncio.CancelledError:
        raise
    except Exception:
        # headers are already sent: abort the connection so the client can resume
        logger.exception("Streaming message %s failed midway", id)
        if request.transport:
            request.transport.close()
    finally:
        await body.aclose()  # releases the client's work-load slot immediately
    return response


# ====================================================================== app factory
async def web_server() -> web.Application:
    app = web.Application(client_max_size=30000000, middlewares=[error_middleware])
    if STREAM_MODE:
        app.add_routes(routes)
    else:  # hosts still need an open port
        app.router.add_get("/", root_route_handler)
    return app
