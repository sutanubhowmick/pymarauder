"""The `marauders-map` command."""

import argparse
import logging
import sys
from contextlib import closing
from pathlib import Path

from pymarauder import MapError, __version__


def show_progress(step):
    """One line that updates in place. In a log file, only the finished line."""

    def show(done, total):
        end = done >= total
        if sys.stdout.isatty():
            print(f"\r  {step:<24}{done:7,} of {total:,}   ", end="\n" if end else "", flush=True)
        elif end:
            print(f"  {step:<24}{done:7,} of {total:,}", flush=True)

    return show


def run_build(options):
    from pymarauder.build import build  # here, because these are slow to load
    from pymarauder.jev import Jev, connect
    from pymarauder.read import find_tool, list_pdfs, read_books
    from pymarauder.store import open_map

    find_tool("pdftotext")
    pdfs = list_pdfs(options.folder)
    print(f"Reading the PDFs in {options.folder}: {len(pdfs)}", flush=True)
    books, left_out = read_books(pdfs)  # before the question, so you know what the map will hold
    print(f"\nBooks for the map: {len(books)}")
    for book in books:
        print(f"  {book.file}")
    if left_out:
        print(f"\nLeft out: {len(left_out)}")
        for reason in left_out:
            print(f"  {reason}")
    print(
        f"\nParts of these books are sent to Jev (TypeSafe). Limit: about ${options.limit:.2f}."
        "\nAnswers from earlier runs are used again for free."
    )
    if not options.yes and input("Go on? [y/N] ").strip().lower() not in ("y", "yes"):
        print("Nothing was sent.")
        return
    for noisy in ("httpx", "httpx2", "typesafe_sdk"):  # one line per request
        logging.getLogger(noisy).setLevel(logging.WARNING)
    with connect(options.env) as client, closing(open_map(options.folder, create=True)) as db:
        jev = Jev(client, db, options.limit)
        try:
            build(books, db, jev, progress=show_progress, most=options.ideas)
        finally:
            print(f"Jev: {jev.asked:,} new questions, {jev.tokens:,} tokens, ${jev.spent:.2f}")
    print(f"\nThe map is ready. Open it: marauders-map open {options.folder}")


def run_open(options):
    from pymarauder import launch
    from pymarauder.store import open_map

    open_map(options.folder).close()  # says so now if there is no map yet
    launch.run(options.folder)


def main(arguments=None):
    parser = argparse.ArgumentParser(
        prog="marauders-map",
        description="Turn a folder of books into a map of ideas you can learn from.",
    )
    parser.add_argument("--version", action="version", version=f"marauders-map {__version__}")
    commands = parser.add_subparsers(title="commands", required=True)

    command = commands.add_parser("build", help="read the books and make the map")
    command.add_argument("folder", type=Path, help="the folder with your PDFs")
    command.add_argument("--limit", type=float, default=3.0, help="most dollars to spend (3.00)")
    command.add_argument("--ideas", type=int, default=1500, help="most ideas on the map (1500)")
    command.add_argument("--env", default=".env", help="file with TYPESAFE_API_KEY (.env)")
    command.add_argument("--yes", action="store_true", help="do not ask before starting")
    command.set_defaults(run=run_build)

    command = commands.add_parser("open", help="open the map in your browser")
    command.add_argument("folder", type=Path, help="the folder with your PDFs")
    command.set_defaults(run=run_open)

    options = parser.parse_args(arguments)
    try:
        options.run(options)
    except MapError as error:
        print(f"\n{error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Finished answers are saved; run it again to go on.", file=sys.stderr)
        return 130
    return 0
