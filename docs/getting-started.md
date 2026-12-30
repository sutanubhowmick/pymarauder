# Getting started

First [install Marauders-map](install.md). Then you choose some books, make the map once, and open it.

## 1. Choose your books

Put the PDFs in one folder. Choose books about **one subject**, so that they talk about the same ideas.
Several books are better than one: if one book uses a word without explaining it, another may explain it.

- The PDFs must contain text. If you can select a sentence with the mouse, it is fine. A scan that is only
  pictures is left out of the map.
- Parts of the books are sent to a company, TypeSafe. Use books you are allowed to share.
  [Privacy](privacy.md) has the details.
- Give the files good names first. The app makes the title from it: `idema-quantum-mechanics.pdf` becomes
  *Idema Quantum Mechanics*.

With the `.env` file from the installation, your folder now looks like this:

```text
maps/
├── .env
└── books/
    ├── idema-quantum-mechanics.pdf
    ├── levy-quantum-mechanics.pdf
    └── ...
```

## 2. Make the map

Open a terminal in the folder that has `.env` in it, here `maps`:

```bash
marauders-map build books
```

It reads the books on your computer and lists them. If it can't use one, it leaves it out and says why. Then it
asks before it sends anything. Type `y` to go on. This is the real output for my nine physics books, after the list:

```text
Parts of these books are sent to Jev (TypeSafe). Limit: about $3.00.
Answers from earlier runs are used again for free.
Go on? [y/N] y
Read 9 books: 5,072 passages
Found 1,881 names that could be ideas
  Is it an idea?            1,881 of 1,881
Kept 1,385 ideas
  Same idea, other name?    4,770 of 4,770
Joined 85 that were other names for the same idea
  Where is it explained?    1,300 of 1,300
  Where is it explained?      290 of 290
  Where is it explained?      161 of 161
Found a good explanation for 1,105 of them
  Which comes first?        7,963 of 7,963
  Which comes first?        2,009 of 2,009
  Which comes first?        1,508 of 1,508
The agent looked again at 2,009 pairs of ideas that were not clear at first
Drew 2,748 arrows
```

Two questions come up three times. When Jev isn't sure, the program looks for better pages and asks again, at
most twice.

It takes some minutes. My first map, with 14,619 requests to Jev, was done in less than seven.

**You can stop at any time** with Ctrl+C. Finished answers are saved. Run the same command again, and it goes
on from there. Nothing is paid for twice.

The last lines say what it cost.

## 3. Open it

```bash
marauders-map open books
```

```text
Marauders-map is open in your browser: http://127.0.0.1:8511
To close it, press Ctrl+C here.
```

Your browser opens by itself. If it doesn't, open the address from the terminal. Keep the terminal open: the
app runs as long as this command does.

## 4. Follow a path

![The start page with 24 topics](images/start-page.jpg)

Type what you want to learn, or press one of the topics. You get the ideas that lead to it, from left to
right. Start with step 1, read the page it opens, and go on to the next one.

If you know the first ideas already, make the path shorter with **How far back should the path start?**

[Using the app](app.md) shows the rest.

## When you add a book

Put it in the folder and run the build again:

```bash
marauders-map build books
```

Answers from before are used again where nothing has changed. But a new book also changes which pages fit best, so expect
more questions than for the new book alone.
