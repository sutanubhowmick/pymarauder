"""Draw the white paper's figures and print its numbers, from a finished map.

    python scripts/paper_figures.py books

It goes through the build once more with the answers saved in books/marauders-map.db. Jev is never
contacted, and the map is only read. It needs matplotlib.
"""

from __future__ import annotations

import argparse
import io
import json
import re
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
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Rectangle

from pymarauder import build as b
from pymarauder.ideas import SMALL, collect, locate, words_of
from pymarauder.jev import PRICE, Jev, fingerprint
from pymarauder.order import path_to, without_circles, without_shortcuts
from pymarauder.read import list_pdfs, read_book
from pymarauder.search import Search, unit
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
FIELDS = {
    "Special relativity": "#d9660f",
    "General relativity": "#12876b",
    "Quantum mechanics": "#2b62a9",
    "Quantum fields": "#a0459c",
}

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
        self.search = search = Search(shelf.texts)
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
        self.saved = {
            table: [dict(row) for row in db.execute(f"SELECT * FROM {table}")]
            for table in ("books", "passages", "ideas", "readings", "arrows", "answers")
        }

    def path(self, name, back=4):
        return path_to(self.number[name], self.direct, self.place, back)

    def name(self, n):
        return self.ideas[n].name

    def best(self, n):
        """(book, first page, score) of the best explanation."""
        passage, score = self.readings[n][0]
        book = self.shelf.books[self.shelf.book[passage]].file
        return SHORT[book][0], self.shelf.pages[passage][0], score

    def where(self, passage):
        """Book and page, such as Crowell 39."""
        book = self.shelf.books[self.shelf.book[passage]].file
        return f"{SHORT[book][0]} {self.shelf.pages[passage][0]}"

    def words(self):
        """The table of words that the search makes and then forgets: (counts, table)."""
        counts = np.zeros((len(self.search.numbers), len(self.search.columns)), dtype=np.float32)
        for row, passage in enumerate(self.search.numbers):
            for word in words_of(self.shelf.texts[passage]):
                if len(word) > 2 and word not in SMALL and word in self.search.columns:
                    counts[row, self.search.columns[word]] += 1
        table = unit(np.log1p(counts) * self.search.weights)
        assert np.allclose(unit(table @ self.search.directions), self.search.vectors, atol=1e-4)
        return counts, table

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
    fig.savefig(file, format="svg", metadata={"Date": None}, facecolor="white", dpi=300)
    plt.close(fig)
    shorter = re.sub(  # two decimals are plenty, and a third of the size
        r' d="[^"]+"', lambda d: re.sub(r"(\.\d\d)\d+", r"\1", d[0]), file.getvalue()
    )
    (OUT / f"{name}.svg").write_text(shorter, encoding="utf-8")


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


def table(m):
    """A corner of the table of words: how often, and what it becomes."""
    counts, weighted = m.words()
    shown = ("black", "hole", "mass", "energy", "metric", "rocket", "qubit", "gate")
    columns = [m.search.columns[w] for w in shown]
    rows = [m.search.row[n] for n in (428, 5041, 4834, 1701, 4509, 3400)]
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH, 2.15), layout="constrained", sharey=True)
    for ax, values, title, style in (
        (axes[0], counts, "How often the word comes up", "{:.0f}"),
        (axes[1], weighted, "The value in the table", "{:.2f}"),
    ):
        part = values[np.ix_(rows, columns)]
        shade = matplotlib.colors.LinearSegmentedColormap.from_list("", ["#ffffff", "#7ba6d6"])
        ax.pcolormesh(part / part.max(), cmap=shade, vmin=0, vmax=1, edgecolor=HAIR, lw=0.5)
        for (y, x), value in np.ndenumerate(part):
            ax.text(x + 0.5, y + 0.5, style.format(value) if value else "0", ha="center",
                    va="center", fontsize=7.2, color=INK if value else GREY)  # fmt: skip
        ax.set(title=title, ylim=(len(rows), 0))
        ax.xaxis.tick_top()
        ax.set_xticks(np.arange(len(shown)) + 0.5, shown, color=INK, fontsize=7.2)
        ax.set_yticks(np.arange(len(rows)) + 0.5,
                      [m.where(m.search.numbers[n]) for n in rows], color=INK)  # fmt: skip
        ax.tick_params(length=0)
        ax.spines[["left", "bottom"]].set_visible(False)
    print(f"table {weighted.shape}, {np.count_nonzero(weighted) / weighted.size:.2%} not zero,")
    print(f"  {np.count_nonzero(weighted, axis=1).mean():.0f} for each passage")
    save(fig, "table")


