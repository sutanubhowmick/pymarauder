import pytest
from fakes import write_pdf

from pymarauder.cli import main

TEXT = "The metric is the rule that gives the interval between two events in space and time. " * 5


def test_an_empty_folder_is_explained(tmp_path, capsys):
    assert main(["build", str(tmp_path)]) == 1
    assert "no PDFs" in capsys.readouterr().err


def test_opening_without_a_map_says_how_to_make_one(tmp_path, capsys):
    assert main(["open", str(tmp_path)]) == 1
    assert "marauders-map build" in capsys.readouterr().err


def test_nothing_is_sent_without_a_yes(tmp_path, monkeypatch, capsys):
    write_pdf(tmp_path / "a.pdf", TEXT)
    monkeypatch.setattr("builtins.input", lambda text: "n")
    monkeypatch.setattr("pymarauder.jev.connect", lambda env: pytest.fail("it connected"))
    assert main(["build", str(tmp_path)]) == 0
    assert "Nothing was sent" in capsys.readouterr().out
    assert not (tmp_path / "marauders-map.db").exists()


def test_books_left_out_are_named_before_the_question(tmp_path, monkeypatch, capsys):
    write_pdf(tmp_path / "good.pdf", TEXT)
    write_pdf(tmp_path / "scan.pdf")
    shown = []

    def answer(question):
        shown.append(capsys.readouterr().out)
        return "n"

    monkeypatch.setattr("builtins.input", answer)
    assert main(["build", str(tmp_path)]) == 0
    assert "Books for the map: 1\n  good.pdf" in shown[0]
    assert "Left out: 1\n  scan.pdf has almost no text" in shown[0]


def test_only_the_good_books_go_into_the_map(tmp_path, monkeypatch, capsys):
    from contextlib import nullcontext

    from fakes import FakeJev

    from pymarauder.store import open_map

    write_pdf(tmp_path / "good.pdf", TEXT)
    write_pdf(tmp_path / "scan.pdf")
    monkeypatch.setattr("pymarauder.jev.connect", lambda env: nullcontext(FakeJev()))
    assert main(["build", str(tmp_path), "--yes"]) == 0
    assert "The map is ready" in capsys.readouterr().out
    files = [row["file"] for row in open_map(tmp_path).execute("SELECT file FROM books")]
    assert files == ["good.pdf"]


def test_a_missing_key_is_explained(tmp_path, monkeypatch, capsys):
    write_pdf(tmp_path / "a.pdf", TEXT)
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    assert main(["build", str(tmp_path), "--yes", "--env", str(tmp_path / "none")]) == 1
    assert "TYPESAFE_API_KEY" in capsys.readouterr().err
