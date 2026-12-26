"""The web server: the app, and next to it the PDFs of your books, so the browser can open them."""

import os
from pathlib import Path

import streamlit as st
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse
from starlette.routing import Route

from pymarauder.launch import FOLDER, SCRIPT


async def book(request):
    """One PDF, in the parts the browser asks for. Nothing else in the folder can be opened."""
    file = Path(os.environ[FOLDER]) / request.path_params["file"]
    if file.suffix.lower() != ".pdf" or not file.is_file():
        raise HTTPException(404)
    return FileResponse(file, media_type="application/pdf")


app = st.App(SCRIPT, routes=[Route("/books/{file}", book)])