def mini(m):
    """Five real passages and five words, small enough to work out by hand."""
    words = ("momenergy", "momentum", "energy", "qubit", "gate")
    rows = [m.search.row[n] for n in (4878, 4833, 4823, 3395, 3448)]
    counts, table_ = m.words()
    counts = counts[np.ix_(rows, [m.search.columns[w] for w in words])].astype(float)
    recipes = np.abs(np.linalg.svd(counts, full_matrices=False)[2][:2]).T[:, ::-1]
    short = counts @ recipes
    print(f"small example: keeps {(short**2).sum() / (counts**2).sum():.0%}")
    for what, rows_ in (
        ("words", unit(counts)),
        ("2 numbers", unit(short)),
        ("all words", table_[rows]),
        ("150 numbers", m.search.vectors[rows]),
    ):
        print(f"  {what}: {rows_[0] @ rows_[2]:.2f}, {rows_[3] @ rows_[4]:.2f}")
    fig, ax = canvas(2.1)
    size, high, top = 0.5, 0.235, 1.6
    warm, cold = "#fbe3d1", "#d6e4f5"

    def grid(x, values, style, heads, group):
        for (y, k), value in np.ndenumerate(values):
            on = abs(value) > 0.005
            fill = (warm if group(k) else cold) if on else "white"
            corner = (x + k * size, top - (y + 1) * high)
            ax.add_patch(Rectangle(corner, size, high, fc=fill, ec=HAIR, lw=0.5))
            spot = (x + (k + 0.5) * size, top - (y + 0.5) * high)
            say(ax, *spot, style.format(value) if on else "0", 7.4, INK if on else GREY)
        for k, head in enumerate(heads):
            say(ax, x + (k + 0.5) * size, top + 0.1, head, 6.6)

    for y, row in enumerate(rows):
        name = m.where(m.search.numbers[row])
        say(ax, 1.17, top - (y + 0.5) * high, name, 7, ha="right")
    grid(1.23, counts, "{:.0f}", words, lambda k: k < 3)
    say(ax, 3.87, top - 2.5 * high, "×", 12)
    for y, word in enumerate(words):
        say(ax, 4.57, top - (y + 0.5) * high, word, 6.6, ha="right")
    grid(4.62, recipes, "{:.2f}", ("recipe 1", "recipe 2"), lambda k: k == 0)
    say(ax, 5.74, top - 2.5 * high, "=", 12)
    grid(5.87, short, "{:.1f}", ("number 1", "number 2"), lambda k: k == 0)
    heads = ((1.23, "1. Count the words"), (4.05, "2. Two recipes"), (5.8, "3. Two numbers"))
    for x, text in heads:
        say(ax, x, 1.97, text, 8, NAVY, ha="left", weight="bold")
    save(fig, "mini")


def squeeze(_):
    """The whole table made narrow, drawn to scale."""
    fig, ax = canvas(2.05)
    scale = 1.72 / 6944  # inches for one row or column
    top, high, wide, thin = 1.82, 5072 * scale, 6944 * scale, 150 * scale
    middle = top - high / 2
    ax.add_patch(Rectangle((0.75, top - high), wide, high, fc=PALE, ec=BLUE, lw=0.8))
    say(ax, 0.75 + wide / 2, middle, "table of words\n35 million values", 7.6)
    say(ax, 0.75 + wide / 2, top + 0.11, "6,944 words", 7.2, MUTED)
    say(ax, 0.64, middle, "5,072 passages", 7.2, MUTED, rotation=90)
    say(ax, 0.75 + wide / 2, top - high - 0.13, "141 MB in memory", 7.2, MUTED)
    say(ax, 2.85, middle, "×", 13)
    ax.add_patch(Rectangle((3.4, top - wide), thin, wide, fc=ORANGE, ec=ORANGE, lw=0.4))
    say(ax, 3.42, top + 0.11, "150 recipes", 7.2, ORANGE)
    say(ax, 3.29, middle, "6,944 words", 7.2, MUTED, rotation=90)
    say(ax, 4.05, middle, "=", 13)
    ax.add_patch(Rectangle((4.7, top - high), thin, high, fc=NAVY, ec=NAVY, lw=0.4))
    say(ax, 4.72, top + 0.11, "150 numbers", 7.2, NAVY)
    say(ax, 4.59, middle, "5,072 passages", 7.2, MUTED, rotation=90)
    say(ax, 4.85, middle, "one row is the\nvector of a passage", 7.6, NAVY, ha="left")
    say(ax, 4.72, top - high - 0.13, "3 MB in memory", 7.2, MUTED)
    save(fig, "squeeze")


