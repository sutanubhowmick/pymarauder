"""Collect the ideas a folder of books talks about.

Three sources: the index at the back, the bookmarks, and phrases that come up again and again.
They give more than we need, and Jev throws out what is not an idea.
"""

import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from itertools import pairwise

LONGEST = 5  # words in the name of an idea
FEW = 4  # an idea must come up in this many passages, or there is too little to read about it
WORD = re.compile(r"[a-z0-9]+")
# Words that never start or end the name of an idea.
SMALL_WORDS = """
a about above across after again al all along also always an and another any apart are around as
at away be because been before being below between both but by called can cannot case cases
certain chapter corresponding could de did different discussed do does each ed either eq eqn eqs
et etc even every example exercise far few fig figure find follow following for from further get
give given gives had hand has have he hence her here his how however i if in indeed instead into
is it its itself just kind know la last let like lot made make many may more most much must my
near need next no nor not note now obtain of on only or other our out over own page part
particular quite rather ref same sample section see seen set several shall she should show shown
side similar similarly simply since so some still such take taken term terms than that the their
them then there therefore these they thing this those through thus to too total toward towards
under up us use used using various very via was way ways we well were what when where whether
which while who whose why will with within without would write written yet you your
"""
# "Dirac equation" is an idea, "equation above" is not. "Second law" is one, "the second" is not.
NEVER_FIRST = {"equation", "problem", "box"}
NEVER_LAST = {"general", "zero", "first", "second", "third", "left", "right", "two", "one", "three"}
NEVER_LAST |= {"simple", "new"}


@dataclass
class Idea:
    key: str  # how the name is compared: "lorentz transformation"
    name: str  # how it is shown: "Lorentz transformation"
    sources: set = field(default_factory=set)  # index, bookmark, phrase, inside
    places: dict = field(default_factory=dict)  # passage number -> how often it comes up there
    also: list = field(default_factory=list)  # other names for it

    @property
    def full_name(self):
        """With its other names, because a book may use one of those."""
        return f"{self.name} (also: {', '.join(self.also[:3])})" if self.also else self.name


def singular(word):
    """Rough, but the same for the name and for the text, which is all that matters."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("sses", "xes", "ches", "shes")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


SMALL = {form for word in SMALL_WORDS.split() for form in (word, singular(word))}


def plain(text):
    """Lower case, no accents, no 's."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'"))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"'s?\b", "", text)


def words_of(text):
    return [singular(word) for word in WORD.findall(plain(text))]


def key_of(name):
    return " ".join(words_of(name))


def looks_like_a_name(key):
    words = key.split()
    return (
        0 < len(words) <= LONGEST
        and words[0] not in SMALL | NEVER_FIRST
        and words[-1] not in SMALL | NEVER_LAST
        and all(len(word) > 1 or word == "a" for word in words)
        and not any(word.isdigit() for word in words)
        and max(map(len, words)) > 3
    )


def from_index(book):
    """'Lorentz transformation, 44, 120' -> Lorentz transformation"""
    for number in book.lists:
        if number > len(book.pages) * 0.8:
            for line in book.pages[number - 1].splitlines():
                if found := re.match(r"\s*([^\W\d_][^,\d]{2,50}?)\s*,\s*\d", line):
                    yield found.group(1)


def from_bookmarks(book):
    """'5.2 Parity, time reversal and charge conjugation' gives three names."""
    for *_, title in book.headings:
        title = re.sub(r"^(chapter|part|lecture|appendix)?\s*[\dA-Z.]{0,6}[.:)]?\s+", "", title)
        yield from re.split(r"\s*[,:;()?!&/–—]\s*|\s+(?:and|or|of the|in|for|with|from)\s+", title)


def from_phrases(book, often=8):
    """Two or three words that keep coming together, such as 'path integral'."""
    count = Counter()
    for number, page in enumerate(book.pages, 1):
        if number in book.lists:
            continue
        for sentence in re.split(r"[^\w\s'’-]+", page):
            words = words_of(sentence)
            for size in (2, 3):
                for i in range(len(words) - size + 1):
                    part = words[i : i + size]
                    key = " ".join(part)
                    if not SMALL.intersection(part) and looks_like_a_name(key):
                        count[key] += 1
    return [phrase for phrase, times in count.items() if times >= often]


def collect(books):
    """Every possible name, with where it came from."""
    found, inside = defaultdict(set), defaultdict(set)
    for book in books:
        for source, names in (
            ("index", from_index(book)),
            ("bookmark", from_bookmarks(book)),
            ("phrase", from_phrases(book)),
        ):
            for name in names:
                key = key_of(name)
                if looks_like_a_name(key):
                    found[key].add(source)
                    for word in key.split():
                        inside[word].add(key)
    for word, names in inside.items():  # "qubit" is in "qubit gate", "single qubit rotation"...
        if len(names) >= 4 and looks_like_a_name(word):
            found[word].add("inside")
    return found


def locate(found, texts):
    """Look for the names in the passages. `texts` is {passage number: text}."""
    places, spellings = defaultdict(Counter), defaultdict(Counter)
    for number, text in texts.items():
        text = unicodedata.normalize("NFC", text)
        raw = list(re.finditer(r"[^\W_]+(?:['’]s\b)?", text))
        words = [" ".join(words_of(word.group())) for word in raw]
        joined = [  # does this word belong with the next one? Not across a comma or a full stop
            re.fullmatch(r"[\s‐-―-]*", text[a.end() : b.start()]) is not None
            for a, b in pairwise(raw)
        ]
        i = 0
        while i < len(words):
            size = 1
            while size < LONGEST and i + size < len(words) and joined[i + size - 1]:
                size += 1
            while size and " ".join(words[i : i + size]) not in found:  # the longest name wins
                size -= 1
            if size:
                key = " ".join(words[i : i + size])
                places[key][number] += 1
                spellings[key][text[raw[i].start() : raw[i + size - 1].end()]] += 1
            i += max(size, 1)
    return [
        Idea(key, best_spelling(spellings[key]), found[key], dict(places[key]))
        for key in places
        if len(places[key]) >= FEW
    ]


def around(text, key, size=25):
    """The words around an idea in a passage."""
    words = text.split()
    parts = key.split()
    plain_words = [" ".join(words_of(word)) for word in words]
    spots = [i for i, word in enumerate(plain_words) if parts[0] in word.split()]
    whole = [i for i in spots if key in " ".join(plain_words[i : i + len(parts)])]
    middle = (whole or spots or [0])[0]
    return " ".join(words[max(0, middle - size) : middle + size])


def defines(text, key):
    """Does it read like a definition? 'is called a qubit', 'a qubit is'"""
    before, after = "called|known as|define|definition of", "is|are|mean|refer to"
    pattern = rf"\b({before})( an?| the)? {key}\b|\b{key} ({after})\b"
    return re.search(pattern, " ".join(words_of(text))) is not None


def best_spelling(count):
    """The usual spelling, but one thing rather than many, and Capitals only for names."""
    total = Counter()
    for spelling, times in count.items():
        total[spelling.lower()] += times
    usual = [s for s, times in total.items() if times >= 0.2 * max(total.values())]
    best = min(usual, key=lambda s: (len(s), -total[s], s))
    same = {s: times for s, times in count.items() if s.lower() == best}
    name = max(same, key=lambda s: (not (s.isupper() and len(s) > 5), same[s], s))
    if name.isupper() and len(name) > 5:  # it was only ever seen in a CAPITAL heading
        name = name.capitalize()
    return name[:1].upper() + name[1:]
