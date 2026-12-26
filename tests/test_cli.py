import pytest

from pymarauder.cli import main


def test_an_empty_folder_is_explained(tmp_path, capsys):
    assert main(["build", str(tmp_path)]) == 1
    assert "no PDFs" in capsys.readouterr().err


def test_opening_without_a_map_says_how_to_make_one(tmp_path, capsys):
    assert main(["open", str(tmp_path)]) == 1
    assert "marauders-map build" in capsys.readouterr().err


def test_nothing_is_sent_without_a_yes(tmp_path, monkeypatch, capsys):
    (tmp_path / "a.pdf").write_bytes(b"")
    monkeypatch.setattr("pymarauder.read.find_tool", lambda name: name)
    monkeypatch.setattr("builtins.input", lambda text: "n")
    monkeypatch.setattr("pymarauder.jev.connect", lambda env: pytest.fail("it connected"))
    assert main(["build", str(tmp_path)]) == 0
    assert "Nothing was sent" in capsys.readouterr().out


def test_a_missing_key_is_explained(tmp_path, monkeypatch, capsys):
    (tmp_path / "a.pdf").write_bytes(b"")
    monkeypatch.setattr("pymarauder.read.find_tool", lambda name: name)
    monkeypatch.delenv("TYPESAFE_API_KEY", raising=False)
    assert main(["build", str(tmp_path), "--yes", "--env", str(tmp_path / "none")]) == 1
    assert "TYPESAFE_API_KEY" in capsys.readouterr().err
