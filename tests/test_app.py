"""The app on a small map, without a browser."""

import re
from urllib.parse import parse_qs

import pytest
from streamlit.testing.v1 import AppTest

from pymarauder.launch import SCRIPT
from pymarauder.store import open_map, save_map


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = open_map(tmp_path, create=True)
    save_map(
        db,
        [(0, "a-book.pdf", "A book", 9)],
        [
            (n, 0, n + 1, n + 1 + n % 2, "1 Start › 1.1 First", f"Passage {n} is about something.")
            for n in range(4)
        ],
        [
            (0, "Event", [], 9, 0.1),
            (1, "Interval", ["Separation"], 8, 0.2),
            (2, "Metric", [], 7, 0.3),
        ],
        [(0, 0, 0.9), (1, 1, 0.9), (1, 0, 0.2), (2, 2, 0.8)],
        [(0, 1, 0.9, 1, [0, 1]), (1, 2, 0.8, 2, [3])],
    )
    db.close()
    monkeypatch.setenv("MARAUDERS_MAP_FOLDER", str(tmp_path))
    (tmp_path / "a-book.pdf").write_bytes(b"%PDF-1.4 a small book")
    test = AppTest.from_file(str(SCRIPT), default_timeout=20)
    test.folder = tmp_path
    return test


def labels(app):
    return [button.label for button in app.button]


def test_it_starts_with_suggestions(app):
    app.run()
    assert not app.exception
    assert labels(app)[:2] == ["Shuffle", "Metric"]  # the longest path comes first


def test_a_goal_gives_a_path_in_order(app):
    app.run()
    app.selectbox[0].select(2).run()
    assert not app.exception
    assert app.header[0].value == "The path to Metric"
    assert [x for x in labels(app) if x[0].isdigit()] == ["1. Event", "2. Interval", "3. Metric"]


def test_a_step_opens_its_pages(app):
    app.run()
    app.selectbox[0].select(2).run()
    next(b for b in app.button if b.label == "2. Interval").click().run()
    assert not app.exception
    assert app.subheader[0].value == "Interval"
    assert any("Separation" in c.value for c in app.caption)
    assert any("A book" in m.value and "pages 2 to 3" in m.value for m in app.markdown)
    assert any("1 Start › 1.1 First" in m.value for m in app.markdown)


def test_a_suggestion_opens_its_path(app):
    app.run()
    app.button[1].click().run()
    assert not app.exception
    assert app.header[0].value == "The path to Metric"


def test_there_is_no_side_bar_and_nothing_to_mark_as_known(app):
    app.run()
    app.selectbox[0].select(2).run()
    assert len(app.sidebar) == 0
    assert not app.multiselect
    assert "I know this" not in labels(app)


def test_a_box_in_the_picture_links_to_its_own_path(app):
    app.run()
    app.selectbox[0].select(2).run()
    dot = app.get("graphviz_chart")[0].proto.spec
    link = re.search(r'label="Interval".*?URL="\?(.*?)"', dot).group(1)
    assert 'label="Metric", fillcolor' in dot  # the goal itself has no link
    assert "far=" not in dot  # the usual length stays out of the address, or "Back" gets stuck
    fresh = AppTest.from_file(str(SCRIPT), default_timeout=20)
    for name, values in parse_qs(link).items():
        fresh.query_params[name] = values[0]
    fresh.run()
    assert not fresh.exception
    assert fresh.header[0].value == "The path to Interval"
    assert fresh.subheader[0].value == "Interval"


def test_shuffle_shows_other_topics(app):
    db = open_map(app.folder)
    ideas = [(n, f"Idea {n:02}", [], 9, n / 60) for n in range(60)]
    arrows = [(n, n + 1, 0.9, 1, [0]) for n in range(59)]
    save_map(
        db,
        [(0, "a-book.pdf", "A book", 9)],
        [(0, 0, 1, 1, "", "Some text.")],
        ideas,
        [(n, 0, 0.9) for n in range(60)],
        arrows,
    )
    db.close()
    app.run()
    first = labels(app)[1:]
    assert len(first) == 24 and first[0] == "Idea 59"
    app.button[0].click().run()
    assert not app.exception
    second = labels(app)[1:]
    assert len(set(second)) == 24 and second != first
    assert not {"Idea 00", "Idea 01", "Idea 02"} & set(second)  # they need too little first


def test_the_links_keep_the_chosen_length(app):
    app.run()
    app.selectbox[0].select(2).run()
    assert app.select_slider[0].value == "4 steps"
    app.select_slider[0].set_value("3 steps").run()
    assert "far=3+steps" in app.get("graphviz_chart")[0].proto.spec


def test_the_book_opens_at_the_right_page(app):
    app.run()
    app.selectbox[0].select(2).run()
    next(b for b in app.button if b.label == "2. Interval").click().run()
    books = app.get("bidi_component")
    assert len(books) == 1  # only the open tab loads a book
    assert "/books/a-book.pdf#page=2&" in str(books[0].proto)
    assert not app.expander  # the raw text of the passage is not shown


def test_a_missing_book_gives_a_message(app):
    (app.folder / "a-book.pdf").unlink()
    app.run()
    app.selectbox[0].select(2).run()
    assert not app.exception
    assert "no longer in the folder" in app.warning[0].value
    assert not app.get("bidi_component")
