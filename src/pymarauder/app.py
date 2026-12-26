"""The app: choose what you want to learn, and follow the path to it."""

import json
import os
import random
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from urllib.parse import quote, urlencode

import streamlit as st

from pymarauder import MapError
from pymarauder.ideas import around, key_of
from pymarauder.order import path_to, reachable, without_shortcuts
from pymarauder.store import FILE, open_map

BOOKS = Path(os.environ["MARAUDERS_MAP_FOLDER"])
FAR = {"1 step": 1, "2 steps": 2, "3 steps": 3, "4 steps": 4, "All the way": None}
USUAL = "4 steps"
TOPICS = 24  # on the start page
INK, PAPER, GOAL = "#33261a", "#f1e7cf", "#7a4b1e"

# The browser's own PDF reader. Streamlit's st.iframe keeps it in a sandbox, where Chrome does not
# show PDFs, so this makes a plain frame. Another page needs a new frame.
READER = """export default function ({ data, parentElement }) {
    const old = parentElement.querySelector("iframe");
    if (old?.getAttribute("src") === data) return;
    old?.remove();
    const frame = document.createElement("iframe");
    frame.title = "The book";
    frame.style.cssText = "display: block; width: 100%; height: 92vh; min-height: 500px; border: 0";
    frame.src = data;
    parentElement.append(frame);
}"""
reader = st.components.v2.component("pdf_reader", js=READER)


@st.cache_data(show_spinner=False)
def load(folder, changed):
    """The whole map. `changed` is the time of the last build, so a new map is read again."""
    with closing(open_map(folder)) as db:
        ideas = {row["id"]: dict(row) for row in db.execute("SELECT * FROM ideas")}
        for idea in ideas.values():
            idea["also"] = json.loads(idea["also"])
        arrows, evidence = {}, {}
        for row in db.execute("SELECT * FROM arrows"):
            pair = row["first"], row["second"]
            arrows[pair], evidence[pair] = row["strength"], json.loads(row["evidence"])
        readings = defaultdict(list)
        for row in db.execute("SELECT * FROM readings ORDER BY explains DESC"):
            readings[row["idea_id"]].append((row["passage_id"], row["explains"]))
        passages = {
            row["id"]: dict(row)
            for row in db.execute(
                "SELECT passages.*, file, title FROM passages JOIN books ON books.id = book_id"
            )
        }
        books = [dict(row) for row in db.execute("SELECT * FROM books ORDER BY title")]
    before = defaultdict(set)
    for first, second in arrows:
        before[second].add(first)
    for number, idea in ideas.items():
        idea["needs"] = len(reachable(number, before))
        idea["explained"] = readings[number][0][1] if readings[number] else 0
    return ideas, arrows, without_shortcuts(arrows), evidence, dict(readings), passages, books


def choose(idea):
    st.session_state.idea = idea


def set_goal(idea):
    st.session_state.goal = idea
    choose(idea)


def drawing(path, direct, ideas, chosen, far):
    """The path as a picture, in Graphviz's language. A click on a box opens the path to it."""
    lines = [
        "digraph { rankdir=LR; bgcolor=transparent; nodesep=0.25; ranksep=0.5;",
        f'node [shape=box, style="rounded,filled", fillcolor="{PAPER}", color="{GOAL}", '
        f'fontcolor="{INK}", fontname="Georgia", fontsize=13, target="_self"];',
        f'edge [color="{GOAL}", arrowsize=0.7];',
    ]
    for idea in path:
        name = ideas[idea]["name"]
        look = {"label": name}
        if idea == path[-1]:
            look |= {"fillcolor": GOAL, "fontcolor": "white"}
        else:
            address = {"goal": with_other_names(ideas[idea])}
            if far != USUAL:  # Streamlit drops it from the address, which breaks "Back"
                address["far"] = far
            look |= {"URL": f"?{urlencode(address)}", "tooltip": f"Open the path to {name}"}
        if idea == chosen:
            look["penwidth"] = "3"
        text = ", ".join(f"{k}={json.dumps(v, ensure_ascii=False)}" for k, v in look.items())
        lines.append(f"{idea} [{text}];")
    inside = [pair for pair in direct if pair[0] in path and pair[1] in path]
    lines += [f"{first} -> {second};" for first, second in inside]
    return "\n".join([*lines, "}"])


def with_other_names(idea):
    """So that typing 'Einstein equation' finds 'Einstein field equations'."""
    return f"{idea['name']} ({', '.join(idea['also'])})" if idea["also"] else idea["name"]


def pages_of(passage):
    first, last = passage["page"], passage["last"]
    return f"page {first}" if first == last else f"pages {first} to {last}"


def where(passage):
    """Book, page and section in one line."""
    section = passage["section"].split(" › ")[-1]
    return f"{passage['title']}, {pages_of(passage)}" + (f": {section}" if section else "")


def show_page(passage, names):
    """Where to look, and the book itself, open at that page."""
    st.markdown(f"**{passage['title']}**, {pages_of(passage)} of the PDF")
    if passage["section"]:
        st.markdown(f":material/bookmark: {passage['section']}")
    spots = [around(passage["text"], key_of(name), 14) for name in names]
    st.caption("Look for:")
    for spot in dict.fromkeys(spots):
        st.text(f"“... {spot} ...”")
    if (BOOKS / passage["file"]).is_file():
        look = f"page={passage['page']}&view=FitH&navpanes=0"  # full width, no side strip
        reader(data=f"/books/{quote(passage['file'])}#{look}")
    else:
        st.warning(f"{passage['file']} is no longer in the folder of your books.")


