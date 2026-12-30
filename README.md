# Marauders-map

Give it a folder of books about one subject. It finds the ideas in them, works out which ones you
have to learn first, and gives you a path to the one you want to understand. Every step tells you
the book, the section and the page, and shows you that page.

It never writes explanations of its own. You read the books' own words.

![The path to the uncertainty principle, through nine other ideas](https://raw.githubusercontent.com/sutanubhowmick/pymarauder/main/docs/images/path.jpg)

**[Documentation](https://sutanubhowmick.github.io/pymarauder/)** ·
**[White paper](https://sutanubhowmick.github.io/pymarauder/paper/)**
([download the PDF](https://github.com/sutanubhowmick/pymarauder/raw/main/docs/paper/marauders-map-white-paper.pdf))

## Install

You need Python 3.11 or newer, a [TypeSafe](https://typesafe.ai) key, and poppler, a free PDF
toolkit. On a Mac, with [Homebrew](https://brew.sh/):

```bash
brew install poppler pipx
```

```bash
pipx install pymarauder
```

Put your key into a file named `.env`, as `TYPESAFE_API_KEY=...`, next to the folder with your books.
For Linux, and how to get a key, see [Install](https://sutanubhowmick.github.io/pymarauder/install/).

## Use

In the folder that has `.env` in it, with your PDFs in `books`:

```bash
marauders-map build books
```

It asks before it sends anything, stops at a spending limit (`--limit`, $3.00 unless you change
it), and saves every answer. If you stop it, or add a book later, it only asks what is new. A map of
nine physics books with 1,976 pages has 1,300 ideas and costs $1.04 at the price from January 2027.

```bash
marauders-map open books
```

Choose an idea, and the app shows the path to it and opens the book at the right page. The
PDF comes straight from your folder, so reading needs no internet.

## How it works

1. **Read.** Each PDF is cut into passages of 200 words that remember their page and section.
2. **Collect.** Names come from the index, the bookmarks and phrases that keep coming back.
   [Jev](https://typesafe.ai) decides which of them are ideas a student has to learn.
3. **Join.** Different books use different words. Search suggests names with a similar meaning, and
   Jev decides if they are the same idea.
4. **Find.** For each idea, Jev picks the passages that explain it instead of only using it.
5. **Connect.** For two ideas that share passages, Jev reads up to three of them and says how sure
   it is, from 0 to 1, that one has to come before the other. If the passages do not say enough,
   the agent fetches better ones; if the answer is unclear, it asks another book.
6. **Order.** Plain code removes circles and shortcuts and puts the ideas in order.

Jev is the only AI model. The search uses vectors computed from your own books with NumPy, so there
is no model to download and no vector database. The map is one SQLite file in the books folder.

## Good to know

- **It can be wrong.** An arrow is Jev's judgment. Open "Why it is on the path" to see the pages
  behind it and decide for yourself.
- **Parts of your books are sent to TypeSafe** to be judged. Use books you are allowed to share.
- **Pages are counted as a PDF viewer does,** so they can differ from the printed number.
- **Scans need a text layer.** A PDF that is only pictures is left out of the map.
- **Do not publish the map file.** It contains the text of the books.

## Work on the code

In a copy of this repository, with poppler installed:

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -e ".[dev]"
```

```bash
.venv/bin/pytest
```

## License

Apache-2.0. This is an independent project. It is not affiliated with or endorsed by Warner Bros.
or J.K. Rowling.
