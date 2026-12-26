# Privacy

Marauders-map has no account and no tracking. Your PDFs and your map stay on your computer. But to
make the map, parts of your books are sent to a company, so use only books you are allowed to share.

## What is sent, and to whom

While `marauders-map build` runs, it sends requests to [TypeSafe](https://typesafe.ai), the company
that makes Jev. Each request contains one or two names of ideas, up to five passages of 200 words,
the name of the book and the section, and the questions. Together the requests can contain a large
part of a book.

The book's name is made from the name of its file. If a file name says something private, change it
before you build.

TypeSafe also sees your key and your IP address, as with any website. Its Python library adds its
own version, your version of Python and the type of your computer.

TypeSafe writes that Jev [is not trained on customers' requests or answers](https://docs.typesafe.ai/models).
Its [privacy policy](https://typesafe.ai/privacy) doesn't say how many days it keeps them. I checked both pages
on 26 December 2026. They can change, so read them yourself if this matters to you.

## What is not sent

`marauders-map open` sends nothing. The app, the map and the PDFs come from your own computer, and
reading works without internet.

Installing or updating with `pipx` or `pip` downloads the program from PyPI, which is separate from
Marauders-map.

## What it stores

One file, `marauders-map.db`, in the folder with your books. It contains the text of the books, the
ideas, the arrows and all of Jev's answers. It is not encrypted. **Don't publish or share this file**
unless you may share the books.

Your TypeSafe key is read from the file you give it, or from the environment. It isn't copied into
the map.

Your PDFs are only read. They are never changed, moved or deleted.

## Who can open the app

The app opens in your browser, but it is served by your own computer at `127.0.0.1`. Other computers
on your network can't connect to it. Other people who are logged in to the same computer at the same
time could, while it is running.

## This website

These pages are hosted by GitHub and load their fonts from Google. Both see your IP address when you
read them.

## Removing everything

Delete `marauders-map.db` and your `.env` file, then run `pipx uninstall pymarauder`. Your books are
not affected. If you don't need the TypeSafe key any more, delete it in the
[TypeSafe console](https://console.typesafe.ai/keys).
