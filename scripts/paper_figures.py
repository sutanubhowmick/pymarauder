"""Draw the white paper's figures and print its numbers, from a finished map.

    python scripts/paper_figures.py books

It goes through the build once more with the answers saved in books/marauders-map.db. Jev is never
contacted, and the map is only read. It needs matplotlib.
"""

from __future__ import annotations

import argparse
import io
import sqlite3
import textwrap
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import median, quantiles

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

from pymarauder import build as b
from pymarauder.ideas import collect, locate
from pymarauder.jev import PRICE, Jev, fingerprint
from pymarauder.order import path_to, without_circles, without_shortcuts
from pymarauder.read import list_pdfs, read_book
from pymarauder.search import Search
from pymarauder.store import FILE

OUT = Path(__file__).resolve().parent.parent / "docs" / "paper"
INK, MUTED, NAVY, GOLD = "#1b2733", "#5c6b7a", "#1f3a5f", "#b9770e"
GREY, ORANGE, BLUE = "#a8b3bf", "#c2570c", "#2b62a9"
PALE, HAIR, WARM = "#eef3f9", "#c9d3dd", "#fdf3ea"
WIDTH = 6.93  # the text width of the page, in inches
SHORT = {  # what the figures call the nine books
    "alvarez-gaume-standard-model.pdf": ("Álvarez-Gaumé", "Quantum fields"),
    "crowell-special-relativity.pdf": ("Crowell", "Special relativity"),
    "date-quantum-field-theory.pdf": ("Date", "Quantum fields"),
    "hayman-general-relativity.pdf": ("Hayman", "General relativity"),
    "idema-quantum-mechanics.pdf": ("Idema", "Quantum mechanics"),
    "jha-hamiltonian-relativity.pdf": ("Jha", "General relativity"),
    "kinney-general-relativity.pdf": ("Kinney", "General relativity"),
    "levy-quantum-mechanics.pdf": ("Levy", "Quantum mechanics"),
    "taylor-wheeler-spacetime-physics.pdf": ("Taylor & Wheeler", "Special relativity"),
}
FIELDS = ("Special relativity", "General relativity", "Quantum mechanics", "Quantum fields")

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 8,
        "axes.titlesize": 8.5,
        "axes.titleweight": "bold",
        "axes.titlecolor": NAVY,
        "axes.titlelocation": "left",
        "axes.labelcolor": INK,
        "axes.edgecolor": "#9aa7b4",
        "axes.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.major.width": 0.6,
        "ytick.major.width": 0.6,
        "svg.hashsalt": "pymarauder",
    }
)


class Saved(Jev):
    """Answers from the map only. A question without a saved answer stops the script."""

    def __init__(self, db):
        super().__init__(None, db, 0)
        self.steps = []

    def ask(self, jobs, progress=None):
        answers = super().ask(jobs)
        self.steps.append((jobs, answers))
        return answers

    def send(self, *_):
        raise SystemExit("This map was made with other books or another version. Build it again.")


