# How it works

This page is a summary. The [white paper](paper/index.md) explains each step from the start, with pictures and simple maths.

## Making the map

1. **Read.** Each PDF is cut into passages of 200 words. A passage knows its book, section and page.
2. **Collect names.** They come from the index at the back, the bookmarks, and groups of two or three words that come up again
   and again. Jev decides which of them are ideas that a student has to learn.
3. **Join names.** Books use different words for the same thing. A search finds names with a similar meaning, and Jev decides if they
   are the same idea.
4. **Find the page.** For each idea, Jev rates passages from different books: does this one explain it, or only use it?
5. **Compare pairs.** Two ideas that share passages may depend on each other. Jev reads up to three passages and says how likely it is that one
   has to come first.
6. **Look again.** If the passages don't show it, the program fetches the pages that explain the two ideas. If the answer is unclear, it asks
   another book. After three looks it stops.
7. **Put in order.** Plain code removes circles and shortcuts.

Step 6 is what makes it an *agent*: what it reads next depends on what it has just found out. In my map of nine books it looked again at 2,009 of
7,963 pairs.

## Who does what

| Jev, the AI model | Plain code |
|---|---|
| Is this an idea? | Reading the PDFs, pages and sections |
| Are these the same idea? | Collecting names |
| Does this passage explain it? | Searching |
| Which comes first? | Choosing what to read next, and when to stop |
| | Removing circles, putting ideas in order |

Jev answers with numbers and can't write text. So the map contains no text from an AI, only the books' own words. [Meet Jev](jev.md) shows a real
question and its answer.

## The search

The program makes its own vectors from your books: 150 numbers for each passage. Words that appear in the same kind of passage get similar numbers. This is
an old and simple method, latent semantic analysis. It needs no model to download, and with a few thousand passages it needs no vector database. The vectors are only in memory while the map is made. They
are not saved, because the finished map doesn't need them. The [white paper](paper/index.md) explains the search step by step, with pictures.

## The files

The finished map is one [SQLite](https://sqlite.org) file, `marauders-map.db`, in the folder with your books:

| Table | What is in it |
|---|---|
| `books` | file, title, number of pages |
| `passages` | the text, with book, section and pages |
| `ideas` | the name, other names, and where books first mention it |
| `readings` | which passages explain an idea, and how well |
| `arrows` | what comes before what, how sure Jev is, and the passages it read |
| `answers` | every answer from Jev, so nothing is paid for twice |

## The app

The app is made with [Streamlit](https://streamlit.io/) and runs on your own computer. It reads the map and never contacts Jev. A second, small part of the
server sends your PDFs to your browser, in pieces, so a large book opens quickly.
