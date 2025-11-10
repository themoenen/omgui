"""
GUI launcher and installer.

- Check if GUI frontend is installed and has correct version, (re)install if not
- If the server is already running, open the GUI in a browser
- If the server is not running, start it in a separate thread
- Loops until Ctrl+C is pressed (unless running in Jupyter or block_thread=False)
"""

import os
import json
import time
import socket
import atexit
import uvicorn
import logging
import webbrowser
import urllib.parse
from threading import Thread

# OMGUI
from omgui.spf import spf
from omgui.main import app
from omgui import config, ctx
from omgui.util import gui_install
from omgui.util.jupyter import nb_mode
from omgui.util.logger import get_logger
from omgui.util.general import is_port_available, next_avail_port, wait_for_port


# Logger
logger = get_logger()

GUI_SERVER = None
NOTEBOOK_MODE = nb_mode()
ABORT_LAUNCH = False


class GUIThread(Thread):
    """
    Thread class that allows us to shut down
    the sub-process from the main thread.
    """

    def __init__(self, app, host, port):
        super().__init__()
        self.app = app
        self.host = host
        self.port = port
        self.active = True
        self.server = None

    def run(self):
        _config = uvicorn.Config(self.app, host=self.host, port=self.port, log_level="error")
        self.server = uvicorn.Server(_config)
        self.server.run()

    def is_running(self):
        """Check if the server is running."""
        return self.active

    def shutdown(self):
        """Shut the server down."""
        if self.server:
            self.server.should_exit = True
        self.join()
        self.active = False
        _print_shutdown_msg(self.host, self.port)


def gui_init(
    path: str = None,
    data: dict = None,
    block_thread: bool = True,
    ignore_headless: bool = False,
):
    """
    Check if the GUI frontend is installed and start the server.

    If this GUI frontend code is not installed, suggest to install it.
    Frontend code gets installed at /omgui/gui/client. If that folder
    is missing or if the version number in .version does not match
    the version of the omgui package, the frontend is re-installed.

    Parameters
    ----------
    path : str, optional
        The path to load. If none is provided, the browser is not opened
        automatically, unless running in Jupyter where we open the filebrowser
        by default.
    data : dict, optional
        A data dictionary that will be stringified, encoded and passed
        to the GUI via the ?data= query parameter.
        This is no longer used, but may be useful in the future.
    block_thread : bool, optional
        If True (default), block the main thread until Ctrl+C is pressed.
        Without it, ctrl+C crashes application, but sometimes we need to
        be able to execute code after the gui_init() call.
    ignore_headless : bool, optional
        If True, do not switch to headless mode in Jupyter notebooks.
        This is used by chartviz and molviz sub-modules, which don't
        have headless mode.
    """

    # A: Jupyter or config: wrap up immediately
    if NOTEBOOK_MODE or block_thread is False:
        _gui_init(path, data, ignore_headless)
        return

    # B: block main thread
    # --> allow Ctrl+C to stop it elegantly
    try:
        _gui_init(path, data, ignore_headless)
        while not ABORT_LAUNCH:
            time.sleep(1)
    except KeyboardInterrupt:
        # Ctrl+C was pressed --> atexit handles this
        print("\r", end="")
        logger.info("Ctrl+C detected, shutting down...")
    finally:
        # Redundant, but to be safe
        _cleanup()


def _gui_init(path: str = None, data: dict = None, ignore_headless: bool = False):
    # Install the GUI frontend if needed
    gui_install.ensure()

    # Parse potential data into a URL string
    query = "?data=" + urllib.parse.quote(json.dumps(data)) if data else ""

    # If the server is already running, don't launch it again
    if path and GUI_SERVER and GUI_SERVER.is_running():
        __open_browser(GUI_SERVER.host, GUI_SERVER.port, path, query, ignore_headless)
        return

    # Launch the server
    host, port = __start_server()
    if not host and not port:
        return

    # Open the GUI
    in_background = True
    url = f"http://{host}:{port}{config.base_path}"
    if path:
        in_background = False
        url = __open_browser(host, port, path, query, ignore_headless)

    if not NOTEBOOK_MODE:
        _print_launch_msg(url, in_background)