class Map:
    """Everything the build worked out, step by step."""

    def __init__(self, folder):
        db = sqlite3.connect(f"file:{folder / FILE}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        jev = Saved(db)
        with ThreadPoolExecutor(4) as pool:
            self.shelf = shelf = b.Shelf(list(pool.map(read_book, list_pdfs(folder))))
        self.names = b.join_spellings(locate(collect(shelf.books), shelf.texts))
        search = Search(shelf.texts)
        self.kept = b.keep_ideas(self.names, shelf, jev, None)
        self.ideas, self.joined = b.join_same(self.kept, shelf, search, jev, None)
        self.readings = b.find_readings(self.ideas, shelf, search, jev, None)
        self.looks_at_ideas = len(jev.steps) - 2
        self.pairs = [
            b.Pair(x, y, self.ideas, self.readings, shelf, search)
            for x, y in b.neighbours(self.ideas)
        ]
        waiting = self.pairs
        for _ in range(b.LOOKS):
            todo = [(p, found) for p in waiting if (found := p.next_passages())]
            answers = jev.ask([p.question(found) for p, found in todo])
            for (p, found), answer in zip(todo, answers, strict=True):
                p.looks.append((found, answer))
            waiting = [p for p, _ in todo if p.unsure()]
        self.drawn = dict(a for p in self.pairs if p.looks and (a := p.arrow()))
        self.arrows = without_circles({pair: a[0] for pair, a in self.drawn.items()})
        self.direct = without_shortcuts(self.arrows)
        self.steps = jev.steps
        self.tokens = dict(db.execute("SELECT question, tokens FROM answers").fetchall())
        self.place = {n: b.introduced(i, shelf) for n, i in enumerate(self.ideas)}
        self.number = {i.name: n for n, i in enumerate(self.ideas)}
        self.vectors = np.stack([search.vector_of(i) for i in self.ideas])

    def path(self, name, back=4):
        return path_to(self.number[name], self.direct, self.place, back)

    def name(self, n):
        return self.ideas[n].name

    def best(self, n):
        """(book, first page, score) of the best explanation."""
        passage, score = self.readings[n][0]
        book = self.shelf.books[self.shelf.book[passage]].file
        return SHORT[book][0], self.shelf.pages[passage][0], score

    def field(self, n):
        """The field whose books talk about the idea most."""
        count = defaultdict(int)
        for passage in self.ideas[n].places:
            count[SHORT[self.shelf.books[self.shelf.book[passage]].file][1]] += 1
        return max(FIELDS, key=lambda f: count[f])


def numbers(m):
    """What the paper says in words."""
    print(f"{len(m.shelf.books)} books, {sum(len(x.pages) for x in m.shelf.books):,} pages,")
    print(f"{len(m.shelf.texts):,} passages, {len(m.names):,} names, {len(m.kept):,} kept,")
    print(f"{m.joined} joined, {len(m.ideas):,} ideas, {len(m.pairs):,} pairs,")
    print(f"{len(m.drawn):,} arrows, {len(m.arrows):,} without circles, {len(m.direct):,} direct")
    total = 0
    for jobs, answers in m.steps:
        spent = sum(m.tokens[mark] for mark in {fingerprint(*job) for job in jobs})
        total += spent
        print(
            f"  {len(jobs):6,} requests {sum(map(len, answers)):7,} answers "
            f"{spent:11,} tokens ${spent * PRICE:.3f}"
        )
    print(f"  all: {total:,} tokens, ${total * PRICE:.2f}")
    changed = [(first(p), p.arrow()) for p in m.pairs if len(p.looks) > 1]
    print(f"looked again {len(changed):,}: removed {sum(bool(x and not y) for x, y in changed)},")
    print(f"  added {sum(bool(y and not x) for x, y in changed)}")
    for back in (1, 2, 3, 4, None):
        size = [len(path_to(n, m.direct, m.place, back)) for n in range(len(m.ideas))]
        print(f"steps {back}: median {median(size)}, 90% {quantiles(size, n=10)[8]}, {max(size)}")


def first(pair):
    """What the first look alone would have given."""
    looks, pair.looks = pair.looks, pair.looks[:1]
    arrow, pair.looks = pair.arrow(), looks
    return arrow


# --- drawing ----------------------------------------------------------------------------------


def save(fig, name):
    file = io.StringIO()
    fig.savefig(file, format="svg", metadata={"Date": None}, facecolor="white")
    plt.close(fig)
    (OUT / f"{name}.svg").write_text(file.getvalue(), encoding="utf-8")


def canvas(height):
    """An empty drawing, measured in inches from the bottom left."""
    fig = plt.figure(figsize=(WIDTH, height))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, WIDTH), ylim=(0, height))
    ax.axis("off")
    return fig, ax


def box(ax, x, y, width, height, face=PALE, edge=BLUE, lw=0.8, zorder=3):
    style = "round,pad=0,rounding_size=0.05"
    ax.add_patch(
        FancyBboxPatch(
            (x, y), width, height, boxstyle=style, fc=face, ec=edge, lw=lw, zorder=zorder
        )
    )


def arrow(ax, start, end, color=MUTED, lw=1.1, **more):
    style = {"arrowstyle": "-|>", "mutation_scale": 8, "shrinkA": 0, "shrinkB": 0, "zorder": 2}
    ax.add_patch(FancyArrowPatch(start, end, color=color, lw=lw, **(style | more)))