def plane(m):
    """Two of the 150 numbers: their recipes, and where they put the passages."""
    words = list(m.search.columns)
    fig = plt.figure(figsize=(WIDTH, 3.1))
    for k, (left, turn) in {1: (0.085, 1), 2: (0.31, 1)}.items():
        recipe = m.search.directions[:, k] * turn
        order = np.argsort(recipe)
        ends = [*order[::-1][:6], *order[:6][::-1]]
        ax = fig.add_axes([left, 0.1, 0.13, 0.78])
        spots = [*range(6), *range(7, 13)]
        ax.barh(spots, recipe[ends], color=[BLUE] * 6 + [ORANGE] * 6, height=0.66)
        ax.axvline(0, color=MUTED, lw=0.6)
        ax.set(ylim=(12.7, -0.7), xticks=[], title=f"Number {k + 1}")
        ax.set_yticks(spots, [words[i] for i in ends], color=INK, fontsize=7)
        ax.tick_params(length=0)
        ax.spines[["bottom", "left"]].set_visible(False)
        print(f"number {k + 1}:", [(words[i], round(float(recipe[i]), 2)) for i in ends])
    names_ = list(FIELDS)
    field = np.array([names_.index(SHORT[m.shelf.books[m.shelf.book[n]].file][1])
                      for n in m.search.numbers])  # fmt: skip
    spots = m.search.vectors[:, [1, 2]]
    for i, name in enumerate(FIELDS):
        ax = fig.add_axes([0.525 + 0.245 * (i % 2), 0.55 - 0.46 * (i // 2), 0.225, 0.36])
        ax.scatter(*spots.T, s=0.8, color=HAIR, lw=0, rasterized=True)
        ax.scatter(*spots[field == i].T, s=1.6, color=BLUE, lw=0, rasterized=True)
        ax.axhline(0, color=GREY, lw=0.5)
        ax.axvline(0, color=GREY, lw=0.5)
        ax.set_title(name, fontsize=7.6)
        ax.set(xlim=(-0.72, 0.62), ylim=(-0.62, 0.72), xticks=[], yticks=[])
        if i > 1:
            ax.set_xlabel("number 2", fontsize=7, color=MUTED, labelpad=2)
        if not i % 2:
            ax.set_ylabel("number 3", fontsize=7, color=MUTED, labelpad=2)
    save(fig, "plane")


def quick(m):
    """How random recipes turn into good ones."""
    _, weighted = m.words()
    pair = weighted[:, [m.search.columns["energy"], m.search.columns["mass"]]].astype(float)
    round_trip = pair.T @ pair
    strength, turned = np.linalg.eigh(round_trip)
    best = np.abs(turned[:, -1])
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(WIDTH, 2.75), layout="constrained", width_ratios=(1.15, 1)
    )
    dots = pair[(pair > 0).any(axis=1)]
    left.scatter(*(dots.T / 0.42), s=5, color=GREY, alpha=0.5, lw=0, zorder=1)
    left.plot(*np.outer(best, (0, 1.32)), color=ORANGE, lw=1.4, zorder=2)
    left.text(1.06, 0.93, "best recipe", color=ORANGE, fontsize=7.4, ha="left")
    angle = np.arctan2(best[1], best[0]) + np.radians(85)
    recipe = np.array([np.cos(angle), np.sin(angle)])
    for step in range(5):
        off = np.degrees(np.arccos(recipe @ best))
        print(f"  after {step} rounds: {recipe.round(2)}, {off:.0f} degrees from the best")
        lighter = 0.45 * (1 - step / 4)
        colour = tuple(part + lighter for part in matplotlib.colors.to_rgb(NAVY))
        arrow(left, (0, 0), recipe, colour, 1.5, zorder=4)
        left.text(*(recipe * 1.1), "start" if step == 0 else str(step), ha="center", va="center",
                  color=colour, weight="bold", fontsize=7.6)  # fmt: skip
        recipe = round_trip @ recipe
        recipe /= np.linalg.norm(recipe)
    left.set(xlim=(-0.75, 1.55), ylim=(-0.06, 1.2), aspect="equal", xticks=[], yticks=[])
    left.set(xlabel="energy", ylabel="mass", title="One recipe for two words")
    total = float((weighted**2).sum())
    recipes = np.random.default_rng(0).standard_normal((weighted.shape[1], 170), dtype=np.float32)
    recipes, _ = np.linalg.qr(recipes)
    kept = []
    for _ in range(5):
        kept.append(float((np.linalg.svd(weighted @ recipes, compute_uv=False)[:150] ** 2).sum()))
        recipes, _ = np.linalg.qr(weighted.T @ (weighted @ recipes))
    kept = 100 * np.array(kept) / total
    exact = 100 * np.linalg.eigvalsh(weighted @ weighted.T)[-150:].sum() / total
    print(f"kept after each round: {kept.round(1)}, the best possible: {exact:.1f}")
    right.axhline(exact, color=ORANGE, lw=1.2, ls=(0, (3, 2)))
    right.text(-0.4, exact + 0.7, f"the best possible: {exact:.1f}%", color=ORANGE, fontsize=7.4)
    right.bar(range(5), kept, color=[GREY, *[BLUE] * 3, NAVY], width=0.62)
    for x, value in enumerate(kept):
        right.text(x, value - 1.6 if value > 5 else value + 1.2, f"{value:.1f}%", ha="center",
                   va="center", color="white" if value > 5 else INK, weight="bold",
                   fontsize=7.4)  # fmt: skip
    right.set(title="All 150 recipes: what they keep", ylim=(0, 33), yticks=[], xlabel="Rounds")
    right.set_xticks(range(5), ["start", 1, 2, 3, 4], color=INK)
    right.tick_params(length=0)
    right.spines["left"].set_visible(False)
    save(fig, "quick")


def closeness(m):
    """Closeness as an angle, and as a table."""
    known = {i.name: m.search.vector_of(i) for i in m.kept}
    fig = plt.figure(figsize=(WIDTH, 2.7))
    ax = fig.add_axes([0.0, 0.03, 0.36, 0.9])
    ax.set(xlim=(-0.1, 1.32), ylim=(-0.2, 1.25), aspect="equal", title="Two angles")
    ax.axis("off")
    base = known["Length contraction"]
    arrow(ax, (0, 0), (1, 0), NAVY, 1.8)
    ax.text(0.5, -0.1, "Length contraction", ha="center", va="center", color=NAVY, weight="bold")
    for name, colour, radius in (("Lorentz contraction", BLUE, 0.42), ("Qubit", ORANGE, 0.26)):
        close = float(base @ known[name])
        angle = np.arccos(close)
        arrow(ax, (0, 0), (np.cos(angle), np.sin(angle)), colour, 1.8)
        round_ = np.linspace(0, angle, 40)
        ax.plot(radius * np.cos(round_), radius * np.sin(round_), color=colour, lw=0.9)
        text = f"{name}\n{np.degrees(angle):.0f}°, closeness {close:.2f}"
        ax.text(np.cos(angle) + 0.02, np.sin(angle) + 0.03, text, color=colour, fontsize=7.4,
                ha="center" if angle < 1 else "left", va="bottom")  # fmt: skip
    shown = ("Length contraction", "Lorentz contraction", "Momentum-energy", "Momenergy",
             "Black hole", "Neutron star", "Qubit")  # fmt: skip
    vectors = np.stack([known[name] for name in shown])
    close = vectors @ vectors.T
    ax = fig.add_axes([0.55, 0.02, 0.44, 0.72])
    shade = matplotlib.colors.LinearSegmentedColormap.from_list("", ["#ffffff", "#7ba6d6"])
    ax.pcolormesh(close, cmap=shade, vmin=0, vmax=1, edgecolor="white", lw=1.5)
    for (y, x), value in np.ndenumerate(close):
        ax.text(
            x + 0.5, y + 0.5, f"{value:.2f}", ha="center", va="center", fontsize=7.2,
            color="white" if x == y else INK, weight="bold" if 0.8 < value < 0.99 else None,
        )  # fmt: skip
    ax.set(ylim=(len(shown), 0))
    ax.xaxis.tick_top()
    heads = [textwrap.fill(name, 9, break_long_words=False) for name in shown]
    ax.set_xticks(np.arange(len(shown)) + 0.5, heads, fontsize=6, color=INK)
    ax.set_yticks(np.arange(len(shown)) + 0.5, shown, fontsize=7.4, color=INK)
    ax.tick_params(length=0)
    ax.spines[["left", "bottom"]].set_visible(False)
    _, weighted = m.words()
    long = np.array(
        [
            unit(np.log1p(list(i.places.values())) @ weighted[[m.search.row[n] for n in i.places]])
            for i in m.kept
        ]
    )
    short = np.array([m.search.vector_of(i) for i in m.kept])
    at = {i.name: n for n, i in enumerate(m.kept)}
    judged = {
        (at[job["first"]["name"]], at[job["second"]["name"]]): answer["same"]
        for (job, _), answer in zip(*m.steps[1], strict=True)
    }
    words, numbers = long @ long.T, short @ short.T
    for x, y in (
        ("Nuclear force", "Strong force"),
        ("Gravitational force", "Gravitational attraction"),
        ("Length contraction", "Lorentz contraction"),
        ("Golden rule", "Fermi's golden rule"),
        ("Momentum-energy", "Momenergy"),
        ("Length contraction", "Time dilation"),
        ("Length contraction", "Qubit"),
    ):
        one, two = at[x], at[y]
        jev = judged.get((one, two), judged.get((two, one)))
        print(f"{x}, {y}: {words[one, two]:.2f}, {numbers[one, two]:.2f}, Jev {jev}")
    alike = np.array([pair for pair, answer in judged.items() if answer >= 0.8]).T
    every = np.triu_indices(len(m.kept), 1)
    for what, (one, two) in (("the same", alike), ("all", every)):
        middle = [np.median(table_[one, two]) for table_ in (words, numbers)]
        print(f"{len(one):,} pairs, {what}: {middle[0]:.2f} with words, {middle[1]:.2f} with 150")
    save(fig, "closeness")


def searches(m):
    """The three places where vectors are compared, each with a real example."""
    known = {i.name: m.search.vector_of(i) for i in m.kept}
    start = known["Length contraction"]
    near = sorted(
        (n for n in known if n != "Length contraction"), key=lambda n: -(start @ known[n])
    )
    judged = {
        frozenset((job["first"]["name"], job["second"]["name"])): answer["same"]
        for (job, _), answer in zip(*m.steps[1], strict=True)
    }
    same = [(n, start @ known[n], judged[frozenset(("Length contraction", n))]) for n in near[:5]]
    hole = m.ideas[m.number["Black hole"]]
    ranked = m.shelf.spread(b.rank_passages(hole, m.shelf, m.search), 5)
    score = dict(m.readings[m.number["Black hole"]])
    close = lambda n, vector: m.search.vectors[m.search.row[n]] @ vector  # noqa: E731
    found = [(m.where(n), close(n, m.search.vector_of(hole)), score[n]) for n in ranked]
    pair = next(p for p in m.pairs if {m.name(p.a), m.name(p.b)} == {"Gravity", "Black hole"})
    middle = unit(m.search.vector_of(m.ideas[pair.a]) + m.search.vector_of(m.ideas[pair.b]))
    read, answer = pair.looks[0]
    both = [(m.where(n), close(n, middle), None) for n in read]
    cards = (
        ("1. The same idea?", "Length contraction", "is compared with",
         f"all {len(m.kept) - 1:,} other ideas", "the 5 closest", same,
         f"{len(m.kept) * (len(m.kept) - 1) // 2:,} pairs in all"),
        ("2. Where is it explained?", "Black hole", "is compared with",
         f"the {len(hole.places)} passages that use the name", "5, from different books", found,
         f"{sum(len(i.places) for i in m.ideas):,} comparisons in all"),
        ("3. Which comes first?", "The middle of Gravity and Black hole", "is compared with",
         f"the {len(pair.together)} passages that use both", "3, from different books", both,
         f"{sum(len(p.together) for p in m.pairs):,} comparisons in all"),
    )  # fmt: skip
    fig, ax = canvas(3.2)
    for i, (title, what, how, others, taken, rows, total) in enumerate(cards):
        x = 0.05 + 2.3 * i
        box(ax, x, 0.32, 2.2, 2.82, "white", HAIR)
        say(ax, x + 0.1, 2.98, title, 8.2, NAVY, ha="left", weight="bold")
        idea_box(ax, x + 1.1, 2.68, 2.0, what, height=0.26, size=7.2)
        say(ax, x + 1.1, 2.45, how, 6.8, MUTED)
        idea_box(ax, x + 1.1, 2.22, 2.0, others, "white", GREY, height=0.26, size=7.2)
        arrow(ax, (x + 1.1, 2.08), (x + 1.1, 1.93))
        say(ax, x + 0.1, 1.82, taken, 6.8, MUTED, ha="left")
        say(ax, x + 1.62, 1.82, "close", 6.8, BLUE, ha="right")
        say(ax, x + 2.1, 1.82, "Jev", 6.8, ORANGE, ha="right")
        for j, (name, value, jev) in enumerate(rows):
            y = 1.62 - 0.21 * j
            say(ax, x + 0.1, y, name, 7.2, ha="left")
            say(ax, x + 1.62, y, f"{value:.2f}", 7.2, BLUE, ha="right")
            if jev is not None:
                say(ax, x + 2.1, y, f"{jev:.2f}", 7.2, ORANGE, ha="right",
                    weight="bold" if jev >= b.YES else None)  # fmt: skip
        if rows is both:
            ax.plot([x + 1.76] * 2, [1.11, 1.7], color=ORANGE, lw=0.8)
            say(ax, x + 2.1, 1.41, f"{answer['enough']:.2f}", 7.2, ORANGE, ha="right")
            say(ax, x + 0.1, 0.86, "Jev reads the three together.\n0.36: they don't show enough,\n"
                "so the program looks again.", 6.8, MUTED, ha="left", linespacing=1.3)  # fmt: skip
        say(ax, x + 1.1, 0.45, total, 7, MUTED)
    say(ax, WIDTH / 2, 0.14, "Vectors choose what to read. Jev decides.", 8, NAVY, weight="bold")
    print("searches:", same, found, both, answer)
    save(fig, "searches")


def file(m):
    """The six tables of the map file, with the rows behind one step of a path."""
    saved = m.saved
    hole = next(r for r in saved["ideas"] if r["name"] == "Black hole")
    gravity = next(r for r in saved["ideas"] if r["name"] == "Gravity")
    link = next(r for r in saved["arrows"]
                if (r["first"], r["second"]) == (gravity["id"], hole["id"]))  # fmt: skip
    best = max((r for r in saved["readings"] if r["idea_id"] == hole["id"]),
               key=lambda r: r["explains"])  # fmt: skip
    text = next(r for r in saved["passages"] if r["id"] == best["passage_id"])
    book = next(r for r in saved["books"] if r["id"] == text["book_id"])
    pair = next(p for p in m.pairs if {p.a, p.b} == {m.number["Gravity"], m.number["Black hole"]})
    mark = fingerprint(*pair.question(pair.looks[1][0]))
    answer = next(r for r in saved["answers"] if r["question"] == mark)
    idea_, passage_, book_ = ORANGE, BLUE, "#1b7f5c"
    cards = {
        "ideas": (0.05, 1.82, 2.0, [
            ("id", hole["id"], idea_), ("name", hole["name"], INK), ("also", hole["also"], INK),
            ("found", f"{hole['found']} passages", INK), ("place", f"{hole['place']:.2f}", INK)]),
        "arrows": (2.3, 1.82, 2.15, [
            ("first", f"{link['first']}  (Gravity)", idea_), ("second", link["second"], idea_),
            ("strength", f"{link['strength']:.2f}", INK), ("rounds", link["rounds"], INK),
            ("evidence", link["evidence"], passage_)]),
        "answers": (4.7, 1.82, 2.18, [
            ("question", mark[:16] + "…", INK),
            *[("answer" if not i else "", f"{k} {v}", INK)
              for i, (k, v) in enumerate(json.loads(answer["answer"]).items())],
            ("tokens", f"{answer['tokens']:,}", INK)]),
        "readings": (0.05, 0.3, 2.0, [
            ("idea_id", best["idea_id"], idea_), ("passage_id", best["passage_id"], passage_),
            ("explains", best["explains"], INK)]),
        "passages": (2.3, 0.05, 2.15, [
            ("id", text["id"], passage_), ("book_id", text["book_id"], book_),
            ("page", text["page"], INK), ("last", text["last"], INK),
            ("section", text["section"][:21] + "…", INK), ("text", text["text"][:21] + "…", INK)]),
        "books": (4.7, 0.3, 2.18, [
            ("id", book["id"], book_), ("file", book["file"][:23] + "…", INK),
            ("title", book["title"], INK), ("pages", book["pages"], INK)]),
    }  # fmt: skip
    fig, ax = canvas(3.17)
    spot = {}
    for name, (x, y, width, rows) in cards.items():
        height = 0.36 + 0.185 * len(rows)
        alone = name == "answers"
        box(ax, x, y, width, height, "white", GREY if alone else BLUE)
        say(ax, x + 0.1, y + height - 0.15, name, 8.4, NAVY, ha="left", weight="bold")
        say(ax, x + width - 0.1, y + height - 0.15, f"{len(saved[name]):,} rows", 7, MUTED,
            ha="right")  # fmt: skip
        ax.plot([x, x + width], [y + height - 0.28] * 2, color=HAIR, lw=0.6, zorder=4)
        for i, (column, value, colour) in enumerate(rows):
            line = y + height - 0.39 - 0.185 * i
            spot[name, i] = line
            say(ax, x + 0.1, line, column, 7, MUTED, ha="left")
            say(ax, x + 0.72, line, str(value), 7, colour, ha="left",
                weight="bold" if colour != INK else None)  # fmt: skip

    def join(points, colour):
        ax.plot(*zip(*points, strict=True), color=colour, lw=1.1, zorder=2, solid_joinstyle="round")

    a, c = spot["ideas", 0], spot["arrows", 1]
    join([(2.05, a), (2.2, a), (2.2, c), (2.3, c)], idea_)
    r = spot["readings", 0]
    join([(0.05, a), (0.0 + 0.012, a), (0.012, r), (0.05, r)], idea_)
    r, p = spot["readings", 1], spot["passages", 0]
    join([(2.05, r), (2.17, r), (2.17, p), (2.3, p)], passage_)
    e = spot["arrows", 4]
    join([(4.45, e), (4.53, e), (4.53, p), (4.45, p)], passage_)
    p, k = spot["passages", 1], spot["books", 0]
    join([(4.45, p), (4.61, p), (4.61, k), (4.7, k)], book_)
    save(fig, "file")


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


def flat(vectors, joined, rounds=700, near=25):
    """Two numbers for each idea, so that ideas with an arrow or a close vector stay together.

    This is t-SNE, the exact version. Half of the pull comes from the arrows.
    """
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
    links = np.zeros((size, size))
    for x, y in joined:
        links[x, y] = links[y, x] = 1
    share = (share + share.T) / (4 * size) + links / (2 * links.sum())
    share = np.maximum(share, 1e-12)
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


PAGE = (WIDTH, 8.55)  # the map fills a page of the paper, in inches
POPULAR = 20  # so many ideas get their name on the map


def places(m, radius):
    """Where each idea stands on the page: joined and related ideas near each other."""
    if not hasattr(m, "spots"):
        m.spots = flat(m.vectors, m.direct)
    order = np.argsort(np.argsort(m.spots, axis=0), axis=0) / (len(m.spots) - 1)
    low, high = np.percentile(m.spots, (0.5, 99.5), axis=0)
    even = 0.6 * np.clip((m.spots - low) / (high - low), 0, 1) + 0.4 * order
    spots = even * (np.array(PAGE) - (0.3, 0.6)) + 0.15
    for _ in range(400):  # dots that touch push each other away
        gap = spots[:, None] - spots[None]
        far = np.linalg.norm(gap, axis=2) + np.eye(len(spots))
        over = np.maximum(radius[:, None] + radius[None] + 0.035 - far, 0)
        np.fill_diagonal(over, 0)
        if over.max() < 0.01:
            break
        spots = spots + 0.4 * (gap * (over / far)[..., None]).sum(axis=1)
        spots = np.clip(spots, 0.13, np.array(PAGE) - (0.13, 0.42))
    return spots


def name_place(spot, radius, size, taken):
    """The first free place for a name beside its dot, inside the page."""
    wide, high = size
    side, above = radius + wide / 2 + 0.03, radius + high / 2 + 0.02
    for way in ((0, above), (side, 0), (-side, 0), (0, -above), (side, above), (-side, above)):
        x, y = spot + way
        box = (x - wide / 2, x + wide / 2, y - high / 2, y + high / 2)
        inside = box[0] > 0 and box[1] < PAGE[0] and box[2] > 0 and box[3] < PAGE[1] - 0.3
        free = all(box[1] < o[0] or box[0] > o[1] or box[3] < o[2] or box[2] > o[3] for o in taken)
        if inside and free:
            taken.append(box)
            return x, y
    return None


def whole(m):
    """The full map: every idea is a dot, every arrow is drawn, the most popular have names."""
    field = [m.field(n) for n in range(len(m.ideas))]
    leave = np.zeros(len(field))
    for x, _ in m.arrows:
        leave[x] += 1
    radius = 0.02 + 0.0125 * np.sqrt(leave)
    spots = places(m, radius)
    fig, ax = canvas(PAGE[1])
    around = {letter: around_(m, *zoom) for letter, zoom in ZOOMS.items()}
    lines, heads, colours, widths = [], [], [], []
    for x, y in m.direct:
        way = spots[y] - spots[x]
        long = np.linalg.norm(way)
        way = way / long
        side, end = np.array([-way[1], way[0]]), spots[y] - way * (radius[y] + 0.006)
        near = any(centre in (x, y) for centre, _ in around.values())
        size = 0.075 if near else 0.055
        lines.append([spots[x], end - 0.8 * size * way])
        heads.append([end, end - size * way + side * size / 3, end - size * way - side * size / 3])
        colour = matplotlib.colors.to_rgb(INK if near else FIELDS[field[x]])
        colours.append((*colour, 1 if near else np.clip(0.75 - 0.12 * long, 0.25, 0.75)))
        widths.append(1.0 if near else 0.5)
    ax.add_collection(LineCollection(lines, colors=colours, lw=widths, zorder=2))
    solid = [(*colour[:3], min(1, colour[3] + 0.25)) for colour in colours]
    ax.add_collection(PolyCollection(heads, facecolors=solid, lw=0, zorder=3))
    ax.scatter(*spots.T, s=(144 * radius) ** 2, c=[FIELDS[name] for name in field], ec="white",
               lw=0.4, zorder=4)  # fmt: skip
    taken = []
    for letter, (centre, _) in around.items():
        ax.add_patch(Circle(spots[centre], 0.085, fc=INK, ec="white", lw=0.8, zorder=8))
        say(ax, *spots[centre], letter, 8, "white", weight="bold").set_zorder(9)
        taken.append((*(spots[centre][0] + (-0.09, 0.09)), *(spots[centre][1] + (-0.09, 0.09))))
    popular = np.argsort(-leave)[:POPULAR]
    taken += [
        (x - r, x + r, y - r, y + r)
        for (x, y), r in zip(spots[popular], radius[popular], strict=True)
    ]
    for n in popular:
        text = say(ax, 0, 0, m.name(n), 7.5 + 0.045 * leave[n], weight="bold",
                   bbox={"fc": "white", "alpha": 0.82, "ec": "none", "pad": 0.8})  # fmt: skip
        extent = text.get_window_extent(fig.canvas.get_renderer())
        size = extent.width / fig.dpi + 0.03, extent.height / fig.dpi + 0.02
        text.set_zorder(7)
        if place := name_place(spots[n], radius[n], size, taken):
            text.set_position(place)
        else:
            print("no free place for", m.name(n))
            text.remove()
    for i, (name, colour) in enumerate(FIELDS.items()):
        x = 0.1 + i * (WIDTH - 0.1) / 4
        ax.scatter(x, PAGE[1] - 0.13, s=40, color=colour, lw=0)
        say(ax, x + 0.1, PAGE[1] - 0.13, f"{name} ({field.count(name)})", 8, ha="left")
    print(f"the whole map: {len(spots):,} ideas and {len(lines):,} arrows")
    print("named:", ", ".join(f"{m.name(n)} {leave[n]:.0f}" for n in popular))
    save(fig, "map")


ZOOMS = {"A": ("Covariant derivative", 2, 2), "B": ("Uncertainty principle", 3, 1)}


def around_(m, name, back, ahead):
    """An idea with what it needs and what needs it: (its number, {idea: column})."""
    centre = m.number[name]
    depth = {centre: 0}
    for sign, start, end, steps in ((-1, 1, 0, back), (1, 0, 1, ahead)):
        near, ring = {centre}, {centre}
        for _ in range(steps):
            ring = {pair[end] for pair in m.direct if pair[start] in ring} - near
            near |= ring
        inside = [pair for pair in m.direct if pair[0] in near and pair[1] in near]
        far = dict.fromkeys(near, 0)
        for _ in near:  # the longest way to the centre, so that every arrow points right
            for pair in inside:
                if pair[start] in far:
                    far[pair[end]] = max(far[pair[end]], far[pair[start]] + 1)
        depth |= {n: sign * steps_ for n, steps_ in far.items() if n != centre}
    return centre, depth


def rows(depth, inside, bottom, height):
    """A place for every idea: its column, and next to the ideas it is joined to."""
    columns = defaultdict(list)
    for n in sorted(depth):
        columns[depth[n]].append(n)
    first, last = min(columns), max(columns)
    spot = {n: np.array([0.0, bottom + height / 2]) for n in depth}
    for _ in range(15):
        for d, group in columns.items():
            pull = {
                n: np.mean([spot[y if x == n else x][1] for x, y in inside if n in (x, y)])
                for n in group
            }
            step = min(height / len(group), 0.45)
            for i, n in enumerate(sorted(group, key=lambda n: (-pull[n], n))):
                x = 0.62 + (WIDTH - 1.25) * (d - first) / (last - first)
                y = bottom + height / 2 + step * ((len(group) - 1) / 2 - i)
                spot[n] = np.array([x, y])
    return spot


def zooms(m):
    """Two small parts of the map, with every name and every arrow."""
    fig, ax = canvas(4.35)
    for (letter, zoom), bottom, height in zip(ZOOMS.items(), (2.2, 0), (1.8, 1.5), strict=True):
        centre, depth = around_(m, *zoom)
        inside = [(x, y) for x, y in m.direct if x in depth and y in depth]
        assert all(depth[x] < depth[y] for x, y in inside), "every arrow points right"
        spot = rows(depth, inside, bottom, height)
        for x, y in inside:
            bend = "arc3,rad=-0.28" if depth[y] - depth[x] > 1 else "arc3"
            arrow(ax, spot[x] + (0.52, 0), spot[y] - (0.53, 0), MUTED, 0.9, connectionstyle=bend)
        for n, (x, y) in spot.items():
            colour = np.array(matplotlib.colors.to_rgb(FIELDS[m.field(n)]))
            face, ink = (INK, "white") if n == centre else (0.88 + 0.12 * colour, INK)
            idea_box(ax, x, y, 1.03, textwrap.fill(m.name(n), 18), face, colour, ink, 0.33, 6.9)
        top = bottom + height + 0.2
        ax.scatter(0.17, top, s=110, color=INK, lw=0)
        say(ax, 0.17, top, letter, 7.5, "white", weight="bold")
        leads = ", and what it leads to" if max(depth.values()) else ""
        title = f"What the {m.name(centre).lower()} needs{leads}"
        say(ax, 0.32, top, title, 8.5, NAVY, ha="left", weight="bold")
        print(f"{letter}: {len(depth)} ideas, {len(inside)} arrows")
    save(fig, "zooms")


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
    figures = (idea, orders, passages, names, table, mini, squeeze, plane, quick, closeness, looks,
               loop, answers, searches, circle, path, whole, zooms, parts, file, wrong)  # fmt: skip
    for figure in figures:
        if not options.only or figure.__name__ in options.only:
            figure(m)


if __name__ == "__main__":
    main()
