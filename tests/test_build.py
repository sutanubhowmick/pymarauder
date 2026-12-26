"""The whole build on three small made-up books, with a stand-in for Jev."""

import json

import pytest
from fakes import FakeJev

from pymarauder import MapError
from pymarauder import build as steps
from pymarauder.jev import Jev
from pymarauder.read import Book
from pymarauder.store import open_map

FILL = "Some plain words fill this page so that every passage has enough to read about nature. " * 9
TEXT = (
    "An event is a point in space and time. The interval is what two events have between them. "
    "The metric is the rule that gives the interval. The curvature is found from the metric. "
)
OTHER = TEXT.replace("The interval", "The separation").replace("the interval", "the separation")
NAMES = ["Event", "Interval", "Separation", "Metric", "Curvature", "Defined"]


def make_book(name, text):
    pages = [f"{text} {FILL} defined" for _ in range(6)]
    return Book(name, pages, frozenset(), [(1, 0, word) for word in NAMES])


@pytest.fixture
def folder(tmp_path, monkeypatch):
    books = {"one.pdf": TEXT, "two.pdf": TEXT, "three.pdf": OTHER}
    for name in books:
        (tmp_path / name).write_bytes(b"")
    monkeypatch.setattr(steps, "read_book", lambda pdf: make_book(pdf.name, books[pdf.name]))
    return tmp_path


def run(folder, fake, limit=1.0):
    db = open_map(folder, create=True)
    jev = Jev(fake, db, limit)
    steps.build(folder, db, jev, say=lambda text: None)
    return db, jev


def arrows_of(db):
    rows = db.execute(
        "SELECT a.name, b.name, rounds FROM arrows JOIN ideas a ON a.id = first "
        "JOIN ideas b ON b.id = second"
    )
    return {(row[0], row[1]): row[2] for row in rows}


ORDER = ["Event", "Interval", "Metric", "Curvature"]


def test_a_map_is_made(folder):
    db, _ = run(folder, FakeJev(ORDER, same=[("Interval", "Separation")]))
    ideas = {row["name"]: json.loads(row["also"]) for row in db.execute("SELECT * FROM ideas")}
    assert ideas["Interval"] == ["Separation"]  # another book's word for it
    assert "Defined" not in ideas and "Separation" not in ideas
    assert {("Event", "Interval"), ("Interval", "Metric"), ("Metric", "Curvature")} <= set(
        arrows_of(db)
    )
    assert ("Curvature", "Metric") not in arrows_of(db)


def test_every_arrow_and_idea_leads_to_a_page(folder):
    db, _ = run(folder, FakeJev(ORDER))
    passages = {row["id"] for row in db.execute("SELECT id FROM passages")}
    for row in db.execute("SELECT evidence FROM arrows"):
        assert json.loads(row["evidence"]) and set(json.loads(row["evidence"])) <= passages
    without = "SELECT count(*) FROM ideas WHERE id NOT IN (SELECT idea_id FROM readings)"
    assert db.execute(without).fetchone()[0] == 0


def test_the_agent_looks_again_with_other_passages_when_unsure(folder):
    fake = FakeJev(ORDER, unsure=[("Event", "Interval")])
    db, _ = run(folder, fake)
    looks = [c for c in fake.calls if "passages" in c and {c["a"], c["b"]} == {"Event", "Interval"}]
    assert len(looks) == steps.LOOKS
    assert len({json.dumps(look["passages"]) for look in looks}) == steps.LOOKS
    assert ("Event", "Interval") not in arrows_of(db)  # still unsure, so no arrow


def test_a_second_build_asks_nothing_new(folder):
    first, _ = run(folder, FakeJev(ORDER))
    before = arrows_of(first)
    fake = FakeJev(ORDER)
    second, jev = run(folder, fake)
    assert fake.calls == [] and jev.asked == 0
    assert arrows_of(second) == before


