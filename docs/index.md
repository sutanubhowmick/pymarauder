# Marauders-map

Give Marauders-map a folder of books about one subject, and tell it what you want to learn. It gives
you a path: the ideas you need first, in order, ending with the one you chose. For every idea it
opens your own book at the page that explains it.

![The path to the uncertainty principle, through nine other ideas](images/path.jpg)

It never writes explanations of its own. You read the books' own words.

## Install

You need Python 3.11 or newer, [pipx](https://pipx.pypa.io/stable/how-to/install-pipx.html), and
[poppler](https://poppler.freedesktop.org), a free program that reads PDFs. On a Mac:

```bash
brew install poppler pipx
```

```bash
pipx install pymarauder
```

You also need a key for Jev, the AI model that judges the books. It is a paid service: a map of nine
books with 1,976 pages costs about one dollar. [Install](install.md) explains each step.

## In a minute

Put your PDFs in a folder, here `books`. Make the map once:

```bash
marauders-map build books
```

Then open it, as often as you like:

```bash
marauders-map open books
```

## Where next

- [Install](install.md): Python, poppler and the key, step by step.
- [Getting started](getting-started.md): choose books, make the map, follow your first path.
- [Using the app](app.md): the path, the book, and why an idea is on the path.
- [Command line](command-line.md): all options.
- [Problems and limits](problems.md): what it gets wrong, and what to try.
- [How it works](how-it-works.md): the steps, on one page.
- [Meet Jev](jev.md): what goes into the AI model, and what comes out.
- [White paper](paper/index.md): the ideas behind it, explained from the start.
- [Privacy](privacy.md): what is sent, and to whom.

## Credits

The pictures on these pages show a map of nine physics books. Their authors let everyone share them.
[Books used](books.md) names them all.

This is an independent project. It is not affiliated with or endorsed by TypeSafe, Warner Bros. or
J.K. Rowling.