def say(ax, x, y, text, size=8, color=INK, ha="center", va="center", **more):
    return ax.text(x, y, text, fontsize=size, color=color, ha=ha, va=va, zorder=5, **more)


def idea_box(ax, x, y, width, text, face=PALE, edge=BLUE, color=INK, height=0.3, size=7.6):
    """A box around the point (x, y)."""
    box(ax, x - width / 2, y - height / 2, width, height, face, edge)
    say(ax, x, y, text, size, color, linespacing=1.15)


def graph(ax, m, path, left, right, bottom, top, colour=lambda n: (PALE, BLUE), under=None):
    """A path, drawn from left to right. An idea stands just before the first one that needs it."""
    inside = [(x, y) for x, y in m.direct if x in path and y in path]
    depth = {path[-1]: 0}
    for n in reversed(path[:-1]):
        depth[n] = 1 + max(depth[y] for x, y in inside if x == n)
    columns = defaultdict(list)
    for n in path:
        columns[depth[n]].append(n)
    deepest = max(columns)
    spot = {path[-1]: (right, (top + bottom) / 2)}
    for d in range(1, deepest + 1):  # each idea next to the middle of those that need it
        wish = {n: np.mean([spot[y][1] for x, y in inside if x == n]) for n in columns[d]}
        ordered = sorted(columns[d], key=lambda n: (-wish[n], path.index(n)))
        x = right - (right - left) * d / deepest
        gap = min((top - bottom) / max(len(ordered) - 1, 1), 0.62)
        middle = np.clip(
            np.mean(list(wish.values())),
            bottom + gap * (len(ordered) - 1) / 2,
            top - gap * (len(ordered) - 1) / 2,
        )
        for i, n in enumerate(ordered):
            spot[n] = (x, middle + gap * ((len(ordered) - 1) / 2 - i))
    width = min(1.12, (right - left) / deepest - 0.22)
    for x, y in inside:
        arrow(
            ax,
            (spot[x][0] + width / 2, spot[x][1]),
            (spot[y][0] - width / 2 - 0.01, spot[y][1]),
            ORANGE if colour(x)[1] == ORANGE else MUTED,
            0.9,
            connectionstyle="arc3,rad=-0.16" if depth[x] - depth[y] > 2 else "arc3",
        )
    for n in path:
        face, edge = colour(n)
        goal = n == path[-1]
        text = textwrap.fill(m.name(n), 17)
        idea_box(
            ax, *spot[n], width, text, NAVY if goal else face, NAVY if goal else edge,
            "white" if goal else INK, 0.34, 7,
        )  # fmt: skip
        if under:
            say(ax, spot[n][0], spot[n][1] - 0.235, under(n), 5.8, MUTED)


# --- the figures, in the order of the paper ---------------------------------------------------


def idea(m):
    fig, ax = canvas(2.75)
    say(ax, 0.95, 2.6, "Your books", weight="bold", color=NAVY)
    for i, book in enumerate(m.shelf.books):
        y = 2.33 - 0.25 * i
        box(ax, 0.1, y - 0.095, 1.7, 0.2, "white", HAIR)
        say(ax, 0.17, y, SHORT[book.file][0], 7, ha="left")
        say(ax, 1.74, y, f"{len(book.pages)} pages", 6.2, MUTED, ha="right")
    arrow(ax, (1.88, 1.35), (2.2, 1.35))
    box(ax, 2.25, 0.62, 1.5, 1.45)
    say(ax, 3.0, 1.86, "Marauders-map", weight="bold", color=NAVY)
    say(ax, 3.0, 1.52, "Jev judges", 7.6, ORANGE, weight="bold")
    say(ax, 3.0, 1.31, "Is it an idea? Is it\nexplained? Which is first?", 6.6, MUTED, va="center")
    say(ax, 3.0, 0.98, "Code does the rest", 7.6, BLUE, weight="bold")
    say(ax, 3.0, 0.8, "reading, searching, ordering", 6.6, MUTED)
    arrow(ax, (3.8, 1.35), (4.12, 1.35))
    say(ax, 5.5, 2.6, "Your path to an idea", weight="bold", color=NAVY)
    steps = ("Spacetime", "Curved spacetime", "Gravity", "Black hole")
    for i, name in enumerate(steps):
        n, y = m.number[name], 2.3 - 0.56 * i
        goal = name == "Black hole"
        idea_box(ax, 4.85, y, 1.25, name, *((NAVY, NAVY, "white") if goal else (PALE, BLUE)))
        book, page, _ = m.best(n)
        say(ax, 5.6, y + 0.07, book, 7, ha="left")
        say(ax, 5.6, y - 0.08, f"page {page}", 7, ORANGE, ha="left")
        if i:
            arrow(ax, (4.85, y + 0.41), (4.85, y + 0.16))
    save(fig, "idea")


