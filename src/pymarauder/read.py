"""Read the PDFs in a folder and cut them into short passages that remember their page."""

import html
import re
import shutil
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from pymarauder import MapError

WORDS = 200  # words in a passage
STEP = 160  # the next passage starts here, so neighbours share 40 words
# A line of an index or a table of contents: 'geodesic, 44, 120'
ENTRY = re.compile(r"(,\s*|\s|\.)\d{1,4}([,\s–-]+\d{1,4})*\s*(\(.*\)?)?$|(\.\s?){4,}")
SOURCE = re.compile(r"^\[\d+\]|arXiv:|\bdoi\b|Phys\. ?Rev", re.IGNORECASE)  # a list of references
FRONT = re.compile(r"contents|preface|acknowledg|foreword|cover|title|dedication", re.IGNORECASE)


class Unreadable(MapError):
    """This book cannot be used. The others still can."""


@dataclass(frozen=True)
class Passage:
    page: int  # where it starts, counted from 1 as a PDF viewer does
    last: int  # where it ends: often the same page
    text: str
    section: str = ""  # "2 Waves › 2.3 Interference"


@dataclass(frozen=True)
class Book:
    file: str
    pages: list[str]  # the clean text of every page
    lists: frozenset[int]  # pages that explain nothing: contents, index, references
    headings: list[tuple[int, int, str]]  # chapters and sections: page, depth, title

    @property
    def title(self):
        return Path(self.file).stem.replace("-", " ").replace("_", " ").title()


def find_tool(name):
    """pdftotext and pdftohtml come with poppler, a free PDF toolkit."""
    if tool := shutil.which(name):
        return tool
    raise MapError(
        f"{name} was not found. Install poppler first: brew install poppler on a Mac, "
        "sudo apt install poppler-utils on Ubuntu"
    )


def list_pdfs(folder):
    folder = Path(folder).expanduser()
    if not folder.is_dir():
        raise MapError(f"Folder not found: {folder}")
    pdfs = sorted(p for p in folder.iterdir() if p.suffix.lower() == ".pdf" and p.name[0] != ".")
    if not pdfs:
        raise MapError(f"There are no PDFs in {folder}")
    return pdfs


def read_books(pdfs):
    """The books, and for each PDF that cannot be used a sentence that says why."""

    def read(pdf):
        try:
            return read_book(pdf)
        except Unreadable as reason:
            return reason

    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(read, pdfs))
    books = [book for book in found if isinstance(book, Book)]
    left_out = [str(reason) for reason in found if isinstance(reason, Unreadable)]
    if not books:
        raise MapError("\n".join(["None of these books can be used:", *left_out]))
    return books, left_out


def read_book(pdf):
    run = subprocess.run(
        [find_tool("pdftotext"), "-q", "-enc", "UTF-8", str(pdf), "-"], capture_output=True
    )
    if run.returncode:
        raise Unreadable(f"{pdf.name} could not be read. It may be damaged or need a password.")
    raw = run.stdout.decode("utf-8", "ignore").split("\f")[:-1]
    pages = drop_running_lines(raw)
    if sum(len(p.split()) for p in pages) < 20 * len(pages):
        raise Unreadable(f"{pdf.name} has almost no text. It is probably a scan without text.")
    headings = read_bookmarks(pdf)
    start = min((page for page, _, title in headings if not FRONT.search(title)), default=1)
    lists = frozenset(n for n, page in enumerate(pages, 1) if n < start or is_list(page))
    return Book(pdf.name, pages, lists, headings or read_titles(raw, lists))


def read_bookmarks(pdf):
    """The chapters and sections a PDF viewer shows at the side: [(page, depth, title)]."""
    run = subprocess.run(
        [find_tool("pdftohtml"), "-q", "-xml", "-i", "-stdout", "-l", "1", str(pdf)],
        capture_output=True,
    )
    found, depth = [], -1
    text = run.stdout.decode("utf-8", "ignore")
    for tag, page, title in re.findall(r'<(/?outline|item page="(\d+)")>([^<]*)', text):
        if tag == "outline":
            depth += 1
        elif tag == "/outline":
            depth -= 1
        else:
            found.append((int(page), max(depth, 0), html.unescape(title).strip()))
    return found


