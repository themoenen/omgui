"""
Create and configure the FastAPI application.
"""

import os
import json
import time
import socket
import atexit
import uvicorn
import logging
import mimetypes
import webbrowser
import urllib.parse
from pathlib import Path
from threading import Thread


# FastAPI
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from contextlib import asynccontextmanager

# Redis
import redis.exceptions
import redis.asyncio as aioredis

# OMGUI
from omgui import config, ctx
from omgui.util import gui_install
from omgui.util.jupyter import nb_mode
from omgui.util.logger import get_logger
from omgui.util.general import is_port_available, next_avail_port, wait_for_port
from omgui.util.exception_handlers import register_exception_handlers
from omgui.spf import spf

# OMGUI Routers
from omgui.gui.gui_routes import gui_router
from omgui.chartviz.chartviz_routes import chartviz_router
from omgui.molviz.molviz_routes import molviz_router

# Logger
logger = get_logger()

GUI_SERVER = None
NOTEBOOK_MODE = nb_mode()
ABORT_LAUNCH = False


# Lifespan Event Handler
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manages the lifecycle of the application, including Redis connection.
    """
    # -- Startup logic --
    if config.redis_url:
        try:
            logger.info("OMGUI_REDIS_URL: %s", config.redis_url)
            app.state.redis = aioredis.from_url(config.redis_url, encoding="utf-8", decode_responses=True)
            await app.state.redis.ping()
            logger.info("📀 Redis connection successful")
        except redis.exceptions.ConnectionError:
            logger.error("❌ Failed to connect to Redis --> Falling back to in-memory cache")
            app.state.redis = None
            app.state.in_memory_cache = {}
    else:
        # No Redis URL provided, default to in-memory cache
        app.state.redis = None
        app.state.in_memory_cache = {}

        # Disabling this message until we decide to make Redis a requirement
        # Otherewise people would think something is wrong.
        # if config._viz_deps:
        #     logger.info(
        #         "💾 OMGUI_REDIS_URL not available, defaulting to in-memory cache for /viz routes"
        #     )

    yield  # App runs here

    # -- Shutdown logic --
    if getattr(app.state, "redis", None):
        await app.state.redis.close()


# Initialize FastAPI app
app = FastAPI(
    title="OMGUI",
    description="A Python library to visualize small molecules, macromolecules and various types of data on the fly",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
register_exception_handlers(app)

# Mount static files directory
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).parent / "static"),
    name="static",
)

# Include API routes
# fmt: off
app.include_router(gui_router, prefix="", tags=["GUI API"])
app.include_router(molviz_router, prefix="/viz/mol", tags=["Molecule Visualization"])
app.include_router(chartviz_router, prefix="/viz/chart", tags=["Chart Visualization"])
# fmt: on


# Shutdown route
@app.get("/shutdown", tags=["Core"])
async def shut_down():
    # Shutdown here needs to happen with a delay,
    # because this API call needs to finish before
    # the shutdown will execute.
    def delayed_shutdown():
        logger.info("Shutdown requested via /shutdown endpoint")
        time.sleep(1)
        GUI_SERVER.shutdown()
        logger.info("Shutdown complete")

    Thread(target=delayed_shutdown).start()
    return Response(content="OMGUI shutdown complete", status_code=200)


# Note: we don't serve static assets, because we dynamically
# replace "/__BASE_PATH__" in all static files:
# - - -
# from fastapi.staticfiles import StaticFiles
# app.mount("/assets", StaticFiles(directory=gui_build / "assets"), name="assets")


# Serve all other paths by pointing to index.html,
# Vue router takes care of the rest.
# - - -
# Note: we can't use a "/{path:path}" catch-all route,
# because this conflicts with FastAPI's handling of
# redirecting routes with slashes (redirect_slashes).
# fmt: off
@app.get("/", tags=["GUI"], summary="Serve the GUI root")
@app.get("/favicon.svg", tags=["GUI"], summary="Serve the favicon")
@app.get("/headless", tags=["GUI"], summary="Serve the headless GUI root")
@app.get("/headless/{path:path}", tags=["GUI"], summary="Serve the headless GUI")
@app.get("/~/{path:path}", tags=["GUI"], summary="Serve the GUI filebrowser")
@app.get("/mol/{path:path}", tags=["GUI"], summary="Serve the GUI molecule viewer")
@app.get("/smol/{path:path}", tags=["GUI"], summary="Serve the GUI small molecule viewer")
@app.get("/mmol/{path:path}", tags=["GUI"], summary="Serve the GUI macromolecule viewer")
@app.get("/molset/{path:path}", tags=["GUI"], summary="Serve the GUI molset viewer")
@app.get("/mws/{path:path}", tags=["GUI"], summary="Serve the GUI molecule working set")
@app.get("/result/{path:path}", tags=["GUI"], summary="Serve the GUI result viewer")
@app.get("/assets/{path:path}", tags=["GUI"], summary="Serve the GUI assets")
@app.get("/rdkit/{path:path}", tags=["GUI"], summary="Serve RDKit")
@app.get("/dataframe/{path:path}", tags=["GUI"], summary="Serve the GUI dataframe viewer")
@app.get("/dataviewer/{path:path}", tags=["GUI"], summary="Serve the GUI dataviewer")
@app.get("/jsonviewer/{path:path}", tags=["GUI"], summary="Serve the GUI json viewer")
@app.get("/textviewer/{path:path}", tags=["GUI"], summary="Serve the GUI text viewer")
@app.get("/cli/{path:path}", tags=["GUI"], summary="Serve the GUI CLI")
@app.get("/svg/{path:path}", tags=["GUI"], summary="Serve the GUI svg endpoint")
@app.get("/kitchensink/{path:path}", tags=["GUI"], summary="Serve the GUI kitchensink")
@app.get("/home", tags=["GUI"], summary="Serve the GUI homepage")
# @app.get("/{path:path}", tags=["GUI"], summary="Serve the GUI") # Only for testing, do not enable
# fmt: on
async def serve(request: Request, path: str = ""):
    # logger.error("Serving path: /%s", path)
    try:
        gui_build_dir = Path(__file__).parents[0].resolve() / "gui" / "client"
        path = request.url.path.lstrip("/")  # We need the full path
        file_path = gui_build_dir / path

        # Missing frontend build files -- ABORT
        if not gui_build_dir.exists():
            frontend_install_instructions = [
                "OMGUI frontend is not installed, missing build files:",
                gui_build_dir.as_posix(),
                "",
                "Before launching the server, make sure to run:",
                "",
                "    from omgui.util import gui_install",
                "    gui_install.ensure()",
            ]
            return Response(content="\n".join(frontend_install_instructions), status_code=404)

        # Serve existing file paths directly
        if path != "" and file_path.exists():
            mime_type, _ = mimetypes.guess_type(path)

            # Assets where we may need to replace /__BASE_PATH__
            scan_suffixes = ["html", "css", "js"]
            scan_mimetypes = [
                "text/html",
                "text/css",
                "application/javascript",
                "text/javascript",
                "text/plain",
            ]
            if mime_type in scan_mimetypes or file_path.suffix in scan_suffixes:
                content = file_path.read_text(encoding="utf-8")
                content = content.replace("/__BASE_PATH__", config.base_path)
                return Response(content=content, media_type=mime_type)

            # Everything else -> read bytes and return as is
            else:
                content = file_path.read_bytes()
                media_type = mime_type or "application/octet-stream"
                return Response(content=content, media_type=media_type)

        # All other paths serve index.html --> hand off to Vue router
        index_path = gui_build_dir / "index.html"
        if index_path.exists():
            html_content = index_path.read_text(encoding="utf-8")
            html_content = html_content.replace("/__BASE_PATH__", config.base_path)
            return HTMLResponse(content=html_content)
        else:
            return Response(content=f"Missing index.html file:\n{gui_build_dir / 'index.html'}", status_code=500)

    except Exception as err:  # pylint: disable=broad-except
        return Response(content=f"An error occurred: {err}", status_code=500)