def orders(m):
    """Where four books first mention the same ideas."""
    books = ["crowell", "taylor", "hayman", "kinney"]
    rows = [n for start in books for n, x in enumerate(m.shelf.books) if x.file.startswith(start)]
    shown = {"Spacetime": GREY, "Gravity": GREY, "Relative acceleration": BLUE,
             "Black hole": ORANGE}  # fmt: skip
    fig, ax = plt.subplots(figsize=(WIDTH, 2.6), layout="constrained")
    for name, colour in shown.items():
        first_seen = {}
        for passage in m.ideas[m.number[name]].places:
            book = m.shelf.book[passage]
            first_seen[book] = min(m.shelf.spot[passage], first_seen.get(book, 1))
        dots = [(x, 100 * first_seen[n]) for x, n in enumerate(rows) if n in first_seen]
        ax.plot(*zip(*dots, strict=True), "-o", color=colour, lw=1.6, ms=5, zorder=3)
        x, y = dots[-1]
        y += {"Gravity": -2.6, "Relative acceleration": 2.6}.get(name, 0)
        ax.text(x + 0.07, y, name, color=MUTED if colour == GREY else colour, va="center")
    ax.set(xlim=(-0.2, 3.85), ylim=(82, -5), xticks=range(4), ylabel="How far into the book (%)")
    ax.set_xticklabels([SHORT[m.shelf.books[n].file][0] for n in rows], color=INK)
    ax.grid(axis="y", color=HAIR, lw=0.4)
    save(fig, "orders")


def passages(_):
    """How a text is cut into passages that overlap."""
    fig, ax = canvas(1.6)
    scale, left = 0.0098, 0.75
    for start, end, page in ((0, 270, 41), (270, 560, 42)):
        ax.add_patch(
            Rectangle((left + start * scale, 1.2), (end - start) * scale, 0.26, fc="white", ec=GREY)
        )
        say(ax, left + (start + end) / 2 * scale, 1.33, f"page {page} of the PDF", 7.4, MUTED)
    say(ax, 0.1, 1.33, "The book", 7.4, NAVY, ha="left", weight="bold")
    say(ax, 0.1, 0.72, "Passages", 7.4, NAVY, ha="left", weight="bold")
    for i in range(3):
        start, y = 160 * i, 0.9 - 0.27 * i
        box(ax, left + start * scale, y - 0.1, 200 * scale, 0.21)
        label = ("page 41", "pages 41 to 42", "page 42")[i]
        say(ax, left + (start + 100) * scale, y, f"200 words, {label}", 7)
        for shared in ([start] if i else []) + ([start + 160] if i < 2 else []):
            ax.add_patch(
                Rectangle(
                    (left + shared * scale, y - 0.1), 40 * scale, 0.21,
                    fc=ORANGE, alpha=0.28, lw=0, zorder=4,
                )
            )  # fmt: skip
    say(ax, left + 205 * scale, 0.905, "the same 40 words", 7, ORANGE, ha="left")
    say(ax, left + 365 * scale, 0.635, "the same 40 words", 7, ORANGE, ha="left")
    save(fig, "passages")