def read_titles(pages, lists):
    """For books without bookmarks: lines such as '1.4 The Lorentz transformation'.

    Numbers in tables look the same, so only the longest run of titles that count up is kept.
    """
    found = []
    for page, text in enumerate(pages, 1):
        for line in () if page in lists else text.splitlines():
            if match := re.match(
                r"(\d{1,2}(?:\.\d{1,2}){1,2})\s+\W{0,3}(?=[A-Z].*[A-Za-z]{3})", line
            ):
                number = tuple(map(int, match.group(1).split(".")))
                title = f"{match.group(1)} {line[match.end() : 80]}"  # without a star or a dot
                found.append((number, (page, len(number) - 2, title)))
    best = []  # for each title, the longest run that ends with it
    for i, (number, _) in enumerate(found):
        fits = [  # the numbers go up, and no chapter is jumped over
            best[j] for j in range(i) if found[j][0] < number and number[0] - found[j][0][0] <= 1
        ]
        before = max(fits, key=len, default=[])
        best.append([*before, i])
    return [found[i][1] for i in max(best, key=len, default=[])]


def drop_running_lines(pages):
    """Remove the book or chapter title and the page number that repeat on every page."""

    def key(line):
        return re.sub(r"[\d\W]+", " ", line).strip().lower()

    split = [[line.strip() for line in page.splitlines() if line.strip()] for page in pages]
    edges = Counter(key(line) for lines in split for line in {*lines[:2], *lines[-2:]})
    often = {k for k, n in edges.items() if n >= max(4, len(pages) * 0.02)}
    clean = []
    for lines in split:
        last = len(lines) - 2
        kept = [x for i, x in enumerate(lines) if not ((i < 2 or i >= last) and key(x) in often)]
        clean.append("\n".join(kept))
    return clean


def is_list(page):
    lines = [line for line in page.splitlines() if len(line) > 3]
    entries = sum(bool(ENTRY.search(line)) for line in lines)
    sources = sum(bool(SOURCE.search(line)) for line in lines)
    return len(lines) >= 12 and (entries > 0.4 * len(lines) or sources > 0.15 * len(lines))


def join_lines(text):
    text = re.sub(r"(?<=[a-z])[-\u00ad¬]\s*\n\s*(?=[a-z])", "", text)  # "transfor-\nmation"
    for ligature, letters in (("ﬁ", "fi"), ("ﬂ", "fl"), ("ﬀ", "ff"), ("ﬃ", "ffi"), ("’", "'")):
        text = text.replace(ligature, letters)
    return re.sub(r"\s+", " ", text)


def cut(book):
    """The passages of a book. Contents and index pages are left out: they explain nothing."""
    words, pages, starts = [], [], {}
    for number, page in enumerate(book.pages, 1):
        if number not in book.lists:
            found = join_lines(page).split()
            starts[number] = len(words)
            words += found
            pages += [number] * len(found)
    sections = place_sections(book.headings, words, pages, starts)
    passages = []
    for start in range(0, max(len(words) - (WORDS - STEP), 1), STEP):
        part = words[start : start + WORDS]
        if part:
            middle = start + len(part) // 2
            section = next((name for at, name in reversed(sections) if at <= middle), "")
            last = pages[start + len(part) - 1]
            passages.append(Passage(pages[start], last, " ".join(part), section))
    return passages


def place_sections(headings, words, pages, starts):
    """At which word each section starts: [(word number, "chapter › section")]."""

    def letters(text):
        return re.sub(r"[^a-z]+", "", text.lower())

    placed, above = [], []
    for page, depth, title in headings:
        above = [*above[:depth], title]
        if page not in starts:
            continue
        at = starts[page]
        name = letters(re.sub(r"^[\dA-Z.]*\d[\d.]*\s+|^[A-Z]\s", "", title))[:25]
        while name and at < len(words) and pages[at] == page:
            if name.startswith(letters(words[at])[:25] or "-") and letters(
                " ".join(words[at : at + 12])
            ).startswith(name):
                break
            at += 1
        else:  # the title was not found on its page
            at = starts[page]
        full = above[0] if len(above) == 1 else f"{above[0]} › {above[-1]}"
        placed.append((max(at, placed[-1][0] if placed else 0), full))
    return placed
