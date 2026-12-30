"""Which PDFs can be used. These tests read real, very small PDFs with poppler."""

import pytest
from fakes import write_pdf

from pymarauder import MapError
from pymarauder.read import list_pdfs, read_books

TEXT = "The metric is the rule that gives the interval between two events in space and time. " * 5


def test_a_scan_and_a_damaged_file_do_not_stop_the_others(tmp_path):
    write_pdf(tmp_path / "a-good.pdf", TEXT)
    write_pdf(tmp_path / "b-scan.pdf")
    (tmp_path / "c-damaged.pdf").write_bytes(b"not a PDF")
    write_pdf(tmp_path / "d-good.pdf", TEXT)
    books, left_out = read_books(list_pdfs(tmp_path))
    assert [book.file for book in books] == ["a-good.pdf", "d-good.pdf"]
    assert "the rule that gives the interval" in " ".join(books[0].pages[0].split())
    assert len(left_out) == 2
    assert "b-scan.pdf has almost no text" in left_out[0]
    assert "c-damaged.pdf could not be read" in left_out[1]


def test_without_any_usable_book_it_stops_and_names_them_all(tmp_path):
    write_pdf(tmp_path / "one.pdf")
    write_pdf(tmp_path / "two.pdf")
    with pytest.raises(MapError, match=r"(?s)None of these.*one\.pdf.*two\.pdf"):
        read_books(list_pdfs(tmp_path))


def test_missing_poppler_is_not_blamed_on_the_books(tmp_path, monkeypatch):
    write_pdf(tmp_path / "one.pdf", TEXT)
    monkeypatch.setattr("pymarauder.read.shutil.which", lambda name: None)
    with pytest.raises(MapError, match="Install poppler"):
        read_books(list_pdfs(tmp_path))
