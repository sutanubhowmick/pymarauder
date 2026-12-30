# Changelog

## [0.1.1] - 2026-12-29

- One scan no longer stops the whole build. A PDF without text, or one that can't be opened, is left out, and
  the map is made from the other books.
- `marauders-map build` now reads the books before it asks "Go on?". It shows which books the map will hold,
  which are left out, and why. Reading happens on your computer and costs nothing.

## [0.1.0] - 2026-12-26

The first version.

- `marauders-map build` reads a folder of PDF books, finds the ideas in them, and asks Jev which
  idea has to come before which. It asks before it sends anything, stops at a spending limit, and
  saves every answer.
- `marauders-map open` shows the map in your browser. Choose an idea, and you get the path to it.
- Every step opens the book itself at the right page.
- Every arrow shows the pages it is based on.
- Documentation and white paper: <https://sutanubhowmick.github.io/pymarauder/>
