"""Make the map: read the books, collect ideas, and let Jev judge how they depend on each other."""

import re
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

import numpy as np

from pymarauder.ideas import Idea, around, collect, defines, key_of, locate
from pymarauder.jev import IS_IDEA, IS_SAME, WHICH_FIRST, explains
from pymarauder.order import without_circles
from pymarauder.read import cut, list_pdfs, read_book
from pymarauder.search import Search, unit
from pymarauder.store import save_map

YES = 0.6  # from here on, an answer counts as yes
SURE_SAME = 0.8  # joining two ideas by mistake does more harm than leaving them apart
LOOKS = 3  # how often the agent may look for better passages
EXERCISES = re.compile(r"problem|exercise|reference", re.IGNORECASE)  # sections that explain little
MEET = 3  # two ideas must share this many passages before we ask about them


class Shelf:
    """All passages of all books, numbered from 0."""

    def __init__(self, books):
        self.books, self.texts, self.book = books, {}, {}
        self.pages, self.section, self.spot = {}, {}, {}
        for number, book in enumerate(books):
            passages = cut(book)
            for i, passage in enumerate(passages):
                n = len(self.texts)
                self.texts[n], self.book[n] = passage.text, number
                self.pages[n], self.section[n] = (passage.page, passage.last), passage.section
                self.spot[n] = i / len(passages)  # 0 at the start of the book, 1 at the end

    def books_of(self, idea):
        return {self.book[n] for n in idea.places}

    def weight(self, idea):
        """How much the books say about it. One book that explains it at length counts, too."""
        in_book = Counter(self.book[n] for n in idea.places)
        listed = len(idea.sources & {"index", "bookmark"})
        return sum(times**0.5 for times in in_book.values()) + 2 * listed

    def shown(self, number):
        """What Jev gets to read."""
        return {
            "book": self.books[self.book[number]].title,
            "section": self.section[number],
            "text": self.texts[number],
        }

    def spread(self, numbers, count):
        """The first `count` of a ranked list, but from as many different books as possible."""
        turns, seen = [], Counter()
        for rank, n in enumerate(numbers):
            turns.append((seen[self.book[n]], rank, n))
            seen[self.book[n]] += 1
        return [n for _, _, n in sorted(turns)[:count]]


def build(folder, db, jev, say=print, progress=lambda step: lambda done, total: None, most=1500):
    with ThreadPoolExecutor(4) as pool:
        shelf = Shelf(list(pool.map(read_book, list_pdfs(folder))))
    say(f"Read {len(shelf.books)} books: {len(shelf.texts):,} passages")

    ideas = join_spellings(locate(collect(shelf.books), shelf.texts))
    search = Search(shelf.texts)
    say(f"Found {len(ideas):,} names that could be ideas")

    ideas = keep_ideas(ideas, shelf, jev, progress("Is it an idea?"))
    say(f"Kept {len(ideas):,} ideas")
    ideas, joined = join_same(ideas, shelf, search, jev, progress("Same idea, other name?"))
    say(f"Joined {joined:,} that were other names for the same idea")
    if len(ideas) > most:
        ideas = sorted(ideas, key=lambda i: (-shelf.weight(i), i.key))[:most]
        say(f"The map takes the {most:,} that the books say most about")

    readings = find_readings(ideas, shelf, search, jev, progress("Where is it explained?"))
    explained = sum(bool(found) and found[0][1] >= YES for found in readings.values())
    say(f"Found a good explanation for {explained:,} of them")
    arrows, again = draw_arrows(ideas, readings, shelf, search, jev, progress("Which comes first?"))
    kept = without_circles({pair: arrow[0] for pair, arrow in arrows.items()})
    say(f"The agent looked again at {again:,} pairs of ideas that were not clear at first")
    say(f"Drew {len(kept):,} arrows")

    save_map(
        db,
        [(n, book.file, book.title, len(book.pages)) for n, book in enumerate(shelf.books)],
        [
            (n, shelf.book[n], *shelf.pages[n], shelf.section[n], text)
            for n, text in shelf.texts.items()
        ],
        [(n, i.name, i.also, len(i.places), introduced(i, shelf)) for n, i in enumerate(ideas)],
        [(n, passage, score) for n, found in readings.items() for passage, score in found],
        [(*pair, strength, arrows[pair][1], arrows[pair][2]) for pair, strength in kept.items()],
    )


def join_spellings(ideas):
    """'World line', 'world-line' and 'worldline' are one idea. No AI is needed for that."""
    same = defaultdict(list)
    for idea in ideas:
        same[idea.key.replace(" ", "")].append(idea)
    return [join(group) for group in same.values()]


