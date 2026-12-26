from pymarauder.ideas import around, collect, defines, key_of, locate, looks_like_a_name, words_of
from pymarauder.read import Book, cut, drop_running_lines, is_list, join_lines, read_titles


def book(pages, lists=(), headings=()):
    return Book("a-small-book.pdf", pages, frozenset(lists), list(headings))


def test_spellings_get_the_same_key():
    assert key_of("Lorentz Transformations") == key_of("lorentz-transformation")
    assert key_of("Noether’s theorem") == key_of("Noether theorem")
    assert key_of("Schrödinger") == "schrodinger"


def test_what_can_be_a_name():
    assert looks_like_a_name(key_of("proper time"))
    assert not looks_like_a_name(key_of("time does"))
    assert not looks_like_a_name(key_of("of mass"))
    assert not looks_like_a_name(key_of("x y"))


def test_names_come_from_index_bookmarks_and_phrases():
    index = "\n".join(
        f"{name}, 1" for name in ["Proper time", *(f"Thing{c}" for c in "abcdefghijkl")]
    )
    text = "The path integral is a sum. " * 9
    made = book(
        [text, text, text, text, index], {5}, [(1, 0, "2.1 Parity, time reversal and spin")]
    )
    found = collect([made])
    assert found["proper time"] == {"index"}
    assert found["path integral"] == {"phrase"}
    assert found["parity"] == found["time reversal"] == found["spin"] == {"bookmark"}


def test_the_longest_name_wins_and_commas_separate():
    found = {"metric": {"index"}, "inverse metric": {"index"}}
    texts = {n: "The inverse metric is here. No inverse, metric or other." for n in range(4)}
    ideas = {idea.key: idea for idea in locate(found, texts)}
    assert ideas["inverse metric"].places == {0: 1, 1: 1, 2: 1, 3: 1}
    assert ideas["metric"].places == {0: 1, 1: 1, 2: 1, 3: 1}


def test_a_name_is_shown_the_way_books_write_it():
    found = {key_of(n): {"index"} for n in ("four-vector", "Lorentz transformation")}
    texts = {n: "FOUR-VECTORS. A four-vector and the Lorentz transformation." for n in range(4)}
    assert {idea.name for idea in locate(found, texts)} == {"Four-vector", "Lorentz transformation"}


def test_index_and_contents_pages_are_left_out_of_the_passages():
    index = "\n".join(f"idea {'x' * n}, {n}, {n + 3}" for n in range(1, 20))
    assert is_list(index)
    assert not is_list("\n".join(["This is an ordinary line of text in a book"] * 20))
    passages = cut(book(["word " * 300, index], {2}))
    assert {p.page for p in passages} == {1}


def test_passages_remember_their_page_and_share_words():
    passages = cut(
        book([" ".join(f"a{n}" for n in range(200)), " ".join(f"b{n}" for n in range(200))])
    )
    assert [p.page for p in passages] == [1, 1, 2]
    assert passages[0].text.split()[-1] == passages[1].text.split()[39]


def test_running_titles_go_but_text_stays():
    pages = [
        f"Chapter 2 Waves\nText {'abcdefgh'[n]} of page\nmore words {n}\n{n}" for n in range(8)
    ]
    clean = drop_running_lines(pages)
    assert "Waves" not in clean[0]
    assert "Text a of page" in clean[0]


def test_words_cut_at_the_end_of_a_line_are_joined():
    assert join_lines("a transfor-\nmation of ﬁelds") == "a transformation of fields"
    assert words_of("Fields’ energies") == ["field", "energy"]


def test_around_finds_the_whole_name():
    text = (
        "The time is late. " + "word " * 40 + "Then proper time, the time of one clock, is shown."
    )
    assert "proper time," in around(text, key_of("Proper time"), 5)
    assert around("no such idea here", "metric", 2) == "no such"


def test_famous_names_are_not_thrown_out():
    for name in (
        "Dirac equation",
        "General relativity",
        "Second law",
        "Quantum number",
        "Zero-point energy",
        "Two-body problem",
        "Particle in a box",
        "Simple harmonic oscillator",
    ):
        assert looks_like_a_name(key_of(name)), name
    for name in ("equation above", "in general", "the second"):
        assert not looks_like_a_name(key_of(name)), name


def test_a_passage_knows_where_it_ends():
    passages = cut(book(["a1 " * 100, "b1 " * 100]))
    assert (passages[0].page, passages[0].last) == (1, 2)


def test_a_passage_knows_its_chapter_and_section():
    pages = ["Waves " + "w1 " * 170 + "Interference Of Light " + "x1 " * 300, "y1 " * 200]
    headings = [(1, 0, "2 Waves"), (1, 1, "2.1 Interference of light"), (2, 0, "3 Sound")]
    passages = cut(book(pages, headings=headings))
    assert passages[0].section == "2 Waves"  # most of it comes before the next title
    assert passages[1].section == "2 Waves › 2.1 Interference of light"
    assert passages[-1].section == "3 Sound"


def test_titles_are_read_from_the_text_and_tables_are_not():
    pages = [
        "1.1 First thing\ntext\n9.5 Metres of rope",
        "1.2 ? Dust\n5.95 8.34",
        "2.1 THIRD",
        "59.52 Metres",
    ]
    titles = [title for _, _, title in read_titles(pages, frozenset())]
    assert titles == ["1.1 First thing", "1.2 Dust", "2.1 THIRD"]


def test_titles_from_the_text_do_not_stick():
    pages = ["1.1 First thing\n" + "a1 " * 200, "2.3 Second thing\n" + "b1 " * 200]
    made = book(pages, headings=read_titles(pages, frozenset()))
    assert [p.section for p in cut(made)][-1] == "2.3 Second thing"


def test_what_reads_like_a_definition():
    assert defines("Such a system is called a qubit.", "qubit")
    assert defines("Qubits are two-level systems.", "qubit")
    assert not defines("We measure the first qubit and stop.", "qubit")
