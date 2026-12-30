# Problems and limits

## What it cannot do

- **Be right every time.** Every arrow is a judgment by an AI model. I haven't compared the arrows with a list of
  correct answers, so I can't tell you what share is right. Open
  [Why it is on the path](app.md#why-it-is-on-the-path) and check what looks odd.
- **Find a good page for everything.** In my map of nine books, 195 of 1,300 ideas have none. These are often
  basic words, such as *electron*, that books for students use without explaining.
- **Tell levels apart.** If an advanced book and a first book use the same word, their ideas can end up on one path.
  The [white paper](paper/index.md#11-what-it-gets-wrong) shows an example. Fewer steps often help.
- **Read formulas.** Text taken from a PDF contains formulas only as a jumble of signs. Jev judges the words around them.
- **Read scans.** A PDF that is only pictures has no text, so it is left out of the map.
- **Explain anything itself.** It opens the book. The understanding is up to you.

What was tested: nine physics books in English, on one Mac, with Chrome. I haven't tried other subjects, other
languages, Windows, Linux, Safari or Firefox.

## When it goes wrong

**"pdftotext was not found" or "pdftohtml was not found".** Install poppler: `brew install poppler` on a Mac, `sudo apt install poppler-utils` on
Ubuntu, `sudo dnf install poppler-utils` on Fedora. Then open a new terminal.

**"Your TypeSafe key was not found".** The program looks for a file named `.env` in the folder your terminal is in, not in the folder
with the books. Go to the right folder, or name the file: `--env path/to/.env`.

**"TypeSafe did not accept your key".** The key is wrong or was deleted. Make a new one in the
[console](https://console.typesafe.ai/keys).

**"There are no PDFs in ...".** The PDFs must be directly in the folder you name. Folders inside it are not read.

**"... has almost no text. It is probably a scan without text."** This book is left out, and the map is made from the others. If you
want it on the map, give it a text layer with a text recognition (OCR) program and build again. Version 0.1.0 stopped here
instead: update with `pipx upgrade pymarauder`.

**"... could not be read. It may be damaged or need a password."** This book is left out, too. Try to open it in a PDF viewer. If that
fails, download it again.

**"None of these books can be used".** Every PDF in the folder is a scan or can't be opened. The message says which.

**"Stopped at your limit".** All answers are saved. Run the same command again with a higher `--limit`.

**"Jev stopped answering".** The connection broke, or you sent too much at once. Answers so far are saved. Run the same command
again.

**"There is no map yet".** Make one first with `marauders-map build`.

**"... is no longer in the folder of your books."** The map remembers each book by its file name. Put the file back under its old name.

**The page shows no book, only an empty space.** The app uses the PDF reader of your browser. Try Chrome.

**An idea is missing.** An idea needs a name of at most five words, in at least four passages. It may also be listed under
another name.

**The page is right, but the section is wrong.** Sections come from the bookmarks in the PDF. Problems at the end of a chapter often
have no bookmark, so they are counted to the section before.

**I renamed a book, and the build asks for money again.** Jev sees the title of the book with every passage, and the title comes from the file
name. With a new name, it is a new question.

**Something else.** Please [open an issue](https://github.com/sutanubhowmick/pymarauder/issues) with your operating system and the
message you saw. Never attach the map file: it contains the text of your books.

## Start again from zero

Delete `marauders-map.db` in the folder with your books, then build again. This also deletes the saved answers, so you pay
for all of them again.