def test_the_limit_stops_it_and_answers_are_kept(folder, monkeypatch):
    monkeypatch.setattr("pymarauder.jev.BLOCK", 2)
    with pytest.raises(MapError, match="limit"):
        run(folder, FakeJev(ORDER), limit=0.000005)
    db = open_map(folder)
    assert db.execute("SELECT count(*) FROM answers").fetchone()[0] > 0
    assert db.execute("SELECT count(*) FROM ideas").fetchone()[0] == 0  # no half map
    _, jev = run(folder, FakeJev(ORDER))
    assert jev.reused > 0


def test_a_failed_request_keeps_the_others(folder):
    from typesafe_sdk import TypeSafeError

    class Broken(FakeJev):
        def system_one(self, state, questions, model=None):
            if state.get("name") == "Metric":
                raise TypeSafeError("no connection")
            return super().system_one(state, questions, model)

    with pytest.raises(MapError, match="saved"):
        run(folder, Broken(ORDER))
    db = open_map(folder)
    assert db.execute("SELECT count(*) FROM answers").fetchone()[0] >= 4


def test_ideas_are_not_joined_through_a_chain():
    """A is B, and B is C, but Jev says A is not C: then C stays apart."""
    from types import SimpleNamespace

    import numpy as np

    from pymarauder.ideas import Idea

    ideas = [
        Idea(n.lower(), n, set(), {i: 9 - i}) for i, n in enumerate(["Alpha", "Beta", "Gamma"])
    ]
    shelf = SimpleNamespace(texts=["alpha", "beta", "gamma"])
    search = SimpleNamespace(vector_of=lambda idea: np.array([1.0, 0.0]))
    score = {("Alpha", "Beta"): 0.95, ("Beta", "Gamma"): 0.9, ("Alpha", "Gamma"): 0.1}
    jev = SimpleNamespace(
        ask=lambda jobs, progress: [
            {"same": score[job[0]["first"]["name"], job[0]["second"]["name"]]} for job in jobs
        ]
    )
    joined, count = steps.join_same(ideas, shelf, search, jev, None)
    assert count == 1
    assert sorted((i.name, tuple(i.also)) for i in joined) == [("Alpha", ("Beta",)), ("Gamma", ())]


def test_no_map_yet_says_what_to_do(tmp_path):
    with pytest.raises(MapError, match="marauders-map build"):
        open_map(tmp_path)


def test_an_idea_one_book_explains_at_length_beats_a_word_all_books_mention(folder):
    from pymarauder.ideas import Idea

    books = [make_book(f"{n}.pdf", TEXT * 9) for n in range(4)]
    shelf = steps.Shelf(books)
    starts = [min(n for n in shelf.book if shelf.book[n] == b) for b in range(4)]
    deep = Idea("qubit", "Qubit", {"index"}, dict.fromkeys(range(starts[1]), 1))
    wide = Idea("vice versa", "Vice versa", {"phrase"}, dict.fromkeys(starts, 1))
    assert shelf.weight(deep) > shelf.weight(wide)


def test_the_agent_looks_further_for_a_page_that_explains_an_idea():
    """The idea comes up often in many places, but only a quiet passage near the end explains it."""
    from types import SimpleNamespace

    from pymarauder.ideas import Idea
    from pymarauder.search import Search

    use = "We rotate the qubit, then the qubit, then one more qubit, and measure. " + "spin " * 187
    text = use * 12 + "A state of two levels is called a qubit. " + "spin " * 191
    shelf = steps.Shelf([Book("a.pdf", [text], frozenset(), [])])
    places = {n: t.lower().count("qubit") for n, t in shelf.texts.items() if "qubit" in t}
    good = {n for n, t in shelf.texts.items() if "called a qubit" in t}
    asked = []

    def ask(jobs, progress):
        asked.append(jobs)
        return [
            {x: 0.9 if "called a qubit" in material[x] else 0.1 for x in questions}
            for material, questions in jobs
        ]

    ideas = [Idea("qubit", "Qubit", {"index"}, places)]
    search = Search(shelf.texts)
    readings = steps.find_readings(ideas, shelf, search, SimpleNamespace(ask=ask), None)
    assert len(asked) == 2  # not in the first five, but in the second look
    assert readings[0][0][0] in good and len(readings[0]) == 5
