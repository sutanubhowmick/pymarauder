"""Start the app: a small web server that only this computer can reach."""

import os
import socket
import subprocess
import sys
import time
import urllib.request
import webbrowser
from contextlib import closing
from pathlib import Path

from pymarauder import MapError

ADDRESS = "127.0.0.1"  # this computer only
PORT = 8511
SCRIPT = Path(__file__).with_name("app.py")
SERVER = Path(__file__).with_name("server.py")  # the app and the PDFs
FOLDER = "MARAUDERS_MAP_FOLDER"  # tells the app which books to show
OPTIONS = {
    "server.address": ADDRESS,
    "server.headless": "true",
    "browser.gatherUsageStats": "false",
    "server.fileWatcherType": "none",
    "client.toolbarMode": "minimal",
    "logger.hideWelcomeMessage": "true",
    "theme.base": "light",
    "theme.primaryColor": "#7a4b1e",
    "theme.backgroundColor": "#fbf6ea",
    "theme.secondaryBackgroundColor": "#f1e7cf",
    "theme.textColor": "#33261a",
}


def free_port():
    for port in (PORT, 0):
        with closing(socket.socket()) as test:
            try:
                test.bind((ADDRESS, port))
            except OSError:
                continue
            return test.getsockname()[1]
    raise MapError("No free port was found for the app.")


def start(folder):
    port = free_port()
    options = [f"--{name}={value}" for name, value in OPTIONS.items()]
    server = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(SERVER), f"--server.port={port}", *options],
        env={**os.environ, FOLDER: str(Path(folder).expanduser().resolve())},
    )
    return server, f"http://{ADDRESS}:{port}"


def wait_until_ready(server, url, seconds=60):
    direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if server.poll() is not None:
            raise MapError("The app could not start. See the messages above.")
        try:
            with direct.open(f"{url}/_stcore/health", timeout=2):
                return
        except OSError:
            time.sleep(0.1)
    raise MapError("The app did not start in time. Please try again.")


def run(folder):
    """Run the app until Ctrl+C."""
    server, url = start(folder)
    try:
        wait_until_ready(server, url)
        print(f"Marauders-map is open in your browser: {url}\nTo close it, press Ctrl+C here.")
        webbrowser.open(url)
        server.wait()
    except KeyboardInterrupt:
        print("\nMarauders-map is closed.")
    finally:
        server.terminate()
        server.wait(10)