def join(group):
    """One idea out of several. The name that comes up most often is kept."""
    main, *others = sorted(group, key=lambda i: (-len(i.places), i.key))
    places = Counter(main.places)
    also = list(main.also)
    for other in others:
        places.update(other.places)
        also += [other.name, *other.also]
    sources = set().union(*(i.sources for i in group))
    return Idea(main.key, main.name, sources, dict(places), also)


def example(idea, shelf):
    """The idea in the passage that mentions it most."""
    return around(shelf.texts[max(idea.places, key=lambda n: (idea.places[n], -n))], idea.key)


def keep_ideas(ideas, shelf, jev, progress):
    jobs = [({"name": i.name, "example": example(i, shelf)}, IS_IDEA) for i in ideas]
    answers = jev.ask(jobs, progress)
    return [i for i, answer in zip(ideas, answers, strict=True) if answer["idea"] >= YES]


def join_same(ideas, shelf, search, jev, progress, near=5, least=0.6):
    """Search suggests names with the same kind of meaning, and Jev decides."""
    if len(ideas) < 2:
        return ideas, 0
    vectors = np.stack([search.vector_of(i) for i in ideas])
    close = vectors @ vectors.T
    np.fill_diagonal(close, -1)
    pairs = {
        (min(a, int(b)), max(a, int(b)))
        for a in range(len(ideas))
        for b in np.argsort(-close[a])[:near]
        if close[a, b] >= least
    }
    pairs = sorted(pairs)
    texts = [{"name": i.name, "example": example(i, shelf)} for i in ideas]
    answers = jev.ask(
        [({"first": texts[a], "second": texts[b]}, IS_SAME) for a, b in pairs], progress
    )
    score = {pair: answer["same"] for pair, answer in zip(pairs, answers, strict=True)}
    group = {n: {n} for n in range(len(ideas))}
    for a, b in sorted(score, key=lambda pair: (-score[pair], pair)):
        if score[a, b] < SURE_SAME or group[a] is group[b]:
            continue
        across = [score.get((min(x, y), max(x, y)), 1) for x in group[a] for y in group[b]]
        if min(across) >= 0.5:  # nobody in one group may clearly differ from someone in the other
            both = group[a] | group[b]
            for n in both:
                group[n] = both
    groups = {min(members): members for members in group.values()}
    joined = [join([ideas[n] for n in members]) for members in groups.values()]
    return joined, len(ideas) - len(joined)


def find_readings(ideas, shelf, search, jev, progress, count=5):
    """For each idea, the passages that explain it, best first: {idea: [(passage, score)]}.

    If none of the first ones does, the agent looks further.
    """
    ranked = [rank_passages(idea, shelf, search) for idea in ideas]
    found = {n: [] for n in range(len(ideas))}
    still_open = list(found)
    for look in range(LOOKS):
        chosen, jobs = [], []
        for n in still_open:
            used = {passage for passage, _ in found[n]}
            left = [passage for passage in ranked[n] if passage not in used]
            if look:  # the likely ones did not explain it: now try what reads like a definition
                left.sort(
                    key=lambda p, key=ideas[n].key: (
                        EXERCISES.search(shelf.section[p]) is not None,
                        not defines(shelf.texts[p], key),
                    )
                )
            if passages := dict(zip("abcdefgh", shelf.spread(left, count), strict=False)):
                chosen.append((n, passages))
                texts = {letter: shelf.texts[p] for letter, p in passages.items()}
                jobs.append(({"idea": ideas[n].name, **texts}, explains(passages)))
        for (n, passages), answer in zip(chosen, jev.ask(jobs, progress), strict=True):
            found[n] += [(passages[letter], score) for letter, score in answer.items()]
            found[n].sort(key=lambda reading: -reading[1])
        still_open = [n for n, _ in chosen if found[n][0][1] < YES]
        if not still_open:
            break
    return {n: readings[:count] for n, readings in found.items()}


def rank_passages(idea, shelf, search):
    """The passages about an idea, the most promising first."""
    meaning = search.vector_of(idea)
    rank = {
        n: float(search.vectors[search.row[n]] @ meaning) + 0.1 * min(times, 5)
        for n, times in idea.places.items()
    }
    # The place where a book first uses a word is often where it explains it.
    firsts = {min(n for n in rank if shelf.book[n] == book) for book in shelf.books_of(idea)}
    named = {n for n in rank if f" {idea.key} " in f" {key_of(shelf.section[n])} "}
    return sorted(rank, key=lambda n: (-rank[n] - 0.2 * ((n in firsts) + (n in named)), n))