def names(m):
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(WIDTH, 2.5), layout="constrained", width_ratios=(1.25, 1)
    )
    score = [answer["idea"] for answer in m.steps[0][1]]
    counts, edges, bars = left.hist(score, np.linspace(0, 1, 21), color=BLUE, ec="white", lw=0.6)
    for bar, edge in zip(bars, edges, strict=False):
        bar.set_color(BLUE if edge > b.YES - 0.01 else GREY)
        bar.set_edgecolor("white")
    left.axvline(b.YES, color=INK, lw=0.9)
    left.text(b.YES - 0.015, 560, "limit 0.6", ha="right", fontsize=7.4)
    left.text(0.02, 330, "no: Application, Detail,\nEinstein, Higher, Preliminary", fontsize=7.2,
              color=MUTED)  # fmt: skip
    left.text(b.YES + 0.02, 330, "yes: Black hole,\nMetric, Qubit", fontsize=7.2,
              color=BLUE)  # fmt: skip
    left.set(title="Is it an idea?", xlabel="Jev's answer", ylabel="Names", xlim=(0, 1))
    rows = (
        ("Names in at least\n4 passages", len(m.names)),
        ("Jev: it is an idea", len(m.kept)),
        ("Same idea joined", len(m.ideas)),
    )
    right.barh(range(3), [n for _, n in rows], color=[GREY, BLUE, NAVY], height=0.55)
    for y, (_, n) in enumerate(rows):
        right.text(n - 40, y, f"{n:,}", color="white", ha="right", va="center", weight="bold")
    right.set(title="From names to ideas", ylim=(2.6, -0.6), xticks=[])
    right.set_yticks(range(3), [text for text, _ in rows], color=INK)
    right.spines[["bottom", "left"]].set_visible(False)
    right.tick_params(length=0)
    save(fig, "names")


def looks(m):
    """How many ideas have a good explanation after each look."""
    best, good = defaultdict(float), []
    for jobs, answers in m.steps[2 : 2 + m.looks_at_ideas]:
        for (material, _), answer in zip(jobs, answers, strict=True):
            best[material["idea"]] = max(best[material["idea"]], *answer.values())
        good.append(sum(score >= b.YES for score in best.values()))
    parts = [good[0], *np.diff(good), len(m.ideas) - good[-1]]
    fig, ax = plt.subplots(figsize=(WIDTH, 1.0), layout="constrained")
    start = 0
    names = ("First look", "Second", "Third", "No good page")
    for part, colour, text in zip(parts, (NAVY, BLUE, ORANGE, HAIR), names, strict=True):
        ax.barh(0, part, left=start, color=colour, ec="white", lw=1.5, height=0.5)
        ax.text(
            start + part / 2,
            0,
            f"{part}",
            ha="center",
            va="center",
            weight="bold",
            color=INK if colour == HAIR else "white",
            fontsize=8 if part > 80 else 6.4,
        )
        aside = {"Second": -8, "Third": 10}.get(text, 0)
        ax.text(start + part / 2 + aside, 0.42, text, ha="center", fontsize=7.4, color=MUTED)
        start += part
    ax.set(xlim=(0, len(m.ideas)), ylim=(-0.3, 0.65))
    ax.axis("off")
    print("good explanation after each look:", good)
    save(fig, "looks")


def loop(_):
    fig, ax = canvas(2.5)
    idea_box(ax, 0.85, 1.55, 1.45, "Two ideas that\nshare passages", "white", GREY, height=0.5)
    idea_box(ax, 2.75, 1.55, 1.45, "Code picks\n3 passages", height=0.5)
    idea_box(ax, 4.55, 1.55, 1.3, "Jev reads them and\ngives 3 numbers", WARM, ORANGE, height=0.5)
    idea_box(ax, 6.15, 1.55, 1.3, "Code checks:\nis it clear?", height=0.5)
    arrow(ax, (1.6, 1.55), (2.0, 1.55))
    arrow(ax, (3.5, 1.55), (3.88, 1.55))
    arrow(ax, (5.22, 1.55), (5.48, 1.55))
    ax.plot([6.15, 6.15, 2.75], [1.82, 2.28, 2.28], color=MUTED, lw=1.1, zorder=2)
    arrow(ax, (2.75, 2.28), (2.75, 1.82))
    say(ax, 4.45, 2.39, "No: the passages don't connect them. Read pages that explain them", 7.2)
    say(ax, 4.45, 2.15, "No: the answer is in between. Ask another book first", 7.2)
    arrow(ax, (6.15, 1.28), (6.15, 0.83))
    say(ax, 6.07, 1.06, "Yes, or after 3 looks", 7.2, ha="right")
    result = "An arrow, or no arrow,\nwith the passages as proof"
    idea_box(ax, 5.2, 0.55, 3.2, result, "white", NAVY, height=0.5)
    box(ax, 0.12, 0.36, 0.22, 0.14)
    say(ax, 0.42, 0.43, "fixed rules, in code", 7, MUTED, ha="left")
    box(ax, 0.12, 0.62, 0.22, 0.14, WARM, ORANGE)
    say(ax, 0.42, 0.69, "a judgment, by Jev", 7, MUTED, ha="left")
    save(fig, "loop")


