"""The real web server, started the way the user starts it."""

from urllib.error import HTTPError
from urllib.request import Request, build_opener

import pytest

from pymarauder.launch import start, wait_until_ready


@pytest.fixture(scope="module")
def ask(tmp_path_factory):
    folder = tmp_path_factory.mktemp("books")
    (folder / "My book.pdf").write_bytes(b"%PDF-1.4 a small book")
    (folder / "marauders-map.db").write_bytes(b"private")
    (folder / ".env").write_text("KEY=private")
    server, url = start(folder)
    try:
        wait_until_ready(server, url)
        yield lambda path, **headers: build_opener().open(
            Request(url + path, headers=headers), timeout=10
        )
    finally:
        server.terminate()
        server.wait(10)


def test_a_book_is_sent_in_parts(ask):
    with ask("/books/My%20book.pdf", Range="bytes=0-7") as answer:
        assert answer.status == 206
        assert answer.headers["Content-Type"] == "application/pdf"
        assert answer.read() == b"%PDF-1.4"


@pytest.mark.parametrize("name", ["marauders-map.db", ".env", "nothing.pdf", "..%2F..%2Fa.pdf"])
def test_nothing_else_can_be_opened(ask, name):
    with pytest.raises(HTTPError) as error:
        ask(f"/books/{name}")
    assert error.value.code in (400, 404)