def __start_server():
    """
    Launch the GUI web server in a separate thread.
    """
    global GUI_SERVER
    global ABORT_LAUNCH

    # Determine port and host
    host = config.host
    port = config.port
    if config.fixed_port():
        # Custom port not available --> fail & abort
        if not is_port_available(host, port):
            _print_launch_fail_msg(host, port)
            ABORT_LAUNCH = True
            return None, None
    else:
        port = next_avail_port(config.host, config.port)

    # Lower logging level for certain libraries
    _log = logging.getLogger("uvicorn")
    _log.setLevel(logging.ERROR)
    _log = logging.getLogger("cinemol.model")
    _log.setLevel(logging.ERROR)

    # Spin up the GUI API in a separate thread
    # so it doesn't block your application.
    GUI_SERVER = GUIThread(app, host, port)
    GUI_SERVER.start()

    # Wait for the server to start
    if not wait_for_port(host, port, timeout=5.0):
        raise RuntimeError("Server failed to start in time")

    return host, port


def __open_browser(host, port, path, query, ignore_headless: bool = False):
    # Compile the URL to be opened in the browser
    headless = "headless/" if NOTEBOOK_MODE and not ignore_headless else ""
    module_path = f"/{headless}{path}" if path else headless
    url = f"http://{host}:{port}{config.base_path}{module_path}{query}"

    logger.info("Opening GUI in browser: %s", url)

    # Jupyter --> Render iframe
    if NOTEBOOK_MODE:

        # Rendering the iframe in the traditional way doesn't let
        # us style it, so we have to use a little hack, rendering
        # our iframe using HTML. Jupyter doesn't like our hack, so
        # we also have to suppress the warning.
        # The "regular" way of rendering the iframe would be:
        #
        #   from IPython.display import IFrame, display
        #   iframe = IFrame(src=f'http://{host}:{port}', width='100%', height=700)
        #   display(iframe)

        import warnings
        from IPython.display import HTML, display

        width = "100%"
        height = 700

        with warnings.catch_warnings():
            # Disable the warning about the iframe hack
            warnings.filterwarnings("ignore", category=UserWarning)

            # Styled buttons: reload & open in browser
            btn_id = "btn-wrap-" + str(round(time.time()))
            style = f"""
            <style>
                #{btn_id} {{ height:12px; right:20px; display:flex; flex-direction:row-reverse; position:relative }}
                #{btn_id} a {{ color:#393939; width:24px; height:24px; padding:4px; box-sizing:border-box; background:white }}
                #{btn_id} a:hover {{ color: #0f62fe }}
            </style>
            """
            _reload_icn = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M9 14C10.1867 14 11.3467 13.6481 12.3334 12.9888C13.3201 12.3295 14.0892 11.3925 14.5433 10.2961C14.9974 9.19975 15.1162 7.99335 14.8847 6.82946C14.6532 5.66558 14.0818 4.59648 13.2426 3.75736C12.4035 2.91825 11.3344 2.3468 10.1705 2.11529C9.00666 1.88378 7.80026 2.0026 6.7039 2.45673C5.60754 2.91085 4.67047 3.67989 4.01118 4.66658C3.35189 5.65328 3 6.81331 3 8V11.1L1.2 9.3L0.5 10L3.5 13L6.5 10L5.8 9.3L4 11.1V8C4 7.0111 4.29324 6.0444 4.84265 5.22215C5.39206 4.39991 6.17295 3.75904 7.08658 3.38061C8.00021 3.00217 9.00555 2.90315 9.97545 3.09608C10.9454 3.289 11.8363 3.76521 12.5355 4.46447C13.2348 5.16373 13.711 6.05465 13.9039 7.02455C14.0969 7.99446 13.9978 8.99979 13.6194 9.91342C13.241 10.8271 12.6001 11.6079 11.7779 12.1574C10.9556 12.7068 9.98891 13 9 13V14Z" fill="currentColor"/></svg>'
            _launch_icn = '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M13 14H3C2.73489 13.9996 2.48075 13.8942 2.29329 13.7067C2.10583 13.5193 2.00036 13.2651 2 13V3C2.00036 2.73489 2.10583 2.48075 2.29329 2.29329C2.48075 2.10583 2.73489 2.00036 3 2H8V3H3V13H13V8H14V13C13.9996 13.2651 13.8942 13.5193 13.7067 13.7067C13.5193 13.8942 13.2651 13.9996 13 14Z" fill="currentColor"/><path d="M10 1V2H13.293L9 6.293L9.707 7L14 2.707V6H15V1H10Z" fill="currentColor"/></svg>'
            _reload_btn = f"<a href=\"#\" onclick=\"event.preventDefault(); document.querySelector('#{btn_id} + iframe').src=document.querySelector('#{btn_id} + iframe').src;\">{_reload_icn}</a>"
            _launch_btn = f'<a target="_blank" href="{url.replace("/headless", "")}">{_launch_icn}</a>'
            buttons_html = f'<div id="{btn_id}">{_launch_btn}{_reload_btn}</div>'

            # Experimental fix for JupyterLab
            # - - -
            # JupyterLab renders the iframe inside a container with 20px right
            # padding, however this is not the case in Jupyter Notebook. As a
            # workaround, we force 20px extra onto the iframe width in JupyterLab
            # to counteract this padding. There's no official way to detect the
            # difference between JupyterLab and Jupyter Notebook, so this is a
            # bit of a hack. May break in future versions of Jupyter.
            is_jupyterlab = "JPY_SESSION_NAME" in os.environ
            jl_padding_correction = "width:calc(100% + 20px)" if is_jupyterlab else ""

            # Render iframe & buttons
            iframe_html = f'{style}{buttons_html}<iframe src="{url}" crossorigin="anonymous" width="{width}" height="{height}" style="border:solid 1px #ddd;box-sizing:border-box;{jl_padding_correction}"></iframe>'
            display(HTML(iframe_html))

    # CLI or python script --> Open browser
    else:
        socket.setdefaulttimeout(1)
        webbrowser.open(url, new=1)

    return url


