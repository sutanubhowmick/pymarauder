# Install

You need four things:

- Python 3.11 or newer;
- [pipx](https://pipx.pypa.io/stable/how-to/install-pipx.html), which installs a Python program in a
  place of its own;
- [poppler](https://poppler.freedesktop.org), a free program that reads PDFs;
- a TypeSafe key, for the AI model Jev.

Marauders-map was made and tested on a Mac with an Apple chip, Python 3.15 and Chrome. It should work
on Linux, but I haven't tried it there.

Type the commands in a terminal.

## 1. Python, pipx and poppler

**Mac**, with [Homebrew](https://brew.sh/):

```bash
brew install poppler pipx
```

**Ubuntu:**

```bash
sudo apt update && sudo apt install poppler-utils pipx
```

**Fedora:**

```bash
sudo dnf install poppler-utils pipx
```

Then, on all of them:

```bash
pipx ensurepath
```

**Open a new terminal**, so that it finds the new programs.

**Windows** was not tested. Marauders-map needs poppler's programs `pdftotext` and `pdftohtml`, and
Windows must be able to find both by name.

## 2. Marauders-map

```bash
pipx install pymarauder
```

The package is called `pymarauder`, and the command is `marauders-map`:

```bash
marauders-map --version
```

```text
marauders-map 0.1.1
```

## 3. A key for Jev

Jev is the AI model that judges the books. It runs on the computers of the company that makes it,
[TypeSafe](https://typesafe.ai), so you need a key to use it.

1. Open the [TypeSafe console](https://console.typesafe.ai/) and make an account.
2. Go to [API keys](https://console.typesafe.ai/keys) and create a key. Give it a name you'll
   recognise, such as `marauders-map`.
3. Make a folder for your maps, and in it a text file with the name `.env`. Put one line in it, with your
   key after the `=`:

```text
TYPESAFE_API_KEY=
```

Jev is a paid service. Add a way to pay if the console asks for one, and set a spending limit if it
offers one.

!!! warning "This key can spend your money"
    Anyone who has it can use Jev on your account. Never paste it into a chat or a screenshot, and never
    put it on GitHub. If it gets out, delete it in the console and make a new one.

## What it costs

TypeSafe charges for the text you send, counted in **tokens**. A token is a piece of a word, about four
characters of English. Jev's answers are free.

| | |
|---|---|
| Price until 31 December 2026 | $0.021 per million tokens |
| Price from 1 January 2027 | $0.042 per million tokens |
| A map of nine books, 1,976 pages | 24.8 million tokens, $1.04 at the price from January |

You pay once for a map. Opening it and reading cost nothing. `marauders-map build` stops by itself at
$3.00, unless you [set another limit](command-line.md#make-a-map).

The prices are from [TypeSafe's documentation](https://docs.typesafe.ai/models), read on 26 December 2026.
They can change.

Next: [Getting started](getting-started.md).

## Update

```bash
pipx upgrade pymarauder
```

## Without pipx

`pip` works too, in a virtual environment:

```bash
python3 -m venv marauders-env
```

```bash
marauders-env/bin/pip install pymarauder
```

```bash
marauders-env/bin/marauders-map --version
```

## Remove it

```bash
pipx uninstall pymarauder
```

Your books and your map stay where they are. To remove the map as well, delete `marauders-map.db` in the
folder with your books.