def answers(m):
    """The real answers for Gravity and Black hole, in two looks."""
    pair = m.pairs[
        next(
            i for i, p in enumerate(m.pairs)
            if {m.name(p.a), m.name(p.b)} == {"Gravity", "Black hole"}
        )
    ]  # fmt: skip
    gravity_first = "a_first" if m.name(pair.a) == "Gravity" else "b_first"
    hole_first = "b_first" if gravity_first == "a_first" else "a_first"
    asked = ((gravity_first, "Gravity first?"), (hole_first, "Black hole first?"),
             ("enough", "Do the passages show it?"))  # fmt: skip
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 1.7), layout="constrained", sharey=True)
    for look, (ax, (found, answer)) in enumerate(zip(axes, pair.looks, strict=True), 1):
        books = [m.shelf.books[m.shelf.book[n]].file for n in found]
        pages = [m.shelf.pages[n][0] for n in found]
        where = ", ".join(f"{SHORT[x][0]} {p}" for x, p in zip(books, pages, strict=True))
        for y, (key, _) in enumerate(asked):
            ax.barh(y, 1, color=PALE, height=0.55)
            ax.barh(y, answer[key], color=ORANGE if key == "enough" else BLUE, height=0.55)
            ax.text(1.02, y, f"{answer[key]:.2f}", va="center", weight="bold")
        ax.set(title=f"Look {look}", ylim=(2.5, -0.5), xlim=(0, 1.14), xticks=[])
        ax.set_xlabel(f"Read: {where}", fontsize=6.4, color=MUTED, loc="left")
        ax.set_yticks(range(3), [text for _, text in asked], color=INK)
        ax.spines[["bottom", "left"]].set_visible(False)
        ax.tick_params(length=0)
    print("Gravity -> Black hole:", pair.arrow())
    save(fig, "answers")


def circle(m):
    fig, ax = canvas(1.95)
    say(ax, 0.1, 1.8, "A circle", 8.5, NAVY, ha="left", weight="bold")
    spots = {"Rest energy": (0.75, 1.3), "System energy": (2.65, 1.3), "Mass": (1.7, 0.4)}
    for x, y, start, end, side in (
        ("Rest energy", "System energy", (1.27, 1.3), (2.07, 1.3), (1.67, 1.42)),
        ("System energy", "Mass", (2.5, 1.13), (2.0, 0.57), (2.5, 0.82)),
        ("Mass", "Rest energy", (1.4, 0.57), (0.9, 1.13), (0.88, 0.82)),
    ):
        pair = m.number[x], m.number[y]
        out = pair not in m.arrows
        strength = m.drawn[pair][0]
        arrow(ax, start, end, ORANGE if out else MUTED, 1.2, linestyle=(0, (3, 2)) if out else "-")
        say(ax, *side, f"{strength:.2f}" + (", left out" if out else ""), 7.2,
            ORANGE if out else INK, ha="right" if out else "center")  # fmt: skip
    for name, (x, y) in spots.items():
        idea_box(ax, x, y, 1.02 if name != "System energy" else 1.14, name)
    say(ax, 3.85, 1.8, "A shortcut", 8.5, NAVY, ha="left", weight="bold")
    spots = {"Vector": (4.3, 1.3), "Vector field": (5.3, 0.4), "Divergence": (6.3, 1.3)}
    for x, y, start, end, side in (
        ("Vector", "Vector field", (4.45, 1.13), (5.05, 0.57), (4.55, 0.82)),
        ("Vector field", "Divergence", (5.55, 0.57), (6.15, 1.13), (6.07, 0.82)),
        ("Vector", "Divergence", (4.78, 1.3), (5.81, 1.3), (5.3, 1.42)),
    ):
        pair = m.number[x], m.number[y]
        out = pair not in m.direct
        arrow(ax, start, end, ORANGE if out else MUTED, 1.2, linestyle=(0, (3, 2)) if out else "-")
        say(ax, *side, f"{m.arrows[pair]:.2f}" + (", not drawn" if out else ""), 7.2,
            ORANGE if out else INK)  # fmt: skip
    for name, (x, y) in spots.items():
        idea_box(ax, x, y, 0.94, name)
    save(fig, "circle")