def show_idea(idea, path, ideas, arrows, evidence, readings, passages):
    about = ideas[idea]
    st.subheader(about["name"], anchor=False)
    if about["also"]:
        st.caption("Also called: " + ", ".join(about["also"]))
    names = ["Read about it", "Why it is on the path"]
    read, why = st.tabs(names, on_change="rerun")  # so that only the open tab loads a book
    if read.open:
        with read:
            show_readings(about["name"], readings.get(idea, []), passages)
    if why.open:
        with why:
            show_reasons(idea, path, ideas, arrows, evidence, passages)


def show_readings(name, found, passages):
    if not found:
        return
    if found[0][1] < 0.5:
        st.info("None of your books seems to explain this one well. These pages use it.")
    place = {n: f"{where(passages[n])} ({score:.0%})" for n, score in found}
    n = st.selectbox(
        "Best explanations first",
        list(place),
        format_func=place.get,
        help="How sure Jev is that the passage explains the idea.",
    )
    show_page(passages[n], [name])


def show_reasons(idea, path, ideas, arrows, evidence, passages):
    links = [p for p in arrows if idea in p and p[0] in path and p[1] in path]
    links.sort(key=lambda p: (p[1] == idea, -arrows[p]))
    if not links:
        st.write("Nothing on this path depends on it, and it depends on nothing here.")
        return
    pair = st.selectbox(
        "Choose an arrow",
        links,
        format_func=lambda p: (
            f"{ideas[p[0]]['name']} comes before {ideas[p[1]]['name']} ({arrows[p]:.0%} sure)"
        ),
    )
    proof = evidence[pair]
    place = {n: where(passages[n]) for n in proof}
    n = st.radio("Jev decided this after reading:", proof, format_func=place.get)
    show_page(passages[n], [ideas[i]["name"] for i in pair])


def shuffle(ideas):
    """Other topics: any that need a few ideas first and that a book explains well."""
    good = [i for i, idea in ideas.items() if idea["needs"] >= 3 and idea["explained"] >= 0.6]
    pool = good if len(good) > TOPICS else list(ideas)
    st.session_state.topics = random.sample(pool, min(TOPICS, len(pool)))


def welcome(ideas):
    if "topics" not in st.session_state:  # start with those that have the longest paths
        deep = sorted(ideas, key=lambda i: (-ideas[i]["needs"], ideas[i]["name"]))
        st.session_state.topics = deep[:TOPICS]
    text, button = st.columns([4, 1], vertical_alignment="center")
    text.write("Choose what you want to learn above, or start with one of these:")
    button.button(
        "Shuffle", icon=":material/shuffle:", on_click=shuffle, args=(ideas,), width="stretch"
    )
    topics = [i for i in st.session_state.topics if i in ideas]
    for row in range(0, len(topics), 4):
        for column, idea in zip(st.columns(4), topics[row : row + 4], strict=False):
            column.button(
                ideas[idea]["name"],
                key=f"go-{idea}",
                on_click=set_goal,
                args=(idea,),
                width="stretch",
            )


def main():
    st.set_page_config("Marauders-map", page_icon=":material/map:", layout="wide")
    st.html("<style>.stMainBlockContainer { padding: 3rem 3rem 2rem; }</style>")
    st.title("Marauders-map", anchor=False)
    changed = (BOOKS / FILE).stat().st_mtime_ns if (BOOKS / FILE).exists() else 0
    try:
        ideas, arrows, direct, evidence, readings, passages, books = load(str(BOOKS), changed)
    except MapError as error:
        st.error(str(error))
        return
    if not ideas:
        st.info(f"The map is not finished yet. Run: marauders-map build {BOOKS}")
        return

    what, how_far = st.columns([3, 2], gap="large")
    goal = what.selectbox(
        "What do you want to learn?",
        sorted(ideas, key=lambda i: ideas[i]["name"].lower()),
        index=None,
        key="goal",
        format_func=lambda i: with_other_names(ideas[i]),
        placeholder="Type or choose an idea",
        on_change=lambda: choose(st.session_state.goal),
        bind="query-params",  # so a link can open a path: ?goal=Entropy
    )
    far = how_far.select_slider(
        "How far back should the path start?", list(FAR), USUAL, key="far", bind="query-params"
    )

    if goal is None:
        welcome(ideas)
        with st.expander(f"{len(books)} books, {len(ideas):,} ideas, {len(arrows):,} arrows"):
            for book in books:
                st.write(f"{book['title']} ({book['pages']} pages)")
        return
    path = path_to(goal, direct, {i: idea["place"] for i, idea in ideas.items()}, FAR[far])
    if st.session_state.get("idea") not in path:
        choose(goal)
    chosen = st.session_state.idea

    st.header(f"The path to {ideas[goal]['name']}", anchor=False)
    if len(path) == 1:
        st.write("The map knows nothing you need first. You can start right here.")
    else:
        st.write(
            f"{len(path)} ideas, in the order to learn them. Click a box to open the path to it, "
            "or choose a step below to read about it."
        )
        st.graphviz_chart(drawing(path, direct, ideas, chosen, far), width="stretch")
    with st.container(horizontal=True, gap="xsmall"):
        for number, idea in enumerate(path, 1):
            st.button(
                f"{number}. {ideas[idea]['name']}",
                key=f"step-{idea}",
                on_click=choose,
                args=(idea,),
                type="primary" if idea == chosen else "secondary",
            )
    show_idea(chosen, set(path), ideas, arrows, evidence, readings, passages)


main()