def gui_shutdown(silent=False):
    """
    Shutdown the GUI server if it is running.
    """

    # Clear all working copy molsets in the /wc_cache folder
    workspace_path = ctx().workspace_path()
    cache_dir = workspace_path / "._openad" / "wc_cache"
    if os.path.exists(cache_dir):
        for file in os.listdir(cache_dir):
            os.remove(os.path.join(cache_dir, file))

    # Shutdown the server
    if GUI_SERVER and GUI_SERVER.is_running():
        GUI_SERVER.shutdown()
    elif not silent:
        spf.error("The GUI server is not running")


def _cleanup():
    """
    Cleanup function to be called at exit of the main process.
    """
    gui_shutdown(silent=True)


# Stylized launch message for the web server
def _print_launch_msg(url, in_background=False):
    if in_background:
        spf(
            [
                "<yellow>OMGUI SERVER RUNNING</yellow>",
                f"<link>{url.rstrip('/')}</link>",
            ],
            pad=1,
        )
    else:
        spf(
            [
                "<yellow>LAUNCHING OMGUI SERVER:</yellow>",
                f"<link>{url.rstrip('/')}</link>",
            ],
            pad=1,
        )


def _print_launch_fail_msg(host, port):
    spf.error(
        [
            f"💀 Failed to launch OMGUI server at {host}:{port}",
            f"<yellow>Port {port} is already in use</yellow>",
            "If the port is occupied by another OMGUI server, you can",
            f"shut it down by visiting <link>http://{host}:{port}/shutdown</link>",
            "---",
            "Note that if you don't configure a custom port, OMGUI will",
            "look for the next available port by itself.",
        ],
        pad=1,
    )


# Stylized shutdown message for the web server
def _print_shutdown_msg(host, port):
    spf.success(
        [
            "OpenAD GUI shutdown complete",
            f"🚫 {host}:{port}",
        ],
        pad=1,
    )


atexit.register(_cleanup)
