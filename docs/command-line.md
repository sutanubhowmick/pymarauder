# Command line

There are two commands. `marauders-map --help` lists them, and `marauders-map build --help` shows the options.

## Make a map

```bash
marauders-map build books
```

`books` is the folder with your PDFs. Folders inside it are not read. The map is saved there too, as
`marauders-map.db`.

| Option | Meaning |
|---|---|
| `--limit DOLLARS` | stop when about this much is spent in this run (3.00) |
| `--ideas N` | the most ideas on the map (1500) |
| `--env FILE` | the file with your TypeSafe key (`.env` in the folder you are in) |
| `--yes` | don't ask before starting |

**The limit** counts what this run has sent, at the price from 1 January 2027. It is checked after every 64
requests, so the end can be slightly above it. When it stops there, all answers are saved. Run the command
again to go on, and the new run starts counting from zero.

**The number of ideas** decides most of the cost. If your books have more ideas than this, the map takes those they say
most about. For a small first try:

```bash
marauders-map build books --ideas 200 --limit 0.50
```

The first two questions, *is it an idea?* and *is it the same idea?*, are always asked for all names. For my nine books that cost
15 cents.

**The key** can also be in an environment variable, `TYPESAFE_API_KEY`. It is used before the file.

## Open a map

```bash
marauders-map open books
```

The app uses the address `http://127.0.0.1:8511`, or another free port if that one is taken. Only your own computer can
reach it. Press Ctrl+C to close it.

## Several maps

Each folder has its own map. For another subject, make another folder:

```bash
marauders-map build biology
```

## Go on after a stop

Run the same command again. This works after Ctrl+C, after the limit, and after a lost connection. An older map in the
folder stays usable until the new one is complete.
