"""The web part on FastAPI: one process, because the order book and the live lines are in its memory."""

import os
import socket
import sys

import uvicorn
from fastapi import FastAPI
from starlette.exceptions import HTTPException
from starlette.middleware.gzip import GZipMiddleware

from onthefly import desk
from onthefly.orders import book
from onthefly.web import answers
from onthefly.web.routes import catalogue, orders, site

GOODBYE = 2  # seconds. A viewer would otherwise hold up a new version for as long as they watch
IDLE = 75  # seconds. Longer than a proxy in front keeps a quiet connection, so it never sends into a closed one


def create_app():
    # Only our own page uses the API, so there are no pages about it. Slashes at the end are for the site's routes.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
    app.add_exception_handler(HTTPException, answers.refused)
    app.add_exception_handler(Exception, answers.broken)
    for part in (orders, catalogue, site):
        app.include_router(part.router)
    return GZipMiddleware(answers.Envelope(app), minimum_size=1, compresslevel=6)


def configured(**address):
    return uvicorn.Config(
        create_app(),
        **address,
        access_log=False,  # an address can hold the id of a private case
        log_level="warning",
        lifespan="off",
        proxy_headers=False,  # limits.py knows visitors by the Worker's own headers
        server_header=False,
        timeout_graceful_shutdown=GOODBYE,
        timeout_keep_alive=IDLE,
    )


def serve(host, port):
    """The port first, then the queue, then visitors. So a server that cannot start has told nod nothing."""
    # asyncio sends small answers at once only if the socket says that it is TCP. Otherwise each takes 40 ms longer.
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    web = socket.socket(family, socket.SOCK_STREAM, socket.IPPROTO_TCP)
    web.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        web.bind((host, port))
    except OSError as error:
        sys.exit(f"Port {port}: {error}")
    # The server before this one may still wait for a viewer, and has given up its port but not yet the queue.
    if book.only_copy(patience=10):
        desk.carry_on()
    try:
        uvicorn.Server(configured()).run(sockets=[web])
    except KeyboardInterrupt:
        pass
    finally:
        os._exit(0)  # without waiting for the writers: the queue is saved