def path(m):
    ideas = m.path("Black hole")
    fig, ax = canvas(3.75)
    graph(ax, m, ideas, 0.63, 6.3, 0.35, 3.45, under=lambda n: "{} {}".format(*m.best(n)[:2]))
    print("the path:", [f"{m.name(n)} ({m.best(n)[0]} {m.best(n)[1]})" for n in ideas])
    save(fig, "path")


def wrong(m):
    ideas = m.path("Twin paradox")
    odd = {m.number[x] for x in ("ADM action", "Hamiltonian constraint", "Conjugate momenta",
                                 "Variation")}  # fmt: skip
    fig, ax = canvas(3.5)
    graph(ax, m, ideas, 0.63, 6.3, 0.3, 3.25,
          colour=lambda n: (WARM, ORANGE) if n in odd else (PALE, BLUE))  # fmt: skip
    print("the path with a mistake:", [m.name(n) for n in ideas])
    save(fig, "wrong")


def flat(vectors, rounds=600, near=25):
    """Two numbers for each idea, so that close ideas stay close (t-SNE, the exact version)."""
    far = np.maximum(2 - 2 * vectors @ vectors.T, 0)
    np.fill_diagonal(far, 0)
    size = len(vectors)
    share = np.zeros((size, size))
    for i in range(size):  # the width around each point that gives it about `near` neighbours
        low, high, others = 1e-3, 1e5, np.delete(far[i], i)
        for _ in range(40):
            width = (low * high) ** 0.5
            p = np.exp(-(others - others.min()) * width)
            p /= p.sum()
            if -(p * np.log(np.maximum(p, 1e-30))).sum() > np.log(near):
                low = width
            else:
                high = width
        share[i, np.arange(size) != i] = p
    share = np.maximum((share + share.T) / (2 * size), 1e-12)
    centred = vectors - vectors.mean(axis=0)
    spots = centred @ np.linalg.svd(centred, full_matrices=False)[2][:2].T
    spots, speed = spots / spots.std() * 1e-2, 0
    for step in range(rounds):
        gap = spots[:, None] - spots[None]
        pull = 1 / (1 + (gap**2).sum(axis=2))
        np.fill_diagonal(pull, 0)
        wrong = (share * (8 if step < 150 else 1) - pull / pull.sum()) * pull
        push = 4 * (wrong[:, :, None] * gap).sum(axis=1)
        speed = (0.5 if step < 150 else 0.8) * speed - 100 * push
        spots = spots + speed
    return (spots - spots.mean(axis=0)) / np.abs(spots).max()