def neighbours(ideas, near=5, common=4):
    """The pairs worth asking about: ideas that share passages.

    For each idea, those it is most tied to, and the more common ideas it meets most often,
    because what you need first is usually something many passages use.
    """
    where = defaultdict(list)
    for a, idea in enumerate(ideas):
        for n in idea.places:
            where[n].append(a)
    meet = Counter(pair for here in where.values() for pair in combinations(sorted(here), 2))
    size = [len(i.places) for i in ideas]
    beside = defaultdict(list)
    for (a, b), times in meet.items():
        if times >= MEET:
            beside[a].append((b, times))
            beside[b].append((a, times))
    pairs = set()
    for a, others in beside.items():
        tied = sorted(others, key=lambda o: (-o[1] / (size[a] * size[o[0]]) ** 0.5, o[0]))[:near]
        bigger = sorted((o for o in others if size[o[0]] > size[a]), key=lambda o: (-o[1], o[0]))
        pairs |= {(min(a, b), max(a, b)) for b, _ in tied + bigger[:common]}
    names = {i.key: a for a, i in enumerate(ideas)}
    for a, idea in enumerate(ideas):  # "metric" is worth asking about for "inverse metric"
        words = idea.key.split()
        for start, end in combinations(range(len(words) + 1), 2):
            b = names.get(" ".join(words[start:end]), a)
            if a != b:
                pairs.add((min(a, b), max(a, b)))
    return sorted(pairs)


class Pair:
    """The agent's work on one question: which of two ideas has to be learned first?"""

    def __init__(self, a, b, ideas, readings, shelf, search):
        self.a, self.b = a, b
        self.names = {"a": ideas[a].full_name, "b": ideas[b].full_name}
        self.looks = []  # (passages, answer)
        self.shelf = shelf
        middle = unit(search.vector_of(ideas[a]) + search.vector_of(ideas[b]))

        def fit(n):
            both = min(ideas[a].places.get(n, 0), ideas[b].places.get(n, 0), 3)
            return -(float(search.vectors[search.row[n]] @ middle) + 0.15 * both), n

        together = ideas[a].places.keys() & ideas[b].places.keys()
        self.together = sorted(together, key=fit)
        self.explained = [
            n for pair in zip(readings[a], readings[b], strict=False) for n, _ in pair
        ]

    def next_passages(self, count=3):
        """What to read next depends on what Jev said last."""
        used = {n for passages, _ in self.looks for n in passages}
        together = [n for n in self.together if n not in used]
        explained = [n for n in dict.fromkeys(self.explained) if n not in used]
        if self.looks and self.looks[-1][1]["enough"] < 0.5:  # they only stood side by side
            return (explained or together)[:count]
        if not self.looks:
            return self.shelf.spread(together, count) or explained[:count]
        books = {self.shelf.book[n] for n in used}  # unclear: hear another book first
        together.sort(key=lambda n: self.shelf.book[n] in books)
        return (together or explained)[:count]

    def question(self, passages):
        return {**self.names, "passages": [self.shelf.shown(n) for n in passages]}, WHICH_FIRST

    def verdict(self):
        """Both answers so far. Looks where the passages said enough count more."""
        weights = [max(answer["enough"], 0.05) for _, answer in self.looks]
        return tuple(
            sum(w * answer[side] for w, (_, answer) in zip(weights, self.looks, strict=True))
            / sum(weights)
            for side in ("a_first", "b_first")
        )

    def unsure(self):
        high, low = sorted(self.verdict(), reverse=True)
        if high < 0.35:
            return False  # clearly no arrow
        return high < 0.7 or high - low < 0.2 or self.looks[-1][1]["enough"] < 0.5

    def arrow(self):
        """((first, second), (strength, looks, evidence)), or None."""
        a_first, b_first = self.verdict()
        if max(a_first, b_first) < YES or abs(a_first - b_first) < 0.15:
            return None
        side, pair = (
            ("a_first", (self.a, self.b)) if a_first > b_first else ("b_first", (self.b, self.a))
        )
        best = max(self.looks, key=lambda look: look[1]["enough"] * look[1][side])
        return pair, (round(max(a_first, b_first), 4), len(self.looks), best[0])


def draw_arrows(ideas, readings, shelf, search, jev, progress):
    pairs = [Pair(a, b, ideas, readings, shelf, search) for a, b in neighbours(ideas)]
    open_pairs = pairs
    for _ in range(LOOKS):
        todo = [(pair, pair.next_passages()) for pair in open_pairs]
        todo = [(pair, passages) for pair, passages in todo if passages]
        answers = jev.ask([pair.question(passages) for pair, passages in todo], progress)
        for (pair, passages), answer in zip(todo, answers, strict=True):
            pair.looks.append((passages, answer))
        open_pairs = [pair for pair, _ in todo if pair.unsure()]
    arrows = dict(arrow for pair in pairs if pair.looks and (arrow := pair.arrow()))
    return arrows, sum(len(pair.looks) > 1 for pair in pairs)


def introduced(idea, shelf):
    """Where books introduce it, on average: 0 is the start of the book, 1 the end."""
    first = {}
    for n in idea.places:
        first[shelf.book[n]] = min(shelf.spot[n], first.get(shelf.book[n], 1))
    return sum(first.values()) / len(first)