def whole(m):
    spots = flat(m.vectors)
    fig = plt.figure(figsize=(WIDTH, 4.75))
    grid = fig.add_gridspec(2, 4, height_ratios=(2.75, 1), left=0.01, right=0.99, top=0.96,
                            bottom=0.01, hspace=0.13, wspace=0.05)  # fmt: skip
    ax = fig.add_subplot(grid[0, :])
    turned = np.column_stack([spots[:, 0] * 1.75, spots[:, 1]])
    lines = LineCollection([turned[[x, y]] for x, y in m.direct], color=HAIR, lw=0.25, zorder=1)
    ax.add_collection(lines)
    ax.scatter(*turned.T, s=5, color=GREY, lw=0, zorder=2)
    ideas = m.path("Black hole")
    for x, y in m.direct:
        if x in ideas and y in ideas:
            arrow(ax, turned[x], turned[y], ORANGE, 1.1, mutation_scale=6, zorder=3)
    ax.scatter(*turned[ideas].T, s=16, color=ORANGE, lw=0, zorder=4)
    halo = {"facecolor": "white", "alpha": 0.8, "edgecolor": "none", "pad": 0.6}
    known = ("Black hole", "Spacetime", "Mass", "Higgs boson", "Schrödinger equation", "Spin",
             "Feynman diagram", "Twin paradox", "Hydrogen atom", "Metric", "Gauge invariance",
             "Entanglement", "Lorentz transformation")  # fmt: skip
    for name in known:
        x, y = turned[m.number[name]]
        ours = m.number[name] in ideas
        ax.scatter(x, y, s=16, color=ORANGE if ours else INK, lw=0, zorder=5)
        ax.text(x, y + 0.035, name, fontsize=7, ha="center", va="bottom", zorder=6, bbox=halo,
                color=ORANGE if ours else INK)  # fmt: skip
    ax.set_title(f"{len(m.ideas):,} ideas and {len(m.direct):,} arrows")
    ax.axis("off")
    field = np.array([FIELDS.index(m.field(n)) for n in range(len(m.ideas))])
    for i, name in enumerate(FIELDS):
        small = fig.add_subplot(grid[1, i])
        small.scatter(*turned.T, s=1.2, color=HAIR, lw=0)
        small.scatter(*turned[field == i].T, s=2.4, color=BLUE, lw=0)
        small.set_title(f"{name} ({(field == i).sum()})", fontsize=7.4)
        small.axis("off")
    save(fig, "map")


def parts(_):
    fig, ax = canvas(2.55)
    box(ax, 0.05, 0.08, 5.1, 2.4, "white", GREY, zorder=0)
    say(ax, 0.17, 2.32, "Your computer", 8, NAVY, ha="left", weight="bold")
    idea_box(ax, 0.85, 1.6, 1.25, "Your PDFs", "white", GREY, height=0.42)
    idea_box(ax, 2.65, 1.6, 1.4, "marauders-map build\nreads, asks, orders", height=0.5)
    idea_box(ax, 2.65, 0.45, 1.4, "marauders-map.db\nthe map, one file", "white", NAVY, height=0.46)
    idea_box(ax, 4.4, 0.45, 1.2, "marauders-map open\nthe app", height=0.46)
    idea_box(ax, 4.4, 1.6, 1.2, "Your browser\npath and PDF reader", "white", GREY, height=0.5)
    idea_box(ax, 6.2, 2.0, 1.25, "Jev, at TypeSafe\n(internet)", WARM, ORANGE, height=0.5)
    arrow(ax, (1.48, 1.6), (1.93, 1.6))
    arrow(ax, (2.65, 1.34), (2.65, 0.69), arrowstyle="<|-|>")
    arrow(ax, (3.36, 0.45), (3.78, 0.45))
    arrow(ax, (4.4, 0.69), (4.4, 1.34), arrowstyle="<|-|>")
    ax.plot([0.85, 0.85, 4.1, 4.1], [1.38, 1.0, 1.0, 1.0], color=MUTED, lw=1.1, zorder=1)
    arrow(ax, (4.1, 1.0), (4.1, 0.69))
    ax.plot([2.55, 2.55], [1.86, 2.13], color=ORANGE, lw=1.1, zorder=2)
    arrow(ax, (2.55, 2.13), (5.56, 2.13), ORANGE)
    say(ax, 4.1, 2.24, "short passages and questions", 7, ORANGE)
    ax.plot([5.56, 2.8], [1.95, 1.95], color=ORANGE, lw=1.1, zorder=2)
    arrow(ax, (2.8, 1.95), (2.8, 1.86), ORANGE, mutation_scale=6)
    say(ax, 4.1, 2.04, "numbers", 7, ORANGE)
    say(ax, 6.2, 1.62, "used only while\nyou build", 7, MUTED, va="top")
    save(fig, "parts")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path, help="the folder with the books and their map")
    parser.add_argument("--only", nargs="*", help="draw only these figures")
    options = parser.parse_args()
    m = Map(options.folder)
    numbers(m)
    OUT.mkdir(parents=True, exist_ok=True)
    figures = (idea, orders, passages, names, looks, loop, answers, circle, path, whole, parts,
               wrong)  # fmt: skip
    for figure in figures:
        if not options.only or figure.__name__ in options.only:
            figure(m)


if __name__ == "__main__":
    main()
